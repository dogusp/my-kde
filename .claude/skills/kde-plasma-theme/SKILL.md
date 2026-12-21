---
name: kde-plasma-theme
description: Technical reference for writing and installing a KDE Plasma 6 theme from scratch without external dependencies - file formats, install paths, apply/reload commands, caches and pitfalls for color schemes, Plasma styles, Aurorae decorations, look-and-feel packages (splash, lock screen, logout), icons, cursors, Konsole, Kate, wallpapers, plasmoids, KWin scripts/effects and SDDM. Use before creating or changing any theme component or install.sh in this repo.
---

# KDE Plasma 6 theming reference

Target: Plasma 6.x, Qt 6, KF6. Tools end in `6` (`kwriteconfig6`, `kpackagetool6`, `qdbus6`; some distros
ship `qdbus` for Qt 6 instead of `qdbus6` - detect, do not assume). Facts marked **(verify)** were not
confirmed on the target machine yet; confirm them there and drop the marker.

## Ground rules

- Every component below is plain files: INI, JSON, SVG, QML. Nothing here requires compiling except a C++
  Qt widget style or a C++ KDecoration plugin (out of scope unless the user decides otherwise).
- Write config with `kwriteconfig6 --file <rc> --group <g> --key <k> [--notify] <value>`; read with
  `kreadconfig6`. Nested groups: repeat `--group` (`--group Colors:View` is one group name, but
  `[Containments][1]` style nesting is `--group Containments --group 1`). `--notify` emits the change
  signal so running apps update live.
- Never edit `~/.config/plasma-org.kde.plasma.desktop-appletsrc` while plasmashell runs; it overwrites it.
  Use the scripting API (`qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript`)
  and only behind `--layout`.
- Back up every key before the first write (`kreadconfig6` the old value into the backup file) so
  `--uninstall` can restore it.
- Metadata is `metadata.json` (Plasma 6). Minimal shape:
  ```json
  {
    "KPlugin": {
      "Id": "org.example.theme",
      "Name": "Example",
      "Description": "...",
      "Version": "1.0",
      "License": "GPL-3.0-or-later",
      "Authors": [{ "Name": "..." }]
    },
    "X-Plasma-API-Minimum-Version": "6.0"
  }
  ```
  Some packages still use `metadata.desktop` (Aurorae, SDDM, icon `index.theme`); follow each section.

## 1. Color scheme

- Path: `~/.local/share/color-schemes/<Name>.colors` (INI).
- Groups: `[General]` (`ColorScheme=<Name>`, `Name=<Display name>`), `[KDE]` (`contrast=`),
  `[Colors:View]`, `[Colors:Window]`, `[Colors:Button]`, `[Colors:Selection]`, `[Colors:Tooltip]`,
  `[Colors:Complementary]`, `[Colors:Header]`, `[Colors:Header][Inactive]`, `[WM]`,
  `[ColorEffects:Disabled]`, `[ColorEffects:Inactive]`.
- Keys in each `Colors:*` group: `BackgroundNormal`, `BackgroundAlternate`, `ForegroundNormal`,
  `ForegroundInactive`, `ForegroundActive`, `ForegroundLink`, `ForegroundVisited`, `ForegroundNegative`,
  `ForegroundNeutral`, `ForegroundPositive`, `DecorationFocus`, `DecorationHover`. Values are `r,g,b`.
- `[WM]`: `activeBackground`, `activeForeground`, `activeBlend`, `inactiveBackground`,
  `inactiveForeground`, `inactiveBlend` (title bar colors for decorations that use the scheme).
- Accent: `kdeglobals [General] AccentColor` overrides selection/focus colors; leave it unset so the
  scheme stays in control, or generate it from the palette.
- Apply: `plasma-apply-colorscheme <Name>`.
- **Pitfall:** applying the name that is already active is a no-op, so an updated file is not re-read.
  On update: apply a different scheme (e.g. `BreezeDark`) then ours again, or write the colors into
  `kdeglobals` directly. Pick one approach and use it consistently.
- Plasma style `metadata.json` needs `"X-Plasma-API": "5.0"` (Breeze's have it). Without it the logout
  screen (`ksmserver-logout-greeter`) ignores `Kirigami.Theme.Complementary` and uses Window colours;
  any package lacking the key did it, even an empty one. `[Colors:Complementary]` itself must be dark
  in light schemes too: the logout backdrop is hard-coded black and the lock screen text uses it.
- GTK: `kde-gtk-config` regenerates `~/.config/gtk-3.0/colors.css` / gtk-4.0 from the scheme when it is
  applied; Breeze GTK uses it. `gtk.css` there is only `@import 'colors.css';` and KDE leaves the rest of
  it alone, so extra rules after the import are kept and load at user priority (our layer, `src/gtk/`).
  KDE's `window_decorations.css` only uses GTK3 names (`button.titlebutton`) and renders the assets into
  `gtk-3.0/assets` only; GTK4's title buttons are `windowcontrols button.close` and Breeze GTK4 paints
  its own pictures there (a chevron for minimise) unless pointed at `../gtk-3.0/assets/`.
- Flatpak: an app's `$XDG_CONFIG_HOME` and `$XDG_DATA_HOME` are its own `~/.var/app/<id>/{config,data}`.
  Only `~/.local/share/icons` (and fonts) reach it, via `/run/host/user-share`; `kdeglobals` reaches KDE
  runtime apps read-only. So GTK Flatpaks draw plain light Breeze (the `Gtk3theme.Breeze` extension)
  until `xdg-config/gtk-3.0:ro` and `gtk-4.0:ro` are granted in `~/.local/share/flatpak/overrides/global`
  (`[Context] filesystems=`); a granted `xdg-config/X` is also mounted at the sandbox's own
  `$XDG_CONFIG_HOME/X`, which is where GTK looks. Union in a KDE Flatpak finds styles only in its own
  data folder and in its runtime (`/usr/share/union/styles/breeze` there); a granted `xdg-data` folder
  would not be on its search path. The runtime's files are at `flatpak info --show-location runtime/<ref>`
  `/files` on the host.

## 2. Plasma style (desktoptheme)

- Path: `~/.local/share/plasma/desktoptheme/<Name>/`.
- Files: `metadata.json`, `plasmarc`, `colors` (a color scheme in the same INI format, used by
  Plasma widgets; generate it from the palette), and SVGs:
  - `widgets/panel-background.svg`, `widgets/background.svg`, `widgets/tooltip.svg`,
    `widgets/button.svg`, `widgets/lineedit.svg`, `widgets/scrollbar.svg`, `widgets/slider.svg`,
    `widgets/tasks.svg`, `widgets/viewitem.svg`, `widgets/tabbar.svg`, `widgets/frame.svg`,
    `widgets/plasmoidheading.svg`, `widgets/menubaritem.svg`, `widgets/arrows.svg`,
    `widgets/bar_meter_horizontal.svg` / `_vertical.svg` (progress bars, the volume OSD: elements
    `bar-inactive-*` and `bar-active-*`, `hint-bar-size`, `hint-tile-center`; without it Breeze's
    fills with `Highlight`), ...
  - `dialogs/background.svg` (popups), `opaque/` and `translucent/` variants of the same files
    (used when compositing is off / when blur is on).
  - Missing files fall back to the default theme (Breeze), so start small and override incrementally.
- `.svg` and `.svgz` both work; keep plain `.svg` in git, compress in the build only if wanted.
- Frame SVGs are 9-slice: element ids `center`, `top`, `bottom`, `left`, `right`, `topleft`, `topright`,
  `bottomleft`, `bottomright`, optionally prefixed (`north-center`, `south-top` ... for panel
  locations; `shadow-*` for shadows; `mask-*` for the blur/contrast mask). Hints are elements named
  `hint-top-margin`, `hint-left-margin`, `hint-tile-center`, `hint-stretch-borders`, etc.; their size is
  the value.
- An element's size is its **bounding box**: a shape that sticks out of its cell (a full circle used
  for an even-odd cut) makes the piece bigger and shifts the whole frame. Keep every path inside its
  cell.
