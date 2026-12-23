/*
 * A row of a list opened in place: a glyph, a name and a quiet detail, a check when it is the one
 * in use. The pointed-at row takes the one hover; the one in use, the accent's selected tone. A row
 * that opens a list in place ends in a quiet chevron, as the tiles' headings do.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal

MouseArea {
    id: row
    property var icon: ""           // a name, a path, or an app's own picture (a tray item's QIcon)
    property string text: ""
    property string detail: ""
    property bool current: false
    property bool busy: false
    property bool opens: false
    implicitHeight: Math.round(Kirigami.Units.gridUnit * 1.9)
    hoverEnabled: true
    cursorShape: Qt.PointingHandCursor
    Accessible.role: Accessible.Button
    Accessible.name: text

    Rectangle {
        anchors.fill: parent
        radius: {{radius_control}}
        color: Kirigami.Theme.textColor
        opacity: row.pressed ? Pal.state.press : (row.containsMouse ? Pal.state.hover : 0)
    }
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: Kirigami.Units.smallSpacing * 2
        anchors.rightMargin: Kirigami.Units.smallSpacing * 2
        spacing: Kirigami.Units.smallSpacing * 2
        Rectangle {
            implicitWidth: Math.round(Kirigami.Units.gridUnit * 1.3)
            implicitHeight: implicitWidth
            radius: width / 2
            color: row.current ? root.onColor : "transparent"
            Kirigami.Icon {
                anchors.centerIn: parent
                width: Pal.glyph
                height: width
                roundToIconSize: false
                source: row.icon
                // not a mask: a Wi-Fi glyph's faded bars must stay faded; the text colour is swapped
                color: row.current ? root.onText : Kirigami.Theme.textColor
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            PC3.Label {
                Layout.fillWidth: true
                text: row.text
                elide: Text.ElideRight
            }
            PC3.Label {
                Layout.fillWidth: true
                visible: text !== ""
                text: row.detail
                font: Kirigami.Theme.smallFont
                opacity: Pal.state.secondary
                elide: Text.ElideRight
            }
        }
        PC3.Label {
            visible: row.opens
            text: "\u203a"
            opacity: Pal.state.secondary
        }
        PC3.BusyIndicator {
            visible: row.busy
            running: visible
            implicitWidth: Kirigami.Units.iconSizes.small
            implicitHeight: implicitWidth
        }
    }
}
