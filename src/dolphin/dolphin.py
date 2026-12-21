#!/usr/bin/env python3
"""Dolphin as a developer's commander: the parts that are not single config keys.

    dolphin.py apply   STATE_DIR   save what it changes (once) to STATE_DIR/dolphin, then change it
    dolphin.py restore STATE_DIR   put the saved values back
    dolphin.py launch  QSS         start Dolphin with the style sheet QSS: its menu entry and its D-Bus
                                   service; prints "own<TAB>path", "write<TAB>path", "warn<TAB>text"

What it changes:
  - keyboard shortcuts, Midnight/Total Commander style, through Dolphin's own ui.rc override
    (~/.local/share/kxmlgui5/dolphin/dolphinui.rc, ActionProperties). A file the user already has is
    edited in place, so their toolbar customisations stay.
  - the toolbar is a commander's button bar and the path sits on top of each pane (see LAYOUT).
    Before 2026-12-14: the view button (icons / compact / details, zoom, sort) left the toolbar. It is a split button
    with an arrow (its icon part switches the mode, only the arrow opens the menu), and the hamburger
    menu takes in every action the toolbar does not show: the view choices then open from there with
    one click, no arrow (the user's pick, 2026-12-11). Only in Dolphin's own full copy of the file, which it writes on its first start
    after the shortcuts are merged: on a fresh system the install starts Dolphin once off screen for it.
  - up goes after forward, into the empty space left of the path (the path stays aligned with the file
    view, so that space is otherwise bare; the user's pick, 2026-12-11). Home went with it at first and
    was dropped once the places panel closed: the path's own places button already starts with home.
  - the places panel is a sidebar like GNOME's Files (2026-12-21, the user): Home, Desktop, the
    folders and the trash, Network, one Recent (recent files; Recent Locations is hidden) and the
    disks, every place in a one-colour glyph (Ion's -symbolic names, PLACE_ICONS). In
    ~/.local/share/user-places.xbel, shared with the file dialogs. The sections are shown once, so a
    section the user hides later stays hidden; the glyphs are set on every run, for the places that
    still carry KDE's coloured icon. From 2026-12-12 to 2026-12-21 Network and Recent were hidden.

  - the places panel is open, as Dolphin has it. From 2026-12-12 to 2026-12-21 an install closed it
    once (the user's pick then); where it did, it is opened again, once. It edits Dolphin's saved
    window state (~/.local/state/dolphinstaterc), which Dolphin rewrites on quit: with Dolphin
    running this step waits for the next run. Where Dolphin never ran, it is started once off screen
    first so that file (and the full ui.rc the toolbar change needs) exists, and a new user's first
    Dolphin is already ours.

  - every folder's view (details, folders first, dot files, the four columns): Dolphin's global view
    properties. Dolphin 24.05+ keeps them in an extended attribute of
    ~/.local/share/dolphin/view_properties/global (user.kde.fm.viewproperties#1) and moves an old
    .directory file there, deleting the file; a .directory written next to it is then ignored. This
    edits the attribute, or the .directory file where the file system has no extended attributes.
    The value it replaces is saved once and put back on restore.

  - (launch) Dolphin starts with our style sheet, which insets the places sidebar as GNOME's Files
    (2026-12-21, the user, option B; KIO draws the rows at compiled offsets, so only the view's own
    margins can move: a workaround, the permanent fix belongs in KIO). Two ways start it: the menu
    entry (KRunner, Overview, "open folder" in other apps), copied from the package's with
    -stylesheet on its Exec lines and marked; and the D-Bus file manager service (a browser's "show
    in folder"), through a drop-in for its systemd unit, plasma-dolphin.service. Dolphin started by
    name in a terminal does not get it. An entry of the user's own is left alone.

The other side panels stay as Dolphin has them: the folder tree on Shift+F7 and the terminal on F4, both
closed until asked for (the user tried the tree and dropped it twice, 2026-12-11 and 2026-12-12).

Standard library only. Dolphin must be restarted to see the changes.
"""
import base64
import configparser
import errno
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

# atomic writes (src/common/safe_write.py: copied next to this file by build.py)
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "common")]
from safe_write import write_text  # noqa: E402

