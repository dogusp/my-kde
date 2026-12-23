# Changelog

All notable changes to this project are written down here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/). The version lives in `palette/my-kde.json`.

## [Unreleased]

## [2.9.0] - 2026-12-23

### Added

- A task bar at the bottom: the open windows side by side, each a pill with its icon and title, on a
  bar like the top one. A click goes to the window (or minimises the one in use), a middle click
  closes it, a right click offers minimise, maximise and close. New layouts bring it; on the panels
  you have, `./install.sh --task-bar` adds it and `--no-task-bar` takes it away.

### Changed

- Folders follow the accent; a folder given a colour in Dolphin keeps it.
- App icons stand on neutral grey frames, and their own colours are Apple's system colours. The old
  palette's blue cast is gone from the whole set; brand logos are unchanged.
- The bar's status icons (Wi-Fi, Bluetooth, sound, microphone, Night Light...) are one colour. A
  connected Bluetooth device shows as two dots beside the mark.
- Text fields stand out from buttons: white in the light variant, darker in the dark one, in a soft
  shadow.
- Sliders and progress bars, the Control Center's round buttons included, take the same control blue
  as switches and check boxes.
- The window buttons stand 5 px from the window's right edge, as from its top (10 before), in KWin's
  title bars (after the next login) and in Firefox.
- A chip's remove button is the small x in a faint circle, as every tab's close.
- The usage text on the bar is 9 pt (it was about 8).

### Fixed

- Switching between dark and light, in the Control Center or in System Settings, reaches the windows that
  are open: Dolphin's path field and pressed buttons, tabs, fields and switches kept the other variant's
  colours until the app was restarted. GTK4 windows and Konsole's tab bar switch too. Programs already
  open when this version is installed need one restart. Text in open Kate and KWrite windows and GTK3
  apps still change at their next start.
- The installer says when the login screen's older copy still puts its icons on the desktop
  (`./install.sh --system` brings it up to date).

## [2.8.1] - 2026-12-23

### Changed

- Dark popups (the Control Center, the calendar, KRunner, notifications) are 90 % opaque instead of
  74 %, and secondary text on the shell's glass is a step stronger: over a white page they read
  4.0:1 and 2.2:1. The static checks now measure text on the glass over white and black.

### Fixed

- A bar made anew (System Settings applying the theme's layout, a reset) no longer brings the tray's
  arrow and the system items the Control Center took back: the layout script sets the tray itself,
  the bell and the battery always show, and `--doctor` names a bar that still needs it.
- A disabled switch keeps its track, and a disabled switch that is on keeps a faint accent; disabled
  check boxes and radio buttons keep their box. They were drawn in the window's own colour.
- The static checks pass on a fresh clone (the Firefox check ran before the build), a release checks
  from an empty `build/`, and `release.sh publish` waits for CI and says what it found.

## [2.8.0] - 2026-12-21

### Added

- Firefox and Google Chrome (or Chromium) draw their window buttons as every other title bar: round,
  with KWin's glyphs, in the palette's fills. Both keep their own tab strip and toolbar. Firefox
  gets a block in each profile's `chrome/userChrome.css` and the line in `user.js` that lets it
  load (from its next start); Chrome is switched to its GTK theme once per profile, while it is
  closed, never over a Chrome Web Store theme. `--uninstall` takes both back.
- Picking an accent in System Settings' Colours page switches to the theme's own accent nearest
  it (KDE's swatches map onto macOS's eight; "from the wallpaper" picks graphite), instead of
  tinting the colour scheme with a colour the icons, the bar and the apps never followed.

### Changed

- Dolphin's places sidebar opens 229 px wide, so the names and the disks' bars fit; a width
  dragged later stays.
- The file dialog's places list draws its icons at 16 px, once (they grew with the dialog and cut
  the names off); a size chosen later stays.
- A notification's close button is an x in a faint circle, as a tab's close (Plasma draws it with
  the `window-close` icon); `window-close-symbolic`, which apps put in their own buttons, stays the
  plain x.

- Code comments are drawn in the muted text colour in Kate, VS Code, JetBrains IDEs and Freelens
  (4.5:1 or more); in the faint one they read 2.2 to 2.9:1.
- Filled buttons carry white text on the accent's selected tone, as macOS's: VS Code's buttons,
  libadwaita's suggested buttons, JetBrains' accent and status fills (their text read 3.0 to 3.5:1
  in the light variant, and the dark one put near-black text on the blue).
- JetBrains IDEs draw a selected row in a list, tree or table as the rest of the desktop: the
  accent's selected tone with white text, grey while the IDE is not focused.
- Tooltips and drop-down lists take the raised tone of menus and popups (KDE's tooltip colours,
  Union, VS Code, Freelens); Freelens and Teams draw no resting frames or rules, as everywhere else.

### Fixed

- The Control Center's eject button now makes a USB stick or SD card safe to remove (it is
  unmounted, its encryption closed, its drive powered off, as Plasma's "Safely remove"); it only
  worked on optical drives before and failed silently on everything else. The row says what
  happened, or the error.
- The volume and brightness sliders move by 5 % on a wheel notch or an arrow key; they did not
  move at all.
- The Control Center opened after a shell restart could keep its first, shorter size and cut off
  its lower rows: the popup is now made when the shell starts, so its tiles have settled before it
  opens.
- GTK 3 apps' window buttons (and Chrome's in its GTK mode) had a black edge round a thin glyph,
  black altogether on the dark title bar: KDE copies them from the window decoration through Qt's
  SVG generator, which wrote a shape with no stroke as one with a black stroke.
- After a theme switch System Settings' Global Theme page could offer Breeze for the other
  variant: the dark/light pair it switches between now names ours.
- An install, an uninstall or a theme switch that stopped half-way could leave the desktop with no
  bar: the shell is now stopped and started in one guarded place and always started again, and
  every start clears systemd's limit of three starts a minute, which a quick run of switches hit.
- The follower and the install take one lock, so a theme switch made during an install no longer
  runs alongside it; the follower records a switch only once it is done (cut short, it left the
  desktop half switched for good), follows a switch made while it ran, and logs to the journal
  (`journalctl -t my-kde-follow`). Coming back from another global theme to ours applies ours again.
- Files the desktop and apps read are written whole or not at all: theme packages are swapped in
  with one rename, and Dolphin's places (every file dialog's bookmarks), the GTK and Flatpak
  settings, Konsole's toolbars and JetBrains' settings and plugin jar are written beside the old file
  and renamed over it. The bar's order is rebuilt section by section.
- A failing step for VS Code or Dolphin skips that app with a warning instead of stopping the
  install; one restore step that fails no longer stops `--uninstall`, which keeps the backups.
- `--system` copied the user's own `~/.local/share/icons/hicolor` (web app and Teams icons) to
  `/usr/local/share/icons` as root, and its removal emptied that folder; it now copies only the
  theme's icon themes and checks every path root writes. The next `--system` takes the old copy
  away.
- In the light variant GTK and Electron apps drew plain-named symbolic icons (`document-open`,
  `edit-copy`) in the dark variant's light grey, nearly invisible on white; each icon theme's
  glyphs now name their own variant's colours.
