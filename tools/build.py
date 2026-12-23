#!/usr/bin/env python3
"""Build every my-kde component from palette/my-kde.json into build/.

Standard library only. Output is deterministic: the same palette and sources
always give byte-identical files, so install.sh can skip unchanged ones.

    python3 tools/build.py            # build everything
    python3 tools/build.py colors     # only the named components
    python3 tools/build.py --list     # list components
"""

import hashlib
import io
import json
import re
import math
import os
import shutil
import tarfile
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
BUILD = os.path.join(ROOT, "build")


# --------------------------------------------------------------------------
# helpers

LNF_ID = "org.mykde.desktop"
LIGHTNESS = ("dark", "light")


def _palette_json():
    with open(os.path.join(ROOT, "palette", "my-kde.json"), encoding="utf-8") as f:
        return json.load(f)


def _variant_keys():
    """Every theme the build makes: each Ubuntu accent in dark and light. The default accent keeps
    the bare keys ("dark", "light"), the others add their name ("dark-blue", "light-blue")."""
    a = _palette_json()["accents"]
    keys = []
    for accent in [a["default"]] + [x for x in a["colors"] if x != a["default"]]:
        for lightness in LIGHTNESS:
            keys.append(lightness if accent == a["default"] else "%s-%s" % (lightness, accent))
    return tuple(keys)


VARIANTS = _variant_keys()