- `shadow-*` corners larger than their `shadow-hint-*-margin` reach under the frame by the
  difference. Under a translucent frame (the panel, popups) that part shows through as grey squares,
  visible only on a light scheme: cut the frame's rounded corner out of it (a quarter arc in the cell).
- Color the SVGs through the theme stylesheet, not hard-coded fills: give shapes
  `class="ColorScheme-Background"` (or `-Text`, `-Highlight`, `-ButtonBackground`, `-NegativeText`...)
  and include `<style id="current-color-scheme">` - Plasma substitutes scheme colors at runtime. Then
  the SVGs need no regeneration when the palette changes; only `colors` does.
- `plasmarc` groups: `[ContrastEffect]` (`enabled`, `contrast`, `intensity`, `saturation`),
  `[AdaptiveTransparency] enabled`, `[BlurBehindEffect] enabled` **(verify group names against
  `/usr/share/plasma/desktoptheme/default/plasmarc`)**.
- **Translucency has two switches** (read in libplasma and plasma-workspace 6.8.4, 2026-12-21):
  - the `translucent/` frames are picked only while the compositor offers blur
    (`ext_background_effect_manager_v1`, libplasma's `BlurEffectWatcher`); without it the plain
    frames draw;
  - an applet popup asks for `solid/dialogs/background` whenever its panel prefers an opaque
    background (`CompactApplet.qml`). With `[AdaptiveTransparency] enabled=true` a panel prefers
    opaque under a maximised window, so the popups go solid exactly when most windows are
    maximised. `enabled=false` makes `PanelView::opacityMode()` return Translucent for every panel
    (and hides the panel's own opacity choice).
  - To verify, measure a popup over a striped window of your own (keepAbove, no focus): the
    stripes must show through, blurred. One flat colour over any background means it is solid.
  - KWin 6.8 has no separate contrast effect any more (`listOfEffects` lacks it); only `blur` loads.
- **Every `widgets/*.svg` we do not ship falls back to Breeze** (`FallbackTheme=default`). A Plasma
  control that looks foreign usually means a missing file: `widgets/button.svg` was missing, so every
  PC3 ToolButton in popups hovered with Breeze's highlight outline.
- **Icons too: plasmashell asks the Plasma style first.** An icon name is looked up as element
  `<name>` in `icons/<part before the first dash>.svg` (`configure` in `icons/configure.svg`,
  `system-shutdown` in `icons/system.svg`) before the icon theme. Breeze ships 66 such files; if we do
  not ship the file, Breeze's drawing wins over our icon theme (its gear, pin, power buttons,
  clipboard). If we ship the file but lack an element, that element falls back to the icon theme.
  List Breeze's elements: `zcat /usr/share/plasma/desktoptheme/default/icons/<file>.svgz | grep -o 'id="[^"]*"'`.
  Tray popups' lists (the hidden items, "Status and Notifications") use the icon theme instead.
- `widgets/switch.svg` (PC3 Switch): `inactive-`/`active-` frames sized by `hint-bar-size`, and
  `handle`, `handle-hover`, `handle-pressed`, `handle-focus`, `handle-shadow` cells the knob slides in
  from end to end. Three-piece frames seam at 1.5 (one device pixel darker at the join); the pill
  drawn whole as `<prefix>-center` at exactly hint-bar-size does not.
- `widgets/scrollbar.svg`: `hint-scrollbar-size` is the **handle's** width; the `slider-hint-*-inset`
  elements become the control's padding around it (size 6 + insets 3 = a 12 px lane). Prefixes
  `slider`, `mouseover-slider`, `background-vertical`, `background-horizontal`.
- `widgets/lineedit.svg`: `base`, `hover`, `focus` (+ optional `focusframe`); hover and focus are
  drawn outset by their own margins, `hint-focus-over-base` puts focus above base.
- `widgets/radiobutton.svg`: `normal`, `hover`, `checked`, `symbol` (scaled in), `focus`, `shadow`,
  `hint-size`, each centred at its natural size. `widgets/checkmarks.svg` `checkbox` is drawn over a
  `widgets/button` `normal` frame and faded in with the check.
- Finding the icon names a compiled applet asks for: its QML sits zstd-compressed in the `.so`;
  Python 3.14+ `compression.zstd` decompresses every `(\xb5/\xfd` blob, then grep `icon.name`/`source`.
