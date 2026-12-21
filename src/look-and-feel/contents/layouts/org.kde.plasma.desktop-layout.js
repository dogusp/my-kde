// my-kde panel layout: one top bar, as macOS's menu bar (2026-12-21).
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
panel.addWidget("org.kde.plasma.systemtray");   // install.sh puts the bell in its shown items
panel.addWidget("org.mykde.controlcenter");      // Wi-Fi, sound, Do Not Disturb… as macOS's

var drawer = panel.addWidget("org.mykde.clockdrawer");   // at the right end, as macOS's clock
drawer.globalShortcut = "Meta+Space";
