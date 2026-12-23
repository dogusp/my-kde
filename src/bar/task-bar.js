// The task bar (2026-12-23, the user): the open windows side by side (org.mykde.tasks) on a bar at the
// bottom edge, the top bar's twin: its height, its tone, as long as the screen, always there.
// The layout script carries this file as it is, and install.sh --task-bar runs it on the panels you
// have. Marked in the panel's own config, so a second run adds none and --no-task-bar and --uninstall
// remove only it.
(function () {
    var have = panels().some(function (p) {
        p.currentConfigGroup = ["General"];
        return p.readConfig("myKdeTaskBar", "") === "true";
    });
    if (have) { print("have"); return; }
    var bar = new Panel("org.kde.panel");
    bar.location = "bottom";
    bar.height = {{panel_height}};
    bar.hiding = "none";
    try { bar.floating = false; } catch (e) {}
    try { bar.lengthMode = "fill"; } catch (e) {}
    bar.currentConfigGroup = ["General"];
    bar.writeConfig("myKdeTaskBar", "true");
    bar.addWidget("org.mykde.tasks");
    print("added:" + bar.id);
})();
