/*
 * The system menu: the mark at the left of the top bar opens it, as the Apple menu does on macOS
 * (2026-12-21, the user, with a picture of it: "in our theme's look"). It replaced the launcher
 * panel (search, pinned apps, recent files): apps are found with Meta, in Overview.
 *
 *   About This Computer      KDE's Info Center
 *   System Settings…
 *   Discover…                KDE's app store
 *   Recent Items             opens in place: recent apps and documents
 *   Force Quit…              a window of running apps (ForceQuit.qml)
 *   Sleep / Restart… / Shut Down…
 *   Lock Screen / Log Out <name>…
 *
 * It is a Plasma popup, so it is the theme's glass. Arrows move, Enter opens, Right and Left open
 * and close Recent Items, Escape closes. The item under the pointer or the keys is the accent's
 * selected row with white on it, as macOS's menus mark theirs; groups part by room, not lines
 * (2026-12-16, the user: no lines anywhere).
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.coreaddons as KCoreAddons
import org.kde.kcmutils as KCMUtils
import org.kde.kitemmodels as KItemModels
import org.kde.taskmanager as TaskManager
import org.kde.plasma.private.kicker as Kicker
import org.kde.plasma.private.sessions as Sessions
import "Palette.js" as Pal

PlasmoidItem {
    id: root

    preferredRepresentation: compactRepresentation
    toolTipMainText: ""
    toolTipSubText: ""

    Sessions.SessionManagement { id: session }
    KCoreAddons.KUser { id: user }

    // Discover is started the way the task manager starts an app (KIO, with an activation token, in
    // a scope of its own); a launcher list of one, and if Discover is already open it comes forward
    TaskManager.TasksModel {
        id: discover
        filterByVirtualDesktop: false
        filterByScreen: false
        filterByActivity: false
        groupMode: TaskManager.TasksModel.GroupDisabled
        launcherList: ["applications:org.kde.discover.desktop"]
        function open() {
            for (let i = 0; i < count; i++) {
                const idx = makeModelIndex(i);
                const url = String(data(idx, TaskManager.AbstractTasksModel.LauncherUrlWithoutIcon) || "");
                if (url.indexOf("org.kde.discover") >= 0) { requestActivate(idx); return; }
            }
        }
    }

    // Recent Items: the apps and documents Plasma remembers (the activity store, as Kickoff's)
    Kicker.RecentUsageModel {
        id: recentApps
        shownItems: Kicker.RecentUsageModel.OnlyApps
        ordering: Kicker.RecentUsageModel.Recent
    }
    Kicker.RecentUsageModel {
        id: recentDocs
        shownItems: Kicker.RecentUsageModel.OnlyDocs
        ordering: Kicker.RecentUsageModel.Recent
    }
    // What Recent leaves out (2026-12-15, the user agreed): files whose name should not be on a
    // screen someone else may see (password databases, keys, certificates' private halves), and
    // installers, which are opened once and pushed the documents down. By the name's extension.
    KItemModels.KSortFilterProxyModel {
        id: recentDocsShown
        sourceModel: recentDocs
        filterRoleName: "display"
        filterRegularExpression: /^(?!.*\.(kdbx|kdb|keyx|key|pem|p12|pfx|jks|keystore|gpg|pgp|asc|ovpn|rpm|deb|flatpak|flatpakref|flatpakrepo|appimage|snap|run|msi|exe|dmg|pkg)$).*$/i
    }
    readonly property int recentShown: 6    // of each kind, as macOS's submenu keeps a short list

    property var forceQuit: null
    function openForceQuit() {
        if (!forceQuit) {
            const c = Qt.createComponent("ForceQuit.qml");
            if (c.status !== Component.Ready) { console.warn("my-kde: Force Quit: " + c.errorString()); return; }
            forceQuit = c.createObject(root);
        }
        forceQuit.showFresh();
    }

    // every item: its text, what it does, and whether it is there at all (Plasma says which power
    // actions this session may take)
    readonly property var items: [
        { id: "about", text: i18n("About This Computer"), run: () => KCMUtils.KCMLauncher.openInfoCenter("") },
        { sep: true },
        { id: "settings", text: i18n("System Settings…"), run: () => KCMUtils.KCMLauncher.openSystemSettings("") },
        { id: "discover", text: i18n("Discover…"), run: () => discover.open() },
        { sep: true },
        { id: "recent", text: i18n("Recent Items"), sub: true },
        { sep: true },
        { id: "forcequit", text: i18n("Force Quit…"), run: () => root.openForceQuit() },
        { sep: true },
        { id: "sleep", text: i18n("Sleep"), shown: session.canSuspend, run: () => session.suspend() },
        { id: "restart", text: i18n("Restart…"), shown: session.canReboot, run: () => session.requestReboot() },
        { id: "shutdown", text: i18n("Shut Down…"), shown: session.canShutdown, run: () => session.requestShutdown() },
        { sep: true },
        { id: "lock", text: i18n("Lock Screen"), shown: session.canLock, run: () => session.lock() },
        { id: "logout", text: i18n("Log Out %1…", user.fullName || user.loginName), shown: session.canLogout,
          run: () => session.requestLogout() }
    ]

    // ---------------------------------------------------------------- bar
    compactRepresentation: MouseArea {
        id: compact
        hoverEnabled: true
        Layout.minimumWidth: height
        Layout.preferredWidth: height
        Layout.maximumWidth: height
        Layout.fillHeight: true
        property bool wasExpanded: false
        onPressed: wasExpanded = root.expanded
        onClicked: root.expanded = !wasExpanded

        Rectangle {
            anchors.centerIn: parent
            width: compact.height - 6
            height: width
            radius: {{radius_control}}
            color: Kirigami.Theme.textColor
            opacity: root.expanded ? Pal.state.press : (compact.containsMouse ? Pal.state.hover : 0)
            Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
        // the theme's mark, at the size the tray draws its glyphs (icons.panel_glyph)
        Kirigami.Icon {
            anchors.centerIn: parent
            width: Pal.glyph
            height: width
            roundToIconSize: false
            source: "my-kde-mark-symbolic"
            fallback: "view-app-grid-symbolic"
            active: compact.containsMouse
        }
    }

    // -------------------------------------------------------------- menu
    fullRepresentation: FocusScope {
        id: menu
        readonly property real rowHeight: Math.round(Kirigami.Units.gridUnit * 1.45)
        Layout.preferredWidth: Kirigami.Units.gridUnit * 15
        Layout.minimumWidth: Layout.preferredWidth
        Layout.maximumWidth: Layout.preferredWidth
        Layout.preferredHeight: column.implicitHeight
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumHeight: Layout.preferredHeight
        focus: true

        property bool recentOpen: false
        // the row the keys and the pointer are on: an index into flat, the rows as shown
        property int current: -1
        readonly property var flat: {
            const out = [];
            for (const it of root.items) {
                if (it.sep || it.shown === false) continue;
                out.push({ item: it });
                if (it.sub && recentOpen) {
                    for (let i = 0; i < Math.min(root.recentShown, recentApps.count); i++)
                        out.push({ model: recentApps, row: i });
                    for (let i = 0; i < Math.min(root.recentShown, recentDocsShown.count); i++)
                        out.push({ model: recentDocs, row: recentDocsShown.mapToSource(recentDocsShown.index(i, 0)).row });
                }
            }
            return out;
        }

        Connections {
            target: root
            function onExpandedChanged() {
                if (root.expanded) { menu.recentOpen = false; menu.current = -1; menu.forceActiveFocus(); }
            }
        }

        function activate(entry) {
            if (!entry) return;
            if (entry.item && entry.item.sub) { recentOpen = !recentOpen; return; }
            root.expanded = false;
            if (entry.item) entry.item.run();
            else entry.model.trigger(entry.row, "", null);
        }
        function step(d) {
            if (flat.length === 0) return;
            current = current < 0 ? (d > 0 ? 0 : flat.length - 1) : (current + d + flat.length) % flat.length;
        }
        Keys.onDownPressed: step(1)
        Keys.onUpPressed: step(-1)
        Keys.onReturnPressed: activate(flat[current])
        Keys.onEnterPressed: activate(flat[current])
        Keys.onRightPressed: if (flat[current] && flat[current].item && flat[current].item.sub) recentOpen = true
        Keys.onLeftPressed: if (recentOpen) { recentOpen = false; current = flat.findIndex(e => e.item && e.item.sub); }
        Keys.onEscapePressed: root.expanded = false

        ColumnLayout {
            id: column
            anchors.left: parent.left
            anchors.right: parent.right
            spacing: 0

            Repeater {
                model: root.items
                delegate: ColumnLayout {
                    id: group
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 0
                    visible: modelData.shown !== false
                    // a group's room, where macOS draws a line (no lines anywhere, 2026-12-16)
                    Item {
                        visible: !!group.modelData.sep
                        Layout.fillWidth: true
                        implicitHeight: Kirigami.Units.smallSpacing * 2
                    }
                    MenuRow {
                        visible: !group.modelData.sep
                        Layout.fillWidth: true
                        text: group.modelData.text || ""
                        sub: !!group.modelData.sub
                        open: menu.recentOpen
                        // by id: a Repeater hands each row a copy of its item, never the item itself
                        entryIndex: menu.flat.findIndex(e => e.item && e.item.id === group.modelData.id)
                    }
                    // Recent Items, opened in place under its row
                    ColumnLayout {
                        visible: !!group.modelData.sub && menu.recentOpen
                        Layout.fillWidth: true
                        spacing: 0
                        Heading { text: i18n("Applications"); visible: recentApps.count > 0 }
                        Repeater {
                            model: menu.recentOpen ? Math.min(root.recentShown, recentApps.count) : 0
                            delegate: MenuRow {
                                required property int index
                                Layout.fillWidth: true
                                indent: true
                                text: recentApps.data(recentApps.index(index, 0), Qt.DisplayRole) || ""
                                icon: recentApps.data(recentApps.index(index, 0), Qt.DecorationRole)
                                entryIndex: menu.flat.findIndex(e => e.model === recentApps && e.row === index)
                            }
                        }
                        Heading { text: i18n("Documents"); visible: recentDocsShown.count > 0 }
                        Repeater {
                            model: menu.recentOpen ? Math.min(root.recentShown, recentDocsShown.count) : 0
                            delegate: MenuRow {
                                required property int index
                                readonly property int sourceRow: recentDocsShown.mapToSource(recentDocsShown.index(index, 0)).row
                                Layout.fillWidth: true
                                indent: true
                                text: recentDocs.data(recentDocs.index(sourceRow, 0), Qt.DisplayRole) || ""
                                icon: recentDocs.data(recentDocs.index(sourceRow, 0), Qt.DecorationRole)
                                entryIndex: menu.flat.findIndex(e => e.model === recentDocs && e.row === sourceRow)
                            }
                        }
                        PC3.Label {
                            visible: recentApps.count === 0 && recentDocsShown.count === 0
                            Layout.fillWidth: true
                            Layout.leftMargin: Kirigami.Units.gridUnit * 1.5
                            Layout.preferredHeight: menu.rowHeight
                            verticalAlignment: Text.AlignVCenter
                            color: Pal.c("muted", Kirigami.Theme.backgroundColor)
                            text: i18n("Nothing yet")
                        }
                    }
                }
            }
        }

        // ------------------------------------------------------------ parts
        component Heading: PC3.Label {
            Layout.fillWidth: true
            Layout.leftMargin: Kirigami.Units.gridUnit * 1.5
            Layout.topMargin: Kirigami.Units.smallSpacing
            Layout.preferredHeight: menu.rowHeight
            verticalAlignment: Text.AlignVCenter
            font: Kirigami.Theme.smallFont
            color: Pal.c("muted", Kirigami.Theme.backgroundColor)
        }

        component MenuRow: MouseArea {
            id: row
            property string text
            property var icon: null
            property bool sub: false
            property bool open: false
            property bool indent: false
            property int entryIndex: -1
            readonly property bool lit: entryIndex >= 0 && menu.current === entryIndex
            implicitHeight: menu.rowHeight
            hoverEnabled: true
            onEntered: menu.current = entryIndex
            onClicked: menu.activate(menu.flat[entryIndex])
            Accessible.role: Accessible.MenuItem
            Accessible.name: text

            Rectangle {
                anchors.fill: parent
                radius: {{radius_small}}
                // macOS's: the accent's selected row, white on it
                color: Pal.selected(Kirigami.Theme.highlightColor)
                visible: row.lit
            }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: row.indent ? Kirigami.Units.gridUnit * 1.5 : Kirigami.Units.largeSpacing
                anchors.rightMargin: Kirigami.Units.largeSpacing
                spacing: Kirigami.Units.smallSpacing * 2
                Kirigami.Icon {
                    visible: row.icon !== null && row.icon !== undefined
                    Layout.preferredWidth: Kirigami.Units.iconSizes.small
                    Layout.preferredHeight: Layout.preferredWidth
                    source: row.icon
                }
                PC3.Label {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    text: row.text
                    color: row.lit ? Pal.c("on_accent", Kirigami.Theme.backgroundColor) : Kirigami.Theme.textColor
                }
                Kirigami.Icon {
                    visible: row.sub
                    Layout.preferredWidth: Kirigami.Units.iconSizes.small
                    Layout.preferredHeight: Layout.preferredWidth
                    source: row.open ? "arrow-down-symbolic" : "arrow-right-symbolic"   // Ion's chevrons, as macOS's menus
                    color: row.lit ? Pal.c("on_accent", Kirigami.Theme.backgroundColor) : Kirigami.Theme.textColor
                    isMask: true
                }
            }
        }
    }
}
