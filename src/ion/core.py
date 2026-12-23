"""Ion: the theme's own icon set, drawn in code (standard library only).

Every icon is drawn here from the palette's "icons" tokens; no colour is written by hand (check.py).
Two kinds of icon, two rule sets (docs/DESIGN.md, Icons):

App icons, 128 canvas
  - ONE frame for every app, KDE's and everyone else's: a rounded square, corner 22, graphite in the
    dark variant, porcelain in the light one. Only the inside changes.
  - The frame is drawn at 8..120 on the 128 canvas. Round it the file keeps palette.icons.shadow's
    margin (6) for a soft shadow, as macOS's icons (2026-12-21, the user, after the frame read 1.02:1
    on the light window and 1.06:1 on the dark bar); from 2026-12-16 it had no margin at all, "zero to
    zero", and only its glass edge parted it from the ground.
  - Light comes from the top left, where the wallpaper's glow is. Every object gets the same
    volume layer (vol): light along the top, a little shade at the foot.
  - One ion: each icon has exactly one lit part (halo + lit), in one of palette.icons.ions.
  - Keylines: the inside sits on one of four shapes: landscape 80x64 (24..104, 32..96),
    portrait 64x80 (32..96, 24..104), square 72 (28..100), circle 80 (24..104).
  - Main edges on multiples of 4 (counted from the frame's corner at 8), a 28-cell grid: whole
    pixels at 28, 56 and 112 px; at 32 px and below the small cut's thicker parts carry the sharpness.
  - At 32 px and below an icon may give a simpler cut (small=True): fewer lines, thicker strokes.

Symbolic icons, 16 grid
  - A filled body in the text colour with the same top light (sym_body), strokes 1.6, round ends.
  - Colour only where it carries state, through KDE's colour scheme classes, never fixed colours:
    ActiveText, the accent (on, strength; KDE's Highlight is the selection tint, a dark blue in this
    theme, so it is not used), PositiveText (charge), NeutralText (waiting), NegativeText (unread,
    error). KDE swaps them per variant and for a selected row, so one file serves every case.
  - THE BOX: every glyph's drawn bounds are fitted so its long side is exactly LIVE (16) units, the
    whole icon, and it sits in the middle (the user, 2026-12-16: equal from top, bottom, left and
    right, and no empty margin round it, "zero to zero"). The bounds
    are measured with KDE's own renderer by tools/ion.py measure and kept in bounds.json.

Only what QtSvg draws: paths, rects, circles, linear and radial gradients, opacity, transforms.
No filters, masks, clip paths, images or text.

Register drawings with @app / @symbolic; each names the icon names it answers for.
"""

import hashlib
import json
import os
import re

from knockout import knock_out
from outline import fill_strokes

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PALETTE = json.load(open(os.path.join(ROOT, "palette", "my-kde.json"), encoding="utf-8"))
TOK = PALETTE["icons"]
WHITE, BLACK = TOK["white"], TOK["black"]
ION = TOK["ions"]
LIVE = 16.0
SHADOW = TOK["shadow"]
_M = SHADOW["margin"]
RIM_OPACITY = {"graphite": .7, "porcelain": .45}   # the rim's stroke over the frame (tools/ion.py check measures it)
APP_VIEWBOX = "%g %g %g %g" % (8 - _M, 8 - _M, 112 + 2 * _M, 112 + 2 * _M)
BOUNDS_FILE = os.path.join(HERE, "bounds.json")

APPS = {}       # key -> dict(names, draw, group)
ITEMS = {}      # key -> dict(names, draw, group, context): folders and file types, no app frame
SYMBOLIC = {}   # key -> dict(names, draw, group)


def _register(table, key, names, group, fn):
    if key in table:
        raise ValueError("ion: %s registered twice" % key)
    table[key] = dict(names=list(names), draw=fn, group=group)
    return fn


def app(key, names, group="apps"):
    """@app("dolphin", ["system-file-manager", "org.kde.dolphin"]) def draw(d, small): ..."""
    return lambda fn: _register(APPS, key, names, group, fn)


def item(key, names, context, group=None):
    """@item("folder", ["folder"], "places") def draw(d, small): ... A full-colour icon with no app frame:
    places (folders, drives) and mimetypes (file types). It is its own object, drawn in the frame's
    materials and light on the 128 canvas, and fills it edge to edge (no margin) on its long side."""
    if context not in ("places", "mimetypes", "devices", "categories"):
        raise ValueError("ion: item %s: unknown context %s" % (key, context))
    fn_reg = lambda fn: _register(ITEMS, key, names, group or context, fn)
    def deco(fn):
        fn_reg(fn)
        ITEMS[key]["context"] = context
        return fn
    return deco