HOME = os.path.expanduser("~")
DATA = os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local/share")
UI_RC = os.path.join(DATA, "kxmlgui5/dolphin/dolphinui.rc")
PLACES = os.path.join(DATA, "user-places.xbel")
CONF = os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config")
ENTRY = "org.kde.dolphin.desktop"
ENTRY_MARK = "X-MyKDE-StyleSheet=places"
DROPIN = os.path.join(CONF, "systemd/user/plasma-dolphin.service.d/my-kde.conf")
STATE_RC = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.join(HOME, ".local/state"),
                        "dolphinstaterc")

# Commander keys. Dolphin's own uses of these keys move: reload stays on Ctrl+R, the location bar on
# Ctrl+L, the folder panel goes to Shift+F7. F2 rename, F3 split, F4 terminal and F9 places are
# Dolphin's defaults already.
SHORTCUTS = {
    "copy_to_inactive_split_view": "F5; Shift+F5",
    "move_to_inactive_split_view": "F6; Shift+F6",
    "create_dir": "F7; F10",
    "movetotrash": "F8; Del",
    "focus_inactive_split_view": "Tab",
    "view_redisplay": "Ctrl+R",
    "replace_location": "Ctrl+L",
    "editable_location": "",
    "show_folders_panel": "Shift+F7",
}

# Toolbar actions whose icon is a full-colour app icon: the toolbar draws monochrome glyphs. Opening a
# terminal is Konsole in a window of its own (the user, 2026-12-14), and that action's icon is
# Konsole's app icon.
ICONS = {
    "open_terminal_here": "utilities-terminal-symbolic",
}

# the sections shown once: Network and Recent (before 2026-12-21 hidden; an older backup names the same)
SHOWN_GROUPS = ("Remote", "RecentlySaved")
# one Recent, as GNOME's: recent files stay, recent locations go
HIDDEN_PLACE = "recentlyused:/locations"
# KDE's coloured place icons that get Ion's glyph of the same name with -symbolic (src/ion/sym_places.py;
# tools/check.py checks Ion draws each). A plain set, so restoring is exact: strip the suffix again. KIO
# adds -full to the trash's name when it holds something: user-trash-symbolic-full, which Ion draws.
PLACE_ICONS = frozenset((
    "user-home", "user-desktop", "folder-documents", "folder-download", "folder-downloads",
    "folder-music", "folder-pictures", "folder-images", "folder-videos", "folder-video", "user-trash",
    "folder-network", "document-open-recent", "folder-open-recent", "folder",
))

def _ui_values():
    """name -> shortcut attribute (None when absent) for our actions, as the file is now."""
    if not os.path.exists(UI_RC):
        return None
    vals = {n: None for n in SHORTCUTS}
    for p in ET.parse(UI_RC).getroot().findall("ActionProperties"):
        if p.get("scheme", "Default") == "Default":
            for a in p.findall("Action"):
                if a.get("name") in vals:
                    vals[a.get("name")] = a.get("shortcut")
    return vals


def _places_values():
    if not os.path.exists(PLACES):
        return None
    text = open(PLACES, encoding="utf-8", newline="").read()
    vals = {}
    for g in SHOWN_GROUPS:
        m = re.search(r"<GroupState-%s-IsHidden>([^<]*)</" % g, text)
        vals[g] = m.group(1) if m else None
    return vals


def _place_hidden(text):
    """the hidden flag of HIDDEN_PLACE's bookmark: (match of the bookmark, its IsHidden value or None)"""
    m = re.search(r'<bookmark href="%s">.*?</bookmark>' % re.escape(HIDDEN_PLACE), text, re.S)
    if not m:
        return None, None
    h = re.search(r"<IsHidden>([^<]*)</IsHidden>", m.group(0))
    return m, (h.group(1) if h else None)


def _set_place_hidden(text, value):
    """HIDDEN_PLACE's IsHidden set to value ("true"/"false"), or removed when value is None"""
    m, cur = _place_hidden(text)
    if not m:
        return text
    bk = m.group(0)
    if cur is not None:
        bk = (re.sub(r"\s*<IsHidden>[^<]*</IsHidden>", "", bk) if value is None
              else re.sub(r"<IsHidden>[^<]*</IsHidden>", "<IsHidden>%s</IsHidden>" % value, bk))
    elif value is not None:
        kde = re.search(r'(<metadata owner="http://www.kde.org">)(\s*)', bk)
        if not kde:
            return text
        bk = bk[:kde.end()] + "<IsHidden>%s</IsHidden>%s" % (value, kde.group(2)) + bk[kde.end():]
    return text[:m.start()] + bk + text[m.end():]