- Status colours on a selected row (Dolphin's git states, a failed job) read on it; the light green
  was 1.0:1 on the blue row.
- VS Code's selected menu item had the text colour on the blue row (2.89:1 in the light variant).
- The install said Electron apps keep their menus from then on, but an app opened from Overview's
  search or KRunner takes its environment from them, and they took theirs at login: it now says to
  log in again, and `--doctor` names the Electron apps still running without the line.

## [2.7.0] - 2026-12-21

### Changed

- New screenshots for the README and the Global Theme previews, dark and light: they showed the
  look of 2.1 (the old palette, the dock); now macOS's colours, the menu bar and the round buttons.
- The README's decoration, tray and title bar notes match the theme again.
- Window buttons (minimise, maximise, close) are circles in every title bar, faintly there at rest
  too and stronger under the pointer, 24 px and 3 px apart: KDE windows, GTK apps, JetBrains IDEs
  and Qt's dock and sub-window title bars.
- A tab's close is one standard in every tab bar the theme draws: a small x in a faint 16 px circle,
  in the window buttons' language: Dolphin, Kate, System Settings and the file dialogs (Union),
  Konsole, GTK and libadwaita apps, and JetBrains IDEs. VS Code keeps its own: a colour theme cannot
  give its tab's close a shape or a resting fill.

### Fixed

- GTK apps drew 572 of Ion's symbolic icons wrong: GTK paints only the fills of a symbolic icon and
  Ion drew lines as strokes, so a close x came out blank and an arrow as a filled wedge. Every stroke
  is now written out as the shape it covers (closer to the true line than Qt's own stroking), the
  same in KDE and in GTK, and a check fails on a stroke in any symbolic icon.
- GTK apps on a scaled screen (1.5x) drew small icons in the bar's 22 px slot: every icon button was
  6 px too big. The slot folders are now exactly 22 px; the bar is unchanged.
- VS Code, Slack, Freelens and every other Electron app lost their menus (File, Edit...) when the
  bar took Plasma's Global Menu: on Wayland Electron takes the menu out of its window and sends it
  under an id Plasma cannot match (Electron's bug, electron/electron#34335). Electron apps keep their
  menus in their windows now (the session's `ELECTRON_FORCE_WINDOW_MENU_BAR`), and VS Code shows its
  own menu bar in the theme's colours (`window.menuStyle`). `--doctor` checks both.
- X11 apps kept a pointer theme that no longer existed: Plasma writes the pointer for Xwayland only
  as Xwayland starts. Install hands it the chosen pointer on every run, and `--doctor` checks it.
- The cuts in 70 symbolic icons (the room round a badge, the gap that frees a slash, the mark through
  Bluetooth's capsule) were shapes in the window's colour: on the glass bar or in a view they showed
  as patches, and in GTK apps, which paint a symbolic icon in one colour, they vanished into the
  body. They are real holes now, taken out of the drawing when the icon is written, so every
  ground shows through them, in KDE and GTK alike.
- GTK apps drew Ion's status colours (a green battery, a red error, a yellow warning) in the text
  colour; status parts now carry GTK's own classes too. The accent stays the text colour in GTK,
  which has no class for it.
- Konsole drew its tab's close a quarter smaller than asked: a margin on the button shrank its
  picture. The room round it comes from the tab now.
- The eight warnings ShellCheck raised on `install.sh` in CI since 2.5.0: the bar helpers named a
  variable `done` (a shell keyword), the doctor's list of missing modules was a string where the
  same function keeps an array of that name, and two variables were never read.
- GTK apps take a new look of the window buttons at once: KDE draws GTK's copies only when the
  decoration's name changes, and an install wrote the same name again, so GTK kept the old ones.

## [2.6.0] - 2026-12-21

### Added

- An icon standard for both variants: `tools/ion.py check` measures every app frame and every
  colour a symbolic icon takes, with every accent, against the bar, the window, a view and a popup
  of each variant and fails below its thresholds; `tools/ion.py grounds` draws every icon on those
  grounds at 16, 24 and 32 px, and `tools/release.sh prepare` makes the sheets to look at.
- macOS's mouse pointer, a new component (`./install.sh cursors`): ful1e5's "macOS" cursors, the
  KDE Store's nearest to macOS's, kept in the repository as released (GPL-3.0, sha256 checked) and
  installed as `my-kde-macos` in `~/.icons`, where Plasma's cursor settings look. It is chosen once:
  a pointer picked later stays. `--system` takes it to the login screen; `--uninstall` puts the
  previous pointer back.
- "In the Background" in the Control Center: apps that sit in the tray without asking for
  attention (Plasma calls them passive) are listed there, and a click brings the app up (or
  its menu). They are kept off the bar while they are passive, so the tray's arrow never comes
  back; one that asks for attention shows on the bar again by itself. An app that answers neither
  (only a menu Plasma's tray can draw) is put on the bar for good on its first click.

### Fixed

- `tools/release.sh prepare` draws the icon ground sheets after the static checks: their clean
  build emptied `build/`, and the sheets were gone before anyone could look at them.
- The app menus on the bar (File, Edit, View…) take the theme's one hover, a soft rounded fill
  inside the bar, instead of Breeze's block in the highlight colour as tall as the bar.
- KRunner draws no line between its groups of results, as nothing else in the theme does.
- The clipboard's history works again: Plasma runs Klipper only inside the tray's clipboard widget,
  and when that widget moved into the Control Center the history stopped recording, Meta+V did
  nothing and Clipboard History in the Control Center opened nothing. The Control Center now keeps
  Klipper running; `--doctor` checks that it is.
- The light variant, checked live surface by surface: switches, sliders and dials have white thumbs
  as macOS's (they were dark, the dark variant turned inside out); unchecked check boxes and radios
  are white with a soft shadow instead of a grey fill that nearly vanished on the window; KRunner
  and the Control Center are frosted (0.94) so the windows behind them no longer show through as
  coloured stains; the light terminal is opaque again, without the wallpaper's smudge; a disabled
  button no longer stands out brighter than the live ones.
- The tick and the dot on a checked box or radio are white in both variants; on the light one
  they were dark on the blue.
- The status colours read as text (4.5:1) in both variants: Dolphin's git states in green were
  3.58:1 on the light variant. The light yellow and red are darker, the dark red lighter, and the
  three still part for colour-blind readers.
- App icons part from every ground in both variants: a soft shadow under the frame, as macOS's
  icons (the canvas keeps a small margin for it), and a light graphite rim on the dark frame. The
  frame read 1.02:1 on the light window and 1.16:1 on the dark variant's lists.
- The battery on the bar, redrawn as macOS's: a quiet outline and a charge in the text colour (red
  only at 10 % and below) instead of a green fill; while charging, a bolt clear of the case with
  the charge cut round it as geometry (a full charge only in its shape), where a patch in the
  colour scheme's background showed dark round the bolt on the glass bar.
- The CPU and memory captions on the bar read (they were 1.7:1 on the light bar).
- Clipboard History opens in place inside the Control Center, as the Wi-Fi and output lists do,
  with Plasma's own list (search, starred items, edit, QR code, clear); Klipper's own popup came up
  at the pointer and closed at once. Meta+V still opens Klipper's popup at the pointer.

## [2.5.0] - 2026-12-21

### Added

- A system menu, as macOS's Apple menu: the theme's mark at the left of the bar opens About This
  Computer (Info Center), System Settings, Discover, Recent Items (recent apps and documents, opened
  in place), Force Quit, Sleep, Restart, Shut Down, Lock Screen and Log Out. Alt+F1 opens it too.
- Force Quit Applications: a window of the running apps, one row each, that kills the chosen one
  after asking. Apps that share a process (a browser and the web apps it opened as windows of their
  own) keep a row each, and the question names the others that go with it.
- The theme's own mark, drawn in Ion: an orbit with an ion on it. It stands on the bar, on the
  splash screen and as the system menu's icon.
- Dolphin has a sidebar like GNOME's Files: Home, Desktop, Documents, Downloads, Music, Pictures,
  Videos and the trash, then Network, Recent Files and the disks, each place in a one-colour glyph
  of Ion (new: folder, music, pictures, videos and a full trash), 6 px in from its edges as GNOME's.
  Dolphin starts with a style sheet of ours for that inset, from its menu entry and its D-Bus
  service; `--doctor` checks both.
- A Control Center, as macOS's: the two switches before the clock open Wi-Fi (its networks in
  place, a password in the row), Bluetooth, Airplane Mode, Do Not Disturb, Night Light, Dark, the
  display's brightness, the volume and output, what is playing, the clipboard's history, the phones
  KDE Connect pairs with and removable disks. `--doctor` checks that every tile still finds the
  KDE modules it reads after a Plasma update.

### Changed

- macOS's colours, dark and light: neutral greys instead of the cool graphite, Apple's system colours
  for links and status, the light variant's views in white.
- macOS's eight accents (blue, purple, pink, red, orange, yellow, green, graphite; blue by default)
  replace Ubuntu's ten. An accent chosen before that no longer exists falls back to blue with a
  warning; the retired accents' global themes, colour schemes and unused Yaru icon themes are
  removed on update.
- A selected row is the accent in full with white text on it, and grey while its window is not
  focused, as on macOS; selected text is a light tint of the accent. Checked buttons, tabs and
  other quiet states take the tint.
- The bar and Plasma's popups are always glass, as macOS's menu bar: they no longer turn opaque
  under a maximised window, when Plasma also drew its popups solid and the glass never showed. The
  saturation through the glass is higher.
- The Meta key alone opens Overview, like GNOME's Activities: the current desktop's windows to click
  and a search for any program as you type. `--uninstall` gives Meta back.
- A separator stands between the bar's system menu and the desktop dots.
- The bar is laid out as macOS's menu bar: the clock at the right end after the tray, the middle
  empty, and the active app's menus (File, Edit, View…) after its name, through Plasma's Global
  Menu. An existing bar is moved once; a bar rearranged afterwards is left alone.
- Dolphin's places panel is open again (an install closed it from 2026-12-12) and shows Network
  and Recent Files; Recent Locations is hidden. `--uninstall` puts the places back as they were.
- The tray's arrow is gone. Network, Bluetooth, sound, brightness, media, displays, disks, the
  clipboard and KDE Connect moved into the Control Center; the tray's idle extras (vault, weather,
  printers, input method, one-layout keyboard, dwell click) and Xwayland Video Bridge's idle icon are
  off. The bell, the battery, the camera and Caps Lock indicators and the apps' own icons stay.
  `--uninstall` puts the tray back as it was.

### Removed

- The dock and its editions of the global themes, with its Downloads stack and trash widgets;
  `--dock` and `--no-dock` now stop with a message. `./install.sh` takes an existing dock away
  once and puts the menu back on the bar.
- The launcher panel (search, pinned apps, recent files): apps are found with Meta, in Overview.

### Fixed

- Clicking a desktop dot on the bar, or scrolling over the dots, switches desktops again. Plasma 6.8
  stopped letting widgets call the task manager's `requestActivate`, so the dots did nothing; they
  now set KWin's current desktop over D-Bus.
- `--doctor` notices when the top bar is gone, or an old dock is still there: a reset or a layout
  chosen in System Settings replaces Plasma's panels wholesale, and the doctor called such a theme
  whole.
- A full build starts from an empty `build/`, so nothing a removed component left there is
  installed again; `check.py` tests it.

## [2.4.6] - 2026-12-18

### Changed

- Dolphin's list rows are taller: the details view draws 24 px icons instead of 16 px, so a row
  is 28 px instead of 20, and their text is 11 pt instead of 10, to stand beside the larger icons.

## [2.4.5] - 2026-12-17

### Changed
- The window decoration names KWin's new Aurorae plugin, `org.kde.kwin.aurorae.v2`, where it is
  installed: KWin 6.8 moves SVG themes to it and wrote that name back over ours, so `--doctor`
  kept reporting a change. The doctor takes either name, and the follower now updates the
  decoration on a variant switch under either (under v2 it had kept the old variant's).
- Ion: VS Code, PyCharm and RustRover are the products' own icons, path for path, colours in the
  palette (PyCharm and RustRover were one gradient tile with their letters; VS Code a simplified
  ribbon). VS Code's soft shadows and light overlay come as gradients, as KDE's SVG renderer draws
  no filters or masks.

### Added
- `tools/release.sh`: `prepare` runs every check, draws the icon previews, sets the version
  and the changelog's date and scans the staged change for private traces; `publish` commits, tags,
  pushes and makes the GitHub release from the changelog; `scan` only scans. The steps are in
  CLAUDE.md, Releasing.
- Grafana in the README's Tested apps; that picture now picks four to six a row.
- Ion: Grafana, its own mark (the cog and spiral, orange running into yellow), also for a
  Grafana opened as an app from Chrome whose menu entry names the icon `grafana`.

## [2.4.4] - 2026-12-17

### Changed
- Ion: Freelens shows its real mark, the teal lens with a white ring and a glint, measured from
  the app's own icon (it was a blue hexagon under a magnifier).

## [2.4.3] - 2026-12-16

### Changed
- Ion: the app frame is one flat tone under glass (a reflection on its upper part, a light edge
  all round, brighter at the top). Its lit top and near-black
  foot lost the frame's lower edge on the dark dock, so the icons looked low; the colour inside
  marks cut in the frame's colour follows it.

- Ion: System Settings is a gear, eight even teeth in metal round a blue hub; its sliders read
  unbalanced.

- Ion: play, pause and stop stand a step in from their frame (13 of 16 tall): solid, they weighed
  more than the line drawings beside them in the tray.

### Added
- Ion: YouTube, its red and white play triangle on a disc (the user's pick over the mark's rounded
  screen, beside Chrome and WhatsApp in the dock), also for
  YouTube installed as an app from Chrome or Edge; listed under Tested apps.

## [2.4.2] - 2026-12-16

### Fixed
- KeePassXC's unlock box (and anything else drawn in Qt's Light role) no longer shines nearly white
  in the dark variant: the colour scheme's contrast is 0, so KDE's shades of our very dark window
  stay a step over it; the light variant's Light is no longer pure white either.

### Added
- README: a Tested apps section, with every third-party app checked on the machine and its Ion
  icon in both variants (`docs/ion/tested-*.png`, drawn by `python3 tools/ion.py preview`).

### Changed
- KeePassXC starts on Breeze's style in our colours (its menu entry adds `-style breeze`): Union
  left the names in its Settings and Edit entry lists at the left under centred icons, and a seam at
  each column of a selected row.

## [2.4.1] - 2026-12-16

### Fixed
- Konsole no longer crashes on a right-click in the terminal: 2.4.0 took every toolbar away, and
  Konsole's menu needs one. The main toolbar is back, slim, with only New Tab and Split View as icons;
  Copy, Paste, Find and the menu button stay off.
- Konsole's tabs have their close x again (2.4.0 took it off, and Konsole cannot show it on hover
  only).

## [2.4.0] - 2026-12-16

### Changed
- Konsole is a plain terminal: the title bar, the tabs only with two or more, and the terminal. Its
  toolbars are gone (their actions are keys; the menu bar on Ctrl+Shift+M), tabs have no close x
  (middle click or Ctrl+Shift+W), the Search Tabs button is off, and the tab bar takes the header's
  tone. Open Konsole windows keep their look until they are closed.

## [2.3.2] - 2026-12-16

### Added
- Gather's grapes in Ion, for the app and for Gather installed from Chrome or Edge.

### Fixed
- Apps that name their icon by file path show Ion's drawing: Slack (a copy of its entry in
  `~/.local/share/applications`, ours), PyCharm's own entry and web apps installed from Chrome or
  Edge (WhatsApp Web, Gather), changed in place and put back by `--uninstall`.
- Virtual Machine Manager's red V no longer sinks into the dark frame.

## [2.3.1] - 2026-12-16

### Fixed
- Ion icons that read poorly, redrawn after a check by eye: DBeaver shows its real beaver's head (it was
  a barrel); Lokalize an A and its CJK translation on two cards, no longer the Language category's twin;
  KAppTemplate, KTouch, KXStitch and Okteta after their own marks, readable at 16 px. Colour
  management is three rings, hue shift three steps, the Caps and Num Lock keys an outline as light as
  the tray's other glyphs.

