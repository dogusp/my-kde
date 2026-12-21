/*
 * The last tile: the clipboard's history (what the tray's clipboard widget held, the user's pick),
 * the phones KDE Connect pairs with, and removable disks while one is plugged in. Phones and disks
 * are files of their own, so a machine without KDE Connect only loses its rows.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.workspace.dbus as DBus

Tile {
    padding: Kirigami.Units.smallSpacing
    ColumnLayout {
        width: parent.width
        spacing: 0
        ListRow {
            Layout.fillWidth: true
            icon: "klipper-symbolic"
            text: i18n("Clipboard History")
            detail: "Meta+V"
            onClicked: {
                root.close();
                DBus.SessionBus.asyncCall({ service: "org.kde.klipper", path: "/klipper", iface: "org.kde.klipper.klipper",
                                            member: "showKlipperPopupMenu", arguments: [], signature: "" });
            }
        }
        Loader { Layout.fillWidth: true; source: "Phones.qml"; visible: item && item.count > 0 }
        Loader { Layout.fillWidth: true; source: "Disks.qml"; visible: item && item.count > 0 }
    }
}
