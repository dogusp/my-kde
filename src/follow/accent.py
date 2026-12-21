#!/usr/bin/env python3
"""my-kde: the accent of ours nearest a colour KDE's accent picker wrote (kdeglobals [General]
AccentColor), printed as its name.

System Settings > Colours offers its own accents (ten swatches, any colour, or one from the
wallpaper). Taken as they are, KDE tints our colour scheme with that colour and the theme's own
accent (its icons, selection, Plasma style, terminals, editors) stays the old one. The follower asks
this file which of our accents the pick means and switches the global theme to it (2026-12-21, the
user's choice). KDE's ten swatches map by a table, decided by eye; any other colour goes to the
accent nearest in hue (OKLCH), and a colour with almost no chroma to graphite.

  accent.py <AccentColor value>     "r,g,b" (how KConfig writes a colour) or "#rrggbb"
"""
import json
import math
import os
import sys

# KDE Plasma 6.8's swatches (kcm_colors), each to the accent of ours it reads as
KDE_SWATCHES = {
    "#e93a9a": "pink", "#e93d58": "red", "#e9643a": "orange", "#e8cb2d": "yellow",
    "#3dd425": "green", "#00d3b8": "green", "#3daee9": "blue", "#b875dc": "purple",
    "#926ee4": "purple", "#686b6f": "graphite",
}
GREY_CHROMA = 0.05   # below this a colour reads as grey (KDE's grey swatch is 0.007)


def parse(value):
    v = value.strip()
    if v.startswith("#") and len(v) == 7:
        return "#" + v[1:].lower() if all(c in "0123456789abcdefABCDEF" for c in v[1:]) else None
    parts = v.split(",")
    if len(parts) in (3, 4) and all(p.strip().isdigit() for p in parts):
        rgb = [int(p) for p in parts[:3]]
        if all(0 <= c <= 255 for c in rgb):
            return "#%02x%02x%02x" % tuple(rgb)
    return None


def oklch(hex_color):
    """L, chroma, hue in degrees"""
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(int(hex_color[i:i + 2], 16)) for i in (1, 3, 5))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360


def nearest(hex_color, accents):
    """ACCENTS: name -> {"dark": "#…", "light": "#…"} (the palette's accents.colors)"""
    if hex_color in KDE_SWATCHES and KDE_SWATCHES[hex_color] in accents:
        return KDE_SWATCHES[hex_color]
    _, chroma, hue = oklch(hex_color)
    greys = [n for n, v in accents.items() if oklch(v["dark"])[1] < GREY_CHROMA]
    if chroma < GREY_CHROMA and greys:
        return greys[0]

    def gap(name):
        h = oklch(accents[name]["dark"])[2]
        d = abs(h - hue) % 360
        return min(d, 360 - d)
    return min((n for n in accents if n not in greys), key=gap)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    colour = parse(sys.argv[1])
    if colour is None:
        sys.exit("accent.py: not a colour: %r" % sys.argv[1])
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "accents.json"), encoding="utf-8") as f:
        accents = json.load(f)
    print(nearest(colour, accents))


if __name__ == "__main__":
    main()