## [2.3.0] - 2026-12-16

### Added
- Ion, round 3: 117 more app icons (the apps on a Fedora KDE machine that had none, KDE's games, tools
  and education apps, popular apps of the market), System Settings pages, 21 devices, 7 folders and 131
  more symbols (calls, mail, tasks and calendar, tables, borders, objects, tray states). Brand apps show
  their maker's real logo in its own colours (JetBrains' letters, Chromium's blues, qBittorrent's "qb",
  GitHub's cat), with the makers' colours in the palette.

### Fixed
- Dark parts of Ion's app icons (keys, blocks, atoms) no longer sink into the dark frame.

## [2.2.0] - 2026-12-16

### Added
- Ion, the theme's own icon set, in both variants: 218 app icons in one frame (KDE's apps, System
  Settings' pages, the launcher's categories and popular apps), 353 symbols answering for over a
  thousand names (the tray, toolbars, status), and 117 folder, drive and file type drawings for
  some 1,200 names. Drawn in code from the palette (`src/ion/`, `tools/ion.py`, checked by
  `tools/check.py`); Yaru stays underneath for names not drawn yet. The tray draws its glyphs at
  16 px in its 22 px slot.
- The launcher stands at the top of the dock, like Ubuntu's, in an Ion icon of its own; the desktop
  dots move to the bar's far left. Existing docks are rearranged once (`src/dock/order.sh`).

