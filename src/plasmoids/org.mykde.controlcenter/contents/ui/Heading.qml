/*
 * A tile's heading: its name, and at the right a quiet link with a chevron that opens more
 * (the output devices, Display settings), as macOS's "Built-in speakers ›".
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal

RowLayout {
    id: heading
    property string text: ""
    property string link: ""
    signal opened()
    spacing: Kirigami.Units.smallSpacing

    PC3.Label {
        text: heading.text
        font.weight: Font.DemiBold
    }
    Item { Layout.fillWidth: true }
    MouseArea {
        id: linkArea
        visible: heading.link !== ""
        // capped by a fixed width, not the heading's own (that made the layout recurse)
        implicitWidth: Math.min(linkRow.implicitWidth + Kirigami.Units.smallSpacing * 2, Kirigami.Units.gridUnit * 12)
        implicitHeight: linkRow.implicitHeight + 2
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: heading.opened()
        Accessible.role: Accessible.Button
        Accessible.name: heading.link
        Rectangle {
            anchors.fill: parent
            radius: {{radius_small}}
            color: Kirigami.Theme.textColor
            opacity: linkArea.containsMouse ? Pal.state.hover : 0
        }
        RowLayout {
            id: linkRow
            anchors.centerIn: parent
            width: Math.min(implicitWidth, parent.width - Kirigami.Units.smallSpacing * 2)
            spacing: 2
            PC3.Label {
                Layout.fillWidth: true
                text: heading.link
                font: Kirigami.Theme.smallFont
                opacity: Pal.state.secondary
                elide: Text.ElideRight
            }
            PC3.Label {
                text: "\u203a"
                font: Kirigami.Theme.smallFont
                opacity: Pal.state.secondary
            }
        }
    }
}