- Finding Breeze leftovers on a live system: remount `/` with `strictatime` (sudo, reverts at reboot),
  `touch` a mark, delete `~/.cache/icon-cache.kcache`, use the desktop, then
  `find /usr/share/icons/breeze* -anewer mark` lists the Breeze files actually read. Start apps with
  `systemd-run --user` (an SSH shell lacks the session's environment), and ignore names the theme
  already has: something reads those too, though `kiconfinder6 <name>` resolves them to ours.
- `widgets/button.svg` prefixes: `normal`, `pressed`, `hover`, `focus`, `shadow`, `mask-normal` (push
  buttons), `toolbutton-hover`, `toolbutton-pressed`, `toolbutton-focus` (flat tool buttons; at rest
  they draw nothing). Each is a 9-slice with `<prefix>-hint-{top,left,right,bottom}-margin`.
- `widgets/viewitem.svg` is the row highlight of Plasma lists (`PlasmaExtras.Highlight`: KRunner,
  clipboard, notifications, network). Prefixes `normal`, `hover`, `selected`, `selected+hover`; inside a
  ListView or GridView `hovered` is always true, so the current row is drawn with `hover`, the keyboard's
  as much as the pointer's. Breeze's file adds a 1 px accent outline to `hover` and `selected`.
- **Overlay frames are drawn outset by their own margins.** PC3 draws `hover` and `focus` around the
  button, outset by those frames' margins; with no hint elements the margin is the corner size, so a
  ring appeared as a second outline 8 px outside. Give overlays 1 px hints and draw their ring 1 px in.
- Apply: `plasma-apply-desktoptheme <Name>`.
- **Caches (must clear on update):** `~/.cache/plasma_theme_<Name>*.kcache`,
  `~/.cache/plasma-svgelements*`, `~/.cache/plasmarc*` cache files. Then re-apply (same no-op pitfall
  as colors: switch to `default` and back) or restart plasmashell:
  `systemctl --user restart plasma-plasmashell`.

### Union application style (note)

- Union 6.8.4's tab close (`TabCloseButtonElement`, elements `tabbutton > closebutton`) draws its
  background, then the icon over the **whole** button rect: `icon-size` is ignored, `icon-name` and
  `icon-color` are honoured. A small x in a circle needs a small drawing on the 16 grid
  (Ion's `my-kde-button-close`). Its `PM_TabCloseIndicatorWidth` is the element's CSS width.
- Tool buttons get no parent context (only hints: with-menu, raised, menu-open...), so a tab bar's
  "+" cannot be told from any other tool button. Debug matching with
  `QT_LOGGING_RULES="union*.debug=true"`.
- A running app keeps the Union style it compiled at start across a dark/light switch (its open tab
  kept the light tint after a switch to dark, 2026-12-21); a new window of a new process is right.

- **Union CSS: the first definition of a variable wins.** A `:root { --x: ... }` written after
  `@import` of Breeze's style is ignored by every Breeze rule (measured 2026-12-12: `--scrollbar-size`
  set after Breeze kept Breeze's 20 px; set before, it applied). Put overriding variables in a file
  imported *before* Breeze (`tokens.css`); a variable that refers to another may still be read later.
- **Union ignores per-item `Kirigami.Theme` colours.** Its CSS colours come from
  `custom-color("kcolorscheme", "active", ...)`, the system scheme, so a QML item that sets
  `Kirigami.Theme.textColor` etc. for itself still draws in the active scheme. Visible in
  System Settings › Colors: light cards under a dark theme get a dark button and invisible
  "Normal text". Probed 2026-12-13 with stock Union Breeze too: upstream, not fixable from CSS.
- **Switching `unionStyle`: running apps follow, plasmashell does not.** Dolphin and Konsole reload
  their style when the palette changes (so write `unionStyle` *before* applying the colour scheme).
  plasmashell loads its style once, and Union keeps compiled styles in `~/.cache/union`, which apps
  still running on the old style refill: after a switch the desktop menu was the old variant's CSS
  with the new palette's text (dark menu, invisible dark text). Remedy, measured 2026-12-12: delete
  `~/.cache/union` at the very end of the switch. 2026-12-14: Plasma 6.8's shell does take a changed
  `unionStyle` from the notified change, so a variant switch no longer restarts it; restart only when
  the style's files changed. **Do not restart plasmashell for a switch**: under the VMware guest
  driver (vmwgfx) every restart leaked ~100 MB of graphics memory that only a reboot returned
  (Breeze ↔ Breeze Dark without a restart leaked nothing).
- **System Settings › Global Theme applies only part of a look-and-feel package**: it skipped
  `unionStyle` and kept the colour scheme install.sh had set, and nothing in the package reaches
  Konsole, Kate or VS Code. A `systemd --user` path unit on `~/.config/kdeglobals` that reads
  `LookAndFeelPackage` lets the theme finish the job (`src/follow/`). `DefaultDarkLookAndFeel` /
  `DefaultLightLookAndFeel` in `kdeglobals [KDE]` pick the packages of Plasma's light/dark switch.
- **A running Konsole session keeps its profile** after `DefaultProfile` changes; switch it over D-Bus:
  `qdbus6 org.kde.konsole-<pid> /Sessions/<n> org.kde.konsole.Session.setProfile <name>`.

## 3. Window decoration (Aurorae)

- Path: `~/.local/share/aurorae/themes/<Name>/`.
- Files: `metadata.desktop`, `<Name>rc`, `decoration.svg` (9-slice frame: `decoration-top`,
  `decoration-topleft`, ... and `decoration-inactive-*`; `mask-*` for blur), button SVGs `close.svg`,
  `maximize.svg`, `restore.svg`, `minimize.svg`, `alldesktops.svg`, `keepabove.svg`, `keepbelow.svg`,
  `shade.svg`, `help.svg`, each with elements `active-center`, `hover-center`, `pressed-center`,
  `inactive-center`, `deactivated-center`.
- `<Name>rc` `[General]`: `TitleAlignment`, `TitleVerticalAlignment`, `ActiveTextColor`,
  `InactiveTextColor`, `Shadow`, `Animation` (ms), and `[Layout]`: `BorderLeft/Right/Bottom`,
  `TitleEdgeTop/Bottom/Left/Right`, `TitleHeight`, `ButtonWidth`, `ButtonHeight`, `ButtonSpacing`,
  `ButtonMarginTop`, `PaddingTop/Bottom/Left/Right` **(verify against an installed Aurorae theme)**.
- Apply:
  ```
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.kwin.aurorae
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__<Name>
  qdbus6 org.kde.KWin /KWin reconfigure
  ```
  Button order: `ButtonsOnLeft` / `ButtonsOnRight` in the same group (letters: `M` menu, `S` on all
  desktops, `F` keep above, `B` keep below, `L` shade, `H` help, `I` minimize, `A` maximize, `X` close,
  `_` spacer).
- GTK's window buttons are KDE's renders of the decoration (`~/.config/gtk-3.0/assets`, kded's
  gtkconfig, Plasma 6.8 `kded/gtkconfig.cpp`): it redraws them only when `kwinrc
  [org.kde.kdecoration2] theme` changes with a notify. Writing the same name again redraws nothing;
  step through another theme with `--notify` and back (install.sh `c_decoration`).
- Aurorae is QML-rendered and slower than Breeze's C++ decoration; fine for our use. Breeze itself is
  configurable via `breezerc` if we ever want Breeze + our colors instead.

## 4. Global theme (look-and-feel package)

- Path: `~/.local/share/plasma/look-and-feel/<id>/` with `metadata.json` and `contents/`:
  - `contents/defaults`: INI of defaults applied with the theme, e.g.
    `[kdeglobals][General] ColorScheme=`, `[kdeglobals][Icons] Theme=`, `[kdeglobals][KDE]
    widgetStyle=Breeze`, `[plasmarc][Theme] name=`, `[kcminputrc][Mouse] cursorTheme=`,
    `[kwinrc][org.kde.kdecoration2] library= / theme=`, `[ksplashrc][KSplash] Theme=`.
  - `contents/splash/Splash.qml`: login splash (KSplash). Set by `ksplashrc [KSplash] Engine=KSplashQML,
    Theme=<lnf id>`. Test: `ksplashqml --help` for the test/window flags on the installed version.
  - `contents/lockscreen/LockScreen.qml` (+ `LockScreenUi.qml` etc.): lock screen. **Copy Breeze's files
    from `/usr/share/plasma/look-and-feel/org.kde.breeze.desktop/contents/lockscreen/` as the base**;
    they import private kscreenlocker QML modules whose API changes between versions.
    Test before installing: `$(find /usr/lib* /usr/libexec -name kscreenlocker_greet | head -1) --testing`.
    Recovery if the real lock screen breaks: switch to a TTY, `loginctl unlock-session <id>`
    (`loginctl list-sessions`).
  - `contents/logout/Logout.qml`, `contents/osd/`, `contents/previews/` (`preview.png`,
    `fullscreenpreview.jpg`, shown in System Settings).
  - `contents/layouts/org.kde.plasma.desktop-layout.js`: panel layout script (only applied with
    `--resetLayout`).
- Apply: `plasma-apply-lookandfeel -a <id>` (applies `defaults`; does **not** touch panels unless
  `--resetLayout`). Or install with `kpackagetool6 -t Plasma/LookAndFeel -i/-u <dir>`.

## 5. Icons

- **GTK paints only the fills of a symbolic icon** (verified 2026-12-21, GTK 3.24 and 4.24): its
  loader forces its colour onto every fill and drops strokes, so a stroked x is blank and an open
  stroked path fills as a wedge; it knows only the classes `success`, `warning`, `error` besides
  the foreground, so `ColorScheme-*` parts (a cut in the background colour, an accent) all come out
  in one colour. Ion writes every stroke as its outline (`src/ion/outline.py`), takes every cut out
  of the geometry (`src/ion/knockout.py`) and gives status parts GTK's class beside KDE's
  (`class="ColorScheme-PositiveText success"`; KDE ignores the extra class). A shading gradient over
  a status body needs the class too, or GTK paints it in the foreground over the body. The accent
  has no GTK class.
- **No knock-out both renderers draw** (checked 2026-12-21, `ksvgtopng` and GTK 4.24): KDE's QtSvg
  ignores `clip-path` (draws the shape whole) but honours `mask`; GTK honours `clip-path` but not
  `mask`. Both honour `fill-rule="evenodd"` and nonzero winding, so a hole has to be geometry.
- **GTK's folder pick compares the unscaled size with `MaxSize x Scale`**: a `Type=Scalable`
  folder with `MinSize=MaxSize=22` matched 22 to 44 px at scale 2, so GTK3 apps on a 1.5x screen
  took 16 px icons from the tray's 22 px slot (the slot's glyph sits small in a 22 px image, and
  the widget grows to 22). A one-size folder is `Type=Fixed`; KDE matches it the same.

- Path: `~/.local/share/icons/<Name>/index.theme` + per-size/category dirs.
- `index.theme`: `[Icon Theme] Name=, Inherits=breeze, Directories=scalable/apps,scalable/places,...`
  and one group per directory (`[scalable/apps] Size=48 MinSize=8 MaxSize=512 Type=Scalable
  Context=Applications`). Only ship overridden icons; everything else falls through to `breeze`.
- `Context=` must be one KIconLoader knows (Applications, Actions, Devices, Places, Status, MimeTypes,
  Categories, Emblems, ...). An unknown one such as `Preferences` makes it skip the whole directory
  silently; `kiconfinder6 <icon>` shows which file actually wins.
- System Settings icon names: categories in `/usr/share/systemsettings/categories/*.desktop`; module
  icons sit in the CBOR metadata of `/usr/lib64/qt6/plugins/plasma/kcms/systemsettings*/*.so`.
- Monochrome symbolic icons should use the same `ColorScheme-Text` stylesheet trick as Plasma SVGs so
  they follow the color scheme.
- Apply: `kwriteconfig6 --file kdeglobals --group Icons --key Theme <Name> --notify`, or the
  `plasma-changeicons <Name>` helper (lives in a libexec dir: `find /usr/lib* /usr/libexec -name
  plasma-changeicons`). Cache: `~/.cache/icon-cache.kcache` - delete on update.

## 6. Cursors

- Where Plasma looks (verified on 6.8, 2026-12-21): the cursor settings module and
  `plasma-apply-cursortheme` search only `~/.icons`, `/usr/share/icons`, `/usr/share/pixmaps` and
  `/usr/X11R6/lib/X11/icons` (or `$XCURSOR_PATH`; `kcms/cursortheme/xcursor/thememodel.cpp`), not
  `~/.local/share/icons`, though KWin and libXcursor also read the XDG data folders. A user cursor
  theme therefore goes to `~/.icons/<dir>/`; the directory's name is the theme id
  (`kcminputrc [Mouse] cursorTheme`, GTK's `gtk-cursor-theme-name`, which kded's gtkconfig rewrites
  a moment after the change). This repo ships ful1e5's "macOS" cursors as released
  (`src/cursors/`), Xcursor files and links, as `~/.icons/my-kde-macos`.
- Path (older note): `~/.local/share/icons/<Name>-cursors/` with `index.theme` (`[Icon Theme] Name=, Inherits=breeze_cursors`)
  and `cursors/` (XCursor binaries built with `xcursorgen` from PNGs - `xcursorgen` is in the distro's
  x11 utils package; document it as a build-time tool).
- Plasma 6.2+ SVG cursors (verified on 6.8.1, 2026-12-11): `cursors_scalable/<cursor>/` holds the
  frames and a `metadata.json`, a list with one object per frame: `filename`, `hotspot_x`, `hotspot_y`
  (in SVG units), `nominal_size` (Breeze: 32x32 SVGs, nominal 24) and, for animations, `delay` (ms).
  KWin draws the cursor for Wayland clients, so a theme with only `cursors_scalable/` works; X11 apps
  under XWayland need `cursors/` and otherwise take the `Inherits` theme. Own SVG cursors were
  built, tried and dropped (2026-12-11); since 2026-12-21 the repo ships macOS's from the store.
- Cursor names follow freedesktop + aliases (`default`/`left_ptr`, `pointer`/`hand2`, `text`/`xterm`,
  ...); Breeze links its aliases (`ls -l /usr/share/icons/breeze_cursors/cursors_scalable`); a theme
  built on Windows has to copy them instead (no symlinks).
- Apply: `plasma-apply-cursortheme <Name>-cursors`.
- **Xwayland keeps its own copy** (verified 2026-12-21): X11 apps read `Xcursor.theme` from the X
  resources, which `/usr/libexec/plasma-setup-xwayland` writes from `kcminputrc` only when KWin
  starts Xwayland. `plasma-apply-cursortheme` does not touch them, so after a change `xrdb -query`
  can name a theme that no longer exists; run `plasma-setup-xwayland` again (install.sh does).
- **A running app can be left with the wrong pointer** after the theme changes under it: a Slack
  (Electron, native Wayland) started before the change drew the hand over its text box while the
  theme's `text` was an I-beam at every size; re-applying the theme put it right. Before blaming the
  theme, decode the file (Xcursor: `Xcur` header, TOC entries of type `0xfffd0002`, 36-byte image
  header, BGRA pixels) and compare with another theme at the same spot (`spectacle -b -n -f -p`
  draws the pointer; `workspace.cursorPos` in a KWin script says where it is).

## 7. Konsole

- `~/.local/share/konsole/<Name>.colorscheme` (INI): `[General] Description=, Opacity=, Blur=`;
  `[Background]`, `[BackgroundIntense]`, `[Foreground]`, `[ForegroundIntense]`, `[Color0]`..`[Color7]`
  and `[Color0Intense]`.. / `[Color0Faint]`..; each `Color=r,g,b`.
- `~/.local/share/konsole/<Name>.profile`: `[Appearance] ColorScheme=<Name>, Font=...`, `[General]
  Name=<Name>`.
- Default profile: `kwriteconfig6 --file konsolerc --group "Desktop Entry" --key DefaultProfile <Name>.profile`.
- Tab bar style sheet (`konsolerc [TabBar] TabBarUserStyleSheetFile`): `QTabBar::close-button` takes
  no size from `width`/`height` (Qt 6.12's `QStyleSheetStyle::pixelMetric` has no case for
  `PM_TabCloseIndicatorWidth`; the application style, Union, gives 16) and the button sits 4 px in
  from the tab's rectangle (`SE_TabBarTabRightButton`); its `image:` is painted in the rule's
  contents rect, aspect kept, so a `margin` there shrinks the picture. Room round it comes from the
  tab's own margins (a negative right margin is accepted).
- Konsole's `--tabs-from-file` started a window on some runs and exited at once on others; a second
  tab over D-Bus is reliable: `qdbus6 org.kde.konsole-<pid> /Windows/1 org.kde.konsole.Window.newSession "" <dir>`.

## 8. Kate / KWrite (KSyntaxHighlighting)

- `~/.local/share/org.kde.syntax-highlighting/themes/<Name>.theme` (JSON): `metadata` (`name`,
  `revision`), `text-styles` (`Normal`, `Keyword`, `Function`, `Variable`, `ControlFlow`, `Operator`,
  `BuiltIn`, `Extension`, `Preprocessor`, `Attribute`, `Char`, `SpecialChar`, `String`, `VerbatimString`,
  `SpecialString`, `Import`, `DataType`, `DecVal`, `BaseN`, `Float`, `Constant`, `Comment`,
  `Documentation`, `Annotation`, `CommentVar`, `RegionMarker`, `Information`, `Warning`, `Alert`,
  `Others`, `Error`), `editor-colors` (`BackgroundColor`, `CurrentLine`, `LineNumbers`, ...).
  Copy key lists from a shipped theme rather than from memory.
- Kate picks it up on restart; select via `katerc [KTextEditor Renderer] Color Theme=<Name>`.

## 9. Wallpaper

- `~/.local/share/wallpapers/<Name>/metadata.json` + `contents/images/<W>x<H>.<ext>` (several sizes)
  and optionally `contents/images_dark/` (used automatically with dark color schemes).
- The lock screen (Breeze `WallpaperFader`) blurs its wallpaper and brightens it 1.6x when its text
  is dark (0.7x when light). Its text is the **Complementary** set: keep that set dark in a light
  scheme (as Breeze Light does) and the lock screen stays deep with light text in both variants.
- Re-applying the same package path after its image changed keeps showing the cached picture: apply
  the image file itself first, then the package again.
- Apply: `plasma-apply-wallpaperimage ~/.local/share/wallpapers/<Name>` (desktop). Lock screen
  wallpaper: `kscreenlockerrc [Greeter][Wallpaper][org.kde.image][General] Image=`.

## 10. Own plasmoids, KWin scripts and effects

- Plasmoid: `metadata.json` (`"KPackageStructure": "Plasma/Applet"`, `X-Plasma-API-Minimum-Version`) +
  `contents/ui/main.qml` (`PlasmoidItem` root). Install/update: `kpackagetool6 -t Plasma/Applet -i <dir>`
  then `-u <dir>` on later runs (detect with `kpackagetool6 -t Plasma/Applet -s <id>`). Restart
  plasmashell to reload. Debug: `plasmoidviewer -a <dir>`.
- Testing a popup without clicking (Fedora has no `plasmoidviewer`): `plasmawindowed <id>` shows
  the compact form; for the popup, copy the package under another id into a scratch
  `XDG_DATA_HOME/plasma/plasmoids/` with `preferredRepresentation: fullRepresentation` and run
  `XDG_DATA_HOME=<scratch> XDG_DATA_DIRS=$HOME/.local/share:/usr/local/share:/usr/share plasmawindowed <id>`.
  On the bar: give the applet a `globalShortcut` from a script, then
  `qdbus-qt6 org.kde.kglobalaccel /component/plasmashell org.kde.kglobalaccel.Component.invokeShortcut "activate widget <id>"`
  opens it; clear the shortcut and `org.kde.KGlobalAccel.unregister plasmashell "activate widget <id>"` after.
  `qml-qt6` (qt6-qtdeclarative-devel) with `QT_QPA_PLATFORM=offscreen QT_FORCE_STDERR_LOGGING=1`
  runs a harness QML that loads a tile and calls its functions (without the stderr variable, Qt logs
  to the journal and the run looks silent); `Qt.createComponent` on each file proves every import and
  type still resolves (`src/bar/control-center-probe.qml`). Restarting `plasma-plasmashell.service`
  by hand right after an install that restarted it hits systemd's start limit and leaves no shell:
  `systemctl --user reset-failed plasma-plasmashell.service` and start it again.
- The system tray's arrow (`ExpanderArrow`, compiled into the tray's plugin) shows exactly while the
  hidden list holds an item: `visible: hiddenLayout.itemCount > 0`, and the hidden list is every item
  whose effective status is Passive (`systemtraymodel.cpp calculateEffectiveStatus`). `hiddenItems`
  forces Passive (still behind the arrow); `shownItems`/`showAllItems` force Active, which also shows
  items that report Hidden (the camera and Caps Lock indicators, Hidden while unused); only taking a
  plasmoid out of the tray's `extraItems` or putting an app's icon (its SNI `Id`) in
  `disabledStatusNotifiers` (both in the tray applet's `General` group, writable from a script) keeps
  it out of the list. There is no setting for "passive means nowhere". Discover's notifier removes
  its icon when there is nothing to say; Xwayland Video Bridge is Passive whenever it is idle.
- The tray's items from QML (verified on 6.8, 2026-12-21): `StatusNotifierModel` from
  `org.kde.plasma.private.systemtray` is creatable without the tray's settings, unfiltered (disabled
  items too) and fills asynchronously; read it through an `Instantiator` whose delegate is
  `QtObject { required property var model }` (`model.Id`, `model.Status` as `PlasmaCore.Types`
  `PassiveStatus` 1 / `ActiveStatus` 2, `Title`, `ToolTipTitle`, `IconName`, `Icon`, `ItemIsMenu`,
  `DataEngineSource` = D-Bus service + object path). The tray's own activate and menu are C++
  methods of its `Plasmoid`, not reachable from another widget: call the item itself,
  `gdbus call --session --dest <service> --object-path <path> --method
  org.kde.StatusNotifierItem.Activate 0 0` (or `ContextMenu`). Ayatana items (libappindicator, e.g.
  Cloudflare WARP) implement neither, only a `com.canonical.dbusmenu` menu. A tray's
  `disabledStatusNotifiers` written through `org.kde.PlasmaShell.evaluateScript` (`w.currentConfigGroup
  = ["General"]; w.writeConfig(...)`) takes effect at once: the item leaves the hidden list and the
  arrow goes. The plasma5support `statusnotifieritem` data engine is gone in 6.8.