### Changed
- Windows that are not maximised draw no outline (KWin's frame and GTK's client-side windows), on
  top of having no shadow.
- A panel's popup no longer shows a light line on the side it shares with the panel: Plasma's
  separator there (`widgets/line`) fell back to Breeze's; ours is the panel colour.
- The title bar and toolbars are a step lighter than the window (KDE's header colour, also GTK's
  header bars), so a maximised window's top stands apart from the bar and the dock.
- Windows have no side or bottom frame (KWin's border size None): the lighter title bar and toolbar
  meet the window's edge without a step. Windows still resize from their edges.
- No lines anywhere: popups, menus, tooltips, dialogs, tab frames, list headers, separators, split
  buttons, chips, messages, the launcher's footer, Kate's gutter and VS Code's and JetBrains'
  panels draw no edge. Menus, popups and tooltips take a new raised tone, lighter than the window
  and the file views, instead; check boxes, radios and switches are filled wells. The focus ring stays.
- The launcher's pinned apps have room between their rows.
- An open widget in the dock (the launcher, Downloads, the trash) is marked by a rounded square just
  round its icon, not by Plasma's box across the dock's width.
- The open app's line in the dock sits right under its own icon, and the app icons' frame shows its
  foot in the dark variant.

## [2.1.15] - 2026-12-16

### Changed
- The bar and the dock are a step darker than the windows (the palette's panel colour) and draw no
  edge line. Under a maximised window of the same colour the L's inner hairline read as a stray
  line; the tone now parts them, in both variants. The launcher no longer covers a line across the
  dock's column: there is none.

## [2.1.14] - 2026-12-16

### Changed
- The left side stands whole: the bar's bottom hairline no longer crosses the dock's column under
  the launcher's grid, so the grid and the dock read as one column. The launcher covers the line
  there with the bar's own fill.
- The bar and the dock read as one L: the separator after the launcher's grid is gone, from the
  layout and, once per bar, from existing bars (a separator you put back stays). The desktop dots
  stay where they were.

## [2.1.13] - 2026-12-16

### Changed
- Windows cast no shadow, in either variant: the window frame draws only its 1 px outline, and GTK's
  client-side windows keep only their hairline (a transparent reach stays as their resize border).
- Popups, menus and tooltips cast no shadow either: Plasma's popups (the launcher, the calendar,
  the tray), app menus and tooltips (Union), GTK's popovers and menus, and VS Code's widgets show
  only their hairline.

## [2.1.12] - 2026-12-16

### Changed
- The README screenshots, which are also the global themes' previews in System Settings, are taken
  again with the current theme: the clock without window marks, the larger launcher grid, square
  bars, on the 4K screen (16:9).

## [2.1.11] - 2026-12-16

### Changed
- The wallpaper is "Obsidian": a near-black ground with two faint, soft graphite glows and a fine
  grain, on the desktop, the lock screen and the login screen, in both variants. It replaces Bloom's
  blue and violet fields. No colour, so it suits every accent.
- `tools/render-wallpaper.sh` renders the wallpaper on Linux (headless Chrome or Chromium,
  ImageMagick) and replaces the Windows script. The glows are radial gradients with a Gaussian
  falloff: a blurred disc left a ring and steps on a near-black ground.

## [2.1.10] - 2026-12-15

### Changed
- Night Light is no longer turned on by the theme: at night it turned whites yellow and blacks
  paper-like. Updating puts back the setting from before the theme turned it on (off for most);
  turn it on under System Settings › Display & Monitor › Night Light if you want it.

## [2.1.9] - 2026-12-15

### Fixed
- The launcher's grid and the separator after it stay over the dock when the bar moves to another
  screen (a monitor plugged in): the launcher measured its place once, and on a screen where the
  panel's own margin differed it drew both 7 px right of the dock until the shell restarted.
- The bar and the dock have square corners: with several screens Plasma left the dock's foot
  rounded, and the desktop showed through it (`radius.panel` 0; it was 10 for the floating bar).

## [2.1.8] - 2026-12-15

### Changed
- The launcher's grid on the bar is bigger (28 px; its dots were 10 px at 16 and read small beside
  the tray), still over the dock's middle.

### Fixed
- The bar's separators are one thickness: at a fractional scale the same 1 px line drew 1 or 2
  screen pixels by where it fell; they now land on whole screen pixels, as thick as the panel's edge.
- The separator after the launcher lies exactly on the dock's edge line (it sat one screen pixel
  past it), and the line before the active app is as far from the desktop dots as from the icon.
- The separator before the tray sits nearer the middle between usage and the tray (33 / 26 screen
  px at 1.8, now 29 / 26).

## [2.1.7] - 2026-12-15

### Changed
- The clock in the bar is only a clock: the marks for open apps under the time and the shelf of
  windows that dropped down on hover are gone, since the dock shows the open apps. A click (or
  `Meta+Space`) opens the month calendar.

## [2.1.6] - 2026-12-15

### Changed
- The launcher is roomier: about 560 x 640, three rows of five pinned apps, and the names on one
  line at 9 pt; long names take a short one on the tiles (VS Code, Writer, Teams…).
- Recent files in the launcher leave out password databases, keys and installers, so a password
  database's name does not show on a shared screen and installers do not push documents down.

### Fixed
- The launcher's recent files start on the content line with everything above them: Yaru draws a
  file 2 px inside its box.

## [2.1.5] - 2026-12-15

### Changed
- Windows move like macOS: they grow in and shrink out, and minimise into their dock icon as a
  genie (KWin's Magic Lamp instead of Squash). `--uninstall` puts the old effects back.
- The splash shows the launcher's icon, Yaru's app grid, instead of the old 2x2 mark.

## [2.1.4] - 2026-12-15

### Changed
- A Teams tray icon of your own follows dark and light when it comes as a pair: `NAME.png` for the
  dark bar and `NAME-light.png` beside it.

- Discover's "important updates" icon in the tray is white like the rest: Yaru's badge with its
  "!", without its amber. A low battery still warns in colour.

### Documented
- A KDE app open during a dark/light switch keeps the old variant's fields (Dolphin's path bar)
  until it restarts: Union's widget style does not reload a changed style while it runs.

### Fixed
- The launcher stays lined up with the dock when the dock is made wider or narrower in its panel
  settings: it reads the dock's width from the screen instead of the width install wrote.

## [2.1.3] - 2026-12-15

### Changed
- The battery always shows in the bar: Plasma hides it behind the arrow while it is plugged in and
  full, which with a charge limit is as soon as it is plugged in. Each tray gets it once; turning it
  back to "Shown when relevant" in the tray's settings stays, and `--uninstall` takes it out.

## [2.1.2] - 2026-12-15

### Changed
- Windows are square: the window frame (KWin's decoration and GTK's client-side windows) has no
  rounded corners any more (`radius.frame` 0 in the palette). Cards, Alt+Tab and the IDE's islands
  keep their 8 px corners.

### Fixed
- The battery in the bar is white while it charges, like every other icon there: Yaru fills a
  charging or plugged-in battery in green. A low battery keeps its red and amber.
- The charging battery has its bolt inside: Yaru draws the bolt beside the battery, which read as
  two icons. It is Yaru's own battery and bolt, the bolt centred and cut out of the charge, so it
  shows at every level; Plasma's fully charged battery on AC is the same, full.

