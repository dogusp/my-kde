"""Ion symbolic icons: notifications, updates, dialogs and emblems.

The bell keeps one frame whether a badge sits on it or not. Dialog and emblem signs are discs and a
triangle in their status colour with the mark knocked out (real holes), so they hold on any ground and
in a selected row.
"""

from core import symbolic
from sym_status_kit import body, box, circle, cross, dot, ghost, hull, line, outline, polar, rr

# --- the bell: frame 14.4 x 16 on x .8..15.2; the badge sits in its top right
BELL = ("M2.4 11V5.6a5.6 5.6 0 0 1 11.2 0V11l1.2 1.1c.5.4.2.9-.4.9H1.6c-.6 0-.9-.5-.4-.9z" + rr(6, 14, 4, 2, 1))


def _bell(s, badge=None, opacity=None):
    box(s, .8, 0, 15.2, 16)
    if opacity is None:
        body(s, BELL)
    else:
        ghost(s, BELL, opacity)
    if badge:
        dot(s, 11.8, 3.4, 2.4, badge)


@symbolic("notification-inactive", ["notification-inactive", "notification-empty", "notifications",
                                    "preferences-desktop-notification-bell-symbolic", "notification-progress-inactive"], group="notify")
def bell(s):
    _bell(s)


@symbolic("notification-active", ["notification-active", "notification-new", "notifications-new"], group="notify")
def bell_unread(s):
    _bell(s, "negative")


@symbolic("notification-progress-active", ["notification-progress-active"], group="notify")
def bell_progress(s):
    _bell(s, "text")


@symbolic("notification-disabled", ["notification-disabled", "notifications-disabled", "notification-inactive-disabled"], group="notify")
def bell_off(s):
    _bell(s, opacity=.35)
    line(s, "M2.6 2 13.4 14")


# --- updates: a disc with an arrow knocked out; the badge says how urgent
UPDATE = circle(8, 8, 8) + "M7 3.4h2V8h2.9L8 12.4 4.1 8H7z"


def _update(s, badge=None):
    box(s, 0, 0, 16, 16)
    body(s, UPDATE)
    if badge:
        dot(s, 13.2, 2.8, 2.4, badge)


@symbolic("system-software-update", ["system-software-update", "update-low", "system-upgrade", "install", "software-updates-updates"], group="notify")
def update(s):
    _update(s)


@symbolic("update-medium", ["update-medium", "kpackagekit-updates"], group="notify")
def update_medium(s):
    _update(s, "neutral")


@symbolic("update-high", ["update-high", "kpackagekit-security", "kpackagekit-important", "software-updates-security", "software-updates-important"], group="notify")
def update_high(s):
    _update(s, "negative")


CHECK = outline([(4.3, 8.3), (6.9, 10.9), (11.7, 5.7)], 2)


@symbolic("update-none", ["update-none", "task-complete", "state-ok"], group="notify")
def update_none(s):
    box(s, 0, 0, 16, 16)
    body(s, circle(8, 8, 8) + CHECK)


# --- dialogs: discs and a triangle in their status colour, the mark a hole
DISC = circle(8, 8, 8)
QUESTION = outline([polar(8, 5.6, 2.5, a) for a in range(-75, 151, 15)] + [(8, 9.2), (8, 9.8)], 2) + circle(8, 12.6, 1.1)
TRIANGLE = hull([(8, 2.6), (14.4, 13.4), (1.6, 13.4)], 1.6)


@symbolic("dialog-information", ["dialog-information", "state-information", "emblem-information", "data-information", "help-about",
                                 "help-hint", "showinfo"], group="notify")
def information(s):
    box(s, 0, 0, 16, 16)
    body(s, DISC + circle(8, 4.4, 1.2) + rr(7, 6.6, 2, 6, 1), "highlight")


@symbolic("dialog-question", ["dialog-question", "emblem-question", "data-question", "help-contextual", "help-whatsthis", "help-contents"], group="notify")
def question(s):
    box(s, 0, 0, 16, 16)
    body(s, DISC + QUESTION, "highlight")


@symbolic("dialog-warning", ["dialog-warning", "state-warning", "emblem-warning", "data-warning", "security-medium"], group="notify")
def warning(s):
    box(s, 0, 1, 16, 15)
    body(s, TRIANGLE + rr(7, 5.2, 2, 5.2, 1) + circle(8, 12.2, 1.1), "neutral")


@symbolic("dialog-error", ["dialog-error", "state-error", "emblem-error", "data-error", "script-error", "security-low"], group="notify")
def error(s):
    box(s, 0, 0, 16, 16)
    body(s, DISC + cross(8, 8, 3, 2), "negative")


@symbolic("dialog-positive", ["dialog-positive", "emblem-ok", "emblem-checked", "emblem-success", "data-success", "dialog-ok-apply",
                              "checkmark"], group="notify")
def positive(s):
    box(s, 0, 0, 16, 16)
    body(s, DISC + CHECK, "positive")


@symbolic("emblem-important", ["emblem-important", "emblem-urgent", "state-important"], group="notify")
def important(s):
    box(s, 0, 0, 16, 16)
    body(s, DISC + rr(7, 3.4, 2, 6.4, 1) + circle(8, 12.2, 1.2), "negative")


# --- stars: the favourite lit, the unchosen a ghost
def star(cx, cy, r, ri):
    pts = [polar(cx, cy, r if i % 2 == 0 else ri, i * 36) for i in range(10)]
    return "M" + "L".join("%.3f %.3f" % p for p in pts) + "z"


STAR = star(8, 8.6, 8.4, 3.6)


@symbolic("starred", ["starred", "emblem-favorite", "rating", "bookmarks", "favorite"], group="notify")
def starred(s):
    body(s, STAR, "highlight")


@symbolic("non-starred", ["non-starred", "rating-unrated", "unfavorite"], group="notify")
def non_starred(s):
    ghost(s, STAR, .35)