- Quick settings from QML, as Plasma's own widgets do it: Wi-Fi and airplane mode through
  `org.kde.plasma.networkmanagement` (`Handler.enableWireless`, `Handler.enableAirplaneMode` plus
  `Configuration.airplaneModeEnabled`; `NetworkModel` + `AppletProxyModel` for the list, roles
  `Ssid`, `ConnectionIcon`, `ConnectionState`, `Uuid`, `SecurityType`, `DevicePath`, `SpecificPath`);
  Bluetooth through `org.kde.bluezqt` (`Manager.bluetoothBlocked = !on` and each adapter's
  `powered`); Do Not Disturb through `org.kde.notificationmanager` `Settings` (`live: true`,
  `notificationsInhibitedUntil` a year ahead, `save()`; `revokeApplicationInhibitions()` to end);
  brightness through PowerDevil's public D-Bus service `org.kde.ScreenBrightness`
  (`/org/kde/ScreenBrightness/<display>`, `SetBrightness(i, u flags)`, flag 1 = no OSD) with
  `org.kde.plasma.workspace.dbus` (`DBus.Properties`, `DBus.SignalWatcher` with `dbus<Signal>`
  functions, `DBus.SessionBus.asyncCall({service, path, iface, member, arguments: [new DBus.int32(…)], signature})`);
  Night Light by `kwriteconfig6 --notify --file kwinrc --group NightColor --key Active true|false`
  (KWin follows the change notification; `/KWin reconfigure` alone does not); the dark/light pair is
  `kdeglobals [KDE] DefaultDarkLookAndFeel/DefaultLightLookAndFeel`, applied with
  `plasma-apply-lookandfeel -a`. Volume (`PreferredDevice.sink`, `SinkModel`, `PulseAudio.NormalVolume`,
  `PulseObjectFilterModel`) and media (`Mpris2Model.currentPlayer`) exist only as Plasma's private
  modules (`org.kde.plasma.private.volume`, `.mpris`): check them after every Plasma update. The
  Plasma 5 support `executable` engine runs its source through the shell (`$(…)` expands).