def _luminance(hex_color):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(int(hex_color[i:i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _oklch(hex_color):
    """sRGB hex -> OKLCH (L 0..1, chroma, hue in radians), Björn Ottosson's OKLab."""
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
    return L, math.hypot(A, B), math.atan2(B, A)


def _from_oklch(L, C, h):
    """OKLCH -> sRGB hex, or None outside the sRGB gamut."""
    A, B = C * math.cos(h), C * math.sin(h)
    l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3
    m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3
    s = (L - 0.0894841775 * A - 1.2914855480 * B) ** 3
    rgb_lin = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
               -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
               -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
    if any(v < -1e-4 or v > 1 + 1e-4 for v in rgb_lin):
        return None
    enc = [12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in (min(1, max(0, x)) for x in rgb_lin)]
    return "#%02x%02x%02x" % tuple(round(v * 255) for v in enc)


def _darken_for(colour, ink, ratio):
    """colour made darker, keeping its hue and as much of its chroma as sRGB holds (OKLCH), until ink
    on it reads at ratio. That is how Apple's own selection blue relates to its accent: macOS
    14.4's #0059d1 has the chroma of the system blue at a lower lightness."""
    L, C, h = _oklch(colour)
    out = colour
    while _contrast(ink, out) < ratio and L > 0:
        L -= 0.002
        c = C
        out = _from_oklch(L, c, h)
        while out is None and c > 0:
            c -= 0.002
            out = _from_oklch(L, c, h)
        out = out or "#000000"
    return out


def accent_tokens(base, c, lightness, d):
    """The accent tokens of one variant from one of macOS's accent colours (palette accents.comment):
    accent, toward white on a dark ground and toward black on a light one, until it reads on the
    window and the view at d["target"]; selection and control_fill darkened until white on them
    reads at d["selection_contrast"] and d["control_contrast"]; tint and text_selection mixed."""
    toward = "#ffffff" if lightness == "dark" else "#000000"
    accent = base
    for i in range(101):
        accent = mix(base, toward, i / 100)
        if min(_contrast(accent, c["bg1"]), _contrast(accent, c["bg2"])) >= d["target"]:
            break
    grey, t = d["text_selection"]
    tint, text_selection = mix(c["bg2"], accent, d["tint"]), mix(grey, base, t)
    if lightness == "dark":
        # a bright accent (yellow, orange, green) lifts them until the text on them no longer reads:
        # deepen them, in their hue, until it does (7:1 on the tint like on every ground, 4.5:1 on
        # selected text, which Apple's own #3f638b misses by a little under labelColor)
        tint = _darken_for(tint, c["fg"], 7.0)
        text_selection = _darken_for(text_selection, c["fg"], 4.5)
    return {
        "accent": accent,
        "accent_soft": mix(accent, toward, d["soft"]),
        "selection": _darken_for(base, c["on_accent"], d["selection_contrast"]),
        "control_fill": _darken_for(base, c["on_accent"], d["control_contrast"]),
        "tint": tint,
        "text_selection": text_selection,
    }


def load_palette(variant="dark"):
    """The palette for one variant: "dark" or "light", with an accent's name after a dash unless it
    is the default ("dark-blue"). Dark is the palette's own colours; light replaces colours, ANSI and
    roles. Each variant gets its own package name (my-kde, my-kde-light, my-kde-blue,
    my-kde-light-blue) and look-and-feel id. Roles name a colour by its job (editor: the terminal
    and text editor surface)."""
    p = _palette_json()
    lightness, _, accent = variant.partition("-")
    a = p["accents"]
    accent = accent or a["default"]
    p["variant"] = lightness
    p["key"] = variant
    p["accent_name"] = accent
    p["accent_label"] = a["names"][accent]
    # Yaru's icon themes for this variant, most specific first (Yaru-blue-dark, Yaru-blue, Yaru-dark, Yaru),
    # the one nearest to the accent (accents.yaru); Yaru's own theme (no suffix) is Ubuntu's orange
    ya = a["yaru"][accent]
    yaru = "Yaru" if ya == "orange" else "Yaru-" + ya
    p["yaru"] = ([yaru + "-dark", yaru] if lightness == "dark" else [yaru])
    if ya != "orange":
        p["yaru"] += ["Yaru-dark", "Yaru"] if lightness == "dark" else ["Yaru"]
    p["lnf_id"] = LNF_ID
    p["family_id"] = p["name"]   # the id of what every variant shares (the wallpaper package)
    # the family name ("My KDE") labels what every variant shares (Alt+Tab, the wallpaper, the VS Code
    # extension); every per-variant package shows its variant too ("My KDE Dark Orange")
    p["family_name"] = p["display_name"]
    p["display_name"] = "%s %s %s" % (p["family_name"], lightness.capitalize(), p["accent_label"])
    if lightness != "dark":
        v = p["variants"][lightness]
        p["colors"], p["ansi"], p["roles"] = dict(v["colors"]), v["ansi"], v["roles"]
        p["description"] = v["description"]
        # see-through surfaces show the wallpaper; on a light ground a dark wallpaper reads as smudges
        p["opacity"] = dict(p["opacity"], **v.get("opacity", {}))
        p["name"] = "%s-%s" % (p["name"], lightness)
        p["lnf_id"] = "%s.%s" % (LNF_ID, lightness)
    if accent != a["default"]:
        p["name"] = "%s-%s" % (p["name"], accent)
        p["lnf_id"] = "%s.%s" % (p["lnf_id"], accent)
    p["description"] = "%s Accent: %s." % (p["description"], p["accent_label"])
    p["colors"].update(accent_tokens(a["colors"][accent][lightness], p["colors"], lightness, a["derive"][lightness]))
    for role, token in p["roles"].items():
        if not role.endswith("comment"):
            p["colors"][role] = p["colors"][token]
    return p


def rgb(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def csv(hex_color):
    """'#4c9aff' -> '76,154,255' (KDE INI color format)."""
    return ",".join(str(c) for c in rgb(hex_color))


def _readable_on(colour, ground, ink, ratio=4.5):
    """colour mixed toward ink, in steps of 2 %, until it reads at ratio on ground (as it is when it
    already does)"""
    t = 0.0
    out = colour
    while _contrast(out, ground) < ratio and t < 1:
        t = min(1.0, t + 0.02)
        out = mix(colour, ink, t)
    return out


def mix(a, b, t):
    """Blend hex a toward hex b by t (0..1)."""
    ra, rb = rgb(a), rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def hover_fill(c, alpha):
    """The theme's one hover (and press) fill: the text colour at a state opacity, as an SVG fill."""
    return 'fill="%s" fill-opacity="%g"' % (c["fg"], alpha)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def ini(sections):
    """[(name, [(key, value), ...]), ...] -> INI text, order kept."""
    out = []
    for name, items in sections:
        out.append("[%s]" % name)
        out.extend("%s=%s" % (k, v) for k, v in items)
        out.append("")
    return "\n".join(out)


def copy_tree(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


# --------------------------------------------------------------------------
# color scheme (.colors), also used as the Plasma style "colors" file

# Where the application style (Union) finds each palette colour in the KDE colour scheme: (state, set,
# kind, role), Union's custom-color() arguments. Union keeps every widget on the style it was first
# drawn with, so a colour written in the style stays when the variant changes; one read from the scheme
# changes with it (2026-12-23). The first group stands where KDE has the same meaning; the rest have
# none in KDE and stand in roles nothing draws: the unfocused states of tooltips and of the dark
# surface (Complementary), whose background, text and muted text stay what KDE expects.
_SPARE = [(s, kind, role) for s in ("tooltip", "complementary") for kind, role in (
    ("background", "alternate"), ("foreground", "active"), ("foreground", "link"), ("foreground", "visited"),
    ("foreground", "negative"), ("foreground", "neutral"), ("foreground", "positive"),
    ("decoration", "focus"), ("decoration", "hover"))]
UNION_SLOTS = {
    "bg1": ("active", "window", "background", "normal"), "bg2": ("active", "view", "background", "normal"),
    "bg3": ("active", "button", "background", "normal"), "raised": ("active", "tooltip", "background", "normal"),
    "fg": ("active", "window", "foreground", "text"), "muted": ("active", "window", "foreground", "inactive"),
    "accent": ("active", "view", "decoration", "focus"),
    "selection": ("active", "selection", "background", "normal"),
    "selection_inactive": ("inactive", "selection", "background", "normal"),
    "on_accent": ("active", "selection", "foreground", "text"),
    "positive": ("active", "view", "foreground", "positive"), "neutral": ("active", "view", "foreground", "neutral"),
    "negative": ("active", "view", "foreground", "negative"),
}
UNION_SPARE = ("tint", "control_fill", "field", "well", "well_hover", "track", "knob", "knob_hover", "border",
               "border_strong", "fg_soft", "faint", "bg0", "well_shadow")
UNION_SLOTS.update((t, ("inactive",) + slot) for t, slot in zip(UNION_SPARE, _SPARE))


def scheme_key(slot):
    """(state, set, kind, role) -> the scheme's group and key."""
    state, cset, kind, role = slot
    group = "Colors:%s%s" % (cset.capitalize(), "][Inactive" if state == "inactive" else "")
    return group, kind.capitalize() + {"text": "Normal"}.get(role, role.capitalize())


def _union_value(p, token):
    # a shadow is black at the variant's strength; every other token is a palette colour
    if token == "well_shadow":
        return "0,0,0,%d" % round(255 * p["opacity"]["well_shadow"])
    return csv(p["colors"][token])

def color_scheme(p, plasma=False):
    """The KDE colour scheme. plasma=True gives the Plasma style's own "colors" file: Plasma marks the
    row under the pointer in its lists (KRunner, the tray's popups, notifications) with Highlight and
    keeps the row's own text colour, so there the selection is the quiet tint with the text colour,
    and only applications get macOS's accent row with white text."""
    c = p["colors"]
    name = p["name"]

    def group(bg, bg_alt, fg=c["fg"], inactive=c["muted_glass" if plasma else "muted"]):
        return [
            ("BackgroundNormal", csv(bg)),
            ("BackgroundAlternate", csv(bg_alt)),
            ("ForegroundNormal", csv(fg)),
            ("ForegroundInactive", csv(inactive)),
            ("ForegroundActive", csv(c["accent"])),
            ("ForegroundLink", csv(c["accent_soft"])),
            ("ForegroundVisited", csv(c["link_visited"])),
            ("ForegroundNegative", csv(c["negative"])),
            ("ForegroundNeutral", csv(c["neutral"])),
            ("ForegroundPositive", csv(c["positive"])),
            ("DecorationFocus", csv(c["accent"])),
            ("DecorationHover", csv(c["accent"])),
        ]

    # macOS's selection: the accent's selected row with white on it, so whatever KDE draws on it in the
    # active, link and focus colours turns white too (the accent on the accent would vanish)
    if plasma:
        selection = group(c["tint"], c["selection_inactive"], fg=c["fg"], inactive=c["fg_soft"])
    else:
        selection = group(c["selection"], c["selection_inactive"], fg=c["on_accent"],
                          inactive=mix(c["on_accent"], c["selection"], 0.2))
        for i, (k, _) in enumerate(selection):
            if k in ("ForegroundActive", "ForegroundLink", "ForegroundVisited", "DecorationFocus", "DecorationHover"):
                selection[i] = (k, csv(c["on_accent"]))
    # The status colours on a selected row (Dolphin's git states, a failed job in a list): each moved
    # toward the row's own text until it reads at 4.5:1 on the row, keeping its hue as far as it can.
    # As they were, the light green read 1.0:1 on the blue row and the dark red 2.43 (2026-12-21)
    row, ink = (c["tint"], c["fg"]) if plasma else (c["selection"], c["on_accent"])
    for i, (k, _) in enumerate(selection):
        role = {"ForegroundNegative": "negative", "ForegroundNeutral": "neutral", "ForegroundPositive": "positive"}.get(k)
        if role:
            selection[i] = (k, csv(_readable_on(c[role], row, ink)))

    # Complementary is the dark surface in every variant, as in Breeze Light: Plasma paints the logout
    # screen's backdrop black by hand and the lock screen's text on the wallpaper with this set, and
    # treats a light one as a scheme error (logout/Logout.qml). Light text on dark, from the dark palette.
    d = load_palette(p["key"].replace("light", "dark", 1))["colors"]
    complementary = [(k, csv(d[t])) for k, t in (
        ("BackgroundNormal", "bg0"), ("BackgroundAlternate", "bg1"), ("ForegroundNormal", "fg"),
        ("ForegroundInactive", "muted"), ("ForegroundActive", "accent"), ("ForegroundLink", "accent_soft"),
        ("ForegroundVisited", "link_visited"), ("ForegroundNegative", "negative"),
        ("ForegroundNeutral", "neutral"), ("ForegroundPositive", "positive"),
        ("DecorationFocus", "accent"), ("DecorationHover", "accent"))]

    # the unfocused tooltip and dark surface: as in focus, and Union's own colours in the roles no one draws
    spare = {"Colors:Tooltip][Inactive": group(c["raised"], c["bg2"]), "Colors:Complementary][Inactive": list(complementary)}
    for token in UNION_SPARE:
        g, key = scheme_key(UNION_SLOTS[token])
        i = [k for k, _ in spare[g]].index(key)
        spare[g][i] = (key, _union_value(p, token))
    if plasma:
        spare = {}

    return ini([
        ("General", [
            ("ColorScheme", name),
            ("Name", p["display_name"]),
            ("shadeSortColumn", "true"),
        ]),
        # 0, not 4 (2026-12-16): KDE derives QPalette's Light, Midlight, Mid and Dark from the window
        # colour, and our dark window (luma under 0.006) falls in its "very dark" rule, where Light
        # is lifted by 0.05 + 0.95 x contrast: at 4 it was #a3afc7, and KeePassXC's unlock box
        # (background: palette(light)) shone nearly white; the light variant's Light was pure white.
        # At 0 Light sits a step over the window, as Breeze Dark's does, and frames drawn in Mid
        # fade, as "no lines anywhere" wants.
        ("KDE", [("contrast", "0")]),
        ("ColorEffects:Disabled", [
            ("Color", csv(c["bg2"])), ("ColorAmount", "0"), ("ColorEffect", "0"),
            ("ContrastAmount", "0.65"), ("ContrastEffect", "1"),
            ("IntensityAmount", "0.1"), ("IntensityEffect", "2"),
        ]),
        ("ColorEffects:Inactive", [
            ("ChangeSelectionColor", "true"), ("Color", csv(c["bg1"])),
            ("ColorAmount", "0"), ("ColorEffect", "0"),
            ("ContrastAmount", "0"), ("ContrastEffect", "0"),
            ("Enable", "true"), ("IntensityAmount", "0"), ("IntensityEffect", "0"),
        ]),
        ("Colors:Button", group(c["bg3"], c["bg2"])),
        ("Colors:Complementary", complementary),
        # the header (title bar, toolbars, sidebar headings) takes the palette's header, which is the
        # window's own colour since 2026-12-21, as macOS's toolbars are (a step lighter from 2026-12-16);
        # the bar's opaque tone (bg0) still sits under it
        ("Colors:Header", group(c["header"], c["bg1"])),
        ("Colors:Header][Inactive", group(c["header"], c["bg1"], fg=c["muted"], inactive=c["faint"])),
        ("Colors:Selection", selection),
        ("Colors:Selection][Inactive", group(c["selection_inactive"], c["bg3"], fg=c["fg"], inactive=c["muted"])),
        # tooltips are popups: the raised tone (docs/DESIGN.md §1), as Union, Plasma and the editors
        ("Colors:Tooltip", group(c["raised"], c["bg2"])),
        ("Colors:View", group(c["bg2"], mix(c["bg2"], c["bg3"], 0.5))),
        ("Colors:Window", group(c["bg1"], c["bg2"])),
        *spare.items(),
        ("WM", [
            ("activeBackground", csv(c["header"])),
            ("activeBlend", csv(c["fg"])),
            ("activeForeground", csv(c["fg"])),
            ("inactiveBackground", csv(c["header"])),
            ("inactiveBlend", csv(c["muted"])),
            ("inactiveForeground", csv(c["muted"])),
        ]),
    ])


def build_colors(p):
    write(os.path.join(BUILD, "color-schemes", p["name"] + ".colors"), color_scheme(p))


# --------------------------------------------------------------------------
# Konsole

def build_konsole(p):
    c, a, f = p["colors"], p["ansi"], p["fonts"]
    name = p["name"]
    opacity = p["opacity"]["terminal"]
    sections = [
        ("Background", [("Color", csv(c["editor"]))]),
        ("BackgroundFaint", [("Color", csv(c["editor"]))]),
        ("BackgroundIntense", [("Color", csv(c["bg1"]))]),
        ("Foreground", [("Color", csv(c["fg"]))]),
        ("ForegroundFaint", [("Color", csv(c["muted"]))]),
        ("ForegroundIntense", [("Color", csv(a["bright"][7]))]),  # never pure white
    ]
    for i in range(8):
        sections.append(("Color%d" % i, [("Color", csv(a["normal"][i]))]))
        sections.append(("Color%dFaint" % i, [("Color", csv(mix(a["normal"][i], c["editor"], 0.35)))]))
        sections.append(("Color%dIntense" % i, [("Color", csv(a["bright"][i]))]))
    sections.append(("General", [
        # an opaque terminal (the light one) asks KWin for no blur it would never show
        ("Anchor", "0.5,0.5"), ("Blur", "true" if opacity < 1 else "false"), ("ColorRandomization", "false"),
        ("Description", p["display_name"]), ("FillStyle", "Tile"),
        ("Opacity", "%.2f" % opacity), ("Wallpaper", ""), ("WallpaperFlipType", "NoFlip"),
        ("WallpaperOpacity", "1"),
    ]))
    write(os.path.join(BUILD, "konsole", name + ".colorscheme"), ini(sections))

    profile = ini([
        ("Appearance", [
            ("ColorScheme", name),
            ("Font", "%s,%d,-1,5,400,0,0,0,0,0,0,0,0,0,0,1" % (f["mono"], f["mono_size"])),
            ("LineSpacing", "2"),
            ("UseFontLineChararacters", "true"),
        ]),
        ("Cursor Options", [("CursorShape", "0"), ("UseCustomCursorColor", "false")]),
        ("General", [
            ("Name", name), ("Parent", "FALLBACK/"),
            # the text starts on the window's content line, with the toolbar's icons and the tabs'
            # titles (docs/DESIGN.md, Alignment): 9 + the view's own frame is 12 px
            ("TerminalMargin", "9"),
            ("TerminalCenter", "false"),
        ]),
        ("Interaction Options", [("TextEditorCmd", "6")]),
        ("Scrolling", [("ScrollBarPosition", "2")]),
        ("Terminal Features", [("BlinkingCursorEnabled", "false")]),
    ])
    write(os.path.join(BUILD, "konsole", name + ".profile"), profile)

    # The tab bar is the application style's (Union), as Dolphin's. Until 2026-12-23 it had a Qt style
    # sheet of its own; Konsole reads that only at start or from its own settings dialog, so a
    # dark/light switch left the tab bar of every open window in the other variant.
    shutil.copyfile(os.path.join(SRC, "konsole", "konsole_ui.py"), os.path.join(BUILD, "konsole", "konsole_ui.py"))
    copy_safe_write(os.path.join(BUILD, "konsole"))


# A tab's close button in the window buttons' language (2026-12-21, the user: one standard in every
# tab bar): a 16 px circle in the text colour at state.title_button, there at rest too, hover or press
# on top, and a small x inside it: Ion's my-kde-button-close, the one drawing (Union's tabs show that
# icon). Drawn here where the theme draws the button itself: JetBrains.
def _button_close():
    sys.path.insert(0, os.path.join(ROOT, "src", "ion"))
    import sym_status_kit    # helpers only: importing it registers no drawing
    return sym_status_kit.BUTTON_CLOSE_X, sym_status_kit.BUTTON_CLOSE_WIDTH


def tab_close_svg(p, state, size=16):
    c, st = p["colors"], p["state"]
    alpha = st["title_button"] + {"hover": st["hover"], "press": st["press"]}.get(state, 0)
    x, width = _button_close()
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 16 16">'
            '<circle cx="8" cy="8" r="8" %s/><path d="%s" fill="none" stroke="%s" stroke-width="%g" '
            'stroke-linecap="round"/></svg>\n' % (size, size, hover_fill(c, alpha), x, c["fg"], width))


def tab_close_scale():
    """GTK cannot swap a tab's close icon from CSS, so it scales the app's own x (Ion's window-close,
    corner to corner of the 16 grid) down to the span of my-kde-button-close's"""
    x, width = _button_close()
    xs = [float(v) for v in x.replace("M", " ").split()[0::2]]
    return (max(xs) - min(xs) + width) / 16


# --------------------------------------------------------------------------
# Kate / KTextEditor (KSyntaxHighlighting theme)

def build_kate(p):
    c, a = p["colors"], p["ansi"]["normal"]
    styles = {
        "Normal": {"text-color": c["fg"]},
        "Keyword": {"text-color": a[5], "bold": False},
        "Function": {"text-color": a[4]},
        "Variable": {"text-color": c["fg"]},
        "ControlFlow": {"text-color": a[5], "bold": True},
        "Operator": {"text-color": c["fg_soft"]},
        "BuiltIn": {"text-color": a[6]},
        "Extension": {"text-color": a[6]},
        "Preprocessor": {"text-color": a[3]},
        "Attribute": {"text-color": a[3]},
        "Char": {"text-color": a[2]},
        "SpecialChar": {"text-color": a[6]},
        "String": {"text-color": a[2]},
        "VerbatimString": {"text-color": a[2]},
        "SpecialString": {"text-color": a[1]},
        "Import": {"text-color": a[5]},
        "DataType": {"text-color": a[6]},
        "DecVal": {"text-color": a[3]},
        "BaseN": {"text-color": a[3]},
        "Float": {"text-color": a[3]},
        "Constant": {"text-color": a[3]},
        # comments are read all day: muted (4.5:1 or more, checked), told from code by italics; in
        # faint they read 2.86:1 dark and 2.19:1 light (2026-12-21). The same in every editor below
        "Comment": {"text-color": c["muted"], "italic": True},
        "Documentation": {"text-color": c["muted"]},
        "Annotation": {"text-color": a[4]},
        "CommentVar": {"text-color": c["muted"]},
        "RegionMarker": {"text-color": c["accent"], "background-color": c["bg3"]},
        "Information": {"text-color": c["accent_soft"]},
        "Warning": {"text-color": c["neutral"]},
        "Alert": {"text-color": c["negative"], "bold": True},
        "Others": {"text-color": a[6]},
        "Error": {"text-color": c["negative"], "underline": True},
    }
    editor = {
        "BackgroundColor": c["editor"],
        "CodeFolding": c["bg3"],
        "BracketMatching": c["tint"],
        "CurrentLine": c["bg1"],
        "IconBorder": c["editor"],
        "IndentationLine": c["border"],
        "LineNumbers": c["faint"],
        "CurrentLineNumber": c["fg_soft"],
        "MarkBookmark": c["accent"],
        "MarkBreakpointActive": c["negative"],
        "MarkBreakpointReached": c["neutral"],
        "MarkBreakpointDisabled": c["faint"],
        "MarkExecution": c["positive"],
        "MarkWarning": c["neutral"],
        "MarkError": c["negative"],
        "ModifiedLines": c["neutral"],
        "ReplaceHighlight": mix(c["positive"], c["editor"], 0.6),
        "SavedLines": c["positive"],
        "SearchHighlight": mix(c["accent"], c["editor"], 0.55),
        "TextSelection": c["text_selection"],
        "Separator": c["editor"],          # the line beside the line numbers: none (2026-12-16, the user)
        "SpellChecking": c["negative"],
        "TabMarker": c["border"],
        "TemplateBackground": c["bg2"],
        "TemplatePlaceholder": c["bg3"],
        "TemplateFocusedPlaceholder": c["tint"],
        "TemplateReadOnlyPlaceholder": c["bg2"],
        "WordWrapMarker": c["border"],
    }
    theme = {
        "metadata": {"name": p["display_name"], "revision": 1, "copyright": [p["author"]], "license": p["license"]},
        "text-styles": styles,
        "editor-colors": editor,
    }
    write(os.path.join(BUILD, "kate", p["name"] + ".theme"), json.dumps(theme, indent=2) + "\n")


# --------------------------------------------------------------------------
# Plasma style (desktoptheme): 9-slice frame SVGs generated from tokens

STYLESHEET = """<style type="text/css" id="current-color-scheme">
.ColorScheme-Text { color:%(fg)s; }
.ColorScheme-Background { color:%(bg1)s; }
.ColorScheme-Highlight { color:%(tint)s; }
.ColorScheme-ButtonFocus { color:%(accent)s; }
.ColorScheme-ButtonBackground { color:%(bg3)s; }
</style>"""


def _pin(x, y, w, h):
    # Invisible rect fixing a piece's bounds exactly to its cell.
    return '<rect x="%g" y="%g" width="%g" height="%g" fill="#000" fill-opacity="0"/>' % (x, y, w, h)


def _corner_path(corner, x, y, r):
    # Filled quarter-rounded square of size r with the round side outwards.
    if r == 0:
        return "M%g %gh1v1h-1z" % (x, y)
    if corner == "topleft":
        return "M%g %g A%g %g 0 0 1 %g %g L%g %g L%g %g Z" % (x, y + r, r, r, x + r, y, x + r, y + r, x, y + r)
    if corner == "topright":
        return "M%g %g A%g %g 0 0 1 %g %g L%g %g Z" % (x, y, r, r, x + r, y + r, x, y + r)
    if corner == "bottomleft":
        return "M%g %g L%g %g L%g %g A%g %g 0 0 1 %g %g Z" % (x + r, y, x + r, y + r, x + r, y + r, r, r, x, y)
    return "M%g %g L%g %g A%g %g 0 0 1 %g %g Z" % (x, y, x + r, y, r, r, x, y + r)


def _corner_ring(corner, x, y, r):
    """The 1px border of a rounded corner as a filled quarter ring.

    Not a stroked arc: QtSvg sizes a stroked arc's bounding box generously, so the corner piece got
    scaled down into its cell and left a 1px seam next to the edge pieces. A filled ring stays
    exactly inside the cell.
    """
    cx, cy, start = {"topleft": (x + r, y + r, 180), "topright": (x, y + r, 270),
                     "bottomright": (x, y, 0), "bottomleft": (x + r, y, 90)}[corner]

    def pt(angle, radius):
        a = math.radians(angle)
        return "%g %g" % (round(cx + radius * math.cos(a), 4), round(cy + radius * math.sin(a), 4))

    ri = r - 1
    return "M%s A%g %g 0 0 1 %s L%s A%g %g 0 0 0 %s Z" % (
        pt(start, r), r, r, pt(start + 90, r), pt(start + 90, ri), ri, ri, pt(start, ri))


def frame_svg(r, opacity, border_opacity, margins, borders="all", shadow=0, prefix="", shadow_strength=0.42,
              fill_color=None):
    """One 9-slice frame. r: corner radius; margins: (t, l, r, b) content margins.

    borders: 'all' or a set like {'bottom'} (which edges carry the 1px line).
    shadow: shadow size in px (0 = none, None = an empty "shadow" frame).
    shadow_strength: the shadow's darkest point (the palette's opacity.shadow).
    fill_color: a palette colour for the fill instead of the colour scheme's background.
    """
    if borders == "all":
        borders = {"top", "bottom", "left", "right"}
    E = 8  # stretchable edge/center size
    rr = max(r, 1)
    parts = []
    fill = ('fill="%s" fill-opacity="%.2f"' % (fill_color, opacity) if fill_color else
            'class="ColorScheme-Background" fill="currentColor" fill-opacity="%.2f"' % opacity)
    line = 'class="ColorScheme-Text" stroke="currentColor" stroke-opacity="%.2f" stroke-width="1" fill="none"' % border_opacity
    ring = 'class="ColorScheme-Text" fill="currentColor" fill-opacity="%.2f"' % border_opacity

    # cells: corners rr x rr, edges E x rr / rr x E, center E x E; laid out with gaps
    ox, oy = 100, 0
    pos = {
        "topleft": (ox, oy, rr, rr), "top": (ox + rr + 2, oy, E, rr), "topright": (ox + rr + E + 4, oy, rr, rr),
        "left": (ox, oy + rr + 2, rr, E), "center": (ox + rr + 2, oy + rr + 2, E, E), "right": (ox + rr + E + 4, oy + rr + 2, rr, E),
        "bottomleft": (ox, oy + rr + E + 4, rr, rr), "bottom": (ox + rr + 2, oy + rr + E + 4, E, rr), "bottomright": (ox + rr + E + 4, oy + rr + E + 4, rr, rr),
    }

    def piece(name, body, kind="frame"):
        pid = (prefix + name) if kind == "frame" else ("%s-%s" % (kind, name))
        x, y, w, h = pos[name]
        parts.append('<g id="%s">%s%s</g>' % (pid, _pin(x, y, w, h), body))

    for kind in ("frame", "mask"):
        f = fill if kind == "frame" else 'fill="#000"'
        for corner in ("topleft", "topright", "bottomleft", "bottomright"):
            x, y, w, h = pos[corner]
            body = '<path d="%s" %s/>' % (_corner_path(corner, x, y, r) if r else "M%g %gh%gv%gh-%gz" % (x, y, w, h, w), f)
            edges = {"topleft": ("top", "left"), "topright": ("top", "right"),
                     "bottomleft": ("bottom", "left"), "bottomright": ("bottom", "right")}[corner]
            if kind == "frame" and r and all(e in borders for e in edges):
                body += '<path d="%s" %s/>' % (_corner_ring(corner, x, y, r), ring)
            elif kind == "frame":
                for e in edges:
                    if e in borders:
                        body += _edge_line(e, x, y, w, h, line)
            piece(corner, body, kind)
        for edge in ("top", "bottom", "left", "right"):
            x, y, w, h = pos[edge]
            body = '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (x, y, w, h, f)
            if kind == "frame" and edge in borders:
                body += _edge_line(edge, x, y, w, h, line)
            piece(edge, body, kind)
        x, y, w, h = pos["center"]
        piece("center", '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (x, y, w, h, f), kind)

    # content margins
    t, l, rgt, b = margins
    hints = [("hint-top-margin", 1, t), ("hint-left-margin", l, 1), ("hint-right-margin", rgt, 1), ("hint-bottom-margin", 1, b)]
    hy = 200
    for hid, w, h in hints:
        parts.append('<rect id="%s%s" x="0" y="%d" width="%d" height="%d" fill="#000" fill-opacity="0"/>' % (prefix, hid, hy, max(w, 1), max(h, 1)))
        hy += 40

    # stretch edges and centre instead of tiling them: tiled seams show as a dashed line
    parts.append('<rect id="%shint-stretch-borders" x="0" y="380" width="1" height="1" fill="#000" fill-opacity="0"/>' % prefix)

    if shadow:
        parts.append(_shadow(shadow, r, shadow_strength))
    elif shadow is None:
        # an empty "shadow" frame: drawn in-window round a popup (see the solid/ frames)
        parts += ['<rect id="shadow-%s" x="%d" y="320" width="4" height="4" fill="#000" fill-opacity="0"/>' % (n, 300 + 6 * i)
                  for i, n in enumerate(("topleft", "top", "topright", "left", "center", "right",
                                         "bottomleft", "bottom", "bottomright"))]

    return ('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400">\n%s\n%s\n</svg>\n'
            % (STYLESHEET % _SHEET, "\n".join(parts)))


def _edge_line(edge, x, y, w, h, line):
    # A filled 1px rect, not a stroke on a half pixel: stays crisp at fractional scales.
    style = line.replace('stroke="currentColor"', 'fill="currentColor"').replace('stroke-opacity', 'fill-opacity') \
                .replace(' stroke-width="1"', '').replace(' fill="none"', '')
    if edge == "top":
        return '<rect x="%g" y="%g" width="%g" height="1" %s/>' % (x, y, w, style)
    if edge == "bottom":
        return '<rect x="%g" y="%g" width="%g" height="1" %s/>' % (x, y + h - 1, w, style)
    if edge == "left":
        return '<rect x="%g" y="%g" width="1" height="%g" %s/>' % (x, y, h, style)
    return '<rect x="%g" y="%g" width="1" height="%g" %s/>' % (x + w - 1, y, h, style)


def _shadow(s, r, strength):
    """Soft drop shadow pieces (shadow-*), drawn with gradients (QtSvg has no blur).

    KWin places each piece outside the window by its shadow-hint-*-margin; a piece larger than its
    margin reaches under the window by the difference. Edges: piece = margin = s. Corners: s + r,
    so the shadow also fills the small wedge between the window's square corner and the frame's
    rounded one; otherwise that wedge shows as a light notch. The frame's own rounded corner is cut
    out of that overlap: under a translucent frame (the bar) the shadow showed as grey squares. The
    cut is a quarter arc inside the cell, so the element keeps the cell as its bounds.
    """
    # offset over s, opacity: strength at the edge, about a third of it half-way out
    edge = [(0.0, strength), (0.45, strength * 0.15 / 0.42), (1.0, 0.0)]
    cs = s + r

    def stops(points):
        return "".join('<stop offset="%.4f" stop-color="#000" stop-opacity="%.3f"/>' % (o, a) for o, a in points)

    # corner gradient: flat under the window (the first r px), then the same fall-off as the edges
    corner = [(0.0, edge[0][1])] + [((r + o * s) / cs, a) for o, a in edge]
    out = ['<defs>']
    for name, (cx, cy) in {"tl": (1, 1), "tr": (0, 1), "bl": (1, 0), "br": (0, 0)}.items():
        out.append('<radialGradient id="sg-%s" cx="%g" cy="%g" r="1" fx="%g" fy="%g" gradientUnits="objectBoundingBox">%s</radialGradient>'
                   % (name, cx, cy, cx, cy, stops(corner)))
    for name, (x1, y1, x2, y2) in {"t": (0, 1, 0, 0), "b": (0, 0, 0, 1), "l": (1, 0, 0, 0), "r": (0, 0, 1, 0)}.items():
        out.append('<linearGradient id="sl-%s" x1="%g" y1="%g" x2="%g" y2="%g">%s</linearGradient>' % (name, x1, y1, x2, y2, stops(edge)))
    out.append('</defs>')
    ox, oy = 0, 300
    E = 8
    cells = {
        "shadow-topleft": (ox, oy, cs, cs, "url(#sg-tl)"),
        "shadow-top": (ox + cs + 2, oy, E, s, "url(#sl-t)"),
        "shadow-topright": (ox + cs + E + 4, oy, cs, cs, "url(#sg-tr)"),
        "shadow-left": (ox, oy + cs + 2, s, E, "url(#sl-l)"),
        "shadow-right": (ox + cs + E + 4, oy + cs + 2, s, E, "url(#sl-r)"),
        "shadow-bottomleft": (ox, oy + cs + E + 4, cs, cs, "url(#sg-bl)"),
        "shadow-bottom": (ox + cs + 2, oy + cs + E + 4, E, s, "url(#sl-b)"),
        "shadow-bottomright": (ox + cs + E + 4, oy + cs + E + 4, cs, cs, "url(#sg-br)"),
    }
    inner = {"shadow-topleft": 2, "shadow-topright": 3, "shadow-bottomright": 0, "shadow-bottomleft": 1}
    for sid, (x, y, w, h, paint) in cells.items():
        if sid not in inner or not r:
            out.append('<rect id="%s" x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (sid, x, y, w, h, paint))
            continue
        # walk the cell clockwise; at the corner that lies under the window, swap the square corner
        # for an arc of radius r around it (sweep 0: the arc bulges away from the frame)
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        i = inner[sid]
        (px, py), (cx, cy), (nx, ny) = pts[i - 1], pts[i], pts[(i + 1) % 4]
        def toward(ax, ay):
            dx, dy = ax - cx, ay - cy
            n = abs(dx) + abs(dy)
            return cx + r * dx / n, cy + r * dy / n
        d = []
        for j, (qx, qy) in enumerate(pts):
            if j == i:
                (ax, ay), (bx, by) = toward(px, py), toward(nx, ny)
                d.append(("M" if not d else "L") + "%g %g A%g %g 0 0 0 %g %g" % (ax, ay, r, r, bx, by))
            else:
                d.append(("M" if not d else "L") + "%g %g" % (qx, qy))
        out.append('<path id="%s" fill="%s" d="%s Z"/>' % (sid, paint, " ".join(d)))
    # an empty centre makes "shadow" a frame prefix: Plasma's menus, combo box lists and tooltips draw
    # it as a frame round the popup; without the centre KSvg drew the whole popup frame there instead,
    # a second border around the first
    out.append('<rect id="shadow-center" x="%g" y="%g" width="%g" height="%g" fill="#000" fill-opacity="0"/>'
               % (ox + cs + 2, oy + cs + 2, E, E))
    for i, side in enumerate(("top", "left", "right", "bottom")):
        out.append('<rect id="shadow-hint-%s-margin" x="300" y="%d" width="%d" height="%d" fill="#000" fill-opacity="0"/>'
                   % (side, 300 + 20 * i, s, s))
    return "\n".join(out)


def tabbar_svg(r, press):
    """widgets/tabbar: the open tab in Plasma's tab bars (the calendar, Audio Volume), the marker
    behind an open panel widget and the bar's keyboard focus.

    One language with the buttons (2026-12-13, option A of the tabs canvas): the open tab fills the
    way a pressed tool button does, the text colour at the palette's press strength, in a rounded
    control; no accent line. The bar stretches its marker over the panel's whole height on purpose
    (CompactApplet.qml), so the fill keeps `I` px clear above and below inside the pieces themselves;
    the margins are the tab button's padding (TabButton.qml), tall enough to hold the inset.
    """
    I, E = 4, 4
    lit = 'class="ColorScheme-Text" fill="currentColor" fill-opacity="%.2f"' % press
    h = r + I                                   # corner and edge pieces: inset band, then the curve
    parts = []
    clear = 'fill="#000" fill-opacity="0"'
    for pi, prefix in enumerate(("north", "south", "west", "east")):
        oy = pi * (2 * h + E + 16)
        pid = prefix + "-active-tab"
        # on a vertical panel (the dock) the marker spanned the dock's whole width round an open
        # widget's icon; it draws nothing there and our dock widgets ring only their icon
        # (2026-12-16, the user: "only the icon should be selected")
        fill = clear if prefix in ("west", "east") else lit
        cells = {"topleft": (0, oy, r, h), "top": (r + 2, oy, E, h), "topright": (r + E + 4, oy, r, h),
                 "left": (0, oy + h + 2, r, E), "center": (r + 2, oy + h + 2, E, E), "right": (r + E + 4, oy + h + 2, r, E),
                 "bottomleft": (0, oy + h + E + 4, r, h), "bottom": (r + 2, oy + h + E + 4, E, h),
                 "bottomright": (r + E + 4, oy + h + E + 4, r, h)}
        for name, (x, y, w, hh) in cells.items():
            body = _pin(x, y, w, hh)
            fy = y + I if name.startswith("top") else y       # where the fill starts in this cell
            fh = hh - I if name.startswith(("top", "bottom")) else hh
            if name in ("topleft", "topright", "bottomleft", "bottomright"):
                body += '<path d="%s" %s/>' % (_corner_path(name, x, fy, r), fill)
            else:
                body += '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (x, fy, w, fh, fill)
            parts.append('<g id="%s-%s">%s</g>' % (pid, name, body))
        parts += _hints(pid, "margin", oy, (("top", 1, I + 3), ("left", 10, 1), ("right", 10, 1), ("bottom", 1, I + 3)))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="340" height="%d">\n%s\n%s\n</svg>\n'
            % (4 * (2 * h + E + 16), STYLESHEET % _SHEET, "\n".join(parts)))


def line_svg():
    """widgets/line: Plasma's 1 px line. It stands between a panel and the popup it opened
    (CompactApplet.qml, "a line between the applet dialog and the panel") and between groups in a
    few lists (KRunner's sections, the tray's expandable rows, list section headers).

    Drawn as nothing (2026-12-21). From 2026-12-16 it was in the panel colour, so beside a panel it
    read as the panel's edge; with the bar and its popups both glass since 2026-12-21 there is no
    tone left for it to match, and inside lists it showed as a dark groove in KRunner between its
    groups (a light one on the light variant), against "no lines anywhere". Groups are parted by
    their room. The elements stay, transparent: without them Plasma falls back to Breeze's line.
    """
    rect = '<rect x="%d" y="0" width="1" height="1" fill="#000" fill-opacity="0"/>'
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="3" height="1">\n'
            '<g id="vertical-line">%s</g>\n<g id="horizontal-line">%s</g>\n</svg>\n'
            % (rect % 0, rect % 2))


def _track_parts(rest, filled, colour):
    """A 6 px track with fully rounded ends, as 9-slice frames: `rest` the empty part (the text colour,
    faint), `filled` the value (the control blue, as the switches', 2026-12-23). Shared by the slider and the bar meters."""
    R = 3
    E = 4
    parts = []
    styles = {rest: 'class="ColorScheme-Text" fill="currentColor" fill-opacity="0.16"',
              filled: 'fill="%s"' % colour}
    for row, (prefix, style) in enumerate(styles.items()):
        oy = row * 20
        cells = {"topleft": (0, oy, R, R), "top": (R + 1, oy, E, R), "topright": (R + E + 2, oy, R, R),
                 "left": (0, oy + R + 1, R, E), "center": (R + 1, oy + R + 1, E, E), "right": (R + E + 2, oy + R + 1, R, E),
                 "bottomleft": (0, oy + R + E + 2, R, R), "bottom": (R + 1, oy + R + E + 2, E, R),
                 "bottomright": (R + E + 2, oy + R + E + 2, R, R)}
        for name, (x, y, w, h) in cells.items():
            if name in ("topleft", "topright", "bottomleft", "bottomright"):
                shape = '<path d="%s" %s/>' % (_corner_path(name, x, y, R), style)
            else:
                shape = '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (x, y, w, h, style)
            parts.append('<g id="%s-%s">%s%s</g>' % (prefix, name, _pin(x, y, w, h), shape))
    return parts


def bar_meter_svg(c):
    """widgets/bar_meter_horizontal and _vertical: progress bars (the volume and brightness OSD,
    the battery and disk meters). Breeze fills them with Highlight, our quiet selection tint, which
    nearly vanished on its track (seen in the volume OSD); the filled part is a value, like the
    slider's, so it carries the accent."""
    parts = _track_parts("bar-inactive", "bar-active", c["control_fill"])
    parts.append('<rect id="hint-bar-size" x="40" y="0" width="6" height="6" fill="#000" fill-opacity="0"/>')
    parts.append('<rect id="hint-tile-center" x="40" y="10" width="4" height="4" fill="#000" fill-opacity="0"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="40">\n%s\n%s\n</svg>\n'
            % (STYLESHEET % _SHEET, "\n".join(parts)))


def switch_svg(c, focus):
    """widgets/switch: Plasma's own switches (Do not disturb, the network and Bluetooth toggles).

    Breeze's was used before: a 22 px knob hanging over a 16 px track, unlike every switch in the
    apps. This draws Union's (src/union overrides.css): a 32x18 pill with a hairline edge, a 12 px
    knob inside it, the pill filled with `control_fill` when on. The knob's 18 px cell keeps it
    3 px clear of the edge, since Plasma slides the cell from one end of the pill to the other.
    The pill is one piece, its `center`: Plasma draws it at hint-bar-size, so nothing stretches,
    and as three pieces the joins showed a seam at 1.5 (a dark line across the blue)."""
    W, H, D = 32, 18, 6                     # pill, knob radius
    r = H / 2
    parts = []
    # no edge line (2026-12-16, the user: "no lines anywhere"): the off pill is a fill of its own,
    # in the tone its edge had
    # the pill and knob take the palette's control roles (2026-12-21): grey pill and light knob in
    # the dark variant, as before; a mid-grey pill and a white knob in the light one, as macOS's
    for row, (prefix, fill) in enumerate((("inactive", c["track"]), ("active", c["control_fill"]))):
        y = row * 30
        pill = '<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s"/>' % (0, y, W, H, r, fill)
        parts.append('<g id="%s-center">%s%s</g>' % (prefix, _pin(0, y, W, H), pill))
    parts.append('<rect id="hint-bar-size" x="0" y="60" width="%d" height="%d" fill="#000" fill-opacity="0"/>' % (W, H))
    knobs = {"handle": '<circle cx="%%g" cy="%%g" r="%g" fill="%s"/>' % (D, c["knob"]),
             "handle-hover": '<circle cx="%%g" cy="%%g" r="%g" fill="%s"/>' % (D, c["knob_hover"]),
             "handle-pressed": '<circle cx="%%g" cy="%%g" r="%g" fill="%s"/>' % (D, c["knob_hover"]),
             "handle-focus": '<circle cx="%%g" cy="%%g" r="%g" fill="none" stroke="%s" stroke-opacity="%g" stroke-width="1.5"/>'
                             % (D + 1.75, c["accent"], focus),
             "handle-shadow": ""}
    for i, (kid, body) in enumerate(knobs.items()):
        x, y = 40 + i * 24, 0
        parts.append('<g id="%s">%s%s</g>' % (kid, _pin(x, y, H, H), body % (x + H / 2, y + H / 2) if body else ""))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="90">\n%s\n</svg>\n' % "\n".join(parts)


def _nine(prefix, oy, r, fill=None, ring=None, o=0):
    """The nine pieces of one rounded frame at row `oy`: `fill` and `ring` are SVG style attributes
    (either may be None); the 1 px ring is drawn `o` px in from the cell's edge, for overlay frames
    that Plasma draws outset by their 1 px margin so the ring lands on the base frame's edge."""
    E = 4
    pos = {"topleft": (0, oy, r, r), "top": (r + 2, oy, E, r), "topright": (r + E + 4, oy, r, r),
           "left": (0, oy + r + 2, r, E), "center": (r + 2, oy + r + 2, E, E), "right": (r + E + 4, oy + r + 2, r, E),
           "bottomleft": (0, oy + r + E + 4, r, r), "bottom": (r + 2, oy + r + E + 4, E, r),
           "bottomright": (r + E + 4, oy + r + E + 4, r, r)}
    parts = []
    for name, (x, y, w, h) in pos.items():
        body = _pin(x, y, w, h)
        corner = name in ("topleft", "topright", "bottomleft", "bottomright")
        if fill:
            body += ('<path d="%s" %s/>' % (_corner_path(name, x, y, r), fill) if corner
                     else '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (x, y, w, h, fill))
        if ring:
            if corner:
                cx = x + (o if name.endswith("left") else 0)
                cy = y + (o if name.startswith("top") else 0)
                body += '<path d="%s" %s/>' % (_corner_ring(name, cx, cy, r - o), ring)
            elif name != "center":
                edge = {"top": (x, y + o, w, 1), "bottom": (x, y + h - 1 - o, w, 1),
                        "left": (x + o, y, 1, h), "right": (x + w - 1 - o, y, 1, h)}[name]
                body += '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (edge + (ring,))
        parts.append('<g id="%s-%s">%s</g>' % (prefix, name, body))
    return parts


def _hints(prefix, kind, oy, sizes):
    # `<prefix>-hint-<side>-<kind>` size hints (margin or inset), as invisible rects of the given sizes
    return ['<rect id="%s-hint-%s-%s" x="300" y="%d" width="%g" height="%g" fill="#000" fill-opacity="0"/>'
            % (prefix, side, kind, oy + 6 * i, w, h) for i, (side, w, h) in enumerate(sizes)]


def lineedit_svg(c, r, focus):
    """widgets/lineedit: Plasma's text fields (the clipboard's and the launcher's search, KRunner's
    settings). Breeze's is a raised field with a highlight glow; this is Union's text field: a dark
    well (`field`) with a hairline edge that firms up under the pointer and turns accent with focus."""
    step = 2 * r + 20
    parts = _nine("base", 0, r, 'fill="%s"' % c["field"], 'fill="%s"' % c["border"])
    parts += _hints("base", "margin", 0, (("top", 1, 4), ("left", 6, 1), ("right", 6, 1), ("bottom", 1, 4)))
    for row, (prefix, ring) in enumerate((("hover", 'fill="%s"' % c["border_strong"]),
                                          ("focus", 'fill="%s"' % c["accent"]),
                                          ("focusframe", 'fill="%s" fill-opacity="%g"' % (c["accent"], focus))), 1):
        oy = row * step
        parts += _nine(prefix, oy, r, None, ring, 1)
        parts += _hints(prefix, "margin", oy, (("top", 1, 1), ("left", 1, 1), ("right", 1, 1), ("bottom", 1, 1)))
    parts.append('<rect id="hint-focus-over-base" x="320" y="0" width="1" height="1" fill="#000" fill-opacity="0"/>')
    return '<svg xmlns="http://www.w3.org/2000/svg" width="340" height="%d">\n%s\n</svg>\n' % (4 * step, "\n".join(parts))


def scrollbar_svg(c):
    """widgets/scrollbar: Plasma's scroll bars (long popups: the clipboard, notifications, KRunner).

    Breeze's is a 2 px line that grows into an outlined bar with a track. This is Union's: no track,
    a 6 px pill in the text colour, faint at rest and firmer under the pointer, in a 12 px lane."""
    T, P = 12, 3                            # lane width, padding around the pill
    r = (T - 2 * P) / 2
    step = 2 * r + 20
    pill = 'fill="%s" fill-opacity="%%g"' % c["fg"]
    parts = []
    rows = (("background-vertical", None), ("background-horizontal", None),
            ("slider", pill % 0.16), ("mouseover-slider", pill % 0.30))
    for row, (prefix, fill) in enumerate(rows):
        oy = row * step
        parts += _nine(prefix, oy, r, fill)
        if fill:
            parts += _hints(prefix, "inset", oy, tuple((s, P, P) for s in ("top", "left", "right", "bottom")))
    # the size is the pill's: Plasma adds the insets around it to make the lane
    parts.append('<rect id="hint-scrollbar-size" x="320" y="0" width="%g" height="%g" fill="#000" fill-opacity="0"/>' % (2 * r, 2 * r))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="340" height="%d">\n%s\n</svg>\n' % (len(rows) * step, "\n".join(parts))


def checkmarks_svg(c, r):
    """widgets/checkmarks: the mark of Plasma's check boxes. Plasma draws it over a button frame,
    filling the box, fading in with the check; so the element is Union's checked box whole: the
    control blue, the corner of the button frame under it, a light tick."""
    S = 16
    # white on the control blue in both variants (the text colour was a dark tick in the light one)
    tick = '<path d="M4.2 8.3l2.5 2.4 5.1-5.3" fill="none" stroke="%s" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>' % c["on_accent"]
    box = '<rect x="0" y="0" width="%d" height="%d" rx="%g" fill="%s"/>' % (S, S, r, c["control_fill"])
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d">\n<g id="checkbox">%s%s%s</g>\n</svg>\n'
            % (S, S, _pin(0, 0, S, S), box, tick))


def radiobutton_svg(c, focus, well_shadow):
    """widgets/radiobutton: Plasma's radio buttons, as Union draws them: the palette's well (grey in
    the dark variant; white in the light one, inside a soft shadow of `well_shadow` instead of an
    edge line), filled with the control blue when chosen, a white dot in it; focus is the accent ring."""
    S, F = 16, 22
    items = []
    x = 0

    def add(name, size, body):
        nonlocal x
        cx = x + size / 2
        items.append('<g id="%s">%s%s</g>' % (name, _pin(x, 0, size, size), body.replace("CX", "%g" % cx).replace("CY", "%g" % (size / 2))))
        x += size + 4
    # a filled well, no edge line (2026-12-16, the user: "no lines anywhere"); lighter under the pointer
    # with a shadow the well gives up 0.8 px of its radius to it, so the whole stays in its 16 px cell
    rw = 7.2 if well_shadow else 8
    halo = ('<circle cx="CX" cy="CY" r="8" fill="#000" fill-opacity="%g"/>'
            '<circle cx="CX" cy="CY" r="7.6" fill="#000" fill-opacity="%g"/>' % (well_shadow * 0.5, well_shadow * 0.7)
            if well_shadow else "")
    add("normal", S, halo + '<circle cx="CX" cy="CY" r="%g" fill="%s"/>' % (rw, c["well"]))
    add("hover", S, halo + '<circle cx="CX" cy="CY" r="%g" fill="%s"/>' % (rw, c["well_hover"]))
    add("checked", S, '<circle cx="CX" cy="CY" r="8" fill="%s"/>' % c["control_fill"])
    add("symbol", S, '<circle cx="CX" cy="CY" r="3" fill="%s"/>' % c["on_accent"])
    add("focus", F, '<circle cx="CX" cy="CY" r="9.75" fill="none" stroke="%s" stroke-opacity="%g" stroke-width="1.5"/>' % (c["accent"], focus))
    add("shadow", S, "")
    items.append('<rect id="hint-size" x="%d" y="0" width="%d" height="%d" fill="#000" fill-opacity="0"/>' % (x, S, S))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d">\n%s\n</svg>\n' % (x + S, F, "\n".join(items))


def slider_svg(c):
    """widgets/slider: groove, the filled part of it, and the handle.

    Breeze's slider paints the filled part with Highlight, which in this palette is the quiet selection
    tint and barely shows against the groove. The filled part is a value, so it carries the accent.
    The handle is the palette's knob (2026-12-21): light grey on the dark variant, white on the light
    one as macOS's (in the text colour it read heavy there), over a soft shadow either way.
    """
    parts = _track_parts("groove", "groove-highlight", c["control_fill"])
    D = 20                                  # handle diameter
    # no edge line (2026-12-16, the user: "no lines anywhere"); under the pointer it takes the
    # knob's hover tone, and only keyboard focus keeps the accent ring
    handle = '<circle cx="%%g" cy="%%g" r="%g" fill="%s"/>' % (D / 2 - 1, c["knob"])
    lift = '<circle cx="%%g" cy="%%g" r="%g" fill="%s"/>' % (D / 2 - 1, c["knob_hover"])
    ring = '<circle cx="%%g" cy="%%g" r="%g" class="ColorScheme-ButtonFocus" fill="none" stroke="currentColor" stroke-width="1.5"/>' % (D / 2 - 1.75)
    shadow = '<circle cx="%%g" cy="%%g" r="%g" fill="#000" fill-opacity="0.35"/>' % (D / 2 - 0.5)
    for col, orient in enumerate(("horizontal", "vertical")):
        for row, (kind, body) in enumerate((("handle", handle), ("hover", lift), ("focus", ring), ("shadow", shadow))):
            x, y = 60 + col * 30, row * 30
            c = (x + D / 2, y + D / 2)
            parts.append('<g id="%s-slider-%s">%s%s</g>' % (orient, kind, _pin(x, y, D, D), body % (c * body.count("cx="))))
    parts.append('<rect id="hint-handle-size" x="130" y="0" width="%d" height="%d" fill="#000" fill-opacity="0"/>' % (D, D))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="160" height="130">\n%s\n%s\n</svg>\n'
            % (STYLESHEET % _SHEET, "\n".join(parts)))


def button_frames_svg(r, hover, press):
    """widgets/button: Plasma's own push and tool buttons (popups, tray, the launcher's "All apps").

    Breeze's file outlines a hovered tool button in the highlight colour; everywhere else in the theme
    a pointed-at control gets a soft fill and never an outline. So: tool buttons fill with the text
    colour at the palette's hover and press strengths, push buttons are the raised field Union draws
    (button colour, a faint hairline), and keyboard focus is the accent ring. Same corner radius as
    every other control.
    """
    E = 8
    rows = [
        # prefix, fill style or None, ring style or None
        ("normal", 'class="ColorScheme-ButtonBackground" fill="currentColor"',
         'class="ColorScheme-Text" fill="currentColor" fill-opacity="0.12"'),
        ("pressed", 'class="ColorScheme-Highlight" fill="currentColor"',
         'class="ColorScheme-Highlight" fill="currentColor"'),
        ("hover", None, 'class="ColorScheme-Text" fill="currentColor" fill-opacity="0.28"'),
        ("focus", None, 'class="ColorScheme-ButtonFocus" fill="currentColor"'),
        ("shadow", None, None),
        ("mask-normal", 'fill="#000"', None),
        ("toolbutton-hover", 'class="ColorScheme-Text" fill="currentColor" fill-opacity="%.2f"' % hover, None),
        ("toolbutton-pressed", 'class="ColorScheme-Text" fill="currentColor" fill-opacity="%.2f"' % press, None),
        ("toolbutton-focus", None, 'class="ColorScheme-ButtonFocus" fill="currentColor" fill-opacity="0.6"'),
    ]
    parts = []
    for row, (prefix, fill, ring) in enumerate(rows):
        outset = prefix in ("hover", "focus", "shadow", "toolbutton-focus")
        ox, oy = 0, row * (2 * r + E + 10)
        pos = {
            "topleft": (ox, oy, r, r), "top": (ox + r + 2, oy, E, r), "topright": (ox + r + E + 4, oy, r, r),
            "left": (ox, oy + r + 2, r, E), "center": (ox + r + 2, oy + r + 2, E, E), "right": (ox + r + E + 4, oy + r + 2, r, E),
            "bottomleft": (ox, oy + r + E + 4, r, r), "bottom": (ox + r + 2, oy + r + E + 4, E, r),
            "bottomright": (ox + r + E + 4, oy + r + E + 4, r, r),
        }
        for name, (x, y, w, h) in pos.items():
            body = _pin(x, y, w, h)
            corner = name in ("topleft", "topright", "bottomleft", "bottomright")
            if fill:
                body += ('<path d="%s" %s/>' % (_corner_path(name, x, y, r), fill) if corner
                         else '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (x, y, w, h, fill))
            if ring:
                # overlay frames (hover, focus) are drawn by Plasma outset by their 1 px margin, so
                # their ring is drawn 1 px in, to land on the button's own edge
                o = 1 if outset else 0
                if corner:
                    cx = x + (o if name.endswith("left") else 0)
                    cy = y + (o if name.startswith("top") else 0)
                    body += '<path d="%s" %s/>' % (_corner_ring(name, cx, cy, r - o), ring)
                elif name != "center":
                    edge = {"top": (x, y + o, w, 1), "bottom": (x, y + h - 1 - o, w, 1),
                            "left": (x + o, y, 1, h), "right": (x + w - 1 - o, y, 1, h)}[name]
                    body += '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (edge + (ring,))
            parts.append('<g id="%s-%s">%s</g>' % (prefix, name, body))
        # content margins: the same padding as Union's buttons. Plasma draws the hover and focus
        # frames outset by their own margins (the corner size when no hint is given), so those get
        # 1 px: the ring sits on the button's edge instead of a second outline around it.
        margins = ((("top", 1, 1), ("left", 1, 1), ("right", 1, 1), ("bottom", 1, 1)) if outset
                   else (("top", 1, 4), ("left", 6, 1), ("right", 6, 1), ("bottom", 1, 4)))
        for i, (m, w, h) in enumerate(margins):
            parts.append('<rect id="%s-hint-%s-margin" x="300" y="%d" width="%d" height="%d" fill="#000" fill-opacity="0"/>'
                         % (prefix, m, oy + 6 * i, w, h))
    parts.append('<rect id="hint-stretch-borders" x="320" y="0" width="1" height="1" fill="#000" fill-opacity="0"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="340" height="%d">\n%s\n%s\n</svg>\n'
            % (len(rows) * (2 * r + E + 10), STYLESHEET % _SHEET, "\n".join(parts)))


def menubaritem_svg(r, hover, press, inset):
    """widgets/menubaritem: the titles of Plasma's Global Menu on the bar (File, Edit, View...).

    Without it Plasma fell back to Breeze's, a block in the highlight colour as tall as the bar (the
    user found it coarse, 2026-12-21). The theme's one hover instead: the text colour at the palette's
    hover strength, at press strength while its menu is open, in a rounded rectangle `inset` px in
    from the bar's top and bottom, as the bar's other buttons (the system menu, the Control Center).
    The title's text turns to the Plasma style's highlighted text, which is the text colour itself.
    Breeze's content margins (8 px round the title) are kept, so the titles stand where they did.
    """
    E, M = 8, 8
    rows = [("normal", None),
            ("hover", 'class="ColorScheme-Text" fill="currentColor" fill-opacity="%.2f"' % hover),
            ("pressed", 'class="ColorScheme-Text" fill="currentColor" fill-opacity="%.2f"' % press)]
    T = r + inset                      # a top or bottom piece: the inset, then the rounded corner
    H = 2 * T + E + 10
    parts = []
    for row, (prefix, fill) in enumerate(rows):
        ox, oy = 0, row * H
        pos = {
            "topleft": (ox, oy, r, T), "top": (ox + r + 2, oy, E, T), "topright": (ox + r + E + 4, oy, r, T),
            "left": (ox, oy + T + 2, r, E), "center": (ox + r + 2, oy + T + 2, E, E), "right": (ox + r + E + 4, oy + T + 2, r, E),
            "bottomleft": (ox, oy + T + E + 4, r, T), "bottom": (ox + r + 2, oy + T + E + 4, E, T),
            "bottomright": (ox + r + E + 4, oy + T + E + 4, r, T),
        }
        for name, (x, y, w, h) in pos.items():
            body = _pin(x, y, w, h)
            if fill:
                # the fill starts `inset` below a top piece's edge and ends `inset` above a bottom one's
                fy = y + inset if name.startswith("top") else y
                fh = h - inset if name.startswith(("top", "bottom")) else h
                if name in ("topleft", "topright", "bottomleft", "bottomright"):
                    body += '<path d="%s" %s/>' % (_corner_path(name, x, fy, r), fill)
                else:
                    body += '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (x, fy, w, fh, fill)
            parts.append('<g id="%s-%s">%s</g>' % (prefix, name, body))
        for i, m in enumerate(("top", "left", "right", "bottom")):
            parts.append('<rect id="%s-hint-%s-margin" x="300" y="%d" width="%d" height="%d" fill="#000" fill-opacity="0"/>'
                         % (prefix, m, oy + 10 * i, M, M))
    parts.append('<rect id="hint-stretch-borders" x="320" y="0" width="1" height="1" fill="#000" fill-opacity="0"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="340" height="%d">\n%s\n%s\n</svg>\n'
            % (len(rows) * H, STYLESHEET % _SHEET, "\n".join(parts)))


def viewitem_svg(r):
    """widgets/viewitem: the highlight of Plasma's lists (KRunner, notifications, clipboard, network...).

    Breeze's file draws the current row as an accent tint with a 1 px accent outline; the theme marks
    a selected row with the selection tint alone, as Union and the launcher do, and never outlines.
    In a list Plasma's Highlight always asks for the "hover" prefix, so hover, selected and both
    look the same: the row the keyboard and the pointer are on. "normal" is empty.
    """
    E = 8
    fill = 'class="ColorScheme-Highlight" fill="currentColor"'
    rows = [("normal", None), ("hover", fill), ("selected", fill), ("selected+hover", fill)]
    parts = []
    for row, (prefix, style) in enumerate(rows):
        ox, oy = 0, row * (2 * r + E + 10)
        pos = {
            "topleft": (ox, oy, r, r), "top": (ox + r + 2, oy, E, r), "topright": (ox + r + E + 4, oy, r, r),
            "left": (ox, oy + r + 2, r, E), "center": (ox + r + 2, oy + r + 2, E, E), "right": (ox + r + E + 4, oy + r + 2, r, E),
            "bottomleft": (ox, oy + r + E + 4, r, r), "bottom": (ox + r + 2, oy + r + E + 4, E, r),
            "bottomright": (ox + r + E + 4, oy + r + E + 4, r, r),
        }
        for name, (x, y, w, h) in pos.items():
            body = _pin(x, y, w, h)
            if style:
                body += ('<path d="%s" %s/>' % (_corner_path(name, x, y, r), style)
                         if name in ("topleft", "topright", "bottomleft", "bottomright")
                         else '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (x, y, w, h, style))
            parts.append('<g id="%s-%s">%s</g>' % (prefix, name, body))
    parts.append('<rect id="hint-stretch-borders" x="320" y="0" width="1" height="1" fill="#000" fill-opacity="0"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="340" height="%d">\n%s\n%s\n</svg>\n'
            % (len(rows) * (2 * r + E + 10), STYLESHEET % _SHEET, "\n".join(parts)))


def tasks_svg(r, hover):
    """widgets/tasks: Plasma's task manager (the dock's apps).

    Since option B of the dock canvas (2026-12-14) the icon is the tile (large/apps), so nothing is
    drawn behind it, at rest or under the pointer (a box round the icon pushed them apart, the
    user's words); the icon lights up by itself. An open app gets a short line under its icon, in
    the muted text colour, the active one in the accent; a pinned app that is not running has none
    (Plasma draws this frame, so a round dot is out of reach: an edge piece is stretched, never
    centred). The line is the middle half of the bottom edge piece, which Plasma stretches
    (hint-stretch-borders). Plasma rounds a task's icon to a standard size (32, 48): the margins
    are even, whole pixels at 1.25 and 1.5, so the room left inside a 56 px dock stays above 48.
    """
    E, IX, IT, IB, PAD = 12, 2, 4, 4, 0      # edge piece, insets (side, top, bottom), icon padding
    # since option B (2026-12-14) the icon is the tile (large/apps): nothing behind it, at rest or
    # under the pointer (the user: a box round the icon pushed them apart; the tooltip names it)
    tile = None
    lift = None
    muted = 'class="ColorScheme-Text" fill="currentColor" fill-opacity="0.45"'
    dim = 'class="ColorScheme-Text" fill="currentColor" fill-opacity="0.25"'
    accent = 'class="ColorScheme-ButtonFocus" fill="currentColor"'
    alert = 'fill="%(neutral)s"' % _SHEET
    rows = [
        # prefix, fill, line
        ("", tile, None), ("normal", tile, muted), ("focus", tile, accent), ("minimized", tile, dim),
        ("attention", tile, alert),
        ("progress", 'class="ColorScheme-ButtonFocus" fill="currentColor" fill-opacity="0.18"', None),
        ("hover", lift, None), ("launcher-hover", lift, None), ("normal-hover", lift, muted),
        ("focus-hover", lift, accent), ("minimized-hover", lift, dim), ("attention-hover", lift, alert),
    ]
    KX, KT, KB = r + IX, r + IT, r + IB   # corner pieces: the inset, then the rounded corner
    H = KT + E + KB + 14
    parts = []
    for row, (prefix, style, line) in enumerate(rows):
        ox, oy = 0, row * H
        pos = {
            "topleft": (ox, oy, KX, KT), "top": (ox + KX + 2, oy, E, KT), "topright": (ox + KX + E + 4, oy, KX, KT),
            "left": (ox, oy + KT + 2, KX, E), "center": (ox + KX + 2, oy + KT + 2, E, E),
            "right": (ox + KX + E + 4, oy + KT + 2, KX, E),
            "bottomleft": (ox, oy + KT + E + 4, KX, KB), "bottom": (ox + KX + 2, oy + KT + E + 4, E, KB),
            "bottomright": (ox + KX + E + 4, oy + KT + E + 4, KX, KB),
        }
        pid = (prefix + "-") if prefix else ""
        for name, (x, y, w, h) in pos.items():
            body = _pin(x, y, w, h)
            if style:
                # the part of the piece inside the insets
                fx = x + (IX if name.endswith("left") else 0)
                fy = y + (IT if name.startswith("top") else 0)
                fw = w - (IX if name not in ("top", "center", "bottom") else 0)
                fh = h - (IT if name.startswith("top") else IB if name.startswith("bottom") else 0)
                body += ('<path d="%s" %s/>' % (_corner_path(name, fx, fy, r), style)
                         if name in ("topleft", "topright", "bottomleft", "bottomright")
                         else '<rect x="%g" y="%g" width="%g" height="%g" %s/>' % (fx, fy, fw, fh, style))
            if line and name == "bottom":
                # right under its own icon, touching the tile's edge (2026-12-16, the user: at the
                # task's edge it stood nearer the next app than its own, and 2 px under the tile
                # still read far, the tile's foot being as dark as the dock)
                body += '<rect x="%g" y="%g" width="%g" height="2" rx="1" %s/>' % (x + E / 4, y + h - 6, E / 2, line)
            parts.append('<g id="%s%s">%s</g>' % (pid, name, body))
        # the same content margins in every state, so the icon does not move under the pointer:
        # inside the tile, with room round the icon
        for i, (m, w, h) in enumerate((("top", 1, IT + PAD), ("left", IX + PAD, 1), ("right", IX + PAD, 1),
                                       ("bottom", 1, IB + PAD))):
            parts.append('<rect id="%shint-%s-margin" x="300" y="%d" width="%d" height="%d" fill="#000" fill-opacity="0"/>'
                         % (pid, m, oy + 6 * i, w, h))
    parts.append('<rect id="hint-stretch-borders" x="320" y="0" width="1" height="1" fill="#000" fill-opacity="0"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="340" height="%d">\n%s\n%s\n</svg>\n'
            % (len(rows) * H, STYLESHEET % _SHEET, "\n".join(parts)))


_SHEET = {}


def build_plasma_style(p):
    name = p["name"]
    _SHEET.update({k: p["colors"][k] for k in ("fg", "bg1", "bg3", "tint", "accent", "neutral")})
    out = os.path.join(BUILD, "plasma-style", name)
    if os.path.isdir(out):
        shutil.rmtree(out)
    rad, op = p["radius"], p["opacity"]

    meta = {
        "KPlugin": {
            "Id": name, "Name": p["display_name"], "Description": p["description"],
            "Version": p["version"], "License": p["license"],
            "Authors": [{"Name": p["author"]}],
            "Category": "Plasma Theme",
        },
        "X-Plasma-API-Minimum-Version": "6.0",
        # as Breeze's own styles carry it. Without it the logout screen (a separate process) ignores
        # the Complementary colour set and draws its labels in the Window text colour: dark text on
        # its black backdrop in the light variant (probed 2026-12-13: an empty package without this key
        # did it, the same package with it did not)
        "X-Plasma-API": "5.0",
    }
    write(os.path.join(out, "metadata.json"), json.dumps(meta, indent=2) + "\n")
    write(os.path.join(out, "colors"), color_scheme(p, plasma=True))
    write(os.path.join(out, "plasmarc"), ini([
        # macOS's vibrancy saturates what shows through its glass (2026-12-21); 1.4 before
        ("ContrastEffect", [("enabled", "true"), ("contrast", "0.4"), ("intensity", "0.6"), ("saturation", "1.7")]),
        # Always glass, as macOS's menu bar (2026-12-21, the user): with adaptive transparency a panel
        # turned opaque under a maximised window and Plasma then drew its popups solid too
        # (CompactApplet.qml asks for SolidBackground while the panel prefers opaque), so the glass
        # never showed for someone who works maximised. Off, Plasma keeps every panel translucent
        # (PanelView::opacityMode) and its popups with it; the panel's own opacity choice is hidden.
        ("AdaptiveTransparency", [("enabled", "false")]),
        ("BlurBehindEffect", [("enabled", "true")]),
        ("Settings", [("FallbackTheme", "default")]),
    ]))

    pm = 4  # panel content margin
    # (relative path, radius, translucent opacity, border opacity, margins, borders, shadow, fill)
    frames = [
        # the bar and the dock: one L in the panel colour (bg0), a step darker than the windows (in
        # light too), with no edge line and no shadow (2026-12-16, the user: under a maximised window
        # of the bar's own colour the L's inner hairline read as a stray line; the step in tone
        # parts them instead). Until then it was the window colour with a hairline all round.
        ("widgets/panel-background.svg", rad["panel"], op["panel"], 0, (pm, pm, pm, pm), set(), 0,
         p["colors"]["bg0"]),
        # popups, menus, tooltips and desktop widgets: no shadow (2026-12-16, the user, after the
        # windows lost theirs; 28, 18 and 20 px with opacity.shadow before) and no edge line (the
        # same day, the user: "no lines anywhere"; a 0.08 hairline before). The raised tone instead,
        # as Union's menus, lighter than both the window and the view (bg2 matched Dolphin's file
        # list, the user could not tell a menu from it), so a popup has an edge over either
        ("dialogs/background.svg", rad["popup"], op["popup"], 0, (12, 12, 12, 12), "all", 0, p["colors"]["raised"]),
        ("widgets/tooltip.svg", rad["tooltip"], op["popup"], 0, (8, 10, 10, 8), "all", 0, p["colors"]["raised"]),
        ("widgets/background.svg", rad["popup"], op["popup"], 0, (14, 14, 14, 14), "all", 0, p["colors"]["raised"]),
    ]
    write(os.path.join(out, "widgets", "tabbar.svg"), tabbar_svg(rad["control"], p["state"]["press"]))
    write(os.path.join(out, "widgets", "slider.svg"), slider_svg(p["colors"]))
    write(os.path.join(out, "widgets", "switch.svg"), switch_svg(p["colors"], p["state"]["focus"]))
    write(os.path.join(out, "widgets", "lineedit.svg"), lineedit_svg(p["colors"], rad["control"], p["state"]["focus"]))
    write(os.path.join(out, "widgets", "scrollbar.svg"), scrollbar_svg(p["colors"]))
    write(os.path.join(out, "widgets", "checkmarks.svg"), checkmarks_svg(p["colors"], rad["control"]))
    write(os.path.join(out, "widgets", "radiobutton.svg"), radiobutton_svg(p["colors"], p["state"]["focus"], p["opacity"]["well_shadow"]))
    for orient in ("horizontal", "vertical"):
        write(os.path.join(out, "widgets", "bar_meter_%s.svg" % orient), bar_meter_svg(p["colors"]))
    write(os.path.join(out, "widgets", "button.svg"),
          button_frames_svg(rad["control"], p["state"]["hover"], p["state"]["press"]))
    write(os.path.join(out, "widgets", "viewitem.svg"), viewitem_svg(rad["control"]))
    # 3 px in from the bar's edges, as the bar's own buttons (their hover is the slot less 6 px)
    write(os.path.join(out, "widgets", "menubaritem.svg"),
          menubaritem_svg(rad["control"], p["state"]["hover"], p["state"]["press"], 3))
    write(os.path.join(out, "widgets", "line.svg"), line_svg())
    write(os.path.join(out, "widgets", "tasks.svg"), tasks_svg(rad["control"], p["state"]["hover"]))

    for rel, r, alpha, border, margins, borders, shadow, fc in frames:
        # translucent: used when KWin blur is on; root and opaque/: solid. solid/ is asked for by name:
        # the bar when it turns opaque (a maximised window), Plasma's menus, combo box lists and
        # tooltips; without it those fell back to Breeze's frames
        sh = op["shadow"]
        write(os.path.join(out, "translucent", rel), frame_svg(r, alpha, border, margins, borders, shadow, shadow_strength=sh, fill_color=fc))
        for sub in ("", "opaque"):
            write(os.path.join(out, sub, rel), frame_svg(r, 1.0, border, margins, borders, shadow, shadow_strength=sh, fill_color=fc))
        # solid/widgets/tooltip is drawn inside a window by PC3 menus, combo box lists and tooltips,
        # with its "shadow" frame round it: KWin's shadow pieces showed there as dark corner squares
        solid_shadow = None if rel == "widgets/tooltip.svg" else shadow
        write(os.path.join(out, "solid", rel), frame_svg(r, 1.0, border, margins, borders, solid_shadow, shadow_strength=sh, fill_color=fc))


# --------------------------------------------------------------------------
# wallpaper: "Obsidian", drawn from the palette's wallpaper block. Python's standard library can blur
# nothing and write no JPEG, so tools/render-wallpaper.sh renders wallpaper_svg() once into
# src/wallpaper/obsidian.jpg; check.py fails when the palette changed and the picture was not redone.

WALLPAPER_W, WALLPAPER_H = 3840, 2160


def wallpaper_svg(p):
    """Each glow is a radial gradient with a Gaussian falloff (opacity * e^(-4 t^2), nothing at the
    rim): a blurred disc kept a flat plateau and a ring at its edge on a near-black ground. The
    grain dithers the gradient, which 8-bit colour would otherwise draw in visible steps."""
    w = p["wallpaper"]
    defs, glows = [], []
    for i, g in enumerate(w["glows"]):
        stops = "".join('<stop offset="%g" stop-color="%s" stop-opacity="%.4f"/>'
                        % (t / 10, g["color"], 0 if t == 10 else g["opacity"] * math.exp(-4 * (t / 10) ** 2))
                        for t in range(11))
        defs.append('<radialGradient id="g%d">%s</radialGradient>' % (i, stops))
        glows.append('<circle cx="%g" cy="%g" r="%g" fill="url(#g%d)"/>' % (g["x"], g["y"], g["r"], i))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            '<defs>{defs}'
            '<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" stitchTiles="stitch"/>'
            '<feColorMatrix values="0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 {grain} 0"/></filter></defs>'
            '<rect width="{W}" height="{H}" fill="{ground}"/>{glows}'
            '<rect width="{W}" height="{H}" filter="url(#grain)"/></svg>\n'
            ).format(W=WALLPAPER_W, H=WALLPAPER_H, grain=w["grain"], ground=w["ground"],
                     defs="".join(defs), glows="".join(glows))


def wallpaper_digest(p):
    return hashlib.sha256(wallpaper_svg(p).encode("utf-8")).hexdigest()


def build_wallpaper(p):
    """One picture for the desktop and the lock screen, in both variants: Obsidian is near black
    and quiet under either bar."""
    name = p["name"]
    src = os.path.join(SRC, "wallpaper")
    out = os.path.join(BUILD, "wallpaper", name)
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "contents", "images"))
    shutil.copyfile(os.path.join(src, "obsidian.jpg"), os.path.join(out, "contents", "images", "%dx%d.jpg" % (WALLPAPER_W, WALLPAPER_H)))
    meta = {"KPlugin": {"Id": name, "Name": "%s · Obsidian" % p["family_name"],
                        "License": p["license"], "Authors": [{"Name": p["author"]}]}}
    write(os.path.join(out, "metadata.json"), json.dumps(meta, indent=2) + "\n")


# --------------------------------------------------------------------------
# icons: Ion, the theme's own set (src/ion, built by tools/ion.py into my-kde-ion and
# my-kde-ion-light), first; then, for every name Ion does not draw yet, Ubuntu's Yaru. Each variant's
# theme is an index.theme only: Ion in its material, the symbolic layer (Yaru's monochrome icons in the text colour, made at install by src/yaru/yaru.py
# from Ubuntu's own package kept in src/yaru), then the variant's Yaru themes, then Breeze for the
# KDE-only names Yaru has nothing for.

_ION_BUILT = []


def build_icons(p):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ion
    if not _ION_BUILT:
        ion.build(os.path.join(BUILD, "icons"))
        _ION_BUILT.append(True)
    out = os.path.join(BUILD, "icons", p["name"])
    if os.path.isdir(out):
        shutil.rmtree(out)
    breeze = ["breeze-dark", "breeze"] if p["variant"] == "dark" else ["breeze"]
    # folders in this variant's accent (2026-12-23, the user); Ion's own hold the default accent's
    ctxs = ion.build_folders(out, "graphite" if p["variant"] == "dark" else "porcelain",
                             p["accents"]["colors"][p["accent_name"]][p["variant"]])
    # Ion's glyphs that carry the accent, with this variant's accent in
    ion.build_accent(out, p["colors"]["accent"], p["key"])
    titles = dict(ion.CONTEXTS, apps="Applications")
    ctxs = sorted(set(ctxs) | ion.copy_longer_names(
        os.path.join(BUILD, "icons", "my-kde-ion" if p["variant"] == "dark" else "my-kde-ion-light"), out))
    folders = [s for x in ctxs for s in (
        ("%s/32" % x, [("Size", "32"), ("MinSize", "8"), ("MaxSize", "32"), ("Type", "Scalable"), ("Context", titles[x])]),
        ("%s/scalable" % x, [("Size", "128"), ("MinSize", "33"), ("MaxSize", "512"), ("Type", "Scalable"), ("Context", titles[x])]))]
    write(os.path.join(out, "index.theme"), ini([("Icon Theme", [
        ("Name", p["display_name"]), ("Comment", p["description"]),
        ("Inherits", ",".join(["my-kde-ion" if p["variant"] == "dark" else "my-kde-ion-light", "my-kde-symbolic"] + p["yaru"] + breeze + ["hicolor"])),
        ("Directories", "symbolic/22,symbolic/22@2x,symbolic/22@3x," + "".join("%s/32,%s/scalable," % (x, x) for x in ctxs) + "scalable/apps,symbolic"), ("FollowsColorScheme", "true"), ("DesktopDefault", "48"), ("PanelDefault", "22"),
    ]), ("scalable/apps", [("Size", "48"), ("MinSize", "8"), ("MaxSize", "512"), ("Type", "Scalable"),
                           ("Context", "Applications")]),
        ("symbolic", [("Size", "16"), ("MinSize", "8"), ("MaxSize", "512"), ("Type", "Scalable"), ("Context", "Status")]),
        # the tray's slot is Fixed, exactly 22, as Ion's (tools/ion.py index_theme says why)
        ("symbolic/22", [("Size", "22"), ("Scale", "1"), ("Type", "Fixed"), ("Context", "Status")]),
        ("symbolic/22@2x", [("Size", "22"), ("Scale", "2"), ("Type", "Fixed"), ("Context", "Status")]),
        ("symbolic/22@3x", [("Size", "22"), ("Scale", "3"), ("Type", "Fixed"), ("Context", "Status")])] + folders))
    # KIconTheme takes a theme with no directory on disk for an invalid one and never reads its
    # Inherits (every icon went blank): one empty folder keeps it valid
    os.makedirs(os.path.join(out, "scalable", "apps"), exist_ok=True)
    for f in os.listdir(os.path.join(SRC, "yaru")):
        if f.endswith(".py"):   # the package itself stays in src/yaru: install.sh unpacks it from there
            shutil.copyfile(os.path.join(SRC, "yaru", f), os.path.join(BUILD, "icons", f))


# --------------------------------------------------------------------------
# packages copied from src with palette tokens substituted

def _tokens(p):
    """{{token}} -> value for templates: every colour, names, fonts, radii, states."""
    c = p["colors"]
    tokens = {"{{%s}}" % k: v for k, v in c.items()}
    tokens.update({"{{name}}": p["name"], "{{display_name}}": p["display_name"], "{{family_name}}": p["family_name"], "{{family_id}}": p["family_id"], "{{version}}": p["version"],
                   "{{lnf_id}}": p["lnf_id"], "{{description}}": p["description"], "{{accent_name}}": p["accent_name"],
                   "{{ui_font}}": p["fonts"]["ui"], "{{mono_font}}": p["fonts"]["mono"], "{{cursor_theme}}": CURSOR_THEME,
                   "{{panel_height}}": str(p["panel"]["height"]),
                   "{{task_width}}": str(p["panel"]["task_width"]),
                   "{{author}}": p["author"]})
    tokens.update({"{{radius_%s}}" % k: str(v) for k, v in p["radius"].items() if k != "comment"})
    tokens.update({"{{space_%s}}" % k: str(v) for k, v in p["space"].items() if k != "comment"})
    tokens.update({"{{state_%s}}" % k: str(v) for k, v in p["state"].items() if not k.endswith("comment")})
    # a window button's square under the pointer and pressed: the hover or press on top of its rest
    st = p["state"]
    tokens.update({"{{state_title_button_%s}}" % k: "%g" % round(st["title_button"] + st[k], 4) for k in ("hover", "press")})
    tokens["{{tab_close_scale}}"] = "%g" % round(tab_close_scale(), 4)
    tokens.update({"{{opacity_%s}}" % k: str(v) for k, v in p["opacity"].items() if not k.endswith("comment")})
    return tokens


def task_bar_js(p):
    """src/bar/task-bar.js with its height: install.sh --task-bar runs it, and the layout carries it"""
    with open(os.path.join(SRC, "bar", "task-bar.js"), encoding="utf-8") as f:
        return f.read().replace("{{panel_height}}", str(p["panel"]["height"]))


def _subst(text, p):
    for k, v in _tokens(p).items():
        text = text.replace(k, v)
    return text


def _subst_tree(src, dst, p, extra=None):
    tokens = dict(_tokens(p), **(extra or {}))
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    for root, _, files in os.walk(src):
        rel = os.path.relpath(root, src)
        for fname in sorted(files):
            s = os.path.join(root, fname)
            d = os.path.join(dst, rel, fname)
            if fname.endswith((".qml", ".js", ".json", ".xml", ".svg", ".conf", ".desktop", ".txt", ".css", "defaults",
                               ".sh", ".service", ".path")):
                with open(s, encoding="utf-8") as f:
                    text = f.read()
                for k, v in tokens.items():
                    text = text.replace(k, v)
                write(d, text)
            else:
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copyfile(s, d)


def palette_js():
    """Palette.js for the packages both variants share (the bar's widgets, the window switcher): one
    package id each, so they carry every variant's colours and pick by the lightness of the active
    theme's background (Kirigami.Theme.backgroundColor), switching live with the global theme."""
    # muted on the shell's glass is a step stronger than in a window (colors.muted_glass)
    pals = {v: load_palette(v)["colors"] for v in LIGHTNESS}
    for c in pals.values():
        c["muted"] = c["muted_glass"]
    lines = [".pragma library", "// generated by tools/build.py from palette/my-kde.json; do not edit", ""]
    for v, c in pals.items():
        lines.append("var %s = %s;" % (v, json.dumps(c, sort_keys=True)))
    lines.append("var state = %s;" % json.dumps({k: v for k, v in load_palette()["state"].items() if k != "comment"},
                                                  sort_keys=True))
    lines.append("var radius = %s;" % json.dumps({k: v for k, v in load_palette()["radius"].items() if k != "comment"},
                                                    sort_keys=True))
    # the size a symbolic glyph is drawn at on the bar, as the tray draws its own
    lines.append("var glyph = %d;" % load_palette()["icons"]["panel_glyph"])
    # macOS's selected row (the accent, white on it) for whichever accent and variant is active. In
    # the shell Kirigami's highlight is the Plasma style's quiet tint, one per accent and variant, so
    # the tint names the row colour that goes with it (selected(), below)
    sel, ctl = {}, {}
    for key in VARIANTS:
        c = load_palette(key)["colors"]
        sel[c["tint"]] = c["selection"]
        ctl[c["tint"]] = c["control_fill"]
    lines.append("var selectionByTint = %s;" % json.dumps(sel, sort_keys=True))
    lines.append("var controlByTint = %s;" % json.dumps(ctl, sort_keys=True))
    lines += ["", "function c(name, background) {",
              "    return (background && background.hslLightness > 0.5 ? light : dark)[name];", "}", "",
              "// the accent's selected row that goes with the shell's highlight (the tint); the tint itself",
              "// for one this build does not know",
              "function selected(tint) {",
              "    var k = String(tint).toLowerCase();",
              "    return selectionByTint[k] || tint;", "}", "",
              "// the same for the control blue: a switch, a slider, a round toggle that is on",
              "function control(tint) {",
              "    var k = String(tint).toLowerCase();",
              "    return controlByTint[k] || tint;", "}", ""]
    return "\n".join(lines)


def _add_shared(out):
    """Copy plasmoids/_shared and the generated Palette.js into a package's contents/ui."""
    shared = os.path.join(SRC, "plasmoids", "_shared")
    for root, _, files in os.walk(shared):
        rel = os.path.relpath(root, shared)
        for fname in sorted(files):
            d = os.path.join(out, "contents", "ui", rel, fname)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copyfile(os.path.join(root, fname), d)
    write(os.path.join(out, "contents", "ui", "Palette.js"), palette_js())


def build_plasmoids(p):
    # _shared holds code and glyphs every widget uses; it is copied into each package's
    # contents/ui, so there is one source and each package still installs on its own.
    src = os.path.join(SRC, "plasmoids")
    for pkg in sorted(os.listdir(src)):
        if pkg.startswith("_"):
            continue
        out = os.path.join(BUILD, "plasmoids", pkg)
        _subst_tree(os.path.join(src, pkg), out, p)
        _add_shared(out)


def build_dolphin(p):
    """Dolphin as a commander: settings.tsv (file, group, key, value, program default) for
    install.sh's setcfg, plus the helper for the parts that are not single keys."""
    out = os.path.join(BUILD, "dolphin")
    mono = p["fonts"]["mono"]
    rows = [
        # one pane until asked for (the toolbar's split button, F3; the user's pick, 2026-12-14), a
        # path you can type into, the whole path in the title
        ("dolphinrc", "General", "SplitView", "false", "false"),
        ("dolphinrc", "General", "EditableUrl", "true", "false"),
        ("dolphinrc", "General", "ShowFullPath", "true", "false"),
        ("dolphinrc", "General", "GlobalViewProps", "true", "true"),
        # no "+" selection toggle on the item under the pointer (the user found it odd, 2026-12-14)
        ("dolphinrc", "General", "ShowSelectionToggle", "false", "true"),
        # list rows in the monospace face; Dolphin has no row height of its own, a row is its icon
        # and 2 px above and below, so 24 px icons give 28 px rows (2026-12-18, the user found the
        # 20 px rows of 16 px icons cramped, then 22 px still small); the text at 11 pt, 10 looked
        # thin beside the larger icons (the same day)
        ("dolphinrc", "DetailsMode", "UseSystemFont", "false", "true"),
        ("dolphinrc", "DetailsMode", "ViewFont", "%s,11,-1,5,400,0,0,0,0,0,0,0,0,0,0,1" % mono, ""),
        ("dolphinrc", "DetailsMode", "IconSize", "24", ""),
        # with previews on, details draws at the preview size (48 by default), not the icon size
        ("dolphinrc", "DetailsMode", "PreviewSize", "24", ""),
        # the list starts and ends on the line of the path bar and the status bar: Dolphin's own 20 px
        # sides put the first column 33 px in from the places button (the user's report, 2026-12-14)
        ("dolphinrc", "DetailsMode", "LeftPadding", "0", "20"),
        ("dolphinrc", "DetailsMode", "RightPadding", "4", "20"),
        # the places sidebar draws Ion's 16 px glyphs, as GNOME's Files does (2026-12-21, the user);
        # dolphin.py names them in the places list
        ("dolphinrc", "PlacesPanel", "IconSize", "16", ""),
        # git state on every file (dolphin-plugins)
        ("dolphinrc", "VersionControl", "enabledPlugins", "Git", ""),
        # folders leave the size column empty, as in a commander: an item count arrives after the
        # column has been sized, so in the monospace face it was cut ("37 ite…")
        ("dolphinrc", "ContentDisplay", "DirectorySizeMode", "None", "ContentCount"),
        # a status bar across the bottom of each pane (item count, free space), as in an IDE, instead
        # of the small box Dolphin floats over the view's corner
        ("dolphinrc", "General", "ShowStatusBar", "FullWidth", "Small"),
        # every folder's view (details, folders first, dot files) is set by dolphin.py, in the
        # extended attribute Dolphin keeps it in
    ]
    write(os.path.join(out, "settings.tsv"), "".join("\t".join(r) + "\n" for r in rows))
    # the places sidebar inset as GNOME's Files: KIO draws a row's icon 4 px and its section heading
    # 6 px from the view's edge, compiled (kfileplacesview.cpp, s_lateralMargin), so the view itself
    # moves in. A Qt style sheet is the only data that reaches a widget's margins; Dolphin starts with
    # it from its menu entry and its D-Bus service (dolphin.py launch). A workaround the user approved
    # (2026-12-21); the permanent fix is in KIO.
    inset = p["space"]["sidebar"]
    write(os.path.join(out, "style", "places.qss"),
          "/* generated by tools/build.py from palette/my-kde.json (space.sidebar) */\n"
          "KFilePlacesView { padding-left: %dpx; padding-right: %dpx; }\n" % (inset, inset))
    # the places sidebar's first width (space.sidebar_width), read by dolphin.py
    write(os.path.join(out, "layout.json"), json.dumps({"sidebar_width": p["space"]["sidebar_width"]}) + "\n")
    shutil.copyfile(os.path.join(SRC, "dolphin", "dolphin.py"), os.path.join(out, "dolphin.py"))
    copy_safe_write(out)


def build_switcher(p):
    # Alt+Tab (KWin window switcher package); it shares the bar's line glyphs
    out = os.path.join(BUILD, "switcher", p["name"])
    _subst_tree(os.path.join(SRC, "switcher"), out, p)
    _add_shared(out)


def build_union(p):
    # application style for Union (Plasma's CSS style engine): a layer over Breeze (Union)
    # colours come from the KDE colour scheme, not as values (UNION_SLOTS)
    extra = {"{{%s}}" % t: 'custom-color("kcolorscheme", %s)' % ", ".join('"%s"' % a for a in slot)
             for t, slot in UNION_SLOTS.items()}
    _subst_tree(os.path.join(SRC, "union"), os.path.join(BUILD, "union", p["name"]), p, extra)


def build_lookandfeel(p):
    """One global theme per variant (the Dock editions went with the dock, 2026-12-21)."""
    out = os.path.join(BUILD, "look-and-feel", p["lnf_id"])
    _subst_tree(os.path.join(SRC, "look-and-feel"), out, p)
    layout = os.path.join(out, "contents", "layouts", "org.kde.plasma.desktop-layout.js")
    with open(layout, encoding="utf-8") as f:
        text = f.read()
    write(layout, text.replace("// {{task_bar_js}}\n", task_bar_js(p)))
    # System Settings shows these on the Global Theme page; without them it shows Breeze's. They
    # are the README's screenshots (docs/screenshots), taken on the machine: one picture, two uses.
    shots = os.path.join(ROOT, "docs", "screenshots")
    previews = os.path.join(out, "contents", "previews")
    os.makedirs(previews, exist_ok=True)
    shutil.copyfile(os.path.join(shots, "%s-preview.png" % p["variant"]), os.path.join(previews, "preview.png"))
    shutil.copyfile(os.path.join(shots, "%s.jpg" % p["variant"]), os.path.join(previews, "fullscreenpreview.jpg"))


def build_fonts(p):
    src = os.path.join(SRC, "fonts")
    dst = os.path.join(BUILD, "fonts", p["name"])
    if os.path.isdir(src):
        copy_tree(src, dst)
    # Rendering for a dark screen at a fractional scale: greyscale anti-aliasing (no colour fringes
    # on light-on-dark text) and slight hinting (keeps the shapes of Ubuntu Sans and Ubuntu Sans Mono, only
    # snaps heights). Written for fontconfig, so every toolkit renders the same.
    write(os.path.join(BUILD, "fonts", "60-%s.conf" % p["name"]), """<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<!-- %(name)s: font rendering. Installed and removed by install.sh. -->
<fontconfig>
  <match target="font">
    <edit name="antialias" mode="assign"><bool>true</bool></edit>
    <edit name="hinting" mode="assign"><bool>true</bool></edit>
    <edit name="hintstyle" mode="assign"><const>hintslight</const></edit>
    <edit name="rgba" mode="assign"><const>none</const></edit>
    <edit name="lcdfilter" mode="assign"><const>lcddefault</const></edit>
    <edit name="embeddedbitmap" mode="assign"><bool>false</bool></edit>
  </match>
</fontconfig>
""" % p)


# --------------------------------------------------------------------------
# window decoration (Aurorae, SVG)
#
# One window (square since 2026-12-15: radius.frame 0; the shapes still take a radius): title bar and body share the window colour, a 1 px outline (stronger on the
# focused window) and a soft shadow that falls a little downwards. Aurorae draws the shadow from
# the padding around the frame, so every piece carries its share of it. Buttons are Yaru's own glyphs
# (src/yaru/glyphs.json), quiet until hovered.

DECO = {
    "title": 34,        # title bar height
    "blur": 44,         # how far the shadow reaches past the shadow rectangle
    "drop": 16,         # the shadow rectangle sits this much lower than the window (a multiple of 4, see below)
    # no window shadow (2026-12-16, the user: "I said I don't want shadows", on every side of a
    # window, dark and light). The pieces keep their size and draw nothing: the geometry and its
    # multiple-of-4 rule stay as they were, so turning it back on is this one number.
    "shadow": 0,
    # a window button is a circle (2026-12-21, the user: "very nice, but make it round", after a
    # rounded square), 3 px apart: 12 apart they read as three loose tiles (the user: "silly and
    # apart"), 24 px ("a notch smaller" than the first 26). It was a 36 x 26 hover box, 2 px apart.
    "button_w": 24, "button_h": 24, "button_gap": 3,
    # the close button's circle is as far from the window's right edge as from its top (2026-12-23, the
    # user: "should this not go a little to the right?"): 5 of the 34 px title bar over a 24 px button.
    # It was 10, which put the bare glyph on the content line; a circle is read by its own edge
    "edge": 5,
    # side and bottom frame, in the window colour. The client area is square; inset by this much its
    # corner sits inside the rounded outline (needs > R(1 - 1/sqrt 2) + 1 px for the outline), so all
    # four corners read round without a compiled decoration.
    "frame": 4,
}


def _hex_rgb(h):
    h = h.lstrip("#")
    return "%d,%d,%d" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _deco_shadow_stops(alpha):
    # a hand-fitted falloff that reads like a gaussian: dense near the window, long soft tail
    return [(0.0, alpha), (0.2, alpha * 0.62), (0.45, alpha * 0.28), (0.7, alpha * 0.09), (1.0, 0)]


def _stops(stops):
    return "".join('<stop offset="%.3f" stop-color="#000" stop-opacity="%.3f"/>' % (o, a) for o, a in stops)


def decoration_svg(p):
    c = p["colors"]
    R = p["radius"]["frame"]          # square since 2026-12-15 (the user); cards keep radius.window
    blur, drop = DECO["blur"], DECO["drop"]
    PL = PR = blur
    PT = blur - drop
    PB = blur + drop
    # Every piece edge, and every edge between two shapes inside a piece, is a multiple of 4 px, so
    # it lands on whole device pixels at every quarter scale (1.25, 1.5, 1.75...). With a 14 px drop
    # the bottom row was 66 px (82.5 at 1.25, 115.5 at 1.75): the resampled piece smeared the bottom
    # outline into a grey band, and the two shadow fills of a bottom corner met on a half pixel and
    # left a faint line (2026-12-14). Extra rows, if any, are empty padding below the shadow's tail.
    PB += -(PB + R) % 4
    S = 4                       # length of the stretchable middle of each edge piece
    defs, parts = [], []
    # the shadow's darkest point, active and inactive; DECO["shadow"] scales both (0 = none)
    # no outline either (2026-12-16, the user: the line round a window that is not maximised, on
    # top of the "no shadows" decision): None draws none; bringing it back is these two colours
    # (border_strong focused, border unfocused)
    variants = [("decoration", None, 0.8 * DECO["shadow"]),
                ("decoration-inactive", None, 0.45 * DECO["shadow"])]
    # The title bar in the header tone (2026-12-16, the user: a maximised window's top could not be
    # told from the bar and the dock). The top row of pieces holds the whole title bar (TB, the title
    # height rounded up to the 4 px rule; the client covers the rest), so it can take its own colour
    # while the centre, which Aurorae stretches over the side and bottom frame, keeps the window's.
    TB = DECO["title"] + (-DECO["title"]) % 4
    # piece boxes in one shared coordinate system: the window body spans
    # x in [PL, PL + 2R + S], y in [PT, PT + 2R + 2*drop + S]
    bx0, by0 = PL, PT
    bx1 = PL + 2 * R + S
    by1 = by0 + TB + S
    # the shadow rectangle is the body moved down by `drop`
    sx0, sy0, sx1, sy1 = bx0, by0 + drop, bx1, by1 + drop
    W = bx1 + PR
    H = by1 + PB
    # where each piece is cut: corners hold the whole rounded corner of body and shadow
    xs = [0, bx0 + R, bx1 - R, W]
    ys = [0, by0 + TB, by1 - R, H]
    # the outer rows and columns are drawn at their own size; the middle ones are stretched anyway
    for edges in (xs, ys):
        if (edges[1] - edges[0]) % 4 or (edges[3] - edges[2]) % 4 or drop % 4 or R % 4 or PT % 4:
            sys.exit("aurorae: corner pieces %s are not multiples of 4 px; they blur at 1.25 and 1.75"
                     % [b - a for a, b in zip(edges, edges[1:])])
    names = [["topleft", "top", "topright"], ["left", "center", "right"], ["bottomleft", "bottom", "bottomright"]]
    gap = 10                    # pieces are laid apart so their bounds never touch
    for vi, (prefix, outline, alpha) in enumerate(variants):
        oy = vi * (H + 3 * gap + 10)
        sid = prefix.replace("-", "_")
        stops = _stops(_deco_shadow_stops(alpha))
        corner_r = R + blur
        f = R / corner_r
        rstops = _stops([(0.0, alpha), (f, alpha)] + [(f + (1 - f) * o, a) for o, a in _deco_shadow_stops(alpha)[1:]])
        defs.append('<radialGradient id="%s_c" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="%d">%s</radialGradient>'
                    % (sid, corner_r, rstops))
        for d, (x1, y1, x2, y2) in {"l": (1, 0, 0, 0), "r": (0, 0, 1, 0), "t": (0, 1, 0, 0), "b": (0, 0, 0, 1)}.items():
            defs.append('<linearGradient id="%s_%s" x1="%d" y1="%d" x2="%d" y2="%d">%s</linearGradient>'
                        % (sid, d, x1, y1, x2, y2, stops))
        for row in range(3):
            for col in range(3):
                x0, x1 = xs[col], xs[col + 1]
                y0, y1 = ys[row], ys[row + 1]
                dx = col * gap
                dy = oy + row * gap
                el = []
                # shadow
                if row == 1 and col == 0:
                    el.append('<rect x="%d" y="%d" width="%d" height="%d" fill="url(#%s_l)"/>' % (x0, y0, sx0 - x0, y1 - y0, sid))
                if row == 1 and col == 2:
                    el.append('<rect x="%d" y="%d" width="%d" height="%d" fill="url(#%s_r)"/>' % (sx1, y0, x1 - sx1, y1 - y0, sid))
                if row == 0 and col == 1:
                    el.append('<rect x="%d" y="%d" width="%d" height="%d" fill="url(#%s_t)"/>' % (x0, 0, x1 - x0, sy0, sid))
                if row == 2 and col == 1:
                    el.append('<rect x="%d" y="%d" width="%d" height="%d" fill="url(#%s_b)"/>' % (x0, sy1, x1 - x0, H - sy1, sid))
                    # the dropped shadow rectangle shows below the window: flat, as under it
                    el.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#000" fill-opacity="%.3f"/>'
                              % (x0, by1, x1 - x0, sy1 - by1, alpha))
                if row != 1 and col != 1:
                    cx = sx0 + R if col == 0 else sx1 - R
                    cy = sy0 + R if row == 0 else sy1 - R
                    # a bottom corner piece starts where the window's corner does, `drop` above the
                    # shadow's: that strip continues the side piece (its straight gradient, solid
                    # under the window), and only below it does the round falloff start. A radial
                    # fill there was lighter than the side and left a seam at the corner (seen at 1.0
                    # and 2.0, 2026-12-13).
                    ry0 = y0
                    if row == 2 and cy > y0:
                        side_x, side_w = (x0, sx0 - x0) if col == 0 else (sx1, x1 - sx1)
                        under_x, under_w = (sx0, x1 - sx0) if col == 0 else (x0, sx1 - x0)
                        el.append('<rect x="%d" y="%d" width="%d" height="%d" fill="url(#%s_%s)"/>'
                                  % (side_x, y0, side_w, cy - y0, sid, "l" if col == 0 else "r"))
                        el.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#000" fill-opacity="%.3f"/>'
                                  % (under_x, y0, under_w, cy - y0, alpha))
                        ry0 = cy
                    el.append('<rect x="%d" y="%d" width="%d" height="%d" fill="url(#%s_c)" transform="translate(%d %d)" />'
                              % (x0 - cx, ry0 - cy, x1 - x0, y1 - ry0, sid, cx, cy))
                if row == 1 and col != 1:
                    # the drop puts the shadow's straight edge under the top corner pieces' reach;
                    # between shadow and body, side pieces only hold the plain gradient
                    pass
                # body: a rounded rectangle with a 1 px outline, cut to this piece
                body = ('<path fill="%s" d="M%g %gh%gv%gh%gz"/>' )
                bxa, bxb = max(x0, bx0), min(x1, bx1)
                bya, byb = max(y0, by0), min(y1, by1)
                if bxb > bxa and byb > bya:
                    if row != 1 and col != 1:
                        # corner: quarter disc and quarter ring
                        cx = bx0 + R if col == 0 else bx1 - R
                        cy = by0 + R if row == 0 else by1 - R
                        sxs = -1 if col == 0 else 1
                        sys_ = -1 if row == 0 else 1
                        ox, oyy = cx + sxs * R, cy + sys_ * R
                        # The piece holds the quarter disc and, towards the side piece, a straight
                        # part. Each is one path, disc and straight part together: drawn as a disc and
                        # a rectangle meeting at cy, both antialiased their shared edge at fractional
                        # scales and the shadow showed through as a grey line across the corner
                        # (light variant, 1.25 and 1.75, 2026-12-14).
                        sweep = 1 if (sxs * sys_) > 0 else 0   # convex: clockwise on screen when both signs agree
                        ey = y1 if row == 0 else y0            # where the straight part ends
                        el.append('<path fill="%s" d="M%g %gL%g %gA%g %g 0 0 %d %g %gL%g %gZ"/>'
                                  % (c["header"] if row == 0 else c["bg1"], ox, ey, ox, cy, R, R, sweep, cx, oyy, cx, ey))
                        ri = R - 1
                        ix, iy = cx + sxs * ri, cy + sys_ * ri
                        if outline:
                            el.append('<path fill="%s" d="M%g %gL%g %gA%g %g 0 0 %d %g %gL%g %gA%g %g 0 0 %d %g %gL%g %gZ"/>'
                                      % (outline, ox, ey, ox, cy, R, R, sweep, cx, oyy, cx, iy, ri, ri, 1 - sweep, ix, cy, ix, ey))
                    else:
                        el.append('<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>'
                                  % (bxa, bya, bxb - bxa, byb - bya, c["header"] if row == 0 else c["bg1"]))
                        if outline and row == 0:
                            el.append('<rect x="%g" y="%g" width="%g" height="1" fill="%s"/>' % (bxa, by0, bxb - bxa, outline))
                        if outline and row == 2:
                            el.append('<rect x="%g" y="%g" width="%g" height="1" fill="%s"/>' % (bxa, by1 - 1, bxb - bxa, outline))
                        if outline and col == 0:
                            el.append('<rect x="%g" y="%g" width="1" height="%g" fill="%s"/>' % (bx0, bya, byb - bya, outline))
                        if outline and col == 2:
                            el.append('<rect x="%g" y="%g" width="1" height="%g" fill="%s"/>' % (bx1 - 1, bya, byb - bya, outline))
                parts.append('<g id="%s-%s" transform="translate(%d %d)"><rect x="%d" y="%d" width="%d" height="%d" fill="none"/>%s</g>'
                             % (prefix, names[row][col], dx, dy, x0, y0, x1 - x0, y1 - y0, "".join(el)))
    # maximized: a flat bar, no outline, no shadow
    for prefix in ("decoration-maximized", "decoration-maximized-inactive"):
        oy = 2 * (H + 3 * gap + 10) + (40 if prefix.endswith("inactive") else 0)
        for row in range(3):
            for col in range(3):
                parts.append('<g id="%s-%s"><rect x="%d" y="%d" width="4" height="4" fill="%s"/></g>'
                             % (prefix, names[row][col], col * 6, oy + row * 6, c["header"]))
    total_h = 2 * (H + 3 * gap + 10) + 80
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d">\n<defs>%s</defs>\n%s\n</svg>\n'
           % (W + 3 * gap, total_h, "".join(defs), "\n".join(parts)))
    return svg, (PL, PT, PR, PB)


