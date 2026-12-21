/*
 * The heading of a list opened in place: a back chevron and the list's name; Escape goes back too.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami

RowLayout {
    id: header
    property string text: ""
    spacing: Kirigami.Units.smallSpacing
    PC3.ToolButton {
        icon.name: "go-previous-symbolic"
        display: PC3.AbstractButton.IconOnly
        text: i18n("Back")
        onClicked: root.page = ""
    }
    PC3.Label {
        Layout.fillWidth: true
        text: header.text
        font.weight: Font.DemiBold
        elide: Text.ElideRight
    }
}
