/*
 * The last tile: the clipboard's history, opened in place (ClipboardPage.qml; what the tray's
 * clipboard widget held, the user's pick),
 * the phones KDE Connect pairs with, removable disks while one is plugged in, and the apps running
 * in the background whose tray icon went passive (Background.qml; a click brings the app up).
 * Phones and disks are files of their own, so a machine without KDE Connect only loses its rows.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal
import org.kde.plasma.components as PC3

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
            opens: true
            onClicked: root.page = "clipboard"
        }
        Loader { Layout.fillWidth: true; source: "Phones.qml"; visible: item && item.count > 0 }
        Loader { Layout.fillWidth: true; source: "Disks.qml"; visible: item && item.count > 0 }
        PC3.Label {
            Layout.fillWidth: true
            Layout.leftMargin: Kirigami.Units.smallSpacing * 2
            Layout.topMargin: Kirigami.Units.smallSpacing
            visible: root.backgroundApps.length > 0
            text: i18n("In the Background")
            font: Kirigami.Theme.smallFont
            opacity: Pal.state.secondary
        }
        Repeater {
            model: root.backgroundApps
            delegate: ListRow {
                required property var modelData
                Layout.fillWidth: true
                icon: modelData.icon
                text: modelData.name
                detail: modelData.detail
                onClicked: { root.close(); root.activateApp(modelData); }
            }
        }
    }
}