def backup(state):
    """Save, once and before the first change, only what we change: the shortcut of each action we
    set and the hidden flag of each places section. Everything else the user does
    later (toolbar edits, new places) survives an uninstall."""
    d = os.path.join(state, "dolphin")
    if os.path.isdir(d):
        return
    os.makedirs(d)
    with open(os.path.join(d, "values.json"), "w") as f:
        text = open(PLACES, encoding="utf-8", newline="").read() if os.path.exists(PLACES) else ""
        json.dump({"ui": _ui_values(), "places": _places_values(), "recent_locations": _place_hidden(text)[1]}, f)


def restore(state):
    d = os.path.join(state, "dolphin")
    if not os.path.isdir(d):
        return
    vals = json.load(open(os.path.join(d, "values.json")))
    if os.path.exists(os.path.join(d, "toolbar.xml")):
        _toolbar_saved_back(state)
    elif any(os.path.exists(os.path.join(d, f)) for f in ("toolbar-moved", "toolbar-added")):
        _toolbar_back(state)
    if os.path.exists(os.path.join(d, "places-closed")):
        _dock("placesDock", True)
    _sidebar_width_back(state)
    _viewprops_back(state)
    if os.path.exists(UI_RC):
        if vals["ui"] is None:
            # the file was ours from the start: drop our actions, keep whatever Dolphin added
            vals["ui"] = {n: None for n in SHORTCUTS}
        tree = ET.parse(UI_RC)
        for p in tree.getroot().findall("ActionProperties"):
            for a in list(p.findall("Action")):
                n = a.get("name")
                if n in ICONS and a.get("icon") == ICONS[n]:
                    a.attrib.pop("icon")
                    if len(a.attrib) == 1:
                        p.remove(a)
                        continue
                if n not in vals["ui"]:
                    continue
                if vals["ui"][n] is None:
                    a.attrib.pop("shortcut", None)
                    if len(a.attrib) == 1:
                        p.remove(a)
                else:
                    a.set("shortcut", vals["ui"][n])
        gui = tree.getroot()
        if all(c.tag == "ActionProperties" and len(c) == 0 for c in gui):
            os.remove(UI_RC)  # only our empty shell is left: Dolphin never wrote into it
        else:
            _write_ui(tree)
    if os.path.exists(PLACES):
        text = open(PLACES, encoding="utf-8", newline="").read()
        # the glyphs back to KDE's icons, the Recent Locations place as it was (a backup older than
        # 2026-12-21 has no value for it: it was KDE's default then, shown)
        text = re.sub(r'(<bookmark:icon name=")([^"]+)-symbolic(")',
                      lambda m: m.group(1) + m.group(2) + m.group(3) if m.group(2) in PLACE_ICONS else m.group(0), text)
        if os.path.exists(os.path.join(d, "places-sidebar")):
            text = _set_place_hidden(text, vals.get("recent_locations"))
        for g, v in (vals["places"] or {}).items():
            tag = "GroupState-%s-IsHidden" % g
            if v is None:
                text = re.sub(r"\s*<%s>[^<]*</%s>" % (tag, tag), "", text)
            else:
                text = re.sub(r"<%s>[^<]*</%s>" % (tag, tag), "<%s>%s</%s>" % (tag, v, tag), text)
        write_text(PLACES, text, newline="")
    shutil.rmtree(d)


def _write_ui(tree):
    os.makedirs(os.path.dirname(UI_RC), exist_ok=True)
    ET.indent(tree, " ")
    write_text(UI_RC, '<?xml version="1.0"?>\n<!DOCTYPE gui SYSTEM "kpartgui.dtd">\n'
               + ET.tostring(tree.getroot(), encoding="unicode") + "\n")