- Klipper (clipboard history, Meta+V, the `org.kde.klipper` D-Bus service) is no program in Plasma 6:
  `libklipper` runs inside plasmashell as a weak singleton (`Klipper::self()`), alive only while an
  object of `org.kde.plasma.private.clipboard` (`KlipperInterface`, `HistoryModel`) holds it, which
  normally is the tray's clipboard widget. Taking that widget out of the tray stops the history
  silently; whatever replaces it must hold a `KlipperInterface`. Its shortcuts are in the
  `plasmashell` kglobalaccel component (`show-on-mouse-pos` = Meta+V), not a `klipper` one.
- KWin script: `"KPackageStructure": "KWin/Script"`, `contents/code/main.js` (or QML). Enable:
  `kwriteconfig6 --file kwinrc --group Plugins --key <id>Enabled true`, then
  `qdbus6 org.kde.KWin /KWin reconfigure`.
- Declarative KWin effect: `"KPackageStructure": "KWin/Effect"`, `contents/ui/main.qml` - same enable
  path. Shader-based effects need C++; out of scope.
- KWin built-in effects (blur, wobbly, magic lamp, ...) are toggled the same way under `[Plugins]`;
  their parameters live in `kwinrc [Effect-<name>]`. These are first-party, so allowed.

## 11. Login screen (root)

