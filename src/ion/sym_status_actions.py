"""Ion symbolic icons: the actions the tray, menus and dialogs ask for (arrows, window buttons, lists,
editing, search, settings).

Line glyphs: strokes 1.6 with round ends, the whole 16 box on the long side. A family (the four arrows,
the window buttons, add and remove) keeps one frame so its members stand the same size side by side.
"""

from core import PALETTE, symbolic
from sym_status_kit import BUTTON_CLOSE_WIDTH, BUTTON_CLOSE_X, TRASH, body, box, circle, cross, ev, line, polar, pt, rr

# --- arrows: up, down, next, previous; frame 14.4 x 16 (or 16 x 14.4)
ARROW_UP = "M8 15V1M2 7l6-6 6 6"


def _arrow(s, rot):
    """the up arrow turned rot degrees clockwise about the centre"""
    if rot in (0, 180):
        box(s, 1, 0, 15, 16)
    else:
        box(s, 0, 1, 16, 15)
    s.add('<g transform="rotate(%d 8 8)">' % rot)
    line(s, ARROW_UP)
    s.add('</g>')


for _key, _rot, _names in (("go-up", 0, ["go-up", "go-top"]), ("go-next", 90, ["go-next", "go-last-view", "go-next-view", "go-next-view-page"]),
                           ("go-down", 180, ["go-down", "go-bottom"]), ("go-previous", 270, ["go-previous", "go-first-view", "go-previous-view", "go-previous-view-page"])):
    symbolic(_key, _names, group="actions")(lambda s, r=_rot: _arrow(s, r))


# --- chevrons: the arrow- names (the tray's expander, combo boxes, tree views) are a light chevron,
# as in every KDE theme, not the full go- arrow; frame 16 x 8
def _chevron(s, rot):
    if rot in (0, 180):
        box(s, 0, 4, 16, 12)
    else:
        box(s, 4, 0, 12, 16)
    s.add('<g transform="rotate(%d 8 8)">' % rot)
    line(s, "M1 11 8 5 15 11")
    s.add('</g>')


_MORE = {"arrow-up": ["go-up-search"], "arrow-down": ["go-down-search"]}
for _key, _rot in (("arrow-up", 0), ("arrow-right", 90), ("arrow-down", 180), ("arrow-left", 270)):
    symbolic(_key, [_key] + _MORE.get(_key, []), group="actions")(lambda s, r=_rot: _chevron(s, r))


# --- window buttons: one frame, the glyph's own weight
@symbolic("window-close", ["window-close-symbolic", "dialog-close", "tab-close", "edit-delete-remove", "dialog-cancel"],
          group="actions")
def close(s):
    box(s, 0, 0, 16, 16)
    line(s, "M1 1 15 15M15 1 1 15")


# window-close alone is the small x in its faint circle, as the title bar's close (state.title_button,
# 2026-12-21, the user's pick): Plasma's notifications, Kirigami's dialog headers and Overview's
# window thumbnails draw it on a flat button, so the circle is the icon's own. window-close-symbolic
# stays the plain x above: GTK's and libadwaita's title buttons draw their own circle round it.
@symbolic("window-close-round", ["window-close"], group="actions")
def close_round(s):
    box(s, 0, 0, 16, 16)
    ev(s, "M0 8a8 8 0 1 0 16 0a8 8 0 1 0-16 0z", opacity=PALETTE["state"]["title_button"])
    line(s, BUTTON_CLOSE_X, width=BUTTON_CLOSE_WIDTH)


# the x inside a small round button (a tab's close, 2026-12-21): Union 6.8 draws the close icon over
# the whole button, so the x is drawn small on the 16 grid and sits inside the button's circle. A name
# of our own, so no app's "close" action shrinks with it. Its x is BUTTON_CLOSE_* in sym_status_kit.
@symbolic("my-kde-button-close", ["my-kde-button-close"], group="actions")
def button_close(s):
    box(s, 0, 0, 16, 16)
    line(s, BUTTON_CLOSE_X, width=BUTTON_CLOSE_WIDTH)


@symbolic("window-minimize", ["window-minimize"], group="actions")
def minimize(s):
    box(s, 0, 0, 16, 16)
    line(s, "M1 13h14")


@symbolic("window-maximize", ["window-maximize", "view-fullscreen"], group="actions")
def maximize(s):
    box(s, 0, 0, 16, 16)
    ev(s, rr(0, 0, 16, 16, 2.6) + rr(2, 2, 12, 12, .8))


@symbolic("window-restore", ["window-restore", "view-restore"], group="actions")
def restore(s):
    box(s, 0, 0, 16, 16)
    line(s, "M5 1h8a2 2 0 0 1 2 2v8")
    ev(s, rr(0, 4, 12, 12, 2.4) + rr(2, 6, 8, 8, .6))


