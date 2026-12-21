#!/usr/bin/env python3
"""Choose the my-kde colour theme in VS Code's user settings, and put the old choice back.

    vscode.py apply STATE EDITOR LABEL    EDITOR: code, code-insiders or codium; LABEL: the theme's name
    vscode.py restore STATE               every editor this changed, back as it was

The extension itself is installed by the editor's own command line (install.sh). This only sets
three keys in settings.json: "workbench.colorTheme"; "window.titleBarStyle" = "native", so KDE
draws the window's title bar with the theme's decoration like every other window (VS Code's own
title bar has buttons a colour theme cannot change); and "window.menuStyle" = "custom", VS Code's own
menu bar in the theme's colours under that title bar (2026-12-21: with the bar's Global Menu,
Electron took the native menu out of the window and lost it on Wayland, electron/electron#34335). The file may hold comments and trailing commas
(VS Code allows them); a file this cannot read as plain JSON is left alone and the theme is picked by
hand (Ctrl+K Ctrl+T). The values it replaces are saved once under STATE/vscode/ for restore.

Standard library only. Prints a short word for install.sh: "set", "kept" or "skipped".
"""

import json
import os
import sys

KEY = "workbench.colorTheme"
TITLE_BAR = ("window.titleBarStyle", "native")
MENU = ("window.menuStyle", "custom")
DIRS = {"code": "Code", "code-insiders": "Code - Insiders", "codium": "VSCodium"}


def settings_path(editor):
    conf = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(conf, DIRS[editor], "User", "settings.json")


def load(path):
    """The settings as a dict; {} for a missing or empty file; None when it is not plain JSON."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".my-kde.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=4, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def read_backup(path):
    """{key: {"had": bool, "value": ...}}; a backup from 0.3.0 and earlier held the theme key alone."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        old = json.load(f)
    return {KEY: old} if "had" in old else old


def apply(state, editor, label):
    path = settings_path(editor)
    data = load(path)
    if data is None:
        return "skipped"
    wanted = {KEY: label, TITLE_BAR[0]: TITLE_BAR[1], MENU[0]: MENU[1]}
    if all(data.get(k) == v for k, v in wanted.items()):
        return "kept"
    backup = os.path.join(state, "vscode", editor + ".json")
    saved = read_backup(backup)
    # each key's own value is saved the first time this changes it, and never again
    for k in wanted:
        if k not in saved:
            saved[k] = {"had": k in data, "value": data.get(k)}
    os.makedirs(os.path.dirname(backup), exist_ok=True)
    with open(backup, "w", encoding="utf-8", newline="\n") as f:
        json.dump(saved, f, sort_keys=True)
    data.update(wanted)
    save(path, data)
    return "set"


def restore(state):
    folder = os.path.join(state, "vscode")
    if not os.path.isdir(folder):
        return
    for name in sorted(os.listdir(folder)):
        editor = name[:-5]
        if not name.endswith(".json") or editor not in DIRS:
            continue
        path = settings_path(editor)
        data = load(path)
        if data is None:
            continue
        for k, old in read_backup(os.path.join(folder, name)).items():
            if old["had"]:
                data[k] = old["value"]
            else:
                data.pop(k, None)
        if data:
            save(path, data)
        elif os.path.exists(path):
            # nothing left but our keys were there: VS Code reads a missing file as {}, so a file
            # the install created does not stay behind
            os.remove(path)


def main(argv):
    if len(argv) == 4 and argv[0] == "apply" and argv[2] in DIRS:
        print(apply(argv[1], argv[2], argv[3]))
        return 0
    if len(argv) == 2 and argv[0] == "restore":
        restore(argv[1])
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
