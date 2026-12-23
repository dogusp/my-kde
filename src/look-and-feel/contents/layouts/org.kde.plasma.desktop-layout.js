// my-kde panel layout: a top bar, as macOS's menu bar (2026-12-21), and the open apps at the bottom
// (2026-12-23).
//   left:   system menu | desktop dots | active app | its menus (Plasma's Global Menu)
//   middle: empty
//   right:  usage (CPU, memory, network) | system tray | Control Center | clock (a month calendar on click)
// One flexible spacer pushes the right group to the end. Existing bars are moved to this once by
// install.sh (src/bar/menu-bar.js, src/bar/control-center.js, which also takes the tray's arrow away).

panels().forEach(function (p) { p.remove(); });

var panel = new Panel("org.kde.panel");
panel.location = "top";
panel.height = {{panel_height}};
panel.hiding = "none";
try { panel.floating = false; } catch (e) {}  // on the edge (2026-12-15; it floated before)
try { panel.lengthMode = "fill"; } catch (e) {}

// a separator between the system menu and the desktop dots (2026-12-21, the user)
panel.addWidget("org.mykde.launcher");          // Meta opens Overview; the launcher is on Alt+F1
panel.addWidget("org.mykde.separator");
panel.addWidget("org.mykde.desktops");
panel.addWidget("org.mykde.activeapp");
panel.addWidget("org.kde.plasma.appmenu");      // the active app's menus, as on macOS
panel.addWidget("org.kde.plasma.panelspacer");
panel.addWidget("org.mykde.sysmon");             // CPU, memory and network
panel.addWidget("org.mykde.separator");
// The tray as the Control Center needs it, from the start: this script also runs when System Settings
// applies the theme's layout, where install.sh (src/bar/control-center.js) has no part, and the new
// tray came with every system item and its arrow (2026-12-23). A plugin the tray does not know yet is
// added by itself, so the ones left out are named as known.
var tray = panel.addWidget("org.kde.plasma.systemtray");
var KEPT = ["org.kde.plasma.battery", "org.kde.plasma.cameraindicator", "org.kde.plasma.notifications", "org.kde.plasma.keyboardindicator"];
var MOVED = [
    "org.kde.plasma.networkmanagement", "org.kde.plasma.bluetooth", "org.kde.plasma.volume",
    "org.kde.plasma.brightness", "org.kde.plasma.mediacontroller", "org.kde.kscreen",
    "org.kde.plasma.devicenotifier", "org.kde.plasma.clipboard", "org.kde.kdeconnect",
    "org.kde.plasma.vault", "org.kde.plasma.dwellclicker", "org.kde.plasma.weather",
    "org.kde.plasma.manage-inputmethod", "org.kde.plasma.printmanager", "org.kde.plasma.keyboardlayout"
];
tray.currentConfigGroup = ["General"];
tray.writeConfig("knownItems", KEPT.concat(MOVED));
tray.writeConfig("extraItems", KEPT);
tray.writeConfig("shownItems", ["org.kde.plasma.notifications", "org.kde.plasma.battery"]);
tray.writeConfig("disabledStatusNotifiers", ["Xwayland Video Bridge"]);
panel.addWidget("org.mykde.controlcenter");      // Wi-Fi, sound, Do Not Disturb… as macOS's

var drawer = panel.addWidget("org.mykde.clockdrawer");   // at the right end, as macOS's clock
drawer.globalShortcut = "Meta+Space";

// {{task_bar_js}}
