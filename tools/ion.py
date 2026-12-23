#!/usr/bin/env python3
"""Ion, the theme's own icon set: build, measure, check and look (standard library only).

    python3 tools/ion.py build OUT        write the icon themes (OUT/my-kde-ion, OUT/my-kde-ion-light)
    python3 tools/ion.py check            the rules every icon must meet (also run by tools/check.py)
    python3 tools/ion.py measure [KEY..]  development: measure symbolic glyphs with KDE's own renderer
                                          (ksvgtopng) and store their bounds in src/ion/bounds.json
    python3 tools/ion.py sheet OUT.png [GROUP|KEY..]
                                          development: a contact sheet of icons, both variants, from
                                          16 px up, rendered by ksvgtopng (needs ImageMagick's magick)
    python3 tools/ion.py preview [OUT]    development: the README's pictures, one per family and variant
                                          (default docs/ion/)
    python3 tools/ion.py grounds [OUT]    development: every icon of both variants on each ground it
                                          stands on (bar, window, view, popup), apps and items at 32 px,
                                          symbolic at 16 and 24 px (default build/ion-grounds/); looked
                                          at in every round and before every release (docs/DESIGN.md §9)

The drawings are in src/ion/*.py; src/ion/core.py says how they are drawn and the rules.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src", "ion"))
import core  # noqa: E402


def _palette_colors(variant):
    import build
    return build.load_palette(variant)["colors"]


core.PALETTE_COLORS = _palette_colors

core.load_all()

THEMES = {"my-kde-ion": "graphite", "my-kde-ion-light": "porcelain"}
VARIANT_OF = {"graphite": "dark", "porcelain": "light"}
FORBIDDEN = re.compile(r"<(filter|mask|clipPath|image|text|pattern|foreignObject|use|style(?! type=\"text/css\" id=\"current-color-scheme\"))\b")
HEX = re.compile(r"#[0-9a-fA-F]{6}\b")
STROKE = re.compile(r'stroke="(?!none")[^"]*"')


CONTEXTS = {"places": "Places", "mimetypes": "MimeTypes", "devices": "Devices", "categories": "Categories"}


def index_theme(name, material):
    title = "My KDE Ion" + (" Light" if material == "porcelain" else "")
    # the tray's 22 px slot first: KDE takes the first folder that fits a size
    # (KDE looks for size x scale on a scaled screen: without the @2x/@3x folders a 22 at 1.5x found the
    # full-box glyph at 44; they are links to the same folder, as in Breeze). The slot is Fixed, exactly
    # 22: as a Scalable 22..22 folder GTK took it for 22 to 44 px at scale 2 (GTK compares the unscaled
    # size with MaxSize x Scale), so GTK3 apps on a 1.5x screen got 16 px icons as 22 px slots and
    # every icon button grew by 6 px (2026-12-21, measured on a tab's close button)
    dirs = [("symbolic/22", 22, None, None, "Status", 1), ("symbolic/22@2x", 22, None, None, "Status", 2),
            ("symbolic/22@3x", 22, None, None, "Status", 3), ("apps/32", 32, 8, 32, "Applications", 1),
            ("apps/scalable", 128, 33, 512, "Applications", 1), ("symbolic", 16, 8, 512, "Status", 1)]
    for ctx, title in CONTEXTS.items():
        dirs[-1:-1] = [("%s/32" % ctx, 32, 8, 32, title, 1), ("%s/scalable" % ctx, 128, 33, 512, title, 1)]
    out = ["[Icon Theme]", "Name=%s" % title, "Comment=Ion, the icons of My KDE", "Inherits=hicolor",
           "Directories=%s" % ",".join(d[0] for d in dirs), ""]
    for d, size, lo, hi, ctx, scale in dirs:
        out += ["[%s]" % d, "Size=%d" % size, "Scale=%d" % scale]
        out += ["Type=Fixed"] if lo is None else ["MinSize=%d" % lo, "MaxSize=%d" % hi, "Type=Scalable"]
        out += ["Context=%s" % ctx, ""]
    return "\n".join(out)


def build(out):
    for name, material in THEMES.items():
        base = os.path.join(out, name)
        if os.path.isdir(base):
            shutil.rmtree(base)
        for d in ("apps/32", "apps/scalable", "symbolic"):
            os.makedirs(os.path.join(base, d))
        for ctx in ("places", "mimetypes", "devices", "categories"):
            for d in ("32", "scalable"):
                os.makedirs(os.path.join(base, ctx, d))
        with open(os.path.join(base, "index.theme"), "w") as f:
            f.write(index_theme(name, material))
        for key, a in sorted(core.APPS.items()):
            big, small = core.app_svg(key, material), core.app_svg(key, material, small=True)
            for n in a["names"]:
                open(os.path.join(base, "apps/scalable", n + ".svg"), "w").write(big)
                open(os.path.join(base, "apps/32", n + ".svg"), "w").write(small)
        for key, it in sorted(core.ITEMS.items()):
            big, small = core.item_svg(key, material), core.item_svg(key, material, small=True)
            for n in it["names"]:
                open(os.path.join(base, it["context"], "scalable", n + ".svg"), "w").write(big)
                open(os.path.join(base, it["context"], "32", n + ".svg"), "w").write(small)
        os.makedirs(os.path.join(base, "symbolic", "22"))
        for x in ("22@2x", "22@3x"):
            os.symlink("22", os.path.join(base, "symbolic", x))
        for key, g in sorted(core.SYMBOLIC.items()):
            v = VARIANT_OF[material]
            svg, slot = core.sym_svg(key, variant=v), core.sym_svg_slot(key, variant=v)
            for nn in sym_file_names(g["names"]):
                open(os.path.join(base, "symbolic", nn + ".svg"), "w").write(svg)
                open(os.path.join(base, "symbolic", "22", nn + ".svg"), "w").write(slot)
    return out


def sym_file_names(names):
    """the files a symbolic drawing is written as: each of its names and the name's -symbolic twin,
    but a twin another drawing names itself is that drawing's (window-close-symbolic is the plain x,
    window-close the x in its circle), whatever order the drawings are written in"""
    named = {n for g in core.SYMBOLIC.values() for n in g["names"]}
    out = []
    for n in names:
        out.append(n)
        if not n.endswith("-symbolic") and n + "-symbolic" not in named:
            out.append(n + "-symbolic")
    return out


ACCENT_EL = re.compile(r'<(path|rect|circle|ellipse|polygon|polyline|line|g)\b([^>]*?)\bclass="ColorScheme-ActiveText"([^>]*?)(/?)>')


def bake_accent(svg, accent):
    """the accent role with the accent written in: Plasma gives an icon its selection colour as
    Highlight (a dark tint in this theme) and no ActiveText at all, so a variant's own theme holds the
    glyphs that use the accent, with it filled in"""
    def one(m):
        attrs = (m.group(2) + m.group(3)).replace('"currentColor"', '"%s"' % accent)
        return "<%s%s%s>" % (m.group(1), attrs.rstrip(), m.group(4))
    return ACCENT_EL.sub(one, svg)


def build_accent(out, accent, variant="dark"):
    """write the glyphs that use the accent into OUT/symbolic, the accent filled in, the rest in
    VARIANT's colours; returns the count"""
    d = os.path.join(out, "symbolic")
    os.makedirs(os.path.join(d, "22"), exist_ok=True)
    for x in ("22@2x", "22@3x"):
        if not os.path.lexists(os.path.join(d, x)):
            os.symlink("22", os.path.join(d, x))
    n = 0
    for key, g in sorted(core.SYMBOLIC.items()):
        svg = core.sym_svg(key, variant=variant)
        if "ColorScheme-ActiveText" not in svg.split("</style>", 1)[1]:
            continue
        svg, slot = bake_accent(svg, accent), bake_accent(core.sym_svg_slot(key, variant=variant), accent)
        for nn in sym_file_names(g["names"]):
            with open(os.path.join(d, nn + ".svg"), "w") as f:
                f.write(svg)
            with open(os.path.join(d, "22", nn + ".svg"), "w") as f:
                f.write(slot)
        n += 1
    return n


