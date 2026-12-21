/*
 * A small square tile with one switch: the glyph in a circle (the accent's selected tone while on)
 * over its name, as macOS's Night Shift and appearance tiles.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal

Tile {
    id: small
    property bool on: false
    property bool available: true
    property string icon: ""
    property string text: ""
    signal toggled()
    clickable: available
    opacity: available ? 1 : 0.5
    onClicked: small.toggled()
    Accessible.role: Accessible.CheckBox
    Accessible.name: text
    Accessible.checked: on
    Accessible.onPressAction: small.toggled()

    ColumnLayout {
        anchors.centerIn: parent
        width: parent.width
        spacing: Kirigami.Units.smallSpacing
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            implicitWidth: Math.round(Kirigami.Units.gridUnit * 1.65)
            implicitHeight: implicitWidth
            radius: width / 2
            color: small.on ? root.onColor : Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, Pal.state.press)
            Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
            Kirigami.Icon {
                anchors.centerIn: parent
                width: Pal.glyph
                height: width
                roundToIconSize: false
                source: small.icon
                isMask: true
                color: small.on ? root.onText : Kirigami.Theme.textColor
            }
        }
        PC3.Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: small.text
            font: Kirigami.Theme.smallFont
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
    }
}
