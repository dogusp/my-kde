"""Ion items: the parts folders, drives and file types share (registers no icon).

Two objects carry every item:
  - the FOLDER: a back sheet with its tab, a paper peeking out, a front flap with the one volume; it
    fills the canvas's width 0..128 and stands 16..112 (whole pixels at 16, 24, 32 and 48 px).
  - the PAGE: a portrait sheet with its fold at the top right, filling 0..128 in height (16..112 wide);
    its family shows as a TILE in one ion, lit and with the volume, the same light as the folder's flap.

Both carry a GLYPH: a small symbol drawn on a 48 grid, pressed into the lit part (the ion's deep tone,
a faint light along its lower edge: the light comes from the top left). One glyph library serves the
folders and the file types, so a folder of pictures and a picture file say it with the same mark.
At 32 px and below (small) glyphs are larger and their lines thicker, and their finer parts go.
"""

import math

from core import BLACK, ION, WHITE, mix, rr


# --- paths

def cpath(cx, cy, r, ccw=False):
    """a circle as a path; ccw draws it the other way round, a hole inside a nonzero fill"""
    s = 0 if ccw else 1
    return "M%g %ga%g %g 0 1 %d %g 0a%g %g 0 1 %d %g 0z" % (cx - r, cy, r, r, s, 2 * r, r, r, s, -2 * r)


def rrccw(x, y, w, h, r):
    """a rounded rectangle drawn anticlockwise: a hole inside a nonzero fill"""
    r = min(r, w / 2, h / 2)
    return ("M%g %gv%ga%g %g 0 0 0 %g %gh%ga%g %g 0 0 0 %g %gv%ga%g %g 0 0 0 %g %gh%ga%g %g 0 0 0 %g %gz"
            % (x, y + r, h - 2 * r, r, r, r, r, w - 2 * r, r, r, r, -r, -(h - 2 * r), r, r, -r, -r, -(w - 2 * r), r, r, -r, r))


def polygon(n, cx, cy, r, rot=0):
    pts = [(cx + r * math.sin(math.radians(rot + 360 * i / n)), cy - r * math.cos(math.radians(rot + 360 * i / n))) for i in range(n)]
    return "M" + "L".join("%.2f %.2f" % p for p in pts) + "z"


def star(cx, cy, r0, r1, n=5):
    pts = []
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r0
        a = math.radians(180 * i / n)
        pts.append((cx + r * math.sin(a), cy - r * math.cos(a)))
    return "M" + "L".join("%.2f %.2f" % p for p in pts) + "z"


def gear(cx, cy, r0, r1, teeth, hole):
    """a cog: teeth between r0 and r1, a round hole in the middle (evenodd)"""
    pts = []
    step = 360.0 / teeth
    for i in range(teeth):
        a = step * i
        for da, r in ((-.3, r0), (-.17, r1), (.17, r1), (.3, r0)):
            t = math.radians(a + da * step)
            pts.append((cx + r * math.sin(t), cy - r * math.cos(t)))
    return "M" + "L".join("%.2f %.2f" % p for p in pts) + "z" + cpath(cx, cy, hole)


# --- the glyph pen

class Pen:
    """collects a glyph's strokes and fills on the 48 grid"""

    def __init__(self, small):
        self.small = small
        self.w = 7.5 if small else 4.6
        self.ops = []

    def s(self, d, w=None):
        self.ops.append(("s", d, self.w if w is None else w))

    def f(self, d, rule="evenodd"):
        self.ops.append(("f", d, rule))

    def dot(self, cx, cy, r):
        self.f(cpath(cx, cy, r))

    def ring(self, cx, cy, r, w=None):
        self.s(cpath(cx, cy, r), w)


GLYPHS = {}


def glyph(name):
    def deco(fn):
        if name in GLYPHS:
            raise ValueError("ion: glyph %s drawn twice" % name)
        GLYPHS[name] = fn
        return fn
    return deco


def render_ops(ops, paint, opacity=1):
    out = []
    o = "" if opacity == 1 else (' opacity="%g"' % opacity)
    for op in ops:
        if op[0] == "s":
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"/>'
                       % (op[1], paint, op[2]))
        else:
            out.append('<path d="%s" fill="%s" fill-rule="%s"/>' % (op[1], paint, op[2]))
    return "<g%s>%s</g>" % (o, "".join(out))


