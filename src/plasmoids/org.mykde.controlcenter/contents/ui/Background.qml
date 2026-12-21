/*
 * Apps in the background (2026-12-21, the user: "where do I see the apps that run but do not show
 * in the tray?"; option B). An app's tray icon that turns Passive would go behind the tray's arrow,
 * and Plasma draws the arrow whenever anything is there. So the Control Center lists those apps
 * itself, and keeps them out of the tray while they are passive: it adds each one to the tray's
 * disabledStatusNotifiers and takes it out again once the app wants attention or turns active.
 * It only ever takes back what it put there, which it notes in the tray's own config
 * (myKdeHiddenPassive); an icon the user turned off stays off. install.sh --uninstall gives them
 * back to the tray.
 *
 * Reads the tray's own model (org.kde.plasma.private.systemtray, Plasma 6.8), so this file stays
 * empty, and the arrow can come back, if a Plasma update moves it; install.sh --doctor compiles it.
 * Loaded once by main.qml, so it runs while the popup is closed too.
 */
import QtQuick
import QtQml.Models
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.systemtray as ST

Item {
    id: bg

    // what the popup lists: { id, name, detail, icon, source, isMenu }
    property var apps: []
    // turned off on purpose when the Control Center came (src/bar/control-center.js): never listed
    readonly property var skip: ["Xwayland Video Bridge"]

    ST.StatusNotifierModel { id: sni }
    Instantiator {
        id: rows
        model: sni
        delegate: QtObject { required property var model }
        onObjectAdded: settle.restart()
        onObjectRemoved: settle.restart()
    }
    Connections {
        target: sni
        function onDataChanged() { settle.restart(); }
        function onModelReset() { settle.restart(); }
    }
    // an app sets its icon, title and status one after the other: act once it has settled
    Timer { id: settle; interval: 1000; onTriggered: bg.sync() }

    // Electron apps name their icon "<App>_status_icon_<n>" and put their state in the title
    function nameOf(m) {
        const electron = /^(.+)_status_icon_\d+$/.exec(m.Id || "");
        if (electron) return electron[1];
        return m.ToolTipTitle || m.Title || m.Id;
    }

    property string sent: ""
    function sync() {
        const passive = [], back = [], list = [];
        for (let i = 0; i < rows.count; ++i) {
            const o = rows.objectAt(i);
            const m = o ? o.model : null;
            if (!m || !m.Id || bg.skip.indexOf(m.Id) >= 0) continue;
            if (m.Status === PlasmaCore.Types.PassiveStatus) {
                passive.push(m.Id);
                const name = bg.nameOf(m);
                list.push({ id: m.Id, name: name,
                            detail: m.Title && m.Title !== name ? m.Title : "",
                            icon: m.IconName || m.Icon || "application-x-executable-symbolic",
                            source: m.DataEngineSource, isMenu: m.ItemIsMenu });
            } else if (m.Status !== PlasmaCore.Types.UnknownStatus) {
                back.push(m.Id);
            }
        }
        list.sort((a, b) => a.name.localeCompare(b.name));
        bg.apps = list;
        const key = JSON.stringify([passive.sort(), back.sort()]);
        if (key === bg.sent) return;
        bg.sent = key;
        root.run("gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell "
                 + "--method org.kde.PlasmaShell.evaluateScript " + bg.quoted(bg.script(passive, back)));
    }

    // every tray: the passive ones in disabledStatusNotifiers unless they are there already (the
    // user's) or the user keeps them on the bar (shownItems), the ones that came back out again, but
    // only those we put there
    function script(want, back) {
        return "var want=" + JSON.stringify(want) + ",back=" + JSON.stringify(back) + ";"
            + "panels().forEach(function(p){p.widgets('org.kde.plasma.systemtray').forEach(function(w){"
            + "w.currentConfigGroup=['General'];"
            + "function l(k){var v=w.readConfig(k,[]);return typeof v==='string'?(v?v.split(','):[]):v;}"
            + "var dis=l('disabledStatusNotifiers'),ours=l('myKdeHiddenPassive'),shown=l('shownItems'),changed=false;"
            + "want.forEach(function(x){if(dis.indexOf(x)<0&&shown.indexOf(x)<0){dis.push(x);ours.push(x);changed=true;}});"
            + "ours=ours.filter(function(x){if(back.indexOf(x)<0)return true;"
            + "dis=dis.filter(function(y){return y!==x;});changed=true;return false;});"
            + "if(changed){w.writeConfig('disabledStatusNotifiers',dis);w.writeConfig('myKdeHiddenPassive',ours);}"
            + "});});";
    }

    function quoted(s) { return "'" + String(s).replace(/'/g, "'\\''") + "'"; }

    // a click: the app's own activation (it shows its window), or its menu for an icon that says it
    // is only a menu. An app that answers neither (an Ayatana icon such as Cloudflare WARP's has only
    // a D-Bus menu, which only Plasma's tray can draw) is put on the bar for good, in the tray's
    // shownItems, where its menu opens; it is the user's to take off again in the tray's settings.
    function activate(app) {
        const cut = app.source.indexOf("/");
        const call = "gdbus call --session --dest " + bg.quoted(app.source.slice(0, cut))
                   + " --object-path " + bg.quoted(app.source.slice(cut)) + " --method org.kde.StatusNotifierItem.";
        const first = app.isMenu ? "ContextMenu" : "Activate", second = app.isMenu ? "Activate" : "ContextMenu";
        const id = JSON.stringify(app.id);
        const pin = "panels().forEach(function(p){p.widgets('org.kde.plasma.systemtray').forEach(function(w){"
            + "w.currentConfigGroup=['General'];"
            + "function l(k){var v=w.readConfig(k,[]);return typeof v==='string'?(v?v.split(','):[]):v;}"
            + "var x=" + id + ",shown=l('shownItems');if(shown.indexOf(x)<0)shown.push(x);w.writeConfig('shownItems',shown);"
            + "w.writeConfig('disabledStatusNotifiers',l('disabledStatusNotifiers').filter(function(y){return y!==x;}));"
            + "w.writeConfig('myKdeHiddenPassive',l('myKdeHiddenPassive').filter(function(y){return y!==x;}));"
            + "});});";
        root.run(call + first + " 0 0 || " + call + second + " 0 0 || gdbus call --session --dest org.kde.plasmashell "
                 + "--object-path /PlasmaShell --method org.kde.PlasmaShell.evaluateScript " + bg.quoted(pin));
        bg.sent = "";   // the next settle writes the tray again from what it then is
    }
}
