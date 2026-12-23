"""Ion symbolic icons: devices (input, computers, storage, printer, cameras, the phone).

Bodies in the text colour with their working parts knocked out; a device in use lights its working part
(a camera's lens, the phone's screen) in the highlight, a device switched off is a ghost struck through.
"""

from core import symbolic
from sym_status_kit import body, box, circle, ev, ghost, line, rr

# --- input
KEYS = "".join(rr(x, y, 2, 2, .5) for y in (4, 7) for x in (2, 5, 9, 12)) + rr(4, 10, 8, 2, .8)
KEYBOARD = rr(0, 2, 16, 12, 2.2) + KEYS


@symbolic("input-keyboard", ["input-keyboard", "keyboard", "input-keyboard-virtual"], group="devices")
def keyboard(s):
    box(s, 0, 2, 16, 14)
    body(s, KEYBOARD)


@symbolic("input-keyboard-brightness", ["input-keyboard-brightness", "keyboard-brightness"], group="devices")
def keyboard_brightness(s):
    box(s, 0, 0, 16, 16)
    body(s, rr(0, 6, 16, 10, 2) + "".join(rr(x, 8, 2, 2, .5) for x in (2, 5, 9, 12)) + rr(4, 11, 8, 2, .8))
    line(s, "M8 1v2.2M3.6 1.8l1 1.4M12.4 1.8l-1 1.4", "text")


MOUSE = rr(3, 0, 10, 16, 5) + rr(7, 3, 2, 4, 1)


@symbolic("input-mouse", ["input-mouse", "mouse"], group="devices")
def mouse(s):
    box(s, 3, 0, 13, 16)
    body(s, MOUSE)


TOUCHPAD = rr(0, 1, 16, 14, 2.4) + rr(2, 3, 12, 7, 1) + rr(2, 11, 5, 2, .8) + rr(9, 11, 5, 2, .8)


@symbolic("input-touchpad", ["input-touchpad", "input-touchpad-on", "touchpad_enabled"], group="devices")
def touchpad(s):
    box(s, 0, 1, 16, 15)
    body(s, TOUCHPAD)


@symbolic("input-touchpad-off", ["input-touchpad-off", "touchpad_disabled"], group="devices")
def touchpad_off(s):
    box(s, 0, 1, 16, 15)
    ghost(s, TOUCHPAD, .35)
    line(s, "M1.6 2.6 14.4 13.4")


# --- computers
@symbolic("computer", ["computer", "computer-desktop"], group="devices")
def computer(s):
    box(s, 0, 1, 16, 15)
    ev(s, rr(0, 2, 10, 8, 1.6) + rr(1, 3, 8, 6, .6))
    ev(s, "M4 10h2v2H4z" + rr(2, 12, 6, 2, 1))
    body(s, rr(11, 1, 5, 14, 1.2) + "M12 3h3v1h-3z" + circle(13.5, 12, .9))


@symbolic("computer-laptop", ["computer-laptop", "laptop", "computer-notebook"], group="devices")
def laptop(s):
    box(s, 0, 2, 16, 14)
    ev(s, rr(1, 2, 14, 9, 1.6) + rr(3, 4, 10, 6, .6))
    body(s, rr(0, 12, 16, 2, 1))


# --- storage
@symbolic("drive-removable-media", ["drive-removable-media-symbolic", "media-removable-symbolic", "drive-removable-media-usb-symbolic", "drive-removable-media-usb-pendrive-symbolic",
                                    "device-notifier", "media-flash-symbolic"], group="devices")
def usb_stick(s):
    box(s, 3, 0, 13, 16)
    ev(s, rr(5, 0, 6, 5, .8) + "M6.5 2h1v1h-1zM8.5 2h1v1h-1z")
    body(s, rr(3, 6, 10, 10, 2))