def press(d, name, cx, cy, size, paint, small, light=True):
    """a glyph pressed into a lit part: centred on (cx, cy), size canvas units for the 48 grid; a faint
    light under it (its lower edge catches the light from the top left), the glyph in paint"""
    p = Pen(small)
    GLYPHS[name](p)
    k = size / 48.0
    tx, ty = cx - 24 * k, cy - 24 * k
    if light and not small:
        d.add('<g transform="translate(%g %g) scale(%g)">%s</g>' % (tx, ty + 1.6, k, render_ops(p.ops, WHITE, .3)))
    d.add('<g transform="translate(%g %g) scale(%g)">%s</g>' % (tx, ty, k, render_ops(p.ops, paint)))


# --- colours: the folder colours KDE's "folder colour" names, worked out from the ions

def tint(name):
    grey = mix(WHITE, BLACK, .5)
    t = {"blue": ION["blue"], "green": ION["green"], "violet": ION["violet"], "cyan": ION["cyan"], "red": ION["red"],
         "yellow": mix(ION["amber"], WHITE, .1), "amber": ION["amber"], "orange": mix(ION["amber"], ION["red"], .5),
         "brown": mix(ION["amber"], BLACK, .42), "magenta": mix(ION["violet"], ION["red"], .5),
         "grey": grey, "black": mix(WHITE, BLACK, .78)}
    return t[name]


# --- the folder

FOLDER_BACK = "M0 24a8 8 0 0 1 8-8h34.3a8 8 0 0 1 6.2 2.9L54 26h66a8 8 0 0 1 8 8v70a8 8 0 0 1-8 8H8a8 8 0 0 1-8-8z"
FOLDER_FRONT = "M0 52a6 6 0 0 1 6-6h116a6 6 0 0 1 6 6v48a12 12 0 0 1-12 12H12A12 12 0 0 1 0 100z"
FOLDER_OPEN_BACK = "M0 24a8 8 0 0 1 8-8h34.3a8 8 0 0 1 6.2 2.9L54 26h58a8 8 0 0 1 8 8v70a8 8 0 0 1-8 8H8a8 8 0 0 1-8-8z"
FOLDER_OPEN_FRONT = ("M21.4 50H122a6 6 0 0 1 5.8 7.5l-10.9 45.2A12 12 0 0 1 105.2 112H10a10 10 0 0 1-9.7-12.4"
                     "l15.3-45.1A6 6 0 0 1 21.4 50z")


def folder(d, small, sym=None, colour="accent", opened=False):
    """colour: "accent" (the variant's, 2026-12-23, the user) or a colour of tint(), for the folders that name one"""
    c = d.accent if colour == "accent" else tint(colour)
    back = d.two(d.deep(c, .3), d.deep(c, .5))
    d.path(FOLDER_OPEN_BACK if opened else FOLDER_BACK, back)
    if opened:
        d.sheet(rr(12, 28, 96, 40, 4))
        if not small:
            d.sheet(rr(20, 36, 100, 40, 4))
    else:
        d.sheet(rr(8, 33, 112, 30, 4))
    front = FOLDER_OPEN_FRONT if opened else FOLDER_FRONT
    d.path(front, d.lit(c))
    d.vol(front)
    if sym:
        cx = 62 if opened else 64
        press(d, sym, cx, 80, 52 if small else 44, d.deep(c, .6 if small else .5), small)


# --- the page

PAGE = "M24 0h60l28 28v92a8 8 0 0 1-8 8H24a8 8 0 0 1-8-8V8a8 8 0 0 1 8-8z"
FOLD = "M84 0v20a8 8 0 0 0 8 8h20z"


def page(d, small, sym=None, colour="blue", tile=None, glyph_paint=None):
    """a file: the page, its fold, two text lines (not small) and the family tile with its glyph.
    colour is an ion name or a colour; tile=False draws no tile (the glyph lies on the paper)"""
    d.sheet(PAGE)
    d.path(FOLD, d.m["fold"])
    if not small:
        for y, w in ((24, 44), (36, 32)):
            d.path(rr(28, y, w, 5, 2.5), d.m["text_line"])
    t = rr(24, 52, 80, 64, 12) if small else rr(28, 56, 72, 60, 12)
    c = colour if colour in ION or colour.startswith("#") else tint(colour)
    if tile is None:
        d.path(t, d.lit(c))
        d.vol(t)
    else:
        d.path(t, tile)
        d.vol(t)
    d.vol(PAGE, top=False)
    if sym:
        press(d, sym, 64, 84 if small else 86, 54 if small else 44, glyph_paint or d.deep(c, .6 if small else .5), small)