def build_folders(out, material, accent):
    """write the folders (every item that changes with the accent) into OUT/places and its siblings, in
    ACCENT; returns the contexts written"""
    ctxs = set()
    for key, it in sorted(core.ITEMS.items()):
        big = core.item_svg(key, material, accent=accent)
        if big == core.item_svg(key, material, accent=core.WHITE):
            continue
        small = core.item_svg(key, material, small=True, accent=accent)
        ctxs.add(it["context"])
        for d, svg in (("scalable", big), ("32", small)):
            os.makedirs(os.path.join(out, it["context"], d), exist_ok=True)
            for n in it["names"]:
                with open(os.path.join(out, it["context"], d, n + ".svg"), "w") as f:
                    f.write(svg)
    return sorted(ctxs)


def shorter_names(name):
    """the names KDE tries in the same theme when NAME is not there: folder-red-x, folder-red, folder"""
    while "-" in name:
        name = name.rsplit("-", 1)[0]
        yield name


def copy_longer_names(ion_dir, out):
    """KDE shortens a name it does not find in a theme before it looks in the theme's parents: with only
    the accent's folders in a variant's theme, user-home-symbolic (the sidebar's glyph) came out as the
    folder user-home, and folder-red as the plain folder (2026-12-23). So every name of Ion that would
    be shortened to one OUT holds is copied beside it. Returns the contexts that got files."""
    def names(base):
        found = {}
        for sub in ["symbolic", "symbolic/22"] + ["%s/%s" % (c, d) for c in ["apps"] + sorted(CONTEXTS) for d in ("32", "scalable")]:
            folder = os.path.join(base, sub)
            for f in (os.listdir(folder) if os.path.isdir(folder) else ()):
                if f.endswith(".svg"):
                    found.setdefault(f[:-4], []).append(sub)
        return found
    ours, ctxs = names(out), set()
    for name, subs in sorted(names(ion_dir).items()):
        if name in ours or not any(n in ours for n in shorter_names(name)):
            continue
        for sub in subs:
            os.makedirs(os.path.join(out, sub), exist_ok=True)
            shutil.copyfile(os.path.join(ion_dir, sub, name + ".svg"), os.path.join(out, sub, name + ".svg"))
            if not sub.startswith("symbolic"):
                ctxs.add(sub.split("/")[0])
    return ctxs