def _yaru_glyphs():
    with open(os.path.join(SRC, "yaru", "glyphs.json"), encoding="utf-8") as f:
        return json.load(f)["glyphs"]


# Yaru's window and title bar glyphs (src/yaru/glyphs.json), on a 16 x 16 grid
YARU_GLYPHS = _yaru_glyphs()


def yaru_glyph(kind, ink):
    """One of Yaru's glyphs as SVG shapes, filled with ink.

    Each names a stroke in its own colour at opacity 0, not none: KDE draws the GTK title buttons
    (~/.config/gtk-3.0/assets) by rendering this SVG with QtSvg into Qt's SVG generator, which
    writes "no stroke" as a black 1 px stroke (a pen with no brush), and GTK's librsvg draws it.
    Every GTK3 app's window buttons (and Chrome's in its GTK mode) had a black edge round the thin
    glyph, black altogether on the dark title bar (2026-12-21). So the stroke is the glyph's own
    colour, at opacity 0 for QtSvg (KWin) and a hundredth of a unit wide for the generator, which
    keeps the colour and the width but drops the opacity: nothing shows in either."""
    return "".join('<path d="%s" fill="%s" stroke="%s" stroke-opacity="0" stroke-width="0.01"%s%s/>' % (
        q["d"], ink, ink, ' fill-opacity="%g"' % q["opacity"] if "opacity" in q else "",
        ' fill-rule="%s"' % q["rule"] if "rule" in q else "") for q in YARU_GLYPHS[kind]["paths"])