## [2.1.1] - 2026-12-15

### Changed
- The top bar and the dock sit on the screen's edge instead of floating: the floating dock beside
  the floating bar looked like two loose pieces. The bar's previous setting still comes back with
  `--uninstall`; a dock from 2.1.0 moves onto the edge once, after which its floating is yours to set.
- With the dock, the launcher lines up with it: its icon stands over the dock's middle and the line
  after it continues the dock's edge. Without the dock it keeps its square button.
- New screenshots for the README and the System Settings previews, dark and light, with and
  without the dock: the bar and the dock on the edge, the dock at the left.

## [2.1.0] - 2026-12-15

### Changed
- The dock moves to the left edge, like Ubuntu's: a floating bar as long as the screen, always
  there (windows open beside it instead of under it), with the apps at the top and Downloads and the
  trash at the foot. It is the top bar's sibling in every way but its width (52 px, the least that
  gives the apps 32 px icons). No speaker beside an app playing sound. A dock from before moves to
  the left at the next install or theme switch and keeps its pinned apps. The Dock editions'
  preview pictures in System Settings still show the dock at the bottom; new ones are to come.

### Added
- Freelens, Teams for Linux and KeePassXC follow the theme (component `apps`). Freelens gets a
  "My KDE" theme with both variants and the palette's surfaces, editor ground and syntax colours;
  where Freelens fills with the accent (status bar, primary buttons, the active menu row) the text on
  it is the editor ground, which reads at 5:1 or more in every accent. Teams gets a user theme over
  its Fluent colours that follows dark and light. KeePassXC is switched to its Classic theme, which
  draws with the application style. `--uninstall` restores every setting.
- The launcher's apps have a menu: right-click (or the Menu key) on an app in All apps or the
  search results pins it; on a pinned app it unpins it or moves it left or right. Before, a bare
  right-click pinned or unpinned silently, so pinning could not be found. A pinned app shows a small
  pin in the lists, an empty pinned area says how to pin, and more than ten pins scroll.

### Fixed
- The tray's own icons are all Yaru's: the bell, Bluetooth and night light (and Wi-Fi's signal
  steps, flight mode) were Breeze's thin line drawings beside Yaru's, because Plasma asks for them
  under KDE's names (`notification-active`, `network-bluetooth-activated`, `redshift-status-on`...).
- Teams for Linux shows its one-colour tray icon, white on the dark bar and black on the light one,
  instead of its full-colour square, which filled its slot and looked bigger than the rest.

## [2.0.3] - 2026-12-14

### Changed
- GTK notebooks and the JetBrains IDEs' editor tabs follow Konsole's and Dolphin's: the open tab
  filled with the selection tint, no frame; GTK's close x is faint until pointed at.