def shortcuts():
    if os.path.exists(UI_RC):
        tree = ET.parse(UI_RC)
        gui = tree.getroot()
    else:
        # A lower version than Dolphin's own: KXMLGUI keeps Dolphin's menus and toolbar and merges in
        # only these action properties (it then rewrites the file as a full copy).
        gui = ET.Element("gui", {"name": "dolphin", "version": "1"})
        tree = ET.ElementTree(gui)
    props = None
    for p in gui.findall("ActionProperties"):
        if p.get("scheme", "Default") == "Default":
            props = p
    if props is None:
        props = ET.SubElement(gui, "ActionProperties", {"scheme": "Default"})
    have = {a.get("name"): a for a in props.findall("Action")}
    changed = False
    for name, keys in SHORTCUTS.items():
        a = have.get(name)
        if a is None:
            a = ET.SubElement(props, "Action", {"name": name})
        if a.get("shortcut") != keys:
            a.set("shortcut", keys)
            changed = True
    for name, icon in ICONS.items():
        a = have.get(name)
        if a is None:
            a = have[name] = ET.SubElement(props, "Action", {"name": name})
        if a.get("icon") != icon:
            a.set("icon", icon)
            changed = True
    if changed:
        _write_ui(tree)
    return changed


def _toolbar(tree):
    for tb in tree.getroot().findall("ToolBar"):
        if tb.get("name") == "mainToolBar":
            return tb
    return None


VIEW_DIR = os.path.join(DATA, "dolphin/view_properties/global")
VIEW_ATTR = "user.kde.fm.viewproperties#1"
VIEW_FILE = os.path.join(VIEW_DIR, ".directory")
VIEWPROPS = {
    ("Dolphin", "ViewMode"): "1",
    ("Dolphin", "ZoomLevel"): "0",
    ("Dolphin", "SortFoldersFirst"): "true",
    ("Dolphin", "VisibleRoles"):
        "Details_text,Details_size,Details_modificationtime,Details_permissions,CustomizedDetails",
    ("Settings", "HiddenFilesShown"): "true",
}


def _xattr_get():
    """The attribute's text; '' when unset; None when the file system has no extended attributes."""
    try:
        return os.getxattr(VIEW_DIR, VIEW_ATTR).decode("utf-8")
    except AttributeError:  # not Linux
        return None
    except OSError as e:
        if e.errno in (errno.ENODATA, getattr(errno, "ENOATTR", errno.ENODATA)):
            return ""
        if e.errno in (errno.ENOTSUP, errno.EOPNOTSUPP):
            return None
        raise


def _ini(text):
    cp = configparser.RawConfigParser(strict=False, interpolation=None, delimiters=("=",))
    cp.optionxform = str
    cp.read_string(text)
    return cp


def _ini_text(cp):
    out = io.StringIO()
    cp.write(out, space_around_delimiters=False)
    return out.getvalue().rstrip("\n") + "\n"


def viewprops(state):
    """Set the global view properties (VIEWPROPS) where Dolphin reads them."""
    os.makedirs(VIEW_DIR, exist_ok=True)
    attr = _xattr_get()
    have_file = os.path.exists(VIEW_FILE)
    file_text = open(VIEW_FILE, encoding="utf-8").read() if have_file else None
    saved = os.path.join(state, "dolphin", "viewprops.json")
    if not os.path.exists(saved):
        with open(saved, "w") as f:
            json.dump({"attr": attr, "file": file_text}, f)
    # Dolphin reads the attribute when it is set, else the file (and moves it into the attribute)
    base = attr if attr else (file_text or "")
    cp = _ini(base)
    for (group, key), value in VIEWPROPS.items():
        if not cp.has_section(group):
            cp.add_section(group)
        cp.set(group, key, value)
    if attr is None:
        if _ini_text(_ini(base)) == _ini_text(cp) and have_file:
            return False
        write_text(VIEW_FILE, _ini_text(cp))
        return True
    if attr and _ini_text(_ini(attr)) == _ini_text(cp):
        return False
    os.setxattr(VIEW_DIR, VIEW_ATTR, _ini_text(cp).encode("utf-8"))
    return True


def _viewprops_back(state):
    saved = os.path.join(state, "dolphin", "viewprops.json")
    if not os.path.exists(saved):
        return
    old = json.load(open(saved))
    if old["attr"] is not None:
        if old["attr"]:
            os.setxattr(VIEW_DIR, VIEW_ATTR, old["attr"].encode("utf-8"))
        elif _xattr_get():
            os.removexattr(VIEW_DIR, VIEW_ATTR)
    if old["file"] is not None:
        write_text(VIEW_FILE, old["file"])
    elif old["attr"] is None and os.path.exists(VIEW_FILE):
        os.remove(VIEW_FILE)


