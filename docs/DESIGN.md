# my-kde design system

This file holds the theme's design language: the rules every surface follows, the values they share,
and how a change is checked before it counts as done. Read it before any visual work. `CLAUDE.md`
records each decision and its date; this file gathers them into rules that apply everywhere.

The person this theme is for spends 10+ hours a day at the screen. Comfort comes before flash, in
every choice below.

## 1. Principles

1. **One source of values.** Colours, strengths, radii, fonts and sizes live in `palette/my-kde.json`.
   CSS, SVG, QML, INI and JSON are generated from it. A value written by hand in two places is a bug.
   QML reads it through the generated `Palette.js` (`Pal.c(name, background)`, `Pal.state`).
2. **Quiet by default, colour only for meaning.** Large areas are dark (or soft grey in light),
   never pure white or black. Saturated colour appears only where it means something: focus, the
   current item, status, links, values that are too high.
3. **The same thing looks the same everywhere.** A pointed-at control, a pressed control, a selected
   item and keyboard focus each have one look, whether Union, a Plasma popup, one of our widgets,
   Konsole or Alt+Tab draws it. Section 3 lists them.
4. **Both variants, always.** Every change is made, checked and photographed in dark *and* light.
5. **Data only.** No compiled plugins. If something can only be changed in compiled code, it stays as
   Plasma draws it, and section 8 records it.

- **No lines** (2026-12-16, the user): nothing in the theme draws a frame, hairline, outline or
  separator line. Surfaces are told apart by tone (panel `bg0`, window `bg1`, header `header`
  for title bars and toolbars, view `bg2`, menus, popups and tooltips `raised`), controls by their fill; separators keep their room. Only state marks a
  line: the focus ring, a focused field's accent edge, the rubber band, editor guides.

## 2. Tokens (`palette/my-kde.json`)