def button_svg(kind, p):
    c = p["colors"]
    w, h = DECO["button_w"], DECO["button_h"]
    gx, gy = (w - 16) / 2, (h - 16) / 2
    # A circle always there, in the text colour at state.title_button (2026-12-21, the user); under
    # the pointer the one hover is added on top, pressed the press. Close is no different: a red or
    # pink close read as heavy (the user, 2026-12-13).
    st = p["state"]
    rect = '<circle cx="%g" cy="%g" r="%g" %%s/>' % (w / 2, h / 2, min(w, h) / 2)
    rest = rect % hover_fill(c, st["title_button"])
    hover = (c["fg"], rect % hover_fill(c, st["title_button"] + st["hover"]))
    down = (c["fg"], rect % hover_fill(c, st["title_button"] + st["press"]))
    states = [
        # name, glyph colour, background
        ("active", c["fg"], rest),
        ("inactive", c["muted"], rest),
        ("hover",) + hover,
        ("hover-inactive",) + hover,
        ("pressed",) + down,
        ("pressed-inactive",) + down,
        ("deactivated", c["border_strong"], rest),
        ("deactivated-inactive", c["border_strong"], rest),
    ]
    parts = []
    for i, (state, ink, back) in enumerate(states):
        ox = i * (w + 10)
        parts.append('<g id="%s-center" transform="translate(%d 0)"><rect width="%d" height="%d" fill="none"/>%s'
                     '<g transform="translate(%g %g)">%s</g></g>'
                     % (state, ox, w, h, back, gx, gy, yaru_glyph(kind, ink)))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d">\n%s\n</svg>\n'
            % (len(states) * (w + 10), h, "\n".join(parts)))