# The toolbar of a commander (option B of the Dolphin toolbar canvas, 2026-12-14). The path leaves
# the toolbar: without `url_navigators` there Dolphin puts a path on top of each pane, as wide as the
# pane, so both line up with what they show. The row it frees holds a Total Commander button bar:
# navigation, then the F-key file operations (F5 copy and F6 move to the other pane, F7 new folder,
# F8 trash), then view toggles, then split, search and the menu. None has a drop-down arrow (the
# user wants one click). The toolbar as it was is saved once and put back on restore.
LAYOUT = ("go_back", "go_forward", "go_up", "|",
          "new_tab", "create_dir", "|",
          "copy_to_inactive_split_view", "move_to_inactive_split_view", "renamefile", "movetotrash", "|",
          "edit_cut", "edit_copy", "edit_paste", "|",
          "show_hidden_files", "show_preview", "show_filter_bar", "|",
          "open_terminal_here", "split_view", "toggle_search", "hamburger_menu")


def _layout_matches(tb):
    have = [("|" if c.tag == "Separator" else c.get("name")) for c in tb if c.tag in ("Action", "Separator")]
    return have == list(LAYOUT) and tb.get("iconText") == "icononly"


def toolbar(state):
    """Lay the main toolbar out as LAYOUT. The toolbar is saved (once) as it was before."""
    if not os.path.exists(UI_RC):
        return False
    d = os.path.join(state, "dolphin")
    saved = os.path.join(d, "toolbar.xml")
    if not os.path.exists(saved) and any(os.path.exists(os.path.join(d, f))
                                         for f in ("toolbar-moved", "toolbar-added")):
        _toolbar_back(state)  # an earlier version's edits: undo them, so what is saved is the user's
        for f in ("toolbar-moved", "toolbar-added"):
            if os.path.exists(os.path.join(d, f)):
                os.remove(os.path.join(d, f))
    tree = ET.parse(UI_RC)
    tb = _toolbar(tree)
    if tb is None:
        return False
    if not os.path.exists(saved):
        with open(saved, "wb") as f:
            f.write(ET.tostring(tb))
    if _layout_matches(tb):
        return False
    # icons only: with their names beside them the bar ran past a 2000 px window; names show as tooltips
    tb.set("iconText", "icononly")
    for ch in [ch for ch in tb if ch.tag in ("Action", "Separator")]:
        tb.remove(ch)
    for name in LAYOUT:
        tb.append(ET.Element("Separator") if name == "|" else ET.Element("Action", {"name": name}))
    _write_ui(tree)
    return True


def _toolbar_saved_back(state):
    """Undo toolbar(): the main toolbar as it was before the first install."""
    saved = os.path.join(state, "dolphin", "toolbar.xml")
    if not os.path.exists(saved) or not os.path.exists(UI_RC):
        return
    tree = ET.parse(UI_RC)
    root = tree.getroot()
    tb = _toolbar(tree)
    old = ET.fromstring(open(saved, "rb").read())
    if tb is None:
        root.append(old)
    else:
        root.insert(list(root).index(tb), old)
        root.remove(tb)
    _write_ui(tree)


# Earlier versions edited the toolbar in place: up after forward, the view button out.
ADDED = ("go_up",)


def _toolbar_back(state):
    """Undo toolbar(): drop the buttons it added, put the view button back after forward."""
    if not os.path.exists(UI_RC):
        return
    tree = ET.parse(UI_RC)
    tb = _toolbar(tree)
    if tb is None:
        return
    d = os.path.join(state, "dolphin")
    path = os.path.join(d, "toolbar-added")
    added = open(path).read().split() if os.path.exists(path) else []
    for c in [c for c in tb if c.tag == "Action" and c.get("name") in added]:
        tb.remove(c)
    acts = [c for c in tb if c.tag == "Action"]
    names = [a.get("name") for a in acts]
    if (os.path.exists(os.path.join(d, "toolbar-moved")) and "view_settings" not in names
            and "go_forward" in names):
        view = ET.Element("Action", {"name": "view_settings"})
        tb.insert(list(tb).index(acts[names.index("go_forward")]) + 1, view)
    _write_ui(tree)


def _dock(name, shown):
    """Set a dock's shown flag in the saved window state (QMainWindow::saveState: each dock is its
    object name as a QString, then a flags byte, 1 = shown). Returns True when the flag changed."""
    if not os.path.exists(STATE_RC):
        return False
    text = open(STATE_RC, encoding="utf-8", newline="").read()
    m = re.search(r"^State=(\S+)$", text, re.M)
    if not m:
        return False
    data = bytearray(base64.b64decode(m.group(1)))
    key = name.encode("utf-16-be")
    i = data.find(key)
    if i < 0:
        return False
    i += len(key)
    if data[i] == int(shown):
        return False
    data[i] = int(shown)
    text = text[:m.start(1)] + base64.b64encode(bytes(data)).decode() + text[m.end(1):]
    write_text(STATE_RC, text, newline="")
    return True


