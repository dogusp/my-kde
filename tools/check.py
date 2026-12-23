#!/usr/bin/env python3
"""Static checks that run anywhere python3 runs (CI, Windows, the target machine).

Standard library only. Exits non-zero on the first class of problems it finds and says where.

    python3 tools/check.py

What it checks:
  1. the palette is valid JSON with every colour as #rrggbb
  2. no source file under src/ writes a colour by hand: colours come from the palette as {{tokens}}
  3. the build runs, and a second build gives byte-identical output (install.sh relies on that)
  4. every generated JSON, SVG, XML and desktop/INI-style file parses
  5. no {{token}} is left unsubstituted in the build output
  6. every variant's text colours read on the grounds they are drawn on, and none glares
     (WCAG contrast ratios, see CONTRAST)
  7. the committed wallpaper (src/wallpaper/obsidian.jpg) was rendered from the palette as it is now
  8. Ion's icon rules (tools/ion.py check)

It cannot check how the theme looks: that needs Plasma (see README, "Development").
"""

import base64
import configparser
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
HEX = re.compile(r"#[0-9a-fA-F]{6}\b")
TOKEN = re.compile(r"\{\{[a-z_]+\}\}")
TEXT_EXT = (".css", ".qml", ".js", ".svg", ".json", ".xml", ".desktop", ".theme", ".colors", ".conf",
            ".sh", ".service", ".path", ".icls")

problems = []


def fail(msg):
    problems.append(msg)


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def walk(top):
    for root, _, files in os.walk(top):
        for f in sorted(files):
            yield os.path.join(root, f)