def build_aurorae(p):
    name = p["name"]
    c = p["colors"]
    out = os.path.join(BUILD, "aurorae", name)
    if os.path.isdir(out):
        shutil.rmtree(out)
    svg, (pl, pt, pr, pb) = decoration_svg(p)
    write(os.path.join(out, "decoration.svg"), svg)
    for kind in YARU_GLYPHS:
        write(os.path.join(out, kind + ".svg"), button_svg(kind, p))
    t, bw, bh, fr = DECO["title"], DECO["button_w"], DECO["button_h"], DECO["frame"]
    edge = DECO["edge"]
    if fr <= p["radius"]["frame"] * (1 - 0.5 ** 0.5) + 1:
        sys.exit("aurorae: frame %d px is too thin for a %d px corner radius" % (fr, p["radius"]["frame"]))
    write(os.path.join(out, name + "rc"), ini([
        ("General", [("ActiveTextColor", _hex_rgb(c["fg"])), ("InactiveTextColor", _hex_rgb(c["muted"])),
                     ("UseTextShadow", "false"), ("HaloActive", "false"), ("HaloInactive", "false"),
                     ("TitleAlignment", "Center"), ("TitleVerticalAlignment", "Center"),
                     ("Animation", "120"), ("DecorationPosition", "0"), ("Shadow", "true")]),
        ("Layout", [("BorderLeft", str(fr)), ("BorderRight", str(fr)), ("BorderBottom", str(fr)), ("BorderTop", "0"),
                    ("TitleEdgeTop", "0"), ("TitleEdgeBottom", "0"), ("TitleEdgeLeft", "14"),
                    # the close button stands as far from the right edge as from the top
                    # (docs/DESIGN.md, Alignment): its square is centred on the glyph
                    ("TitleEdgeRight", str(edge)),
                    ("TitleEdgeTopMaximized", "0"), ("TitleEdgeBottomMaximized", "0"),
                    ("TitleEdgeLeftMaximized", "14"), ("TitleEdgeRightMaximized", str(edge)),
                    ("TitleBorderLeft", "10"), ("TitleBorderRight", "10"), ("TitleHeight", str(t)),
                    ("ButtonWidth", str(bw)), ("ButtonHeight", str(bh)), ("ButtonSpacing", str(DECO["button_gap"])),
                    ("ButtonMarginTop", str((t - bh) // 2)), ("ButtonMarginTopMaximized", str((t - bh) // 2)),
                    ("ExplicitButtonSpacer", "10"),
                    ("PaddingLeft", str(pl)), ("PaddingTop", str(pt)), ("PaddingRight", str(pr)), ("PaddingBottom", str(pb))]),
    ]))
    write(os.path.join(out, "metadata.desktop"), ini([("Desktop Entry", [
        ("Name", p["display_name"]), ("Comment", p["description"]),
        ("X-KDE-PluginInfo-Name", name), ("X-KDE-PluginInfo-Author", p["author"]),
        ("X-KDE-PluginInfo-Version", p["version"]), ("X-KDE-PluginInfo-License", p["license"]),
        ("X-KDE-PluginInfo-Category", ""), ("X-KDE-ServiceTypes", "KWin/Decoration"),
    ])]))


# --------------------------------------------------------------------------
# VS Code: one extension holding both variants as colour themes, packed as a .vsix that the
# editor's own command line installs (code --install-extension). Syntax colours follow the Kate
# theme, so code reads the same in both editors.

VSCODE_PUBLISHER = "mykde"
VSCODE_NAME = "my-kde-theme"


def vscode_theme(p):
    c, a, b = p["colors"], p["ansi"]["normal"], p["ansi"]["bright"]
    ed = c["editor"]
    dark = p["variant"] == "dark"
    clear = "#00000000"
    colors = {
        "foreground": c["fg"], "descriptionForeground": c["muted"], "errorForeground": c["negative"],
        "icon.foreground": c["fg_soft"], "focusBorder": c["accent"] + "99", "selection.background": c["text_selection"],
        "widget.border": c["border"], "widget.shadow": "#00000000",  # no shadow under menus and popups (2026-12-16)
        "sash.hoverBorder": c["accent"],
        "textLink.foreground": c["accent"], "textLink.activeForeground": c["accent_soft"],
        "textBlockQuote.background": c["bg1"], "textBlockQuote.border": c["border_strong"],
        "textCodeBlock.background": c["bg1"], "textPreformat.foreground": a[6],
        # a filled button carries text: white on the accent's selected tone, as macOS's default
        # button (control_fill is sized for a tick mark, 3:1; white read 3.0 to 3.5:1 on it in the
        # light variant, and the dark one put near-black text on the blue, 2026-12-21). Under the
        # pointer it goes a step darker, so the text only gains
        "button.background": c["selection"], "button.foreground": c["on_accent"],
        "button.hoverBackground": mix(c["selection"], "#000000", 0.12), "button.border": clear,
        "button.secondaryBackground": c["bg3"], "button.secondaryForeground": c["fg"],
        "button.secondaryHoverBackground": c["border"],
        "badge.background": c["accent"], "badge.foreground": ed,
        "checkbox.background": c["bg2"], "checkbox.border": c["border_strong"], "checkbox.foreground": c["fg"],
        "input.background": c["bg2"], "input.border": c["border"], "input.foreground": c["fg"],
        "input.placeholderForeground": c["faint"], "inputOption.activeBorder": c["accent"],
        "inputOption.activeBackground": c["tint"], "inputOption.activeForeground": c["fg"],
        "inputValidation.errorBorder": c["negative"], "inputValidation.errorBackground": c["bg1"],
        "inputValidation.warningBorder": c["neutral"], "inputValidation.warningBackground": c["bg1"],
        "inputValidation.infoBorder": c["accent"], "inputValidation.infoBackground": c["bg1"],
        "dropdown.background": c["bg2"], "dropdown.border": c["border"], "dropdown.foreground": c["fg"],
        "dropdown.listBackground": c["raised"],
        "scrollbar.shadow": clear, "scrollbarSlider.background": c["border"] + "99",
        "scrollbarSlider.hoverBackground": c["border_strong"] + "99",
        "scrollbarSlider.activeBackground": c["border_strong"],
        "progressBar.background": c["accent"],
        "list.activeSelectionBackground": c["selection"], "list.activeSelectionForeground": c["on_accent"],
        "list.activeSelectionIconForeground": c["on_accent"],
        "list.inactiveSelectionBackground": c["selection_inactive"], "list.inactiveSelectionForeground": c["fg"],
        "list.hoverBackground": c["bg3"], "list.hoverForeground": c["fg"], "list.focusOutline": clear,
        "list.focusBackground": c["tint"], "list.highlightForeground": c["accent_soft"] if dark else c["accent"],
        "list.errorForeground": c["negative"], "list.warningForeground": c["neutral"],
        "list.dropBackground": c["tint"], "tree.indentGuidesStroke": c["border"],
        "activityBar.background": c["bg0"], "activityBar.foreground": c["fg_soft"],
        "activityBar.inactiveForeground": c["faint"], "activityBar.border": c["border"],
        "activityBar.activeBorder": c["accent"], "activityBarBadge.background": c["accent"],
        "activityBarBadge.foreground": ed,
        "sideBar.background": c["bg1"], "sideBar.foreground": c["fg_soft"], "sideBar.border": c["border"],
        "sideBarTitle.foreground": c["muted"], "sideBarSectionHeader.background": c["bg1"],
        "sideBarSectionHeader.foreground": c["fg_soft"], "sideBarSectionHeader.border": c["border"],
        "editorGroupHeader.tabsBackground": c["bg1"], "editorGroupHeader.tabsBorder": c["border"],
        "editorGroup.border": c["border"], "editorGroup.dropBackground": c["tint"] + "80",
        "tab.activeBackground": ed, "tab.activeForeground": c["fg"], "tab.inactiveBackground": c["bg1"],
        "tab.inactiveForeground": c["muted"], "tab.border": c["border"],
        "tab.hoverBackground": c["bg3"],
        "tab.unfocusedActiveForeground": c["fg_soft"], "tab.unfocusedInactiveForeground": c["faint"],
        "editor.background": ed, "editor.foreground": c["fg"],
        "editorLineNumber.foreground": c["faint"], "editorLineNumber.activeForeground": c["fg_soft"],
        "editorCursor.foreground": c["accent"],
        "editor.selectionBackground": c["text_selection"], "editor.inactiveSelectionBackground": c["selection_inactive"],
        "editor.selectionHighlightBackground": c["text_selection"] + "80", "editor.wordHighlightBackground": c["bg3"],
        "editor.wordHighlightStrongBackground": c["text_selection"] + "80",
        "editor.findMatchBackground": mix(c["accent"], ed, 0.55),
        "editor.findMatchHighlightBackground": mix(c["accent"], ed, 0.75),
        "editor.findRangeHighlightBackground": c["bg3"],
        "editor.lineHighlightBackground": c["bg1"], "editor.lineHighlightBorder": c["bg1"],
        "editor.rangeHighlightBackground": c["bg3"] + "80",
        "editorIndentGuide.background1": c["border"], "editorIndentGuide.activeBackground1": c["border_strong"],
        "editorWhitespace.foreground": c["border"], "editorRuler.foreground": c["border"],
        "editorBracketMatch.background": c["tint"], "editorBracketMatch.border": c["tint"],
        "editorBracketHighlight.foreground1": a[4], "editorBracketHighlight.foreground2": a[5],
        "editorBracketHighlight.foreground3": a[6],
        "editorBracketHighlight.unexpectedBracket.foreground": c["negative"],
        "editorCodeLens.foreground": c["faint"], "editorLink.activeForeground": c["accent"],
        "editorGutter.background": ed, "editorGutter.addedBackground": c["positive"],
        "editorGutter.modifiedBackground": c["neutral"], "editorGutter.deletedBackground": c["negative"],
        "editorError.foreground": c["negative"], "editorWarning.foreground": c["neutral"],
        "editorInfo.foreground": c["accent"], "editorHint.foreground": c["muted"],
        "editorOverviewRuler.border": c["border"],
        "editorWidget.background": c["bg1"], "editorWidget.border": c["border"], "editorWidget.foreground": c["fg"],
        "editorSuggestWidget.background": c["bg1"], "editorSuggestWidget.border": c["border"],
        "editorSuggestWidget.foreground": c["fg"], "editorSuggestWidget.selectedBackground": c["tint"],
        "editorSuggestWidget.highlightForeground": c["accent_soft"] if dark else c["accent"],
        "editorHoverWidget.background": c["bg1"], "editorHoverWidget.border": c["border"],
        "peekView.border": c["accent"], "peekViewEditor.background": c["bg1"],
        "peekViewResult.background": c["bg1"], "peekViewTitle.background": c["bg1"],
        "peekViewResult.selectionBackground": c["tint"],
        "diffEditor.insertedTextBackground": c["positive"] + "26", "diffEditor.removedTextBackground": c["negative"] + "26",
        "diffEditor.insertedLineBackground": c["positive"] + "14", "diffEditor.removedLineBackground": c["negative"] + "14",
        "panel.background": ed, "panel.border": c["border"], "panelTitle.activeForeground": c["fg"],
        "panelTitle.inactiveForeground": c["muted"], "panelTitle.activeBorder": c["accent"],
        "statusBar.background": c["bg0"], "statusBar.foreground": c["muted"], "statusBar.border": c["border"],
        "statusBar.noFolderBackground": c["bg0"], "statusBar.debuggingBackground": c["tint"],
        "statusBar.debuggingForeground": c["fg"], "statusBarItem.hoverBackground": c["bg3"],
        "statusBarItem.remoteBackground": c["tint"], "statusBarItem.remoteForeground": c["fg"],
        "titleBar.activeBackground": c["bg0"], "titleBar.activeForeground": c["fg_soft"],
        "titleBar.inactiveBackground": c["bg0"], "titleBar.inactiveForeground": c["faint"],
        "titleBar.border": c["border"],
        "menu.background": c["bg1"], "menu.foreground": c["fg"], "menu.selectionBackground": c["selection"], "menu.selectionForeground": c["on_accent"],
        "menu.separatorBackground": c["border"], "menu.border": c["border"],
        "menubar.selectionBackground": c["bg3"],
        "quickInput.background": c["bg1"], "quickInput.foreground": c["fg"],
        "quickInputList.focusBackground": c["tint"], "quickInputTitle.background": c["bg1"],
        "pickerGroup.foreground": c["accent_soft"] if dark else c["accent"], "pickerGroup.border": c["border"],
        "keybindingLabel.background": c["bg3"], "keybindingLabel.foreground": c["fg_soft"],
        "keybindingLabel.border": c["border"], "keybindingLabel.bottomBorder": c["border_strong"],
        "notifications.background": c["bg1"], "notifications.foreground": c["fg"], "notifications.border": c["border"],
        "notificationCenterHeader.background": c["bg1"], "notificationToast.border": c["border"],
        "notificationsErrorIcon.foreground": c["negative"], "notificationsWarningIcon.foreground": c["neutral"],
        "notificationsInfoIcon.foreground": c["accent"],
        "breadcrumb.foreground": c["muted"], "breadcrumb.focusForeground": c["fg"],
        "breadcrumb.activeSelectionForeground": c["fg"], "breadcrumbPicker.background": c["bg1"],
        "gitDecoration.modifiedResourceForeground": c["neutral"],
        "gitDecoration.addedResourceForeground": c["positive"],
        "gitDecoration.untrackedResourceForeground": c["positive"],
        "gitDecoration.deletedResourceForeground": c["negative"],
        "gitDecoration.conflictingResourceForeground": c["link_visited"],
        "gitDecoration.ignoredResourceForeground": c["faint"],
        "debugToolBar.background": c["bg1"], "debugToolBar.border": c["border"],
        "minimap.background": ed, "minimapSlider.background": c["border"] + "66",
        "terminal.background": ed, "terminal.foreground": c["fg"], "terminal.border": c["border"],
        "terminalCursor.foreground": c["accent"], "terminal.selectionBackground": c["text_selection"],
    }
    names = ("Black", "Red", "Green", "Yellow", "Blue", "Magenta", "Cyan", "White")
    for i, n in enumerate(names):
        colors["terminal.ansi" + n] = a[i]
        colors["terminal.ansiBright" + n] = b[i]

    def rule(scope, fg=None, style=None):
        s = {}
        if fg:
            s["foreground"] = fg
        if style is not None:
            s["fontStyle"] = style
        return {"scope": scope, "settings": s}

    # the same choices as build_kate's text styles
    tokens = [
        rule(["comment", "punctuation.definition.comment"], c["muted"], "italic"),
        rule(["comment.block.documentation", "string.quoted.docstring"], c["muted"]),
        rule(["keyword", "storage.modifier", "keyword.other"], a[5]),
        rule(["keyword.control", "keyword.control.flow"], a[5], "bold"),
        rule(["keyword.control.import", "keyword.control.from", "keyword.control.export"], a[5]),
        rule(["keyword.operator", "punctuation.separator", "punctuation.accessor"], c["fg_soft"]),
        rule(["keyword.operator.new", "keyword.operator.expression", "keyword.operator.logical.python"], a[5]),
        rule(["storage.type", "entity.name.type", "entity.name.class", "support.type", "support.class",
              "entity.other.inherited-class", "entity.name.namespace"], a[6]),
        rule(["entity.name.function", "support.function", "meta.function-call entity.name.function"], a[4]),
        rule(["variable", "meta.definition.variable", "variable.other.readwrite"], c["fg"]),
        rule(["variable.language", "support.variable"], a[6]),
        rule(["string", "string.quoted", "string.template"], a[2]),
        rule(["constant.character", "constant.character.escape", "constant.other.placeholder"], a[6]),
        rule(["string.regexp", "string.interpolated"], a[1]),
        rule(["constant.numeric", "constant.language", "constant", "support.constant",
              "variable.other.constant", "variable.other.enummember"], a[3]),
        rule(["meta.preprocessor", "entity.other.attribute-name", "meta.decorator",
              "entity.name.function.decorator", "punctuation.decorator"], a[3]),
        rule(["entity.name.tag", "meta.tag.sgml"], a[5]),
        rule(["support.type.property-name", "meta.object-literal.key", "entity.name.tag.yaml"], a[4]),
        rule(["markup.heading", "entity.name.section"], c["accent"], "bold"),
        rule(["markup.bold"], None, "bold"),
        rule(["markup.italic"], None, "italic"),
        rule(["markup.underline.link", "string.other.link"], c["accent"]),
        rule(["markup.inline.raw", "markup.fenced_code"], a[6]),
        rule(["markup.quote"], c["muted"], "italic"),
        rule(["markup.inserted"], c["positive"]),
        rule(["markup.deleted"], c["negative"]),
        rule(["markup.changed"], c["neutral"]),
        rule(["invalid", "invalid.illegal"], c["negative"], "underline"),
        rule(["invalid.deprecated"], c["neutral"], "strikethrough"),
    ]
    semantic = {
        "type": a[6], "class": a[6], "interface": a[6], "struct": a[6], "enum": a[6], "namespace": a[6],
        "typeParameter": a[6], "function": a[4], "method": a[4], "macro": a[3], "enumMember": a[3],
        "variable": c["fg"], "parameter": c["fg"], "property": c["fg"], "keyword": a[5],
        "variable.readonly": a[3], "*.deprecated": {"strikethrough": True},
    }
    # No lines anywhere (2026-12-16, the user): every frame and separator is clear. Kept: what marks a
    # state or a place rather than an edge (focus, the active tab and panel title, input options,
    # validation, the sash while dragged, peek view) and the editor's own guides and rulers.
    keep = ("focusBorder", "activeBorder", "inputOption", "inputValidation", "sash.hoverBorder",
            "peekView", "contrastActiveBorder", "IndentGuide", "Ruler", "Whitespace", "BracketMatch",
            "tab.activeBorder", "tab.unfocusedActiveBorder")
    for k in list(colors):
        low = k.lower()
        if ("border" in low or "separator" in low) and not any(x.lower() in low for x in keep):
            colors[k] = clear
    for k in ("editorWidget.background", "editorSuggestWidget.background", "editorHoverWidget.background",
              "menu.background", "quickInput.background", "quickInputTitle.background",
              "notifications.background", "notificationCenterHeader.background", "breadcrumbPicker.background",
              "debugToolBar.background"):
        if k in colors:
            colors[k] = c["raised"]             # the raised tone, as the theme's menus
    return {
        "$schema": "vscode://schemas/color-theme",
        "name": p["display_name"],
        "type": "dark" if dark else "light",
        "semanticHighlighting": True,
        "colors": colors,
        "tokenColors": tokens,
        "semanticTokenColors": semantic,
    }


def build_vscode(p):
    out = os.path.join(BUILD, "vscode")
    ext = os.path.join(out, "extension")
    if os.path.isdir(out):
        shutil.rmtree(out)
    themes = []
    for v in VARIANTS:
        pv = load_palette(v)
        fname = "themes/%s.json" % pv["name"]
        write(os.path.join(ext, fname), json.dumps(vscode_theme(pv), indent=2) + "\n")
        themes.append({"label": pv["display_name"], "uiTheme": "vs-dark" if pv["variant"] == "dark" else "vs",
                       "path": "./" + fname})
    desc = "The my-kde palette for VS Code: Ion (dark) and Ion Mist (light), the same colours as the desktop."
    package = {
        "name": VSCODE_NAME, "displayName": p["family_name"], "description": desc,
        "version": p["version"], "publisher": VSCODE_PUBLISHER, "license": p["license"],
        "engines": {"vscode": "^1.70.0"}, "categories": ["Themes"],
        "contributes": {"themes": themes},
    }
    write(os.path.join(ext, "package.json"), json.dumps(package, indent=2) + "\n")
    manifest = """<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011" xmlns:d="http://schemas.microsoft.com/developer/vsx-schema-design/2011">
  <Metadata>
    <Identity Language="en-US" Id="%s" Version="%s" Publisher="%s"/>
    <DisplayName>%s</DisplayName>
    <Description xml:space="preserve">%s</Description>
    <Categories>Themes</Categories>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.70.0"/>
      <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="ui,workspace"/>
    </Properties>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Code"/>
  </Installation>
  <Dependencies/>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
  </Assets>
</PackageManifest>
""" % (VSCODE_NAME, p["version"], VSCODE_PUBLISHER, p["family_name"], desc)
    types = """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension=".json" ContentType="application/json"/><Default Extension=".vsixmanifest" ContentType="text/xml"/></Types>
"""
    write(os.path.join(out, "extension.vsixmanifest"), manifest)
    write(os.path.join(out, "[Content_Types].xml"), types)
    # a fixed timestamp and order keep the archive byte-identical between builds
    entries = [("[Content_Types].xml", os.path.join(out, "[Content_Types].xml")),
               ("extension.vsixmanifest", os.path.join(out, "extension.vsixmanifest"))]
    for root, _, files in os.walk(ext):
        for f in sorted(files):
            full = os.path.join(root, f)
            entries.append(("extension/" + os.path.relpath(full, ext).replace(os.sep, "/"), full))
    with zipfile.ZipFile(os.path.join(out, "%s.vsix" % p["name"]), "w") as z:
        for arc, full in sorted(entries):
            info = zipfile.ZipInfo(arc, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(full, "rb") as f:
                z.writestr(info, f.read())
    shutil.copy(os.path.join(SRC, "vscode", "vscode.py"), os.path.join(out, "vscode.py"))


# --------------------------------------------------------------------------
# JetBrains IDEs (PyCharm, RustRover, IntelliJ...): a theme plugin, data only. A jar (a zip) holding
# plugin.xml, one *.theme.json per variant (the IDE's own UI) and one .icls (the editor), with the
# same syntax colours as Kate and VS Code.

JETBRAINS_ID = "org.mykde.theme"


def _hx(c):
    return c.lstrip("#")[:6].upper()


def jetbrains_icls(p):
    c, a, b = p["colors"], p["ansi"]["normal"], p["ansi"]["bright"]
    ed = c["editor"]
    dark = p["variant"] == "dark"
    colors = {
        "CARET_COLOR": c["accent"], "CARET_ROW_COLOR": c["bg1"],
        "CONSOLE_BACKGROUND_KEY": ed, "GUTTER_BACKGROUND": ed, "NOTIFICATION_BACKGROUND": c["bg2"],
        "DOCUMENTATION_COLOR": c["bg1"], "LOOKUP_COLOR": c["bg1"], "ANNOTATIONS_COLOR": c["faint"],
        "LINE_NUMBERS_COLOR": c["faint"], "LINE_NUMBER_ON_CARET_ROW_COLOR": c["fg_soft"],
        "INDENT_GUIDE": c["border"], "SELECTED_INDENT_GUIDE": c["border_strong"],
        "VISUAL_INDENT_GUIDE": c["border"], "RIGHT_MARGIN_COLOR": c["border"], "WHITESPACES": c["border"],
        "TEARLINE_COLOR": c["border"], "SELECTED_TEARLINE_COLOR": c["border_strong"],
        "METHOD_SEPARATORS_COLOR": c["border"], "FOLDED_TEXT_BORDER_COLOR": c["border"],
        "SELECTION_BACKGROUND": c["text_selection"], "SELECTION_FOREGROUND": "",
        "ADDED_LINES_COLOR": c["positive"], "MODIFIED_LINES_COLOR": c["neutral"],
        "DELETED_LINES_COLOR": c["negative"], "WHITESPACES_MODIFIED_LINES_COLOR": c["neutral"],
        "IGNORED_ADDED_LINES_BORDER_COLOR": c["positive"], "IGNORED_MODIFIED_LINES_BORDER_COLOR": c["neutral"],
        "IGNORED_DELETED_LINES_BORDER_COLOR": c["negative"],
        "ScrollBar.Mac.thumbColor": c["border"], "ScrollBar.Mac.Transparent.thumbColor": c["border"],
    }
    # attribute: (foreground, background, font: 1 bold 2 italic, effect colour, effect type)
    # effect types: 1 underline, 2 wave, 3 strike-through
    def at(fg=None, bg=None, font=0, effect=None, etype=None):
        return (fg, bg, font, effect, etype)
    attrs = {
        "TEXT": at(c["fg"], ed),
        "DEFAULT_IDENTIFIER": at(c["fg"]), "DEFAULT_LOCAL_VARIABLE": at(c["fg"]),
        "DEFAULT_GLOBAL_VARIABLE": at(c["fg"]), "DEFAULT_PARAMETER": at(c["fg"]),
        "DEFAULT_INSTANCE_FIELD": at(c["fg"]), "DEFAULT_REASSIGNED_LOCAL_VARIABLE": at(c["fg"]),
        "DEFAULT_REASSIGNED_PARAMETER": at(c["fg"]),
        "DEFAULT_KEYWORD": at(a[5]),
        "DEFAULT_FUNCTION_DECLARATION": at(a[4]), "DEFAULT_FUNCTION_CALL": at(a[4]),
        "DEFAULT_INSTANCE_METHOD": at(a[4]), "DEFAULT_STATIC_METHOD": at(a[4]),
        "DEFAULT_CLASS_NAME": at(a[6]), "DEFAULT_CLASS_REFERENCE": at(a[6]),
        "DEFAULT_INTERFACE_NAME": at(a[6]), "DEFAULT_PREDEFINED_SYMBOL": at(a[6]),
        "DEFAULT_STRING": at(a[2]), "DEFAULT_VALID_STRING_ESCAPE": at(a[6]),
        "DEFAULT_INVALID_STRING_ESCAPE": at(c["negative"], None, 0, c["negative"], 2),
        "DEFAULT_NUMBER": at(a[3]), "DEFAULT_CONSTANT": at(a[3]), "DEFAULT_STATIC_FIELD": at(a[3]),
        "DEFAULT_METADATA": at(a[3]),
        "DEFAULT_LINE_COMMENT": at(c["muted"], None, 2), "DEFAULT_BLOCK_COMMENT": at(c["muted"], None, 2),
        "DEFAULT_DOC_COMMENT": at(c["muted"]), "DEFAULT_DOC_COMMENT_TAG": at(c["muted"], None, 1),
        "DEFAULT_DOC_COMMENT_TAG_VALUE": at(a[6]), "DEFAULT_DOC_MARKUP": at(c["fg_soft"]),
        "DEFAULT_OPERATION_SIGN": at(c["fg_soft"]), "DEFAULT_BRACES": at(c["fg_soft"]),
        "DEFAULT_BRACKETS": at(c["fg_soft"]), "DEFAULT_PARENTHS": at(c["fg_soft"]),
        "DEFAULT_COMMA": at(c["fg_soft"]), "DEFAULT_DOT": at(c["fg_soft"]), "DEFAULT_SEMICOLON": at(c["fg_soft"]),
        "DEFAULT_LABEL": at(a[1]), "DEFAULT_TAG": at(a[5]), "DEFAULT_ATTRIBUTE": at(a[4]),
        "DEFAULT_ENTITY": at(a[6]), "DEFAULT_TEMPLATE_LANGUAGE_COLOR": at(c["fg"], c["bg1"]),
        # Python: decorators like Kate's attributes, self and keyword arguments quieter
        "PY.DECORATOR": at(a[3]), "PY.BUILTIN_NAME": at(a[6]), "PY.PREDEFINED_DEFINITION": at(a[4]),
        "PY.PREDEFINED_USAGE": at(a[6]), "PY.SELF_PARAMETER": at(c["muted"], None, 2),
        "PY.KEYWORD_ARGUMENT": at(c["fg_soft"]), "PY.FUNC_DEFINITION": at(a[4]),
        "PY.CLASS_DEFINITION": at(a[6]), "PY.STRING.B": at(a[2]), "PY.STRING.U": at(a[2]),
        # Rust: macros like Kate's preprocessor, lifetimes quieter
        "org.rust.MACRO": at(a[3]), "org.rust.LIFETIME": at(a[1], None, 2), "org.rust.ATTRIBUTE": at(a[3]),
        "org.rust.SELF_PARAMETER": at(a[5]), "org.rust.MUT_BINDING": at(c["fg"], None, 0, c["border_strong"], 1),
        "org.rust.TYPE_PARAMETER": at(a[6]), "org.rust.ENUM_VARIANT": at(a[3]),
        # diagnostics
        "ERRORS_ATTRIBUTES": at(None, None, 0, c["negative"], 2),
        "WRONG_REFERENCES_ATTRIBUTES": at(c["negative"]),
        "WARNING_ATTRIBUTES": at(None, None, 0, c["neutral"], 2),
        "WEAK_WARNING_ATTRIBUTES": at(None, None, 0, c["faint"], 2),
        "INFO_ATTRIBUTES": at(None, None, 0, c["accent"], 2),
        "DEPRECATED_ATTRIBUTES": at(None, None, 0, c["muted"], 3),
        "MARKED_FOR_REMOVAL_ATTRIBUTES": at(None, None, 0, c["negative"], 3),
        "NOT_USED_ELEMENT_ATTRIBUTES": at(c["faint"]),
        "BAD_CHARACTER": at(None, mix(c["negative"], ed, 0.7)),
        "TODO_DEFAULT_ATTRIBUTES": at(c["accent"], None, 2),
        # find, caret, braces
        "SEARCH_RESULT_ATTRIBUTES": at(None, mix(c["accent"], ed, 0.75)),
        "TEXT_SEARCH_RESULT_ATTRIBUTES": at(None, mix(c["accent"], ed, 0.55)),
        "WRITE_SEARCH_RESULT_ATTRIBUTES": at(None, mix(c["neutral"], ed, 0.7)),
        "IDENTIFIER_UNDER_CARET_ATTRIBUTES": at(None, c["bg3"]),
        "WRITE_IDENTIFIER_UNDER_CARET_ATTRIBUTES": at(None, mix(c["neutral"], ed, 0.8)),
        "MATCHED_BRACE_ATTRIBUTES": at(None, c["tint"], 1),
        "UNMATCHED_BRACE_ATTRIBUTES": at(None, mix(c["negative"], ed, 0.7)),
        "HYPERLINK_ATTRIBUTES": at(c["accent"], None, 0, c["accent"], 1),
        "FOLLOWED_HYPERLINK_ATTRIBUTES": at(c["link_visited"], None, 0, c["link_visited"], 1),
        "FOLDED_TEXT_ATTRIBUTES": at(c["muted"], c["bg3"]),
        "INLAY_DEFAULT": at(c["muted"], c["bg2"]), "INLINE_PARAMETER_HINT": at(c["muted"], c["bg2"]),
        "INLINE_PARAMETER_HINT_HIGHLIGHTED": at(c["fg"], c["bg3"]),
        "BREAKPOINT_ATTRIBUTES": at(None, mix(c["negative"], ed, 0.8)),
        "EXECUTIONPOINT_ATTRIBUTES": at(None, mix(c["accent"], ed, 0.7)),
        "LIVE_TEMPLATE_ATTRIBUTES": at(None, None, 0, c["accent"], 0),
        # diff and VCS
        "DIFF_INSERTED": at(None, mix(c["positive"], ed, 0.82)),
        "DIFF_MODIFIED": at(None, mix(c["accent"], ed, 0.82)),
        "DIFF_DELETED": at(None, mix(c["negative"], ed, 0.82)),
        "DIFF_CONFLICT": at(None, mix(c["neutral"], ed, 0.8)),
        # console: the terminal's ANSI colours
        "CONSOLE_NORMAL_OUTPUT": at(c["fg"]), "CONSOLE_ERROR_OUTPUT": at(c["negative"]),
        "CONSOLE_USER_INPUT": at(a[2]), "CONSOLE_SYSTEM_OUTPUT": at(c["muted"]),
        "LOG_ERROR_OUTPUT": at(c["negative"]), "LOG_WARNING_OUTPUT": at(c["neutral"]),
        "LOG_INFO_OUTPUT": at(c["fg"]), "LOG_DEBUG_OUTPUT": at(c["muted"]), "LOG_VERBOSE_OUTPUT": at(c["faint"]),
    }
    names = ("BLACK", "RED", "GREEN", "YELLOW", "BLUE", "MAGENTA", "CYAN", "GRAY")
    for i, n in enumerate(names):
        attrs["CONSOLE_%s_OUTPUT" % n] = at(a[i])
    for i, n in enumerate(("DARKGRAY", "RED_BRIGHT", "GREEN_BRIGHT", "YELLOW_BRIGHT", "BLUE_BRIGHT",
                           "MAGENTA_BRIGHT", "CYAN_BRIGHT", "WHITE")):
        attrs["CONSOLE_%s_OUTPUT" % n] = at(b[i])

    out = ['<scheme name="%s" version="142" parent_scheme="%s">' % (p["display_name"], "Darcula" if dark else "Default"),
           "  <metaInfo>", '    <property name="ide">idea</property>',
           '    <property name="originalScheme">%s</property>' % p["display_name"], "  </metaInfo>",
           "  <colors>"]
    for k in sorted(colors):
        out.append('    <option name="%s" value="%s" />' % (k, _hx(colors[k]) if colors[k] else ""))
    out.append("  </colors>")
    out.append("  <attributes>")
    for k in sorted(attrs):
        fg, bg, font, effect, etype = attrs[k]
        out.append('    <option name="%s">' % k)
        out.append("      <value>")
        if fg:
            out.append('        <option name="FOREGROUND" value="%s" />' % _hx(fg))
        if bg:
            out.append('        <option name="BACKGROUND" value="%s" />' % _hx(bg))
        if font:
            out.append('        <option name="FONT_TYPE" value="%d" />' % font)
        if effect:
            out.append('        <option name="EFFECT_COLOR" value="%s" />' % _hx(effect))
            out.append('        <option name="EFFECT_TYPE" value="%d" />' % etype)
        out.append("      </value>")
        out.append("    </option>")
    out.append("  </attributes>")
    out.append("</scheme>")
    return "\n".join(out) + "\n"


def _alpha(c, a):
    return "%s%02X" % (c[:7].upper(), round(a * 255))


# JetBrains draws its own title bar on Linux, with buttons from its icon set (linux/theme/kde/... under
# KDE, .../gnome/... elsewhere), one file per state. A theme may swap icons by path, so the plugin ships
# our Aurorae buttons in that shape: the same glyph, the same circle, close alike.
JB_BUTTON_STATES = ("", "Hover", "Pressed", "Inactive")


def jetbrains_button_svg(kind, state, p):
    # the circle of our window buttons, always there (button_svg); at the IDE's own 20 px, which its
    # title bar is laid out for (JetBrains' KDE icons are 20 x 20)
    c = p["colors"]
    st = p["state"]
    alpha = st["title_button"] + {"Hover": st["hover"], "Pressed": st["press"]}.get(state, 0)
    ink = c["muted"] if state == "Inactive" else c["fg"]
    square = '<circle cx="10" cy="10" r="10" %s/>' % hover_fill(c, alpha)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20">%s'
            '<g transform="translate(2 2)">%s</g></svg>\n' % (square, yaru_glyph(kind, ink)))


def jetbrains_button_icons(p):
    """{path in the jar: svg} and the theme's icon map for the title bar buttons of one variant."""
    files, icons = {}, {}
    for kind in ("minimize", "maximize", "restore", "close"):
        for state in JB_BUTTON_STATES:
            ours = "/titlebar/%s/%s%s.svg" % (p["name"], kind, state)
            files[ours[1:]] = jetbrains_button_svg(kind, state, p)
            # the IDE asks for name_dark.svg in a dark theme; ours already fit their variant
            files[ours[1:].replace(".svg", "_dark.svg")] = files[ours[1:]]
            for desktop in ("kde", "gnome"):
                for suffix in ("", "_dark"):
                    icons["/linux/theme/%s/%s%s%s.svg" % (desktop, kind, state, suffix)] = ours.replace(".svg", suffix + ".svg")
    # the small close of the IDE's tabs (and its other small closes): the tab close of every tab bar
    # in the theme, a faint circle there at rest too (tab_close_svg)
    for theirs, state in (("closeSmall", "rest"), ("closeSmallHovered", "hover")):
        ours = "/titlebar/%s/tab-%s.svg" % (p["name"], theirs)
        files[ours[1:]] = tab_close_svg(p, state)
        files[ours[1:].replace(".svg", "_dark.svg")] = files[ours[1:]]
        for suffix in ("", "_dark"):
            icons["/expui/general/%s%s.svg" % (theirs, suffix)] = ours.replace(".svg", suffix + ".svg")
    return files, icons


def jetbrains_theme(p):
    """The IDE's own UI. Parent: JetBrains' "Islands" theme, which draws every surface from about a
    hundred semantic colour names (text-default, tool-window-bg, selection-bg-active...); redefining
    those from the palette restyles all of it without copying its 850 keys."""
    c, s = p["colors"], p["state"]
    ed = c["editor"]
    dark = p["variant"] == "dark"
    soft = lambda col, t: mix(col, ed, t)
    on_white = lambda col: _darken_for(col, c["on_accent"], 4.5)
    hover, press = _alpha(c["fg"], s["hover"]), _alpha(c["fg"], s["press"])
    colors = {
        "transparent": _alpha(ed, 0),
        # text
        "text-default": c["fg"], "editor-text": c["fg"], "text-muted": c["fg_soft"],
        "text-secondary": c["muted"], "text-disabled": c["faint"],
        "text-over-accent": c["on_accent"], "text-over-accent-inverted": c["fg"],
        "text-link": c["accent"], "text-error": c["negative"], "text-warning": c["neutral"],
        "text-success": c["positive"],
        # layers: editor and tool windows are the editor's ground, the frame is the window colour,
        # popups the view colour (as in the rest of the desktop)
        "layer-0-bg": ed, "layer-0-bg-inline": c["bg1"] if dark else c["bg1"],
        "layer-0-border": c["border"], "layer-0-border-inline": c["border"],
        "layer-1-bg": c["bg2"], "layer-1-bg-inline": c["bg3"],
        "layer-1-border": c["border"], "layer-1-border-inline": c["border_strong"],
        "layer-2-bg": c["bg3"], "layer-2-bg-inline": c["bg3"],
        "layer-2-border": c["border_strong"], "layer-2-border-inline": c["border_strong"],
        "main-window-bg": c["bg1"], "main-window-border": c["border"],
        "main-window-bg-alt": c["bg1"], "tool-window-bg-alt": ed, "editor-border-alt": c["border"],
        # accents: a filled control carries white text (text-over-accent), as macOS's buttons: the
        # brand on the accent's selected tone, the status fills darkened until white reads on them
        # (the light variant's already do; the dark ones are text colours, light, and go darker)
        "accent-brand-bg": c["selection"], "accent-brand-border": c["selection"],
        "accent-brand-bg-secondary": soft(c["accent"], 0.78), "accent-brand-border-secondary": soft(c["accent"], 0.5),
        "accent-error-bg": on_white(c["negative"]), "accent-error-border": on_white(c["negative"]),
        "accent-error-bg-secondary": soft(c["negative"], 0.82), "accent-error-border-secondary": soft(c["negative"], 0.5),
        "accent-warning-bg": on_white(c["neutral"]), "accent-warning-border": on_white(c["neutral"]),
        "accent-warning-bg-secondary": soft(c["neutral"], 0.82), "accent-warning-border-secondary": soft(c["neutral"], 0.5),
        "accent-success-bg": on_white(c["positive"]), "accent-success-border": on_white(c["positive"]),
        "accent-success-bg-secondary": soft(c["positive"], 0.82), "accent-success-border-secondary": soft(c["positive"], 0.5),
        "accent-neutral-bg": on_white(c["muted"]),
        # the theme's one hover: the text colour at state.hover / state.press
        "core-bg-transparent-hovered": hover, "core-bg-transparent-pressed": press,
        "core-border-transparent": _alpha(c["fg"], s["press"]),
        "selection-bg-active": c["tint"], "selection-bg-active-muted": c["selection_inactive"],
        "selection-bg-inactive": c["selection_inactive"], "selection-bg-hovered": hover,
        # tabs as everywhere in the theme (option A of the Konsole tabs canvas, 2026-12-14): the open
        # one filled with the selection tint, its frame the same colour so none shows; the inactive
        # selection when the editor does not have the focus
        "tab-selected-bg-active": c["tint"], "tab-selected-bg-inactive": c["selection_inactive"],
        "tab-selected-border-active": c["tint"], "tab-selected-border-inactive": c["selection_inactive"],
        "tab-file-color-mask-bg": _alpha(ed, 0.5),
        "toolbar-selected-bg": c["tint"], "toolbar-selected-bg-hovered": soft(c["accent"], 0.6),
        "control-bg-raised": c["bg3"], "control-border": c["border_strong"],
        "control-border-disabled": c["border"], "control-border-raised": c["border_strong"],
        "control-border-over-accent": _alpha(ed, 0.3), "control-bg-small": c["bg3"],
        "control-bg-small-disabled": c["bg2"], "control-border-small": c["border_strong"],
        "control-error-border-secondary": soft(c["negative"], 0.4),
        "control-warning-border-secondary": soft(c["neutral"], 0.4),
        "toolbar-run-bg-hovered": soft(c["positive"], 0.2), "toolbar-stop-bg-hovered": soft(c["negative"], 0.2),
        "toggle-on-notch": ed, "toggle-off-notch": c["fg_soft"], "icon-over-accent": c["on_accent"],
        "icon-default-stroke": c["fg_soft"], "icon-disabled": c["faint"], "icon-green-stroke": c["positive"],
        "tree-indent-guide-border": c["border"], "search-match-bg": soft(c["accent"], 0.55),
        "presentation-assistant-bg": c["bg2"],
        "got-it-bg": c["bg3"], "got-it-border": c["border_strong"], "got-it-text-link": c["accent"],
        "got-it-text-step": c["muted"], "got-it-shortcut-bg": soft(c["accent"], 0.78),
        "got-it-contrast-button-bg": c["selection"],
    }
    # No lines anywhere (2026-12-16, the user): the islands' frames, the window's and the controls'
    # edges take the colour they stand on (the island's, the window's, the control's own fill), so
    # they draw nothing; the accent and status edges (focus, errors, warnings) stay
    for k in list(colors):
        if "border" in k and not k.startswith("accent-") and "error" not in k and "warning" not in k:
            bg = k.replace("-border-inline", "-bg").replace("-border", "-bg")
            colors[k] = colors.get(bg) or (c["bg3"] if k.startswith("control") else c["bg1"])
    r = p["radius"]
    return {
        "name": p["display_name"],
        "dark": dark,
        "author": p["author"],
        "parentTheme": "Islands Dark" if dark else "Islands Light",
        # by name: the scheme itself is registered in plugin.xml (bundledColorScheme); a path here is
        # not found by 2026.3 ("refers to unknown color scheme")
        "editorScheme": p["display_name"],
        "colors": {k: v.upper() if v.startswith("#") else v for k, v in colors.items()},
        # the islands' corners from the radius scale (Swing arcs are diameters)
        "icons": jetbrains_button_icons(p)[1],
        "ui": {
            "Island.arc": 2 * r["window"], "Island.arc.compact": 2 * r["control"],
            # a selected row in a list, tree or table as macOS's (and the rest of the desktop's): the
            # accent's selected tone with white on it while focused, grey with the text colour when
            # not. Islands draws it in selection-bg-active, which stays the quiet tint for what is
            # not a row (text, tabs, toolbars), as Qt's checked buttons
            **{"%s.%s" % (w, k): v for w in ("List", "Tree", "Table") for k, v in (
                ("selectionBackground", c["selection"].upper()), ("selectionForeground", c["on_accent"].upper()),
                ("selectionInactiveBackground", c["selection_inactive"].upper()),
                ("selectionInactiveForeground", c["fg"].upper()))},
            # one title bar colour, as Aurorae draws it: no per-project gradient in the corner
            **{"RecentProject.Color%d.MainToolbarGradientStart" % i: c["bg1"].upper() for i in range(1, 10)},
            # Islands Light fills "learning" balloons (the trial notice, onboarding tips) with the
            # brand colour while our got-it colours draw a quiet one: draw both alike, as Islands Dark does
            "Tooltip.Learning": {
                "background": "got-it-bg", "borderColor": "got-it-border",
                "foreground": "text-default", "Header.foreground": "text-default",
                "stepNumberForeground": "got-it-text-step", "secondaryActionForeground": "got-it-text-link",
                "linkForeground": "got-it-text-link", "linkUnderlineDefaultColor": "got-it-text-link",
                "linkUnderlineHoveredColor": "got-it-text-link", "spanBackground": "got-it-shortcut-bg",
                "spanForeground": "text-default", "codeBorderColor": "got-it-border",
                "iconFillColor": "got-it-bg", "iconBorderColor": "icon-over-accent",
            },
        },
    }


def build_jetbrains(p):
    out = os.path.join(BUILD, "jetbrains")
    if os.path.isdir(out):
        shutil.rmtree(out)
    files, providers = {}, []
    for v in VARIANTS:
        pv = load_palette(v)
        files["themes/%s.theme.json" % pv["name"]] = json.dumps(jetbrains_theme(pv), indent=2) + "\n"
        # a bundled scheme is an .icls named .xml, found by its path without the extension
        files["colorSchemes/%s.xml" % pv["name"]] = jetbrains_icls(pv)
        files.update(jetbrains_button_icons(pv)[0])
        providers.append('    <themeProvider id="%s" path="/themes/%s.theme.json" targetUi="islands"/>'
                         % (pv["name"], pv["name"]))
        providers.append('    <bundledColorScheme id="%s" path="colorSchemes/%s"/>' % (pv["display_name"], pv["name"]))
    files["META-INF/plugin.xml"] = """<idea-plugin>
  <id>%s</id>
  <name>%s</name>
  <version>%s</version>
  <vendor>%s</vendor>
  <description>The my-kde palette for JetBrains IDEs: My KDE Dark and My KDE Light, the same colours as the desktop, Kate and VS Code.</description>
  <idea-version since-build="253"/>
  <depends>com.intellij.modules.platform</depends>
  <extensions defaultExtensionNs="com.intellij">
%s
  </extensions>
</idea-plugin>
""" % (JETBRAINS_ID, p["family_name"], p["version"], p["author"], "\n".join(providers))
    for name, text in files.items():
        write(os.path.join(out, "plugin", name), text)
    # a fixed timestamp and order keep the archive byte-identical between builds
    with zipfile.ZipFile(os.path.join(out, "%s-theme.jar" % p["name"]), "w") as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, files[name].encode("utf-8"))
    shutil.copy(os.path.join(SRC, "jetbrains", "jetbrains.py"), os.path.join(out, "jetbrains.py"))
    copy_safe_write(out)


# --------------------------------------------------------------------------
# Third-party applications (src/apps): each gets only a theme in its own format, made here from the
# palette, and src/apps/apps.py selects it where the application is installed. One file per accent
# holds both variants, because these applications switch dark/light by themselves.

def _alpha_hex(c, a):
    """#rrggbb + an alpha as two hex digits (#rrggbbaa)."""
    return "%s%02x" % (c, round(a * 255))


def freelens_colors(p):
    """Freelens' theme tokens (its default theme lists them all). Chrome (top bar, sidebar, the
    hotbar of clusters) in the window and panel colours, content in the view colour, terminals and
    logs on the editor ground, like Dolphin, Konsole and VS Code.

    Freelens fills things with two accent tokens and writes on them with a few text tokens
    (measured 2026-12-15, contrast in every variant and accent):
    - primary: the status bar, a hovered sidebar row, links, tab lines; with the primary button and
      the active menu row (menuActiveBackground, buttonPrimaryBackground) it is the accent. The text
      on it (textColorOnPrimary, sidebarActiveColor) is the editor ground, 5.2:1 or more; the text
      colour would be 2.4-2.9:1. So the menu row is the accent, not the selection tint, which would
      put that dark text on a dark tint.
    - blue: check boxes, sliders, the selected tree row, the drawer's title. It is the control fill,
      as check boxes and switches are everywhere else: the catalog's tree writes plain white on it
      (4.7:1 dark, 5.3:1 light), the others the editor ground (about 4:1)."""
    c, st = p["colors"], p["state"]
    dark = p["variant"] == "dark"
    ed = c["editor"]
    none = _alpha_hex(c["border"], 0)
    return {
        "blue": c["control_fill"], "magenta": p["ansi"]["normal"][5], "golden": c["neutral"],
        "halfGray": _alpha_hex(c["faint"], 0.5), "primary": c["accent"],
        "textColorPrimary": c["fg_soft"], "textColorSecondary": c["muted"], "textColorTertiary": c["muted"],
        "textColorAccent": c["fg"], "textColorDimmed": c["faint"], "textColorOnPrimary": ed,
        # No lines anywhere (2026-12-16, the user), as VS Code and JetBrains: frames, rules and tab
        # lines are clear; kept, what marks a state (a hovered input's edge)
        "borderColor": none, "borderFaintColor": none,
        "mainBackground": c["bg2"], "secondaryBackground": c["bg1"], "contentColor": c["bg2"],
        "layoutBackground": c["bg1"], "layoutTabsBackground": c["bg1"], "layoutTabsActiveColor": c["fg"],
        "layoutTabsLineColor": none,
        "sidebarBackground": c["bg1"], "sidebarLogoBackground": c["bg1"], "sidebarActiveColor": ed,
        "sidebarSubmenuActiveColor": c["accent"], "sidebarItemHoverBackground": c["bg3"],
        "badgeBackgroundColor": c["neutral"],
        "buttonPrimaryBackground": c["accent"], "buttonDefaultBackground": c["bg3"],
        "buttonLightBackground": c["bg3"], "buttonAccentBackground": c["negative"],
        "buttonDisabledBackground": c["faint"],
        "tableBgcStripe": mix(c["bg2"], c["bg3"], 0.35), "tableBgcSelected": c["tint"],
        "tableHeaderBackground": c["bg2"], "tableHeaderColor": c["fg"], "tableSelectedRowColor": c["fg"],
        "helmStableRepo": c["accent"], "helmIncubatorRepo": c["neutral"],
        "helmDescriptionHr": none, "helmDescriptionBlockquoteColor": c["muted"],
        "helmDescriptionBlockquoteBorder": c["border_strong"], "helmDescriptionBlockquoteBackground": c["bg1"],
        "helmDescriptionHeaders": c["bg3"], "helmDescriptionH6": c["muted"], "helmDescriptionTdBorder": none,
        "helmDescriptionTrBackground": c["bg1"], "helmDescriptionCodeBackground": c["bg3"],
        "helmDescriptionPreBackground": ed, "helmDescriptionPreColor": c["fg_soft"],
        "colorSuccess": c["positive"], "colorOk": c["positive"], "colorInfo": c["accent"],
        "colorError": c["negative"], "colorSoftError": c["negative"], "colorWarning": c["neutral"],
        "colorVague": c["bg3"], "colorTerminated": c["faint"],
        "dockHeadBackground": c["bg1"], "dockInfoBackground": c["bg1"], "dockInfoBorderColor": none,
        "dockEditorBackground": ed, "dockEditorTag": c["muted"], "dockEditorKeyword": c["fg"],
        "dockEditorComment": c["muted"], "dockEditorActiveLineBackground": c["bg1"],
        "dockBadgeBackground": c["bg3"], "dockTabBorderColor": none, "dockTabActiveBackground": c["bg2"],
        "logsBackground": ed, "logsForeground": c["fg"], "logRowHoverBackground": c["bg3"],
        "dialogTextColor": c["fg_soft"], "dialogBackground": c["bg1"], "dialogHeaderBackground": c["bg0"],
        "dialogFooterBackground": c["bg1"],
        "drawerTogglerBackground": c["bg3"], "drawerTitleText": ed, "drawerSubtitleBackground": c["bg1"],
        "drawerItemNameColor": c["muted"], "drawerItemValueColor": c["fg_soft"],
        "clusterMenuBackground": c["bg0"], "clusterMenuBorderColor": c["bg0"],
        "clusterMenuCellBackground": c["bg3"], "clusterMenuCellOutline": _alpha_hex(c["fg"], 0.4),
        "clusterSettingsBackground": c["bg2"], "addClusterIconColor": c["bg0"],
        "boxShadow": "#0000003a" if dark else "#0000001f",
        "iconActiveColor": c["fg"], "iconActiveBackground": _alpha_hex(c["fg"], st["hover"]),
        "filterAreaBackground": c["bg1"], "chartLiveBarBackground": _alpha_hex(c["fg"], 0.08),
        "chartStripesColor": _alpha_hex(c["fg"], 0.03), "chartCapacityColor": c["border_strong"],
        "pieChartDefaultColor": c["bg3"],
        "inputOptionHoverColor": c["fg"], "inputControlBackground": c["bg2"], "inputControlBorder": none,
        "inputControlHoverBorder": c["border_strong"], "lineProgressBackground": c["bg3"],
        "radioActiveBackground": c["bg3"], "menuActiveBackground": c["accent"],
        "menuSelectedOptionBgc": c["bg3"], "canvasBackground": ed, "scrollBarColor": c["border_strong"],
        "settingsBackground": c["bg2"], "settingsColor": c["fg_soft"], "navSelectedBackground": c["bg3"],
        # tooltips in the raised tone, as every popup of the theme
        "navHoverColor": c["fg"], "hrColor": none, "tooltipBackground": c["raised"],
    }


def freelens_variant(p):
    c, a, b = p["colors"], p["ansi"]["normal"], p["ansi"]["bright"]
    ed = c["editor"]
    names = ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white")
    term = {"background": ed, "foreground": c["fg"], "cursor": c["accent"], "cursorAccent": ed,
            "selectionBackground": c["text_selection"], "selectionInactiveBackground": c["selection_inactive"]}
    for i, n in enumerate(names):
        term[n] = a[i]
        term["bright" + n[0].upper() + n[1:]] = b[i]
    editor_colors = {
        "editor.background": ed, "editor.foreground": c["fg"], "editor.selectionBackground": c["text_selection"],
        "editor.inactiveSelectionBackground": c["selection_inactive"],
        "editor.lineHighlightBackground": c["bg1"], "editor.lineHighlightBorder": c["bg1"],
        "editorCursor.foreground": c["accent"], "editorWhitespace.foreground": c["border"],
        "editorLineNumber.foreground": c["faint"], "editorLineNumber.activeForeground": c["fg_soft"],
        "editorIndentGuide.background": c["border"], "editorGutter.background": ed,
    }
    # Monaco's token names (YAML keys are "type"), with build_kate's choices
    tokens = {"": {"background": ed, "foreground": c["fg"]}, "comment": c["muted"], "string": a[2],
              "number": a[3], "keyword": a[5], "type": a[4], "tag": a[5], "attribute.name": a[4],
              "attribute.value": a[2], "delimiter": c["fg_soft"], "operators": c["fg_soft"],
              "invalid": c["negative"]}
    return {"colors": freelens_colors(p), "terminalColors": term,
            "editor": {"base": "vs-dark" if p["variant"] == "dark" else "vs", "inherit": True,
                       "colors": editor_colors, "tokens": tokens}}


def _yaml(value, indent):
    """The small YAML subset a Freelens theme needs: nested mappings of strings and booleans."""
    pad = "  " * indent
    lines = []
    for k, v in value.items():
        key = json.dumps(k) if (not k or not all(ch.isalnum() or ch in "._-" for ch in k)) else k
        if isinstance(v, dict):
            lines.append("%s%s:" % (pad, key) if v else "%s%s: {}" % (pad, key))
            lines += _yaml(v, indent + 1)
        elif isinstance(v, bool):
            lines.append("%s%s: %s" % (pad, key, "true" if v else "false"))
        else:
            lines.append("%s%s: %s" % (pad, key, json.dumps(v)))
    return lines


def freelens_theme(pd, pl):
    doc = {
        "apiVersion": "freelens.app/v1", "kind": "Theme",
        "metadata": {"name": "my-kde"},
        "spec": {"displayName": pd["family_name"],
                 "description": "The desktop's colours, dark and light, accent %s" % pd["accent_label"],
                 "author": pd["author"],
                 "dark": freelens_variant(pd), "light": freelens_variant(pl)},
    }
    head = ("# Generated by my-kde (tools/build.py) from palette/my-kde.json; do not edit.\n"
            "# The accent: %s. Installed by ./install.sh apps; Freelens reloads it when it changes.\n" % pd["accent_label"])
    return head + "\n".join(_yaml(doc, 0)) + "\n"


# Fluent UI 9's colour tokens, which Microsoft Teams draws with. Every neutral and brand token is
# set, so Teams' own light or dark choice cannot leave a surface of the other kind under our text.
def teams_tokens(p):
    c, st = p["colors"], p["state"]
    fg = rgb(c["fg"])
    lift = lambda a: "rgba(%d, %d, %d, %s)" % (fg + (a,))
    hover, press = lift(st["hover"]), lift(st["press"])
    none = lift(0)
    on = c["editor"]
    t = {}
    for n, v in (("1", c["fg"]), ("2", c["fg_soft"]), ("3", c["muted"])):
        t["colorNeutralForeground" + n] = v
        for s in ("Hover", "Pressed", "Selected"):
            t["colorNeutralForeground%s%s" % (n, s)] = c["fg"] if n != "3" else c["fg_soft"]
    for n in ("2", "3"):
        for s in ("Hover", "Pressed", "Selected"):
            t["colorNeutralForeground%sBrand%s" % (n, s)] = c["accent"]
    t.update({
        "colorNeutralForeground1Static": c["fg"], "colorNeutralForeground4": c["faint"],
        "colorNeutralForegroundDisabled": c["faint"], "colorNeutralForegroundOnBrand": on,
        "colorNeutralForegroundInvertedLink": c["accent"],
        "colorBrandForegroundLink": c["accent"], "colorBrandForegroundLinkHover": c["accent_soft"],
        "colorBrandForegroundLinkPressed": c["accent_soft"], "colorBrandForegroundLinkSelected": c["accent"],
        "colorNeutralForeground2Link": c["fg_soft"], "colorNeutralForeground2LinkHover": c["fg"],
        "colorNeutralForeground2LinkPressed": c["fg"], "colorNeutralForeground2LinkSelected": c["fg"],
        "colorCompoundBrandForeground1": c["accent"], "colorCompoundBrandForeground1Hover": c["accent_soft"],
        "colorCompoundBrandForeground1Pressed": c["accent_soft"],
        "colorBrandForeground1": c["accent"], "colorBrandForeground2": c["accent_soft"],
        "colorBrandForeground2Hover": c["accent_soft"], "colorBrandForeground2Pressed": c["accent_soft"],
        "colorBrandForegroundOnLight": c["accent"], "colorBrandForegroundOnLightHover": c["accent_soft"],
        "colorBrandForegroundOnLightPressed": c["accent_soft"], "colorBrandForegroundOnLightSelected": c["accent"],
        "colorBrandForegroundInverted": c["accent"],
        "colorNeutralBackground1": c["bg2"], "colorNeutralBackground1Hover": c["bg3"],
        "colorNeutralBackground1Pressed": c["bg3"], "colorNeutralBackground1Selected": c["bg3"],
        "colorNeutralBackground2": c["bg1"], "colorNeutralBackground2Hover": c["bg3"],
        "colorNeutralBackground2Pressed": c["bg3"], "colorNeutralBackground2Selected": c["bg3"],
        "colorNeutralBackground3": c["bg1"], "colorNeutralBackground3Hover": c["bg3"],
        "colorNeutralBackground3Pressed": c["bg3"], "colorNeutralBackground3Selected": c["bg3"],
        "colorNeutralBackground4": c["bg0"], "colorNeutralBackground4Hover": c["bg3"],
        "colorNeutralBackground4Pressed": c["bg3"], "colorNeutralBackground4Selected": c["bg3"],
        "colorNeutralBackground5": c["bg0"], "colorNeutralBackground5Hover": c["bg3"],
        "colorNeutralBackground5Pressed": c["bg3"], "colorNeutralBackground5Selected": c["bg3"],
        "colorNeutralBackground6": c["bg1"], "colorNeutralBackgroundStatic": c["bg1"],
        "colorNeutralBackgroundAlpha": c["bg2"], "colorNeutralBackgroundAlpha2": c["bg1"],
        "colorSubtleBackground": "transparent", "colorSubtleBackgroundHover": hover,
        "colorSubtleBackgroundPressed": press, "colorSubtleBackgroundSelected": press,
        "colorSubtleBackgroundLightAlphaHover": hover, "colorSubtleBackgroundLightAlphaPressed": press,
        "colorSubtleBackgroundLightAlphaSelected": press,
        "colorTransparentBackgroundHover": hover, "colorTransparentBackgroundPressed": press,
        "colorTransparentBackgroundSelected": press,
        "colorNeutralStencil1": c["bg3"], "colorNeutralStencil2": c["bg1"],
        "colorBrandBackground": c["tint"], "colorBrandBackgroundHover": mix(c["tint"], c["accent"], 0.2),
        "colorBrandBackgroundPressed": mix(c["tint"], c["accent"], 0.3),
        "colorBrandBackgroundSelected": c["tint"], "colorBrandBackgroundStatic": c["tint"],
        "colorCompoundBrandBackground": c["accent"], "colorCompoundBrandBackgroundHover": c["accent_soft"],
        "colorCompoundBrandBackgroundPressed": c["accent_soft"],
        "colorBrandBackground2": c["tint"], "colorBrandBackground2Hover": mix(c["tint"], c["accent"], 0.15),
        "colorBrandBackground2Pressed": mix(c["tint"], c["accent"], 0.25),
        "colorBrandBackground3Static": c["tint"], "colorBrandBackground4Static": c["tint"],
        "colorBrandBackgroundInverted": c["bg2"],
        # No lines anywhere (2026-12-16, the user): resting frames and dividers clear; a hovered,
        # pressed or selected control's edge and the inputs' accessible stroke mark a state, kept
        "colorNeutralStroke1": none, "colorNeutralStroke1Hover": c["border_strong"],
        "colorNeutralStroke1Pressed": c["border_strong"], "colorNeutralStroke1Selected": c["border_strong"],
        "colorNeutralStroke2": none, "colorNeutralStroke3": none,
        "colorNeutralStrokeSubtle": none, "colorNeutralStrokeAccessible": c["border_strong"],
        "colorNeutralStrokeAccessibleHover": c["muted"], "colorNeutralStrokeAccessiblePressed": c["muted"],
        "colorNeutralStrokeAccessibleSelected": c["accent"],
        "colorBrandStroke1": c["accent"], "colorBrandStroke2": c["tint"],
        "colorBrandStroke2Hover": c["accent"], "colorBrandStroke2Pressed": c["accent"],
        "colorCompoundBrandStroke": c["accent"], "colorCompoundBrandStrokeHover": c["accent_soft"],
        "colorCompoundBrandStrokePressed": c["accent_soft"],
        "colorStrokeFocus2": _alpha_hex(c["accent"], st["focus"]),
        "colorStatusSuccessForeground1": c["positive"], "colorStatusWarningForeground1": c["neutral"],
        "colorStatusDangerForeground1": c["negative"],
    })
    return t


def teams_css(pd, pl):
    fonts = '"%s", system-ui, sans-serif' % pd["fonts"]["ui"]

    def block(p):
        body = "".join("  --%s: %s !important;\n" % (k, v) for k, v in sorted(teams_tokens(p).items()))
        return (":root, body, .fui-FluentProvider {\n%s  --fontFamilyBase: %s !important;\n}\n"
                "body { background: %s !important; }\n" % (body, fonts, p["colors"]["bg1"]))
    return ("/* my-kde for Teams for Linux: Fluent UI 9 colour tokens from palette/my-kde.json (accent: %s).\n"
            "   Generated by tools/build.py; installed by ./install.sh apps. Both variants are here: Teams\n"
            "   follows Plasma's dark/light (appearance.followSystemTheme) and so does this. */\n"
            "@media (prefers-color-scheme: dark) {\n%s}\n@media (prefers-color-scheme: light) {\n%s}\n"
            % (pd["accent_label"], block(pd), block(pl)))


def firefox_css(p):
    """Firefox's window buttons as every other title bar's (2026-12-21, the user: the browsers keep
    their own bars, the buttons are ours). Firefox draws them itself, round, with GTK's
    window-*-symbolic icons, and on Breeze with no resting fill and an inverted hover; only the
    size, the spacing, the fills and the glyphs change, after Aurorae's numbers. User sheets lose
    to Firefox's own rules unless !important.

    The fills mix Firefox's own text colour, so they suit both variants and any Firefox theme. The
    glyphs are KWin's own, Yaru's from glyphs.json, as SVG in the sheet: Firefox drew Ion's GTK
    icons about twice their size on the 16 px grid, heavy beside every other title bar (seen on
    2026-12-21, Firefox 162). A data: image takes no context colour in Firefox (only its own
    chrome:// images do), so each glyph comes in the palette's colours as Aurorae's: the text
    colour, muted in a window without focus unless pointed at, by Firefox's dark or light scheme."""
    from urllib.parse import quote
    st = p["state"]
    edge = DECO["edge"]
    mix = lambda a: "color-mix(in srgb, currentColor %g%%, transparent) !important" % round(a * 100, 2)

    def glyph(kind, ink):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">%s</svg>'
               % "".join('<path d="%s" fill="%s"%s%s/>' % (
                   q["d"], ink, ' fill-opacity="%g"' % q["opacity"] if "opacity" in q else "",
                   ' fill-rule="%s"' % q["rule"] if "rule" in q else "") for q in YARU_GLYPHS[kind]["paths"]))
        return 'url("data:image/svg+xml,%s") !important' % quote(svg, safe="/:=, ")

    css = ["""/* Firefox's window buttons as the rest of the desktop's: generated from the palette (state.title_button,
   state.hover, state.press, the text colours) and the window decoration's sizes; do not edit between the markers */
.titlebar-buttonbox {
  --titlebar-button-size: %dpx !important;
  --titlebar-button-spacing: %gpx !important;
  --titlebar-button-end-spacing: %dpx !important;
}
.titlebar-button > .toolbarbutton-icon {
  background-color: %s;
  background-size: 16px !important;
  transition: none !important;
}
.titlebar-button:hover > .toolbarbutton-icon,
.titlebar-button:hover > .toolbarbutton-icon:-moz-window-inactive {
  color: inherit !important;
  background-color: %s;
}
.titlebar-button:hover:active > .toolbarbutton-icon {
  background-color: %s;
}
""" % (DECO["button_w"], DECO["button_gap"] / 2, edge,
       mix(st["title_button"]), mix(st["title_button"] + st["hover"]), mix(st["title_button"] + st["press"]))]
    classes = (("min", "minimize"), ("max", "maximize"), ("restore", "restore"), ("close", "close"))
    for variant in ("dark", "light"):
        c = load_palette(variant)["colors"]
        rules = []
        for cls, kind in classes:
            rules.append(".titlebar-%s > .toolbarbutton-icon {\n  background-image: %s;\n}" % (cls, glyph(kind, c["fg"])))
            rules.append(".titlebar-%s:not(:hover) > .toolbarbutton-icon:-moz-window-inactive {\n  background-image: %s;\n}"
                         % (cls, glyph(kind, c["muted"])))
        body = "\n".join(rules)
        if variant == "light":
            body = "@media (prefers-color-scheme: light) {\n%s\n}" % body
        css.append(body + "\n")
    return "".join(css)