- The bar has no shadow: when a maximised window docks it, Plasma keeps the shadow, and it lay on
  the window's title bar as a dark band (plainly in light). Popups and tooltips keep theirs,
  softer in light (0.16 instead of 0.42, the palette's `opacity.shadow`).
- The clock drawer's shelf shows an app's windows side by side.

### Fixed
- A long tab title (Dolphin's Downloads) no longer runs up against its icon: the title takes the
  room after the icon instead of being centred over the whole tab.

## [2.0.2] - 2026-12-14

### Changed
- Dolphin's, Kate's and the file dialog's tabs look like Konsole's: the open tab filled with the
  selection tint, no frame and no line under the tab bar, the close x faint until pointed at. The
  tabs are lower (7 px above and below the title instead of 14) and keep a little more room from
  the toolbar's line. GTK and the IDEs keep their tabs for now.
- The clock drawer's shelf has one tile per window: two Dolphins are two tiles, each captioned with
  its title, and the highlighted tile is the window you were in. The marks under the clock stay one
  per app.

### Fixed
- Clicking an app in the clock drawer's shelf did nothing when the app had more than one window
  open: the tile was a group, and Plasma ignores a request to activate a group.

## [2.0.1] - 2026-12-14

### Changed
- Konsole's tabs: the open tab is filled with the selection tint instead of an outlined chip, the
  tab bar has no line under it (the terminal's colour is the edge), tabs are a little lower and the
  close x is faint until pointed at. Dolphin, Kate, GTK and the IDEs keep their tabs for now.

### Fixed
- The bar's battery showed the same plain battery plugged in and on battery: Plasma asks for
  `battery-080-charging` and the like, Yaru draws them as `battery-level-80-charging`. The
  symbolic layer now gives Plasma's names Yaru's level and charging drawings.

## [2.0.0] - 2026-12-14

### Added
- Ubuntu's ten accent colours as themes of their own, dark and light: twenty in System Settings ›
  Global Theme, all installed (orange, Ubuntu's default, blue, magenta, olive, prussiangreen,
  purple, red, sage, wartybrown, yellow). `./install.sh --accent=<name>` picks one from the command
  line; the first install applies dark blue, the choice is remembered, and a switch in System Settings reaches every component.
- A Dock edition of every global theme ("My KDE Dark Blue Dock" beside "My KDE Dark Blue"): forty
  in all. Choosing one in System Settings adds the dock, choosing a plain one takes it away; no
  other panel is touched. `--dock` / `--no-dock` pick the edition from the command line.
- `tools/measure.py`: where each strip of a window starts and ends, measured on a screenshot,
  against the theme's content line (`space.gutter` in the palette).

### Changed
- Every icon is Ubuntu's: the Yaru icon theme from Ubuntu 26.04 (`yaru-theme-icon` 26.04.5.1ubuntu,
  kept in the repository as Ubuntu ships it), in the chosen accent. Yaru's monochrome icons take the
  text colour, as on Ubuntu, also where KDE applications ask for them by their own names; the tray
  and panel take them too. The theme's own icons, app tiles and glyphs are gone.
- The window buttons, Konsole's tab close and the JetBrains title bar draw Yaru's glyphs.
- Fonts: Ubuntu Sans and Ubuntu Sans Mono (Ubuntu 26.04) replace Inter and Geist Mono.
- The accent, links, selection and check boxes follow the chosen accent, worked out from Yaru's own
  colours so they read on the window in both variants.
- Dolphin: each pane has its own path on top of it, lined up with the pane, and the toolbar is a
  commander's button bar (icons only): back, forward, up; new tab, new folder; copy and move to the
  other pane, rename, trash; cut, copy, paste; hidden files, previews, filter; a terminal (Konsole, in
  its own window), split, search, menu. `--uninstall` puts Dolphin's own toolbar back.
- Dolphin's filter, trash, sort and terminal icons and a few more KDE-only names come from Yaru
  too.
- The launcher, the usage popup, Downloads and the trash on the dock line up: titles, search field, section
  labels, list icons, the text at the end of each row and the buttons start and end on one line,
  hover boxes and scroll bars outside it.
- Konsole lines up: the toolbar's first icon, the first tab's title and the terminal text start on
  one line (the profile's terminal margin 14 to 9 px, tab sides 12 to 8 px).
- The window's close button ends with the toolbar under it: the title bar's right edge 8 to 4 px.
- New screenshots for the README and System Settings, and the Dock editions get their own, with
  the dock in the picture.
- Dolphin lines up: the toolbar, the tabs, the path bar, the file list and the status bar start
  on one line on the left and end on one on the right (the list's own side padding is gone, tabs
  and toolbars are a little tighter at the sides).
- The dock starts with Dolphin, Konsole, VS Code (where installed) and System Settings: no browser
  and no text editor.
- Dolphin and System Settings show Ubuntu's own icons, Files and Settings, in the chosen accent,
  everywhere (dock, launcher, task bar, Alt+Tab); they were KDE's dolphin and Breeze's.
- No spinning circle over a dock icon while its app starts (`klaunchrc` `TaskbarButton=false`;
  the pointer still shows the wait). `--uninstall` puts the setting back.
- Dolphin opens with one pane; the toolbar's split button (or `F3`) adds the second.
- No "+" selection toggle on the file or folder under the pointer, in Dolphin and on the desktop.
- The dock's items stand 8 px apart; Downloads and the trash take the same slot as the apps.
- Switching variant or accent restarts the shell once, so the dock and the desktop take the new
  Yaru at once.

### Fixed
- libadwaita apps (GTK4 GNOME tools such as zenity) draw in the palette instead of grey Adwaita,
  with the theme's corners: KDE's GTK colours never reached them. The GTK3 file gets none of it.
- JetBrains IDEs no longer warn "Cannot update plugin" at every start: since 2026.3 they ask where
  a plugin from disk came from, and the install now answers for ours (JetBrains Marketplace, which
  has no plugin of that id, so nothing updates it). `--uninstall` restores the file.
- `--uninstall` puts the JetBrains IDEs' theme settings back: it never did, the backups sit in
  folders whose names start with a dot and the restore step listed them with a pattern that
  skips those.
- A selected file no longer has an accent frame around its tint: the frame marked only the one row
  that also had the keyboard, so two selected rows looked different. It stays on a current row that
  is not selected.
- The lock action (the desktop's right click, KRunner) draws Yaru's monochrome padlock like the
  other session actions, not Ubuntu's orange Settings category icon.
- The launcher's Recent list scrolls; files past the bottom were cut off and out of reach.
- Downloads on the dock: each file sits in the middle of its cell, so the hover box no longer has
  all its room under the name.
- `--doctor` no longer reports a fresh install as out of date or the Plasma style's icons as
  missing: it now counts only the files the build holds, and the empty icon files install puts in
  the style.
- Editable path fields (Dolphin's, the file dialog's) have no edge line of their own: in Dolphin
  it lay on the tab bar's line and the file view's edge.

## [1.2.0] - 2026-12-14

### Changed
- The dock's icons are coloured tiles, each app in a hue of its own with its glyph in white, as dock
  icons are on macOS; nothing is drawn behind them any more, and under the pointer the icon itself
  lights up. Downloads and the trash match the apps at every scale, with even room above and below.
- App icons at 48 px and up (the dock, About dialogs) are the same tiles; smaller ones keep the line
  style.

## [1.1.0] - 2026-12-14

### Added
- An optional dock: `./install.sh --dock` adds a floating, centred panel at the bottom with your
  pinned and open apps, a separator, Downloads and the trash; `--no-dock` takes it away. No other
  panel is touched. It hides while a window covers it and comes back at the bottom edge; its size
  and hiding are Plasma's own panel settings. Every item sits on the same tile.
- Downloads on the dock (`org.mykde.stack`): newest first, as a grid with previews or as a list,
  switched by the buttons in its header and remembered; files open in their default app.
- The trash on the dock (`org.mykde.trash`): opens in Dolphin, empties from its menu after asking.
- The task manager in the theme's own look: each app on a tile, a short line under an open one,
  the active one in the accent.

## [1.0.1] - 2026-12-14

### Fixed
- Switching between dark and light no longer restarts the desktop shell. Each restart kept about
  100 MB of graphics memory in the driver (measured in a VMware guest), so a day of switching filled
  the machine; twelve switches now leave memory where it was. The shell takes the new style without it.
- Window corners at 1.25 and 1.75: a grey line crossed the top corners (light variant) and the bottom
  outline was a smeared band. Every piece of the decoration is now a multiple of 4 px, so it lands on
  whole device pixels; the shadow reaches 2 px further down to keep to that.

## [1.0.0] - 2026-12-13

The first stable release: every surface of Plasma speaks one design language, both variants were
checked live, and `./install.sh --doctor` says after an upgrade what still holds.

### Changed
- Window buttons follow the theme's one hover instead of Firefox's circles: a muted glyph; under the
  pointer a rounded rectangle in the hover fill, wider than tall (36 x 26 px), and the glyph in the
  text colour. Close is no different from minimise and maximise, no red. The same rule reaches tab
  close buttons (Union, Konsole), dock and sub-window title bars, JetBrains' title bar and the
  launcher's lock, sleep and power buttons.

### Fixed
- GTK tabs are rounded chips with room around their label, like every other tab (they were
  square and the label touched the frame).
- Icons on Dolphin's tabs sit level with the label: Qt Widgets tabs drew the icon lower by the
  chip's top inset, which is now 2 px.

## [0.8.2] - 2026-12-13

### Changed
- Folders are Breeze's again, in Dolphin, the file dialog and on the desktop. The monochrome folders
  of sidebars stay ours.

## [0.8.1] - 2026-12-13

### Changed
- File type icons are Breeze's again: the line-style set of 0.8.0 read worse than Breeze's coloured
  documents. Folders the desktop asks for by type keep our folder.

## [0.8.0] - 2026-12-13

### Changed
- Tabs speak one language with the buttons, everywhere: no accent line. The open tab in Plasma's
  popups (calendar, Audio Volume) and in settings dialogs fills like a pressed button; document tabs
  (Dolphin, Kate, Konsole, GTK, VS Code, JetBrains) are chips floating in the tab bar, the open one in
  the view colour with a hairline frame. The marker behind an open bar widget is the same fill, kept
  clear of the bar's edges.
- A changed icon set restarts the shell once: the desktop kept the icons it had drawn.

### Added
- File type icons, drawn in the theme's line style: one page shape with a glyph for the kind (code,
  script, markdown, text, document, spreadsheet, presentation, drawing, image, audio, video, archive,
  package, disc image, database, font, executable, certificate, encrypted, mail, calendar, contact,
  ...). Every file type name Breeze ships maps to one of them, so Dolphin and the desktop no longer
  show Breeze's coloured documents; desktop folders take our folder too. In the light variant their
  fill is opaque, so they read on the desktop's dark wallpaper.
- `./install.sh --doctor`: after a Fedora or Plasma update, checks what of the theme still holds and
  says what to run: Union's CSS format, Aurorae, the settings an install chose, installed files
  against the checkout, Breeze Plasma style parts we do not ship (`src/doctor/breeze-style-unshipped.txt`
  lists the ones left out on purpose), Breeze icons new since the last install, fonts and the
  follower. Changes nothing; exits 1 when something needs attention.

## [0.7.1] - 2026-12-13

### Fixed
- Plasma's menus, combo box lists and tooltips drawn inside a popup, and the bar when it turns
  opaque, asked for `solid/` frames we did not ship and got Breeze's; they get ours. Their
  "shadow" frame drew our popup frame a second time around the first.
- A sweep for Breeze files read while using the desktop found more Breeze icons, now drawn in our
  style: battery levels and charging (with the named levels; the power profile badge on them is
  dropped), media controls, the network popup's disconnect, airplane mode, Wi-Fi and mobile
  toggles, the display layout modes, the laptop, password, eject, globe, download, overflow "⋯",
  busy spinner, error and warning emblems, and a few editor actions (run, code block, table,
  paste in place, encrypted document, preview, window, question).
- The same sweep across System Settings, Dolphin, Konsole, Kate, Ark and Discover: Bluetooth (tray and
  Plasma style), Caps Lock, TV, the read-only and information emblems, new/open/export/import/share
  document, zoom, full screen, bookmark, open link, attachment, Ark's archive actions, sidebar, text
  selection, notifications, help, fingerprint and the other-applications category.

## [0.7.0] - 2026-12-13

### Fixed
- Plasma's check boxes, radio buttons, text fields and scroll bars (popups, the clipboard search,
  applet settings) kept Breeze's shapes; they are drawn as in apps. Breeze's unchecked radio was
  nearly invisible on the dark popup.
- Breeze icons left in Plasma and System Settings are drawn in our line style: the microphone,
  speaker and equalizer in Sound, the weather and power profile (tray list and Power Management),
  the block-sleep moon, the info button, the clipboard's row buttons (run, QR code, edit, star)
  and the dialog icons (information, question, warning, error).
- A second `./install.sh` run copied the JetBrains plugin jar again and reported it written;
  it is copied only when it changed.

## [0.6.0] - 2026-12-13

### Added
- The shell surfaces are part of the live checklist (DESIGN.md §9): notifications and their history,
  the volume and brightness OSD, KRunner, Discover and System Settings pages, in both variants.

### Fixed
- System Settings' Help, Defaults and Apply buttons and search fields' clear buttons used Breeze's
  icons beside ours; they are drawn in our line style.
- Plasma's own switches (Do not disturb, network and Bluetooth toggles) were Breeze's, a big knob
  over a thin track; they now match the switches in apps (`widgets/switch.svg`).
- Breeze icons inside plasmashell: the Plasma style is searched before the icon theme, so Breeze's
  gear, pin, power buttons, clipboard, Vaults, KDE Connect and Disks & Devices icons showed beside
  ours. Every Breeze Plasma style icon we draw is now shipped in ours.
- Our `configure` and `preferences-system` icons were suns (a circle and eight rays, identical to
  brightness): System Settings showed a sun in KRunner and Alt+Tab. Both are a gear.
- KRunner's clear button was Breeze's filled backspace; it is drawn in our line style.
- New icons: Do not disturb (a struck bell), pin and unpin, Vaults, the Wayland to X11 Video Bridge.

## [0.5.0] - 2026-12-13

### Added
- Flatpak apps follow the theme. KDE Flatpaks (KDE runtime) get the application style in their own
  data folder, checked against their runtime's Union; GTK Flatpaks get a read-only grant of
  `gtk-3.0` and `gtk-4.0` in the user's global Flatpak override, so they take the colours and our
  layer instead of plain light Breeze. Both variants follow; uninstall removes only what was added.
- Motion audited: every animation of ours uses Plasma's durations; nothing blinks (DESIGN.md §9).
- Two screens at different scales (1.0 and 1.75) checked: corners, outline and buttons hold, the
  wallpaper fills both (DESIGN.md §9; how to test in the skill).
- `check.py` checks the status colours with Night Light on (4500 K, Plasma's default): they stay at
  least 20 delta E apart and 3:1 on the window in both variants.

### Fixed
- The keyboard focus ring was the accent at 35 %, 1.6-1.8:1 against the window: on check boxes it
  was nearly invisible. It is now a palette token, `state.focus` (80 %), held to WCAG 2.2's 3:1 by
  `check.py` in both variants, and used by Union and the GTK layer alike.
- Focused tool buttons (file dialog, Dolphin's toolbar) showed only a soft fill, the same as the
  checked view buttons beside them; they now draw the focus ring.

## [0.4.0] - 2026-12-13

### Added
- Session icons in the theme's line style for the login, lock and logout screens: sleep, restart,
  shut down, log out, lock, switch user, another user and cancel.
- GTK apps: a layer over Breeze GTK (`src/gtk/`, component `gtk`) in the theme's own language:
  control corners, hover without an outline, tabs like the Qt ones, checked buttons in the
  selection tint, and GTK4 title buttons that are our decoration's instead of Breeze's chevrons.
  It is a marked block in `~/.config/gtk-{3,4}.0/gtk.css`; the follower switches it with the
  variant and `--uninstall` takes it out.
- Icons: Discover's categories (development, education, games, internet, multimedia, office,
  science, system, utilities) in the theme's line style, and KCalc, KRunner and Audio Volume in the
  Shortcuts list take our calculator, search and sound icons instead of Breeze's colour ones.

### Changed
- JetBrains IDEs: the title bar they draw themselves matches the theme's window decoration: our
  minimize, maximize and close buttons (hover circle, soft pink close) instead of JetBrains' Breeze
  look-alikes, and one window colour instead of the per-project gradient.
- VS Code: the install also sets `window.titleBarStyle` to `native`, so KDE draws its title bar with
  the theme's decoration; `--uninstall` restores the previous value.

### Fixed
- In the light variant the logout screen's labels and icons were dark on its black backdrop. The
  Complementary colour set is now dark in both variants (as in Breeze Light) and the Plasma style
  declares `X-Plasma-API`, without which that screen ignored the set. The light lock screen now
  shows light text on the unbrightened wallpaper, as the dark one does.
- The window shadow had a lighter notch at each bottom corner, where the side's falloff met the
  corner's round one a few pixels too early (seen at scales 1.0 and 2.0). The side falloff now runs
  down to the corner's centre.
- Dolphin's "Close" (split view) button showed Breeze's icon with a red cross; `view-left-close` and
  `view-right-close` are now drawn in the theme's line style.
Found by installing on a new, empty account exactly as the README says, then uninstalling:
- The Konsole step failed when no Konsole was running (a fresh login): an empty search counted
  as an error.
- A new user's first Dolphin still had Dolphin's own toolbar and the places panel; they changed
  only after a second install run. The install now starts Dolphin once, off screen, so the files it
  edits exist and the first window is already ours.
- `--uninstall` left empty settings files (`katerc`, `plasmarc`, `krunnerrc`...), an empty
  `~/.local/share/my-kde` and a VS Code `settings.json` holding `{}`; they are removed now.
- The window-button icons (`window-close` and friends) are drawn in the muted tone of the title
  bar's own buttons: Plasma's notification close button was full white and looked bolder.
- KRunner's current row and the rows of Plasma's lists (clipboard, notifications, networks) no
  longer have Breeze's accent outline: the Plasma style ships its own `widgets/viewitem.svg`, the
  selection tint alone with the control corners.
- After a switch between dark and light, a file dialog could open with black fields and
  invisible text in the light variant: applications still running cached the new style with the
  old palette. The install and the follower clear that cache once more when everything settled.

## [0.3.0] - 2026-12-12

### Added
- `check.py` checks that the status colours differ in lightness (6 L*), also under simulated
  protanopia and deuteranopia.
- Application icons in the theme's duotone line style for 49 KDE apps (Dolphin, Konsole, Kate, KWrite,
  Discover, System Monitor, Okular, Gwenview, Spectacle, Ark, the PIM suite, games and more), so
  KRunner, Alt+Tab and Discover list them in one style. Third-party apps keep their own logos.
- Info Center icons in the same style: every module in its sidebar (CPU, memory, audio, network,
  disks, SMART, sensors, USB, graphics, KWin, Samba), through the device icons they use
  (`video-display`, `battery`, `memory`, `cpu`, `drive-multidisk`, `drive-harddisk`...). Wayland and
  X.Org keep their logos.
- Usage widget on the bar (`org.mykde.sysmon`): CPU, memory and network rates, with graphs of the last
  three minutes in its popup, read from Plasma's own sensors.
- Plasma style `widgets/button.svg`: buttons in Plasma popups (the launcher's "All apps", tray popups,
  the usage popup) hover with the theme's soft fill instead of Breeze's outline.
- `docs/DESIGN.md`: the design system and the quality checklist.
- The desktop follows a theme switch made anywhere (System Settings › Global Theme, Plasma's
  light/dark switch), not only `./install.sh --light` / `--dark`: a small `systemd --user` unit
  (`follow` component) applies what the Global Theme page cannot: the application style, the colour
  scheme, Konsole (open terminals too), Kate, KWrite and VS Code.
- Plasma style progress bars (`widgets/bar_meter_*.svg`): the volume and brightness OSD and Plasma's
  progress bars fill with the accent.
- JetBrains theme (`jetbrains` component): a plugin with "My KDE Dark" and "My KDE Light" for every
  JetBrains IDE that has run (PyCharm, RustRover, IntelliJ IDEA...; Flatpak too), built on Islands
  with the palette's colours and Kate's syntax colours for the editor and console. The install selects
  it and the IDE follows Plasma's dark/light switch; no other IDE setting is changed, and
  `--uninstall` restores the previous theme. Tested with PyCharm 2026.3 and RustRover 2026.3.
- Global Theme previews: System Settings shows the theme's own screenshots instead of Breeze's.
- Separator widget (`org.mykde.separator`) between the launcher and the desktop dots, and between
  usage and the tray. Both new widgets reach the bar with `./install.sh --layout`.

### Changed
- One hover look across the theme, from two new palette tokens (`state.hover`, `state.press`): Union,
  Plasma's buttons, the bar widgets, the launcher, Konsole tabs and Alt+Tab.
- Icon-only buttons in apps are rounded squares like every other control, not circles.
- The launcher shows the selection tint only for keyboard choice; the pointer gets the neutral lift.
- Themes show as "My KDE Dark" and "My KDE Light" in System Settings, Kate and VS Code (were "my-kde"
  and "my-kde Light"); what both variants share (Alt+Tab, the wallpaper, the VS Code extension) is
  "My KDE". Package ids stay `my-kde` and `my-kde-light`.
- Squarer corners everywhere, from one radius scale in the palette (`popup` 10, `panel` 10, `window` 8,
  `tooltip` 6, `control` 6, `small` 4, `tiny` 3). About 30 hand-written corners in the application
  style, the bar widgets, Alt+Tab and Konsole's tabs now take their value from it.
- Status colours spread in lightness, same hues (dark `#36c888` `#feca6e` `#f15e5f`, light `#20905c`
  `#8f5c0c` `#a11620`), so positive, neutral and negative stay apart for red-green colour blindness.
- The launcher's System Settings tile reads "Settings": the full name was cut off.
- Light variant: the bar is nearly opaque (0.92) and its desktop dots are darker, so the launcher
  and the dots read as clearly as in the dark variant.

### Fixed
- Choosing My KDE Dark or Light in System Settings › Global Theme reset the desktop wallpaper and the
  lock screen to Fedora's default: the look-and-feel packages now name the Bloom wallpaper.
- After a variant switch the desktop's right-click menu (and every plasmashell menu) kept the other
  variant's style under the new colours, so the light variant showed a dark menu with dark text.
  Union's compiled-style cache is cleared and the shell restarted once at the end of a switch.
- Open terminals kept the old variant's colours after a switch; they change with it now.
- The volume/brightness OSD and Plasma's progress bars filled with the quiet selection tint (Breeze's
  `Highlight`), barely visible; they use the accent now.
- `install.sh` run from a shell without a session (ssh, a TTY) made `plasmashell --version` abort, and
  Plasma showed a "plasmashell crashed" notification; the version check now runs offscreen.
- After `--light` / `--dark` the launcher button could keep the other variant's cached icon (a pale
  blue on the light bar); its colour now comes from the theme at run time.
