"""Ion symbolic icons: networks (Wi-Fi, wired, mobile, VPN, flight mode) and Bluetooth.

One fan for every Wi-Fi state, one socket for every wired state, one signal wedge for every mobile state,
one capsule for every Bluetooth state; the signal level is the part lit in the highlight, the rest is a
ghost of the same shape (the approved Wi-Fi, 2026-12-16).
"""

import math

from core import symbolic
from sym_status_kit import arc, body, box, circle, ev, f, ghost, line, rr, sector

# --- Wi-Fi: a fan with its point at (8, 14), radius 12, as wide as the box; frame 16 x 12 on y 2..14
AX, AY, R = 8, 14, 12
HALF = math.degrees(math.asin(8 / R))
LEVELS = {0: 0, 20: .38, 40: .54, 60: .69, 80: .85, 100: 1}


def fan(r):
    return sector(AX, AY, r, -HALF, HALF)


def _lock(s, x, y, cut=True):
    """a small padlock with its body's top left at (x, y): body 5 x 3.4, shackle 2 above"""
    if cut:
        s.add('<path d="%s" class="ColorScheme-Background" fill="currentColor"/>' % rr(x - 1, y - 3.4, 7, 6.8, 2))
    line(s, "M%s %sV%sa1.5 1.5 0 0 1 3 0V%s" % (f(x + 1), f(y + .2), f(y - .9), f(y + .2)), "text", 1.2)
    ev(s, rr(x, y, 5, 3.4, .8))


def _wifi(s, level, locked=False):
    box(s, 0, 2, 16, 14)
    ghost(s, fan(R))
    if LEVELS[level]:
        ev(s, fan(R * LEVELS[level]), "text")
    if locked:
        _lock(s, 11, 10.6)


for _lv in LEVELS:
    _names = {0: ["network-wireless-signal-none", "network-wireless-connected-00", "nm-signal-00"],
              20: ["network-wireless-signal-weak", "network-wireless-connected-25", "network-wireless-connected-20", "nm-signal-25"],
              40: ["network-wireless-signal-ok", "network-wireless-connected-50", "network-wireless-connected-40", "nm-signal-50"],
              60: ["network-wireless-signal-good", "network-wireless", "network-wireless-connected-75", "network-wireless-connected-60",
                   "nm-signal-75", "network-wireless-on"],
              80: ["network-wireless-connected-80"],
              100: ["network-wireless-signal-excellent", "network-wireless-connected-100", "nm-signal-100"]}[_lv]
    symbolic("network-wireless-%d" % _lv, ["network-wireless-%d" % _lv] + _names, group="network")(
        lambda s, lv=_lv: _wifi(s, lv))
    symbolic("network-wireless-%d-locked" % _lv, ["network-wireless-%d-locked" % _lv] + [n + "-locked" for n in _names if n.startswith("network-wireless-signal")],
             group="network")(lambda s, lv=_lv: _wifi(s, lv, True))


@symbolic("network-wireless-disconnected", ["network-wireless-disconnected", "network-wireless-off", "network-offline",
                                            "nm-no-connection", "network-unavailable", "network-wireless-available"], group="network")
def wifi_off(s):
    box(s, 0, 2, 16, 14)
    ghost(s, fan(R))
    line(s, "M3.2 4.4 12.4 11.6")


@symbolic("network-wireless-acquiring", ["network-wireless-acquiring"], group="network")
def wifi_acquiring(s):
    box(s, 0, 2, 16, 14)
    ghost(s, fan(R))
    ev(s, fan(R * LEVELS[20]), "text")
    line(s, arc(AX, AY, R * .72, -HALF + 9, HALF - 9), "text")


# --- wired: an Ethernet socket; its contacts lit when connected; frame 16 x 14 on y 1..15
SOCKET = rr(0, 1, 16, 14, 2.6) + "M2.6 3h10.8a.6.6 0 0 1 .6.6V10h-2v2h-2v1H6v-1H4v-2H2V3.6a.6.6 0 0 1 .6-.6z"
PINS = "".join("M%g 3h1v2.4h-1z" % x for x in (4, 6, 9, 11))


def _wired(s, pins):
    box(s, 0, 1, 16, 15)
    body(s, SOCKET)
    if pins:
        ev(s, PINS, pins)


@symbolic("network-wired", ["network-wired", "nm-device-wired", "network-wired-available"], group="network")
def wired(s):
    _wired(s, None)


@symbolic("network-wired-activated", ["network-wired-activated", "network-connect"], group="network")
def wired_on(s):
    _wired(s, "text")


@symbolic("network-wired-disconnected", ["network-wired-disconnected", "network-wired-unavailable", "network-disconnect"], group="network")
def wired_off(s):
    box(s, 0, 1, 16, 15)
    ghost(s, SOCKET)
    line(s, "M1.6 2.6 14.4 13.4")


@symbolic("network-wired-activated-limited", ["network-wired-activated-limited", "network-limited"], group="network")
def wired_limited(s):
    _wired(s, "neutral")


