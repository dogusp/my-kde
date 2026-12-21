"""Ion symbolic icons: the bar's own glyphs (first batch, approved on the canvas 2026-12-16, option A).

Redrawn on the 16 grid at their final size (sym_status_kit's docstring): the shapes are the approved
ones, the straight edges now fall on whole pixels. The families of that batch (volume, microphone,
Wi-Fi, Bluetooth, battery, notifications, updates) moved to sym_status_*.py with every state they have.
"""

from core import symbolic
from sym_status_kit import arc, body, box, circle, ev, line, polar, rr


# The Control Center's glyph, as drawn on the Control Center canvas (2026-12-21, the user: "that icon,
# it is great"): two switches, the upper one off (an outline, its knob at the right), the lower one
# on (filled, its knob cut out at the left). Shapes copied from the canvas, the outline as a ring.
@symbolic("control-center", ["my-kde-control-center"], group="panel")
def control_center(s):
    box(s, .8, 1.3, 15.2, 14)
    ev(s, rr(.8, 1.3, 14.4, 6.4, 3.2) + rr(2.2, 2.7, 11.6, 3.6, 1.8))
    body(s, circle(11.5, 4.5, 1.6))
    ev(s, rr(1.5, 9, 13, 5, 2.5) + circle(4.5, 11.5, 1.6))


# Dark/Light in the Control Center: a ring, its left half filled (the canvas's glyph)
@symbolic("appearance", ["my-kde-appearance"], group="panel")
def appearance(s):
    box(s, .8, .8, 15.2, 15.2)
    ev(s, circle(8, 8, 7.2) + circle(8, 8, 5.8))
    body(s, "M8 2.2a5.8 5.8 0 0 0 0 11.6z")


# Bluetooth's rune alone, for the Control Center's round switch (the canvas's glyph); the tray's
# Bluetooth glyphs are badges with the rune cut out, which a switch's circle cannot hold
@symbolic("rune-bluetooth", ["my-kde-bluetooth"], group="panel")
def rune_bluetooth(s):
    box(s, 3.7, 1.2, 12.3, 14.8)
    line(s, "M4.5 5l7 6-3.5 3V2l3.5 3-7 6")


@symbolic("brightness", ["brightness-high", "video-display-brightness", "redshift-status-day", "display-brightness"], group="panel")
def brightness(s):
    box(s, 0, 0, 16, 16)
    body(s, circle(8, 8, 3.4))
    line(s, "M8 1v1.6M8 13.4v1.6M1 8h1.6M13.4 8h1.6M3.1 3.1l1 1M11.9 11.9l1 1M3.1 12.9l1-1M11.9 4.1l1-1")


@symbolic("display", ["video-display", "monitor", "user-desktop-symbolic"], group="panel")
def display(s):
    box(s, 0, 1, 16, 15)
    ev(s, rr(0, 1, 16, 11, 2.4) + rr(2, 3, 12, 7, .8))
    ev(s, "M7 12h2v1H7z" + rr(4, 13, 8, 2, 1))


@symbolic("lock", ["system-lock-screen", "object-locked", "lock", "changes-prevent", "channel-secure"], group="panel")
def lock(s):
    box(s, 2, 0, 14, 16)
    line(s, "M5 7.4V4a3 3 0 0 1 6 0v3.4")
    body(s, rr(2, 7, 12, 9, 2.4) + rr(7, 9.6, 2, 3.8, 1))


@symbolic("system-shutdown", ["system-shutdown", "application-exit"], group="panel")
def power(s):
    box(s, .8, 0, 15.2, 16)
    line(s, "M8 1v6.6")
    line(s, arc(8, 8.8, 6.2, 40, 320))


@symbolic("klipper", ["edit-paste", "klipper-symbolic"], group="panel")
def clipboard(s):
    box(s, 2, 0, 14, 16)
    ev(s, "M4.4 2H5v1.4a.6.6 0 0 0 .6.6h4.8a.6.6 0 0 0 .6-.6V2h.6A2.4 2.4 0 0 1 14 4.4v9.2a2.4 2.4 0 0 1-2.4 2.4H4.4"
          "A2.4 2.4 0 0 1 2 13.6V4.4A2.4 2.4 0 0 1 4.4 2z" + rr(5, 7, 6, 2, 1) + rr(5, 11, 3.6, 2, 1))
    ev(s, rr(6, 0, 4, 3, 1))


@symbolic("app-grid", ["view-app-grid", "start-here-kde", "start-here", "applications-all"], group="panel")
def grid(s):
    box(s, 0, 0, 16, 16)
    ev(s, "".join(rr(x, y, 4, 4, .9) for x in (0, 6, 12) for y in (0, 6, 12)))


# The theme's mark, at the left of the bar, where it opens the system menu (2026-12-21, option A of
# six the user was shown): an orbit with an ion on it, the palette's and the icon set's name. The
# ring stops short of the ion on both sides, so the two read apart at 16 px.
@symbolic("mark", ["my-kde-mark"], group="panel")
def mark(s):
    box(s, 1, 1, 15, 15)
    ion = 45                                  # the ion's angle, clockwise from twelve
    line(s, arc(8, 8, 6, ion + 42, ion + 318))
    body(s, circle(*polar(8, 8, 6, ion), 2.4))
