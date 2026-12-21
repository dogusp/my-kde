"""Ion symbolic icons: places to go and the window around them (home, jump, double chevrons, cloud and
transfer, globe, pin, windows, tabs, desktops, stop and run).

The window is one frame for every window-*: 16 x 14, ring 2, the title bar a solid band 4 tall. The tab is
one outline for every tab-*. Transfers share one arrow: the stem 2 wide on x 8, the head 3.6 each side.
"""

import math

from core import symbolic
from sym_actions_kit import b_arrow, b_plus, b_x, badge_room, strike
from sym_status_kit import arc, body, box, circle, cross, ev, f, ghost, hull, line, outline, polar, pt, rr


@symbolic("go-home", ["go-home", "go-home-large", "user-home-symbolic"], group="nav")
def home(s):
    box(s, 0, 0, 16, 16)
    body(s, hull([(8, 1), (15, 7), (1, 7)], 1))
    body(s, rr(2, 9, 12, 7, 1.4) + "M6 16V12.4a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1V16z")


@symbolic("go-jump", ["go-jump", "go-jump-locationbar", "go-jump-definition", "go-jump-declaration"], group="nav")
def jump(s):
    box(s, 0, 1, 16, 15)
    line(s, "M1 14v-1.6A6.4 6.4 0 0 1 7.4 6H15M11 2l4 4-4 4")


def _double(s, rot):
    box(s, 0, 0, 16, 16)
    s.add('<g transform="rotate(%d 8 8)">' % rot)
    line(s, "M1 7 8 1l7 6M1 15 8 9l7 6")
    s.add('</g>')


for _key, _rot in (("arrow-up-double", 0), ("arrow-right-double", 90), ("arrow-down-double", 180), ("arrow-left-double", 270)):
    symbolic(_key, [_key], group="nav")(lambda s, r=_rot: _double(s, r))


# --- transfers: download into the tray, upload out of it; the cloud with the same arrow knocked out
TRAY = "M1 10v3.6A1.4 1.4 0 0 0 2.4 15h11.2a1.4 1.4 0 0 0 1.4-1.4V10"


@symbolic("download", ["download", "edit-download", "mail-receive", "mail-download-now", "folder-download-symbolic", "folder-downloads-symbolic"], group="nav")
def download(s):
    box(s, 0, 0, 16, 16)
    line(s, "M8 1v9M4.4 6.6 8 10.2l3.6-3.6" + TRAY)


@symbolic("upload", ["mail-send-receive"], group="nav")
def upload(s):
    box(s, 0, 0, 16, 16)
    line(s, "M8 10.2V1M4.4 4.6 8 1l3.6 3.6" + TRAY)


def cloud(x0=0, y0=2):
    """a cloud 16 x 12: a big puff (r 5) between a left (r 4) and a right (r 3.5) one, a flat foot"""
    L, B, R = (x0 + 4, y0 + 8, 4), (x0 + 8, y0 + 5, 5), (x0 + 12.5, y0 + 8.5, 3.5)

    def meet(a, b):
        (x1, y1, r1), (x2, y2, r2) = a, b
        d = math.hypot(x2 - x1, y2 - y1)
        t = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
        h = math.sqrt(r1 * r1 - t * t)
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        mx, my = x1 + t * ux, y1 + t * uy
        return (mx + h * uy, my - h * ux)    # the upper of the two

    p1, p2 = meet(L, B), meet(B, R)
    return ("M%s %sA%s %s 0 0 1 %sA%s %s 0 0 1 %sA%s %s 0 0 1 %s %sz"
            % (f(L[0]), f(L[1] + L[2]), f(L[2]), f(L[2]), pt(p1), f(B[2]), f(B[2]), pt(p2), f(R[2]), f(R[2]), f(R[0]), f(R[1] + R[2])))


def _cloud(s, up):
    box(s, 0, 2, 16, 14)
    arrow = outline([(8, 12.2), (8, 6.6)], 2) + outline([(5.6, 9), (8, 6.6), (10.4, 9)], 2)
    if not up:
        arrow = outline([(8, 5.6), (8, 11.2)], 2) + outline([(5.6, 8.8), (8, 11.2), (10.4, 8.8)], 2)
    body(s, cloud() + arrow)


@symbolic("cloud-upload", ["cloud-upload"], group="nav")
def cloud_up(s):
    _cloud(s, True)


@symbolic("cloud-download", ["cloud-download"], group="nav")
def cloud_down(s):
    _cloud(s, False)


@symbolic("globe", ["globe", "internet-services", "folder-network-symbolic", "folder-remote-symbolic"], group="nav")
def globe(s):
    box(s, 0, 0, 16, 16)
    line(s, circle(8, 8, 7) + "M8 1C6 3 5 5.4 5 8s1 5 3 7c2-2 3-4.4 3-7S10 3 8 1zM1 8h14")


# --- the pin: a pushpin standing up
PIN = rr(3, 0, 10, 2.4, 1.2) + "M5.4 2.4h5.2l.8 5.2H4.6z" + rr(1, 7.6, 14, 2.4, 1.2)


@symbolic("window-pin", ["window-pin", "pin"], group="nav")
def pin(s):
    box(s, 1, 0, 15, 16)
    body(s, PIN)
    line(s, "M8 10v5")