def all_svgs():
    for key in sorted(core.APPS):
        for m in ("graphite", "porcelain"):
            yield "app %s (%s)" % (key, m), core.app_svg(key, m)
            yield "app %s (%s, small)" % (key, m), core.app_svg(key, m, small=True)
    for key in sorted(core.SYMBOLIC):
        yield "symbolic %s" % key, core.sym_svg(key)
    for key in sorted(core.ITEMS):
        for m in ("graphite", "porcelain"):
            yield "item %s (%s)" % (key, m), core.item_svg(key, m)
            yield "item %s (%s, small)" % (key, m), core.item_svg(key, m, small=True)


# where icons stand: the bar, a window, a view (Dolphin's list), a popup or menu
GROUNDS = (("bg0", "the bar"), ("bg1", "the window"), ("bg2", "a view"), ("raised", "a popup"))
# what a symbolic icon is drawn in: KDE's Text, ActiveText (our accent) and the three status colours
GLYPH_ROLES = (("fg", "text"), ("accent", "the accent"), ("positive", "positive"), ("neutral", "neutral"), ("negative", "negative"))


def grounds_check():
    """the standard for both variants (2026-12-21, the user: icons are judged in light and dark alike):
    every app frame parts from every ground by palette.icons.shadow.min_separation through its own
    tone, its rim or its shadow's foot, and every colour a symbolic icon takes, with every accent,
    reads at min_glyph on every ground"""
    import build
    from check import contrast
    errors = []
    sh = core.SHADOW
    for material in ("graphite", "porcelain"):
        variant = "light" if material == "porcelain" else "dark"
        c = build.load_palette(variant)["colors"]
        m = core.TOK[material]
        foot = 1 - (1 - sh[material]) ** sh["spread"]   # just under the frame every ring is stacked
        for g, where in GROUNDS:
            parts = {"its tone": m["frame"], "its rim": build.mix(m["frame"], m["rim"], core.RIM_OPACITY[material]),
                     "its shadow": build.mix(c[g], core.BLACK, foot)}
            best = max(parts, key=lambda k: contrast(parts[k], c[g]))
            r = contrast(parts[best], c[g])
            if r < sh["min_separation"]:
                errors.append("%s: the app frame parts from %s (%s) at %.2f:1 at best (%s), below %s"
                              % (variant, where, c[g], r, best, sh["min_separation"]))
        for accent in core.PALETTE["accents"]["colors"]:
            ca = build.load_palette("%s-%s" % (variant, accent))["colors"]
            for role, name in GLYPH_ROLES:
                for g, where in GROUNDS:
                    r = contrast(ca[role], ca[g])
                    if r < sh["min_glyph"]:
                        errors.append("%s %s: a symbolic icon in %s (%s) reads %.2f:1 on %s (%s), below %s"
                                      % (variant, accent, name, ca[role], r, where, ca[g], sh["min_glyph"]))
    return errors