- None of the 52 variables our application style sets reached Breeze's own rules: Union keeps the first
  definition of a variable, and ours came after Breeze's. They now live in `tokens.css`, imported before
  Breeze. Visible results: thin scrollbars in QtQuick apps (Info Center, System Settings), 30 px tabs,
  and our values for cards, frames, menus and tab lines wherever Breeze drew them.

## [0.2.0] - 2026-12-12

### Added
- VS Code theme (`vscode` component): "my-kde" and "my-kde Light", generated from the palette with the
  same syntax colours as Kate. Installed as an extension into VS Code, VS Code Insiders or VSCodium,
  whichever is present, and selected when `settings.json` is plain JSON; uninstall restores the old
  theme.
- New wallpaper, "Bloom": deeply blurred fields of blue, cobalt, violet and teal on slate, drawn from
  the palette and rendered at 3840x2160 (`tools/render-wallpaper.ps1`). One picture for the desktop
  and the lock screen, in both variants; `check.py` fails when the palette and the picture differ.
  It replaces the Charger photo, its lock screen copy and `tools/prepare-wallpaper.ps1`.
- Night Light is turned on (Plasma's own schedule); uninstall puts back the setting you had.
- `tools/check.py` checks contrast in both variants: body text at least 7:1 and at most 16:1 (no
  glare), secondary text, links and the accent at least 4.5:1, status colours at least 3:1, terminal
  colours on the terminal ground.
- Light variant, "Ion Mist" (`./install.sh --light`, `--dark` back): a soft light grey with the same
  blue accent, never pure white. Colour scheme, Plasma style, window decoration, application style,
  icons, Konsole, Kate and a global theme of its own; the bar's widgets and Alt+Tab follow whichever
  is active.
- Application style: own CSS for Union (Plasma 6.8's style engine), layered on its Breeze style, for
  Qt Widgets and Qt Quick apps alike.
- Login screen for Plasma Login Manager (`./install.sh --system`), with backup and
  `--uninstall --system`.
- Font rendering for a dark screen (greyscale anti-aliasing, slight hinting) through fontconfig.
- `tools/check.py` (static checks), `tools/preview/` (control preview) and CI.
- Own launcher on the bar's grid button and on Meta: search first (apps, files, settings), pinned apps,
  recent files, all apps, user and power; line glyphs instead of colour icons. Replaces Kickoff in the
  `--layout` panel.
- Alt+Tab window switcher: live window previews in a row, the chosen one ringed in the accent.
- System Settings icons: every category and module in the sidebar draws with a duotone line icon in
  the palette instead of Breeze's colour icons.
- More app glyphs for the launcher, Alt+Tab and the shelf (calendar, contacts, feeds, archives,
  calculator, games, keys, help, cameras, remote desktop, spreadsheets, slides and more); Alt+Tab picks
  the glyph from the app part of the window title only.
- Apps that draw their own title bar (Firefox, GTK header bars) get the same minimise, maximise and
  close glyphs as our window decoration, through the icon theme.
- Line icons for the common toolbar actions (back, forward, up, home, view modes, split, find, menu,
  copy, paste, new tab, undo, redo, save, delete, refresh, configure) instead of Breeze's.
- Dolphin as a developer's commander (`dolphin` component): two panes, a details list in the monospace
  face with permissions, dot files, git state, an editable path, no side panel (places on F9, without Remote and Recent), the
  view choices in the ☰ menu instead of a split button, an up button next to back and forward, a terminal on F4 (closed until asked for), and F5 copy /
  F6 move / F7 new folder / F8 trash / Tab other pane. Uninstall puts back only what it changed.
- "Get New…" store buttons are hidden (KDE kiosk `ghns=false`); uninstall restores them.

### Changed
- Light palette: the accent, muted text, visited links and terminal colours are a touch darker, and
  the dark terminal's bright black a touch lighter, to pass the contrast check.
- Dolphin leaves the folder size cell empty instead of counting items: the count arrived after the
  column was sized and was cut off ("37 ite…").
- The top bar floats: a gap on the left, right and top, rounded corners, a soft shadow; it docks when
  a window is maximised.
- Window buttons, tab close buttons (apps and Konsole), dock title bar buttons and the launcher's icon
  buttons look like Firefox's: a muted glyph, a solid circle
  with a dark glyph on hover, a soft pink one for close.
- The window title sits in the middle of the title bar.
- Toolbar buttons with a long-press menu (back, forward) no longer show the small arrow under them;
  icon-only toolbar buttons are round.
- The clock stays vertically centred; the window marks rest on the pill's lower edge.
- Document and Konsole tabs are a medium height.
- One 24-hour clock: the time format (`LC_TIME` only) is set to `en_GB.UTF-8`, so the lock and login
  screens show 24-hour time like the bar.
- Alt+Space opens KRunner in the middle of the screen, as the command palette.
- The mouse pointer stays Breeze's: the theme's own cursors were dropped, and an install that had
  them is switched back.

- Dolphin's status bar runs across the bottom of each pane instead of floating as a small box over
  the view's corner.

### Fixed
- An updated wallpaper shows at once: Plasma kept showing the cached picture when the same package
  was applied again.
- Dolphin's view settings (details, zoom, folders first, dot files) apply again: Dolphin 24.05 and
  later keep them in an extended attribute and ignore the old `.directory` file.
- Light variant: the bar and popups no longer show grey squares in their corners (the shadow showed
  through the translucent frame).
- Choosing the global theme in System Settings no longer switches windows and apps back to Breeze: its
  defaults now name the Aurorae decoration and Union.

## [0.1.0]

### Added
- Palette "Ion" and the generators: colour scheme, Plasma style, Aurorae decoration, icons, Konsole,
  Kate, wallpaper, look-and-feel with splash, and the top bar widgets.
- `install.sh`: one command for install and update, `--dry-run`, `--uninstall` with restored settings.