@symbolic("drive-harddisk", ["drive-harddisk-symbolic", "harddrive-symbolic", "drive-harddisk-root-symbolic", "drive-partition-symbolic"], group="devices")
def harddisk(s):
    box(s, 0, 3, 16, 13)
    body(s, rr(0, 3, 16, 10, 2.2) + rr(2, 9, 7, 2, 1) + circle(12.6, 10, 1.1))


@symbolic("media-optical", ["media-optical-symbolic", "drive-optical-symbolic", "media-optical-audio-symbolic", "media-optical-data-symbolic", "media-optical-cd-symbolic"], group="devices")
def optical(s):
    box(s, 0, 0, 16, 16)
    body(s, circle(8, 8, 8) + circle(8, 8, 2.2))


# --- printer: paper in, the body with its slot, paper out
@symbolic("printer", ["printer", "printer-printing", "document-print"], group="devices")
def printer(s):
    box(s, 0, 0, 16, 16)
    ev(s, rr(3, 0, 10, 3, 1))
    body(s, "M2 4h12a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-1v-2H3v2H2a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z" + circle(13, 7, .9))
    ev(s, rr(4, 11, 8, 5, .8))


@symbolic("printer-error", ["printer-error", "printer-warning"], group="devices")
def printer_error(s):
    printer(s)
    s.add('<circle cx="12.6" cy="12.6" r="3.4" class="ColorScheme-Background" fill="currentColor"/>')
    s.add('<circle cx="12.6" cy="12.6" r="2.4" class="ColorScheme-NegativeText" fill="currentColor"/>')


# --- cameras
CAMERA = ("M0 5.4A2.4 2.4 0 0 1 2.4 3h2l1.2-1.4C5.9 1.2 6.2 1 6.7 1h2.6c.5 0 .8.2 1.1.6L11.6 3h2A2.4 2.4 0 0 1 16 5.4v7.2"
          "A2.4 2.4 0 0 1 13.6 15H2.4A2.4 2.4 0 0 1 0 12.6z" + circle(8, 8.8, 3.8))


@symbolic("camera-photo", ["camera-photo", "camera"], group="devices")
def camera(s):
    box(s, 0, 1, 16, 15)
    body(s, CAMERA)
    ev(s, circle(8, 8.8, 2))


WEBCAM = circle(8, 6.4, 6.4) + circle(8, 6.4, 3)


def _webcam(s, lens=None, off=False):
    box(s, 1.6, 0, 14.4, 16)
    if off:
        ghost(s, WEBCAM, .35)
        ghost(s, rr(3, 14.4, 10, 1.6, .8) + "M7 12.6h2v1.8H7z", .35)
        line(s, "M2.6 1.4 13.4 13.4")
        return
    body(s, WEBCAM)
    ev(s, rr(3, 14.4, 10, 1.6, .8) + "M7 12.6h2v1.8H7z")
    if lens:
        ev(s, circle(8, 6.4, 1.8), lens)


@symbolic("camera-web", ["camera-web", "camera-ready", "webcam"], group="devices")
def webcam(s):
    _webcam(s, "text")


@symbolic("camera-on", ["camera-on"], group="devices")
def webcam_on(s):
    _webcam(s, "text")


@symbolic("camera-off", ["camera-off", "camera-disabled", "video-off"], group="devices")
def webcam_off(s):
    _webcam(s, off=True)


# --- the phone (KDE Connect): the screen lit when a device is connected
PHONE = rr(3, 0, 10, 16, 2.4) + rr(5, 2, 6, 10, .6) + rr(6.5, 13.4, 3, 1.2, .6)


@symbolic("phone", ["phone", "smartphone", "kdeconnect-tray-off", "kdeconnect-disconnected", "pda"], group="devices")
def phone(s):
    box(s, 3, 0, 13, 16)
    body(s, PHONE)


@symbolic("kdeconnect-tray", ["kdeconnect-tray", "kdeconnectindicator", "kdeconnectindicatordark", "kdeconnect-connected"], group="devices")
def phone_connected(s):
    box(s, 3, 0, 13, 16)
    body(s, PHONE)
    ev(s, rr(6, 3, 4, 8, .4), "text")