def outline_check():
    """outline.py against the geometry it stands for: a point nearer the stroke's centre line than half
    its width less a hair must be inside the filled shape, one farther than half its width plus a hair
    outside (by the nonzero rule); butt ends must not reach past the line's ends"""
    import math
    import outline
    cases = [("M2 2 14 14M14 2 2 14", 1.5, "round"), ("M8 1a7 7 0 1 1 0 14a7 7 0 1 1 0 -14z", 2, "round"),
             ("M5 3l5 5-5 5", 2, "round"), ("M2 13C2 4 14 12 14 3", 1.6, "round"),
             ("M3 3h10v10H3z", 2.4, "butt"), ("M2 8h12", 2, "butt"), ("M8 8", 2, "round"),
             ("M4 12a4 2 30 0 1 8 0", 1.2, "round"), ("M3 3q5 10 10 0t0 10", 1.4, "round")]
    errors, eps = [], 0.03

    def winding(px, py, polys):
        w = 0
        for poly in polys:
            for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
                if ay <= py < by and (bx - ax) * (py - ay) - (px - ax) * (by - ay) > 0:
                    w += 1
                elif by <= py < ay and (bx - ax) * (py - ay) - (px - ax) * (by - ay) < 0:
                    w -= 1
        return w

    def seg_dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        ll = dx * dx + dy * dy
        t = 0 if ll == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
        return math.dist(p, (a[0] + t * dx, a[1] + t * dy)), t, ll

    keep = outline.TOLERANCE
    for d, width, cap in cases:
        outline.TOLERANCE = 0.0005        # the reference centre line, far finer than the shape's
        ref = outline.subpaths(d)
        outline.TOLERANCE = keep
        polys = [pts for pts, _ in outline.subpaths(outline.stroke_to_fill(d, width, cap))]
        h, bad = width / 2, 0
        for i in range(161):
            for j in range(161):
                p = (-1 + i * 0.1125, -1 + j * 0.1125)
                best = float("inf")
                for pts, closed in ref:
                    segs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if closed else [])
                    if not segs:
                        segs = [(pts[0], pts[0])]
                    for k, (a, b) in enumerate(segs):
                        dist, t, ll = seg_dist(p, a, b)
                        open_end = cap == "butt" and not closed and ll and ((k == 0 and t == 0) or (k == len(segs) - 1 and t == 1))
                        if open_end:
                            continue    # past a butt end: only the side of the line counts
                        best = min(best, dist)
                inside = winding(p[0], p[1], polys) != 0
                if (best < h - eps and not inside) or (best > h + eps and inside):
                    bad += 1
        if bad:
            errors.append("outline.py: %s (width %s, %s caps) covers %d sample points wrongly" % (d, width, cap, bad))
    return errors