# --- glyphs (48 grid; small: thicker, fewer parts)

@glyph("doc")
def g_doc(p):
    p.s("M28 5H14a5 5 0 0 0-5 5v28a5 5 0 0 0 5 5h20a5 5 0 0 0 5-5V16z")
    if not p.small:
        p.s("M28 6v7a3 3 0 0 0 3 3h7M16 26h16M16 34h10")
    else:
        p.s("M17 28h14")


@glyph("lines")
def g_lines(p):
    if p.small:
        p.s("M7 12h34M7 24h34M7 36h22")
    else:
        p.s("M6 9h36M6 19h36M6 29h36M6 39h22")


@glyph("list")
def g_list(p):
    r = 4.2 if p.small else 3.2
    for y in (10, 24, 38):
        p.dot(8, y, r)
    p.s("M18 10h24M18 24h24M18 38h16")


@glyph("download")
def g_download(p):
    p.s("M24 5v25M13 20l11 11 11-11")
    p.s("M7 35v2a6 6 0 0 0 6 6h22a6 6 0 0 0 6-6v-2")


@glyph("upload")
def g_upload(p):
    p.s("M24 31V6M13 16L24 5l11 11")
    p.s("M7 35v2a6 6 0 0 0 6 6h22a6 6 0 0 0 6-6v-2")


@glyph("note")
def g_note(p):
    p.f("M20 9.6a3 3 0 0 1 2.3-2.9l16-3.9A3 3 0 0 1 42 5.7V12l-22 5z")
    w = 5 if p.small else 4
    p.s("M21 12v24M40 8v23", w)
    p.f("M8 37a7.5 6 -20 1 0 15 0a7.5 6 -20 1 0-15 0z")
    p.f("M27 32a7.5 6 -20 1 0 15 0a7.5 6 -20 1 0-15 0z")


@glyph("picture")
def g_picture(p):
    p.s(rr(5, 7, 38, 34, 6))
    if p.small:
        p.f("M7 39l11-13 8 9 5-5 10 9z")
    else:
        p.f("M7.5 38.5l11-12.5 8 9 5.5-5.5 9 9z")
        p.dot(32, 17, 4)


@glyph("play")
def g_play(p):
    p.f("M14 9.4v29.2a3 3 0 0 0 4.6 2.5l23.3-14.6a3 3 0 0 0 0-5.1L18.6 6.9A3 3 0 0 0 14 9.4z")


@glyph("film")
def g_film(p):
    p.s(rr(6, 6, 36, 36, 6))
    p.f("M20 17v14l12-7z", "nonzero")
    p.s("M20 17v14l12-7z", 2.5)


@glyph("monitor")
def g_monitor(p):
    p.s(rr(5, 7, 38, 26, 5))
    p.s("M24 33v8M15 42h18")


@glyph("share")
def g_share(p):
    r = 6 if p.small else 5.5
    p.dot(35, 10, r)
    p.dot(13, 24, r)
    p.dot(35, 38, r)
    p.s("M35 10L13 24l22 14")


@glyph("template")
def g_template(p):
    p.s(rr(6, 6, 36, 36, 6))
    p.f(rr(12, 12, 24, 8, 2.5))
    if not p.small:
        p.f(rr(12, 25, 10, 11, 2.5))
        p.s("M29 27h6M29 34h6", 3.5)


@glyph("code")
def g_code(p):
    p.s("M15 13L5 24l10 11M33 13l10 11-10 11")
    if not p.small:
        p.s("M27.5 9l-7 30")


@glyph("chevrons")
def g_chevrons(p):
    p.s("M17 12L5 24l12 12M31 12l12 12-12 12")


@glyph("git")
def g_git(p):
    r = 5.5 if p.small else 5
    p.ring(13, 9, r)
    p.ring(13, 39, r)
    p.ring(35, 15, r)
    p.s("M13 14v20M35 20v1a9 9 0 0 1-9 9h-4a9 9 0 0 0-9 9")


