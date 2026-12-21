// The dock was removed from my-kde (2026-12-21, the user). install.sh runs this once on a session
// that still has the dock an earlier release added: it removes that panel (and only it), puts the
// launcher back on the top bar where the dock had taken it from, and src/bar/panel_order.py
// puts it in its place.
var n = 0;
panels().forEach(function (p) {
    p.currentConfigGroup = ["General"];
    if (p.readConfig("myKdeDock", "") === "true") { p.remove(); n++; }
});
// the launcher goes back to the top bar, where it stood before the dock took it (add.js)
panels().forEach(function (p) {
    p.currentConfigGroup = ["General"];
    var at = p.readConfig("myKdeLauncherAt", "");
    if (at === "" || p.widgets("org.mykde.launcher").length) return;
    var o = String(p.readConfig("AppletOrder", "")).split(";").filter(function (x) { return x !== ""; });
    var l = p.addWidget("org.mykde.launcher");
    var s = p.addWidget("org.mykde.separator");   // between the grid and the desktop dots, as the layout has it
    o = o.filter(function (x) { return x !== String(l.id) && x !== String(s.id); });
    o.splice(Math.min(parseInt(at, 10) || 0, o.length), 0, String(l.id), String(s.id));
    p.currentConfigGroup = ["General"];
    p.writeConfig("myKdeOrder", o.join(";"));   // panel_order.py makes it the AppletOrder
    p.writeConfig("myKdeLauncherAt", "");
});
print("removed " + n);