def _area_width(area, width=None):
    """The width of a dock area (0 left, 1 right) in the saved window state, set to WIDTH when given.
    QMainWindow::saveState writes an int marker 0xff and an int version, then the dock areas
    (QDockAreaLayout::saveState): a uchar marker 0xfd, an int count, and for each area in use its
    position as an int and its size as two ints, width first. Only the first area is read: areas are
    written in position order, so the left one, when there is one, comes first. Returns the width
    there (before any change), None when the state holds no such area."""
    if not os.path.exists(STATE_RC):
        return None
    text = open(STATE_RC, encoding="utf-8", newline="").read()
    m = re.search(r"^State=(\S+)$", text, re.M)
    if not m:
        return None
    data = bytearray(base64.b64decode(m.group(1)))
    if len(data) < 25 or data[0:4] != b"\0\0\0\xff" or data[8] != 0xFD:
        return None
    count, pos, old = struct.unpack(">iii", data[9:21])
    if count < 1 or pos != area:
        return None
    if width is not None and width != old:
        data[17:21] = struct.pack(">i", width)
        text = text[:m.start(1)] + base64.b64encode(bytes(data)).decode() + text[m.end(1):]
        write_text(STATE_RC, text, newline="")
    return old


def sidebar_width(state):
    """Open the places sidebar as wide as space.sidebar_width (layout.json beside this file), once:
    Dolphin keeps the width a user drags in the same state, and that stays. Not while Dolphin runs
    ('later': it writes its state back), and nothing when the sidebar is already at least as wide."""
    flag = os.path.join(state, "dolphin", "places-width")
    if os.path.exists(flag) or not os.path.exists(STATE_RC):
        return False
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json"), encoding="utf-8") as f:
        width = json.load(f)["sidebar_width"]
    old = _area_width(0)
    changed = old is not None and old < width
    if changed:
        if _running():
            return "later"
        _area_width(0, width)
    os.makedirs(os.path.dirname(flag), exist_ok=True)
    with open(flag, "w") as f:
        # the width before ours, for --uninstall; empty when nothing was changed
        f.write("%d %d\n" % (old, width) if changed else "")
    return changed


def _sidebar_width_back(state):
    """--uninstall: the sidebar's width from before, unless it was dragged since (Dolphin not running)."""
    flag = os.path.join(state, "dolphin", "places-width")
    try:
        old, ours = (int(v) for v in open(flag).read().split())
    except (OSError, ValueError):
        return
    if not _running() and _area_width(0) == ours:
        _area_width(0, old)


def _running():
    try:
        return subprocess.run(["pgrep", "-x", "dolphin"], stdout=subprocess.DEVNULL).returncode == 0
    except OSError:
        return False


def _primed():
    """Dolphin has written its own files: the full ui.rc (with the toolbar) and the window state."""
    if not os.path.exists(STATE_RC) or not os.path.exists(UI_RC):
        return False
    try:
        return _toolbar(ET.parse(UI_RC)) is not None
    except ET.ParseError:
        return False


