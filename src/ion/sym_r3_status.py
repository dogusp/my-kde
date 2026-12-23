"""Ion symbolic icons, round 3: what the tray and notifications show that rounds 1 and 2 left open (limited
Wi-Fi, a locked wired link, the lock keys, the virtual keyboard and the layout, blocked sleep, a UPS and a
keyboard's battery, rotation lock, disk quota, temperature, sync states, busy updates).

Every one is a round-1 silhouette in one of its states: the level lit in its colour, a badge in the corner
(sym_actions_kit's 9..16 square), or a ghost struck through.
"""

import math

from core import symbolic
from sym_actions_kit import b_arrow, b_clock, b_lock, badge_room, notched
from sym_r3_kit import b_battery, b_flag, ext, use
from sym_status_kit import body, box, circle, dot, ev, f, ghost, hull, line, outline, polar, pt, rr, sector

# --- Wi-Fi with limited connectivity: the fan of network-wireless-*, its level in the neutral colour
for _lv in (0, 20, 40, 60, 80, 100):
    def _limited(s, lv=_lv):
        fan, R, LEVELS = (ext("network-wireless-60", n) for n in ("fan", "R", "LEVELS"))
        box(s, 0, 2, 16, 14)
        ghost(s, fan(R))
        if LEVELS[lv]:
            ev(s, fan(R * LEVELS[lv]), "neutral")
    symbolic("network-wireless-%d-limited" % _lv, ["network-wireless-%d-limited" % _lv], group="r3-status")(_limited)


@symbolic("network-wired-activated-locked", ["network-wired-activated-locked"], group="r3-status")
def wired_locked(s):
    use(s, "network-wired-activated")
    ext("network-wireless-60", "_lock")(s, 11, 10.6)


# --- the lock keys: a key cap's outline, what it locks inside (a solid cap weighed twice its neighbours in the tray)
KEYCAP = rr(0, 0, 16, 16, 3.2) + rr(1.5, 1.5, 13, 13, 2)


@symbolic("input-caps-on", ["input-caps-on"], group="r3-status")
def caps_on(s):
    box(s, 0, 0, 16, 16)
    body(s, KEYCAP + "M8 3.5l4.5 4.5H10v3.5H6V8H3.5z")


@symbolic("input-num-on", ["input-num-on"], group="r3-status")
def num_on(s):
    box(s, 0, 0, 16, 16)
    body(s, KEYCAP + "M9 3.5v7h1.5v2h-5v-2H7V6.6L5.9 7.7 4.5 6.3 7.3 3.5z")


# --- the keyboard raised for a badge (sym_r3_ui's), the layout a globe
def _keyboard_badged(s):
    box(s, 0, 0, 16, 16)
    body(s, notched(0, 0, 16, 12, 2.2) + ext("configure-shortcuts", "KEYS_TOP"))


@symbolic("keyboard-layout", ["keyboard-layout"], group="r3-status")
def keyboard_layout(s):
    _keyboard_badged(s)
    b_flag(s)


@symbolic("input-keyboard-battery", ["input-keyboard-battery"], group="r3-status")
def keyboard_battery(s):
    _keyboard_badged(s)
    b_battery(s)


@symbolic("input-keyboard-virtual-on", ["input-keyboard-virtual-on"], group="r3-status")
def virtual_on(s):
    box(s, 0, 2, 16, 14)
    body(s, ext("input-keyboard", "KEYBOARD"))


@symbolic("input-keyboard-virtual-off", ["input-keyboard-virtual-off"], group="r3-status")
def virtual_off(s):
    box(s, 0, 2, 16, 14)
    ghost(s, ext("input-keyboard", "KEYBOARD"), .35)
    line(s, "M1.6 2.6 14.4 13.4")


@symbolic("input-keyboard-virtual-show", ["input-keyboard-virtual-show"], group="r3-status")
def virtual_show(s):
    _keyboard_badged(s)
    b_arrow(s, 0)


@symbolic("input-keyboard-virtual-hide", ["input-keyboard-virtual-hide"], group="r3-status")
def virtual_hide(s):
    _keyboard_badged(s)
    b_arrow(s, 180)


# --- sleep blocked or allowed: system-suspend's moon with the padlock badge
def _sleep(s, locked):
    box(s, 0, 0, 16, 16)
    body(s, ext("system-suspend", "MOON"))
    badge_room(s)
    b_lock(s, open_=not locked)


@symbolic("system-suspend-inhibited", ["system-suspend-inhibited"], group="r3-status")
def sleep_blocked(s):
    _sleep(s, True)


@symbolic("system-suspend-uninhibited", ["system-suspend-uninhibited"], group="r3-status")
def sleep_allowed(s):
    _sleep(s, False)


# --- a UPS: the battery case, full, with the plug in the badge's corner
@symbolic("battery-ups", ["battery-ups-symbolic"], group="r3-status")
def ups(s):
    box(s, 0, 0, 16, 16)
    case, nub = ext("battery-050", "CASE"), ext("battery-050", "NUB")
    s.add('<g transform="translate(0 -3)">')
    ev(s, case + nub, "text", .6)
    body(s, rr(2, 5, 10, 6, 1.1), "positive")
    s.add('</g>')
    badge_room(s)
    ev(s, "M10 12h5v1.6a2.4 2.4 0 0 1-2.4 2.4h-.2A2.4 2.4 0 0 1 10 13.6z" + rr(10.6, 9, 1.4, 3.4, .7) + rr(13, 9, 1.4, 3.4, .7))