def knockout_check():
    """knockout.py against shapes whose answer is known: sample points across the 16 grid must be painted
    exactly where the painted shapes are and no cut drawn after them is, by the nonzero rule"""
    import math
    import knockout
    disc = lambda x, y, r: lambda p: math.dist(p, (x, y)) < r
    box = lambda x0, y0, x1, y1: lambda p: x0 < p[0] < x1 and y0 < p[1] < y1
    cases = [
        # a badge's room across a body's corner
        ('<rect x="1" y="1" width="12" height="12" class="ColorScheme-Text" fill="currentColor"/>'
         '<circle cx="12" cy="12" r="3.5" class="ColorScheme-Background" fill="currentColor"/>',
         lambda p: box(1, 1, 13, 13)(p) and not disc(12, 12, 3.5)(p)),
        # an even-odd body with its own hole, a slash cut through both pieces
        ('<path fill-rule="evenodd" d="M1 1H15V15H1ZM5 5H11V11H5Z" class="ColorScheme-Text" fill="currentColor"/>'
         '<path d="M0 7H16V9H0Z" class="ColorScheme-Background" fill="currentColor"/>',
         lambda p: box(1, 1, 15, 15)(p) and not box(5, 5, 11, 11)(p) and not box(0, 7, 16, 9)(p)),
        # overlapping pieces of one shape (nonzero), cut by a disc that a later part fills again
        ('<path d="M2 2H10V10H2ZM6 6H14V14H6Z" class="ColorScheme-Text" fill="currentColor"/>'
         '<circle cx="8" cy="8" r="3" class="ColorScheme-Background" fill="currentColor"/>'
         '<circle cx="8" cy="8" r="1.5" class="ColorScheme-PositiveText" fill="currentColor"/>',
         lambda p: (box(2, 2, 10, 10)(p) or box(6, 6, 14, 14)(p)) and not disc(8, 8, 3)(p) or disc(8, 8, 1.5)(p)),
        # a body in a turned group, the cut outside any group
        ('<g transform="rotate(45 8 8)"><rect x="4" y="4" width="8" height="8" class="ColorScheme-Text" fill="currentColor"/></g>'
         '<rect x="7" y="0" width="2" height="16" class="ColorScheme-Background" fill="currentColor"/>',
         lambda p: abs(p[0] - 8) + abs(p[1] - 8) < 4 * math.sqrt(2) and not box(7, 0, 9, 16)(p)),
    ]
    errors = []
    for n, (svg, want) in enumerate(cases, 1):
        out = knockout.knock_out(svg)
        if "ColorScheme-Background" in out:
            errors.append("knockout.py: case %d still draws its cut" % n)
        import xml.etree.ElementTree as ET
        parts = []

        def walk(node, m):
            for el in node:
                if el.tag == "g":
                    walk(el, knockout._mul(m, knockout.matrix(el.get("transform"))))
                else:
                    parts.append(knockout.Region([[knockout._apply(m, q) for q in r] for r in knockout.rings(el)],
                                                 el.get("fill-rule") == "evenodd"))
        walk(ET.fromstring("<r>%s</r>" % out), knockout.IDENTITY)
        bad = 0
        for i in range(160):
            for j in range(160):
                p = (0.05 + i * 0.1 + 0.0123, 0.05 + j * 0.1 + 0.0071)    # off every straight edge of the cases
                w = bool(want(p))
                # within a hair of a boundary the answer is the flattening's (outline.TOLERANCE), not the shape's
                if any(bool(want((p[0] + dx, p[1] + dy))) != w for dx, dy in ((.03, 0), (-.03, 0), (0, .03), (0, -.03))):
                    continue
                if any(r.inside(*p) for r in parts) != w:
                    bad += 1
        if bad:
            errors.append("knockout.py: case %d paints %d sample points wrongly" % (n, bad))
    return errors


def check():
    errors = grounds_check() + outline_check() + knockout_check()
    seen = {}
    for table, kind in ((core.APPS, "app"), (core.SYMBOLIC, "symbolic"), (core.ITEMS, "item")):
        for key, v in table.items():
            if not v["names"]:
                errors.append("%s %s: answers for no icon name" % (kind, key))
            for n in v["names"]:
                tag = {"app": "apps", "symbolic": "symbolic", "item": "item"}[kind]
                if (tag, n) in seen:
                    errors.append("%s: icon name %s drawn twice (%s and %s)" % (kind, n, seen[(tag, n)], key))
                seen[(tag, n)] = key
                if not re.fullmatch(r"[a-z0-9][a-z0-9._+-]*", n, re.I):
                    errors.append("%s %s: odd icon name %r" % (kind, key, n))
    for what, svg in all_svgs():
        try:
            xml.dom.minidom.parseString(svg)
        except Exception as e:  # noqa: BLE001
            errors.append("%s: does not parse: %s" % (what, e))
            continue
        m = FORBIDDEN.search(svg)
        if m:
            errors.append("%s: <%s> is not drawn by QtSvg or not allowed in Ion" % (what, m.group(1)))
        if what.startswith("symbolic"):
            body = svg.split("</style>", 1)[1]
            defs, _, body = body.partition("</defs>")
            shade = {x for x in HEX.findall(defs)} - {core.WHITE, core.BLACK}
            if shade:
                errors.append("%s: a gradient in %s; symbolic gradients only shade with white and black" % (what, ", ".join(sorted(shade))))
            h = HEX.search(body)
            if h:
                errors.append("%s: fixed colour %s; use a colour scheme role (s.fill(d, 'highlight'))" % (what, h.group()))
            st = STROKE.search(body)
            if st:
                errors.append("%s: a stroke (%s); GTK paints only fills of a symbolic icon (src/ion/outline.py)" % (what, st.group()))
            if "ColorScheme-Background" in body:
                errors.append("%s: a part in the ground's colour; a cut is a hole (src/ion/knockout.py)" % what)
    for f in sorted(os.listdir(core.HERE)):
        if f.endswith(".py"):
            for n, line in enumerate(open(os.path.join(core.HERE, f), encoding="utf-8"), 1):
                h = HEX.search(line)
                if h:
                    errors.append("src/ion/%s:%d: colour written by hand (%s); it belongs in the palette (icons)" % (f, n, h.group()))
    b = core.bounds()
    for key in sorted(core.SYMBOLIC):
        if key not in b:
            errors.append("symbolic %s: not measured; run python3 tools/ion.py measure %s" % (key, key))
        elif b[key]["digest"] != core.sym_digest(key):
            errors.append("symbolic %s: changed since it was measured; run python3 tools/ion.py measure %s" % (key, key))
    for key in sorted(set(b) - set(core.SYMBOLIC)) if not os.environ.get("ION_FILES") else ():
        errors.append("bounds.json: %s has no drawing any more; run python3 tools/ion.py measure" % key)
    return errors


