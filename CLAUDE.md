# my-kde

The user's own KDE Plasma 6 theme: **written end to end in this repo, installed by one script and updated by
the same script.** The goal is not a setup stitched together from downloaded parts, but one coherent whole
where every surface (colors, panels, window decorations, icons, lock screen, login screen, terminal,
editor, wallpaper) comes from the same design language.

KDE-specific technical detail (file formats, paths, `plasma-apply-*` commands, caches, pitfalls) lives in the
project skill: `.claude/skills/kde-plasma-theme/SKILL.md`. Read it before touching a component.

## Hard rules

- **Everything is written in English**: code, comments, file names, docs, README, commit messages, this file.
- **No external dependencies.** No store themes (`Get New…`, KNewStuff), no Kvantum, no Latte, no third-party
  plasmoids or KWin scripts, no `pip install`, no `npm`. Allowed: what Plasma 6 ships (`kwriteconfig6`,
  `kreadconfig6`, `plasma-apply-*`, `kpackagetool6`, `qdbus6`), bash, coreutils and `python3` with the
  **standard library only**. If a component needs compiling (a C++ Qt style, a KDecoration plugin), that is
  an explicit decision to ask the user about, and the build tools get listed in the README. Ubuntu's own
  data the user chose (Yaru icons, Ubuntu fonts) is kept **in the repository** as Ubuntu ships it
  (`src/yaru/`, `src/fonts/`), never downloaded at install time (the user's rule, 2026-12-14).
- **Single source of truth: the palette.** Colors (and design tokens such as radius, spacing, opacity,
  fonts) are defined only under `palette/`. The `.colors` scheme, Konsole, Kate, the Plasma style `colors`
  file, SVGs, Aurorae, the login screen and the lock screen are **generated** from it; no color is hand-written into a
  generated file. A color written by hand in two places is a bug.
- **Install is idempotent.** `install.sh` gives the same result however many times it runs; first install
  and update are the same command. It writes changed files, clears the relevant caches and reloads the
  affected component. Every file it writes goes into a manifest; `--uninstall` removes only what the
  manifest lists and restores the user's previous settings (values from `kdeglobals`, `kwinrc`,
  `plasmarc`… backed up before the first install).
- **User space first.** Everything installs under `~/.local/share` and `~/.config`. The only thing that
  needs root is the login screen (Plasma Login Manager: `/usr/local/share`, the greeter's config in
  `/var/lib/plasmalogin/.config`, `/etc/plasmalogin.conf`): it is a separate step (`--system`), asks for
  `sudo` explicitly, backs up to `/var/lib/my-kde`, and the user install works fully without it.
- **Never touch the panel layout unasked.** `plasma-apply-lookandfeel --resetLayout` or an `evaluateScript`
  layout wipes the user's panels; it only runs with the `--layout` flag, after a warning and a backup.
- **The lock screen can lock the user out.** A broken `LockScreen.qml` makes the session impossible to
  unlock. Lock screen changes are tried with `kscreenlocker_greet --testing` before installing; the recovery
  path (`loginctl unlock-session` from another TTY) is written in the README.
- **Verification happens on the machine.** Since 2026-12-15 development happens on the Fedora machine the
  theme runs on (before that on Windows, with a test VM). Static checks: `bash -n`, `shellcheck` (if
  present) and `python3 tools/check.py` (compiles, builds twice, parses every output); CI runs the same.
  Something is "working" only after it was installed and looked at in Plasma; if it was not, say so. The
  machine is the user's own: their screen shows private work, so screenshots are cropped to the surface
  being checked, and their apps are not closed or rearranged.
- **The repository is public** (github.com/dogusp/my-kde). Nothing private goes into it: no host
  names, IPs, paths from the developer's machine, credentials or work information.
  Check the diff for these before every commit.

## Architecture

```
palette/              design tokens (colors, dark/light variants), the single source of truth
src/<component>/      templates and hand-written sources (SVG, QML, INI templates)
tools/build.py        palette + templates -> build/ (stdlib python3, deterministic output)
docs/DESIGN.md        the design system: tokens, states, shapes, checklist
tools/check.py        static checks (also CI): palette, no hand-written colour, deterministic build, outputs parse
tools/measure.py      where each strip of a screenshot starts and ends, against space.gutter (alignment)
tools/preview/        a QML window showing every control; run in Plasma, see README "Development"
tools/ion.py          Ion, the icon set: build, check, measure, preview (docs/ion/*.png)
tools/release.sh      prepare / publish a release (see Releasing)
build/                generated, install-ready packages (not in git)
install.sh            build/ -> system: install, update, uninstall, single component
```

Components and where they install (details in the skill):

