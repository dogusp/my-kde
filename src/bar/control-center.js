// The Control Center on the bar (2026-12-21, the user): our widget right before the clock, and the
// tray's arrow gone. Plasma draws that arrow only while the tray hides something, so the tray keeps
// only what shows by itself or not at all: the bell and the battery (shown), the camera and Caps Lock
// (Plasma shows them only while in use). The system items moved into the Control Center; the rest
// had no job here and sat behind the arrow. Xwayland Video Bridge's icon is passive whenever no X11
// app shares the screen, so it is turned off in the tray (the KDE portal shows its own indicator while
// the screen is shared). An app's own icon is left alone.
// install.sh runs this once per bar holding our clock: DONE names the bars done before, so the
// user's later changes stay. Prints one "done:<panel>:<widget>:<tray>:<items taken out, + joined>:<sni>"
// per bar it changed; --uninstall reads them back.
var MOVED = [
    // into the Control Center
    "org.kde.plasma.networkmanagement", "org.kde.plasma.bluetooth", "org.kde.plasma.volume",
    "org.kde.plasma.brightness", "org.kde.plasma.mediacontroller", "org.kde.kscreen",
    "org.kde.plasma.devicenotifier", "org.kde.plasma.clipboard", "org.kde.kdeconnect",
    // passive extras with no job here: each would bring the arrow back
    "org.kde.plasma.vault", "org.kde.plasma.dwellclicker", "org.kde.plasma.weather",
    "org.kde.plasma.manage-inputmethod", "org.kde.plasma.printmanager", "org.kde.plasma.keyboardlayout"
];
var SHOWN = ["org.kde.plasma.notifications", "org.kde.plasma.battery"];
var SNI_OFF = "Xwayland Video Bridge";
var done = ",DONE,", out = [];

function list(w, key) {
    var v = w.readConfig(key, []);
    if (typeof v === "string") v = v ? v.split(",") : [];
    return v;
}

panels().forEach(function (p) {
    var clocks = p.widgets("org.mykde.clockdrawer");
    if (!clocks.length || done.indexOf("," + p.id + ",") >= 0) return;
    p.currentConfigGroup = ["General"];
    // an order another bar script of this run asked for comes first (src/bar/panel_order.py writes it)
    var order = String(p.readConfig("myKdeOrder", "") || p.readConfig("AppletOrder", "")).split(";").filter(function (x) { return x !== ""; });
    var clock = String(clocks[0].id);
    if (order.indexOf(clock) < 0) return;   // no order saved yet: try on the next run

    var cc = "-";
    if (!p.widgets("org.mykde.controlcenter").length) {
        cc = String(p.addWidget("org.mykde.controlcenter").id);
        order = order.filter(function (x) { return x !== cc; });
        order.splice(order.indexOf(clock), 0, cc);
        p.currentConfigGroup = ["General"];
        p.writeConfig("myKdeOrder", order.join(";"));
    }

    var trays = p.widgets("org.kde.plasma.systemtray");
    if (!trays.length) out.push("done:" + p.id + ":" + cc + ":-:-:-");
    trays.forEach(function (t) {
        t.currentConfigGroup = ["General"];
        var extra = list(t, "extraItems"), taken = [];
        var kept = extra.filter(function (x) {
            if (MOVED.indexOf(x) >= 0) { taken.push(x); return false; }
            return true;
        });
        if (taken.length) t.writeConfig("extraItems", kept);
        // the bell and the battery always show: passive (no notifications, plugged in) they would go
        // behind the arrow. Only --layout put the bell here before, so a bar System Settings made
        // kept its arrow (2026-12-23)
        var shown = list(t, "shownItems");
        var missing = SHOWN.filter(function (x) { return shown.indexOf(x) < 0; });
        if (missing.length) t.writeConfig("shownItems", shown.concat(missing));
        var off = list(t, "disabledStatusNotifiers"), sni = "-";
        if (off.indexOf(SNI_OFF) < 0) {
            off.push(SNI_OFF);
            t.writeConfig("disabledStatusNotifiers", off);
            sni = "1";
        }
        out.push("done:" + p.id + ":" + cc + ":" + t.id + ":" + (taken.join("+") || "-") + ":" + sni);
    });
});
print(out.join(" "));