@glyph("cloud")
def g_cloud(p):
    p.f("M13 39a9.5 9.5 0 0 1-1.5-18.9A13 13 0 0 1 36 16.4 11.3 11.3 0 0 1 35 39z")


@glyph("globe")
def g_globe(p):
    p.ring(24, 24, 18.5)
    if p.small:
        p.s("M24 6c-7 6-7 30 0 36c7-6 7-30 0-36M6 24h36")
    else:
        p.s("M24 6c-8.5 6-8.5 30 0 36c8.5-6 8.5-30 0-36M7 17h34M7 31h34", 3.6)


@glyph("network")
def g_network(p):
    p.f(rr(16, 3, 16, 13, 3.5))
    p.f(rr(3, 32, 16, 13, 3.5))
    p.f(rr(29, 32, 16, 13, 3.5))
    p.s("M24 16v8M11 32v-4a3 3 0 0 1 3-3h20a3 3 0 0 1 3 3v4", 4.6 if not p.small else 6)


@glyph("server")
def g_server(p):
    p.s(rr(7, 6, 34, 14, 4))
    p.s(rr(7, 28, 34, 14, 4))
    r = 3.6 if p.small else 2.6
    p.dot(15, 13, r)
    p.dot(15, 35, r)


@glyph("clock")
def g_clock(p):
    p.ring(24, 24, 18.5)
    p.s("M24 13v12l7.5 5")


@glyph("star")
def g_star(p):
    d = star(24, 25.5, 9.2, 21)
    p.f(d, "nonzero")
    p.s(d, 4)


@glyph("heart")
def g_heart(p):
    p.f("M24 42S5 30.5 5 17.5A10.5 10.5 0 0 1 24 11.4 10.5 10.5 0 0 1 43 17.5C43 30.5 24 42 24 42z")


@glyph("bookmark")
def g_bookmark(p):
    p.f("M13 4h22a3 3 0 0 1 3 3v35.4a1.5 1.5 0 0 1-2.4 1.2L24 35l-11.6 8.6a1.5 1.5 0 0 1-2.4-1.2V7a3 3 0 0 1 3-3z")


@glyph("lock")
def g_lock(p):
    p.s("M15 22v-6a9 9 0 0 1 18 0v6", 5 if not p.small else 6.5)
    body = rr(7, 20, 34, 24, 6)
    if p.small:
        p.f(body)
    else:
        p.f(body + cpath(24, 30, 3.4) + rr(22.4, 31, 3.2, 7, 1.6))


@glyph("unlock")
def g_unlock(p):
    p.s("M15 22v-6a9 9 0 0 1 17.6-2.6", 5 if not p.small else 6.5)
    body = rr(7, 20, 34, 24, 6)
    if p.small:
        p.f(body)
    else:
        p.f(body + cpath(24, 30, 3.4) + rr(22.4, 31, 3.2, 7, 1.6))


@glyph("hourglass")
def g_hourglass(p):
    p.s("M11 5h26M11 43h26")
    p.s("M15 5v4c0 7 9 10 9 15s-9 8-9 15v4M33 5v4c0 7-9 10-9 15s9 8 9 15v4")
    p.f("M17 41c0-4.5 3.5-7.5 7-9.5 3.5 2 7 5 7 9.5z", "nonzero")


@glyph("hash")
def g_hash(p):
    p.s("M19 6l-4 36M33 6l-4 36M8 17h33M7 31h33")


@glyph("home")
def g_home(p):
    d = "M24 6L6 21.5V40a3 3 0 0 0 3 3h9V31h12v12h9a3 3 0 0 0 3-3V21.5z"
    p.f(d, "nonzero")
    p.s(d, 3)


@glyph("person")
def g_person(p):
    p.dot(24, 14, 9 if not p.small else 9.5)
    p.f("M7 43a17 15 0 0 1 34 0z")


@glyph("people")
def g_people(p):
    p.dot(17, 15, 7.5)
    p.f("M3 40a14 12.5 0 0 1 28 0z")
    p.dot(33, 13, 6)
    p.f("M31.5 26.6A12 11 0 0 1 45 38h-11.5a17 17 0 0 0-5-10z")