def build_apps(p):
    out = os.path.join(BUILD, "apps")
    if os.path.isdir(out):
        shutil.rmtree(out)
    a = p["accents"]
    for accent in [a["default"]] + [x for x in a["colors"] if x != a["default"]]:
        sfx = "" if accent == a["default"] else "-" + accent
        pd, pl = load_palette("dark" + sfx), load_palette("light" + sfx)
        write(os.path.join(out, "freelens", pd["name"] + ".yaml"), freelens_theme(pd, pl))
        write(os.path.join(out, "teams", pd["name"] + ".css"), teams_css(pd, pl))
    write(os.path.join(out, "teams", "theme.json"), json.dumps({
        "id": "my-kde", "name": p["family_name"], "css": "theme.css", "author": p["author"],
        "version": p["version"],
        "description": "The my-kde palette: the desktop's colours and font, dark and light, following Plasma."},
        indent=2) + "\n")
    write(os.path.join(out, "firefox", "userChrome.css"), firefox_css(p))
    shutil.copyfile(os.path.join(SRC, "apps", "apps.py"), os.path.join(out, "apps.py"))
    copy_safe_write(out)


def build_gtk(p):
    """GTK apps (src/gtk): a layer over Breeze GTK in our corners, hover, focus and tabs, one file per
    variant. install.sh (and the follower on a switch) puts the active one into the user's
    gtk-3.0 and gtk-4.0 gtk.css between markers, after KDE's own colors.css import."""
    out = os.path.join(BUILD, "gtk")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(SRC, "gtk", "gtk.css"), encoding="utf-8") as f:
        write(os.path.join(out, p["name"] + ".css"), _subst(f.read(), p))
    shutil.copyfile(os.path.join(SRC, "gtk", "gtk.py"), os.path.join(out, "gtk.py"))
    copy_safe_write(out)


