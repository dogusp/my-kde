/*
 * A round switch as macOS's Control Center draws them: the glyph in a circle, the circle in the
 * accent's selected tone while on, a quiet well while off; its name and state beside it.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal

MouseArea {
    id: toggle
    property bool on: false
    property string icon: ""
    property string text: ""
    property string detail: ""
    property bool available: true
    property color onColor: "transparent"
    signal toggled()
    // a second action: the row's text opens something (Wi-Fi's list), the circle switches
    signal opened()
    property bool opens: false

    implicitHeight: Math.max(circle.height, label.implicitHeight)
    implicitWidth: circle.width + Kirigami.Units.smallSpacing * 2 + label.implicitWidth
    hoverEnabled: true
    enabled: available
    opacity: available ? 1 : 0.5
    cursorShape: Qt.PointingHandCursor
    onClicked: (mouse) => {
        if (opens && mouse.x > circle.width + Kirigami.Units.smallSpacing) toggle.opened();
        else toggle.toggled();
    }
    Accessible.role: Accessible.CheckBox
    Accessible.name: text
    Accessible.checked: on
    Accessible.onPressAction: toggle.toggled()

    Rectangle {
        id: circle
        width: Math.round(Kirigami.Units.gridUnit * 1.65)
        height: width
        radius: width / 2
        anchors.verticalCenter: parent.verticalCenter
        color: toggle.on ? toggle.onColor : Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b,
                                                   Pal.state.press + (toggle.containsMouse ? Pal.state.hover : 0))
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
        Kirigami.Icon {
            anchors.centerIn: parent
            width: Pal.glyph
            height: width
            roundToIconSize: false
            source: toggle.icon
            isMask: true
            color: toggle.on ? Pal.c("on_accent", Kirigami.Theme.backgroundColor) : Kirigami.Theme.textColor
        }
    }
    ColumnLayout {
        id: label
        anchors.left: circle.right
        anchors.leftMargin: Kirigami.Units.smallSpacing * 2
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        spacing: 0
        PC3.Label {
            Layout.fillWidth: true
            text: toggle.text
            font.weight: Font.DemiBold
            wrapMode: Text.WordWrap      // "Do Not Disturb" on two lines in its tile, as macOS's
            maximumLineCount: 2
            elide: Text.ElideRight
        }
        PC3.Label {
            Layout.fillWidth: true
            visible: text !== ""
            text: toggle.detail
            font: Kirigami.Theme.smallFont
            opacity: Pal.state.secondary
            elide: Text.ElideRight
        }
    }
}