def prime():
    """On a system where Dolphin never ran, the toolbar and the places panel exist only after its
    first start (it then turns our ui.rc stub into a full copy and saves its window state), so the
    first Dolphin a new user opened still had Dolphin's own toolbar and panel. Start it once,
    off screen, until both files are there, then stop it: everything applies in the same run."""
    if _primed() or _running() or not shutil.which("dolphin"):
        return False
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    proc = subprocess.Popen(["dolphin", "--new-window", HOME], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if _primed():
                break
            time.sleep(0.1)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    return _primed()


def panel(state):
    """Open the places panel again where an install from 2026-12-12 to 2026-12-21 closed it, once.
    'later' when Dolphin runs (it would write its state back)."""
    flag = os.path.join(state, "dolphin", "places-closed")
    if not os.path.exists(flag) or not os.path.exists(STATE_RC):
        return False
    if _running():
        return "later"
    _dock("placesDock", True)
    os.remove(flag)
    return True


def places(state):
    if not os.path.exists(PLACES):
        return False
    text = open(PLACES, encoding="utf-8", newline="").read()
    new = re.sub(r'(<bookmark:icon name=")([^"]+)(")',
                 lambda m: m.group(1) + m.group(2) + ("-symbolic" if m.group(2) in PLACE_ICONS else "") + m.group(3), text)
    flag = os.path.join(state, "dolphin", "places-sidebar")
    first = not os.path.exists(flag)
    if first:
        for g in SHOWN_GROUPS:
            tag = "GroupState-%s-IsHidden" % g
            new = re.sub(r"<%s>[^<]*</%s>" % (tag, tag), "<%s>false</%s>" % (tag, tag), new)
        new = _set_place_hidden(new, "true")
    if new != text:
        write_text(PLACES, new, newline="")
    if first:
        # after the file: a failed write leaves the sections to the next run
        open(flag, "w").close()
    return new != text


def _out(kind, what):
    print("%s\t%s" % (kind, what))


def _arg(path):
    """a path as one argument of a desktop entry's Exec and a systemd ExecStart (both read %% as %)"""
    path = path.replace("%", "%%")
    return '"%s"' % path.replace("\\", "\\\\").replace('"', '\\"') if re.search(r'[\s"\\]', path) else path


def launch(qss):
    """the menu entry and the D-Bus service start Dolphin with QSS (see the module's docstring)"""
    # the menu entry: the package's, with -stylesheet after "dolphin" on every Exec line
    for base in ("/usr/share/applications", "/usr/local/share/applications"):
        src = os.path.join(base, ENTRY)
        if os.path.exists(src):
            break
    else:
        _out("warn", "Dolphin has no menu entry in /usr/share/applications: started from the menu it lacks the sidebar's inset")
        src = None
    if src:
        dst = os.path.join(DATA, "applications", ENTRY)
        have = open(dst, encoding="utf-8").read() if os.path.exists(dst) else None
        if have is not None and ENTRY_MARK not in have:
            _out("warn", "Dolphin: %s is your own entry, left as it is (no sidebar inset from the menu)"
                 % dst.replace(HOME, "~"))
        else:
            want = []
            for line in open(src, encoding="utf-8").read().splitlines():
                m = re.match(r"(Exec=\S*dolphin)(\s|$)(.*)", line)
                if m and "-stylesheet" not in line:
                    line = "%s -stylesheet %s%s" % (m.group(1), _arg(qss), (" " + m.group(3)) if m.group(3) else "")
                want.append(line)
                if line.strip() == "[Desktop Entry]":
                    want.append(ENTRY_MARK)
            text = "\n".join(want) + "\n"
            _out("own", dst)
            if have != text:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                write_text(dst, text, newline="\n")
                _out("write", dst)
    # the D-Bus service: org.freedesktop.FileManager1 is activated through plasma-dolphin.service
    text = ("# written by my-kde (src/dolphin/dolphin.py): Dolphin's places sidebar inset, see there\n"
            "[Service]\nExecStart=\nExecStart=%s --daemon -stylesheet %s\n" % (_arg(shutil.which("dolphin") or "/usr/bin/dolphin"), _arg(qss)))
    have = open(DROPIN, encoding="utf-8").read() if os.path.exists(DROPIN) else None
    _out("own", DROPIN)
    if have != text:
        os.makedirs(os.path.dirname(DROPIN), exist_ok=True)
        write_text(DROPIN, text, newline="\n")
        _out("write", DROPIN)


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("apply", "restore", "launch"):
        sys.exit(__doc__)
    if sys.argv[1] == "launch":
        launch(os.path.abspath(sys.argv[2]))
        return
    state = sys.argv[2]
    if sys.argv[1] == "restore":
        restore(state)
        return
    backup(state)
    done = []
    # shortcuts first: prime() needs the ui.rc stub for Dolphin to turn into a full copy
    for n, f in (("shortcuts", shortcuts), ("places", lambda: places(state)), ("first start", prime),
                 ("toolbar", lambda: toolbar(state)),
                 ("panel", lambda: panel(state)), ("sidebar width", lambda: sidebar_width(state)),
                 ("views", lambda: viewprops(state))):
        r = f()
        if r == "later":
            done.append("places panel waits: quit Dolphin and run again")
        elif r:
            done.append(n)
    print(", ".join(done))


if __name__ == "__main__":
    main()