@glyph("gamepad")
def g_gamepad(p):
    pad = "M15 12h18a10 10 0 0 1 9.7 7.5l2.4 10.3a5.5 5.5 0 0 1-9.3 5L31.5 30h-15l-4.3 4.8a5.5 5.5 0 0 1-9.3-5l2.4-10.3A10 10 0 0 1 15 12z"
    if p.small:
        p.f(pad + cpath(32, 21, 2.6))
    else:
        p.f(pad + rr(13, 18, 3.6, 10.8, 1.2) + rr(9.2, 21.6, 11.2, 3.6, 1.2) + cpath(31.5, 20, 2.4) + cpath(36, 25, 2.4))


@glyph("book")
def g_book(p):
    p.s("M24 11c-5-4-12-5-18-4.5v30c6-.5 13 .5 18 4.5 5-4 12-5 18-4.5v-30C36 6 29 7 24 11zM24 11v30")


@glyph("mail")
def g_mail(p):
    p.s(rr(5, 10, 38, 28, 5))
    p.s("M7 13l17 13 17-13")


@glyph("important")
def g_important(p):
    p.s("M24 6v22", 6.5 if not p.small else 8)
    p.dot(24, 39, 4 if not p.small else 5)


@glyph("plus")
def g_plus(p):
    p.s("M24 7v34M7 24h34", 6 if not p.small else 8)


@glyph("database")
def g_database(p):
    p.s("M7 12v24c0 4 7.6 7 17 7s17-3 17-7V12")
    p.s("M7 12c0-4 7.6-7 17-7s17 3 17 7-7.6 7-17 7-17-3-17-7z")
    if not p.small:
        p.s("M7 24c0 4 7.6 7 17 7s17-3 17-7")


@glyph("printer")
def g_printer(p):
    p.s("M14 17V6h20v11")
    p.s("M13 34H9a4 4 0 0 1-4-4V21a4 4 0 0 1 4-4h30a4 4 0 0 1 4 4v9a4 4 0 0 1-4 4h-4")
    p.s(rr(14, 28, 20, 14, 2))


@glyph("bars")
def g_bars(p):
    p.f(rr(5, 24, 10, 19, 3))
    p.f(rr(19, 7, 10, 36, 3))
    p.f(rr(33, 16, 10, 27, 3))


@glyph("table")
def g_table(p):
    p.s(rr(5, 7, 38, 34, 5))
    if p.small:
        p.s("M5 20h38M24 7v34")
    else:
        p.s("M5 18h38M5 29.5h38M18 7v34M30.5 7v34", 3.4)


@glyph("slide")
def g_slide(p):
    p.s("M4 8h40M8 8v20a4 4 0 0 0 4 4h24a4 4 0 0 0 4-4V8M24 32v5M16 43l8-6 8 6")
    if not p.small:
        p.f("M24 13a7.5 7.5 0 1 0 7.5 7.5H24z", "nonzero")


@glyph("pen")
def g_pen(p):
    nib = "M24 3l13 14-5.5 18h-15L11 17z"
    if p.small:
        p.f(nib)
    else:
        p.f(nib + cpath(24, 20, 3.4) + rr(22.8, 4, 2.4, 13, 1.2))
    p.f(rr(15, 38, 18, 7, 2.5))


@glyph("brush")
def g_brush(p):
    p.f("M37.2 5.6a3.4 3.4 0 0 1 4.9 4.8L26 27.6 20.6 22z", "nonzero")
    p.f("M18.4 24.6l5.2 5.4c-.4 8-6.8 13.4-18.6 12.8 2.4-2.6 2.7-5.5 3.2-9 .7-5 5.3-8.8 10.2-9.2z", "nonzero")


@glyph("box")
def g_box(p):
    p.s("M24 4l18 9v22l-18 9-18-9V13z")
    p.s("M6 13l18 9 18-9M24 22v22")
    if not p.small:
        p.s("M15 8.5l18 9v7", 3.6)


@glyph("cube")
def g_cube(p):
    p.f("M24 4l18 9-18 9-18-9z", "nonzero")
    p.s("M24 4l18 9v22l-18 9-18-9V13z")
    p.s("M24 22v22")


