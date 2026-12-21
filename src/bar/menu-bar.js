// The bar as macOS's menu bar (2026-12-21, the user): the clock at the right end, after the tray, and
// the active app's menus (Plasma's Global Menu, org.kde.plasma.appmenu) after its name; the middle
// stays empty. install.sh runs this once per bar that holds our clock: DONE names the panels done
// before, so a bar the user rearranges afterwards is left as they made it.
//   launcher | separator | desktops | active app | menus ......... usage | separator | tray | clock
// A script can add a widget only at a panel's end and cannot reorder, so the wanted order goes in
// myKdeOrder and src/bar/panel_order.py makes it the AppletOrder with the shell stopped.
// Prints "done:<panel>:<menu id or ->:<removed spacer id or ->" per bar it changed.
var done = ",DONE,", out = [];
panels().forEach(function (p) {
    var clocks = p.widgets("org.mykde.clockdrawer");
    if (!clocks.length || done.indexOf("," + p.id + ",") >= 0) return;
    p.currentConfigGroup = ["General"];
    // an order another bar script of this run asked for comes first (src/bar/panel_order.py writes it)
    var order = String(p.readConfig("myKdeOrder", "") || p.readConfig("AppletOrder", "")).split(";").filter(function (x) { return x !== ""; });
    var clock = String(clocks[0].id), at = order.indexOf(clock);
    if (at < 0) return;   // no order saved yet: Plasma has not laid the bar out, try on the next run
    var byId = {};
    p.widgets().forEach(function (w) { byId[String(w.id)] = w; });
    // the spacer after the clock kept it in the middle; at the end one spacer (before it) is enough
    var spacer = "-", next = byId[order[at + 1]];
    if (next && next.type === "org.kde.plasma.panelspacer") {
        spacer = order[at + 1];
        next.remove();
        order.splice(at + 1, 1);
    }
    order.splice(at, 1);
    order.push(clock);
    var menu = "-";
    if (!p.widgets("org.kde.plasma.appmenu").length) {
        menu = String(p.addWidget("org.kde.plasma.appmenu").id);
        var app = p.widgets("org.mykde.activeapp"), after = app.length ? order.indexOf(String(app[0].id)) : -1;
        if (after < 0) {
            var l = p.widgets("org.mykde.desktops").concat(p.widgets("org.mykde.launcher"));
            after = l.length ? order.indexOf(String(l[0].id)) : -1;
        }
        order = order.filter(function (x) { return x !== menu; });
        order.splice(after + 1, 0, menu);
    }
    p.currentConfigGroup = ["General"];
    p.writeConfig("myKdeOrder", order.join(";"));
    out.push("done:" + p.id + ":" + menu + ":" + spacer);
});
print(out.join(" "));
