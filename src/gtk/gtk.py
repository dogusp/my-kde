#!/usr/bin/env python3
"""Put my-kde's GTK layer into the user's gtk.css, or take it out again.

KDE writes ~/.config/gtk-{3,4}.0/gtk.css as one line, @import 'colors.css', and only rewrites
colors.css when the colour scheme changes; rules after the import are left alone and loaded by
every GTK app at user priority, over Breeze GTK. Our rules sit between two marker lines, so
applying again replaces them and removing takes out exactly those lines.

    gtk.py apply FILE.css   write FILE.css's rules into both gtk.css files (prints "changed")
    gtk.py remove           take our rules out; a gtk.css left empty is deleted
    gtk.py flatpak STATE    let Flatpak apps read both GTK folders (prints "changed")
    gtk.py unflatpak STATE  take back exactly the grants flatpak added

Flatpak apps get $XDG_CONFIG_HOME inside their own ~/.var/app folder, so they miss both the colours
and our block and draw plain light Breeze. A read-only grant of xdg-config/gtk-3.0 and gtk-4.0 in
the user's global override (~/.local/share/flatpak/overrides/global) mounts the real folders there.
Grants the user already has, or has denied (!xdg-config/...), are left alone; the ones we add are
listed in STATE/flatpak-gtk so that uninstall removes only those.
"""
import os
import sys

# atomic writes (src/common/safe_write.py: copied next to this file by build.py)
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "common")]
from safe_write import write_text  # noqa: E402

BEGIN = "/* my-kde: begin (written by install.sh, removed by ./install.sh --uninstall) */"
END = "/* my-kde: end */"
IMPORT = "@import 'colors.css';"
GTK4_ONLY = "/* gtk4 only:"


def targets():
    conf = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return [os.path.join(conf, d, "gtk.css") for d in ("gtk-3.0", "gtk-4.0")]


def for_target(block, path):
    """The block for one gtk.css: GTK3's stops at the "gtk4 only" comment (libadwaita's custom
    properties, which GTK3 cannot parse)."""
    if os.path.basename(os.path.dirname(path)) == "gtk-3.0" and GTK4_ONLY in block:
        return block.split(GTK4_ONLY, 1)[0].rstrip("\n")
    return block


def other_variant(css):
    """(path, "light" or "dark") of the same accent's other variant beside this file."""
    folder, name = os.path.split(css)
    if name.startswith("my-kde-light"):
        return os.path.join(folder, "my-kde" + name[len("my-kde-light"):]), "dark"
    return os.path.join(folder, "my-kde-light" + name[len("my-kde"):]), "light"


def with_other(block, css):
    """GTK reads gtk.css once, at start, so an open GTK4 window kept its colours through a dark/light
    switch (2026-12-23). The other variant goes in too, under GTK 4.20's prefers-color-scheme, which
    follows the desktop live; an older GTK skips that part and has the active variant above it."""
    path, scheme = other_variant(css)
    other = read(path)
    if other is None:
        return block
    return "%s\n\n@media (prefers-color-scheme: %s) {\n%s\n}" % (block, scheme, other.strip("\n"))


def strip(text):
    """The file without our block (and the blank line we put before it)."""
    if BEGIN not in text:
        return text
    head, rest = text.split(BEGIN, 1)
    tail = rest.split(END, 1)[1] if END in rest else ""
    return head.rstrip("\n") + ("\n" if head.strip() else "") + tail.lstrip("\n")


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def save(path, text):
    write_text(path, text)


def apply(css):
    with open(css, encoding="utf-8") as f:
        block = f.read().strip("\n")
    changed = False
    for path in targets():
        old = read(path)
        base = strip(old) if old is not None else IMPORT + "\n"
        ours = for_target(block, path)
        if os.path.basename(os.path.dirname(path)) == "gtk-4.0":
            ours = with_other(ours, css)
        new = base.rstrip("\n") + "\n\n" + BEGIN + "\n" + ours + "\n" + END + "\n"
        if new != old:
            save(path, new)
            changed = True
    if changed:
        print("changed")


def remove():
    for path in targets():
        old = read(path)
        if old is None or BEGIN not in old:
            continue
        new = strip(old)
        if new.strip():
            save(path, new)
        else:
            os.remove(path)


GRANTS = ("xdg-config/gtk-3.0:ro", "xdg-config/gtk-4.0:ro")


def override_path():
    data = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(data, "flatpak", "overrides", "global")


def context_filesystems(lines):
    """(index of the filesystems= line or None, index of [Context] or None, entries)"""
    section, ctx, fs = None, None, None
    for i, line in enumerate(lines):
        t = line.strip()
        if t.startswith("[") and t.endswith("]"):
            section = t
            if t == "[Context]":
                ctx = i
        elif section == "[Context]" and t.startswith("filesystems="):
            fs = i
    entries = [e for e in lines[fs].split("=", 1)[1].split(";") if e] if fs is not None else []
    return fs, ctx, entries


def write_filesystems(path, lines, fs, ctx, entries):
    if entries:
        line = "filesystems=" + ";".join(entries) + ";"
        if fs is not None:
            lines[fs] = line
        elif ctx is not None:
            lines.insert(ctx + 1, line)
        else:
            lines += (["", "[Context]"] if lines else ["[Context]"]) + [line]
    elif fs is not None:
        del lines[fs]
        # a [Context] left with nothing under it goes too
        rest = [t.strip() for t in lines[ctx + 1:] if t.strip()]
        if not rest or rest[0].startswith("["):
            del lines[ctx]
    text = "\n".join(lines).strip("\n")
    if text:
        save(path, text + "\n")
    elif os.path.exists(path):
        os.remove(path)


def flatpak(state):
    path = override_path()
    lines = (read(path) or "").splitlines()
    fs, ctx, entries = context_filesystems(lines)
    have = {e.lstrip("!").split(":", 1)[0] for e in entries}
    added = [g for g in GRANTS if g.split(":", 1)[0] not in have]
    if not added:
        return
    write_filesystems(path, lines, fs, ctx, entries + added)
    with open(os.path.join(state, "flatpak-gtk"), "a", encoding="utf-8") as f:
        f.write("".join(g + "\n" for g in added))
    print("changed")


def unflatpak(state):
    mine = os.path.join(state, "flatpak-gtk")
    ours = set((read(mine) or "").split())
    if not ours:
        return
    path = override_path()
    old = read(path)
    if old is not None:
        lines = old.splitlines()
        fs, ctx, entries = context_filesystems(lines)
        kept = [e for e in entries if e not in ours]
        if kept != entries:
            write_filesystems(path, lines, fs, ctx, kept)
    os.remove(mine)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "apply":
        apply(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "remove":
        remove()
    elif len(sys.argv) == 3 and sys.argv[1] == "flatpak":
        flatpak(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "unflatpak":
        unflatpak(sys.argv[2])
    else:
        sys.exit(__doc__)
