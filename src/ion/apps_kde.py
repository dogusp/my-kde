"""Ion app icons: KDE's own applications (first batch, approved on the canvas 2026-12-16).

Each drawing gets the frame already drawn (AppDoc.frame) and draws only the inside, on the keylines
of core.py. small=True is the cut for 32 px and below.
"""

from core import app, rr


@app("dolphin", ["system-file-manager", "org.kde.dolphin", "dolphin"])
def files(d, small):
    d.halo(64, 80, 52, "blue", .36)
    d.path("M28 32h20c2 0 3.8.9 5 2.4L58 40h42a4 4 0 0 1 4 4v12H24V36a4 4 0 0 1 4-4z", d.deep("blue"))
    if not small:
        d.sheet(rr(32, 42, 64, 20, 3))
    front = "M24 56a4 4 0 0 1 4-4h72a4 4 0 0 1 4 4v32a8 8 0 0 1-8 8H32a8 8 0 0 1-8-8z"
    d.path(front, d.lit("blue"))
    d.vol(front)


@app("konsole", ["utilities-terminal", "org.kde.konsole", "konsole"])
def terminal(d, small):
    glass = rr(24, 32, 80, 64, 10)
    d.path(glass, d.screen())
    d.add('<path d="%s" fill="none" stroke="%s" stroke-width="1.5"/>' % (glass, d.m["screen_line"]))
    d.halo(48, 64, 32, "green", .42)
    w = 9 if small else 7.5
    d.stroke("M40 52l13 12-13 12", d.lit("green"), w)
    d.path(rr(60, 72, 24 if small else 28, w, w / 2), d.light("green", .18))


@app("systemsettings", ["preferences-system", "systemsettings", "org.kde.systemsettings", "preferences"])
def settings(d, small):
    """a gear (2026-12-16, the user asked for one): eight even teeth round the frame's centre, in
    metal, a blue hub in its bore; the sliders it replaced read unbalanced"""
    import math
    cx = cy = 64
    n = 8
    ro, ri = (45, 34.5) if small else (44, 34.5)        # tip and root radius
    tip, root = (.36, .62) if small else (.34, .6)        # half widths of a tooth at tip and root, as a share of the pitch
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n - math.pi / 2
        step = 2 * math.pi / n
        for ang, r in ((a - step * root / 2, ri), (a - step * tip / 2, ro), (a + step * tip / 2, ro), (a + step * root / 2, ri)):
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    body = "M" + "L".join("%.2f %.2f" % q for q in pts) + "z"
    d.halo(64, 64, 50, "blue", .3)
    d.add('<path d="%s" fill="%s" stroke="%s" stroke-width="3" stroke-linejoin="round"/>' % (body, d.metal(), d.metal()))
    d.vol(body)
    bore = 17 if small else 16
    d.add('<circle cx="64" cy="64" r="%g" fill="%s"/>' % (bore, d.m["frame"]))
    d.add('<circle cx="64" cy="64" r="%g" fill="%s"/>' % (bore - (5 if small else 4.5), d.lit("blue")))
    if not small:
        d.add('<circle cx="64" cy="64" r="%g" fill="none" stroke="%s" stroke-width="2"/>' % (26, d.m["rib"]))


@app("kate", ["org.kde.kate", "kate", "accessories-text-editor", "org.kde.kwrite", "kwrite"])
def editor(d, small):
    page = rr(32, 24, 64, 80, 8)
    d.sheet(page)
    d.path("M40 24h4v80h-4a8 8 0 0 1-8-8V32a8 8 0 0 1 8-8z", d.lit("violet"))
    rows = [(52, 40, 16, "violet"), (72, 40, 16, None), (56, 52, 24, "blue"), (56, 64, 12, "green"), (72, 64, 16, "amber"),
            (52, 76, 12, "violet"), (68, 76, 16, None), (56, 88, 20, "cyan")]
    if small:
        rows = [(52, 44, 32, "violet"), (56, 60, 28, "blue"), (52, 76, 24, "green")]
    for x, y, w, c in rows:
        h = 8 if small else 6
        d.path(rr(x, y - 3, w, h, h / 2), d.m["muted_ink"] if c is None else d.deep(c, .25))
    if not small:
        d.halo(86, 76, 14, "violet", .55)
        d.path(rr(86, 70, 3, 13, 1.5), d.deep("violet", .15))
    d.vol(page, top=False)