# --- add, remove
@symbolic("list-add", ["list-add", "add", "value-increase", "zoom-in-small"], group="actions")
def add(s):
    box(s, 0, 0, 16, 16)
    line(s, "M8 1v14M1 8h14")


@symbolic("list-remove", ["list-remove", "remove", "value-decrease", "zoom-out-small"], group="actions")
def remove(s):
    box(s, 0, 0, 16, 16)
    line(s, "M1 8h14")


# --- editing
@symbolic("edit-copy", ["edit-copy", "edit-duplicate"], group="actions")
def copy(s):
    box(s, 0, 0, 16, 16)
    line(s, "M1 11V3a2 2 0 0 1 2-2h8")
    body(s, rr(4, 4, 12, 12, 2.2))


@symbolic("edit-cut", ["edit-cut"], group="actions")
def cut(s):
    box(s, 0, 0, 16, 16)
    line(s, circle(3.6, 12.4, 2.6) + circle(12.4, 12.4, 2.6))
    line(s, "M5.5 10 11.4 1M10.5 10 4.6 1")


# user-trash too: in a 22 px slot (Dolphin's places, which name the trash user-trash whatever the
# bookmark says, dolphinplacesmodelsingleton.cpp) the glyph stands first; at other sizes the app tile
@symbolic("edit-delete", ["edit-delete", "delete", "entry-delete", "user-trash"], group="actions")
def delete(s):
    box(s, 0, 0, 16, 16)
    body(s, TRASH)


@symbolic("edit-find", ["edit-find", "search", "system-search", "find", "edit-find-replace"], group="actions")
def find(s):
    box(s, 0, 0, 16, 16)
    line(s, circle(6.6, 6.6, 5.6) + "M10.8 10.8 15 15")


UNDO = "M4 2 1 5l3 3M1 5h9.5a4.5 4.5 0 0 1 0 9H6"


@symbolic("edit-undo", ["edit-undo", "undo"], group="actions")
def undo(s):
    box(s, 0, 1, 16, 15)
    line(s, UNDO)


@symbolic("edit-redo", ["edit-redo", "redo"], group="actions")
def redo(s):
    box(s, 0, 1, 16, 15)
    s.add('<g transform="matrix(-1 0 0 1 16 0)">')
    line(s, UNDO)
    s.add('</g>')


@symbolic("edit-clear", ["edit-clear", "edit-clear-locationbar-rtl", "edit-clear-locationbar-ltr"], group="actions")
def clear(s):
    box(s, 0, 2, 16, 14)
    body(s, "M5.4 2H14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5.4a1.6 1.6 0 0 1-1.2-.5L.4 8.9a1.4 1.4 0 0 1 0-1.8l3.8-4.6A1.6 1.6 0 0 1 5.4 2z" + cross(10.2, 8, 2.4))


# --- settings: a gear with a hole; eight teeth
def gear(cx, cy, ro, ri, hole, teeth=8, tw=.42):
    """a gear: teeth from ri to ro, tw the tooth's half width at the tip as a fraction of the pitch"""
    pts = []
    step = 360 / teeth
    for i in range(teeth):
        a = i * step
        for da, r in ((-step * .5 + step * .12, ri), (-step * tw * .55, ro), (step * tw * .55, ro), (step * .5 - step * .12, ri)):
            pts.append(polar(cx, cy, r, a + da))
    d = "M" + "L".join(pt(p) for p in pts) + "z"
    return d + circle(cx, cy, hole)


@symbolic("configure", ["configure", "settings-configure", "emblem-system"], group="actions")
def configure(s):
    box(s, 0, 0, 16, 16)
    body(s, gear(8, 8, 8, 5.9, 2.4))


@symbolic("open-menu", ["open-menu", "application-menu", "hamburger-menu", "overflow-menu"], group="actions")
def menu(s):
    box(s, 0, 1, 16, 15)
    ev(s, rr(0, 1, 16, 2, 1) + rr(0, 7, 16, 2, 1) + rr(0, 13, 16, 2, 1))


@symbolic("view-more", ["view-more", "view-more-horizontal", "overflow-menu-horizontal", "overflow-menu-left", "overflow-menu-right"], group="actions")
def more(s):
    box(s, 0, 6, 16, 10)
    ev(s, circle(2, 8, 2) + circle(8, 8, 2) + circle(14, 8, 2))


@symbolic("checkbox", ["dialog-ok", "object-select", "answer-correct"], group="actions")
def ok(s):
    box(s, 0, 2, 16, 14)
    line(s, "M1 8.4 5.6 13 15 3")
