/*
 * The clipboard's history, opened in place from the Clipboard History row, so it stays inside the
 * Control Center as the Wi-Fi and output lists do (2026-12-21: Klipper's own popup, opened from
 * here, came up at the pointer and closed at once, as the Control Center closing took its focus).
 *
 * It is Plasma's own list, the one the tray's clipboard widget shows (ClipboardMenu of Klipper's
 * QML module: search, starred items, edit, QR code, remove), hosted the way that widget hosts it
 * (applets/clipboard/qml/main.qml): a Representation whose header is the list's own heading, and
 * a StackView for its edit and barcode pages. Choosing an item puts it on the clipboard and closes
 * the Control Center, as the widget does. Meta+V keeps Klipper's popup at the pointer.
 */
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.clipboard as Private

ColumnLayout {
    spacing: Kirigami.Units.smallSpacing

    Private.HistoryModel { id: history }
    Private.KlipperInterface { id: klipper }

    PageHeader { Layout.fillWidth: true; text: i18n("Clipboard History") }

    PlasmaExtras.Representation {
        id: dialogItem
        Layout.fillWidth: true
        Layout.preferredHeight: Kirigami.Units.gridUnit * 22
        collapseMarginsHint: true
        header: stack.currentItem ? stack.currentItem.header : null
        Keys.forwardTo: [stack.currentItem]

        QQC2.StackView {
            id: stack
            anchors.fill: parent
            initialItem: Private.ClipboardMenu {
                id: menu
                expanded: root.expanded
                dialogItem: dialogItem
                model: history
                showsClearHistoryButton: history.sourceCount > 0
                keyboardActivated: false
                barcodeType: "QRCode"
                showHeader: true
                onItemSelected: root.close()
            }
        }
        // as the widget does on opening: nothing chosen until the keyboard moves, the newest on top
        Component.onCompleted: {
            menu.view.forceActiveFocus(Qt.OtherFocusReason);
            menu.view.currentIndex = -1;
            menu.view.positionViewAtBeginning();
        }
    }

    ListRow {
        Layout.fillWidth: true
        icon: "configure-symbolic"
        text: i18n("Clipboard Settings…")
        onClicked: { root.close(); klipper.configure(); }
    }
}