@app("discover", ["plasmadiscover", "org.kde.discover", "system-software-install", "muon", "muondiscover", "apper"])
def store(d, small):
    d.halo(64, 76, 48, "cyan", .34)
    d.stroke("M48 48v-6a16 16 0 0 1 32 0v6", d.silver(), 7 if small else 6)
    bag = "M31 44h66a3 3 0 0 1 3 3.3l-4.4 44a8 8 0 0 1-8 7.2H40.4a8 8 0 0 1-8-7.2L28 47.3A3 3 0 0 1 31 44z"
    d.path(bag, d.lit("cyan"))
    d.vol(bag)
    d.stroke("M64 58v24M54 73l10 10 10-10", d.deep("cyan", .6), 8 if small else 6.5)


@app("spectacle", ["org.kde.spectacle", "spectacle", "applets-screenshooter", "accessories-screenshot-tool", "ksnapshot"])
def screenshot(d, small):
    d.halo(64, 64, 34, "red", .45)
    d.stroke("M28 48V38a10 10 0 0 1 10-10h10M80 28h10a10 10 0 0 1 10 10v10M100 80v10a10 10 0 0 1-10 10H80M48 100H38a10 10 0 0 1-10-10V80",
             d.silver(), 8 if small else 6.5)
    if not small:
        d.add('<circle cx="64" cy="64" r="20" fill="none" stroke="%s" stroke-width="3.5"/>' % d.silver())
    d.add('<circle cx="64" cy="64" r="%g" fill="%s"/>' % (16 if small else 13.5, d.lit("red")))
    d.stroke("M57 58.5a8.5 8.5 0 0 1 6-3.5", d.m["paper_top"], 2.5, ' stroke-opacity=".6"')


@app("systemmonitor", ["org.kde.plasma-systemmonitor", "utilities-system-monitor", "ksysguard", "ksysguardd"])
def monitor(d, small):
    grid = d.m["ink"] if d.porc else d.m["paper_top"]
    for y in ((48, 72, 96) if small else (40, 56, 72, 88)):
        d.add('<path d="M24 %d h80" stroke="%s" stroke-opacity=".08" stroke-width="1.5"/>' % (y, grid))
    pts = "24,88 44,72 64,80 84,52 104,40" if small else "24,84 38,74 52,80 64,56 78,66 90,48 104,40"
    amber = d.light("amber", 0)
    d.path("M24 100 L%s L104 100 Z" % pts.replace(" ", " L"), d.lin([(0, amber, .55), (1, amber, .03)]))
    d.halo(104, 40, 20, "amber", .6)
    d.add('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>'
          % (pts, d.light("amber", .15), 7 if small else 5.5))
    d.add('<circle cx="104" cy="40" r="%g" fill="%s"/>' % (6.5 if small else 5.5, d.light("amber", .5)))


@app("okular", ["org.kde.okular", "okular"])
def documents(d, small):
    if not small:
        d.path(rr(44, 24, 52, 72, 7), d.m["stone"])
    page = ("M32 32a8 8 0 0 1 8-8h32l20 20v52a8 8 0 0 1-8 8H40a8 8 0 0 1-8-8z" if small
            else "M32 36a8 8 0 0 1 8-8h28l20 20v48a8 8 0 0 1-8 8H40a8 8 0 0 1-8-8z")
    d.sheet(page)
    d.path("M72 24v12a8 8 0 0 0 8 8h12z" if small else "M68 28v12a8 8 0 0 0 8 8h12z", d.m["fold"])
    for y, w in (((64, 40), (76, 44), (88, 32)) if small else ((64, 40), (74, 44), (84, 32), (94, 38))):
        d.path(rr(40, y, w, 5 if small else 4.5, 2.25), d.m["text_line"])
    d.halo(51, 40, 20, "red", .5)
    d.path("M44 %dh14v26l-7-5.5-7 5.5z" % (24 if small else 28), d.lit("red"))