# --- rotation lock: object-rotate-right's arrow round the frame, or the phone upright or lying
@symbolic("rotation-locked", ["rotation-locked"], group="r3-status")
def rotation_locked(s):
    use(s, "object-rotate-right")
    badge_room(s)
    b_lock(s)


def _phone_locked(s, landscape):
    box(s, 0, 0, 16, 16)
    if landscape:
        s.add('<g transform="rotate(-90 8 8)">')
    body(s, ext("phone", "PHONE"))
    if landscape:
        s.add('</g>')
    badge_room(s)
    b_lock(s)


@symbolic("rotation-locked-portrait", ["rotation-locked-portrait"], group="r3-status")
def rotation_portrait(s):
    _phone_locked(s, False)


@symbolic("rotation-locked-landscape", ["rotation-locked-landscape"], group="r3-status")
def rotation_landscape(s):
    _phone_locked(s, True)


# --- disk quota: a pie, the share used in the colour of its urgency
def _quota(s, used, role):
    box(s, 0, 0, 16, 16)
    ghost(s, circle(8, 8, 8))
    ev(s, sector(8, 8, 8, 0, used * 360), role)


for _key, _used, _role in (("disk-quota", .5, "text"), ("disk-quota-low", .25, "positive"),
                           ("disk-quota-high", .75, "neutral"), ("disk-quota-critical", .9, "negative")):
    symbolic(_key, [_key], group="r3-status")(lambda s, u=_used, r=_role: _quota(s, u, r))


# --- temperature: a thermometer, the column up to the level in the colour of the reading
TUBE = "M8 0a3 3 0 0 1 3 3v6.35A4 4 0 1 1 5 9.35V3a3 3 0 0 1 3-3z"
BORE_TOP = 2


def bore(top):
    """the bore from TOP down, the bulb's hole round (8, 12)"""
    return "M8 %sa1 1 0 0 1 1 1v%sA2 2 0 1 1 7 10.27V%sa1 1 0 0 1 1-1z" % (f(top), f(10.27 - top - 1), f(top + 1))


def _thermo(s, level, role):
    box(s, 4, 0, 12, 16)
    body(s, TUBE + bore(BORE_TOP))
    ev(s, bore(level), role)


for _key, _top, _role in (("temperature-cold", 8, "highlight"), ("temperature-normal", 5, "positive"), ("temperature-warm", 2, "negative")):
    symbolic(_key, [_key], group="r3-status")(lambda s, t=_top, r=_role: _thermo(s, t, r))


# --- states: update-none's disc (state-ok) with what is happening knocked out
DISC = circle(8, 8, 8)


def sync_arrow(cx, cy, r, w, a0, a1, head=1.6):
    """an arrow along a circle as one closed outline (so it can be a hole): a band w wide from a0 to a1
    (degrees, clockwise from twelve), then a head reaching head * 2 + w past a1, as wide as w + 2 * head"""
    ro, ri, hw = r + w / 2, r - w / 2, w / 2 + head
    tip = a1 + math.degrees((hw * 1.1) / r)
    big = 1 if a1 - a0 > 180 else 0
    return ("M%sA%s %s 0 %d 1 %sL%sL%sL%sL%sA%s %s 0 %d 0 %sz" % (
        pt(polar(cx, cy, ro, a0)), f(ro), f(ro), big, pt(polar(cx, cy, ro, a1)), pt(polar(cx, cy, r + hw, a1)),
        pt(polar(cx, cy, r, tip)), pt(polar(cx, cy, r - hw, a1)), pt(polar(cx, cy, ri, a1)), f(ri), f(ri), big,
        pt(polar(cx, cy, ri, a0))))


@symbolic("state-sync", ["state-sync"], group="r3-status")
def state_sync(s):
    box(s, 0, 0, 16, 16)
    body(s, DISC + sync_arrow(8, 8, 4, 1.8, 200, 320) + sync_arrow(8, 8, 4, 1.8, 20, 140), "highlight")


@symbolic("state-pause", ["state-pause"], group="r3-status")
def state_pause(s):
    box(s, 0, 0, 16, 16)
    body(s, DISC + rr(5, 4, 2, 8, 1) + rr(9, 4, 2, 8, 1), "neutral")


@symbolic("state-offline", ["state-offline"], group="r3-status")
def state_offline(s):
    box(s, 0, 0, 16, 16)
    ghost(s, DISC + rr(4, 7, 8, 2, 1), .45)


@symbolic("state-download", ["state-download"], group="r3-status")
def state_download(s):
    box(s, 0, 0, 16, 16)
    body(s, DISC + "M7 3.4h2V8h2.9L8 12.4 4.1 8H7z", "highlight")


# --- an update in progress: system-software-update's disc with the busy dot
@symbolic("update-busy", ["update-busy"], group="r3-status")
def update_busy(s):
    use(s, "system-software-update")
    dot(s, 13.2, 2.8, 2.4, "highlight")


# --- mount: media-eject's triangle and bar, the triangle turned to point into the bar
@symbolic("media-mount", ["media-mount"], group="r3-status")
def mount(s):
    box(s, 0, 1, 16, 15)
    body(s, hull([(1.4, 2.4), (14.6, 2.4), (8, 8.6)], 1.4) + rr(0, 12, 16, 3, 1.5))
