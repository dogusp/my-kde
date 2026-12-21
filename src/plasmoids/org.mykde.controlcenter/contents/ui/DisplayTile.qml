/*
 * Display: the screen's brightness, through PowerDevil's public D-Bus service
 * (org.kde.ScreenBrightness), the one Plasma's brightness widget drives. The heading opens
 * Display Configuration (what the tray's display widget offered).
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCMUtils
import org.kde.plasma.workspace.dbus as DBus

Tile {
    id: tile
    readonly property string service: "org.kde.ScreenBrightness"
    readonly property bool available: names.length > 0 && max > 0

    DBus.Properties {
        id: hub
        busType: DBus.BusType.Session
        service: tile.service
        path: "/org/kde/ScreenBrightness"
        iface: "org.kde.ScreenBrightness"
    }
    readonly property var names: hub.properties.DisplaysDBusNames || []
    // the built-in screen if there is one, as the brightness keys act on it first
    readonly property string display: names.length > 0 ? names[0] : ""

    DBus.Properties {
        id: screen
        busType: DBus.BusType.Session
        service: tile.service
        path: tile.display !== "" ? "/org/kde/ScreenBrightness/" + tile.display : ""
        iface: "org.kde.ScreenBrightness.Display"
    }
    readonly property int max: Number(screen.properties.MaxBrightness) || 0
    property int brightness: Number(screen.properties.Brightness) || 0
    Connections {
        target: screen
        function onPropertiesChanged() { tile.brightness = Qt.binding(() => Number(screen.properties.Brightness) || 0); }
    }

    // the keys and other widgets change it too: follow them
    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: tile.service
        path: "/org/kde/ScreenBrightness"
        iface: "org.kde.ScreenBrightness"
        function dbusBrightnessChanged(name, value, client, context) {
            if (String(name) === tile.display && !slider.pressed) tile.brightness = Number(value);
        }
    }

    function set(value) {
        tile.brightness = value;
        DBus.SessionBus.asyncCall({
            service: tile.service,
            path: "/org/kde/ScreenBrightness/" + tile.display,
            iface: "org.kde.ScreenBrightness.Display",
            member: "SetBrightness",
            arguments: [new DBus.int32(Math.round(value)), new DBus.uint32(1)],   // 1: no OSD while dragging
            signature: "(iu)"
        });
    }

    ColumnLayout {
        width: parent.width
        spacing: Kirigami.Units.smallSpacing
        Heading {
            Layout.fillWidth: true
            text: i18n("Display")
            link: i18n("Settings")
            onOpened: { root.close(); KCMUtils.KCMLauncher.openSystemSettings("kcm_kscreen"); }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing * 2
            Kirigami.Icon {
                implicitWidth: Kirigami.Units.iconSizes.small
                implicitHeight: implicitWidth
                source: "brightness-high-symbolic"
                opacity: 0.7
            }
            PC3.Slider {
                id: slider
                Layout.fillWidth: true
                // 1 % at the bottom: dragging to the end never leaves the built-in screen black
                from: Math.max(1, Math.round(tile.max / 100))
                to: tile.max
                // 5 % a wheel notch or an arrow key (unset, Qt's 0.1 step did nothing)
                stepSize: Math.max(1, Math.round(tile.max / 20))
                // read with the range: the maximum arrives after the value at start, and a value
                // set while the range was still 0 stayed clamped at the bottom
                value: tile.max > 0 ? tile.brightness : 0
                onMoved: tile.set(value)
                Accessible.name: i18n("Display brightness")
            }
        }
    }
}
