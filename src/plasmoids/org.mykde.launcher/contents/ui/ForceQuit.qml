/*
 * Force Quit, as macOS's: the running apps, one row each; choose one, Force Quit, confirm, and it is
 * killed (SIGKILL: an app that hangs does not answer a polite request). Opened from the system menu
 * (main.qml). The shell's own windows are never listed: killing it would take the desktop with it.
 */
import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.taskmanager as TaskManager
import org.kde.plasma.plasma5support as P5Support
import "Palette.js" as Pal

Window {
    id: win
    title: i18n("Force Quit Applications")
    flags: Qt.Dialog
    width: Kirigami.Units.gridUnit * 22
    height: Kirigami.Units.gridUnit * 20
    minimumWidth: Kirigami.Units.gridUnit * 18
    minimumHeight: Kirigami.Units.gridUnit * 14
    color: Kirigami.Theme.backgroundColor

    // the app asked about, while the confirmation shows
    property var asking: null

    function showFresh() {
        asking = null;
        refresh();
        list.currentIndex = -1;
        show();
        raise();
        requestActivate();
        list.forceActiveFocus();
    }

    TaskManager.TasksModel {
        id: tasks
        filterByVirtualDesktop: false
        filterByScreen: false
        filterByActivity: false
        groupMode: TaskManager.TasksModel.GroupDisabled
        onRowsInserted: refreshLater.restart()
        onRowsRemoved: refreshLater.restart()
        onDataChanged: refreshLater.restart()
    }
    Timer { id: refreshLater; interval: 200; onTriggered: win.refresh() }

    // One row per running app, named and drawn as the app names itself. Apps can share a process (a
    // browser and the web apps it opened as windows of their own: Chrome, Gather and WhatsApp were
    // one process here, 2026-12-21); each keeps its row, and killing one says which others go too.
    ListModel { id: apps }
    function refresh() {
        const seen = {};
        const rows = [];
        for (let i = 0; i < tasks.count; i++) {
            const idx = tasks.makeModelIndex(i);
            if (!tasks.data(idx, TaskManager.AbstractTasksModel.IsWindow)) continue;
            const pid = Number(tasks.data(idx, TaskManager.AbstractTasksModel.AppPid));
            const appId = String(tasks.data(idx, TaskManager.AbstractTasksModel.AppId) || "");
            const name = String(tasks.data(idx, TaskManager.AbstractTasksModel.AppName) || tasks.data(idx, Qt.DisplayRole) || appId);
            const key = appId || name;
            if (!(pid > 1) || seen[key] || appId === "org.kde.plasmashell") continue;
            seen[key] = true;
            rows.push({ pid: pid, name: name, key: key, row: i });
        }
        rows.sort((a, b) => a.name.localeCompare(b.name));
        const keep = list.currentIndex >= 0 && list.currentIndex < apps.count ? apps.get(list.currentIndex).key : "";
        apps.clear();
        for (const r of rows) apps.append(r);
        list.currentIndex = rows.findIndex(r => r.key === keep);
        if (asking && !rows.some(r => r.key === asking.key && r.pid === asking.pid)) asking = null;   // it went by itself
    }
    // the other apps that live in the same process, and go with it
    function sharing(app) {
        const out = [];
        for (let i = 0; i < apps.count; i++) {
            const r = apps.get(i);
            if (r.pid === app.pid && r.key !== app.key) out.push(r.name);
        }
        return out;
    }
    // "A", "A and B", "A, B and C"
    function names(list) {
        return list.length < 2 ? list.join("") : i18nc("the last two of a list", "%1 and %2", list.slice(0, -1).join(", "), list[list.length - 1]);
    }
    function ask(index) {
        if (index < 0 || index >= apps.count) return;
        const r = apps.get(index);
        asking = { pid: r.pid, name: r.name, key: r.key, others: sharing(r) };
    }

    P5Support.DataSource {
        id: exec
        engine: "executable"
        onNewData: (source, data) => {
            disconnectSource(source);
            if (data["exit code"] !== 0) console.warn("my-kde: Force Quit: " + source + ": " + data.stderr);
            refreshLater.restart();
        }
    }
    function kill(pid) {
        // a whole number from the task manager, never text: nothing else reaches the command
        if (!Number.isInteger(pid) || pid <= 1) return;
        exec.connectSource("kill -s KILL -- " + pid);
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.gridUnit
        spacing: Kirigami.Units.largeSpacing

        PC3.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: i18n("If an app does not respond for a while, choose its name and click Force Quit.")
        }

        PC3.ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            ListView {
                id: list
                model: apps
                clip: true
                focus: true
                highlightMoveDuration: 0
                Keys.onReturnPressed: win.ask(currentIndex)
                Keys.onEscapePressed: win.close()
                delegate: MouseArea {
                    id: entry
                    required property int index
                    required property string name
                    required property int pid
                    required property int row
                    readonly property bool chosen: ListView.isCurrentItem
                    width: list.width
                    height: Math.round(Kirigami.Units.gridUnit * 1.6)
                    onClicked: list.currentIndex = index
                    onDoubleClicked: win.ask(index)
                    Accessible.role: Accessible.ListItem
                    Accessible.name: name
                    Rectangle {
                        anchors.fill: parent
                        radius: {{radius_small}}
                        // macOS's selected row: the accent, white on it
                        color: Pal.selected(Kirigami.Theme.highlightColor)
                        visible: entry.chosen
                    }
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: Kirigami.Units.smallSpacing * 2
                        anchors.rightMargin: Kirigami.Units.smallSpacing * 2
                        spacing: Kirigami.Units.smallSpacing * 2
                        Kirigami.Icon {
                            Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                            Layout.preferredHeight: Layout.preferredWidth
                            source: tasks.data(tasks.makeModelIndex(entry.row), Qt.DecorationRole)
                        }
                        PC3.Label {
                            Layout.fillWidth: true
                            elide: Text.ElideRight
                            text: entry.name
                            color: entry.chosen ? Pal.c("on_accent", Kirigami.Theme.backgroundColor) : Kirigami.Theme.textColor
                        }
                    }
                }
            }
        }

        // the question, in place of the buttons, as macOS asks before it kills
        RowLayout {
            visible: win.asking !== null
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing * 2
            PC3.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: !win.asking ? ""
                    : win.asking.others.length === 0 ? i18n("Force %1 to quit? Anything unsaved in it is lost.", win.asking.name)
                    : i18n("Force %1 to quit? It shares its process with %2, which quit too. Anything unsaved in them is lost.",
                           win.asking.name, win.names(win.asking.others))
            }
            PC3.Button { text: i18n("Cancel"); onClicked: win.asking = null }
            PC3.Button {
                text: i18n("Force Quit")
                onClicked: { win.kill(win.asking.pid); win.asking = null; }
            }
        }
        RowLayout {
            visible: win.asking === null
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            PC3.Button {
                text: i18n("Force Quit")
                enabled: list.currentIndex >= 0
                onClicked: win.ask(list.currentIndex)
            }
        }
    }
}
