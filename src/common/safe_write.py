"""Writes that never leave a file half written: my-kde's helpers change files the desktop and the
user's apps read all the time (Dolphin's places, every file dialog's bookmarks; the GTK and Flatpak
settings, a JetBrains IDE's plugin jar while it runs). Opened with "w", a crash, a full disk or a
Ctrl+C in between left them empty or cut; written next to the file and renamed over it, a reader
sees the old file or the new one, never a piece.

build.py copies this file next to each helper that imports it; run from src/, a helper finds it in
src/common/.
"""
import os
import shutil
import tempfile


def _commit(tmp, path):
    """Give tmp the mode the file had (or a plain 0644 for a new one) and rename it over path."""
    try:
        mode = os.stat(path).st_mode & 0o7777
    except FileNotFoundError:
        mode = 0o644
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def _temp_beside(path):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    return tempfile.mkstemp(prefix="." + os.path.basename(path) + ".", suffix=".my-kde", dir=d)


def write_text(path, text, newline=None):
    """Write text to path atomically (UTF-8; newline as open() takes it)."""
    fd, tmp = _temp_beside(path)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline=newline) as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        _commit(tmp, path)
    except BaseException:
        _discard(tmp)
        raise


def write_bytes(path, data):
    fd, tmp = _temp_beside(path)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        _commit(tmp, path)
    except BaseException:
        _discard(tmp)
        raise


def copy_file(src, dst):
    """Copy src over dst as a new file (a new inode): a program that has dst open or mapped (a
    running IDE and its plugin jar) keeps reading the old one instead of a file cut under it."""
    fd, tmp = _temp_beside(dst)
    os.close(fd)
    try:
        shutil.copyfile(src, tmp)
        with open(tmp, "rb") as f:
            os.fsync(f.fileno())
        _commit(tmp, dst)
    except BaseException:
        _discard(tmp)
        raise


def _discard(tmp):
    try:
        os.unlink(tmp)
    except FileNotFoundError:
        pass