| Group | Tokens | Use |
| --- | --- | --- |
| Grounds | `bg0` bar, `bg1` window and title bar (`header`), `bg2` view, `bg3` raised/hover fields, `raised` menus and popups, `editor` | macOS's neutral greys (2026-12-21); each surface sits one step from its neighbour |
| Lines | `border` hairlines and separators, `border_strong` hovered field edges, slider/check outlines | |
| Text | `fg` body, `fg_soft` secondary values, `muted` captions, labels and code comments (italic), `faint` disabled and hints, never text read at length | body text 7:1 to 16:1, secondary 4.5:1 (checked by `check.py`, comments in every built editor theme too) |
| Accent | one of macOS's eight accents (`palette.accents.colors`, Apple's dark and light values; blue by default), a theme each in dark and light | `accent_tokens` in `build.py` works them out per variant: `accent` toward white or black until 4.8:1 on the window and view; `selection` and `control_fill` darkened in OKLCH (chroma kept) until white reads on them; `tint` and `text_selection` mixed from the accent. `control_fill` is sized for a mark (a tick, a switch's pill: 3:1); anything that carries text on the accent (a filled button, a selected row or menu item) is `selection` with `on_accent`, 4.5:1 and more (checked in the built VS Code, JetBrains and GTK themes). Status colours on a selected row are moved toward its text until they read 4.5:1 on it |
| Meaning | `accent` focus, current, links; `selection` a selected row (the accent in full, `on_accent` white on it); `tint` quiet states (checked buttons, open tabs, Plasma's highlights); `text_selection` selected text; `positive` `neutral` `negative` status (Apple's hues) | status at least 3:1, and at least 6 L* apart from each other, also under simulated red-green colour blindness (`check.py`) |
| State | `state.hover` 0.07, `state.press` 0.11, `state.secondary` 0.85 (secondary text on the shell's glass; `muted_glass` where a colour is needed) | text colour at this opacity over what is under it |
| Radius | `popup` 10, `panel` 0 (the bar: square since 2026-12-15), `frame` 0 (a window's own frame: square since 2026-12-15), `window` 8 (cards, Alt+Tab), `tooltip` 6, `control` 6, `small` 4, `tiny` 3 | every corner in the theme is one of these (2026-12-12: the scale was 14/12/10/10/8 and some 30 corners were hand-written; the user found it too round) |
| Space | `gutter` 10, `tolerance` 4 (logical px) | the content line every strip of a surface starts and ends on (section 6, Alignment) |
| Opacity | `panel` 0.6 (light 0.92), `popup` 0.90 (light 0.94), `terminal` 0.85 (light 0.92) | macOS's glass over KWin's blur, always (2026-12-21: `AdaptiveTransparency` off); the light bar stays nearly opaque, the dark wallpaper turned it mid-grey |
| Fonts | Ubuntu Sans (UI) 10/9 pt, Ubuntu Sans Mono 11 pt (code, numbers, file lists) | numbers that change sit in the monospace face, so they do not jitter |

## 3. Interaction states

| State | Look | Where it comes from |
| --- | --- | --- |
| Rest | Flat controls (tool buttons, rows, bar items) draw nothing. Raised controls (push buttons, combos, fields) are `bg3` with a `border` hairline. | |
| **Hover** | A fill of the text colour at `state.hover`, with the control's corner radius. **Never an outline**, never the accent. A raised control keeps its fill and its edge turns `border_strong`. | Union `--mk-hover`; Plasma `widgets/button.svg` `toolbutton-hover`; QML `Pal.state.hover`; Konsole tab CSS |
| **Pressed / open** | The same fill at `state.press`. An open popup's button stays at this strength while the popup is open. | `--mk-press`, `toolbutton-pressed`, `Pal.state.press` |
| **Selected** | As macOS (2026-12-21): a row in `selection`, the accent in full, its text `on_accent` white; grey `selection_inactive` with `fg` while its window is unfocused. Selected text: `text_selection`, text stays `fg`. Never outlined. | Union `--highlight-color`, `--mk-on-accent`; our QML rows `Pal.selected(highlightColor)`; Plasma lists (KRunner, clipboard, notifications) keep the quiet `tint` in `widgets/viewitem.svg`, as Plasma's own highlight is the tint |
| **Keyboard focus** | The accent: a 2 px ring (`--focus-outline`, the accent at `state.focus`, 80%) on controls, at least 3:1 against the ground in both variants (`check.py`); tool buttons draw it as a border, since Qt Widgets' tool buttons draw no outline and their focus fill alone matched the checked buttons beside them; in lists the selection tint follows the keyboard. In item views (Dolphin, file dialogs) the current item gets a faint accent frame only while it is not selected (Ctrl+arrows); a selected one has none, so every row of a selection looks the same (2026-12-14). The pointer wins over the keyboard: an item under the pointer shows hover, not the selection tint. | |
| Disabled | Text `faint`, fields `bg2`, no hover. | |

Rules that follow from the table:
- A menu row is current under the pointer or the keys alike and shows the selected row (macOS's
  menus); a list item that becomes current on hover elsewhere shows the **hover** look.
- A hover fill covers the whole control, inset 3 px from its edge on the bar. It must not look smaller
  than its neighbours' (check it live next to them).
- **Tabs speak the same language** (2026-12-13, option A of the tabs canvas): no accent line anywhere.
  Tabs that switch a page (Plasma's popups, settings dialogs, Kirigami pages) fill the open one at
  `state.press`, like a pressed button. Document tabs (Dolphin, Kate, Konsole, the file dialog's
  properties, GTK notebooks, IDEs) float in the tab bar: the open one filled with the `selection`
  tint, no outline, no line under the bar, the others bare muted text with the usual hover, the close
  x in a faint circle (since 2026-12-21, see the window buttons below; until then `faint` until
  pointed at) (2026-12-14, option A of the Konsole tabs canvas: the outlined chip in
  the view colour hung between two lines and read as a hovered button; `state.press` was tried and
  read the same as a hovered neighbour). Union draws them all (Dolphin, Kate,
  file dialogs, and Konsole since 2026-12-23: its own style sheet did not follow a dark/light switch in
  open windows); GTK notebooks and the IDEs still draw the outlined chip until the user asks. In Union
  the open tab keeps its room from the toolbar's line with a 2 px transparent top and bottom border:
  `margin` does nothing on Qt Widgets tabs, and `inset-top` 4 moved the icon 2 px under its text
  (measured on screenshots). Plasma's `widgets/tabbar`
  is also the marker behind an open bar widget, which the shell stretches over the bar's height: the
  fill keeps 4 px clear above and below inside the SVG itself.
- Hover changes fade in Plasma's short duration (`Kirigami.Units.shortDuration`) where we draw them.

## 4. Shapes

- **Every control is a rounded rectangle with `radius.control` (6 px)**: buttons, tool buttons,
  icon-only buttons (2026-12-12: they were circles in apps), list rows, bar items, tiles. Items inside a
  control (menu rows, chips, spin buttons, the focus frame) take `radius.small`, check boxes `radius.tiny`.
  No radius is written by hand: QML uses `{{radius_*}}`, Union CSS `var(--mk-radius-*)`.
- **Pills and circles stay round** whatever the scale: radios, switches, slider and scroll handles,
  progress bars, the desktop dots.
- **Thumbs and wells** (2026-12-21): a switch's, slider's or dial's thumb is the palette's `knob`
  (light grey on the dark variant, white on the light one, as macOS's) over a soft shadow; an
  unchecked check box or radio is a `well` (a grey fill on dark; white on light, parted from the
  window by the soft `opacity.well_shadow`, never an edge line); a switch that is off is a `track`.
  The mark on the control blue (tick, dot, dash) is `on_accent`, white, in both variants. A
  disabled button sits halfway between a button and the window, quieter than a live one.
- **Window buttons follow the one hover** (minimise, maximise, close, 2026-12-13; until then
  Firefox-style circles): a muted glyph; under the pointer a rounded rectangle in the hover fill
  (`state.hover`, pressed `state.press`) with the glyph in the text colour; close is no different (a
  pink fill, then a red tint, both read as heavy). The same rule reaches the small buttons that
  stand for them: tab close buttons (Union, Konsole).
- **Title bar buttons are circles** (2026-12-21): 24 px, 3 px apart, the text colour at
  `state.title_button` (0.09) at rest too, hover or press added on top, the glyph in the text
  colour (muted while the window is unfocused). In Aurorae, in GTK (KDE draws GTK's buttons from
  ours), in JetBrains' title bar (at its own 20 px) and on Union's dock and sub-window title bars.
  12 px apart they read as loose tiles. The circle is the one exception to the rounded rectangle
  (the user's pick over the square).
- **A tab's close is a small title bar button** (2026-12-21, the user: "every tab bar does as it
  likes"): a 16 px circle at `state.title_button` at rest too, hover or press on top, and a small x
  inside it, Ion's `my-kde-button-close` (x from 5 to 11 on the 16 grid, 1.5 wide; its numbers are
  `BUTTON_CLOSE_*` in `src/ion/sym_status_kit.py`, the one source). Each toolkit is reached its own
  way: Union names Ion's icon (it draws the close icon over the whole button and ignores
  `icon-size`), Konsole's too; JetBrains gets SVGs drawn from the same numbers; GTK cannot swap an app's
  icon from CSS, so it scales the app's own x to the same span (its line comes out thinner, about
  1 px against 1.5). **Limits**: VS
  Code's tab close has no themeable shape or resting fill; Dolphin's "+" (new tab) cannot be reached
  in Union 6.8, whose tool buttons carry no parent context, so it stays a plain tool button.
  A notification's close takes the same circle through the icon: Plasma draws it with
  `window-close`, so Ion's `window-close` is the x in its circle (`window-close-round`), while
  `window-close-symbolic`, which apps put in their own buttons, stays the plain x.
- **The browsers' window buttons** (2026-12-21): Firefox and Chrome keep their own tab strips and
  toolbars; their window buttons are the title bar's 24 px circles, 3 px apart, KWin's glyphs.
  Firefox from a generated `userChrome.css` (fills mixed from its own text colour, glyphs in the
  palette's per Firefox's scheme and focus); Chrome from its GTK theme, so from our GTK layer.
- Pills (fully round ends) only for the current desktop dot and things that read as one token.
- Surfaces: windows square (since 2026-12-15; rounded before), popups 10 px, tooltips 6 px, the bar 12 px when it floated (on the edge since 2026-12-15).

## 5. Colour use

- Accent: focus rings, the current desktop, links, the focused field's
  edge, the clock's open-app marks. Not on hover, not on large fills.
- Status colours are text too (KDE writes Dolphin's git states, messages and KRunner's results in
  them): 4.5:1 on the window, the view and popups in both variants, and 6 L* apart in normal vision
  and simulated protanopia and deuteranopia (`check.py`). On the light variant that leaves the
  yellow a dark ochre and the red a dark crimson (2026-12-21).
- Status colours mean a threshold: the usage widget's values turn `neutral` above 80 % and
  `negative` above 95 %, the same steps the alarms use.
- A selected row is the accent in full with white text, as macOS (2026-12-21; from 2026-12-11 a dark tint).
- Light variant: macOS's light greys, views in white (2026-12-21; "Ion Mist" before, with no pure white).

## 6. Layout and the bar

- The bar sits on the top edge, not floating (2026-12-15; from 2026-12-11 it floated in Plasma's
  own 8 px gap with `radius.panel` corners), in `bg0`, a step darker than the windows, with no edge
  line (2026-12-16: in the window colour a maximised window met it with only the hairline between
  them, which read as a stray line) and no shadow (Plasma kept a bar's
  shadow when it docked, and it lay on a maximised window's title bar as a band, 2026-12-14). Groups: system menu | desktop dots | active app | its menus (Global Menu) ...... usage | tray | Control Center | clock (macOS's menu bar, 2026-12-21; the clock was centred before, only the date and time since 2026-12-15).
- **Separators** (`org.mykde.separator`, drawn by `_shared/Hairline.qml`) land on whole screen pixels,
  `round(scale)` thick (2 at 1.8, as thick as the panel's edge; before 2026-12-15 the same line drew
  1 or 2 px by where it fell). One follows the system menu (none from 2026-12-16 to 2026-12-21, while
  the bar and the dock were one L).
  They are an 18 px line in `border`, the same as the line before
  the active app's name. Use them to close a group, not between every item.
- Bar text is small; numbers in the monospace font with a fixed width (`TextMetrics` on the widest value) so
  the bar does not shift as values change.
- **The system menu** (2026-12-21, macOS's Apple menu): the theme's mark at the bar's left, at the
  tray's glyph size, opens a Plasma popup (so it is glass) of plain rows in groups parted by room:
  About This Computer, System Settings…, Discover…, Recent Items (opens in place, a chevron), Force
  Quit…, Sleep, Restart…, Shut Down…, Lock Screen, Log Out. The current row is the selected row.
  Force Quit is a window of our own, rows as any list, its question in place of its buttons.
- **The Control Center** (2026-12-21, macOS's): the two-switch glyph before the clock opens a Plasma
  popup (glass) of tiles, `space.gutter` apart. A tile is the text colour at `state.tile` (0.06)
  over the glass, `radius.window` corners; a tile that does something on a click adds the one hover
  (and press) on top. A switch is a circle: on, the accent's selected tone with `on_accent` glyph
  (as a selected row); off, the text colour at `state.press`. Names DemiBold, states in the small
  font at 0.7. A list opened from a tile (Wi-Fi, outputs) replaces the tiles in place, under a back
  chevron; its rows take the hover, the one in use its glyph in the selected circle. Headings carry
  their way into more as a quiet "name ›" at the right, as macOS's "Built-in speakers ›".
  Apps whose tray icon is idle are rows under a quiet "In the Background" heading (small font,
  0.7), each the app's own icon and name, and stay off the bar until they ask for attention.
- **The mouse pointer** is macOS's (ful1e5's "macOS" cursors, black, the store's nearest,
  2026-12-21): not drawn from the palette, chosen once, a later pick of the user's stays.
- **Task bar** (`org.mykde.tasks`, 2026-12-23): the top bar's twin on the bottom edge (`panel.height`, bg0
  glass). A pill per window as the clock's: rest 0.05, hover and press on top, the window in use at
  `state.task_active` with DemiBold text, a window that wants attention in `neutral` at 0.25, a
  minimised one at 0.7. At most `panel.task_width` wide; under 72 px the icon alone.
- No dock since 2026-12-21 (from 2026-12-14 an optional one at the left; its notes are in the git
  history).
- No graphs, meters or animation in the bar itself (mini graphs were tried for usage and dropped as
  clutter, 2026-12-12); detail goes in the click popup.

### Alignment (2026-12-14)

Every surface has one content line on each side. Every strip of it (toolbar, tab bar, path bar,
list, status bar; a popup's header, body and footer; a dialog's form and its button row) starts its
first drawing, an icon or a letter, `space.gutter` in from the left edge and ends its last the same
distance from the right, within `space.tolerance`. A hover or selection box may reach past the line;
the drawing inside it may not. A strip packed to one side (a toolbar, a tab bar) answers for that
side only; centred titles and column headers are not strips.

The line is measured, not chosen: it is where KDE's compiled pieces sit, which data cannot move
(Dolphin's places button and status text, 10 px). Everything the theme can move goes to them:
Union paddings, Dolphin's settings, our own QML, which reads the token (`{{space_gutter}}`).

In our own popups (the system menu, the usage popup) the line is `smallSpacing` in from the
popup's content edge. Lists reach out by their rows' inner padding, so a row's icon and its last
text sit on the line while its hover box runs past it, and by their scroll bar's width on the right,
so the scroll bar sits outside the line. An icon-only or text button at the end of a strip takes a
negative margin of its own padding: its glyph or text ends on the line, its box past it. In a grid
of tiles the tiles' boxes run from line to line; the icons in them are centred.

Check it with `tools/measure.py` on a screenshot (the window's inner edges and one band per strip;
it marks a band off the line). Write down what cannot be moved, with its measurement, under
section 8.

## 7. Per-surface notes

| Surface | Made by | Notes |
| --- | --- | --- |
| Qt apps (Dolphin, Konsole, Kate, Settings) | Union CSS over Union's Breeze style | **No colour as a value**: write `var(--mk-…)`; `tokens.css` reads each from the KDE colour scheme (`UNION_SLOTS` in `tools/build.py`), because Union keeps an open window's widgets on the style they were first drawn with and only scheme colours follow a dark/light switch (2026-12-23). `src/union/contents/css/overrides.css`; a rule that does not match draws Breeze, so check it live. **Union keeps the first definition of a variable**: our values live in `tokens.css`, imported *before* Breeze; a variable set in `overrides.css` reaches only our own rules |
| Plasma popups, tray popups, bar | Plasma style SVGs we generate (`build_plasma_style`) + `FallbackTheme=default` | any `widgets/*.svg` we do not ship falls back to **Breeze**; that is how the outlined "All apps" hover appeared. When a Plasma element looks foreign, first check whether we ship that SVG. The same holds for icons: plasmashell looks an icon up in the Plasma style's `icons/<file>.svg` before the icon theme, and a missing file falls back to Breeze's drawing. The bar's frame (`widgets/panel-background.svg`) is filled with the variant's `bg0` itself, not the colour scheme's background, and has no edge line. `widgets/line` is Plasma's separator between a panel and the popup it opened (and between groups in KRunner and tray lists): ours draws nothing (2026-12-21; the panel colour from 2026-12-16 showed as a groove in KRunner once the bar and popups were glass; Breeze's light line before that). `widgets/menubaritem` draws the Global Menu's titles on the bar in the one hover, 3 px in from the bar's edges (2026-12-21; Breeze's was a full-height block in the highlight colour). `install.sh plasma` puts an empty file in our style for each of the installed default style's, so the tray and panel take Yaru from the icon theme (2026-12-14: Breeze's update, clipboard, volume and network icons showed there). Past that file, a name Yaru lacks still falls to Breeze's thin line drawing beside Yaru's: the tray's names (bell, Bluetooth, night light, Wi-Fi strength) are mapped onto Yaru's drawings in `yaru.py`'s `KDE_NAMES` (2026-12-15). Icons apps send to the tray as pictures (Freelens, Slack, Cloudflare WARP) are theirs: no theme reaches them, and unlike macOS's template images nothing makes them one colour; Teams has a one-colour icon of its own, which `apps` selects. `widgets/switch.svg` draws Union's switch, one piece (three pieces left a seam at 1.5); `checkmarks`, `radiobutton`, `lineedit` and `scrollbar` draw Union's check box, radio, text field and thin scroll pill (2026-12-13: Breeze's unchecked radio was nearly invisible). Frames come in `translucent/`, `opaque/` and `solid/`: `solid/` is named directly by the bar when it turns opaque and by PC3 menus, combo box lists and tooltips (with an empty `shadow` frame round them). The check box's frame is `widgets/button`'s; the checkmark element is the whole filled box, since Plasma fades it in over the frame |
| GTK apps (Firefox's dialogs, GNOME tools) | Breeze GTK, coloured by KDE's `colors.css`, plus our layer `src/gtk/gtk.css` | a marked block in the user's `gtk.css` at user priority: control corners, hover without an outline, tabs like Union's, checked buttons in the selection tint, GTK4 title buttons from KDE's renders of our decoration. **User priority beats specificity against the theme, not within our file**: a broad rule of ours (`headerbar button`) outranks our own `.linked` corners unless kept low. Flatpaks: a read-only grant of both GTK folders (checked 2026-12-13 with a GTK3 Flatpak, both variants). **libadwaita apps** (GTK4 GNOME tools, zenity) ignore Breeze GTK and KDE's `colors.css` (it names only `*_breeze` colours): the layer's GTK4-only part sets libadwaita's custom properties on `:root` from the palette (`--window-bg-color`, `--accent-bg-color`…, text on fills in the editor ground as in VS Code) and maps its corners, which it writes as numbers (18, 15, 12 px), onto our scale. `gtk.py` keeps that part out of GTK3's file, which cannot parse it |
| Our widgets | QML under `src/plasmoids/` | colours and states only from `Palette.js` |
| Window frame | Aurorae SVG (`decoration_svg`) | Yaru's window glyphs (`src/yaru/glyphs.json`) in the one hover (close alike), centred title, the title bar in the `header` tone; no shadow, no outline and no side or bottom frame (2026-12-16: KWin's border size `None`, its invisible resize borders stand outside the window) |
| Terminal | Konsole scheme + its XMLGUI files, tabs by Union, toolbars trimmed (`src/konsole/konsole_ui.py`) | hover from `state.hover`, the open tab in the `selection` tint; the tab bar in the `header` tone, tabs only with two or more, a faint close x on each; one toolbar, New Tab and Split View as icons, never none (Konsole crashes on right-click without a toolbar) (2026-12-16) |
| Alt+Tab | `src/switcher` QML | the one hover; the chosen preview in a light wash of the highlight |
| Splash | `src/look-and-feel/contents/splash/Splash.qml` | the theme's mark (Ion's `my-kde-mark-symbolic`, a mask in `fg`) on `bg0`, a 2 px progress line in the accent; no spinner |
| Window motion | KWin's own effects (`c_settings`) | macOS-like: Scale opens and closes, Magic Lamp minimises as a genie (2026-12-15) |
| Editors | Kate theme, VS Code extension | token colours shared |
| Icons | Ion, our own set (`src/ion/*.py`, built by `tools/ion.py`), with Ubuntu's Yaru 26.04 (`src/yaru/`) under it | every app in one 112 px frame on a 128 canvas with a 6-unit margin round it for its soft shadow (macOS's; until 2026-12-21 zero margin), the dark frame with a light graphite rim, only the inside changes; symbols on a 16 grid in the text colour, accent baked per variant, written as fills only with every cut a real hole and status parts named for GTK too, so KDE and GTK draw them alike on every ground (`outline.py`, `knockout.py`; a part in the window's colour standing in for a hole is a bug); folders, drives and file types share one folder and one page. Colours only from the palette's `icons` block; brand apps show their real logo in their maker's colours (`icons.brands`). Each variant's icon theme is an `index.theme`: Ion, then `my-kde-symbolic` (Yaru's monochrome icons in the text colour, made by `yaru.py`), the accent's Yaru themes, then Breeze and hicolor for names neither draws. Every round is checked by eye in both variants and at 16 px; `docs/ion/*.png` show them all |

**Complementary is dark in both variants** (2026-12-13). Plasma's lock and logout screens draw with
the Complementary set on the wallpaper or a black backdrop; a light Complementary made the light
logout screen unreadable. It is built from the dark palette for every variant, as Breeze Light does.

## 8. Known limits (Plasma draws these in compiled code)

Accept these unless the user asks otherwise. Each was probed.
- **Tray icons have no hover fill.** The system tray's QML is compiled into its plugin and only
  brightens the icon (`active`). Our widgets beside it do have the fill.
- Dolphin's free-space bar (`KCapacityBar`): Union does not draw it; KF6 paints its own gradient.
- Dolphin's places panel rows: KIO's own delegate (`kfileplacesview.cpp`), at compiled offsets: the
  icon 4 px from the row's edge, the text 4 px after it, a section heading 6 px in; the row height
  comes from the style. What moves: the icon slot (22 px puts Ion's 16 px glyph 3 px inside it), and
  the whole view, by a Qt style sheet Dolphin starts with (`space.sidebar`, 6 px, a workaround the
  user approved on 2026-12-21; the fix belongs in KIO). The panel opens `space.sidebar_width`
  (229 px) wide, written once into Dolphin's window state. The section headings (Places, Remote,
  Recent, Devices) cannot go. The disks' icons come from Solid with emblems, not from the places
  file, so they stay Ion's drive icons. Dolphin names the trash `user-trash`/`user-trash-full`
  whatever the places file says (`dolphinplacesmodelsingleton.cpp`): Ion draws those names as the
  glyph in the 22 px slot and as the framed tile at every other size.
- **Alignment, Dolphin** (measured 2026-12-14, logical px, line 10): path bar 8.7 / 14.0 (left /
  right), list 12.0 / 7.3, status bar 9.3 / 11.3, tabs 13.3, toolbar 18.7. The toolbar's first
  button sits on the line; Yaru's back chevron is drawn in the middle of its 24 px box, so the
  drawing starts 9 px further in. The places button and the status text are KUrlNavigator's and
  Dolphin's own layout; the list cannot come closer than its expander arrows.
- **Alignment, System Settings** (measured 2026-12-14, Colors page, logical px, left / right): the
  sidebar's top-level rows 10.7 (on the line; child rows are indented as a tree), its Back button
  22.0 and menu button 16.7; the page's title 18.0 / 15.3, search field 5.3 / 8.0, footer buttons
  8.0 / 22.7. All of these are Kirigami's page, header and footer paddings, constants in its QML that
  Union's CSS does not reach, so they stay as KDE has them.
- **Alignment, window frame** (2026-12-23, the user): the close button's circle stands 5 px from the
  window's right edge, as from its top (Aurorae `TitleEdgeRight`, Firefox's end spacing; GTK's header
  bars keep 6). Until then its bare glyph was put on the content line, which left the circle 10 px in.
  The title is centred, so the left
  side has nothing to line up.
- **Alignment, Plasma's popups** (measured 2026-12-14, the tray's "Status and Notifications",
  logical px from the popup's edge): items 16, the heading 20. The heading's offset is the tray's
  own compiled QML (`PlasmoidHeading` takes no padding from the SVG's margin hints), so it stays.
  Alt+Tab is a grid of tiles (ours), each with its thumbnail and caption on one inner line.
- **The bar's last screen pixel column** (measured 2026-12-15, eDP-1 at scale 1.8): KWin sees the
  screen as 2133 px wide (3840 / 1.8 = 2133.33), so a full-width panel ends at 3839.4 and the last
  column of the bar stays black. Plasma sizes panels in whole logical pixels; a scale that divides
  the screen evenly (1.5, 1.6, 2) has no such column. Not ours to change from data.
- **Bar spacing** (measured 2026-12-15, screen px at 1.8): system menu (then the launcher grid) to the first separator 29,
  separator to the desktop dots 32, the dots unmoved since that separator went (2026-12-16); dots / line / app icon 33 / 31; usage / line / tray 29 / 26 (the tray's
  first slot pads its icon itself).
- **Alignment, GTK and editors** (measured 2026-12-14, logical px): a libadwaita dialog (zenity) keeps
  its own 23 px margin, with its label, list and buttons on one line; the list's column titles
  start 4 px after the rows' text, GtkTreeView's own layout (header padding does not move it). VS
  Code: menu 6.7, notification banner 12.0, status bar 20.7 / 20.7, layout buttons 8.7 on the
  right, all its own layout, which a colour theme cannot set. PyCharm (Islands): toolbar 11.3 /
  14.7, project tree 11.3 / 10.7, status bar 13.3 / 16.7, the IDE's own. On Plasma a GTK app's file dialog is
  KDE's (the portal), lined up with the rest.
- **Alignment, Konsole** (2026-12-14): the toolbar's first icon, the first tab's title and the
  terminal text all start 12 px in. The terminal's is the profile's `TerminalMargin` (9) plus the
  view's frame; the tab bar is Union's, as Dolphin's (its first title stands 2 px further left, 10 px). The right side has no text of
  its own to line up: the terminal wraps where its columns end.
- System Settings › Colors: the scheme cards draw their button and list rows with the *active*
  scheme, not the card's, so a light card under a dark theme shows a dark button and near-invisible
  "Normal text" (Breeze Light too). Union reads colours from the system scheme and ignores the
  per-item `Kirigami.Theme` the card sets; stock Union Breeze does the same (probed 2026-12-13).
- System Settings page titles drop an `&` ("Wi-Fi  Networking"): stock Union Breeze does the same
  (probed 2026-12-13), it is read as a keyboard mnemonic upstream.
- **KeePassXC runs on Breeze's style** (2026-12-16, the user's pick; our colours stay): its page lists (Settings,
  Edit entry) set the text under the icon, and Qt asks for it centred (`displayAlignment`), which
  Union's `ItemViewElement` never reads: the names stand at the left and long ones are cut.
  `itemviewitem[display="text-below-icon"]` and its `> text` child did not reach it (the list draws
  through its own `QProxyStyle`). Selected table rows show a 2 px seam at each column at 1.5x: every
  cell paints its own piece and the shared edge is half-covered by both; a 1 px overlap
  (`inset-left: -1px`) broke the group box titles. With `-style breeze` both are right, with Breeze's
  lines and look, so its menu entry starts it that way (`src/apps/apps.py`). The colour scheme's `contrast` (0) also had to change for it: its
  unlock box is filled with Qt's Light role. The Flatpak's KDE libraries ignore `contrast` (always
  7, a near-white box), so KeePassXC is meant to run from Fedora's package.
- A QtQuick app open during a dark/light switch can crash (Discover: twice in about eight switches,
  2026-12-13): the stack ends in Union's own `IconPropertyGroup::color` while the style reloads.
  Not reproducible from any single step (style, colours, icons, Plasma style alone never did);
  upstream, the app just needs reopening.
- Discover shows AppStream's own icons, the PNGs cached with the catalogue, for installed apps too
  (Akregator, Ark, Kate in colour; fonts as a black "Aa" that nearly vanishes in the dark variant,
  Breeze Dark too). The icon theme is not asked, so Yaru cannot reach it (2026-12-13).
- KRunner selects the row under the pointer, so hover shows the selection tint, not the neutral
  lift: compiled into KRunner.
- Still Breeze's (2026-12-13 sweep): a tail of app-specific actions in Okular, Gwenview and Kdenlive (pens, paper colour, timers).
- "Configure for System" in Notifications settings shows the Plasma logo (`plasma-symbolic`): a
  brand mark, left alone like Firefox's and Fedora's.
- Union's dial handle size; the lock screen's QML (layout and blur are Plasma's);
  the logout screen and OSDs (shell package).
- Windows cast no shadow (2026-12-16, the user): the decoration's shadow pieces keep their size and
  draw nothing (`DECO["shadow"]` 0 in `tools/build.py`), and GTK's client-side windows keep only the
  hairline (`src/gtk/gtk.css`). Popups, menus and tooltips have none either (the same day, the
  user): the Plasma style's frames get shadow size 0, Union's `menu`, `popup` and `tooltip` and its
  `--popup-shadow-size` and `--dialog-shadow`, GTK's popovers and menus and VS Code's
  `widget.shadow` are cleared. Shadows inside a window (cards, a switch's knob) stay.
- At the fractional scales (1.25, 1.75) a window's bottom edge can sit half a device pixel off, softer
  on some window sizes than on others: KWin rounds the window to device pixels, the decoration cannot
  choose where. Every piece of the decoration itself is a multiple of 4 px so that it lands on whole
  device pixels at 1.25 and 1.75 (`tools/build.py` refuses to build otherwise).
- A KDE app open during a dark/light switch keeps the old variant's Union style until it restarts
  (2026-12-15, seen in Dolphin: the path bar and the open tab stayed dark on the light window, the
  path's text unreadable). Union's widget style (`UnionWidgetsStyle.so`, Plasma 6.8) does not take a
  changed `unionStyle` while it runs; the colour scheme does reach it, so whatever draws from the
  palette turns, and what our CSS colours stays. Toggling `widgetStyle` with a notification did not
  reload it. A new window of the same app is the old process, so it keeps it too; quitting the app
  and opening it again is the cure. The shell takes the change (Plasma 6.8).

## 9. Quality checklist

Run through this for every visual change. Something is done when it was installed in Plasma and
looked at, in **both variants**, at the scales in use (every screen at 1.5 since 2026-12-21).

**Static:** `python3 tools/check.py` (palette, no hand-written colour, contrast, deterministic build,
outputs parse), `bash -n install.sh`. It also checks the status colours with Night Light on (Plasma's
default 4500 K, both ways KWin may apply it): at least 20 delta E apart and 3:1 on the window. A
screenshot cannot show this, the tint is applied at the output. Not covered: red-green colour
blindness *and* Night Light together, where positive and negative fall to about 2-6 L* apart in the
dark variant.
Motion was audited on 2026-12-13: every animation in our QML takes `Kirigami.Units` durations (so
Plasma's 0.8 factor applies), the CSS has no transitions, the terminal cursor and the launch feedback
do not blink. A new animation keeps to that; a hard-coded millisecond is a bug.

**Live, every time a control or surface changes:**
1. **Hover sweep.** Point at every interactive thing the change touches *and its neighbours*, take a
   screenshot each, and lay the crops side by side: the fill has the same strength, radius and size as
   its neighbours, no outline, no accent. Do the bar, the popup it opens, and the app surfaces.
2. **Pressed and open.** Click and hold; open the popup. The open state stays at `state.press`.
3. **Keyboard.** Tab and arrows through it: a focus ring or the selection tint is visible, and the
   pointer resting elsewhere does not fight it.
4. **Disabled and empty.** Disabled controls are `faint`; empty lists and zero values look intended.
5. **Both variants.** Repeat 1-4 in light.
6. **Edges and corners.** Zoom 3x on corners of popups, the bar and frames: no grey squares, seams,
   1 px gaps or blurry half-pixel lines (1.5 blurs odd sizes, 1.25 and 1.75 anything that is not a
   multiple of 4 px).
7. **Text.** Nothing truncated or clipped (monospace columns, translations of longer strings), no
   jitter when numbers change.
8. **Edges line up.** Measure the changed surface with `tools/measure.py` (section 6, Alignment):
   every strip within the line, both sides, both variants. A strip that cannot move is listed in
   section 8 with its number.
9. **Foreign look.** Anything that still looks like Breeze is either an SVG or CSS rule we do not ship
   yet, or a known limit (section 8). Find out which, write it down.

**Icons, in every round and before every release** (2026-12-21, the user: a standard, both variants):
1. `python3 tools/ion.py check` (also in `check.py`): every app frame parts from the bar, the window,
   a view and a popup of both variants by `icons.shadow.min_separation` through its tone, its rim or
   its shadow; every colour a symbolic icon takes, with every accent, reads 3:1 on each of them.
2. `python3 tools/ion.py grounds` (`release.sh prepare` runs it): `build/ion-grounds/`, every icon on
   the four grounds of both variants, apps and items at 32 px, symbolic at 16 and 24. Look at every
   sheet: nothing fades into a ground, nothing glares on one.
3. Live: the bar and the Control Center in both variants, cropped from a screenshot at the scale in
   use, the tray's icons and the battery side by side with the bar's own glyphs.

**When a decoration, the bar or a corner changes:** every scale the user may pick, 1.0, 1.25, 1.5, 1.75
and 2.0, in both variants, and two screens at different scales (a fractional one on the second), with a
window moved across. Checked on 2026-12-13 (two screens) and 2026-12-14 (all five scales, both variants:
bar, launcher, KRunner, menus, notifications, Alt+Tab, Dolphin, Konsole, System Settings, GTK, window
buttons; the decoration's corners were fixed then), the wallpaper fills both screens, the bar stays on
the primary screen (Plasma's default). Two screens: the laptop and the 4K monitor (in a VM, the skill's
Debugging section).

**When an icon, the Plasma style or a colour changes:** the shell surfaces too, in both variants.
Notifications (normal, critical, with actions; the history with Do not disturb on and off), the
volume and brightness OSD (it fades: capture about 0.7 s after `osdService.volumeChanged`), KRunner
results, Discover (home and installed) and a few System Settings pages (Notifications, Colors,
Display, Sound). First checked on 2026-12-13; that pass found Breeze's switch and Breeze icons in
plasmashell (section 5, Plasma popups) and our gear drawn as a sun.

## 10. Working method

- Visual direction belongs to the user: propose options (a canvas with both variants), let them pick,
  record the choice with its date in `CLAUDE.md` and fold the rule into this file.
- When the user corrects one place, look for the same pattern everywhere (the hover audit of
  2026-12-12 began with one widget's highlight being smaller than its neighbour's).
- After a change, report what was checked live and what was not.