def render(svg, px, path):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg)
    try:
        subprocess.run(["ksvgtopng", str(px), str(px), f.name, path], check=True, capture_output=True)
    finally:
        os.unlink(f.name)


def measure(keys):
    b = core.bounds()
    keys = keys or sorted(core.SYMBOLIC)
    with tempfile.TemporaryDirectory() as t:
        for key in keys:
            p = os.path.join(t, "g.png")
            render(core.sym_svg(key, size=160, fitted=False), 160, p)
            r = subprocess.run(["magick", p, "-alpha", "extract", "-threshold", "8%", "-format", "%@", "info:"],
                               capture_output=True, text=True, check=True).stdout
            wh, x, y = r.split("+")
            w, h = wh.split("x")
            b[key] = {"box": [int(x) / 10, int(y) / 10, int(w) / 10, int(h) / 10], "digest": core.sym_digest(key)}
    if not os.environ.get("ION_FILES"):
        for k in [k for k in b if k not in core.SYMBOLIC]:
            del b[k]
    with open(core.BOUNDS_FILE, "w") as f:
        json.dump(dict(sorted(b.items())), f, indent=1)
        f.write("\n")
    print("measured %d" % len(keys))


def sheet(out, sel):
    pal = core.PALETTE
    grounds = {"graphite": pal["colors"]["bg1"], "porcelain": pal["variants"]["light"]["colors"]["bg1"]}
    sym_fg = {"graphite": pal["colors"], "porcelain": pal["variants"]["light"]["colors"]}

    def pick(table):
        if not sel:
            return sorted(table)
        return sorted(k for k, v in table.items() if k in sel or v["group"] in sel)

    apps, syms, items = pick(core.APPS), pick(core.SYMBOLIC), pick(core.ITEMS)
    rows = []
    with tempfile.TemporaryDirectory() as t:
        for m in ("graphite", "porcelain"):
            bg = grounds[m]
            for key in apps + items:
                cells = []
                for px, small in ((16, True), (24, True), (32, True), (48, False), (96, False)):
                    p = os.path.join(t, "%s-%s-%d.png" % (m, key, px))
                    render((core.app_svg if key in core.APPS else core.item_svg)(key, m, small=small), px, p)
                    cells.append(p)
                r = os.path.join(t, "row-%s-%s.png" % (m, key))
                subprocess.run(["magick", "montage"] + cells + ["-tile", "x1", "-geometry", "+8+6", "-gravity", "center",
                                "-background", bg, "-label", "", r], check=True)
                rows.append(r)
            if syms:
                c = sym_fg[m]
                cells = []
                for key in syms:
                    svg = core.sym_svg(key, size=16)
                    for role, tok in (("text", "fg"), ("highlight", None), ("positive", "positive"), ("neutral", "neutral"),
                                      ("negative", "negative"), ("background", "bg0")):
                        cls = core.SYM_CLASSES[role]
                        col = c[tok] if tok else _palette_colors("dark")["accent"]
                        if m == "porcelain" and role == "highlight":
                            col = pal["variants"]["light"]["colors"].get("accent", col)
                        if role == "background":
                            col = bg
                        svg = re.sub(r"\.%s \{ color: #[0-9a-f]{6}; \}" % cls, ".%s { color: %s; }" % (cls, col), svg)
                    for px in (16, 48):
                        p = os.path.join(t, "s-%s-%s-%d.png" % (m, key, px))
                        render(svg, px, p)
                        cells.append(p)
                r = os.path.join(t, "srow-%s.png" % m)
                subprocess.run(["magick", "montage"] + cells + ["-tile", "%dx" % min(len(cells), 24), "-geometry", "+6+6",
                                "-gravity", "center", "-background", bg, r], check=True)
                rows.append(r)
        subprocess.run(["magick"] + rows + ["-gravity", "west", "-background", "#808080", "-append", out], check=True)
    print(out)