def symbolic(key, names, group="status"):
    """@symbolic("audio-volume-high", ["audio-volume-high"]) def draw(s): ..."""
    return lambda fn: _register(SYMBOLIC, key, names, group, fn)


def hx(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def mix(a, b, t):
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(hx(a), hx(b)))


def rr(x, y, w, h, r):
    """a rounded rectangle as a path"""
    r = min(r, w / 2, h / 2)
    return ("M%g %gh%ga%g %g 0 0 1 %g %gv%ga%g %g 0 0 1 %g %gh%ga%g %g 0 0 1 %g %gv%ga%g %g 0 0 1 %g %gz"
            % (x + r, y, w - 2 * r, r, r, r, r, h - 2 * r, r, r, -r, r, -(w - 2 * r), r, r, -r, -r, -(h - 2 * r), r, r, r, -r))


class Doc:
    """an SVG being drawn: gradients go to defs with ids unique in the file"""

    def __init__(self):
        self.defs, self.body, self.n = [], [], 0

    def gid(self):
        self.n += 1
        return "g%d" % self.n

    def lin(self, stops, x2=0, y2=1):
        i = self.gid()
        self.defs.append('<linearGradient id="%s" x1="0" y1="0" x2="%s" y2="%s">%s</linearGradient>' % (
            i, x2, y2, "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % s for s in stops)))
        return "url(#%s)" % i

    def rad(self, cx, cy, r, stops):
        i = self.gid()
        self.defs.append('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse">%s</radialGradient>' % (
            i, cx, cy, r, "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % s for s in stops)))
        return "url(#%s)" % i

    def two(self, a, b):
        return self.lin([(0, a, 1), (1, b, 1)])

    def add(self, s):
        self.body.append(s)

    def path(self, d, fill, extra=""):
        self.add('<path d="%s" fill="%s"%s/>' % (d, fill, extra))

    def stroke(self, d, paint, width, extra=""):
        self.add('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"%s/>'
                 % (d, paint, width, extra))


class AppDoc(Doc):
    """an app icon on the 128 canvas, in one material (graphite or porcelain)"""

    def __init__(self, material):
        super().__init__()
        self.material = material
        self.porc = material == "porcelain"
        self.m = TOK[material]

    # --- the frame, the same for every app
    def frame(self):
        """one flat tone, an even edge all round (2026-12-16, option B, the user's pick: a lit top
        over a near-black foot lost the frame's lower edge on the dock and the icons read low), and
        over it glass (the same day, option D, "belirgin cam"): a reflection on the upper part that
        ends in a soft curve, and a light edge brighter at the top; neither darkens the foot"""
        m = self.m
        sh, a = SHADOW, SHADOW[self.material]
        for k in range(sh["spread"], 0, -1):          # outermost first; each ring adds to the ones inside it
            self.add('<path d="%s" fill="%s" fill-opacity="%s"/>' % (rr(8 - k, 8 - k + sh["offset"], 112 + 2 * k, 112 + 2 * k, 22 + k), BLACK, a))
        T = rr(8, 8, 112, 112, 22)
        line = rr(8.5, 8.5, 111, 111, 21.5)
        edge = rr(9.5, 9.5, 109, 109, 20.5)
        self.path(T, m["frame"])
        self.add('<path d="%s" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="1"/>' % (line, m["rim"], RIM_OPACITY[self.material]))
        self.add('<path d="%s" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="1"/>' % (edge, WHITE, ".6" if self.porc else ".1"))
        k = .6 if self.porc else 1                       # white on porcelain needs less to read the same
        self.path("M8 30a22 22 0 0 1 22-22h68a22 22 0 0 1 22 22v18c-18 8-38 11-56 11s-38-3-56-11z",
                  self.lin([(0, WHITE, .13 * k), (1, WHITE, .13 * k * .25)]))
        self.add('<path d="%s" fill="none" stroke="%s" stroke-width="1.2"/>' % (edge, self.lin([(0, WHITE, .42 * k), (1, WHITE, .16 * k)])))

    # --- materials
    def lit(self, ion):
        h = ION.get(ion, ion)
        return self.two(mix(h, WHITE, .3), mix(h, BLACK, .1))

    def deep(self, ion, t=.45):
        return mix(ION.get(ion, ion), BLACK, t)

    def light(self, ion, t=.2):
        return mix(ION.get(ion, ion), WHITE, t)

    def silver(self):
        return self.two(self.m["silver_top"], self.m["silver_bottom"])

    def paper(self):
        return self.two(self.m["paper_top"], self.m["paper_bottom"])

    def key(self):
        return self.two(self.m["key_top"], self.m["key_bottom"])

    def metal(self):
        return self.two(self.m["metal_top"], self.m["metal_bottom"])

    def screen(self):
        return self.two(self.m["screen_top"], self.m["screen_bottom"])

    # --- the one light
    def halo(self, cx, cy, r, ion, o=.42):
        h = ION.get(ion, ion)
        if self.porc:
            o *= .55
        self.add('<circle cx="%g" cy="%g" r="%g" fill="%s"/>' % (cx, cy, r, self.rad(cx, cy, r, [(0, h, o), (.5, h, o * .38), (1, h, 0)])))

    # --- volume, the same light on every object
    def vol(self, d, top=True):
        self.path(d, self.lin([(0, WHITE, .22), (.38, WHITE, 0), (.62, BLACK, 0), (1, BLACK, .16)]))
        if top:
            self.add('<path d="%s" fill="none" stroke="%s" stroke-width="1"/>' % (d, self.lin([(0, WHITE, .55), (.12, WHITE, 0), (1, WHITE, 0)])))

    def sheet(self, d):
        """paper on the frame; on porcelain it takes a hairline, or white on white disappears"""
        self.path(d, self.paper())
        if self.porc:
            self.add('<path d="%s" fill="none" stroke="%s" stroke-width="1"/>' % (d, self.m["paper_edge"]))

    def well(self, d):
        """a dark recess in the frame (a slider's track, a screen's glass)"""
        self.path(d, self.m["ink"])
        self.add('<path d="%s" fill="none" stroke="%s" stroke-width="1"/>' % (d, self.m["well_line"]))

    def svg(self, size=128):
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%s"><defs>%s</defs>%s</svg>\n'
                % (size, size, APP_VIEWBOX, "".join(self.defs), "".join(self.body)))


SYM_CLASSES = {"text": "ColorScheme-Text", "highlight": "ColorScheme-ActiveText", "positive": "ColorScheme-PositiveText",
               "neutral": "ColorScheme-NeutralText", "negative": "ColorScheme-NegativeText", "background": "ColorScheme-Background"}
# GTK colours a symbolic icon's part only by these three classes, the rest in the text colour (its
# symbolic loader, GTK 3 and 4); KDE goes by ColorScheme-*. A status part carries both. The accent
# has no GTK class: there it is drawn in the text colour.
GTK_CLASSES = {"ColorScheme-PositiveText": "success", "ColorScheme-NeutralText": "warning", "ColorScheme-NegativeText": "error"}
_GTK_CLASS = re.compile(r'class="(%s)"' % "|".join(GTK_CLASSES))


class SymDoc(Doc):
    """a symbolic icon on the 16 grid; colours only through the colour scheme's classes"""

    def paint(self, role):
        return 'class="%s" fill="currentColor"' % SYM_CLASSES[role]

    def body_(self, d, role="text"):
        """a filled body in a role's colour with the top light over it"""
        self.add('<path d="%s" %s/>' % (d, self.paint(role)))
        gtk = GTK_CLASSES.get(SYM_CLASSES[role])    # the light over a status body names its status for GTK
        self.path(d, self.lin([(0, WHITE, .28), (.45, WHITE, 0), (.7, BLACK, 0), (1, BLACK, .14)]),
                  ' class="%s"' % gtk if gtk else "")

    def fill(self, d, role="text", opacity=None):
        self.add('<path d="%s" %s%s/>' % (d, self.paint(role), ' fill-opacity="%s"' % opacity if opacity is not None else ""))

    def line(self, d, role="text", width=1.6):
        self.add('<path d="%s" class="%s" fill="none" stroke="currentColor" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>'
                 % (d, SYM_CLASSES[role], width))

    def cut(self, d, width=None):
        """a cut through what is drawn before it: written in the Background role, which marks it, and taken
        out of their geometry when the icon is written (knockout.py), so it is a real hole on any ground"""
        if width is None:
            self.fill(d, "background")
        else:
            self.line(d, "background", width)

    def raw(self):
        return "".join(self.body)


# The colours a symbolic icon's style sheet names, per variant. KDE replaces them with the colour
# scheme's when it draws; GTK, Electron and anything else that reads the file as it is draws them as
# written, for every name GTK does not recolour (all but *-symbolic). One dark set in both icon
# themes drew document-open, edit-copy and go-next in the dark text colour on white in a light GTK3 app (1.3:1,
# 2026-12-21). The colours come from the palette through build.load_palette (the accent is worked
# out there): tools/ion.py sets PALETTE_COLORS to it.
PALETTE_COLORS = None
_SHEETS = {}


def _sheet(variant):
    if variant not in _SHEETS:
        c = PALETTE_COLORS(variant)
        roles = {"text": c["fg"], "highlight": c["accent"], "positive": c["positive"], "neutral": c["neutral"],
                 "negative": c["negative"], "background": c["bg0"]}
        _SHEETS[variant] = "".join(".%s { color: %s; }" % (cls, roles[role]) for role, cls in SYM_CLASSES.items())
    return _SHEETS[variant]


def sym_svg(key, size=16, fitted=True, filled=True, variant="dark"):
    s = SymDoc()
    SYMBOLIC[key]["draw"](s)
    # what both toolkits draw alike: fills only, as GTK paints a symbolic icon's fills and drops its
    # strokes (outline.py); cuts as real holes, not shapes in a ground colour (knockout.py); status
    # parts with GTK's class too
    inner = s.raw()
    if filled:
        inner = _GTK_CLASS.sub(lambda m: 'class="%s %s"' % (m.group(1), GTK_CLASSES[m.group(1)]), knock_out(fill_strokes(inner)))
    if fitted:
        b = bounds().get(key)
        if b:
            x, y, w, h = b["box"]
            k = LIVE / max(w, h)
            inner = '<g transform="translate(8 8) scale(%.4f) translate(%.3f %.3f)">%s</g>' % (k, -(x + w / 2), -(y + h / 2), inner)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 16 16">'
            '<style type="text/css" id="current-color-scheme">%s</style><defs>%s</defs>%s</svg>\n'
            % (size, size, _sheet(variant), "".join(s.defs), inner))


def sym_svg_slot(key, slot=22, variant="dark"):
    """the glyph drawn at TOK["panel_glyph"] px in the middle of a SLOT px icon (the tray's 22): the
    glyph still fills its own box edge to edge, the slot round it is the bar's"""
    g = TOK["panel_glyph"]
    units = 16.0 * slot / g
    o = (units - 16) / 2
    svg = sym_svg(key, size=slot, variant=variant)
    return svg.replace('viewBox="0 0 16 16"', 'viewBox="%g %g %g %g"' % (-o, -o, units, units), 1)


def sym_digest(key):
    # the drawing itself: how its strokes are written out (outline.py) is not part of it, nor the
    # colours its style sheet names (they are the palette's, per variant)
    svg = sym_svg(key, fitted=False, filled=False)
    return hashlib.sha256(re.sub(r"<style[^>]*>.*?</style>", "", svg, flags=re.S).encode()).hexdigest()[:16]


_BOUNDS = None


def bounds():
    global _BOUNDS
    if _BOUNDS is None:
        _BOUNDS = json.load(open(BOUNDS_FILE)) if os.path.exists(BOUNDS_FILE) else {}
    return _BOUNDS


def app_svg(key, material, small=False, size=128):
    d = AppDoc(material)
    d.frame()
    APPS[key]["draw"](d, small)
    return d.svg(size)


def item_svg(key, material, small=False, size=128, accent=None):
    """an item on the 128 canvas; its drawing is expected to fill 0..128 on its long side. accent: what
    a folder is drawn in, the default accent's when None"""
    d = AppDoc(material)
    a = PALETTE["accents"]
    d.accent = accent or a["colors"][a["default"]]["light" if d.porc else "dark"]
    ITEMS[key]["draw"](d, small)
    return d.svg(size).replace('viewBox="%s"' % APP_VIEWBOX, 'viewBox="0 0 128 128"', 1)


def load_all():
    """import every drawing module in src/ion (each registers itself); ION_FILES=a,b loads only those"""
    import importlib.util
    only = [x.strip() for x in os.environ.get("ION_FILES", "").split(",") if x.strip()]
    for f in sorted(os.listdir(HERE)):
        if only and f[:-3] not in only and f not in only:
            continue
        if f.endswith(".py") and f not in ("core.py", "__init__.py"):
            spec = importlib.util.spec_from_file_location("ion_" + f[:-3], os.path.join(HERE, f))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
