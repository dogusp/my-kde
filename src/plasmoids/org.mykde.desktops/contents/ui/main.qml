/*
 * Desktop Dots: virtual desktops for someone who mostly lives on one.
 * Current desktop: a long accent pill. Desktops holding windows: brighter
 * dots. Empty ones: faint. Click a dot or scroll over the widget to switch.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal
import org.kde.taskmanager as TaskManager
import org.kde.plasma.workspace.dbus as DBus

PlasmoidItem {
    id: root
    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    toolTipMainText: ""

    TaskManager.VirtualDesktopInfo { id: vdi }

    // every window on every desktop; each reports the desktops it sits on
    TaskManager.TasksModel {
        id: allTasks
        groupMode: TaskManager.TasksModel.GroupDisabled
        filterByVirtualDesktop: false
        filterByActivity: false
        filterByScreen: false
    }

    property var occupied: ({})
    Instantiator {
        id: windows
        model: allTasks
        delegate: QtObject {
            required property var model
            readonly property var desks: (model.IsWindow === true && model.IsOnAllVirtualDesktops !== true)
                                         ? (model.VirtualDesktops || []) : []
            onDesksChanged: recountTimer.restart()
            Component.onCompleted: recountTimer.restart()
            Component.onDestruction: recountTimer.restart()
        }
    }
    // coalesce bursts of changes into one recount
    Timer {
        id: recountTimer
        interval: 50
        onTriggered: {
            const occ = {};
            for (let i = 0; i < windows.count; ++i) {
                const o = windows.objectAt(i);
                if (!o) continue;
                for (let j = 0; j < o.desks.length; ++j) occ[o.desks[j]] = true;
            }
            root.occupied = occ;
        }
    }

    // Plasma 6.8 no longer lets QML call VirtualDesktopInfo.requestActivate ("is not a function":
    // a click and the wheel did nothing, 2026-12-21), so the desktop is switched by KWin's own
    // D-Bus property, the one its pager and the desktop switching shortcuts use
    function activate(id) {
        DBus.SessionBus.asyncCall({
            service: "org.kde.KWin",
            path: "/VirtualDesktopManager",
            iface: "org.freedesktop.DBus.Properties",
            member: "Set",
            // the module's value types are lower case; the variant takes the plain string (a
            // wrapped string inside it fails to marshal)
            arguments: [new DBus.string("org.kde.KWin.VirtualDesktopManager"), new DBus.string("current"),
                        new DBus.variant(String(id))],
            signature: "(ssv)"
        });
    }

    function switchBy(step) {
        const ids = vdi.desktopIds;
        let i = ids.indexOf(vdi.currentDesktop);
        if (i < 0) return;
        i = (i + step + ids.length) % ids.length;
        root.activate(ids[i]);
    }

    fullRepresentation: MouseArea {
        Layout.minimumWidth: dots.implicitWidth + Kirigami.Units.largeSpacing * 2
        Layout.preferredWidth: Layout.minimumWidth
        Layout.fillHeight: true
        property int wheelDelta: 0
        onWheel: wheel => {
            wheelDelta += wheel.angleDelta.y || wheel.angleDelta.x;
            while (wheelDelta >= 120) { wheelDelta -= 120; root.switchBy(-1); }
            while (wheelDelta <= -120) { wheelDelta += 120; root.switchBy(1); }
        }

        Row {
            id: dots
            anchors.centerIn: parent
            spacing: 2           // + the 4 px hit margin = 6 px between dots
            Repeater {
                model: vdi.desktopIds
                delegate: MouseArea {
                    required property var modelData
                    required property int index
                    readonly property bool current: modelData === vdi.currentDesktop
                    readonly property bool busy: root.occupied[modelData] === true
                    width: dot.width + 4
                    height: 16
                    anchors.verticalCenter: parent.verticalCenter
                    hoverEnabled: true
                    onClicked: root.activate(modelData)

                    Rectangle {
                        id: dot
                        anchors.centerIn: parent
                        width: parent.current ? 18 : 6
                        height: 6
                        radius: 3
                        // current: accent pill; holding windows: faint text; empty: dim. On the light
                        // bar each step is one darker: the same lightness gap reads weaker there
                        readonly property bool lightBar: Kirigami.Theme.backgroundColor.hslLightness > 0.5
                        color: parent.current ? Kirigami.Theme.focusColor
                             : parent.containsMouse ? (lightBar ? Kirigami.Theme.textColor : Pal.c("muted", Kirigami.Theme.backgroundColor))
                             : parent.busy ? Pal.c(lightBar ? "muted" : "faint", Kirigami.Theme.backgroundColor)
                             : Pal.c(lightBar ? "faint" : "border_strong", Kirigami.Theme.backgroundColor)
                        Behavior on width { NumberAnimation { duration: Kirigami.Units.shortDuration } }
                    }
                }
            }
        }
    }
}
