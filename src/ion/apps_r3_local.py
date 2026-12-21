"""Ion app icons, round 3: the apps on a Fedora KDE machine that had no Ion icon yet.

Brands show their own mark, redrawn as clean shapes in the maker's colour and set in the frame (the
user, 2026-12-16: "Qt Designer is Qt's, NVIDIA is NVIDIA's eye"): Qt's cut-corner tile, NVIDIA's eye,
Fedora's bubble, the VM letters, Cloudflare's cloud, KDE's gear and Plasma's dots. Brand colours are
the makers' own, from the palette's icons.brands. KDE's own helpers keep the blue family.
Keylines and the one-ion rule as in core.py.
"""

from core import app, rr
from apps_kde_parts import arrow, circle, cpath, eo, gear, lines, poly, ring, solid
from apps_third_base import BRAND as B

# the makers' own colours, from icons.brands
QT_GREEN = B["qt"]
NVIDIA_GREEN = B["nvidia"]
VIRT_RED = B["virt_manager"]
CF_ORANGE = B["cloudflare"]
CF_LIGHT = B["cloudflare_light"]


def _qt(d, small, letter):
    """Qt's tile: a green landscape with its top left and bottom right corners cut, a white letter on it"""
    d.halo(64, 64, 50, QT_GREEN, .3)
    c = 18
    tile = poly([(24 + c, 30), (104, 30), (104, 98 - c), (104 - c, 98), (24, 98), (24, 30 + c)], 4)
    solid(d, tile, d.lit(QT_GREEN))
    d.path(letter, d.m["paper_top"], ' fill-rule="evenodd"')


@app("designer-qt6", ["designer-qt6"], group="third")
def designer(d, small):
    """Qt Designer: Qt's tile with its D"""
    w = 12 if small else 10
    _qt(d, small, "M52 44h12a20 20 0 0 1 0 40H52zM%g %gv%gh4a%g %g 0 0 0 0-%gz" % (52 + w, 44 + w, 40 - 2 * w, 20 - w, 20 - w, 40 - 2 * w))


@app("linguist-qt6", ["linguist-qt6"], group="third")
def linguist(d, small):
    """Qt Linguist: Qt's tile with its L"""
    w = 12 if small else 10
    _qt(d, small, "M54 44h%gv%gh%gv%gH54z" % (w, 40 - w, 26 - w, w))


@app("firewall-config", ["firewall-config"], group="third")
def firewall_config(d, small):
    """firewalld's mark: the computer behind a red brick wall"""
    scr = rr(52, 24, 52, 40, 7)
    solid(d, scr, d.key())
    d.path(rr(57, 29, 42, 30, 4), d.screen())
    d.halo(50, 80, 40, "red", .35)
    h = 15 if small else 11
    gap = 3
    rows = ((52, ((24, 30), (57, 30))), (70, ((24, 14), (41, 30), (74, 14))), (88, ((24, 30), (57, 30)))) if small else \
        ((52, ((24, 20), (47, 20), (70, 18))), (66, ((24, 9), (36, 20), (59, 20), (82, 6))), (80, ((24, 20), (47, 20), (70, 18))),
         (94, ((24, 9), (36, 20), (59, 20), (82, 6))))
    for y, bricks in rows:
        for x, w in bricks:
            solid(d, rr(x, y, w, h, 2.5), d.lit("red"))


@app("mediawriter", ["org.fedoraproject.MediaWriter"], group="third")
def mediawriter(d, small):
    """Fedora Media Writer: Fedora's bubble on a USB plug"""
    d.path(rr(44, 84, 40, 20, 4), d.silver())
    if not small:
        for x in (52, 70):
            d.path(rr(x, 92, 6, 6, 1.5), d.m["rib"])
    d.halo(64, 54, 36, B["fedora"], .45)
    bub = "M64 24a30 30 0 0 1 30 30v26a4 4 0 0 1-4 4H64a30 30 0 0 1 0-60z"
    solid(d, bub, d.lit(B["fedora"]))
    w = 9 if small else 7.5
    d.stroke("M46 74a8 8 0 0 0 12-6V50a10 10 0 0 1 10-10h4M48 58h22", d.m["paper_top"], w)


