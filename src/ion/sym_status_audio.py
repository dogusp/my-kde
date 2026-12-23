"""Ion symbolic icons: sound (the volume and microphone families, headphones).

One speaker for every volume state and one microphone for every input state; each family keeps one
frame (kit.box), so the speaker does not move or grow as the waves come and go.
"""

from core import symbolic
from sym_status_kit import arc, body, box, ghost, line, rr

# the speaker: magnet 0..3.7, cone to x 9, 2.2..13.8 tall; frame 16 x 12 on y 2..14
SPEAKER = ("M0 6a1 1 0 0 1 1-1H3.7L7.4 2.4c.7-.5 1.6-.1 1.6.8v9.6c0 .9-.9 1.3-1.6.8L3.7 11H1a1 1 0 0 1-1-1z")
CX, CY = 8.2, 8
WAVE1 = arc(CX, CY, 3.6, 45, 135)
WAVE2 = arc(CX, CY, 6.8, 44, 136)


def _speaker(s):
    box(s, 0, 2, 16, 14)
    body(s, SPEAKER)


def _waves(s, lit, outer="text"):
    """lit: 0, 1 or 2 waves in the highlight; the absent outer wave is a ghost when the inner one is lit"""
    if lit >= 1:
        line(s, WAVE1, "text")
    if lit == 2:
        line(s, WAVE2, outer)
    elif lit == 1 and outer == "ghost":
        line(s, WAVE2, "text", opacity=.3)


@symbolic("audio-volume-high", ["audio-volume-high", "audio-speakers", "audio-card", "audio-on", "player-volume", "speaker"], group="audio")
def vol_high(s):
    _speaker(s)
    _waves(s, 2)


@symbolic("audio-volume-medium", ["audio-volume-medium"], group="audio")
def vol_medium(s):
    _speaker(s)
    _waves(s, 1, "ghost")


@symbolic("audio-volume-low", ["audio-volume-low", "audio-ready"], group="audio")
def vol_low(s):
    _speaker(s)
    _waves(s, 1)


@symbolic("audio-volume-muted", ["audio-volume-muted", "audio-off", "player-volume-muted", "audio-volume-zero"], group="audio")
def vol_muted(s):
    _speaker(s)
    line(s, "M11 6.2 14.6 9.8M14.6 6.2 11 9.8", "negative")


@symbolic("audio-volume-high-warning", ["audio-volume-high-warning", "audio-volume-overamplified"], group="audio")
def vol_warning(s):
    _speaker(s)
    _waves(s, 2, "neutral")


@symbolic("audio-volume-high-danger", ["audio-volume-high-danger"], group="audio")
def vol_danger(s):
    _speaker(s)
    _waves(s, 2, "negative")


# --- the microphone: a capsule 5..11 x 0..10, the yoke and the stem; frame 12 x 16 on x 2..14
CAPSULE = rr(5, 0, 6, 10, 3)
YOKE = arc(8, 7.4, 5, 90, 270)
STEM = "M8 12.4V15"


def _mic(s, capsule=True, opacity=None):
    box(s, 2, 0, 14, 16)
    if capsule:
        body(s, CAPSULE) if opacity is None else ghost(s, CAPSULE, opacity)
    line(s, YOKE, opacity=opacity)
    line(s, STEM, opacity=opacity)


@symbolic("microphone", ["audio-input-microphone", "mic-on", "mic-ready", "audio-input-microphone-high"], group="audio")
def microphone(s):
    _mic(s)


def _sensitivity(s, top):
    """the capsule fills in the highlight from the foot up to y = top (0 full)"""
    _mic(s, capsule=False)
    if top <= 0:
        body(s, CAPSULE, "text")
        return
    ghost(s, "M5 3a3 3 0 0 1 6 0V%gH5z" % top)
    body(s, "M5 %gH11V7a3 3 0 0 1-6 0z" % top, "text")


@symbolic("microphone-sensitivity-high", ["microphone-sensitivity-high"], group="audio")
def mic_high(s):
    _sensitivity(s, 0)


@symbolic("microphone-sensitivity-medium", ["microphone-sensitivity-medium", "audio-input-microphone-medium"], group="audio")
def mic_medium(s):
    _sensitivity(s, 3.6)


@symbolic("microphone-sensitivity-low", ["microphone-sensitivity-low", "audio-input-microphone-low"], group="audio")
def mic_low(s):
    _sensitivity(s, 6.2)


@symbolic("microphone-sensitivity-muted", ["microphone-sensitivity-muted", "mic-off", "audio-input-microphone-muted"], group="audio")
def mic_muted(s):
    """the off states draw the thing as a ghost and one stroke over it, no cut round the stroke (a ghost, a
    1 px gap of ground and the stroke read busy at 16 px)"""
    _mic(s, opacity=.35)
    line(s, "M2.2 1.2 13.8 14.8", "negative")


# --- headphones: one band, two cups; the headset adds a boom


BAND = "M1 10.4V8a7 7 0 0 1 14 0v2.4"


def _cups(s):
    body(s, rr(0, 8.6, 4.4, 7.4, 1.6))
    body(s, rr(11.6, 8.6, 4.4, 7.4, 1.6))


@symbolic("audio-headphones", ["audio-headphones", "headphones", "audio-headphones-bluetooth"], group="audio")
def headphones(s):
    box(s, 0, 0, 16, 16)
    line(s, BAND)
    _cups(s)


@symbolic("audio-headset", ["audio-headset", "headset", "audio-headset-bluetooth"], group="audio")
def headset(s):
    box(s, 0, 0, 16, 16)
    line(s, BAND)
    _cups(s)
    line(s, "M12.4 15H9.4", width=1.6)
    body(s, rr(5.4, 13.6, 4.4, 2.4, 1.2))