# --- VPN: a shield with a keyhole
SHIELD = ("M8 0 15 2.4V7.4c0 4.2-2.8 7.2-7 8.6C3.8 14.6 1 11.6 1 7.4V2.4z"
          "M7 8.13A2 2 0 1 1 9 8.13V11a1 1 0 0 1-2 0z")


@symbolic("network-vpn", ["network-vpn", "security-high"], group="network")
def vpn(s):
    box(s, 1, 0, 15, 16)
    body(s, SHIELD)


# --- mobile: a wedge rising to the right, lit up to the level; frame 16 x 12 on y 2..14
MOBILE = {0: 0, 20: 4, 40: 7, 60: 10, 80: 13, 100: 16}
TECH = ["", "-5g", "-edge", "-gprs", "-hsdpa", "-hspa", "-hsupa", "-lte", "-umts"]


def wedge(x):
    return "M0 14H%sV%sz" % (f(x), f(14 - x * 12 / 16))


def _mobile(s, level, locked=False):
    box(s, 0, 2, 16, 14)
    ghost(s, "M0 14H14.6c.8 0 1.4-.6 1.4-1.4V2z")
    x = MOBILE[level]
    if x == 16:
        ev(s, "M0 14H14.6c.8 0 1.4-.6 1.4-1.4V2z", "text")
    elif x:
        ev(s, wedge(x), "text")
    if locked:
        _lock(s, 0, 5.2, cut=False)


for _lv in MOBILE:
    symbolic("network-mobile-%d" % _lv, ["network-mobile-%d%s" % (_lv, t) for t in TECH], group="network")(lambda s, lv=_lv: _mobile(s, lv))
    symbolic("network-mobile-%d-locked" % _lv, ["network-mobile-%d%s-locked" % (_lv, t) for t in TECH], group="network")(
        lambda s, lv=_lv: _mobile(s, lv, True))


@symbolic("network-mobile-off", ["network-mobile-off", "network-mobile-available", "network-mobile-on"], group="network")
def mobile_off(s):
    box(s, 0, 2, 16, 14)
    ghost(s, "M0 14H14.6c.8 0 1.4-.6 1.4-1.4V2z")


# --- flight mode: a plane, nose up
PLANE = ("M8 0c.6 0 1 .6 1 1.4V5.6l6.4 3.8c.4.2.6.5.6.9v.9L9 9.4v3.2l2.4 1.6c.2.1.3.3.3.5V16L8 15l-3.7 1v-1.3"
         "c0-.2.1-.4.3-.5L7 12.6V9.4l-7 1.8v-.9c0-.4.2-.7.6-.9L7 5.6V1.4C7 .6 7.4 0 8 0z")


@symbolic("network-flightmode-on", ["network-flightmode-on", "flightmode-on", "airplane-mode", "airplane-mode-on"], group="network")
def flight_on(s):
    box(s, 0, 0, 16, 16)
    body(s, PLANE, "text")


@symbolic("network-flightmode-off", ["network-flightmode-off", "flightmode-off", "airplane-mode-off", "airplane-mode-disabled"], group="network")
def flight_off(s):
    box(s, 0, 0, 16, 16)
    body(s, PLANE)


# --- Bluetooth: the approved capsule with the rune cut through it; frame 10 x 16 on x 3..13
CAPSULE = rr(3, 0, 10, 16, 5)
RUNE = "M5.4 5.7 10.5 10.3 8 12.6V3.4l2.5 2.3-5.1 4.6"


def _bluetooth(s, role, opacity=None):
    box(s, 3, 0, 13, 16)
    if opacity is None:
        body(s, CAPSULE, role)
    else:
        ghost(s, CAPSULE, opacity)
    line(s, RUNE, "background", 1.4)


@symbolic("bluetooth-active", ["network-bluetooth-activated", "preferences-system-bluetooth-activated", "bluetooth-active",
                               "bluetooth-paired", "network-bluetooth-activated-locked"], group="network")
def bluetooth_active(s):
    # a device is connected: two dots beside the capsule, now that no status glyph has a colour of its
    # own (2026-12-23, the user: the bar's icons in one colour)
    _bluetooth(s, "text")
    box(s, 0, 0, 16, 16)
    body(s, circle(1.2, 8, 1.2) + circle(14.8, 8, 1.2))


@symbolic("bluetooth-online", ["network-bluetooth", "preferences-system-bluetooth-symbolic", "bluetooth-online", "bluetooth",
                               "network-wireless-bluetooth"], group="network")
def bluetooth_on(s):
    _bluetooth(s, "text")


@symbolic("bluetooth-inactive", ["network-bluetooth-inactive", "preferences-system-bluetooth-inactive", "bluetooth-inactive",
                                 "bluetooth-disabled", "bluetooth-offline"], group="network")
def bluetooth_off(s):
    _bluetooth(s, "text", .3)
