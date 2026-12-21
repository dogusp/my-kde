#!/usr/bin/env python3
"""my-kde: put widgets in the order a bar script asked for (src/bar/menu-bar.js,
src/retired/dock-remove.js, src/bar/control-center.js).

A script can add a widget only at a panel's end, and Plasma writes a panel's AppletOrder itself
whenever its widgets change, so the scripts leave the order they want in myKdeOrder. install.sh
stops the shell (it saves on quit), runs this, and starts it again: each section's myKdeOrder
becomes its AppletOrder and goes.

    panel_order.py check <appletsrc>   exit 0 when some panel asks for an order, 1 when none does
    panel_order.py apply <appletsrc>   write it (atomically: a crash leaves the old file whole)

The file is rebuilt section by section, never patched by line index, so a section that gains an
AppletOrder line cannot shift another section's lines.
"""
import os
import sys
import tempfile

KEY = "myKdeOrder="


def sections(text):
    """[(header or None, [lines])] in file order; the part before the first header has None."""
    out = [(None, [])]
    for line in text.split("\n"):
        if line.startswith("["):
            out.append((line, []))
        else:
            out[-1][1].append(line)
    return out


def reorder(text):
    """The file with every asked-for order applied, and whether anything changed."""
    changed = False
    parts = []
    for head, body in sections(text):
        asked = [l for l in body if l.startswith(KEY)]
        if asked:
            changed = True
            order = asked[-1][len(KEY):]
            body = [l for l in body if not l.startswith(KEY)]
            if any(l.startswith("AppletOrder=") for l in body):
                body = ["AppletOrder=" + order if l.startswith("AppletOrder=") else l for l in body]
            else:
                body = ["AppletOrder=" + order] + body
        parts.append(([head] if head is not None else []) + body)
    return "\n".join(l for p in parts for l in p), changed


def atomic_write(path, text):
    """Write next to the file, flush it to disk, then rename over it, keeping its mode."""
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".my-kde-", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.chmod(tmp, os.stat(path).st_mode & 0o7777)
        except FileNotFoundError:
            pass
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def main(argv):
    if len(argv) != 3 or argv[1] not in ("check", "apply"):
        sys.exit(__doc__)
    path = argv[2]
    try:
        text = open(path, encoding="utf-8").read()
    except FileNotFoundError:
        return 1
    if argv[1] == "check":
        return 0 if any(l.startswith(KEY) for l in text.split("\n")) else 1
    new, changed = reorder(text)
    if changed:
        atomic_write(path, new)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