@glyph("bubble")
def g_bubble(p):
    d = "M11 7h26a6 6 0 0 1 6 6v15a6 6 0 0 1-6 6H24l-10 8v-8h-3a6 6 0 0 1-6-6V13a6 6 0 0 1 6-6z"
    p.s(d)
    if not p.small:
        p.s("M14 17h20M14 25h12", 3.6)


@glyph("mic")
def g_mic(p):
    p.f(rr(16, 4, 16, 26, 8))
    p.s("M9 22a15 15 0 0 0 30 0M24 37v7")


@glyph("sliders")
def g_sliders(p):
    p.s("M5 13h38M5 35h38")
    r = 7 if p.small else 6
    p.dot(16, 13, r)
    p.dot(32, 35, r)


@glyph("indent")
def g_indent(p):
    if p.small:
        p.s("M6 10h20M16 24h26M6 38h20")
    else:
        p.s("M6 8h18M15 18h20M15 28h26M6 39h18")


@glyph("braces")
def g_braces(p):
    p.s("M16 6h-1.5a5 5 0 0 0-5 5v7.5c0 3-2 5.5-5.5 5.5 3.5 0 5.5 2.5 5.5 5.5V37a5 5 0 0 0 5 5H16")
    p.s("M32 6h1.5a5 5 0 0 1 5 5v7.5c0 3 2 5.5 5.5 5.5-3.5 0-5.5 2.5-5.5 5.5V37a5 5 0 0 1-5 5H32")


@glyph("braces-dot")
def g_braces_dot(p):
    g_braces(p)
    p.dot(24, 24, 4.4 if p.small else 3.8)


@glyph("braces-colon")
def g_braces_colon(p):
    g_braces(p)
    r = 3.8 if p.small else 3.3
    p.dot(24, 17, r)
    p.dot(24, 31, r)


@glyph("brackets")
def g_brackets(p):
    p.s("M15 6H9v36h6M33 6h6v36h-6")
    if not p.small:
        p.s("M19 24h10", 4)


@glyph("python")
def g_python(p):
    a = rr(13, 3, 20, 17, 6) + rr(3, 12, 28, 11, 5.5)
    b = rr(15, 28, 20, 17, 6) + rr(17, 25, 28, 11, 5.5)
    if p.small:
        p.f(a, "nonzero")
        p.f(b, "nonzero")
    else:
        p.f(a + rrccw(18.2, 7.2, 4.6, 4.6, 2.3), "nonzero")
        p.f(b + rrccw(25.2, 36.2, 4.6, 4.6, 2.3), "nonzero")


@glyph("gear")
def g_gear(p):
    p.f(gear(24, 24, 15.5, 21, 10, 7 if not p.small else 6))


@glyph("hexagon")
def g_hexagon(p):
    p.s(polygon(6, 24, 24, 19))
    p.f(polygon(6, 24, 24, 7.5 if not p.small else 8.5), "nonzero")


@glyph("hexagon-plus")
def g_hexagon_plus(p):
    p.s(polygon(6, 24, 24, 19))
    p.s("M24 16v16M16 24h16", 4.6 if not p.small else 6)


@glyph("go")
def g_go(p):
    p.ring(30, 24, 12.5)
    p.s("M3 18h9M6 26h6M9 34h4" if not p.small else "M3 19h8M5 29h7")


@glyph("cup")
def g_cup(p):
    p.s("M9 21h25v9a11 11 0 0 1-11 11h-3A11 11 0 0 1 9 30z")
    p.s("M34 23h2.5a5.5 5.5 0 0 1 0 11H33")
    if not p.small:
        p.s("M17 5c-3 3 3 5.5 0 9.5M26 5c-3 3 3 5.5 0 9.5", 3.6)


@glyph("gem")
def g_gem(p):
    d = "M15 7h18l9.5 11.5L24 42 5.5 18.5z"
    p.f(d, "nonzero")
    p.s(d, 3)


@glyph("prompt")
def g_prompt(p):
    p.s("M8 11l13 13L8 37M26 38h15")


@glyph("apps")
def g_apps(p):
    for x in (5, 26):
        for y in (5, 26):
            p.f(rr(x, y, 17, 17, 5))


@glyph("layers")
def g_layers(p):
    p.f("M24 5l19 9.5-19 9.5L5 14.5z", "nonzero")
    p.s("M24 5l19 9.5-19 9.5L5 14.5z", 3)
    p.s("M5 24l19 9.5L43 24" if p.small else "M5 24l19 9.5L43 24M5 33.5L24 43l19-9.5")