| Component | Target |
| --- | --- |
| Color scheme | `~/.local/share/color-schemes/` |
| Plasma style (panel, popup, tooltip SVGs) | `~/.local/share/plasma/desktoptheme/` |
| Window decoration (Aurorae, SVG) | `~/.local/share/aurorae/themes/` |
| Application style (CSS for Union, layered on its Breeze style; KDE Flatpaks get a copy) | `~/.local/share/union/styles/`, `~/.var/app/<id>/data/union/styles/` |
| Global theme (L&F: splash, defaults, panel layout) | `~/.local/share/plasma/look-and-feel/` |
| Icons (Ion, our own set from `src/ion/` via `tools/ion.py`, both variants; under it Ubuntu's Yaru 26.04 from `src/yaru/` and the `my-kde-symbolic` layer; one index theme per variant) | `~/.local/share/icons/` |
| Mouse pointer (ful1e5's "macOS" cursors from `src/cursors/`, unchanged, as `my-kde-macos`; chosen once) | `~/.icons/my-kde-macos/` |
| GTK layer (over Breeze GTK, both variants; libadwaita colours and corners in the GTK4 file only; the active one between markers; Flatpaks get a read-only grant) | `~/.local/share/my-kde/gtk/`, `~/.config/gtk-{3,4}.0/gtk.css`, `~/.local/share/flatpak/overrides/global` |
| Konsole colors + profile (and its window without toolbars) | `~/.local/share/konsole/`, `~/.local/share/kxmlgui5/konsole/` |
| Kate/KWrite color theme | `~/.local/share/org.kde.syntax-highlighting/themes/` |
| VS Code color theme (an extension; only if VS Code, Insiders or VSCodium is installed) | the editor's extensions folder via `--install-extension`, `workbench.colorTheme` and `window.titleBarStyle` in its `settings.json` |
| Wallpaper | `~/.local/share/wallpapers/` |
| Window switcher (Alt+Tab, QML) | `~/.local/share/kwin/tabbox/` |
| Dolphin commander (settings and shortcuts; the sidebar's style sheet and how Dolphin starts with it) | `~/.config/dolphinrc`, `~/.local/share/dolphin/view_properties/global/`, `~/.local/share/kxmlgui5/dolphin/`, `~/.local/share/user-places.xbel`, `~/.local/state/dolphinstaterc`, `~/.local/share/my-kde/dolphin/`, `~/.local/share/applications/org.kde.dolphin.desktop`, `~/.config/systemd/user/plasma-dolphin.service.d/` |
| Own plasmoids and KWin scripts/effects | via `kpackagetool6` |
| JetBrains color theme (a plugin jar; only for IDEs that have run once, Flatpak too) | `~/.local/share/JetBrains/<IDE>/my-kde-theme.jar`, `laf.xml`, `colors.scheme.xml` and our line in `pluginUpdateSources.xml` in the IDE's `options/` |
| Other apps (Freelens theme, Teams for Linux theme, KeePassXC in our colours on Breeze's style, Firefox's and Chrome's window buttons; each only if installed) | `~/.local/share/my-kde/apps/`, `~/.config/Freelens/themes/my-kde.yaml` + `lens-user-store.json`, Teams' `themes/my-kde/` + `config.json` (Flatpak too), `[GUI] ApplicationTheme` in `keepassxc.ini`, its menu entry with `-style breeze` in `~/.local/share/applications/`, a marked block in each Firefox profile's `chrome/userChrome.css` and `user.js`, `extensions.theme.system_theme` in each Chrome or Chromium profile's `Preferences` |
| Follower (a `systemd --user` path unit: a theme switch in System Settings reaches every component) | `~/.local/share/my-kde/follow/`, `~/.config/systemd/user/my-kde-follow.{path,service}` |
| Login screen (root, `--system`): Plasma Login Manager, our installed files copied system-wide + greeter settings | `/usr/local/share/`, `/var/lib/plasmalogin/.config/`, `/etc/plasmalogin.conf` |

The application style is **our own CSS for Union**, Plasma's data-driven style engine (package
`plasma-union`, Plasma 6.8+). It imports Union's Breeze style and overrides it, so every Breeze rule we
did not rewrite still draws, but in palette colours; the goal is that no control reads as Breeze. It
covers QtWidgets and QtQuick apps alike. If Union is missing or its CSS input version changed, install
falls back to Breeze + our colour scheme with a warning. GTK apps get the colour scheme through Breeze
GTK and our layer over it (`src/gtk/gtk.css`: corners, hover, focus, tabs, GTK4 title buttons).

## `install.sh` contract

```
./install.sh                    build + install/update all user components + apply
./install.sh colors aurorae     only the named components
./install.sh --dry-run          show what would be written and which commands would run, touch nothing
./install.sh --no-apply         install files, do not change the active theme
./install.sh --light            switch to the light variant (--dark back); remembered
./install.sh --task-bar         add the task bar at the bottom (--no-task-bar removes it)
./install.sh --system           login screen (asks for sudo)
./install.sh --layout           also apply the panel layout (with a warning and a backup)
./install.sh --uninstall        remove manifest entries, restore backed-up settings
./install.sh --doctor           after an update: check what still holds, change nothing, exit 1 on findings
```

- `set -euo pipefail`; each step prints one line saying what it does; an error names its component.
- Preflight: is this Plasma 6 (`plasmashell --version`), are the required commands present; if not, exit
  with a clear message.
- Targets Wayland on Fedora; build-time tools that are not installed by default are checked in preflight
  and named with their `dnf` package (none so far).

## Working conventions

- Line endings are LF (`.gitattributes`).
- Visual decisions (palette, corner radius, transparency, animation feel) belong to the user: propose,
  show options, never settle the main direction without approval. Once made, a decision is recorded with
  its date under **Design decisions** below.
- **`docs/DESIGN.md` is the design system**: tokens, interaction states (hover, pressed, selected,
  focus), shapes, colour use, per-surface notes, known Plasma limits and the quality checklist. Read it
  before any visual work; when a decision below changes a rule, update that file in the same change.
- **Quality is checked live.** A visual change is done only after the checklist in `docs/DESIGN.md`
  §9 ran in Plasma in both variants: at least a hover sweep of the changed controls *and their
  neighbours*, compared side by side. When the user corrects one place, look for the same pattern in
  the whole theme.
- Adding a component means: `src/<component>/`, a generator in `tools/build.py`, install/apply/uninstall
  steps in `install.sh`, a row in the table above. All four together, otherwise the component is
  incomplete.

## Releasing

Every release goes through `tools/release.sh`, so no step is forgotten and none is done by hand:

1. While working, every change gets its line under `## [Unreleased]` in `CHANGELOG.md` (Added,
   Changed, Fixed), in the same commit-to-be as the change. A release with an empty Unreleased
   section is refused.
2. Before releasing, look for what else went stale: the README (Icons, Tested apps and its table,
   the component table, "Under the hood"), `docs/DESIGN.md` and this file's decisions. The icon
   previews need nothing by hand: `prepare` draws them again.
3. `tools/release.sh prepare X.Y.Z`: Ion's check, the README's icon previews, the palette's
   `version`, the changelog's date, `check.py`, `bash -n`, shellcheck (where installed), the
   doctor on this machine, `git add -A` and the private scan. It stops before committing and shows
   the staged files and the release notes. Read both.
4. Committing and pushing are asked for each time (the user's rule). With a yes:
   `tools/release.sh publish X.Y.Z "Title"` commits `Release X.Y.Z: Title` with the changelog's
   section as its body and no trailers, tags `vX.Y.Z`, pushes main and the tag and makes the GitHub
   release from the same section.
5. Afterwards `./install.sh` on the machine, so what was released is what runs; say whether
   `./install.sh --system` (the login screen's copy) is due.

The private scan reads the machine's own traces (home, user, host, private addresses, e-mail) and
the patterns in `~/.config/my-kde/private-patterns`, which stays out of the repository: the words
in it are the private ones. A match stops the release; never work round it, take the trace out.
Versions: the patch number for fixes and redrawn icons, the minor one for a new component or a
visible change of direction.

## Design decisions

- **Name: `my-kde`** (2026-12-10; 2026-12-12 the shown names became "My KDE Dark" and "My KDE Light",
  "My KDE" for shared packages, ids unchanged; 2026-12-14 they carry the accent: "My KDE Dark Blue"). Used as the package name for every component (`my-kde.colors`,
  `desktoptheme/my-kde`, `aurorae/themes/my-kde`, ...); the look-and-feel id is
  `org.mykde.desktop`.
- **Target: Fedora 45 KDE Plasma Edition** (2026-12-10). Wayland only; X11 is not a target. Fedora specifics
  are in the skill's "Fedora" section.
- **macOS's look, dark and light** (2026-12-21, the user: "the colours macOS uses in its dark and
  light themes, everywhere in my KDE theme, the bar included", and macOS's glass; picked on four
  questions: macOS's colours with our readability checks, macOS's eight accents, macOS's selection,
  glass on the bar, Plasma's surfaces, app menus and Konsole). Supersedes the Ion palette, Ion Mist,
  Ubuntu's accents, the dark-tint selection, the lighter header and the status colours below.
  - **Colours** from Apple's system colours (NSColor, HIG 2025): neutral greys, no blue cast. Dark
    `bg0 #282828` (bar), `bg1 #323232` (window, and the header: macOS's title bar is the window),
    `bg2 #1e1e1e` (view), `raised #383838` (menus, popups), `fg #e0e0e0`, `muted #a6a6a6`; light
    `bg0 #e3e3e3`, `bg1 #ececec`, `bg2 #ffffff` (views are white, as macOS's; Ion Mist's "never
    pure white" is gone), `raised #fafafa`, `fg #242424`. Status: dark `#55d976 #ffde33 #ff7577`,
    light `#207a37 #685200 #7d1b1e` (Apple's hues, moved until they read as text, 4.5:1 on the
    window, the view and popups, and stay 6 L* apart for colour-blind readers; 2026-12-21 after a
    live check, when the light green read 3.58 in Dolphin's git states: the light yellow is a dark
    ochre and the light red a dark crimson, the dark red a lighter one). The terminal's greys are
    neutral too; its other ANSI colours are unchanged.
  - **Accents: macOS's eight** (blue by default, purple, pink, red, orange, yellow, green,
    graphite), each with Apple's dark and light value (`palette.accents.colors`). Ubuntu's ten are
    retired (`accents.retired`): install removes their files, and a remembered one falls back to
    blue. Yaru's icons still stand under Ion: each accent names the Yaru theme nearest it
    (`accents.yaru`: pink on magenta, green on olive, graphite on sage). **System Settings' accent
    swatches pick ours** (2026-12-21, the user, option A: "turn the pick into our accent"): KDE's
    ten swatches map by a fixed table onto the eight (its pink-red is our pink, its red our red, its
    orange our orange…), any other colour by OKLCH hue (grey under chroma 0.05 is graphite), and
    "from the wallpaper" is graphite (Obsidian has no hue). The follower deletes `AccentColor`
    and switches the global theme, so the icons, the bar and the apps follow; a guard stops after
    three switches in a minute. Declined: leaving KDE's tint over our scheme (only Qt apps took it).
  - **Selection as macOS's**: a selected row is the accent darkened in OKLCH (chroma kept, as
    Apple does) until white reads on it (6.27:1 dark, 5.37:1 light: Apple's own selected-content
    blues), grey while its window is unfocused; selected text is a light tint of the accent (Apple's
    `selectedTextBackgroundColor` formula); quiet states (checked buttons, tabs, Plasma's
    highlights) take `tint`. The dark blue row comes out `#0161ae`, a shade duller than Apple's
    `#0059d1`: Apple's hue leaves sRGB when darkened that far.
  - **Glass, always**: the bar and Plasma's popups are translucent and blurred all the time, as
    macOS's menu bar (the Plasma style turns `AdaptiveTransparency` off: with it the bar went opaque
    under a maximised window, and Plasma then drew its popups solid, so the glass never showed).
    **Dark popups at 0.90** (2026-12-23, the user, after an end-to-end review; 0.74 before): over a
    white page the text read 4.0:1 and secondary text 2.2:1; `check.py` now measures the glass.
    Konsole is translucent with blur. **The light glass is frosted** (2026-12-21, the user, after a
    live check: KRunner and the Control Center showed the windows behind them as red and green
    stains, the light terminal the wallpaper as smudges): light popups at 0.94, the light terminal
    opaque; the dark variant is unchanged. **App menus cannot be glass**: Union has no blur or
    translucency (checked in its libraries), so they stay solid in the `raised` tone.
- **Controls in the light variant, as macOS's** (2026-12-21, the user picked each after a live check:
  "some things do not show, they glare"). The thumbs of switches, sliders and dials are white, as
  macOS's, over their soft shadow (in the text colour they read as the dark variant turned
  inside out); unchecked check boxes and radios are white wells parted from the window by a soft
  shadow (`opacity.well_shadow`, never an edge line), where the grey wells read 1.2 to 1.5:1; a
  switch that is off is a mid-grey pill. The marks on the control blue are white in both
  variants. Palette roles `knob`, `knob_hover`, `well`, `well_hover`, `track`; the dark variant
  keeps its look. A disabled button is quieter than a live one (it was the view's white). The
  views stay white (asked, the user kept macOS's).
- **Icons are judged in both variants, on every ground** (2026-12-21, the user: "our icons must be
  weighed against the light and the dark theme too; it should be a standard"). The app frame read
  1.02:1 on the light window and 1.06:1 on the dark bar, parted from them only by its glass edge.
  Picked by the user: **a soft shadow under the frame, as macOS's icons** (`icons.shadow`; stacked
  rings, no filter, two units down), for which the canvas keeps a 6-unit margin round the frame
  (the user chose it over keeping "zero to zero": the frame is now about 90 % of the icon's size);
  **a light graphite rim on the dark frame** (`icons.graphite.rim`, was near black), because a
  shadow cannot part a dark frame from Dolphin's near-black list (1.16:1, now 1.3 at least); and
  all three parts of the standard: `tools/ion.py check` measures every ground of both variants (the
  bar, the window, a view, a popup) and fails below `icons.shadow.min_separation` for app frames and
  `min_glyph` 3:1 for every colour a symbolic icon takes, with every accent; `tools/ion.py grounds`
  draws every icon on the four grounds at 16, 24 and 32 px for the eye in every round and release
  (`release.sh prepare` makes them); and before a release the bar and the Control Center are looked
  at live in both variants (docs/DESIGN.md §9).
- **The battery as macOS's** (2026-12-21, the user: the green battery looked amateur, "white, but
  professional"): a quiet outline, the charge in the text colour, red only at 10 % and below; the
  charging bolt sits inside the case and the charge is cut round it as geometry (a full charge only
  in the bolt's shape). The cut was a stroke in the scheme's background before, a dark patch on the
  glass bar.
- **The system menu, as macOS's Apple menu** (2026-12-21, the user, with a picture of it: "in our
  theme's look"). The mark at the bar's left opens About This Computer (Info Center), System
  Settings…, Discover…, Recent Items (opened in place, so the whole menu stays glass), Force Quit…,
  Sleep, Restart…, Shut Down…, Lock Screen and Log Out; Alt+F1 too. The launcher panel (search,
  pins, recent files) is gone entirely (the user's choice): apps are found with Meta, in Overview.
  **Force Quit** is a window of our own, as macOS's (the user's choice): the running apps, a row
  each, killed with SIGKILL after a question that names the apps sharing the process (a browser and
  its web apps are one process). **The mark** is our own, drawn in Ion (option A of six the user
  was shown): an orbit with an ion on it, the palette's and the icon set's name; the splash shows
  it too. The widget's id stays `org.mykde.launcher`, so existing bars keep it.
- **No dock** (2026-12-21, the user: "no dock option in the theme any more, we remove it
  entirely"). The dock, its forty editions, its Downloads stack and trash widgets and the framed
  launcher icon are gone; `--dock` stops with a message. Install takes an existing dock away once
  (`src/retired/dock-remove.js`) and removes its files from the manifest. Everything about the
  dock below is history.
- **A task bar at the bottom** (2026-12-23, the user: "a tray at the bottom where I see the open programs
  and click them", then "as tall as the top bar and exactly its design, not icons but wide, side by
  side"; option A of three designs, a box each; every window its own box). `org.mykde.tasks`, our own
  widget over Plasma's task model: the clock's pill per window, the one in use stronger, at most
  200 px wide. Always shown, as long as the screen. Not the dock back: no pins, no launcher, no
  Downloads or trash. Layouts bring it; existing panels only get it with `--task-bar`.
- **Icons on the neutral palette** (2026-12-23, the user, option B of three): frames and materials lost
  the Ion palette's blue cast (same lightness), the ions are Apple's system colours, and **folders
  follow the accent** (each variant's icon theme holds its folders, and every longer name of Ion beside
  them: KDE shortens a missing name inside a theme before it asks the parents, so `user-home-symbolic`
  had become the folder and `folder-red` the plain one). **Status icons are one colour**
  (the user: "single colour, white"); the Control Center's blue circles stay, blue means on.
- **Fields, one control blue, chips** (2026-12-23, the user, all four offered): text fields are white in
  the light variant and darker in the dark one, in a soft shadow (not a line); sliders, progress and
  the Control Center's toggles take `control_fill`, as switches; a chip's x is a tab's close; the
  bar's usage text is 9 pt. A tinted default button in Qt Quick alone is not possible: Union reads
  one style for both toolkits, and Qt Widgets marks Cancel as default too.
- **A dark/light switch reaches open windows** (2026-12-23, the user: after the Control Center's Dark
  toggle "not everything changes, I have to apply it again"). Union keeps each widget on the style it
  was first drawn with, so the application style holds no colour of a variant: it reads all of them
  from the KDE colour scheme (`UNION_SLOTS`; colours KDE has no role for stand in the unfocused tooltip
  and Complementary roles). GTK4's `gtk.css` holds both variants. Limits: the text area of an open
  Kate or KWrite (its automatic theme goes by background and selection colour, and cannot find ours)
  and GTK3 apps change at their next start.
- **Dark and light** (2026-12-10 dark only; 2026-12-12 the user asked for a light one too and picked
  option B, "Ion Mist" (its colours superseded by macOS's, 2026-12-21): a soft light grey, `bg0 #d8dce3` … `bg2 #e9ecf0`, `fg #232831`, accent `#2a62bc`;
  never pure white). The light colours live in `palette/my-kde.json` under `variants.light`; every
  per-variant component builds twice (`my-kde`, `my-kde-light`, look-and-feel `org.mykde.desktop.light`),
  both are installed, `./install.sh --light` / `--dark` applies one and is remembered. The bar's widgets
  and Alt+Tab are one package each and pick colours at run time from the theme's lightness
  (generated `Palette.js`). The light terminal is opaque: the dark wallpaper smudged through it.

- **Palette: option A "Ion"** (2026-12-10; superseded by macOS's colours, 2026-12-21): cool graphite with an electric blue accent. Tokens:
  `bg0 #0d0f12` (panel), `bg1 #14171c` (window), `bg2 #1a1e24` (view), `bg3 #232830` (hover),
  `border #2c323b`, `fg #e6e9ef`, `muted #9aa3b2`, `accent #4c9aff`, `positive #3fcf8e`,
  `neutral #f2b84b`, `negative #ff6b6b`. Terminal normal: `#1a1e24 #ff6b6b #3fcf8e #f2b84b #4c9aff
  #c58cff #45d0e0 #c9cfd8`, bright: `#57616f #ff8f8f #6ee0a9 #ffd27a #7db6ff #d8adff #7ee3ee #f2f4f8`.
  Hues may still be nudged.
- **Fonts: Ubuntu Sans and Ubuntu Sans Mono** (2026-12-14, the user asked for Ubuntu's official font
  everywhere; before that Inter and Geist Mono, 2026-12-10). Ubuntu 26.04's own files
  (`fonts-ubuntu` 0.869), bundled in `src/fonts/` with the Ubuntu Font Licence.
- **Icons: Ion, our own set** (2026-12-16, the user: "our own icon sets, like macOS; this is the
  heart of feeling like a separate operating system", end to end, "not a macOS copy"; supersedes
  the Yaru decision below). Drawn in code (`src/ion/*.py`, `tools/ion.py`), colours only from the
  palette's `icons` block. Every app sits in **one frame** (a 112 px rounded tile in one flat tone,
  `icons.<material>.frame`, since 2026-12-16, option B of three the user was shown: the lit top over a
  near-black foot lost the frame's lower edge on the dark dock and the icons read low; over it glass,
  option D, "pronounced glass", the same day: a reflection on the upper part and a light edge; zero margin to
  the icon's edge: "no space around icons, zero to zero", until 2026-12-21, see "Icons are judged in
  both variants") and only its inside changes; symbols are
  drawn on a 16 grid, fitted to 16 px live, in the text colour with the accent baked per variant;
  folders, drives and file types share one folder and one page. The tray draws its glyphs at
  `icons.panel_glyph` 16 in a 22 px slot (the user, after 18 and the full 22). The launcher is an
  Ion icon too and stands at the dock's top, like Ubuntu's (the same day, the user); the desktop
  dots took its place at the bar's far left. Everything KDE draws and the popular apps of the
  market, not only this machine's, is the goal; the work goes in rounds of three agents. Yaru
  stays underneath for names Ion has not drawn. The README shows every icon from `docs/ion/*.png`,
  drawn by `python3 tools/ion.py preview` (ksvgtopng, ImageMagick); redraw them after each round.
  **A brand app shows its real logo** (2026-12-16, the user: "the goal is quality, it must be the
  real logo"; GitHub Desktop as a branch glyph was unrecognisable): Chrome, GitHub, JetBrains' IDEs,
  qBittorrent and the rest draw their maker's mark in their maker's colours (`icons.brands` in the
  palette) inside the one frame; brand icons in the tray are the same mark in one colour where the
  app lets a theme reach them. Where the maker's own icon is at hand, its shapes are copied path
  for path, colours into the palette (2026-12-17, the user: "one to one with the product"; VS Code,
  PyCharm, RustRover, Grafana); effects KDE's SVG renderer cannot draw (masks, filters, blend modes)
  come as gradients over the same shapes. Every round is checked by eye, icon by icon, in both variants and
  at 16 px, before it ships. The dark keys and metal parts are a step lighter (graphite `key_*`),
  so they no longer sink into the dark frame.
  An app that names its icon by file path (Slack, an IDE's own entry, a web app from Chrome) never
  reaches a theme; `install.sh icons` names it where Ion draws it (`app_icon_names`, 2026-12-16).
- **Icons: Ubuntu's Yaru, nothing of our own** (2026-12-14 to 2026-12-16, superseded above; the user: "a mature operating system",
  "we will never use our own icons", plain Yaru from Ubuntu 26.04, no community sets, no Kubuntu or
  other flavours). `src/yaru/` holds Ubuntu 26.04's package `yaru-theme-icon_26.04.5.1ubuntu_all.deb`
  unchanged (sha256 checked); `install.sh icons` unpacks its themes and `yaru.py` makes the
  `my-kde-symbolic` layer: Yaru's monochrome icons in the text colour (GTK does that on Ubuntu, KDE
  only for `ColorScheme-Text`), also under the plain names KDE apps ask for (`edit-copy`, `tab-new`)
  and a short map of KDE-only names onto the Yaru drawing that means the same (`view-right-close`).
  The one composed icon (2026-12-15, the user asked): the charging battery, Yaru's battery with Yaru's bolt set inside (cut out of the charge), because Yaru's bolt beside it read as two icons; its green charge is the text colour. Discover's urgent-update badge in the tray is likewise in the text colour (2026-12-15), not Yaru's amber; a low battery keeps its colours. KDE apps Ubuntu draws too take Ubuntu's app icon in the variant's accent (`APP_NAMES`: Dolphin
  is Files, System Settings is Settings; 2026-12-14, the user asked for the dock's apps in the
  shape of Yaru's terminal and Downloads).
  Each variant's icon theme is only an `index.theme`: the layer, its Yaru themes, then Breeze and
  hicolor for names Yaru has nothing for. Window buttons, Konsole's tab close and the JetBrains title
  bar draw Yaru's glyphs (`src/yaru/glyphs.json`). This supersedes the duotone app icons, the dock's
  coloured tiles and "file type and folder icons stay Breeze's" below.
- **Accent: Ubuntu's colours, chosen like a theme** (superseded by macOS's eight, 2026-12-21; 2026-12-14, the user asked for the theme to be
  picked by colour; every one installed, the choice made in System Settings or with
  `--accent=<name>`). The ten accents Yaru 26.04 ships (orange, Ubuntu's default, blue, magenta,
  olive, prussiangreen, purple, red, sage, wartybrown, yellow) in dark and light: twenty global
  themes. `palette.accents` holds Yaru's colours; the accent tokens (accent, links, selection,
  control fill) are worked out per variant the way Yaru does it (moved toward white or black until
  they read on the window at 4.8:1). Default: dark blue (2026-12-14, the user asked; all twenty are installed either way). Switching restarts the shell once: it
  keeps the old Yaru's icons until then.
- **Built for long days** (2026-12-10). The user is a developer at the screen 10+ hours a day. Comfort
  outranks flash: no large bright areas in a dark UI, no pure white text, saturated color only where it
  carries meaning (focus, status, links), quiet animations, nothing that blinks or pulses for attention.
  Every visual choice is checked against this.

- **No compiled plugins, for longevity** (2026-12-11). The theme must survive Fedora upgrades for years
  without rebuilding: no C++ Qt style, no KDecoration plugin. Applications are styled with Union CSS,
  windows with Aurorae; Aurorae got rounded bottom corners from a 4 px frame in the window colour
  (square windows since 2026-12-15, see "Squarer corners").
- **The bar sits on the top edge** (2026-12-15, the user: "no floating", for the bar and the dock
  alike; the floating dock beside the floating bar looked bad). It turned opaque under a maximised
  window until 2026-12-21 (now always glass, see macOS's look). **The bar and the dock are a step darker than the windows** (2026-12-16, option 3
  of three the user was shown): they take `bg0`, the panel colour, and draw no edge line. In the
  window colour they matched a maximised window, and the L's hairline was the only thing between
  them, read as a stray line; now the step in tone parts them, as the wallpaper does when no window
  is maximised. Until then the bar was in the window colour with a hairline edge. From 2026-12-11 to 2026-12-15 it floated, as follows.
- **The bar floated** (2026-12-11, superseded above): a gap on the left, right and top, 12 px corners; no shadow since
  2026-12-14 (docked under a maximised window it lay on the title bar as a band; the user asked for none).
  The gap is Plasma's own (8 px) and is not ours to change from data. When a window is maximised
  Plasma docks the bar flush to the edge and makes it opaque (`AdaptiveTransparency`); the user saw
  the colour change and kept it (2026-12-13).
- **The battery always in the bar** (2026-12-15, the user: it disappeared when plugged in): Plasma
  hides a plugged-in, full battery behind the tray's arrow; install puts it in the tray's shown items
  once per tray (`tray_battery`), remembered so the user's later choice stays.
- **Union everywhere** (2026-12-11): every control Union can style is restyled; nothing may look like Breeze.
  One exception, KeePassXC (2026-12-16, the user: "let's stay on Breeze"): Union left its page lists'
  names at the left under centred icons and a seam at each column of a selected row, so it starts
  on Breeze's style in our colours (its menu entry, `-style breeze`); its Flatpak was removed, as
  its KDE libraries ignore the scheme's `contrast` and filled the unlock box near white.
  The default (Enter) button is not tinted: Qt Widgets marks every auto-default dialog button as
  highlighted, so a tint lands on Cancel too (seen in the file dialog); check boxes, radios and switches fill with
  `control_fill`; messages are low tints of their meaning.
- **Mouse pointer: macOS's, from the store's nearest** (2026-12-21, the user: "use the closest one
  from the KDE store"; before that Breeze's own, 2026-12-11, after our palette-drawn cursors were
  tried and dropped). ful1e5's "macOS" cursors (github.com/ful1e5/apple_cursor v2.0.1, GPL-3.0,
  the KDE Store's macOS cursor theme), black. **Shipped by the theme** (the same day, the user:
  "put it in the repo"): the release archive unchanged in `src/cursors/` (sha256 checked by
  `build.py` and `check.py`), built as `my-kde-macos` (our own name, so a store copy never
  collides) into `~/.icons`: Plasma 6.8's cursor settings look only in `~/.icons` and the system
  folders, not `~/.local/share/icons`. Chosen once (`$STATE/cursor`), so a pointer the user picks
  later stays; the global themes name it as their default; `--system` copies it for the login
  screen; `--uninstall` puts the previous one back. A dark/light switch keeps it (checked).
- **Launcher: own corner panel** (2026-12-11 to 2026-12-21, replaced by the system menu; option A of the canvas): opens under the bar's grid button
  (and on Meta until 2026-12-21, see Overview); search first, pinned apps, recent files, user and power
  in the footer. On a bar with no dock its button is the plain grid in the text colour at the
  tray's glyph size, `icons.panel_glyph` (2026-12-21, the user: Ion's framed tile among the bar's
  glyphs, then the 28 px grid, were far too big); with a dock it is Ion's framed launcher icon, one
  of the dock's.
  **Sized "Ferah"** (2026-12-15, option B of the launcher size canvas; the user: names on one line):
  about 560 x 640, five tiles of about 105 px a row, three rows of pins, names at 9 pt on one line,
  with short names for long ones on the tiles only (`tileNames`: VS Code, Writer, Teams…).
  **Recent leaves out** password databases, keys and installers (`.kdbx`, `.pem`, `.rpm`, `.deb`,
  `.AppImage`…), by extension (2026-12-15: a password database's name and three installers showed).
- **Konsole: a plain terminal** (2026-12-16, option A of the Konsole layout canvas; the user: "not
  professional"). The title bar, one slim toolbar with only New Tab and Split View as icons, the tabs
  only when there are two or more, and the terminal. The session toolbar is gone (Copy, Paste, Find
  are keys; the menu bar on Ctrl+Shift+M or the terminal's right-click); the tabs keep their faint
  close x and close on a middle click too; no Search Tabs button; the tab bar in the header tone.
  The first cut that day took every toolbar and the close x away: the user missed Split View and the
  x (Konsole cannot show it on hover only), and with no toolbar at all Konsole crashed on the
  terminal's right-click, so the main toolbar must stay. Konsole's own new tab button on the tab bar
  stays off: it stands at the bar's far left. Konsole keeps a toolbar's visibility in each window's
  saved state, so the toolbars are trimmed in its own XMLGUI files, read from its library at install
  (`src/konsole/konsole_ui.py`). The title keeps "— Konsole": KDE adds the app's name and Konsole has
  no setting for it. Declined on the same canvas: no title bar at all (Konsole's own option), which
  loses the window buttons.
- **Document tabs: no outline** (2026-12-14, option A of the Konsole tabs canvas): the open tab in
  the selection tint, no line under the bar, a faint close x. Union (Dolphin, Kate, file dialogs, and
  Konsole since 2026-12-23: its own style sheet stayed in the old variant after a dark/light switch) so far; GTK and the IDEs keep the outlined chip until the user asks (docs/DESIGN.md, tabs).
  **A tab's close is a small title bar button** (2026-12-21, the user: "every tab bar does as it
  likes", a standard everywhere; option A of two, "a faint circle under every x", over a hover
  only; on every tab bar the theme draws): a small x in a faint 16 px circle, there at rest too, in
  Union, Konsole, GTK and libadwaita, and JetBrains. VS Code cannot take it (no themeable shape or
  resting fill), nor Dolphin's "+" (Union 6.8's tool buttons carry no parent context).
  **A notification's close is the same** (2026-12-21, option A): Plasma draws it with the
  `window-close` icon, so Ion's `window-close` is the x in its faint circle; the `-symbolic` name
  apps put in their own buttons stays the plain x. A request for Plasma to draw such buttons from
  the Plasma style is a separate, upstream job.
- **The bar as macOS's menu bar** (2026-12-21, the user: "macOS has the clock at the right", and asked
  what macOS has where the clock was). The clock moved to the right end, after the tray; the middle
  is empty, as macOS's; the active app's menus stand after its name, Plasma's own Global Menu
  (`org.kde.plasma.appmenu`, option A of three; declined: only moving the clock, or something of
  our own in the middle). Existing bars are moved once (`src/bar/menu-bar.js`, remembered per bar).
- **Control Center, as macOS's** (2026-12-21, the user; option A of three on the Control Center
  canvas: macOS's tiles). One glyph before the clock opens one glass popup: a network tile (Wi-Fi,
  Bluetooth, Airplane), Do Not Disturb, Night Light and Dark/Light, Display and Sound sliders,
  Now Playing; Wi-Fi opens its network list in place. Declined: GNOME's quick settings pills (B), a
  compact row (C). **It takes the tray's arrow away** (the same day, the user: "I hate that icon",
  "all in one place"; option 1 of three): Plasma draws the arrow only while the tray hides
  something (`hiddenLayout.itemCount > 0`, compiled), so the system items move into the Control
  Center (network, Bluetooth, sound, brightness, media, displays, disks, the clipboard: the user's
  pick for it) and the tray's passive extras with no job here are turned off (`--uninstall` turns
  them back on). The bar keeps the bell, the battery and the apps' own icons, as macOS's menu bar
  keeps its menu extras; the camera and Caps Lock stay Plasma's own indicators, which show on the
  bar only while in use (so they never sit behind an arrow; a dot of our own was not needed).
  Declined: keeping the arrow, or rewriting the tray to hold the apps' icons too. Built the same
  day: `org.mykde.controlcenter`, one file per tile, each read through a Loader so a Plasma update
  that moves one module empties one tile, not the popup (`--doctor` compiles every file against the
  installed modules, `src/bar/control-center-probe.qml`). The glyph is the canvas's own (the user:
  "that icon, it is great"). Night Light switches KWin's Night Light itself (Plasma's own button
  only pauses it, which does nothing while it is off, and it was off); Dark switches to the other
  theme of the pair, as Plasma's switch, and the follower takes every component along; Do Not
  Disturb is Plasma's own, on until turned off. The popup is made when the shell starts
  (`preloadFullRepresentation`, 2026-12-21: made on the first click, it could keep its first,
  shorter size and cut off its lower rows, the user's screenshot). Its sliders move freely when
  dragged and by 5 % a wheel notch or arrow key (`NotchSlider.qml`; a step size drew Plasma's tick
  marks under them). KDE Connect (the user pairs a phone) and removable
  disks became rows of the popup, as their tray widgets went. Klipper (the clipboard's history,
  Meta+V) runs only inside plasmashell while an object of its private QML module holds it; the
  tray's clipboard widget did, so the Control Center holds one now (`Klipper.qml`): taking the
  widget out without it stopped the history, found the same day. Clipboard History opens in place
  (`ClipboardPage.qml`, Plasma's own list as the clipboard widget hosts it): Klipper's own popup,
  opened from the Control Center, came up at the pointer and closed as the Control Center took
  its focus away. Meta+V keeps Klipper's popup. Xwayland Video Bridge's tray icon is
  off (`disabledStatusNotifiers`): it is passive whenever no X11 app shares the screen, and the KDE
  portal shows its own indicator while one does. **Apps in the background** (the same day, the
  user, option B of two: "where do I see the apps that run but are not in the tray?"): an app
  whose tray icon goes passive is listed under "In the Background" in the Control Center and kept
  off the bar, as macOS keeps such apps out of its menu bar, so the arrow never comes back.
  `Background.qml` reads Plasma's own `StatusNotifierModel` and writes the passive ids into the
  tray's `disabledStatusNotifiers` through `evaluateScript` (it takes effect at once, checked),
  noting them in `myKdeHiddenPassive` so it only ever takes back what it put there (an app that
  turns active again, `--uninstall`); ids in the tray's `shownItems` are left alone. A click calls
  the app's own `Activate` (or `ContextMenu` for a menu-only icon) over D-Bus; an app that answers
  neither (Cloudflare WARP's Ayatana icon has only a D-Bus menu, which only the tray can draw) is
  put in `shownItems` for good, where its menu opens. Declined: listing them without hiding (the
  arrow stays).
- **The browsers keep their own bars, the buttons are ours** (2026-12-21, the user, option A of
  three; declined: the browsers left alone, their bars restyled too). Firefox and Chrome keep
  their tab strips and toolbars but draw their window buttons as every title bar's. Firefox:
  a marked block in each profile's `chrome/userChrome.css`, generated from the palette and the
  decoration's sizes with KWin's own glyphs (Firefox drew the GTK icons twice too large), and
  the `user.js` line that lets it load. Chrome and Chromium: their GTK theme
  (`extensions.theme.system_theme` 1) once per profile, only while closed, never over a store
  theme, so they draw our GTK layer's buttons. Both are taken back by `--uninstall`.
- **Electron apps keep their menus in their windows** (2026-12-21, the user, option A of three:
  VS Code had no File and Edit). With the Global Menu on the bar, Electron on Wayland took its menu
  out of the window and sent it under an id Plasma cannot match (electron/electron#34335; fix pending
  in #54629), so the menu was nowhere. The session sets `ELECTRON_FORCE_WINDOW_MENU_BAR=1`
  (`src/bar/electron-menu.conf`, environment.d) and VS Code uses its own menu bar in the theme's
  colours (`window.menuStyle: custom`). Declined: running Electron through XWayland so the menus reach
  the bar (blurry or wrongly sized at 1.5x), VS Code alone. Drop the line once the apps' Electron has
  the fix; then their menus can go to the bar like Qt's, GTK's and Chrome's.
- **The clock is only a clock** (2026-12-15, the user: open apps need not show in the bar any more,
  the dock has them): date and time in the pill, a month calendar on click or `Meta+Space`. The marks
  under the time and the hover shelf of windows went (2026-12-14 the shelf had one tile per window).
  The widget's id stays `org.mykde.clockdrawer`, so existing bars keep it.
- **Meta opens Overview, like GNOME's Activities** (2026-12-21, option A of three; the user: the open
  windows to click and a search for a new program on one key, "like GNOME"). KWin's own Overview on
  Meta alone: the current desktop's windows, the desktops
  above them and a search as you type (KRunner's results). KDE maintains it, nothing of ours to keep
  up with Plasma. Declined: our own Overview as a KWin QML effect with a dash of favourites (weeks of
  work, breaks as KWin's effect API moves) and open windows in our launcher (a popup, not the GNOME
  feel). The top-left corner still opens nothing (the launcher sits there). Plasma 6 binds a lone
  Meta in the global shortcut service inside KWin (Plasma's launcher holds it by default), not in
  `kwinrc [ModifierOnlyShortcuts]`, which was tried first and did nothing: `meta_overview` moves it
  with `gdbus` (glib2, which Qt itself requires; `qdbus` cannot pass the key list type), the
  launcher keeps Alt+F1, and the old keys are saved for `--uninstall`. **No dock by default**
  (the same day, the user did not like the left dock; later that day the dock went entirely).
- **Command palette: KRunner, centred** (2026-12-11): Alt+Space, `krunnerrc FreeFloating=true`; its look
  comes from the Plasma style, nothing of our own to maintain.
- **Alt+Tab: thumbnails** (2026-12-11, option A): window previews in a row, the chosen one ringed in the
  accent.
- **One 24-hour clock** (2026-12-11): the bar, the lock screen and the login screen all show `HH:mm`.
  The lock and login screens follow the time format, so only `LC_TIME` is set to `en_GB.UTF-8` in
  `plasma-localerc` (language, numbers and money untouched); takes effect at the next login.
- **Motion: Plasma's defaults** (2026-12-11), only slightly quicker (`AnimationDurationFactor 0.8`).
  **Windows move like macOS** (2026-12-15, the user asked): they grow in and shrink out (KWin's
  Scale) and minimise into their dock icon as a genie (KWin's Magic Lamp instead of Squash); Glide
  off. All KWin's own effects, set in `c_settings`.
- **Splash: the launcher's icon** (2026-12-15, the user agreed; since 2026-12-21 the theme's mark): Yaru's app grid in the text colour
  on the panel colour, the progress line under it; it had kept the duotone 2x2 mark of the old icons.
- **Selection: a dark tint of the accent** (superseded by macOS's selection, 2026-12-21; 2026-12-11 the dark blue tint; since 2026-12-14 the
  chosen accent's), not the full accent, not grey.
- **Sounds: Plasma's own** (2026-12-11). The theme ships no sound theme.
- **Logout screen and volume/brightness OSD: Plasma's own** (2026-12-11). In Plasma 6 they live in the
  shell package and in compiled code, not in the look-and-feel package; replacing them means shadowing
  the whole desktop shell, which breaks on upgrades. Both already draw with our Plasma style (checked).
- **Lock screen: Plasma's own, dressed by the theme** (2026-12-11). Plasma 6.8's `kscreenlocker_greet` loads
  its QML only from the shell package; a `lockscreen/` folder in the look-and-feel package is ignored
  (probed: the greeter still ran `/usr/share/plasma/shells/.../lockscreen`). It takes our wallpaper,
  fonts, Plasma style, icons and 24-hour clock, which is all a data-only theme can change there.
  **The lock, logout and login screens look the same in both variants** (2026-12-13, KDE's own rule):
  light text on the near-black Obsidian wallpaper (logout: on Plasma's black backdrop). They draw with the
  Complementary colour set, which KDE means to be dark in every scheme (Breeze Light's is), so ours
  is built from the dark palette for both variants, and the Plasma style declares `X-Plasma-API`,
  without which the logout screen ignored that set. Before this the light variant showed dark text
  on a 1.6x brightened wallpaper on the lock screen and unreadable dark text on the logout screen;
  that was the bug, not a choice. A light lock image was tried on 2026-12-12 and rejected ("a silly
  whiteness"), so the light variant has no light lock screen of its own.
- **Window buttons in the one hover** (2026-12-13, option B of the window button canvas; from
  2026-12-11 they were Firefox's circles). A muted glyph; under the pointer a rounded rectangle in the
  theme's hover fill and the glyph in the text colour, wider than tall (36 x 26 px). Close is no
  different: a pink fill and then a red tint were tried and read as heavy ("no red at all, like min
  and max"). It is the
  theme's standard for every small window-like button: Aurorae, tab close buttons (Union and
  Konsole), dock and sub-window title bar buttons (Union), JetBrains' title bar and the launcher's
  icon buttons. Since 2026-12-14 the glyphs are Yaru's own.
  **Title bar buttons are circles, there at rest too** (2026-12-21, the user asked for a shape
  round them): a 24 px circle in the text colour at `state.title_button` 0.09, hover or press
  added on top, the glyph in the text colour, 3 px apart. Picked in steps the same day: first a
  rounded square (`radius.control`, the theme's one language, option 1 of three, over circles);
  12 px apart they read as three loose tiles ("silly and apart"), so 3 px (option 3 of three;
  declined: back to the hover alone, one rounded group round all three); 26 px was a notch too
  big; then "very nice, but make it round": circles. 5 px from the right edge, as from the top
  (2026-12-23, the user; 10 before). Every title bar: Aurorae (and through it
  GTK's buttons), JetBrains' (at the IDE's own 20 px) and Union's dock and sub-window title bars.
- **Window title centred** (2026-12-11): the title sits in the middle of the title bar (Aurorae
  `TitleAlignment=Center`).
- **Dolphin's sidebar, as GNOME's Files** (2026-12-21, the user, with a picture of GNOME's: "a
  Home, Documents, disks section"; supersedes "no side panel" below). The places panel is open:
  Home, Desktop, Documents, Downloads, Music, Pictures, Videos, Trash, then Network, Recent Files
  (Recent Locations hidden) and the disks. Every place is a one-colour glyph of Ion (option A of
  two; `src/ion/sym_places.py`), in a 22 px slot so the glyph has GNOME's air around it; the disks
  keep Ion's drive icons (Solid names them). The user found the first cut cramped, "not roomy like
  GNOME", with the headings at the very edge, and picked option B of two: the whole list 6 px in
  (`space.sidebar`, libadwaita's menu margin), which only a Qt style sheet reaches, so Dolphin
  starts with one from its menu entry and its D-Bus service. A workaround: KIO draws the rows at
  compiled offsets (icon 4 px, text 4 px after it, headings 6 px); the permanent fix is a KIO
  change, a separate job. GNOME's numbers for the record: rows 6 px in, 36 px tall, icon 14 px
  from the edge, 8 px to the text, headings 12 px in. **It opens 229 px wide** (2026-12-21, the
  user, with a screenshot of the width they had dragged it to: "make this the default";
  `space.sidebar_width`): written once into Dolphin's window state (`dolphinstaterc`), so a width
  dragged later stays. The file dialog's places list draws 16 px icons (the same day, option A,
  once: KIO grew them with the dialog and cut the names off).
- **Dolphin is a developer's commander** (2026-12-11, the user picked every option): two panes (since
  2026-12-14 one until asked for: the toolbar's split button or F3, the user's pick), details
  in the monospace font (Geist Mono, kept after seeing it against Inter; Ubuntu Sans Mono since 2026-12-14) with size, modified and permissions, dot files shown, git state (`dolphin-plugins`,
  already on Fedora's KDE edition, so nothing to install), the path as typed text, no side panel
  (2026-12-12 to 2026-12-21, superseded by the GNOME sidebar above: the places panel starts closed, once, and F9 brings it back with Remote and Recent hidden;
  its rows are drawn by KIO's own delegate, which Union cannot inset or pad, and the user found it
  amateurish; a folder tree, alone or under places like Windows' navigation pane, was tried twice and
  dropped), a terminal on F4 that starts closed (the IDE standard: the user
  found it open by default odd), and Midnight Commander keys (F5 copy and F6
  move to the other pane, F7 new folder, F8 trash, Tab the other pane). Dolphin's own uses of those keys
  move: reload to Ctrl+R, the folder panel to Shift+F7. View choices (mode, sort, zoom, hidden files) open from the ☰ menu: Dolphin's
  view button is a split button with an arrow and the user wants one click, no arrow; off the toolbar,
  the ☰ menu takes them in. **The path sits on top of each pane and the toolbar is a commander's
  button bar** (2026-12-14, option B of the Dolphin toolbar canvas; the user: "that would be legendary, advanced").
  In the toolbar the left path started after the buttons and did not line up with its pane; without
  `url_navigators` in the toolbar Dolphin gives each pane its own path, as wide as the pane. The
  freed row holds, icons only: ← → ↑ | new tab, new folder | copy and move to the other pane, rename,
  trash | cut, copy, paste | hidden files, previews, filter | Konsole in its own window (the
  user: not the panel), split, search, ☰. Every icon is Yaru's (checked against Dolphin's and KIO's
  icon names, 2026-12-14).
  Buttons in the title bar were asked about: KWin draws it, an app cannot put its buttons there.
  A "Reload" in the right-click menus was asked about (2026-12-14) and left out: the desktop's
  menu is a fixed list in Plasma's own package, and in Dolphin only a service menu could add it,
  which also shows on folders and reloads every window. Ctrl+R in Dolphin, F5 on the desktop.
- **Wallpaper: "Obsidian", one for everything** (2026-12-16, option A of the black wallpaper canvas;
  the user asked for something black, clean and soft for the wallpaper and the lock screen). A
  near-black ground (`#0a0b0d`), two faint graphite glows (top left, bottom right) with a Gaussian
  falloff, fine grain against banding; no colour, so it suits every accent. Drawn from the palette's
  `wallpaper` block and rendered once with `tools/render-wallpaper.sh` (headless Chrome, ImageMagick;
  development tools only) because stdlib can't blur or write JPEG; `check.py` guards the
  palette/picture match by the SVG's hash in `src/wallpaper/SOURCE.md`. Declined on the same canvas:
  a faint blue glow, a horizon, a centred mist.
  **Before: "Bloom"** (2026-12-12 to 2026-12-16, option E of the second canvas; replaced the Charger
  photo): deeply blurred blue, cobalt, violet and teal fields on slate.
- **Night Light is the user's** (2026-12-15, the user: "whoever wants it turns it on"; it was on by
  Plasma's own schedule from 2026-12-12, and at night the warm screen read as yellowed whites and
  paper-like blacks). The theme does not set it; an earlier install's setting is put back once.
  `check.py` still checks the status colours under it. Automatic dark/light switching by time of
  day was offered and declined: the variant changes only with `--light` / `--dark`.
- **Contrast is checked, in both variants** (2026-12-12): `tools/check.py` fails below WCAG 7:1 for
  body text (and above 16:1, glare), 4.5:1 for secondary text, links and accent, 3:1 for status
  colours, and checks the terminal colours on the terminal ground. Everything the theme does is
  done and looked at in both variants.
- **One content line everywhere** (2026-12-14, the user: "every surface, the eye must see the
  same standard"): every strip of every surface starts and ends `space.gutter` (10 px, palette) in
  from the edges, checked with `tools/measure.py`; the rule is in `docs/DESIGN.md` (Alignment). The
  audit goes surface by surface: Dolphin first, then System Settings and the file dialog, the
  Plasma shell, dialogs and menus, Konsole and Kate, the window frame, GTK and the editors last.
- **Dolphin lines up** (2026-12-14, the user found the edges scattered): toolbar, tabs, path bar,
  file list and status bar start on one line and end on one. The places button and the status bar
  text are compiled where they are, so the rest moved to them: the details view's side padding
  (`LeftPadding` 0, `RightPadding` 4), tab sides 8 px (all tabs), toolbars without side padding.
  Yaru's back chevron sits inside its 24 px box, so its drawing starts a little in; its button
  does not.
- **Dolphin's status bar runs full width** (2026-12-12): `ShowStatusBar=FullWidth`, a band under each
  pane in the window colour, instead of the small box Dolphin floats over the view's corner (the user
  found it out of place). Its free-space bar is `KCapacityBar`, which Union does not draw: KF6 paints
  it itself, so it stays as it is.
- **No "+" on the item under the pointer** (2026-12-14, the user found it pointless): Dolphin's
  selection toggle is off (`ShowSelectionToggle=false`) and so are the desktop folder view's
  selection markers; `--uninstall` turns the desktop's back on.
- **Dolphin's list rows are 28 px** (2026-12-18, the user found them small): the details view's
  icons are 24 px (`IconSize`, `PreviewSize`), since Dolphin sizes a row by its icon and has no row
  height of its own; 16 px gave 20 px rows, 22 px was still small. The list's text went from 10 to
  11 pt the same day: at 10 it looked thin beside the larger icons.
- **Dolphin shows no folder sizes** (2026-12-12): `DirectorySizeMode=None`; the item count was cut off
  in the monospace Size column. Restored tabs keep their own split state (Dolphin's session), new windows and
  tabs open with one pane. Union's dial handle ignores the CSS size (its `Dial.qml` sets no
  implicit size from the style): upstream, not fixable from data.
- **Usage in the bar** (2026-12-12): like the macOS menu bar stats apps, our own plasmoid
  (`org.mykde.sysmon`) before the tray, reading Plasma's own sensors (`org.kde.ksysguard.sensors`):
  CPU, memory and network (down/up) as caption-over-value text in the monospace font ; network is its two
  rates stacked, down over up, with no caption: a "NET" caption over both on one line was tried on
  2026-12-15 and the user preferred them stacked). Mini graphs in the bar
  were built first and dropped by the user ("too scattered"); graphs live only in the click popup.
  No disk or temperature. Values turn amber above 80 %, red above 95 %.
- **Separators on the bar** (2026-12-12, the user asked): `org.mykde.separator`, the same 18 px
  border-colour line as the one before the active app's name, between usage and the tray, to gather
  the groups. The one between the launcher and the desktop dots went on 2026-12-16 (see the dock:
  the bar and the dock read as one L) and came back on 2026-12-21 for a bar with no dock (the user
  asked); a dock takes it away with the launcher and gives it back when it goes.
- **One hover, everywhere** (2026-12-12, after a live audit the user asked for): pointed-at controls
  fill with the text colour at `state.hover` (0.07), pressed or open at `state.press` (0.11), both
  palette tokens used by Union, Plasma's buttons, our widgets, Konsole and Alt+Tab. Every control is a
  rounded rectangle (`radius.control`); icon-only buttons in apps were circles and now match (user's
  pick); since 2026-12-13 the window buttons too. The launcher's pointed-at item shows
  the neutral lift, the selection tint only for the keyboard (user's pick). We ship our own
  `widgets/button.svg`: without it Plasma fell back to Breeze's outlined hover. Tray icons keep
  Plasma's icon-only hover (compiled QML).
- **App icons: the duotone line style** (2026-12-12 to 2026-12-14; replaced by Yaru, see Icons).
- **VS Code follows the palette** (2026-12-12): a generated extension with both variants, Kate's token
  colours, installed only where VS Code is. 2026-12-12, the user asked: `window.titleBarStyle` is
  set to `native`, so KDE draws its title bar with our decoration (VS Code's own has buttons no
  colour theme can change).
- **JetBrains IDEs follow the palette** (2026-12-12; the user develops in Python and Rust with
  PyCharm and RustRover): a generated theme plugin, both variants, on top of JetBrains' Islands theme
  (only its semantic colours are overridden), editor and console in Kate's token colours. The install
  only selects the theme (`laf.xml`, with autodetect so the IDE follows Plasma's dark/light) and the
  editor scheme; **nothing else in the IDE is touched** (the user's rule: "only the theme"). The one
  addition (2026-12-14) is about our plugin itself: its line in `pluginUpdateSources.xml`, without
  which 2026.3 warned "Cannot update plugin" at every start.
  2026-12-12, the user asked: the IDE's own title bar looks like ours, from the theme alone. Its
  window buttons are swapped by icon path for our Aurorae buttons (Yaru's glyphs, the one hover) and the per-project colour gradient is flattened to the window colour.
- **README screenshots double as the Global Theme previews** (2026-12-12): one scene per variant
  (PyCharm and Dolphin side by side), shot in the VM and scaled on Windows into `docs/screenshots/`
  until 2026-12-14 (since 2026-12-15 shot on the Fedora machine itself, on an empty desktop with the tray's own
  apps hidden for the shot, and scaled with ImageMagick to 1920 and 640 px wide; since 2026-12-16 on the 4K screen, 16:9, on
  an empty virtual desktop of their own with the dock briefly auto-hidden for the plain editions;
  since 2026-12-23 on the laptop's 16:10 screen, 1920x1200 and 640x400, with the task bar held to that
  desktop for the shot: it lists every desktop's windows, whose titles are private);
  the look-and-feel packages copy them, so System Settings no longer shows Breeze's preview.
  Since 2026-12-14 the Dock editions have their own pair (`*-dock.jpg`): the same scene with the
  windows ending above the dock, which would otherwise hide under them.
- **Squarer corners, one scale** (2026-12-12, the user found the theme too round and asked for it
  everywhere): `popup` 10, `panel` 10 (0 since 2026-12-15), `frame` 0, `window` 8, `tooltip` 6, `control` 6, `small` 4, `tiny` 3 (was
  14/12/10/10/8). Every corner in the theme comes from these tokens; pills and circles stay round.
  **Windows are square** (2026-12-15, the user: "our windows are rounded, make them straight"): a
  window's own frame (Aurorae, GTK's client-side windows) takes `radius.frame` 0; cards, Alt+Tab and
  the IDE's islands keep `window` 8.
  **Windows cast no shadow** (2026-12-16, the user: "I said I don't want shadows", on every side of
  every window, dark and light): Aurorae's shadow pieces draw nothing (`DECO["shadow"]` 0).
  **Nor an outline** (the same day, the user: the line round a window that is not maximised): Aurorae
  draws its outline in the window colour and GTK's client-side windows lost their hairline; a window
  is told from the wallpaper and the panels by its tone, from another window by its title bar.
  **Popups, menus and tooltips cast no shadow either** (the same day, the user): the Plasma style,
  Union, GTK and VS Code draw only their hairline, which Plasma drops on the side a popup shares with
  its panel; there Plasma's own separator (`widgets/line`) is drawn in the panel colour, so popup
  and panel part by tone alone (it fell back to Breeze's light line before). Shadows inside a
  window (cards, a switch's knob) stay.
  **The bar and the dock are square** (2026-12-15, the user: the dock's foot showed the desktop
  through a rounded corner): `radius.panel` 0. Plasma squares a panel's corners only where it decides
  they meet the screen's edge; with several screens it did not at the dock's foot. Since
  2026-12-16 the panels draw no edge line at all (see "The bar sits on the top edge").
- **The light bar is nearly opaque** (2026-12-12): at 0.78 the dark wallpaper turned it mid-grey and the
  launcher's blue and the empty desktop dots faded (the user's report); light `panel` opacity is 0.92
  (kept when the bar became always glass, 2026-12-21),
  and on the light bar the desktop dots are one step darker (`faint` empty, `muted` holding windows).
- **Tabs: one language with the buttons** (2026-12-13, option A of the tabs canvas; the user found the
  accent line under the open tab in Plasma's popups out of place, and the theme had three tab looks).
  No accent on any tab: page tabs fill like a pressed button, document tabs are floating chips in the
  view colour with a hairline frame (Union, Konsole, GTK, VS Code, JetBrains alike).
- **File type and folder icons stay Breeze's** (2026-12-13 to 2026-12-14): our own file type set and
  folders were rejected; never redraw them. Since 2026-12-14 they are Yaru's, like every icon.
- **Dock: optional, option A of the dock canvas** (2026-12-14 to 2026-12-21, removed; see No dock). Every global theme has a Dock
  edition (`org.mykde.desktop….dock`, "My KDE Dark Blue Dock"; forty in all, the user's pick,
  2026-12-14): choosing one in System Settings adds the dock (the follower runs `src/dock/add.js`),
  a plain one removes it, and the edition's layout script adds it when the page applies layouts.
  `./install.sh --dock` / `--no-dock` choose the edition and add or remove one
  panel of its own at the bottom, marked in its config so `--no-dock` and `--uninstall` remove only
  it; the top bar stays as it is. Plasma's task manager (pinned and open apps; Dolphin, Konsole, VS Code, System
  Settings at first, no browser or editor since 2026-12-14; apps opened later line up right of
  the pinned ones, and a separator between the two was asked for and declined on 2026-12-14: Plasma's
  task manager cannot take one, our own would mean rewriting it), our separator, and
  our own Downloads stack (`org.mykde.stack`: newest first, grid with previews or a list, switched in
  its popup's header) and trash (`org.mykde.trash`). Floating, centred, fit to content, 56 px, hides
  while a window covers it (dodge windows); size and hiding are Plasma's own panel settings, as on
  macOS. Plasma's Folder View and trash could not match the apps, hence our own. An open app has a
  short line under its icon, the active one in the accent: the user picked Plasma's task manager
  over a dot of our own, which would mean rewriting it. No magnification: Plasma has none.
  The icons are Yaru's (2026-12-14; coloured tiles of our own were there for a day, option B of the
  dock canvas's third board). Nothing is drawn behind a dock icon, at rest or under the pointer (a
  box round it pushed them apart, the user's words); the icon itself lights up. Plasma rounds a
  task's icon to a standard size (32, 48), so the dock is sized for 48 with room to spare. The icons
  stand 8 px apart (the user asked for them closer): the task manager runs at `iconSpacing` -1, and
  Downloads and the trash take the same 52 px slot. **Since 2026-12-15 the dock is on the left**
  (the user: "very hard without the dock", asked for it fixed and, like Ubuntu's, at the left): a
  bar as long as the screen on the edge (not floating, like the top bar), never hiding, apps at the
  top and Downloads and the trash at the foot, no sound speaker beside the icons. The user asked for
  it identical to the top bar; it is, but for its width: 36 px gave 16 px icons ("I can't see
  them"), so 52 px and 32 px icons. The launcher lines up with it ("very important"): its icon over
  the dock's middle, its button reaching one spacing past the dock's edge (from 2026-12-15 to
  2026-12-16 a separator stood exactly on the dock's edge line). The launcher's grid is 28 px (2026-12-15,
  the user found it small at 16; Kirigami's rounding to icon sizes is off for it): its dots stand
  as tall as the tray's square icons. **The left side stands whole** (2026-12-16, the user): the
  bar's bottom hairline no longer runs across the dock's column under the grid, so the grid and
  the dock read as one column (the launcher covered it there for a day; since the panels lost their
  edge line nothing needs covering). **The bar and
  the dock are one L** (the same day, the user: "one whole"): the separator after the grid went
  too, from the layout and, once per bar, from existing bars (`bar_elbow` in `install.sh`); the
  grid stands at the L's elbow, and the L is told from the windows by its darker tone alone. No launch spinner over an icon (2026-12-14:
  Breeze's circle looked odd on Yaru's rectangles; `klaunchrc TaskbarButton=false`, the pointer
  still waits; the spinner elsewhere stays Plasma's, the user's pick).
- **The header is a step lighter** (2026-12-16 to 2026-12-21: with macOS's colours the header is the window's tone again, the bar still a step darker; the user: a maximised window's top could not be
  told from the bar and the dock; asked how Ubuntu does it, took the recommendation). KDE's Header
  colours (title bar, toolbars, GTK header bars) take the palette's `header` tone (dark `#1f232a`,
  light `#eceef2`), as Breeze Dark's header is lighter than its window; the bar and dock (`bg0`),
  the window (`bg1`) and the view (`bg2`) are unchanged. Aurorae's top row of pieces holds the whole
  title bar so it takes the tone. **No side or bottom frame** (the same day, the user saw a step
  where the window-coloured 4 px side frame met the lighter toolbar): KWin's border size is `None`,
  which keeps invisible resize borders outside the window. Making the bar
  near black, Ubuntu's way, was offered and not taken: alone it parts them too little and makes the
  darkest thing on screen darker.
- **No lines anywhere** (2026-12-16, the user: "I don't want a line anywhere, remove them from the
  whole theme"). No frame, hairline, outline or separator line on any surface or control: windows,
  popups, menus, tooltips, dialogs, tab frames, list headers, menu and toolbar separators, the
  launcher's footer, split buttons, chips, messages, Kate's gutter, VS Code's and JetBrains' panels.
  What took their place: menus, popups, Plasma's popups and tooltips take the palette's `raised`
  tone, lighter than both the window and the view (dark `#272c35`, light `#f3f5f8`; `bg2` was tried
  first and matched Dolphin's file list, the user could not tell a menu from it); check boxes,
  radios and switches are filled wells (half `border`, half `border_strong`; `border_strong` under
  the pointer); separators keep their room and draw nothing; the
  current item in a view is a soft fill. Kept, because they mark a state and not an edge: the
  keyboard focus ring, a focused text field's accent edge, the rubber-band selection, the slider's
  focus ring, and the editors' indent guides and rulers. Check boxes and radios in GTK keep Breeze
  GTK's drawing.
- **Status colours differ in lightness** (2026-12-12; the values since 2026-12-21 are Apple's, still checked for the spread; option B of the status canvas): the three sat at
  nearly one lightness and merged for red-green colour blindness (light variant: 0.1 L* apart). Same
  hues, spread: dark `positive #36c888`, `neutral #feca6e`, `negative #f15e5f`; light `#20905c`,
  `#8f5c0c`, `#a11620`. `check.py` fails below 6 L* between any two, in normal vision and simulated
  protanopia and deuteranopia. The terminal's ANSI colours are separate and unchanged.
