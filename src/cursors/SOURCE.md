# macOS cursors, by ful1e5

`apple_cursor-2.0.1-macOS.tar.xz` is the `macOS.tar.xz` release asset of
[ful1e5/apple_cursor](https://github.com/ful1e5/apple_cursor) v2.0.1, unchanged: the "macOS"
cursor theme on the KDE Store, the store's nearest to macOS's pointer (the user's choice,
2026-12-21).

- Release: https://github.com/ful1e5/apple_cursor/releases/tag/v2.0.1
- sha256: `9c6e5e13b068ce51a9e90a9abd6ce232ec7d25d4ceb05aa8ac76efbb99c76762` (checked by
  `tools/build.py` before it unpacks anything, and by `tools/check.py`)
- Licence: GPL-3.0, as this repository's; the archive carries it (`LICENSE`), and it is installed
  with the theme. The cursors' source (SVGs and the build recipe) is in the same repository at the
  `v2.0.1` tag.

`tools/build.py cursors` takes the black theme (`macOS/cursors/`, every Xcursor and link) and the
licence out of it and writes our own `index.theme` beside them, under the name `my-kde-macos`, so
it never collides with a copy taken from the store. `install.sh cursors` puts it in
`~/.icons/my-kde-macos`: Plasma 6.8's cursor settings look only in `~/.icons` and the system
folders, not in `~/.local/share/icons` (`kcms/cursortheme/xcursor/thememodel.cpp`, `searchPaths`).

To move to a newer release: replace the archive, update `CURSOR_ARCHIVE` and `CURSOR_SHA256` in
`tools/build.py` and this file.
