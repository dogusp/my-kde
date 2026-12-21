/*
 * A tile of the Control Center: a rounded field a step off the popup's glass (state.tile), lifted
 * by the one hover when it does something on a click.
 */
import QtQuick
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal

Item {
    id: tile
    property bool clickable: false
    property bool hovered: area.containsMouse
    property real padding: Math.round(Kirigami.Units.gridUnit * 0.55)
    signal clicked()
    default property alias content: body.data
    // from the content's own height, not where it sits: a centred content made the height loop
    implicitHeight: {
        let h = 0;
        for (const c of body.children) h = Math.max(h, c.implicitHeight);
        return h + 2 * padding;
    }

    Rectangle {
        anchors.fill: parent
        radius: {{radius_window}}
        color: Kirigami.Theme.textColor
        opacity: Pal.state.tile + (tile.clickable && area.containsMouse ? (area.pressed ? Pal.state.press : Pal.state.hover) : 0)
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }
    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: tile.clickable
        enabled: tile.clickable
        cursorShape: tile.clickable ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: tile.clicked()
    }
    Item {
        id: body
        anchors.fill: parent
        anchors.margins: tile.padding
    }
}