FAMILIES = (
    # (file name, which icons, cell size in px, columns)
    ("apps", lambda: [("app", k) for k in sorted(core.APPS) if core.APPS[k]["group"] not in ("settings", "categories")], 64, 16),
    ("settings", lambda: [("app", k) for k in sorted(core.APPS) if core.APPS[k]["group"] in ("settings", "categories")], 64, 16),
    ("files", lambda: [("item", k) for k in sorted(core.ITEMS, key=lambda k: (core.ITEMS[k]["group"], k))], 64, 16),
    ("symbols", lambda: [("sym", k) for k in sorted(core.SYMBOLIC, key=lambda k: (core.SYMBOLIC[k]["group"], k))], 32, 28),
)


def _sym_colored(key, m):
    """A symbolic glyph with its colour roles filled in for one variant, as the sheet does."""
    pal = core.PALETTE
    c = pal["colors"] if m == "graphite" else pal["variants"]["light"]["colors"]
    bg = c["bg1"]
    svg = core.sym_svg(key, size=16)
    for role, tok in (("text", "fg"), ("highlight", None), ("positive", "positive"), ("neutral", "neutral"),
                      ("negative", "negative"), ("background", None)):
        col = c[tok] if tok else _palette_colors("dark")["accent"]
        if role == "highlight" and m == "porcelain":
            col = c.get("accent", col)
        if role == "background":
            col = bg
        svg = re.sub(r"\.%s \{ color: #[0-9a-f]{6}; \}" % core.SYM_CLASSES[role], ".%s { color: %s; }" % (core.SYM_CLASSES[role], col), svg)
    return svg


# the third-party apps checked on the machine, in the README's "Tested apps" (key, shown name)
TESTED = (
    ("vscode", "VS Code"), ("pycharm", "PyCharm"), ("rustrover", "RustRover"),
    ("github-desktop", "GitHub Desktop"), ("slack", "Slack"), ("teams", "Teams for Linux"),
    ("whatsapp", "WhatsApp Web"), ("youtube", "YouTube"), ("gather", "Gather"), ("keepassxc", "KeePassXC"),
    ("remote-desktop-manager", "Remote Desktop Mgr"), ("freelens", "Freelens"),
    ("virt-manager", "Virtual Machines"), ("google-chrome", "Chrome"), ("firefox", "Firefox"),
    ("zero-trust-orange", "Cloudflare One"), ("grafana", "Grafana"),
)


def _columns(n):
    """four to six a row, whichever leaves the last row fullest"""
    return min(range(4, 7), key=lambda c: ((-n) % c, -c))


def preview_tested(out, grounds):
    """docs/ion/tested-*.png: the tested apps at 96 px with their names, four a row."""
    pal = core.PALETTE
    fgs = {"graphite": pal["colors"]["fg"], "porcelain": pal["variants"]["light"]["colors"]["fg"]}
    with tempfile.TemporaryDirectory() as t:
        for m, bg in grounds.items():
            args = []
            for i, (key, label) in enumerate(TESTED):
                p = os.path.join(t, "t-%s-%02d.png" % (m, i))
                render(core.app_svg(key, m), 96, p)
                args += ["-label", label, p]
            dst = os.path.join(out, "tested-%s.png" % ("dark" if m == "graphite" else "light"))
            subprocess.run(["magick", "montage", "-font", "Ubuntu-Sans-Regular", "-pointsize", "15", "-fill", fgs[m]] + args
                           + ["-tile", "%dx" % _columns(len(TESTED)), "-geometry", "160x130+8+10", "-background", bg, "-strip", dst], check=True)
            subprocess.run(["magick", dst, "-bordercolor", bg, "-border", "16", "-strip", "-depth", "8",
                            "-define", "png:compression-level=9", dst], check=True)
            print("%s  %d apps" % (dst, len(TESTED)))