def check_palette():
    path = os.path.join(ROOT, "palette", "my-kde.json")
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    sets = [("", p)] + [("variants.%s." % n, v) for n, v in p.get("variants", {}).items()]
    for where, v in sets:
        for k, val in v["colors"].items():
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", val):
                fail("%s: %scolors.%s is not #rrggbb: %r" % (rel(path), where, k, val))
        for kind in ("normal", "bright"):
            if len(v["ansi"][kind]) != 8 or not all(re.fullmatch(r"#[0-9a-fA-F]{6}", x) for x in v["ansi"][kind]):
                fail("%s: %sansi.%s needs 8 #rrggbb colours" % (rel(path), where, kind))
        if set(v["colors"]) != set(p["colors"]):
            fail("%s: %scolors must have the same keys as colors" % (rel(path), where))
        for role, token in v.get("roles", {}).items():
            if token not in v["colors"]:
                fail("%s: %sroles.%s names no colour: %r" % (rel(path), where, role, token))
    # hover and press strengths: one pair for every surface (docs/DESIGN.md, section 3); pressed must
    # read stronger than hovered, and both stay a lift, not a fill
    st = p.get("state", {})
    h, pr = st.get("hover"), st.get("press")
    if not (isinstance(h, (int, float)) and isinstance(pr, (int, float)) and 0 < h < pr <= 0.2):
        fail("%s: state needs 0 < hover < press <= 0.2, got %r / %r" % (rel(path), h, pr))
    if not (isinstance(st.get("focus"), (int, float)) and 0 < st["focus"] <= 1):
        fail("%s: state.focus needs 0 < focus <= 1, got %r" % (rel(path), st.get("focus")))
    a = p.get("accents", {})
    if a.get("default") not in a.get("colors", {}):
        fail("%s: accents.default names no accent colour" % rel(path))
    for k, val in a.get("colors", {}).items():
        # each accent is macOS's system colour for the dark and for the light appearance
        if not (isinstance(val, dict) and set(val) == {"dark", "light"}
                and all(isinstance(x, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", x) for x in val.values())):
            fail("%s: accents.colors.%s needs dark and light as #rrggbb: %r" % (rel(path), k, val))
        if k not in a.get("names", {}):
            fail("%s: accents.names has no name for %s" % (rel(path), k))
        if k not in a.get("yaru", {}):
            fail("%s: accents.yaru names no Yaru icon theme for %s" % (rel(path), k))
    for k in a.get("retired", []):
        if k in a.get("colors", {}):
            fail("%s: accents.retired lists %s, which is still an accent" % (rel(path), k))
    w = p.get("wallpaper", {})
    for col in [w.get("ground", "")] + [b.get("color", "") for b in w.get("glows", [])]:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", col):
            fail("%s: wallpaper colour is not #rrggbb: %r" % (rel(path), col))


def check_wallpaper():
    # the picture is rendered once (tools/render-wallpaper.sh), so a palette change can leave
    # an old one behind: compare the SVG's hash with the one written when it was rendered
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import build as b
    want = b.wallpaper_digest(b.load_palette("dark"))
    src = os.path.join(ROOT, "src", "wallpaper", "SOURCE.md")
    with open(src, encoding="utf-8") as f:
        m = re.search(r"svg-sha256: ([0-9a-f]{64})", f.read())
    if not m or m.group(1) != want:
        fail("src/wallpaper/obsidian.jpg is out of date with the palette: run tools/render-wallpaper.sh")


def check_decoration_refresh():
    # GTK's copies of the window buttons (gtk-3.0/assets) are drawn by kde-gtk-config only when
    # kwinrc's decoration theme key changes with a notification; writing the same name again is no
    # change, so the decoration step must step the key through another theme and back, notifying
    # both times (the buttons in GTK apps stayed old after a redraw, found 2026-12-21)
    with open(os.path.join(ROOT, "install.sh"), encoding="utf-8") as f:
        src = f.read()
    m = re.search(r"\nc_decoration\(\) \{\n(.*?)\n\}\n", src, re.S)
    body = m.group(1) if m else ""
    steps = re.findall(r"kwriteconfig6 --notify --file kwinrc --group org\.kde\.kdecoration2 --key theme (\S+)", body)
    if len(steps) < 2 or steps[-1] != '"__aurorae__svg__$PKG"' or steps[0] == steps[-1]:
        fail("install.sh: c_decoration no longer steps the decoration theme key through another one with "
             "--notify, so GTK apps keep their old window buttons")


def check_cursors():
    # the pointer ships as its maker released it: the archive is the one SOURCE.md names, and the
    # build took a whole theme out of it, every link pointing at a cursor beside it
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import build as b
    arc = os.path.join(ROOT, "src", "cursors", b.CURSOR_ARCHIVE)
    with open(os.path.join(ROOT, "src", "cursors", "SOURCE.md"), encoding="utf-8") as f:
        named = re.search(r"sha256: `([0-9a-f]{64})`", f.read())
    if not os.path.isfile(arc):
        fail("src/cursors/%s is missing" % b.CURSOR_ARCHIVE)
        return
    with open(arc, "rb") as f:
        have = hashlib.sha256(f.read()).hexdigest()
    if not named or have != named.group(1) or have != b.CURSOR_SHA256:
        fail("src/cursors/%s is not the release SOURCE.md and build.py name (sha256 %s)" % (b.CURSOR_ARCHIVE, have))


def check_cursor_output():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import build as b
    out = os.path.join(BUILD, "cursors", b.CURSOR_THEME)
    cur = os.path.join(out, "cursors")
    if not os.path.isfile(os.path.join(out, "index.theme")) or not os.path.isdir(cur):
        fail("build/cursors/%s: no index.theme or cursors/" % b.CURSOR_THEME)
        return
    names = os.listdir(cur)
    # the shapes Plasma, Qt and GTK ask for most; a theme without one falls back to Breeze's there
    for need in ("left_ptr", "default", "pointer", "text", "wait", "progress", "crosshair", "not-allowed",
                 "grab", "grabbing", "col-resize", "row-resize", "nwse-resize", "nesw-resize"):
        if need not in names:
            fail("build/cursors/%s has no %s cursor" % (b.CURSOR_THEME, need))
    for n in names:
        p = os.path.join(cur, n)
        if os.path.islink(p) and not os.path.isfile(os.path.join(cur, os.readlink(p))):
            fail("build/cursors/%s: %s links to %s, which is not beside it" % (b.CURSOR_THEME, n, os.readlink(p)))
        elif not os.path.islink(p):
            with open(p, "rb") as f:
                if f.read(4) != b"Xcur":
                    fail("build/cursors/%s: %s is not an Xcursor file" % (b.CURSOR_THEME, n))


# (foreground, grounds, minimum ratio, maximum ratio or None). WCAG 2: 4.5 for body text, 7 for
# AAA, 3 for large text and status glyphs. The maximum keeps the 10-hour-day rule: text a little
# softer than pure white on black (that would be about 18.5 on bg0) or pure black on pure white.
CONTRAST = [
    ("fg", ("bg0", "bg1", "bg2", "bg3", "raised", "header", "tint", "selection_inactive"), 7.0, 16.0),
    ("fg", ("text_selection",), 4.5, None),
    # macOS's selection: white on the accent's selected row, and on a check box's or switch's fill
    ("on_accent", ("selection",), 4.5, None),
    ("on_accent", ("control_fill",), 3.0, None),
    ("fg_soft", ("bg0", "bg1", "bg2", "bg3", "raised", "header"), 7.0, None),
    ("muted", ("bg0", "bg1", "bg2", "bg3", "raised", "header"), 4.5, None),
    ("accent", ("bg1", "bg2"), 4.5, None),
    ("accent_soft", ("bg1", "bg2"), 4.5, None),
    ("link_visited", ("bg1", "bg2"), 4.5, None),
    # KDE writes text in the status colours (Dolphin's git states, messages, KRunner), so text's 4.5
    # (3:1 left the light green at 3.58 on the view, 2026-12-21)
    ("positive", ("bg1", "bg2", "raised"), 4.5, None),
    ("neutral", ("bg1", "bg2", "raised"), 4.5, None),
    ("negative", ("bg1", "bg2", "raised"), 4.5, None),
]


def luminance(hexcolour):
    c = [int(hexcolour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# Machado, Oliveira & Fernandes 2009, severity 1.0, on linear RGB
CVD = {
    "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
}
STATUS_SEPARATION = 6.0  # L*, between any two status colours, in normal vision and both simulations


def lstar(hexcolour):
    y = luminance(hexcolour)
    return 116 * (y ** (1 / 3) if y > 0.008856 else 7.787 * y + 16 / 116) - 16


def simulate(hexcolour, m):
    c = [int(hexcolour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    o = [min(1.0, max(0.0, sum(m[i][j] * c[j] for j in range(3)))) for i in range(3)]
    o = [12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in o]
    return "#%02x%02x%02x" % tuple(round(x * 255) for x in o)


def check_status(name, c):
    """positive, neutral and negative must differ in lightness, not hue alone: a red-green colour-blind
    reader tells them apart only by how light they are."""
    keys = ("positive", "neutral", "negative")
    for vision, m in [("normal vision", None)] + list(CVD.items()):
        cols = {k: c[k] if m is None else simulate(c[k], m) for k in keys}
        for a, b in ((0, 1), (0, 2), (1, 2)):
            gap = abs(lstar(cols[keys[a]]) - lstar(cols[keys[b]]))
            if gap < STATUS_SEPARATION:
                fail("status colours (%s, %s): %s and %s are %.1f L* apart, need %.1f"
                     % (name, vision, keys[a], keys[b], gap, STATUS_SEPARATION))


# Night Light (Plasma's default night temperature, 4500 K): the blackbody white point relative to D65,
# as channel factors. KWin may apply them to linear light or to the encoded signal; both are checked.
NIGHT_LIGHT = {"kelvin": 4500, "factors": (1.0, 0.727, 0.502)}
NIGHT_SEPARATION = 20.0  # CIE76 delta E between any two status colours on a warm screen


def _lin(x):
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def _enc(x):
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def warm(hexcolour, linear):
    f = NIGHT_LIGHT["factors"]
    c = [int(hexcolour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    o = [_enc(_lin(c[i]) * f[i]) if linear else c[i] * f[i] for i in range(3)]
    return "#%02x%02x%02x" % tuple(round(min(1.0, max(0.0, x)) * 255) for x in o)


def lab(hexcolour):
    r, g, b = [_lin(int(hexcolour[i:i + 2], 16) / 255) for i in (1, 3, 5)]
    xyz = ((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b,
           (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883)
    f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in xyz]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def check_night_light(name, c):
    """With Night Light on, status colours must still read apart (normal vision: hue survives the warm
    tint, lightness may not) and still stand off the window."""
    keys = ("positive", "neutral", "negative")
    for linear in (True, False):
        w = {k: warm(c[k], linear) for k in keys + ("bg1",)}
        model = "linear" if linear else "encoded"
        for a, b in ((0, 1), (0, 2), (1, 2)):
            d = sum((x - y) ** 2 for x, y in zip(lab(w[keys[a]]), lab(w[keys[b]]))) ** 0.5
            if d < NIGHT_SEPARATION:
                fail("night light (%s, %d K, %s): %s and %s are %.1f delta E apart, need %.1f"
                     % (name, NIGHT_LIGHT["kelvin"], model, keys[a], keys[b], d, NIGHT_SEPARATION))
        for k in keys:
            r = contrast(w[k], w["bg1"])
            if r < 3.0:
                fail("night light (%s, %d K, %s): %s on bg1 is %.2f, needs at least 3.0"
                     % (name, NIGHT_LIGHT["kelvin"], model, k, r))


def check_contrast():
    # every variant as the build makes it: the accent tokens are worked out from Ubuntu's accents
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import build as b
    for key in b.VARIANTS:
        v = b.load_palette(key)
        p, name, c = v, v["name"], v["colors"]
        check_status(name, c)
        check_night_light(name, c)
        check_glass(name, p)
        # the keyboard focus ring (accent at state.focus over the ground): WCAG 2.2 wants 3:1 for a
        # focus indicator against what is next to it
        a = p.get("state", {}).get("focus", 0)
        for g in ("bg1", "bg2"):
            ring = "#%02x%02x%02x" % tuple(round(int(c[g][i:i + 2], 16) * (1 - a) + int(c["accent"][i:i + 2], 16) * a)
                                           for i in (1, 3, 5))
            if contrast(ring, c[g]) < 3.0:
                fail("contrast (%s): the focus ring on %s is %.2f, needs at least 3.0 (raise state.focus)"
                     % (name, g, contrast(ring, c[g])))
        for fg, grounds, low, high in CONTRAST:
            for g in grounds:
                r = contrast(c[fg], c[g])
                if r < low:
                    fail("contrast (%s): %s on %s is %.2f, needs at least %.1f" % (name, fg, g, r, low))
                if high and r > high:
                    fail("contrast (%s): %s on %s is %.2f, glares above %.1f" % (name, fg, g, r, high))
        # the terminal: colours 1-6 are text (4.5); 7, 8 and 9-15 at least 3, so dim, white and
        # bright text never vanish on the terminal's own ground (0 is the ground's partner, skipped)
        ground = c[v.get("roles", p.get("roles", {})).get("editor", "bg0")]
        ansi = v["ansi"]["normal"] + v["ansi"]["bright"]
        for i, col in enumerate(ansi):
            low = 4.5 if 1 <= i <= 6 else 3.0 if i else None
            if low and contrast(col, ground) < low:
                fail("contrast (%s): terminal colour %d (%s) is %.2f on the terminal ground, needs %.1f"
                     % (name, i, col, contrast(col, ground), low))


def check_glass(name, p):
    """Text on the shell's glass over the worst thing that can show through it, white behind a dark
    popup and black behind a light one: at 0.74 a white page took the dark popups' secondary text
    to 2.2:1 and no check knew (2026-12-23)."""
    c, a = p["colors"], p["opacity"]["popup"]
    over = lambda top, under, k: "#%02x%02x%02x" % tuple(
        round(int(top[i:i + 2], 16) * k + int(under[i:i + 2], 16) * (1 - k)) for i in (1, 3, 5))
    for behind in ("#ffffff", "#000000"):
        popup = over(c["raised"], behind, a)
        tile = over(c["fg"], popup, p["state"]["tile"])   # the Control Center's cards
        for what, ink, where, ground in (
                ("fg", c["fg"], "popup", popup), ("muted_glass", c["muted_glass"], "popup", popup),
                ("fg", c["fg"], "tile", tile),
                ("fg at state.secondary", over(c["fg"], tile, p["state"]["secondary"]), "tile", tile)):
            if contrast(ink, ground) < 4.5:
                fail("glass (%s): %s on a %s over %s reads %.2f:1, under 4.5 (opacity.popup %g)"
                     % (name, what, where, behind, contrast(ink, ground), a))


def check_folders_and_status():
    """A folder is drawn in its variant's accent, and the bar's status icons take no accent at all: one
    colour, the text's (2026-12-23, the user)."""
    import build as b
    import ion
    for key in b.VARIANTS:
        p = b.load_palette(key)
        base = os.path.join(BUILD, "icons", p["name"])
        with open(os.path.join(base, "index.theme"), encoding="utf-8") as f:
            if "places/scalable" not in f.read():
                fail("icons %s: the index does not name its folders" % p["name"])
        with open(os.path.join(base, "places", "scalable", "folder.svg"), encoding="utf-8") as f:
            got = f.read()
        want = ion.core.item_svg("folder", "graphite" if p["variant"] == "dark" else "porcelain",
                                 accent=p["accents"]["colors"][p["accent_name"]][p["variant"]])
        if got != want:
            fail("icons %s: the folder is not in the %s accent" % (p["name"], p["accent_name"]))
        for n in ("network-wireless-100", "network-bluetooth-activated", "audio-volume-high", "redshift-status-on"):
            if os.path.exists(os.path.join(base, "symbolic", n + ".svg")):
                fail("icons %s: %s carries the accent; the bar's status icons are one colour" % (p["name"], n))
        # KDE shortens a missing name within a theme before it asks the parents: no name of Ion may be
        # caught by a shorter one here (the sidebar's glyphs came out as folders, 2026-12-23)
        def names(d):
            return {f[:-4] for _, _, fs in os.walk(d) for f in fs if f.endswith(".svg")}
        ours = names(base)
        for n in sorted(names(os.path.join(BUILD, "icons", "my-kde-ion")) - ours):
            if any(x in ours for x in ion.shorter_names(n)):
                fail("icons %s: %s is missing, KDE would draw a shorter name's icon for it" % (p["name"], n))
        for n in ("user-home-symbolic", "folder-red", "folder-download-symbolic"):
            if n not in ours:
                fail("icons %s: %s is not beside the accent's folders" % (p["name"], n))


def check_button_corner():
    """The close button is as far from the window's right edge as from its top (2026-12-23, the user)."""
    import glob
    for path in glob.glob(os.path.join(BUILD, "aurorae", "*", "*rc")):
        with open(path, encoding="utf-8") as f:
            v = dict(l.strip().split("=", 1) for l in f if "=" in l)
        for m in ("", "Maximized"):
            if v["TitleEdgeRight" + m] != v["ButtonMarginTop" + m]:
                fail("%s: the close button is %s px from the right edge, %s from the top" % (rel(path), v["TitleEdgeRight" + m], v["ButtonMarginTop" + m]))


def check_union_follows():
    """An open window must follow a dark/light switch (2026-12-23, the user): Union keeps a widget on
    the style it was first drawn with, so the style may hold no colour of a variant, only read the
    scheme's; and the scheme must hold every palette colour the style reads."""
    import configparser
    import build as b
    first = {}
    for key in b.VARIANTS:
        p = b.load_palette(key)
        for name in ("tokens.css", "overrides.css"):
            path = os.path.join(BUILD, "union", p["name"], "contents", "css", name)
            with open(path, encoding="utf-8") as f:
                css = f.read()
            if re.search(r"#[0-9a-fA-F]{3,8}\b", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
                fail("%s: a colour written as a value; read it from the scheme (UNION_SLOTS)" % rel(path))
            if css != first.setdefault(name, css):
                fail("%s: differs between variants; open windows would keep the old one's" % rel(path))
        scheme = configparser.RawConfigParser(strict=True)
        scheme.optionxform = str
        with open(os.path.join(BUILD, "color-schemes", p["name"] + ".colors"), encoding="utf-8") as f:
            scheme.read_string(f.read().replace("][", "/"))
        for token, slot in b.UNION_SLOTS.items():
            g, k = b.scheme_key(slot)
            got = scheme[g.replace("][", "/")].get(k)
            if got != b._union_value(p, token):
                fail("%s.colors: %s %s is %s, not the palette's %s" % (p["name"], g, k, got, token))


def check_gtk_follows():
    """GTK4's file holds both variants, the inactive one under prefers-color-scheme, so an open window
    follows a dark/light switch; GTK3 cannot parse that and gets the active one alone."""
    gtk_py = os.path.join(BUILD, "gtk", "gtk.py")
    for css, scheme in (("my-kde.css", "light"), ("my-kde-light.css", "dark"),
                        ("my-kde-purple.css", "light"), ("my-kde-light-purple.css", "dark")):
        with tempfile.TemporaryDirectory() as conf:
            subprocess.run([sys.executable, gtk_py, "apply", os.path.join(BUILD, "gtk", css)], check=True,
                           env=dict(os.environ, XDG_CONFIG_HOME=conf), stdout=subprocess.DEVNULL)
            got = {}
            for d in ("gtk-3.0", "gtk-4.0"):
                with open(os.path.join(conf, d, "gtk.css"), encoding="utf-8") as f:
                    got[d] = f.read()
        other = css.replace("my-kde-light", "my-kde") if scheme == "dark" else css.replace("my-kde", "my-kde-light")
        with open(os.path.join(BUILD, "gtk", other), encoding="utf-8") as f:
            want = "@media (prefers-color-scheme: %s) {\n%s\n}" % (scheme, f.read().strip("\n"))
        if want not in got["gtk-4.0"]:
            fail("gtk: %s is written without %s under prefers-color-scheme" % (css, other))
        if "@media" in got["gtk-3.0"]:
            fail("gtk: gtk-3.0/gtk.css holds an @media block, which GTK3 cannot parse")


def check_task_bar():
    """Every layout brings the task bar, at the top bar's height, with our widget."""
    import build as b
    for key in b.VARIANTS:
        p = b.load_palette(key)
        path = os.path.join(BUILD, "look-and-feel", p["lnf_id"], "contents", "layouts", "org.kde.plasma.desktop-layout.js")
        with open(path, encoding="utf-8") as f:
            js = f.read()
        if js.count("height = %d;" % p["panel"]["height"]) != 2 or 'addWidget("org.mykde.tasks")' not in js:
            fail("%s: the task bar is missing or not as tall as the top bar" % rel(path))


def check_tray_layout():
    """The layout script and control-center.js leave the same items out of the tray: a bar made by
    System Settings' Global Theme page only runs the first (2026-12-23)."""
    items = lambda f: set(re.findall(r'"(org[^"]+)"', re.search(r"var MOVED = \[(.*?)\];", open(
        os.path.join(ROOT, "src", *f), encoding="utf-8").read(), re.S).group(1)))
    a = items(("bar", "control-center.js"))
    b = items(("look-and-feel", "contents", "layouts", "org.kde.plasma.desktop-layout.js"))
    if a != b:
        fail("the layout's tray and src/bar/control-center.js differ: %s" % ", ".join(sorted(a ^ b)))
    # the bell and the battery in both, or the passive one goes behind the arrow
    for f, pat in ((("bar", "control-center.js"), r"var SHOWN = \[(.*?)\];"),
                   (("look-and-feel", "contents", "layouts", "org.kde.plasma.desktop-layout.js"),
                    r'writeConfig\("shownItems", \[(.*?)\]')):
        m = re.search(pat, open(os.path.join(ROOT, "src", *f), encoding="utf-8").read(), re.S)
        for item in ("org.kde.plasma.notifications", "org.kde.plasma.battery"):
            if not m or item not in m.group(1):
                fail("%s does not keep %s shown in the tray" % (f[-1], item))


def check_sources():
    # the wallpaper's SOURCE.md and the fonts' licences are prose, not theme sources
    for path in walk(os.path.join(ROOT, "src")):
        if not path.endswith(TEXT_EXT):
            continue
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                m = HEX.search(line)
                if m:
                    fail("%s:%d: colour written by hand (%s); use a palette {{token}}" % (rel(path), n, m.group()))


def digest_build():
    h = {}
    for path in walk(BUILD):
        with open(path, "rb") as f:
            h[rel(path)] = hashlib.sha256(f.read()).hexdigest()
    return h


def build():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build.py")], capture_output=True, text=True)
    if r.returncode != 0:
        fail("tools/build.py failed:\n" + r.stdout + r.stderr)
        return None
    return digest_build()


def check_output():
    for path in walk(BUILD):
        name = rel(path)
        if not path.endswith(TEXT_EXT) and not name.endswith(("colorscheme", "profile")):
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if TOKEN.search(text):
            fail("%s: unsubstituted %s" % (name, TOKEN.search(text).group()))
        try:
            if path.endswith(".json") or text.lstrip().startswith("{"):  # Kate's .theme is JSON
                json.loads(text)
            elif path.endswith((".svg", ".xml", ".icls")):
                xml.dom.minidom.parseString(text.encode("utf-8"))
            elif path.endswith((".desktop", ".theme", ".colors", ".colorscheme", ".profile")):
                cp = configparser.RawConfigParser(strict=False, interpolation=None)
                cp.optionxform = str
                cp.read_string(text)
        except Exception as e:  # noqa: BLE001 - any parse error is the finding
            fail("%s: does not parse: %s" % (name, e))


def check_qml_tests():
    """The QML tests in tools/qmltests (the Control Center's slider: a notch per wheel click or
    arrow key, no tick marks). They need Plasma's QML modules, so they run where Plasma is installed
    and are named as skipped elsewhere (CI), never passed silently."""
    runner = shutil.which("qmltestrunner-qt6") or shutil.which("qmltestrunner")
    probe = "/usr/lib64/qt6/qml/org/kde/plasma/components"
    if not runner or not (os.path.isdir(probe) or os.path.isdir(probe.replace("lib64", "lib"))):
        print("check: QML tests skipped (no qmltestrunner or Plasma's QML modules here)")
        return
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    try:
        r = subprocess.run([runner, "-input", os.path.join(ROOT, "tools", "qmltests")],
                           capture_output=True, text=True, env=env, timeout=120)
    except subprocess.TimeoutExpired:
        fail("QML tests: qmltestrunner did not finish in 120 s")
        return
    out = r.stdout + r.stderr
    if r.returncode != 0 or "Totals:" not in out:
        bad = [l for l in out.splitlines() if l.startswith("FAIL") or "error" in l.lower()]
        fail("QML tests failed: " + ("; ".join(bad[:5]) or "exit %d" % r.returncode))


def check_control_center_preload():
    """The Control Center's popup is made when the shell starts: made on the first click, its tiles
    filled in after it showed and the popup sometimes kept its first, shorter size (2026-12-21)."""
    main = os.path.join(ROOT, "src", "plasmoids", "org.mykde.controlcenter", "contents", "ui", "main.qml")
    with open(main, encoding="utf-8") as f:
        if not re.search(r"^\s*preloadFullRepresentation:\s*true\b", f.read(), re.M):
            fail("org.mykde.controlcenter: main.qml must set preloadFullRepresentation: true "
                 "(a popup made on the first click can keep its first, shorter size)")


def check_dolphin_sidebar_width():
    """dolphin.py's sidebar width against a window state written the way QMainWindow::saveState writes
    it: widened once to space.sidebar_width, a wider one left alone, never twice, and --uninstall puts
    back the width from before unless it was dragged since."""
    import importlib.util
    import struct
    import tempfile
    pal = json.load(open(os.path.join(ROOT, "palette", "my-kde.json"), encoding="utf-8"))
    want = pal["space"]["sidebar_width"]

    def blob(width):
        name = "placesDock".encode("utf-16-be")
        return (struct.pack(">ii", 0xFF, 0) + b"\xfd" + struct.pack(">iiii", 1, 0, width, 800)
                + b"\xfc\x02" + struct.pack(">i", 1) + b"\xfb" + struct.pack(">I", len(name)) + name + b"\x01")

    saved = os.environ.get("XDG_STATE_HOME")
    with tempfile.TemporaryDirectory() as t:
        os.environ["XDG_STATE_HOME"] = t
        try:
            spec = importlib.util.spec_from_file_location("dolphin_t", os.path.join(ROOT, "src", "dolphin", "dolphin.py"))
            d = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(d)
        finally:
            if saved is None:
                os.environ.pop("XDG_STATE_HOME")
            else:
                os.environ["XDG_STATE_HOME"] = saved
        d._running = lambda: False
        layout = os.path.join(t, "layout.json")
        with open(layout, "w") as f:
            json.dump({"sidebar_width": want}, f)
        d.__file__ = layout   # sidebar_width reads layout.json beside the module
        for start, after in ((150, want), (want + 40, want + 40)):
            state = os.path.join(t, "s%d" % start)
            with open(d.STATE_RC, "w") as f:
                f.write("[State]\nState=%s\n" % base64.b64encode(blob(start)).decode())
            d.sidebar_width(state)
            if d._area_width(0) != after:
                fail("dolphin.py: a %d px sidebar became %s, not %d" % (start, d._area_width(0), after))
            d._area_width(0, 300)          # dragged by the user: a second run leaves it
            d.sidebar_width(state)
            if d._area_width(0) != 300:
                fail("dolphin.py: the sidebar width was written again over the user's")
            d._area_width(0, after)
            d._sidebar_width_back(state)
            if d._area_width(0) != start:
                fail("dolphin.py: --uninstall left the sidebar at %s, not %d" % (d._area_width(0), start))


def check_close_icons():
    """window-close is the x in its faint circle (Plasma's notifications, Kirigami's dialog headers
    and Overview draw it on a flat button); window-close-symbolic and the other close names stay the
    plain x, which GTK's title buttons and tab buttons draw their own circle round (2026-12-21)."""
    top = os.path.join(BUILD, "icons")
    themes = [t for t in sorted(os.listdir(top)) if os.path.isdir(os.path.join(top, t, "symbolic"))] if os.path.isdir(top) else []
    if not themes:
        fail("icons: no built icon theme with symbolic glyphs to check the close icons in")
    seen = 0
    for t in themes:
        seen += os.path.exists(os.path.join(top, t, "symbolic", "window-close.svg"))
        for name, round_ in (("window-close", True), ("window-close-symbolic", False), ("dialog-close", False),
                             ("tab-close", False), ("tab-close-symbolic", False)):
            f = os.path.join(top, t, "symbolic", name + ".svg")
            if not os.path.exists(f):
                continue
            has = 'a8 8 0 1 0 16 0' in open(f, encoding="utf-8").read()
            if has != round_:
                fail("icons/%s: %s %s the faint circle" % (t, name, "lacks" if round_ else "has"))
    if seen < 2:
        fail("icons: window-close is in %d built icon theme(s), not both of Ion's" % seen)


def check_accent_picker():
    """src/follow/accent.py, which of our accents a pick in KDE's accent picker means: KDE's ten
    swatches as decided (2026-12-21), every answer one of the palette's accents, greys to graphite,
    other colours by hue, and no answer for what is not a colour."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("accent_t", os.path.join(ROOT, "src", "follow", "accent.py"))
    a = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(a)
    accents = json.load(open(os.path.join(ROOT, "palette", "my-kde.json"), encoding="utf-8"))["accents"]["colors"]
    decided = {"#e93a9a": "pink", "#e93d58": "red", "#e9643a": "orange", "#e8cb2d": "yellow", "#3dd425": "green",
               "#00d3b8": "green", "#3daee9": "blue", "#b875dc": "purple", "#926ee4": "purple", "#686b6f": "graphite"}
    cases = dict(decided)
    cases.update({"#787880": "graphite", "#ffffff": "graphite", "#1a40ff": "blue", "#30d158": "green", "#ff9230": "orange"})
    cases.update({v["dark"]: n for n, v in accents.items()})   # each accent of ours means itself
    for colour, want in cases.items():
        got = a.nearest(colour, accents)
        if got != want:
            fail("accent.py: %s means %s, not %s" % (colour, got, want))
    if a.parse("233,61,88") != "#e93d58" or a.parse("233,61,88,255") != "#e93d58" or a.parse("#E93D58") != "#e93d58":
        fail("accent.py: KConfig's colour forms are not read")
    for bad in ("", "nope", "300,0,0", "1,2", "#12345"):
        if a.parse(bad) is not None:
            fail("accent.py: %r read as a colour" % bad)


def check_aurorae_strokes():
    """Every drawn shape in the window buttons names a stroke that shows in neither renderer: KDE
    copies them for GTK through Qt's SVG generator, which turned "no stroke" into a black one, and
    every GTK3 app's (and Chrome's) window buttons got black glyphs on the dark title bar
    (2026-12-21)."""
    top = os.path.join(BUILD, "aurorae")
    seen = 0
    for theme in sorted(os.listdir(top)) if os.path.isdir(top) else []:
        for kind in ("close", "minimize", "maximize", "restore"):
            f = os.path.join(top, theme, kind + ".svg")
            if not os.path.exists(f):
                continue
            seen += 1
            for el in re.findall(r"<path\b[^>]*>", open(f, encoding="utf-8").read()):
                if 'stroke-opacity="0"' not in el or not re.search(r'stroke-width="0?\.0\d*"', el):
                    fail("aurorae/%s/%s.svg: a glyph path without its invisible stroke: %s" % (theme, kind, el[:80]))
                    break
    if not seen:
        fail("aurorae: no window button SVGs built to check")


def check_chrome_theme():
    """apps.py's Chrome step on made-up profiles: GTK once per profile, a Chrome Web Store theme
    left alone, a later choice of the user's kept, the value from before back on --uninstall, the
    file's private mode (0600) kept, nothing written while the browser runs."""
    import importlib.util
    import tempfile
    saved = os.environ.get("XDG_CONFIG_HOME")
    with tempfile.TemporaryDirectory() as t:
        os.environ["XDG_CONFIG_HOME"] = os.path.join(t, "conf")
        try:
            spec = importlib.util.spec_from_file_location("apps_t", os.path.join(ROOT, "src", "apps", "apps.py"))
            a = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(a)
        finally:
            if saved is None:
                os.environ.pop("XDG_CONFIG_HOME")
            else:
                os.environ["XDG_CONFIG_HOME"] = saved
        a.out = lambda kind, text: None
        state = os.path.join(t, "state")
        plain = os.path.join(t, "conf", "google-chrome", "Default", "Preferences")
        store = os.path.join(t, "conf", "google-chrome", "Profile 1", "Preferences")
        for f, theme in ((plain, {"system_theme": 2}), (store, {"id": "x", "system_theme": 0})):
            os.makedirs(os.path.dirname(f))
            with open(f, "w") as h:
                json.dump({"extensions": {"theme": theme}, "other": [1]}, h)
            os.chmod(f, 0o600)
        theme = lambda f: json.load(open(f))["extensions"]["theme"]
        a.running = lambda n: True
        a.chromium(state)
        if theme(plain) != {"system_theme": 2}:
            fail("apps.py: Chrome's settings were written while it ran")
        a.running = lambda n: False
        a.chromium(state)
        if theme(plain) != {"system_theme": 1} or json.load(open(plain)).get("other") != [1]:
            fail("apps.py: Chrome's profile did not get its GTK theme, or lost other settings")
        if theme(store) != {"id": "x", "system_theme": 0}:
            fail("apps.py: a Chrome Web Store theme was replaced")
        if os.stat(plain).st_mode & 0o777 != 0o600:
            fail("apps.py: Chrome's Preferences lost its private mode")
        d = json.load(open(plain)); d["extensions"]["theme"]["system_theme"] = 0
        json.dump(d, open(plain, "w"))
        a.chromium(state)
        if theme(plain)["system_theme"] != 0:
            fail("apps.py: Chrome's theme was set again over the user's later choice")
        d["extensions"]["theme"]["system_theme"] = 1
        json.dump(d, open(plain, "w"))
        a.restore(state)
        if theme(plain) != {"system_theme": 2}:
            fail("apps.py: --uninstall did not put Chrome's theme back (%s)" % theme(plain))


def check_firefox_theme():
    """apps.py's Firefox step on made-up profiles: the blocks go in once (a second run writes
    nothing), the user's own userChrome.css rules stay, restore takes out only ours, removes the
    files and folder it made, and the preference from prefs.js only where the user had not set it."""
    import importlib.util
    import io
    import tempfile
    from contextlib import redirect_stdout
    css = os.path.join(BUILD, "apps", "firefox", "userChrome.css")
    if not os.path.isfile(css):
        fail("apps: build/apps/firefox/userChrome.css was not built")
        return
    text = open(css, encoding="utf-8").read()
    if text.count("background-image") != 16 or "prefers-color-scheme: light" not in text:
        fail("apps: Firefox's sheet lacks a glyph per button, focus state and variant")
    saved = os.environ.get("XDG_CONFIG_HOME")
    with tempfile.TemporaryDirectory() as t:
        os.environ["XDG_CONFIG_HOME"] = os.path.join(t, "conf")
        try:
            spec = importlib.util.spec_from_file_location("apps_f", os.path.join(ROOT, "src", "apps", "apps.py"))
            a = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(a)
        finally:
            if saved is None:
                os.environ.pop("XDG_CONFIG_HOME")
            else:
                os.environ["XDG_CONFIG_HOME"] = saved
        a.FIREFOXES = [os.path.join(t, "ff")]
        a.running = lambda n: False
        pref = 'user_pref("%s", true);\n' % a.FIREFOX_PREF
        mine = "/* the user's own */\n#nav-bar { opacity: 1 }\n"
        os.makedirs(os.path.join(t, "ff", "p1", "chrome"))
        os.makedirs(os.path.join(t, "ff", "p2"))
        with open(os.path.join(t, "ff", "profiles.ini"), "w") as f:
            f.write("[Profile0]\nIsRelative=1\nPath=p1\n\n[Profile1]\nIsRelative=1\nPath=p2\n")
        with open(os.path.join(t, "ff", "p1", "prefs.js"), "w") as f:
            f.write("// prefs\n" + pref)                      # the user had turned it on
        with open(os.path.join(t, "ff", "p1", "chrome", "userChrome.css"), "w") as f:
            f.write(mine)
        with open(os.path.join(t, "ff", "p2", "prefs.js"), "w") as f:
            f.write("// prefs\n")
        state = os.path.join(t, "state")
        with redirect_stdout(io.StringIO()):
            a.firefox(state, css)
        p1 = open(os.path.join(t, "ff", "p1", "chrome", "userChrome.css")).read()
        if not p1.startswith(mine) or a.CSS_BEGIN not in p1:
            fail("apps.py: Firefox's userChrome.css block replaced the user's rules")
        with redirect_stdout(io.StringIO()) as again:
            a.firefox(state, css)
        if again.getvalue():
            fail("apps.py: a second Firefox run wrote again: %s" % again.getvalue().strip())
        with open(os.path.join(t, "ff", "p2", "prefs.js"), "a") as f:
            f.write(pref)                                      # what Firefox copies from user.js
        with redirect_stdout(io.StringIO()):
            a.restore(state)
        if open(os.path.join(t, "ff", "p1", "chrome", "userChrome.css")).read() != mine:
            fail("apps.py: restore did not leave the user's userChrome.css as it was")
        if pref not in open(os.path.join(t, "ff", "p1", "prefs.js")).read():
            fail("apps.py: restore took out a preference the user had set")
        if pref in open(os.path.join(t, "ff", "p2", "prefs.js")).read():
            fail("apps.py: restore left the preference it brought in")
        for left in ("p1/user.js", "p2/user.js", "p2/chrome"):
            if os.path.exists(os.path.join(t, "ff", left)):
                fail("apps.py: restore left %s behind" % left)


def check_plasma_widgets():
    """Plasma falls back to Breeze for any widget SVG a style does not ship, and Breeze's draw in the
    highlight colour or with lines. Two that slipped through: the Global Menu's titles on the bar
    (widgets/menubaritem, Breeze's full-height highlight block) and KRunner's group separator
    (widgets/line, a visible groove). Each style must ship both, the menu titles with every state
    Plasma asks for and no highlight colour, the line with nothing visible."""
    pieces = ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")
    top = os.path.join(BUILD, "plasma-style")
    for style in sorted(os.listdir(top)) if os.path.isdir(top) else []:
        widgets = os.path.join(top, style, "widgets")
        menu = os.path.join(widgets, "menubaritem.svg")
        if not os.path.exists(menu):
            fail("plasma-style/%s: no widgets/menubaritem.svg, the bar's app menus fall back to Breeze" % style)
        else:
            doc = xml.dom.minidom.parse(menu)
            ids = {e.getAttribute("id") for tag in ("g", "rect") for e in doc.getElementsByTagName(tag)}
            for prefix in ("normal", "hover", "pressed"):
                missing = [p for p in pieces if "%s-%s" % (prefix, p) not in ids]
                missing += ["hint-%s-margin" % m for m in ("top", "left", "right", "bottom")
                            if "%s-hint-%s-margin" % (prefix, m) not in ids]
                if missing:
                    fail("plasma-style/%s/widgets/menubaritem.svg: %s lacks %s" % (style, prefix, ", ".join(missing)))
            if any(e.getAttribute("class") == "ColorScheme-Highlight"
                   for tag in ("rect", "path") for e in doc.getElementsByTagName(tag)):
                fail("plasma-style/%s/widgets/menubaritem.svg: uses the highlight colour, not the one hover" % style)
        line = os.path.join(widgets, "line.svg")
        if not os.path.exists(line):
            fail("plasma-style/%s: no widgets/line.svg, Plasma draws Breeze's separator" % style)
        else:
            for e in xml.dom.minidom.parse(line).getElementsByTagName("rect"):
                if e.getAttribute("fill-opacity") != "0":
                    fail("plasma-style/%s/widgets/line.svg: draws a visible line" % style)


def check_klipper_held():
    """Klipper (the clipboard's history, Meta+V) runs only while an object of its QML module holds it
    in plasmashell. The tray's clipboard widget did, and the Control Center took its place: if the
    Control Center stops loading its KlipperInterface, the history stops recording with no error."""
    ui = os.path.join(BUILD, "plasmoids", "org.mykde.controlcenter", "contents", "ui")
    if not os.path.isdir(ui):
        return
    holder = os.path.join(ui, "Klipper.qml")
    main = open(os.path.join(ui, "main.qml"), encoding="utf-8").read()
    if not os.path.exists(holder) or "KlipperInterface" not in open(holder, encoding="utf-8").read():
        fail("Control Center: Klipper.qml no longer holds a KlipperInterface, the clipboard's history stops")
    elif not re.search(r'Loader\s*{\s*source:\s*"Klipper\.qml"', main):
        fail("Control Center: main.qml no longer loads Klipper.qml at its root, the clipboard's history stops")
    # the apps in the background: listed, and kept out of the tray so its arrow never comes back; it
    # must run at the root (while the popup is closed) and only ever take back what it put there
    bg = os.path.join(ui, "Background.qml")
    src = open(bg, encoding="utf-8").read() if os.path.exists(bg) else ""
    if not re.search(r'Loader\s*{\s*id:\s*background;\s*source:\s*"Background\.qml"', main):
        fail("Control Center: main.qml no longer loads Background.qml at its root, the tray's arrow comes back")
    elif "StatusNotifierModel" not in src or "myKdeHiddenPassive" not in src:
        fail("Control Center: Background.qml no longer reads the tray's items or notes what it hid (myKdeHiddenPassive)")


def check_ion():
    # Ion's own rules (tools/ion.py check): names drawn once, only what QtSvg draws, symbolic icons
    # coloured only through the colour scheme, every glyph measured into its box
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "ion.py"), "check"], capture_output=True, text=True)
    if r.returncode:
        for line in (r.stdout + r.stderr).strip().splitlines():
            fail(line)


def check_place_glyphs():
    # every place dolphin.py turns into a -symbolic name must be one Ion draws, or the sidebar falls
    # back to the coloured folder (it did, 2026-12-21, before Ion drew them)
    import importlib.util
    spec = importlib.util.spec_from_file_location("dolphin_helper", os.path.join(ROOT, "src", "dolphin", "dolphin.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    r = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'src/ion'); import core; core.load_all(); "
                        "print(json.dumps(sorted(n for v in core.SYMBOLIC.values() for n in v['names'])))"],
                       capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        fail("could not list Ion's symbolic names: " + r.stderr.strip())
        return
    drawn = set(json.loads(r.stdout))
    drawn |= {n + "-symbolic" for n in drawn if not n.endswith("-symbolic")}
    for name in sorted(mod.PLACE_ICONS):
        if name + "-symbolic" not in drawn:
            fail("src/dolphin/dolphin.py: the place icon %s-symbolic is not drawn by Ion" % name)
    if "user-trash-symbolic-full" not in drawn:
        fail("Ion draws no user-trash-symbolic-full, the name KIO asks for a full trash")


def check_no_leftovers():
    # A full build holds only what the sources and the palette make today: install.sh installs what
    # build/ holds, and a stale build/ put the removed dock's widgets back (2026-12-21). A file
    # planted before the build must be gone after it.
    stray = os.path.join(BUILD, "plasmoids", "org.mykde.check-leftover")
    os.makedirs(stray, exist_ok=True)
    open(os.path.join(stray, "metadata.json"), "w").write("{}")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build.py")], capture_output=True, text=True)
    if r.returncode != 0:
        fail("tools/build.py failed:\n" + r.stdout + r.stderr)
    elif os.path.exists(stray):
        fail("a full build kept a file it did not make (build/plasmoids/org.mykde.check-leftover)")
    if os.path.exists(stray):
        shutil.rmtree(stray)
    made = sorted(os.listdir(os.path.join(BUILD, "plasmoids"))) if os.path.isdir(os.path.join(BUILD, "plasmoids")) else []
    src = sorted(d for d in os.listdir(os.path.join(ROOT, "src", "plasmoids")) if not d.startswith("_"))
    if made != src:
        fail("build/plasmoids (%s) is not src/plasmoids (%s)" % (", ".join(made), ", ".join(src)))


def check_tab_close():
    # One tab close everywhere (2026-12-21, the user): a small x in a faint circle. Each toolkit gets it
    # its own way, and each way had a trap found live; these keep them from coming back.
    import glob
    sys.path.insert(0, os.path.join(ROOT, "src", "ion"))
    import sym_status_kit
    x, width = sym_status_kit.BUTTON_CLOSE_X, sym_status_kit.BUTTON_CLOSE_WIDTH
    # Union draws the close icon over the whole button and ignores icon-size: it must name Ion's small x
    for f in glob.glob(os.path.join(BUILD, "union", "*", "contents", "css", "overrides.css")):
        css = open(f).read()
        # the rule nests in tabbutton { ... }: its own declarations run up to its first nested block
        m = re.search(r"\btabbutton\s*\{.*?&\s*>\s*closebutton\s*\{([^{}]*)", css, re.S)
        if not m or 'icon-name: "my-kde-button-close-symbolic"' not in m.group(1):
            fail("%s: a tab's close button does not use Ion's my-kde-button-close (Union draws the icon over "
                 "the whole button, so window-close fills the circle)" % os.path.relpath(f, ROOT))
    # Konsole's tabs are Union's: a style sheet of its own is read only when Konsole starts, so a
    # dark/light switch left open windows with the other variant's tab bar (2026-12-23, the user)
    if glob.glob(os.path.join(BUILD, "konsole", "*.css")):
        fail("konsole: a tab style sheet is built again; open windows would not follow a dark/light switch")
    with open(os.path.join(ROOT, "install.sh"), encoding="utf-8") as f:
        if 'setcfg konsolerc TabBar TabBarUseUserStyleSheet "false"' not in f.read():
            fail("install.sh: Konsole's own tab style sheet is not turned off")
    # GTK cannot swap the icon: it scales the app's own x to the same span, from the same numbers
    xs = [float(v) for v in x.replace("M", " ").split()[0::2]]
    want = "scale(%g)" % round((max(xs) - min(xs) + width) / 16, 4)
    for f in glob.glob(os.path.join(BUILD, "gtk", "*.css")):
        css = open(f).read()
        if "tab button" not in css or want not in css:
            fail("%s: a tab's close x is not scaled to Ion's my-kde-button-close (%s)" % (os.path.relpath(f, ROOT), want))


def check_icon_slots():
    # The tray's 22 px slot folders must be Fixed: as Scalable 22..22, GTK (which compares the unscaled
    # size with MaxSize x Scale) took them for 22 to 44 px at scale 2, and GTK3 apps on a 1.5x screen
    # drew every 16 px icon as a 22 px slot (2026-12-21)
    import configparser
    import glob
    for f in glob.glob(os.path.join(BUILD, "icons", "*", "index.theme")):
        ini = configparser.ConfigParser(interpolation=None)
        ini.optionxform = str
        ini.read(f)
        for sec in ini.sections():
            d = ini[sec]
            if d.get("Type") == "Scalable" and d.get("MinSize") and d.get("MinSize") == d.get("MaxSize"):
                fail("%s [%s]: a Scalable folder of one size; write it Type=Fixed" % (os.path.relpath(f, ROOT), sec))


def check_vscode_settings():
    # vscode.py sets its three keys and puts back exactly what was there (a key the user had, a key
    # that was not there), in a throwaway config folder
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        conf, state = os.path.join(tmp, "conf"), os.path.join(tmp, "state")
        user = os.path.join(conf, "Code", "User")
        os.makedirs(user)
        before = {"window.menuStyle": "native", "editor.fontSize": 13}
        with open(os.path.join(user, "settings.json"), "w") as f:
            json.dump(before, f)
        env = dict(os.environ, XDG_CONFIG_HOME=conf)
        tool = os.path.join(ROOT, "src", "vscode", "vscode.py")
        r = subprocess.run([sys.executable, tool, "apply", state, "code", "My KDE Dark Blue"], capture_output=True, text=True, env=env)
        got = json.load(open(os.path.join(user, "settings.json")))
        want = {"workbench.colorTheme": "My KDE Dark Blue", "window.titleBarStyle": "native", "window.menuStyle": "custom"}
        if r.returncode or r.stdout.strip() != "set" or any(got.get(k) != v for k, v in want.items()) or got.get("editor.fontSize") != 13:
            fail("src/vscode/vscode.py apply: %r -> %r (%s)" % (before, got, r.stdout.strip() or r.stderr.strip()))
        subprocess.run([sys.executable, tool, "restore", state], capture_output=True, text=True, env=env)
        back = json.load(open(os.path.join(user, "settings.json")))
        if back != before:
            fail("src/vscode/vscode.py restore: %r came back as %r" % (before, back))
    conf_line = open(os.path.join(ROOT, "src", "bar", "electron-menu.conf")).read()
    if not re.search(r"^ELECTRON_FORCE_WINDOW_MENU_BAR=1$", conf_line, re.M):
        fail("src/bar/electron-menu.conf: no ELECTRON_FORCE_WINDOW_MENU_BAR=1 (Electron apps lose their menus with the Global Menu)")


def install_function(name):
    """One function of install.sh, as bash text (install.sh runs its main flow when sourced)."""
    text = open(os.path.join(ROOT, "install.sh"), encoding="utf-8").read()
    m = re.search(r"^%s\(\) \{\n.*?^\}\n" % re.escape(name), text, re.M | re.S)
    if not m:
        fail("install.sh: no function %s" % name)
        return ""
    return m.group(0)


def check_system_paths():
    # --system runs as root: it copies only our icon themes (the user's own hicolor once went to
    # /usr/local/share and its removal emptied that folder), and root replaces only paths under the
    # login screen's folders, never climbing out
    take = ["my-kde-ion", "my-kde-ion-light", "my-kde-symbolic", "Yaru", "Yaru-blue", "Yaru-blue-dark"]
    skip = ["breeze", "breeze-dark", "hicolor", "Humanity", "..", "my-kde/..", "", "Yaru/../x", "default"]
    good = ["plasma/desktoptheme/my-kde", "fonts/my-kde", "color-schemes/my-kde.colors", "icons/my-kde",
            "icons/Yaru-blue", "icons/my-kde-macos", "union/styles/my-kde-light"]
    bad = ["", "/etc", "../etc", "icons/..", "icons", "fonts/", "plasma", "icons/hicolor", "icons/hicolor/48x48",
           "icons/breeze-dark", "icons/default", "color-schemes/x", "fonts//x", "icons/my-kde/../../x"]
    script = install_function("own_icon_theme") + install_function("sys_rel_ok")
    script += 'for x in "$@"; do case "$x" in T:*) own_icon_theme "${x#T:}" && echo "T:${x#T:}";; R:*) sys_rel_ok "${x#R:}" && echo "R:${x#R:}";; esac; done; true'
    args = ["T:" + x for x in take + skip] + ["R:" + x for x in good + bad]
    r = subprocess.run(["bash", "-c", script, "check"] + args, capture_output=True, text=True)
    passed = set(r.stdout.split("\n")) - {""}
    want = {"T:" + x for x in take} | {"R:" + x for x in good}
    if passed != want:
        fail("install.sh --system's path checks: passed %s, wanted %s" % (sorted(passed - want), sorted(want - passed)))


def check_panel_order():
    # panel_order.py: each section's myKdeOrder becomes its AppletOrder and goes, also when an
    # earlier section gains its AppletOrder line (it dropped another section's line before)
    sys.path.insert(0, os.path.join(ROOT, "src", "bar"))
    import panel_order
    before = "\n".join([
        "[Containments][1][General]", "foo=1", "myKdeOrder=3;2",
        "[Containments][2][General]", "AppletOrder=9;8", "keep=yes", "myKdeOrder=8;9",
        "[Containments][3][General]", "AppletOrder=1;2", "",
    ])
    want = "\n".join([
        "[Containments][1][General]", "AppletOrder=3;2", "foo=1",
        "[Containments][2][General]", "AppletOrder=8;9", "keep=yes",
        "[Containments][3][General]", "AppletOrder=1;2", "",
    ])
    got, changed = panel_order.reorder(before)
    if got != want or not changed:
        fail("src/bar/panel_order.py: wrong order written:\n" + got)
    if panel_order.reorder(want) != (want, False):
        fail("src/bar/panel_order.py: changes a file with no myKdeOrder")


def check_safe_write():
    # src/common/safe_write.py: the old file whole when a write fails half-way, the mode kept, no
    # temp file left, and a copy that is a new inode (a running IDE keeps its mapped plugin jar)
    import tempfile
    sys.path.insert(0, os.path.join(ROOT, "src", "common"))
    import safe_write
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "f.txt")
        with open(path, "w") as f:
            f.write("old\n")
        os.chmod(path, 0o600)
        try:
            safe_write.write_text(path, object())  # not text: fails inside the write
        except TypeError:
            pass
        if open(path).read() != "old\n" or os.listdir(tmp) != ["f.txt"]:
            fail("src/common/safe_write.py: a failed write changed the file or left %s" % os.listdir(tmp))
        safe_write.write_text(path, "new\n")
        if open(path).read() != "new\n" or os.stat(path).st_mode & 0o777 != 0o600:
            fail("src/common/safe_write.py: write_text lost the text or the mode")
        src = os.path.join(tmp, "src.bin")
        with open(src, "wb") as f:
            f.write(b"jar")
        dst = os.path.join(tmp, "dst.bin")
        with open(dst, "wb") as f:
            f.write(b"old jar")
        before = os.stat(dst).st_ino
        safe_write.copy_file(src, dst)
        if open(dst, "rb").read() != b"jar" or os.stat(dst).st_ino == before:
            fail("src/common/safe_write.py: copy_file rewrote the old file in place")
        if sorted(os.listdir(tmp)) != ["dst.bin", "f.txt", "src.bin"]:
            fail("src/common/safe_write.py: temp files left: %s" % os.listdir(tmp))


def check_install_tree():
    # install.sh's install_tree: a new copy swapped in whole (folder and file), nothing left beside
    # it, and nothing rewritten when unchanged
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        script = ('DRY_RUN=0; HOME=/nonexistent; CHANGED=0; step() { :; }; record() { :; }; die() { echo "die $*"; exit 1; }\n'
                  'run() { "$@"; }\n' + install_function("install_tree") +
                  'set -e; install_tree "$1" "$2"; echo "changed=$CHANGED"')
        def tree(base, files):
            for rel, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(base, rel)), exist_ok=True)
                with open(os.path.join(base, rel), "w") as f:
                    f.write(text)
        def read(base):
            out = {}
            for d, _, fs in os.walk(base):
                for n in fs:
                    out[os.path.relpath(os.path.join(d, n), base)] = open(os.path.join(d, n)).read()
            return out
        tree(os.path.join(tmp, "src"), {"a": "1", "sub/b": "2"})
        tree(os.path.join(tmp, "dst", "pkg"), {"a": "0", "gone": "x"})
        with open(os.path.join(tmp, "one.src"), "w") as f:
            f.write("new")
        with open(os.path.join(tmp, "dst", "one"), "w") as f:
            f.write("old")
        cases = [(os.path.join(tmp, "src"), os.path.join(tmp, "dst", "pkg"), "changed=1"),
                 (os.path.join(tmp, "src"), os.path.join(tmp, "dst", "pkg"), "changed=0"),
                 (os.path.join(tmp, "src"), os.path.join(tmp, "dst", "fresh"), "changed=1"),
                 (os.path.join(tmp, "one.src"), os.path.join(tmp, "dst", "one"), "changed=1")]
        for src, dst, want in cases:
            r = subprocess.run(["bash", "-c", script, "t", src, dst], capture_output=True, text=True)
            if r.stdout.strip() != want:
                fail("install.sh install_tree %s -> %s: %s (wanted %s)" % (os.path.basename(src), os.path.basename(dst), (r.stdout + r.stderr).strip(), want))
        if read(os.path.join(tmp, "dst", "pkg")) != {"a": "1", "sub/b": "2"} or read(os.path.join(tmp, "dst", "fresh")) != {"a": "1", "sub/b": "2"}:
            fail("install.sh install_tree: the folder is not the new copy")
        if open(os.path.join(tmp, "dst", "one")).read() != "new":
            fail("install.sh install_tree: the file is not the new copy")
        if sorted(os.listdir(os.path.join(tmp, "dst"))) != ["fresh", "one", "pkg"]:
            fail("install.sh install_tree: left beside the target: %s" % sorted(os.listdir(os.path.join(tmp, "dst"))))


def check_duplicate_keys():
    # a dict literal naming one key twice keeps the last silently: VS Code's selected menu item
    # got the text colour over the accent row that way (2.89:1 in the light variant)
    import ast
    for base in (os.path.join(ROOT, "tools"), os.path.join(ROOT, "src")):
        for d, _, files in os.walk(base):
            for n in files:
                if not n.endswith(".py"):
                    continue
                path = os.path.join(d, n)
                try:
                    tree = ast.parse(open(path, encoding="utf-8").read(), path)
                except SyntaxError as e:
                    fail("%s: %s" % (os.path.relpath(path, ROOT), e))
                    continue
                for node in ast.walk(tree):
                    if isinstance(node, ast.Dict):
                        seen = set()
                        for k in node.keys:
                            if isinstance(k, ast.Constant):
                                if k.value in seen:
                                    fail("%s:%d: key %r written twice in one dict" % (os.path.relpath(path, ROOT), k.lineno, k.value))
                                seen.add(k.value)


def check_symbolic_sheets():
    # every symbolic icon's style sheet names its own variant's text colour: GTK draws a plain name
    # (document-open, not -symbolic) as written, and the light themes drew it in the dark #e0e0e0
    import build as b
    sheet = re.compile(r"\.ColorScheme-Text \{ color: (#[0-9a-f]{6}); \}")
    icons = os.path.join(ROOT, "build", "icons")
    for theme in sorted(os.listdir(icons)):
        d = os.path.join(icons, theme, "symbolic")
        if not os.path.isdir(d) or not theme.startswith("my-kde"):
            continue
        variant = "light" if theme == "my-kde-ion-light" or theme.startswith("my-kde-light") else "dark"
        want = b.load_palette(variant)["colors"]["fg"]
        wrong = []
        for n in sorted(os.listdir(d)):
            if n.endswith(".svg"):
                m = sheet.search(open(os.path.join(d, n), encoding="utf-8").read())
                if m and m.group(1) != want:
                    wrong.append(n)
        if wrong:
            fail("build/icons/%s: %d symbolic icons name another variant's text colour (%s...), not %s"
                 % (theme, len(wrong), ", ".join(wrong[:3]), want))


def check_editor_comments():
    # code comments are read all day: 4.5:1 on the editor's ground in every editor theme we build
    import glob
    for path in sorted(glob.glob(os.path.join(ROOT, "build", "kate", "*.theme"))):
        d = json.load(open(path, encoding="utf-8"))
        bg, fg = d["editor-colors"]["BackgroundColor"], d["text-styles"]["Comment"]["text-color"]
        if contrast(fg, bg) < 4.5:
            fail("%s: comments %s on %s read %.2f:1, under 4.5" % (os.path.relpath(path, ROOT), fg, bg, contrast(fg, bg)))
    for path in sorted(glob.glob(os.path.join(ROOT, "build", "vscode", "extension", "themes", "*.json"))):
        d = json.load(open(path, encoding="utf-8"))
        bg = d["colors"]["editor.background"]
        for t in d["tokenColors"]:
            if "comment" in t.get("scope", []):
                fg = t["settings"]["foreground"]
                if contrast(fg, bg) < 4.5:
                    fail("%s: comments %s on %s read %.2f:1, under 4.5" % (os.path.relpath(path, ROOT), fg, bg, contrast(fg, bg)))


def check_filled_buttons():
    # text on a filled control reads at 4.5:1 in every built theme: VS Code's buttons and selected
    # menu row, JetBrains' accent fills under text-over-accent, libadwaita's suggested buttons
    import glob
    def need(where, fg, bg):
        if contrast(fg[:7], bg[:7]) < 4.5:
            fail("%s: %s on %s reads %.2f:1, under 4.5" % (where, fg, bg, contrast(fg[:7], bg[:7])))
    for path in sorted(glob.glob(os.path.join(ROOT, "build", "vscode", "extension", "themes", "*.json"))):
        c = json.load(open(path, encoding="utf-8"))["colors"]
        where = os.path.relpath(path, ROOT)
        need(where + " button", c["button.foreground"], c["button.background"])
        need(where + " button hovered", c["button.foreground"], c["button.hoverBackground"])
        need(where + " selected menu item", c["menu.selectionForeground"], c["menu.selectionBackground"])
    for path in sorted(glob.glob(os.path.join(ROOT, "build", "jetbrains", "plugin", "themes", "*.theme.json"))):
        c = json.load(open(path, encoding="utf-8"))["colors"]
        for k in ("accent-brand-bg", "accent-error-bg", "accent-warning-bg", "accent-success-bg", "accent-neutral-bg"):
            need("%s %s" % (os.path.relpath(path, ROOT), k), c["text-over-accent"], c[k])
    for path in sorted(glob.glob(os.path.join(ROOT, "build", "gtk", "*.css"))):
        text = open(path, encoding="utf-8").read()
        bg = re.search(r"--accent-bg-color: (#[0-9a-f]{6});", text)
        fg = re.search(r"--accent-fg-color: (#[0-9a-f]{6});", text)
        if bg and fg:
            need(os.path.relpath(path, ROOT) + " suggested button", fg.group(1), bg.group(1))


def check_selection_status():
    # the status colours KDE writes on a selected row read on it (the light green read 1.0:1 on the
    # blue row), in every built colour scheme
    import glob
    for path in sorted(glob.glob(os.path.join(ROOT, "build", "color-schemes", "*.colors"))
                       + glob.glob(os.path.join(ROOT, "build", "plasma-style", "*", "colors"))):
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        cp.optionxform = str
        cp.read(path, encoding="utf-8")
        if not cp.has_section("Colors:Selection"):
            continue
        g = cp["Colors:Selection"]
        hexof = lambda v: "#%02x%02x%02x" % tuple(int(x) for x in v.split(",")[:3])
        bg = hexof(g["BackgroundNormal"])
        for k in ("ForegroundNegative", "ForegroundNeutral", "ForegroundPositive", "ForegroundNormal"):
            fg = hexof(g[k])
            if contrast(fg, bg) < 4.5:
                fail("%s [Colors:Selection] %s %s on %s reads %.2f:1, under 4.5" % (os.path.relpath(path, ROOT), k, fg, bg, contrast(fg, bg)))


def main():
    check_palette()
    check_contrast()
    check_sources()
    check_wallpaper()
    check_cursors()
    check_decoration_refresh()
    check_ion()
    check_place_glyphs()
    check_vscode_settings()
    check_system_paths()
    check_panel_order()
    check_safe_write()
    check_install_tree()
    check_duplicate_keys()
    check_qml_tests()
    check_control_center_preload()
    check_dolphin_sidebar_width()
    check_accent_picker()
    check_chrome_theme()
    check_tray_layout()
    first = build()
    if first is not None:
        second = build()
        if second is not None and first != second:
            changed = sorted(k for k in set(first) | set(second) if first.get(k) != second.get(k))
            fail("build is not deterministic, these differ between two runs: " + ", ".join(changed[:10]))
        check_output()
        check_plasma_widgets()
        check_klipper_held()
        check_cursor_output()
        check_tab_close()
        check_icon_slots()
        check_symbolic_sheets()
        check_close_icons()
        check_aurorae_strokes()
        check_folders_and_status()
        check_task_bar()
        check_gtk_follows()
        check_union_follows()
        check_button_corner()
        check_firefox_theme()
        check_editor_comments()
        check_filled_buttons()
        check_selection_status()
        check_no_leftovers()
    if problems:
        print("check: %d problem(s)" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("check: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