@app("gwenview", ["org.kde.gwenview", "gwenview"])
def images(d, small):
    frame = rr(24, 32, 80, 64, 8)
    d.sheet(frame)
    d.path(rr(30, 38, 68, 52, 4), d.lin([(0, d.deep("violet", .35), 1), (1, d.deep("cyan", .2), 1)]))
    d.halo(82, 54, 20, "amber", .7)
    d.add('<circle cx="82" cy="54" r="7" fill="%s"/>' % d.light("amber", .35))
    d.path("M30 90V80l16-17 13 14 10-9 29 22z", d.m["dusk"], ' fill-opacity=".85"')
    d.path("M30 90l21-20 11 10 8-6 28 16z", d.m["night"])
    d.vol(frame, top=False)


@app("ark", ["org.kde.ark", "ark", "utilities-file-archiver"])
def archive(d, small):
    wood = d.deep("amber", .3)
    box = rr(28, 44, 72, 56, 7)
    d.path(box, d.two(wood, d.deep("amber", .55)))
    d.vol(box, top=False)
    lid = rr(24, 32, 80, 16, 6)
    d.path(lid, d.lit("amber"))
    d.vol(lid)
    d.path("M58 32h12v68H58z", d.deep("amber", .7))
    if not small:
        for k, y in enumerate(range(36, 98, 6)):
            d.path(rr(58 if k % 2 else 64, y, 6, 3, 1), d.m["paper_bottom"])
    d.halo(64, 72, 20, "amber", .55)
    d.path(rr(54, 62, 20, 18, 5), d.silver())


@app("kcalc", ["org.kde.kcalc", "accessories-calculator", "kcalc"])
def calculator(d, small):
    d.well(rr(28, 24, 72, 24, 6))
    d.halo(80, 36, 22, "green", .55)
    d.path(rr(68, 32, 24, 8, 2), d.light("green", .15))
    keys = [(x, y) for y in ((56, 78) if small else (56, 72, 88)) for x in (28, 54, 80)]
    h = 18 if small else 12
    for x, y in keys:
        k = rr(x, y, 20, h, 4)
        d.path(k, d.lit("amber") if (x, y) == keys[-1] else d.key())
        d.vol(k)


# The Downloads stack and the trash: Plasma's and Dolphin's names for them.
@app("downloads", ["folder-download-stack"], group="shell")
def downloads(d, small):
    d.halo(64, 56, 40, "blue", .45)
    d.stroke("M28 76v16a8 8 0 0 0 8 8h56a8 8 0 0 0 8-8V76", d.silver(), 8.5 if small else 7)
    arrow = "M58 28h12a2 2 0 0 1 2 2v22h10.6a2 2 0 0 1 1.5 3.3L65.5 76.6a2 2 0 0 1-3 0L43.9 55.3A2 2 0 0 1 45.4 52H56V30a2 2 0 0 1 2-2z"
    d.path(arrow, d.lit("blue"))
    d.vol(arrow)


def _trash(d, small, full):
    body = "M36 44h56l-4.5 52.6a8 8 0 0 1-8 7.4H48.5a8 8 0 0 1-8-7.4z"
    if full:
        d.halo(64, 46, 28, "amber", .5)
        d.sheet("M40 48l3-24 18 3-3 21z")
        d.sheet("M60 48l9-24 16 7-7 17z")
    d.path(body, d.metal())
    d.vol(body, top=False)
    d.add(('<g transform="translate(0 -14) rotate(-9 64 37)">' if full else "<g>")
          + '<path d="M54 30v-2a4 4 0 0 1 4-4h12a4 4 0 0 1 4 4v2" fill="none" stroke="%s" stroke-width="4.5"/>' % d.silver()
          + '<path d="%s" fill="%s"/></g>' % (rr(28, 32, 72, 10, 5), d.silver()))
    for x in ((56, 72) if small else (52, 64, 76)):
        d.stroke("M%d 54v36" % x, d.m["rib"], 4.5 if small else 3.5)


@app("trash", ["user-trash"], group="shell")
def trash(d, small):
    _trash(d, small, False)


@app("trash-full", ["user-trash-full"], group="shell")
def trash_full(d, small):
    _trash(d, small, True)