### Plasma Login Manager (Fedora 45: verified 2026-12-11)

- Fedora 45 runs `plasmalogin.service` (package `plasma-login-manager`), not SDDM. There are **no theme
  packages**: the greeter (`/usr/libexec/plasma-login-greeter`) is a Plasma session of user
  `plasmalogin` (home `/var/lib/plasmalogin`) that reads its own `~/.config/kdeglobals` and `plasmarc`.
- System Settings → Login Screen → *Apply Plasma Settings* copies the user's colour scheme (the full
  `[Colors:*]` groups + `ColorScheme`), fonts, `Xft*` rendering, `widgetStyle`, `[Icons] Theme`,
  `plasmarc [Theme] name`, cursor (`kcminputrc`), locale and screen layout into that config. Theme and
  font files must be **system-wide** (`/usr/local/share/...`), the greeter cannot read `$HOME`.
- Wallpaper (*Configure Appearance…*): the image is copied to `/var/lib/plasmalogin/wallpapers/` and
  `/etc/plasmalogin.conf` gets `[Greeter][Wallpaper][org.kde.image][General] Image=file://...`.
- Writing the greeter's files as root: `runuser -u plasmalogin -- env HOME=/var/lib/plasmalogin
  kwriteconfig6 --file /var/lib/plasmalogin/.config/<file> ...` keeps owner and mode.
- Test: `/usr/libexec/plasma-login-greeter --test` shows the greeter in a window (gray background in
  test mode); the real check is a logout.

### SDDM (other distributions)

- `/usr/share/sddm/themes/<Name>/`: `metadata.desktop`, `theme.conf`, `Main.qml` (start from
  `/usr/share/sddm/themes/breeze/`, which imports Plasma components - fine since Plasma is installed).
- Select: `/etc/sddm.conf.d/<file>.conf` `[Theme] Current=<Name>` (KDE's own KCM writes
  `kde_settings.conf`; write ours to a separate file and document precedence) **(verify)**.
- Test without logging out: `sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/<Name>`.
- SDDM runs as its own user: it cannot read files from `$HOME` (wallpaper etc. must be copied into the
  theme dir).

## 12. Fonts, sounds, misc

- Fonts: `kdeglobals [General] font=, fixed=, smallestReadableFont=, toolBarFont=, menuFont=`,
  `[WM] activeFont=`. Value format is a `QFont::toString()` string - read the current value with
  `kreadconfig6` and keep its field count. Bundled fonts go to `~/.local/share/fonts/` then
  `fc-cache -f`.
- Sounds: freedesktop sound theme in `~/.local/share/sounds/<Name>/` (`index.theme`,
  `stereo/*.oga`), `kdeglobals [Sounds] Theme=<Name>`.
- Animation speed: `kdeglobals [KDE] AnimationDurationFactor` (smaller is faster, 0 disables).
- Widget style stays `kdeglobals [KDE] widgetStyle=Breeze`.

## 13. App settings (Dolphin as the example)

- Keys and defaults: `/usr/share/config.kcfg/<app>_*.kcfg`. Dolphin: `dolphinrc` ([General] SplitView,
  EditableUrl, ShowFullPath, GlobalViewProps; [DetailsMode] ViewFont, UseSystemFont, IconSize,
  **PreviewSize**: with previews on, details rows draw at PreviewSize (48), not IconSize; [VersionControl]
  enabledPlugins=Git). With GlobalViewProps=true every folder reads the global view properties
  ([Dolphin] ViewMode 1 = details, ZoomLevel, SortFoldersFirst, VisibleRoles
  `Details_text,Details_size,...,CustomizedDetails`; [Settings] HiddenFilesShown). Since Dolphin 24.05
  they live in the extended attribute `user.kde.fm.viewproperties#1` on
  `~/.local/share/dolphin/view_properties/global/` (the same INI text); Dolphin moves an old
  `.directory` there once and then ignores the file. Fall back to the file only without xattrs.
  `[ContentDisplay] DirectorySizeMode` = ContentCount (default) | ContentSize | None.
- Shortcuts: `~/.local/share/kxmlgui5/<app>/<app>ui.rc` with only `<ActionProperties>`, `version` lower
  than the built-in file: KXMLGUI keeps the built-in menus and toolbars, merges the shortcuts and then
  rewrites the file as a full copy. A key still bound to another action shows "Ambiguous shortcut" and
  does nothing, so move the old owner too. Action names: grep the merged file; reload is
  `view_redisplay` (KStandardAction), not `redisplay`.
- Dock panels live in the binary `State=` of `~/.local/state/<app>staterc` (base64,
  QMainWindow::saveState). A dock item is `0xfb`, QString name (UTF-16BE with length), then 17 bytes:
  uchar flags (1 = shown), int pos, int size, int min, int max.
- Places sections: `~/.local/share/user-places.xbel`, `<GroupState-<Group>-IsHidden>`; groups Places,
  Remote, RecentlySaved, SearchFor, Devices, RemovableDevices, Tags. Shared with the file dialogs.
  A single place hides with `<IsHidden>true</IsHidden>` in its `http://www.kde.org` metadata.
- Places icons: a bookmark's `<bookmark:icon name=>` is used as is (KIO adds `-full` to the trash's
  name when it holds something: `user-trash-symbolic-full`), except in **Dolphin, which names the
  trash `user-trash` / `user-trash-full` whatever the file says** (`dolphinplacesmodelsingleton.cpp`).
  Disks come from Solid with emblems, not from the file. Icon size: `dolphinrc [PlacesPanel]
  IconSize`; the row height is the style's `CT_ItemViewItem`.
- The places rows are KIO's delegate (`kfileplacesview.cpp`): icon 4 px from the row's edge, text
  4 px after it, headings 6 px in, all compiled (`s_lateralMargin`). Union's CSS does not reach the
  view's margins; a Qt style sheet does (`KFilePlacesView { padding-left: … }`), given with
  `dolphin -stylesheet FILE`. Dolphin starts from its menu entry and, for another app's "open
  folder", from D-Bus `org.freedesktop.FileManager1`, activated through `plasma-dolphin.service`
  (a systemd drop-in can add the argument). Checked 2026-12-21: the sheet changed no pixel of Dolphin
  outside the places view, its settings dialog included.
- Dolphin is single-instance: restart it (`kill` + start) to re-read all this; open tabs come back.

## Fedora (target: Fedora 45 KDE Plasma Edition, Wayland)

All items here are **(verify)** until checked on the machine.

- The Qt 6 D-Bus CLI is `qdbus-qt6` on Fedora, not `qdbus6`. Resolve it once in `install.sh`
  (`command -v qdbus6 || command -v qdbus-qt6`).
- Helpers live in `/usr/libexec/` (`kscreenlocker_greet`, `plasma-changeicons`).
- Login manager: recent Fedora KDE releases are moving from SDDM to **Plasma Login Manager**
  (`plasmalogin`, an SDDM fork). Check which one runs (`systemctl status display-manager`) before writing
  the login-screen component; theme paths and config files differ from SDDM's.
- SELinux is enforcing: files copied into `/usr/share/...` by the `--system` step need
  `sudo restorecon -R <dir>`, otherwise the greeter may fail to read them.
- No X11 session: the KWin unit is `plasma-kwin_wayland`; XCursor files are still used by XWayland apps.
- Build-time packages: none; `python3` is preinstalled.

## Reload cheat sheet

| Changed | Do |
| --- | --- |
| color scheme | re-apply (switch away and back) or `--notify` writes to `kdeglobals` |
| Plasma style | clear `~/.cache/plasma*` theme caches, re-apply or restart plasmashell |
| Aurorae / kwinrc | `qdbus6 org.kde.KWin /KWin reconfigure` |
| icons | delete `~/.cache/icon-cache.kcache`, re-apply icon theme |
| cursors | `plasma-apply-cursortheme`; some apps need restart |
| plasmoid / L&F QML | `systemctl --user restart plasma-plasmashell` |
| lock screen | nothing to reload; next lock uses it - test with `--testing` first |
| SDDM | next login screen; test with `sddm-greeter-qt6 --test-mode` |

## Debugging

- Plasma logs: `journalctl --user -b -u plasma-plasmashell -f`, KWin: `journalctl --user -b -u plasma-kwin_wayland`
  (`plasma-kwin_x11` on X11).
- QML errors (missing imports, typos) show up there; a theme that "does nothing" usually failed to load
  and fell back to Breeze silently.
- When unsure about a format, read the shipped Breeze equivalent under `/usr/share/` on the machine: it is
  the authoritative reference for the installed Plasma version.
- Two screens at different scales without a second monitor: a nested KWin on its own session bus,
  `dbus-run-session -- kwin_wayland --virtual --output-count 2 --width 1600 --height 900
  --exit-with-session <script>` (Fedora: `dbus-run-session` is in `dbus-daemon`, not installed by
  default). The outputs are `Virtual-0` and `Virtual-1`; inside the script `kscreen-doctor
  output.Virtual-1.scale.1.75 output.Virtual-1.position.1600,0`, then `plasmashell &`, an app,
  `invokeShortcut "Window to Next Screen"` over kglobalaccel, and `spectacle -b -n -f`. It writes the
  real `kwinoutputconfig.json`, `kwinrc` and the shell's appletsrc: back them up first, put them back
  after. A VMware guest cannot get a second screen from the VMX alone (`svga.numDisplays` adds
  connectors, but vmwgfx refuses a framebuffer on one the host window did not enable).
- A plasmoid's popup opens without input over kglobalaccel: every applet has an `activate widget
  <id>` action in the `plasmashell` component (the id is the applet's group in the appletsrc),
  `qdbus6 org.kde.kglobalaccel /component/plasmashell invokeShortcut "activate widget <id>"`; the same
  call closes it.

## Robustness notes (verified 2026-12-21)

- **systemd's start limit.** `plasma-plasmashell.service` has `StartLimitBurst=3` per 60 s: a fourth
  start in a minute is refused and the desktop has no shell. Clear the count before each start
  (`systemctl --user reset-failed plasma-plasmashell`), and put the start in an EXIT trap wherever
  the shell is stopped.
- **`solid-hardware6` exits 0 on failure**; its only sign is an `Error: …` line. `eject` works only on
  optical drives (`… does not have the interface OpticalDrive`); Plasma's device notifier ejects a
  disc and calls `StorageAccess::teardown()` for everything else, which is `solid-hardware6 unmount`
  (Solid's UDisks2 backend then closes LUKS and powers the drive off).
- **Swapping a folder in one step:** `mv -T --exchange new old` (coreutils 9.5+, a filesystem with
  `RENAME_EXCHANGE`: btrfs, ext4, xfs) swaps two names atomically; it fails when the target does not
  exist yet (plain `mv -T` then).
- **GTK draws a symbolic SVG's style sheet as written** for every name it does not recolour (all
  but `*-symbolic`): a light icon theme whose glyphs name the dark text colour is nearly invisible
  in GTK and Electron apps, while KDE (which recolours by `ColorScheme-*`) looks right.
- **A plasmoid's popup made on the first click can keep its first size.** Content that grows after
  the popup is shown (Loaders, models filling) was cut off at the bottom now and then; set
  `preloadFullRepresentation: true` on the `PlasmoidItem` so the full representation is made at
  shell start and has settled before it opens (desktopcontainment does the same).
- **PC3.Slider draws tick marks** whenever `0 < (to - from) / stepSize <= 20`; for a stepped wheel
  without marks keep `stepSize` 1 (or 0) and handle the wheel and keys yourself.
- **Dolphin's window state** is `[State] State=` in `~/.local/state/dolphinstaterc`, base64 of
  `QMainWindow::saveState()`: int `0xff`, int version, uchar `0xfd`, int area count, then per area
  an int position (0 = left) and a QSize (two big-endian ints). The left dock area's width is the
  places panel's; Qt honours it at the next start. Write it only while Dolphin is closed.
- **The accent swatches** (System Settings › Colours) write `[General] AccentColor=r,g,b` in
  `kdeglobals`; "from the wallpaper" is `accentColorFromWallpaper=true`, and the shell then writes
  the wallpaper's colour into `AccentColor` at the flag change and at every start (127,127,127 for a
  grey wallpaper). The swatches are fixed in `kcm_colors`: `#e93a9a #e93d58 #e9643a #e8cb2d
  #3dd425 #00d3b8 #3daee9 #b875dc #926ee4 #686b6f`.
- **KDE's GTK window buttons** (`~/.config/gtk-{3,4}.0/assets/*.svg`, made by kde-gtk-config from
  the Aurorae theme) go through QtSvg and Qt's SVG generator: a shape that names no stroke comes out
  with a black 1 px one, and a stroke's opacity is dropped. Give every glyph path a stroke in its own
  colour, `stroke-opacity="0"` and a tiny width. Chrome in its GTK mode draws these assets too.
- **Firefox's window buttons** (Linux, 14x and later) are its own: `.titlebar-button >
  .toolbarbutton-icon`, round, `-moz-symbolic-icon(window-*-symbolic)`, sized by
  `--titlebar-button-size` / `-spacing` / `-end-spacing` on `.titlebar-buttonbox`, with a Breeze
  branch (`-moz-gtk-theme-family: breeze`) that inverts on hover. `userChrome.css` is a user sheet:
  `!important` on everything. A `data:` SVG takes no `context-stroke` there (only chrome:// images
  do), so colour glyphs in the SVG itself; `prefers-color-scheme` follows Firefox's toolbar scheme.
- **Chrome's GTK mode** is `extensions.theme.system_theme` in each profile's `Preferences` (0
  classic, 1 GTK, 2 Qt, the default under KDE); no MAC protects it. Chrome rewrites the file when it
  quits, so edit it only while closed. The line under its toolbar in GTK mode is a frame's border
  colour (`frame > border`). At 150 % it leaves a one-pixel row under the toolbar uncovered in
  every mode, where the wallpaper shows: not a theme colour.
- **A change made while a path unit's service runs may go unseen** (not verified; the follower
  assumes it): a script triggered by one looks again at the end for a change it missed.

## JetBrains IDEs (theme plugin, data only)

Checked on PyCharm 2026.3.1 and RustRover 2026.3.2 (build 263), Islands as the default UI.

- A theme plugin is a jar (zip) with `META-INF/plugin.xml`, `themes/<name>.theme.json` and the editor
  scheme. Dropped into `~/.local/share/JetBrains/<IDE><version>/` it loads at the next start (log:
  "Loaded custom plugins"). Flatpak IDEs keep theirs under `~/.var/app/<id>/data/JetBrains/...`.
- `plugin.xml`: `<themeProvider id=".." path="/themes/x.theme.json" targetUi="islands"/>` and
  `<bundledColorScheme id="<scheme name>" path="colorSchemes/x"/>`. The scheme is an `.icls` **named
  `.xml`**, and `path` has no extension. Without `id` the IDE warns "id is not specified"; with an
  `.icls` file `loadBytes` throws a NullPointerException ("Plugin to blame") and the editor stays on the
  default scheme with "color scheme is missing". `editorScheme` in the theme JSON is the scheme's name,
  not a path ("refers to unknown color scheme").
- `parentTheme: "Islands Dark"` / `"Islands Light"` and override only Islands' semantic colours
  (`text-default`, `layer-0-bg`, `accent-brand-bg`, `got-it-bg`...): the 850 component keys follow.
  Islands Light paints "learning" balloons (trial notice, onboarding tips: `Tooltip.Learning.*`) with
  the brand colour, Islands Dark with the got-it colours; mixing them gives white text on a light
  balloon, so set `Tooltip.Learning` in `ui` too.
- Selection: `options/laf.xml` (`LafManager`, `autodetect="true"` plus `preferred-light-laf` /
  `preferred-dark-laf` theme ids makes the IDE follow Plasma's dark/light over D-Bus) and
  `options/colors.scheme.xml` (`global_color_scheme name`). Write them only while the IDE is closed.
- The IDE draws its own title bar on Linux. Its buttons are icons, `linux/theme/kde/<kind><State>.svg`
  (`gnome/` outside KDE; kinds minimize, maximize, restore, close; states "", Hover, Pressed, Inactive;
  each with a `_dark` twin), 20x20. The theme JSON's `icons` map swaps them by path. A tab's small
  close is `/expui/general/closeSmall.svg` and `closeSmallHovered.svg` (16x16, `_dark` twins; the
  hovered one already draws a circle). The corner
  gradient is `RecentProject.Color1..9.MainToolbarGradientStart` in `ui`.
- The native launcher is the process (`pgrep -x pycharm`); `pkill -f` on its path also matches the
  shell that runs the command.
- Every start shows "Cannot update plugin: unable to identify where ... was installed from" for a
  plugin outside the marketplace; nothing in the jar avoids it.

## Electron apps and the Global Menu (verified 2026-12-21)

- With `com.canonical.AppMenu.Registrar` on the bus (Plasma's Global Menu), Electron's `SetMenu`
  exports the menu and never builds the in-window bar. On native Wayland it registers the Wayland
  widget id as an X window id, Plasma cannot match it, and the menu is nowhere
  (electron/electron#34335, fix in PR #54629; `shell/browser/native_window_views.cc`,
  `ui/x/x_window_utils.cc`). `ELECTRON_FORCE_WINDOW_MENU_BAR` in the environment skips the global
  path (checked in the VS Code, Slack and Freelens binaries); VS Code's `window.menuStyle: custom`
  draws its own menu bar in the colour theme. Chrome sends its menu through KDE's Wayland appmenu
  protocol and reaches the bar.
- Which apps are X11: `xprop -root _NET_CLIENT_LIST` then `xprop -id <id> WM_CLASS`; VS Code, Slack and
  Chrome ran native Wayland here.

## Other apps (Freelens, Teams for Linux, KeePassXC, Remote Desktop Manager)

Checked 2026-12-15 on Freelens 2.1.0 (rpm), Teams for Linux 2.34 (Flatpak), KeePassXC 2.8.0 (rpm and
Flatpak), Remote Desktop Manager 2027.1. `src/apps/apps.py` applies and restores; backups in
`$STATE/apps/backup.json`, first value only.

- **Electron colours read lighter in a screenshot.** KWin colour-manages Electron windows
  (sRGB to gamma 2.2), so `#1a1e24` measures `#212329` and `#0d0f12` `#151619`. Qt apps measure exact.
  Check a token by computing that shift, not by eye.
- **Freelens** reads `~/.config/Freelens/themes/*.yaml` (`apiVersion: freelens.app/v1`, `kind: Theme`,
  `metadata.name`, `spec.displayName`, `spec.dark` / `spec.light` with `colors`, `terminalColors`,
  `editor` {base, inherit, colors, tokens}). It watches the folder and reloads at once. Colours are
  validated (zod): hex only, token colours 6 or 8 digits; unknown tokens pass. The selection is
  `preferences.theme` / `themeVariant` in `lens-user-store.json`, which Freelens rewrites from memory:
  edit it only while Freelens is closed. Two accent tokens fill things: `primary` (status bar,
  hovered sidebar row, links, tab lines) and `blue` (check boxes, sliders, the selected tree row, the
  drawer title). `textColorOnPrimary` is the text on primary buttons, the active menu row
  (`menuActiveBackground`) and the tree row; the catalog tree hard-codes white. Window buttons and
  the orange close are fixed CSS. A second instance for testing: `XDG_CONFIG_HOME=<dir>` (not
  `--user-data-dir`), plus `--remote-debugging-port` to read computed styles over CDP.
- **Teams for Linux**: user themes are `<config>/themes/<id>/{theme.json, theme.css}`, config
  `~/.config/teams-for-linux` or, Flatpak, `~/.var/app/com.github.IsmaelMartinez.teams_for_linux/config/teams-for-linux`.
  `config.json`: `appearance.cssName: "custom:<id>"`, `appearance.followSystemTheme: true`. Read only
  at start. The CSS is injected into the page and its iframes; Teams v2 draws with Fluent UI 9
  tokens on `.fui-FluentProvider`, so overriding `--colorNeutralBackground1`... with `!important`
  inside `prefers-color-scheme` blocks restyles it.
- **KeePassXC**: `[GUI] ApplicationTheme=classic` in `keepassxc.ini` (QSettings INI, edit line by
  line) makes it draw with the system style, so Union and the colour scheme apply. `dark` / `light`
  are its own Fusion palettes. The Flatpak runs on the KDE runtime and gets Union from
  `flatpak_appstyle`.
- **Remote Desktop Manager** is Avalonia (.NET, `GDK_BACKEND=x11`), frameless with its own buttons and
  Fluent's accent; it reads no Qt or GTK colours and its `RemoteDesktopManager.cfg` is rewritten by the
  app. Nothing to theme from data.