def preview(out):
    """docs/ion: one picture per family and variant for the README, each icon at one size on the
    variant's window colour. Development only (ksvgtopng, ImageMagick); run after a round of icons."""
    pal = core.PALETTE
    grounds = {"graphite": pal["colors"]["bg1"], "porcelain": pal["variants"]["light"]["colors"]["bg1"]}
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        for name, which, px, cols in FAMILIES:
            icons = which()
            for m, bg in grounds.items():
                cells = []
                for i, (kind, key) in enumerate(icons):
                    svg = (core.app_svg(key, m) if kind == "app" else core.item_svg(key, m) if kind == "item"
                           else _sym_colored(key, m))
                    p = os.path.join(t, "%s-%s-%04d.png" % (name, m, i))
                    render(svg, px, p)
                    cells.append(p)
                gap = px // 4
                dst = os.path.join(out, "%s-%s.png" % (name, "dark" if m == "graphite" else "light"))
                subprocess.run(["magick", "montage"] + cells + ["-tile", "%dx" % cols, "-geometry", "+%d+%d" % (gap, gap),
                                "-background", bg, "-strip", dst], check=True)
                subprocess.run(["magick", dst, "-bordercolor", bg, "-border", str(gap), "-strip", "-depth", "8",
                                "-define", "png:compression-level=9", dst], check=True)
                print("%s  %d icons" % (dst, len(icons)))
    preview_tested(out, grounds)


def _glyph(key, c, size):
    """a symbolic glyph as KDE draws it: its roles in the variant's colours (the accent worked out as
    the colour scheme has it); a cut is a hole, so the ground shows through it as it is"""
    svg = core.sym_svg(key, size=size)
    for role, col in (("text", c["fg"]), ("highlight", c["accent"]), ("positive", c["positive"]),
                      ("neutral", c["neutral"]), ("negative", c["negative"])):
        svg = re.sub(r"\.%s \{ color: #[0-9a-f]{6}; \}" % core.SYM_CLASSES[role], ".%s { color: %s; }" % (core.SYM_CLASSES[role], col), svg)
    return svg


def grounds(out):
    """OUT/<kind>-<variant>.png: one band per ground, every icon of the kind in it"""
    import build
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as t, ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        for material in ("graphite", "porcelain"):
            variant = "light" if material == "porcelain" else "dark"
            c = build.load_palette(variant)["colors"]
            kinds = (
                ("apps", 32, 32, [lambda k=k: core.app_svg(k, material, small=True) for k in sorted(core.APPS)]),
                ("items", 32, 32, [lambda k=k: core.item_svg(k, material, small=True) for k in sorted(core.ITEMS)]),
            ) + tuple(
                ("symbolic-%d" % px, px, 48, [lambda k=k, px=px: _glyph(k, c, px) for k in sorted(core.SYMBOLIC)])
                for px in (16, 24))
            for kind, px, cols, icons in kinds:
                # one picture per icon, the same on every ground (a cut is a hole, the ground shows through)
                jobs = []
                for i, svg in enumerate(icons):
                    path = os.path.join(t, "%s-%s-%04d.png" % (variant, kind, i))
                    jobs.append((path, pool.submit(render, svg(), px, path)))
                for path, f in jobs:
                    f.result()
                bands = []
                for g, where in GROUNDS:
                    cells = [path for path, _ in jobs]
                    band = os.path.join(t, "%s-%s-%s.png" % (variant, kind, g))
                    subprocess.run(["magick", "montage"] + cells + [
                        "-tile", "%dx" % cols, "-geometry", "+%d+%d" % (px // 3, px // 3), "-background", c[g],
                        "-title", "%s, %s (%s)" % (variant, where, c[g]), "-fill", c["fg"], "-font", "Ubuntu-Sans-Regular",
                        "-pointsize", "14", band], check=True)
                    bands.append(band)
                dst = os.path.join(out, "%s-%s.png" % (kind, variant))
                subprocess.run(["magick"] + bands + ["-append", "-strip", dst], check=True)
                print("%s  %d icons on %d grounds" % (dst, len(icons), len(GROUNDS)))


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    if a[0] == "build":
        print(build(a[1]))
    elif a[0] == "check":
        errs = check()
        for e in errs:
            print("ion: " + e)
        print("ion: %d app icons, %d symbolic, %s" % (len(core.APPS), len(core.SYMBOLIC), "ok" if not errs else "%d problems" % len(errs)))
        return 1 if errs else 0
    elif a[0] == "measure":
        measure(a[1:])
    elif a[0] == "sheet":
        sheet(a[1], a[2:])
    elif a[0] == "grounds":
        grounds(a[1] if len(a) > 1 else os.path.join(ROOT, "build", "ion-grounds"))
    elif a[0] == "preview":
        preview(a[1] if len(a) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "ion"))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
