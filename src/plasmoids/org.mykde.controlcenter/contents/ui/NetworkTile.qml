/*
 * The network tile: Wi-Fi, Bluetooth and Airplane, as macOS's first tile. The circle switches;
 * Wi-Fi's name opens its network list in place (WifiPage.qml). Plasma's own network and Bluetooth
 * widgets do the same through the same calls (plasma-nm's Toolbar.qml, bluedevil's main.qml).
 */
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.networkmanagement as PlasmaNM
import org.kde.bluezqt as BluezQt

Tile {
    id: tile

    PlasmaNM.EnabledConnections { id: radios }
    PlasmaNM.WirelessStatus { id: wifi }
    PlasmaNM.Handler { id: handler }

    readonly property bool airplane: PlasmaNM.Configuration.airplaneModeEnabled
    readonly property var btConnected: BluezQt.Manager.connectedDevices || []

    function setBluetooth(enable) {
        BluezQt.Manager.bluetoothBlocked = !enable;
        for (const adapter of BluezQt.Manager.adapters)
            adapter.powered = enable;
    }

    ColumnLayout {
        width: parent.width
        spacing: Math.round(Kirigami.Units.gridUnit * 0.6)

        RoundToggle {
            Layout.fillWidth: true
            text: i18n("Wi-Fi")
            icon: on ? "network-wireless-symbolic" : "network-wireless-disconnected-symbolic"
            on: radios.wirelessEnabled && !tile.airplane
            available: radios.wirelessHwEnabled && !tile.airplane
            onColor: root.onColor
            detail: !on ? i18n("Off") : (wifi.wifiSSID || i18n("Not connected"))
            opens: true
            onToggled: handler.enableWireless(!radios.wirelessEnabled)
            onOpened: if (on) root.page = "wifi"
        }
        RoundToggle {
            Layout.fillWidth: true
            text: i18n("Bluetooth")
            icon: "my-kde-bluetooth-symbolic"
            on: BluezQt.Manager.bluetoothOperational
            available: BluezQt.Manager.bluetoothBlocked || BluezQt.Manager.adapters.length > 0
            onColor: root.onColor
            detail: !on ? i18n("Off")
                  : tile.btConnected.length === 1 ? tile.btConnected[0].name
                  : tile.btConnected.length > 1 ? i18np("%1 device", "%1 devices", tile.btConnected.length)
                  : i18n("On")
            onToggled: tile.setBluetooth(!on)
        }
        RoundToggle {
            Layout.fillWidth: true
            text: i18n("Airplane Mode")
            icon: "network-flightmode-on-symbolic"
            on: tile.airplane
            onColor: root.onColor
            detail: on ? i18n("On") : i18n("Off")
            onToggled: {
                const enable = !tile.airplane;
                handler.enableAirplaneMode(enable);
                PlasmaNM.Configuration.airplaneModeEnabled = enable;
            }
        }
    }
}