@glyph("font")
def g_font(p):
    p.s("M7 42L24 6l17 36M13 30h22")


@glyph("key")
def g_key(p):
    p.ring(14, 24, 9)
    p.s("M23 24h19M36 24v8M42 24v6" if not p.small else "M23 24h19M37 24v8")


@glyph("seal")
def g_seal(p):
    p.f(gear(24, 18, 13, 15.5, 12, 6.5) if not p.small else cpath(24, 18, 14.5))
    p.f("M15 29l-5 15 7-3 4 6 4-13zM33 29l5 15-7-3-4 6-4-13z", "nonzero")


@glyph("disc")
def g_disc(p):
    p.f(cpath(24, 24, 20) + cpath(24, 24, 5.5))
    if not p.small:
        p.s("M24 11a13 13 0 0 1 13 13", 3)


@glyph("calendar")
def g_calendar(p):
    p.s(rr(5, 9, 38, 33, 6))
    p.s("M5 19h38M15 5v8M33 5v8")
    if not p.small:
        for x in (12, 21, 30):
            for y in (25, 33):
                if (x, y) != (30, 33):
                    p.f(rr(x, y, 6, 5, 1.5))


@glyph("caption")
def g_caption(p):
    p.s(rr(4, 8, 40, 32, 6))
    p.s("M11 25h9M24 25h13M11 33h17" if not p.small else "M12 27h24")


@glyph("question")
def g_question(p):
    p.s("M15 16a9 9 0 1 1 13 8c-2.4 1.2-4 3-4 5.6V31", 6 if not p.small else 7.5)
    p.dot(24, 41, 3.8 if not p.small else 4.6)


@glyph("diff")
def g_diff(p):
    p.s("M15 5v20M5 15h20M25 37h18")


@glyph("rss")
def g_rss(p):
    p.dot(9, 39, 4.5 if not p.small else 5.5)
    p.s("M6 22a20 20 0 0 1 20 20M6 6a36 36 0 0 1 36 36")


@glyph("radical")
def g_radical(p):
    p.s("M4 27h6l7 13L27 7h17")


@glyph("eject")
def g_eject(p):
    p.f("M21.6 8.6a3 3 0 0 1 4.8 0l13 16.8A3 3 0 0 1 37 30H11a3 3 0 0 1-2.4-4.8z")
    p.f(rr(8, 35, 32, 7, 3))


@glyph("ebook")
def g_ebook(p):
    p.s("M10 39V10a5 5 0 0 1 5-5h23v30H15a5 5 0 0 0 0 10h23")
    if not p.small:
        p.s("M17 14h14", 3.6)


@glyph("trash")
def g_trash(p):
    p.s("M7 12h34M18 12V8a3 3 0 0 1 3-3h6a3 3 0 0 1 3 3v4M11 12l2 27a4 4 0 0 0 4 4h14a4 4 0 0 0 4-4l2-27")


@glyph("bolt")
def g_bolt(p):
    p.f("M27 3L9 27h13l-3 18 20-26H25z", "nonzero")
    p.s("M27 3L9 27h13l-3 18 20-26H25z", 2.5)


@glyph("android")
def g_android(p):
    p.f("M8 26a16 16 0 0 1 32 0z" + cpath(17, 19, 2) + cpath(31, 19, 2))
    p.s("M12 6l4 6M36 6l-4 6", 3.5)
    p.f(rr(8, 29, 32, 15, 4))


@glyph("puzzle")
def g_puzzle(p):
    p.f(rr(5, 14, 30, 29, 5) + cpath(20, 11, 6.5) + cpath(37, 28.5, 6.5), "nonzero")


def page_item(key, names, sym, colour, **kw):
    """register a file type: the page with its family's tile and glyph"""
    from core import item

    @item(key, names, "mimetypes")
    def draw(d, small):
        page(d, small, sym, colour, **kw)
    return draw


@glyph("zip")
def g_zip(p):
    """an archive: a filing box with its lid and the handle's slot"""
    p.f(rr(4, 6, 40, 12, 4))
    p.s("M8 18v19a5 5 0 0 0 5 5h22a5 5 0 0 0 5-5V18")
    p.s("M19 27h10")