def copy_safe_write(out):
    """src/common/safe_write.py next to a helper that imports it (its atomic writes)."""
    shutil.copyfile(os.path.join(SRC, "common", "safe_write.py"), os.path.join(out, "safe_write.py"))


def build_follow(p):
    """The follower (src/follow): a script and two systemd user units that make Konsole, Kate,
    VS Code and the rest follow when the global theme is switched outside install.sh. It reads
    VS Code's settings with the same vscode.py install.sh uses."""
    out = os.path.join(BUILD, "follow")
    _subst_tree(os.path.join(SRC, "follow"), out, p)
    shutil.copyfile(os.path.join(SRC, "vscode", "vscode.py"), os.path.join(out, "vscode.py"))
    # our accents, for accent.py: which of them KDE's accent picker means
    write(os.path.join(out, "accents.json"), json.dumps(p["accents"]["colors"], sort_keys=True) + "\n")


# ---------------------------------------------------------------- cursors
# macOS's pointer (2026-12-21, the user: "use the closest one from the KDE store"): ful1e5's
# "macOS" cursors, the KDE Store's macOS cursor theme, kept in src/cursors/ unchanged (SOURCE.md).
# Built under our own name, so it never collides with a copy the user took from the store, and
# installed to ~/.icons: Plasma 6.8's cursor settings look only there and in the system folders.
CURSOR_ARCHIVE = "apple_cursor-2.0.1-macOS.tar.xz"
CURSOR_SHA256 = "9c6e5e13b068ce51a9e90a9abd6ce232ec7d25d4ceb05aa8ac76efbb99c76762"
CURSOR_THEME = "my-kde-macos"