@symbolic("window-unpin", ["window-unpin"], group="nav")
def unpin(s):
    box(s, 0, 0, 16, 16)
    ghost(s, PIN, .35)
    line(s, "M8 10v5", opacity=.35)
    strike(s, 1, 1, 15, 15)


# --- windows
WIN = rr(0, 1, 16, 14, 2.4) + rr(2, 5, 12, 8, .6)
WIN_LOW = rr(0, 2, 16, 14, 2.4) + rr(2, 6, 12, 8, .6)


@symbolic("window", ["window"], group="nav")
def window(s):
    box(s, 0, 1, 16, 15)
    ev(s, WIN)


def _window_badged(s, badge):
    box(s, 0, 2, 16, 16)
    ev(s, WIN_LOW)
    badge_room(s)
    badge(s)


@symbolic("window-new", ["window-new"], group="nav")
def window_new(s):
    _window_badged(s, b_plus)


@symbolic("window-keep-above", ["window-keep-above"], group="nav")
def keep_above(s):
    _window_badged(s, lambda s: b_arrow(s, 0))


@symbolic("window-keep-below", ["window-keep-below"], group="nav")
def keep_below(s):
    _window_badged(s, lambda s: b_arrow(s, 180))


@symbolic("window-duplicate", ["window-duplicate", "tab-duplicate"], group="nav")
def window_duplicate(s):
    box(s, 0, 0, 16, 16)
    line(s, "M1 11V3a2 2 0 0 1 2-2h8")
    ev(s, rr(4, 4, 12, 12, 2.2) + rr(6, 8, 8, 6, .6))


@symbolic("virtual-desktops", ["virtual-desktops"], group="nav")
def desktops(s):
    box(s, 0, 1, 16, 15)
    ev(s, rr(0, 1, 7, 6, 1.4) + rr(9, 1, 7, 6, 1.4) + rr(0, 9, 7, 6, 1.4) + rr(9, 9, 7, 6, 1.4) + rr(11, 3, 3, 2, .3)
       + rr(2, 11, 3, 2, .3) + rr(11, 11, 3, 2, .3))


# --- tabs: an outline with the tab rising at the left
TAB = ("M2.4 1H7.6A2.4 2.4 0 0 1 10 3.4V5h3.6A2.4 2.4 0 0 1 16 7.4v5.2a2.4 2.4 0 0 1-2.4 2.4H2.4A2.4 2.4 0 0 1 0 12.6V3.4A2.4 2.4 0 0 1 2.4 1z"
       "M2.6 3h4.8a.6.6 0 0 1 .6.6V7h5.4a.6.6 0 0 1 .6.6v4.8a.6.6 0 0 1-.6.6H2.6a.6.6 0 0 1-.6-.6V3.6a.6.6 0 0 1 .6-.6z")


def _tab(s, badge=None):
    if badge is None:
        box(s, 0, 1, 16, 15)
        ev(s, TAB)
        return
    box(s, 0, 2, 16, 16)
    s.add('<g transform="translate(0 1)">')
    ev(s, TAB)
    s.add('</g>')
    badge_room(s)
    badge(s)


@symbolic("tab-new", ["tab-new", "tab-new-background"], group="nav")
def tab_new(s):
    _tab(s, b_plus)


@symbolic("tab-detach", ["tab-detach"], group="nav")
def tab_detach(s):
    _tab(s, lambda s: b_arrow(s, 45))


@symbolic("tab-close-other", ["tab-close-other"], group="nav")
def tab_close_other(s):
    _tab(s, b_x)


# --- stop and run
OCTAGON = hull([polar(8, 8, 7.2, 22.5 + 45 * k) for k in range(8)], .8)


@symbolic("process-stop", ["process-stop"], group="nav")
def process_stop(s):
    box(s, 0, 0, 16, 16)
    body(s, OCTAGON + cross(8, 8, 2.6, 2))


def gear(cx, cy, ro, ri, teeth=8, tw=.42):
    pts = []
    step = 360 / teeth
    for i in range(teeth):
        a = i * step
        for da, r in ((-step * .5 + step * .12, ri), (-step * tw * .55, ro), (step * tw * .55, ro), (step * .5 - step * .12, ri)):
            pts.append(polar(cx, cy, r, a + da))
    return "M" + "L".join(pt(p) for p in pts) + "z"


@symbolic("system-run", ["system-run", "run-install"], group="nav")
def system_run(s):
    box(s, 0, 0, 16, 16)
    body(s, gear(8, 8, 8, 5.9) + circle(8, 8, 3.8))
    body(s, hull([(7.2, 6.4), (10, 8), (7.2, 9.6)], .5))


# --- the terminal (Dolphin's "Open Terminal", the -symbolic name of Konsole's app icon): the window's
# frame filled, the prompt and the cursor knocked out
@symbolic("dialog-scripts", ["dialog-scripts", "utilities-terminal-symbolic"], group="nav")
def terminal(s):
    box(s, 0, 1, 16, 15)
    body(s, rr(0, 1, 16, 14, 2.4) + outline([(3.6, 5), (6.2, 7.6), (3.6, 10.2)], 2) + rr(8, 10, 5, 2, 1))