@app("abrt", ["org.freedesktop.GnomeAbrt", "abrt"], group="third")
def abrt(d, small):
    """the problem reporter's mark: the red beacon with its warning"""
    d.halo(64, 60, 46, "red", .45)
    base = rr(26, 88, 76, 14, 5)
    solid(d, base, d.key())
    dome = "M36 88V58a28 28 0 0 1 56 0v30z"
    solid(d, dome, d.lit("red"))
    if not small:
        d.path("M44 62a20 20 0 0 1 10-17", "none", ' stroke="%s" stroke-opacity=".5" stroke-width="4" stroke-linecap="round"' % d.m["paper_top"])
    w = 11 if small else 9
    d.path(rr(64 - w / 2, 44, w, 26, w / 2), d.m["paper_top"])
    circle(d, 64, 79, w * .6, d.m["paper_top"])


@app("virt-manager", ["virt-manager"], group="third")
def virt_manager(d, small):
    """Virtual Machine Manager's mark: the slanted V and M; its wine red lifted, or it sinks into the dark frame"""
    d.halo(42, 64, 36, VIRT_RED, .5)
    v = poly([(22, 36), (35, 36), (45, 72), (55, 36), (68, 36), (52, 92), (38, 92)], 2)
    solid(d, v, d.two(d.light(VIRT_RED, .38), VIRT_RED))
    m = poly([(62, 92), (72, 36), (84, 36), (88, 62), (98, 36), (110, 36), (100, 92), (89, 92), (94, 64), (84, 84), (78, 84),
              (76, 64), (73, 92)], 2)
    d.add('<g transform="translate(-6 0)">')
    solid(d, m, d.silver())
    d.add("</g>")


@app("virt-viewer", ["virt-viewer"], group="third")
def virt_viewer(d, small):
    """Virt Viewer's mark: the display, its glass lit violet-blue"""
    d.path("M56 82h16l3 10H53z", d.metal())
    solid(d, rr(44, 91, 40, 6, 3), d.silver(), top=False)
    body = rr(24, 26, 80, 58, 8)
    solid(d, body, d.key())
    d.halo(60, 54, 34, "blue", .45)
    glass = rr(30, 32, 62 if not small else 68, 46, 4)
    d.path(glass, d.two(d.light("blue", .1), d.deep("violet", .45)))
    d.path("M30 64V36a4 4 0 0 1 4-4h40L46 78H34a4 4 0 0 1-4-4z", d.m["paper_top"], ' fill-opacity=".14"')
    if not small:
        for y in (38, 46, 54):
            circle(d, 98, y, 1.8, d.m["silver_top"])


@app("nvidia-settings", ["nvidia-settings"], group="third")
def nvidia_settings(d, small):
    """NVIDIA's eye: the green box, the eye's rings green outside it and dark on it"""
    edge = 50
    g = d.gid()
    t = edge / 128.0
    d.defs.append('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="128" y2="0">'
                  '<stop offset="%g" stop-color="%s"/><stop offset="%g" stop-color="%s"/></linearGradient>'
                  % (g, t, NVIDIA_GREEN, t, d.m["screen_bottom"]))
    split = "url(#%s)" % g
    d.halo(70, 64, 46, NVIDIA_GREEN, .3)
    box = rr(edge, 30, 104 - edge, 68, 4)
    solid(d, box, d.lit(NVIDIA_GREEN))

    def almond(cx, cy, a, b):
        return "M%g %gQ%g %g %g %gQ%g %g %g %gz" % (cx - a, cy, cx, cy - 2 * b, cx + a, cy, cx, cy + 2 * b, cx - a, cy)
    cx, cy = 62, 64
    rings = ((40, 22, 7), (26, 13, 6.5)) if not small else ((40, 22, 9),)
    for a, b, w in rings:
        d.add('<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linejoin="round"/>' % (almond(cx, cy, a, b), split, w))
    d.path(almond(cx + 2, cy, 12 if not small else 15, 7 if not small else 9), split)