def build_cursors(p):
    src = os.path.join(SRC, "cursors", CURSOR_ARCHIVE)
    data = open(src, "rb").read()
    if hashlib.sha256(data).hexdigest() != CURSOR_SHA256:
        raise SystemExit("build: src/cursors/%s is not the release SOURCE.md names (sha256)" % CURSOR_ARCHIVE)
    out = os.path.join(BUILD, "cursors", CURSOR_THEME)
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "cursors"))
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:xz") as tar:
        for m in tar.getmembers():
            parts = m.name.split("/")
            if parts[0] == ".":
                parts = parts[1:]
            if parts == ["LICENSE"] and m.isfile():
                write_bytes(os.path.join(out, "LICENSE"), tar.extractfile(m).read())
                continue
            if len(parts) != 3 or parts[0] != "macOS" or parts[1] != "cursors":
                continue
            dst = os.path.join(out, "cursors", parts[2])
            if m.issym():
                # every link names a sibling in the same folder (checked here, not trusted)
                if "/" in m.linkname or m.linkname in ("", ".", ".."):
                    raise SystemExit("build: %s: a cursor link leaves its folder (%s)" % (CURSOR_ARCHIVE, m.linkname))
                os.symlink(m.linkname, dst)
            elif m.isfile():
                write_bytes(dst, tar.extractfile(m).read())
    if not os.path.isfile(os.path.join(out, "cursors", "left_ptr")):
        raise SystemExit("build: %s holds no macOS/cursors/left_ptr" % CURSOR_ARCHIVE)
    # our own index (the release's cursor.theme only points a theme at itself, so it is left out)
    comment = "macOS cursors by ful1e5 (apple_cursor 2.0.1, GPL-3.0), as My KDE installs them"
    write(os.path.join(out, "index.theme"), ini([("Icon Theme", [("Name", "macOS"), ("Comment", comment),
                                                                ("Inherits", "breeze_cursors")])]))


COMPONENTS = {
    "aurorae": build_aurorae,
    "union": build_union,
    "colors": build_colors,
    "konsole": build_konsole,
    "kate": build_kate,
    "plasma": build_plasma_style,
    "wallpaper": build_wallpaper,
    "icons": build_icons,
    "cursors": build_cursors,
    "plasmoids": build_plasmoids,
    "switcher": build_switcher,
    "dolphin": build_dolphin,
    "lookandfeel": build_lookandfeel,
    "fonts": build_fonts,
    "vscode": build_vscode,
    "jetbrains": build_jetbrains,
    "gtk": build_gtk,
    "follow": build_follow,
    "apps": build_apps,
}

# built once per palette variant (my-kde, my-kde-light); the rest is shared and reads its colours
# from the active colour scheme at run time
PER_VARIANT = {"aurorae", "union", "colors", "konsole", "kate", "plasma", "icons", "lookandfeel", "gtk"}


def main(argv):
    if "--list" in argv:
        print("\n".join(COMPONENTS))
        return 0
    wanted = [a for a in argv if not a.startswith("-")] or list(COMPONENTS)
    unknown = [w for w in wanted if w not in COMPONENTS]
    if unknown:
        print("build: unknown component(s): %s (see --list)" % ", ".join(unknown), file=sys.stderr)
        return 2
    palettes = {v: load_palette(v) for v in VARIANTS}
    # A whole build starts from an empty build/, so nothing a removed component or accent left there
    # survives: install.sh installs what build/ holds (the dock's widgets came back from a stale
    # build/plasmoids after the dock was removed, 2026-12-21). One component rebuilds its own parts.
    if wanted == list(COMPONENTS) and os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    # install.sh selects Kate's and VS Code's theme by its shown name, not by the package id
    write(os.path.join(BUILD, "names.tsv"), "".join("%s\t%s\n" % (pv["name"], pv["display_name"])
                                                    for pv in palettes.values()))
    for w in wanted:
        for v in (VARIANTS if w in PER_VARIANT else ("dark",)):
            COMPONENTS[w](palettes[v])
        print("build: %-12s ok" % w)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
