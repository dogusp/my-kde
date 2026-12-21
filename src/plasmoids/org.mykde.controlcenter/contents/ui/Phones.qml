/*
 * Phones paired with KDE Connect: the name, connected or not, and the phone's battery when KDE
 * Connect reads it. A click opens KDE Connect's window (sending files, finding the phone, the
 * clipboard), which held what the tray's KDE Connect widget did.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kdeconnect as KDEConnect

ColumnLayout {
    spacing: 0
    readonly property int count: devices.count
    KDEConnect.DevicesModel { id: devices; displayFilter: KDEConnect.DevicesModel.Paired }
    Repeater {
        model: devices
        delegate: ListRow {
            id: phone
            required property var model
            readonly property KDEConnect.DeviceDbusInterface device: KDEConnect.DeviceDbusInterfaceFactory.create(model.deviceId)
            readonly property KDEConnect.PluginChecker hasBattery: KDEConnect.PluginChecker { pluginName: "battery"; device: phone.device }
            readonly property KDEConnect.BatteryDbusInterface battery:
                hasBattery.available ? KDEConnect.DeviceBatteryDbusInterfaceFactory.create(phone.device.id()) : null
            Layout.fillWidth: true
            icon: "smartphone-symbolic"
            text: model.name
            detail: !device.isReachable ? i18n("Not connected")
                  : battery && battery.charge > -1 ? i18n("Connected · %1%", battery.charge)
                  : i18n("Connected")
            onClicked: { root.close(); root.run("kdeconnect-app"); }
        }
    }
}