@app("zero-trust-orange", ["zero-trust-orange"], group="third")
def warp(d, small):
    """Cloudflare's cloud: the big orange one, the small light one behind it"""
    d.halo(60, 66, 46, CF_ORANGE, .35)
    small_cloud = "M76 86c0-12 8-20 17-20 7 0 12 6 12 12v8z"
    solid(d, small_cloud, d.lit(CF_LIGHT))
    big = "M28 86c-7 0-8-12 0-15 1-6 8-9 13-6 3-16 14-25 27-25 13 0 23 9 24 22l4 24z"
    solid(d, big, d.lit(CF_ORANGE))
    if not small:
        d.stroke("M40 78h44", d.deep(CF_ORANGE, .25), 2.5, ' stroke-opacity=".6"')


@app("kontact-import-wizard", ["kontact-import-wizard"], group="apps")
def import_wizard(d, small):
    """the import wizard: a curved arrow rising out of the tray"""
    tray = rr(24, 74, 80, 26, 7)
    solid(d, tray, d.key())
    d.path(rr(30, 79, 68, 16, 4), d.screen())
    d.halo(70, 50, 34, "blue", .5)
    w = 12 if small else 10
    d.stroke("M50 86C48 58 60 40 80 38", d.lit("blue"), w)
    d.path(poly([(78, 22), (100, 38), (78, 54)], 3), d.lit("blue"))


@app("ktnef", ["ktnef"], group="apps")
def ktnef(d, small):
    """the attachment viewer: an envelope with a paper clip on it"""
    d.halo(64, 70, 46, "blue", .32)
    env = rr(24, 40, 80, 56, 8)
    d.sheet(env)
    d.stroke("M30 46l34 24 34-24", d.m["stone"], 4.5 if small else 3.5)
    d.vol(env, top=False)
    w = 7 if small else 5.5
    clip = "M76 78V34a10 10 0 0 1 20 0v42a14 14 0 0 1-28 0V44" if not small else "M74 80V36a11 11 0 0 1 22 0v40a15 15 0 0 1-30 0V48"
    d.stroke(clip, d.lit("blue"), w)


@app("sieveeditor", ["sieveeditor"], group="apps")
def sieveeditor(d, small):
    """mail filters: letters falling into a funnel, one coming out"""
    for x, y, r in ((30, 26, -12), (64, 22, 8)) if not small else ((40, 22, 0),):
        env = rr(x, y, 34 if not small else 48, 24 if not small else 30, 4)
        d.add('<g transform="rotate(%g %g %g)">' % (r, x + 17, y + 12))
        d.sheet(env)
        d.stroke("M%g %gl%g 9 %g-9" % (x + 3, y + 4, 14 if not small else 21, 14 if not small else 21), d.m["stone"], 3 if not small else 4)
        d.add("</g>")
    d.halo(64, 70, 34, "blue", .45)
    funnel = "M24 56a4 4 0 0 1 4-4h72a4 4 0 0 1 3 6.6L74 84v14a4 4 0 0 1-2.2 3.6l-12 6A2 2 0 0 1 57 106V84L25 58.6a4 4 0 0 1-1-2.6z"
    solid(d, funnel, d.lit("blue"))


# Plasma's start: the Plasma mark, three dots climbing to a chevron.
@app("start-here-kde-plasma", ["start-here-kde-plasma"], group="shell")
def start_here(d, small):
    d.halo(48, 88, 24, "blue", .5)
    d.stroke("M70 40l24 24-24 24", d.silver(), 15 if small else 13)
    for x, y, r, c in ((48, 38, 8, "amber"), (34, 62, 10, "green"), (48, 88, 14, "blue")):
        solid(d, cpath(x, y, r + (1.5 if small else 0)), d.lit(c))


@app("kde", ["kde", "kde-frameworks"], group="apps")
def kde(d, small):
    """KDE's mark: the K in its gear"""
    d.halo(64, 64, 50, "blue", .3)
    eo(d, gear(64, 64, 40, 33, 10 if small else 12, hole=25, r=2), d.lit("blue"))
    w = 10 if small else 8.5
    d.path(rr(50, 44, w, 40, 2), d.lit("blue"))
    d.add('<path d="M%g 66L78 46M%g 62L80 84" fill="none" stroke="%s" stroke-width="%g" stroke-linecap="butt"/>'
          % (50 + w, 50 + w, d.lit("blue"), w))
