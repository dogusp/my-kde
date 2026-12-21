#!/usr/bin/env python3
"""Konsole with one slim toolbar (option A of the Konsole layout canvas, 2026-12-16, the user: "not
professional"; the same day the user missed Split View, and a Konsole with no toolbar at all crashed
on the terminal's right-click): the title bar, the main toolbar with only New Tab and Split View as
icons, the tabs when there are two or more, and the terminal. The session toolbar (Copy, Paste,
Find, the hamburger menu) is gone; those are keys, and the menu bar is on Ctrl+Shift+M or the
terminal's right-click.

    konsole_ui.py apply    write our copies of Konsole's konsoleui.rc and sessionui.rc (a file the
                           user made is left alone); install.sh records ours, --uninstall removes them

Konsole keeps whether a toolbar shows inside each window's saved state, which an open window writes
back when it closes, so a setting would not hold. Konsole's own XMLGUI files are changed instead:
they are read from Konsole's library (Qt resources, zstd frames), the session toolbar is cut out,
the main one set to icons only, the rest kept as it is, at the same version, in
~/.local/share/kxmlgui5/konsole/, which KXMLGUI reads before the built-in file. Never cut the main
toolbar too: with no toolbar Konsole's right-click menu asks KXmlGuiWindow::toolBarMenuAction(),
gets nothing and crashes. When a Konsole update raises a file's version, KXMLGUI takes the newer
built-in one (the toolbars come back, nothing breaks) until the next install writes ours again.

Prints one line per result for install.sh: "own<TAB>path" (ours, keep in the manifest),
"write<TAB>path", "warn<TAB>message". Standard library only (compression.zstd: Python 3.14+).
"""
import glob
import os
import re
import sys

# atomic writes (src/common/safe_write.py: copied next to this file by build.py)
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "common")]
from safe_write import write_text  # noqa: E402

HOME = os.path.expanduser("~")
DATA = os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local/share")
DIR = os.path.join(DATA, "kxmlgui5", "konsole")
FILES = {"konsole": "konsoleui.rc", "session": "sessionui.rc"}
MARK = "<!-- my-kde: Konsole's own file, toolbars trimmed, written by install.sh (src/konsole/konsole_ui.py) -->"
LIBS = ("/usr/lib64/libkonsoleprivate.so.*", "/usr/lib/libkonsoleprivate.so.*",
        "/usr/lib/*-linux-gnu/libkonsoleprivate.so.*")


def builtin():
    """{gui name: text} for Konsole's main window and session files, from its library"""
    try:
        from compression import zstd
    except ImportError:
        return None
    libs = [p for pat in LIBS for p in glob.glob(pat) if not os.path.islink(p)]
    found = {}
    for lib in libs:
        data = open(lib, "rb").read()
        for m in re.finditer(rb"\x28\xb5\x2f\xfd", data):
            try:
                text = zstd.ZstdDecompressor().decompress(data[m.start():m.start() + (1 << 20)])
            except Exception:
                continue
            g = re.search(rb'<gui name="(\w+)" version="\d+"', text[:400])
            if g and g.group(1).decode() in FILES:
                found[g.group(1).decode()] = text.decode("utf-8")
        if len(found) == len(FILES):
            break
    return found


def ours(path):
    try:
        return "<!-- my-kde: Konsole's own file" in open(path, encoding="utf-8").read()
    except OSError:
        return False


def apply():
    files = builtin()
    if files is None:
        print("warn\tKonsole keeps its toolbars: this Python has no compression.zstd (3.14+)")
        return
    if len(files) < len(FILES):
        print("warn\tKonsole keeps its toolbars: its XMLGUI files were not found in its library")
        return
    os.makedirs(DIR, exist_ok=True)
    for name, text in files.items():
        path = os.path.join(DIR, FILES[name])
        if os.path.exists(path) and not ours(path):
            print("warn\t%s is your own (toolbars edited in Konsole): left as it is" % path)
            continue
        cut = re.sub(r"\n[ \t]*<ToolBar name=\"sessionToolbar\".*?</ToolBar>[ \t]*", "", text, flags=re.S)
        cut = cut.replace('<ToolBar name="mainToolBar">', '<ToolBar name="mainToolBar" iconText="icononly">')
        if name == "konsole" and 'iconText="icononly"' not in cut:
            print("warn\tKonsole's main toolbar was not found: its file is left as Konsole ships it")
            continue
        cut = cut.replace('<!DOCTYPE gui SYSTEM "kpartgui.dtd">', '<!DOCTYPE gui SYSTEM "kpartgui.dtd">\n' + MARK, 1)
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if cut != old:
            write_text(path, cut)
            print("write\t%s" % path)
        print("own\t%s" % path)


if __name__ == "__main__":
    {"apply": apply}[sys.argv[1]]()
