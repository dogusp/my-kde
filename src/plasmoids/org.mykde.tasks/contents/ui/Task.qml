/*
 * One window on the task bar: the clock's pill with the app's icon and the window's title.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal

MouseArea {
    id: task

    required property var model
    required property int index
    required property var tasks

    readonly property bool active: model.IsActive === true
    readonly property bool wants: model.IsDemandingAttention === true
    readonly property string app: model.AppName || ""
    readonly property string title: model.display || app
    readonly property bool iconOnly: width < 72

    function here() { return task.tasks.makeModelIndex(task.index); }
    function go() {
        if (task.active) task.tasks.requestToggleMinimized(task.here());
        else task.tasks.requestActivate(task.here());
    }
    // where KWin's minimise animation goes to
    function publish() {
        if (task.model.IsWindow !== true || width <= 0) return;
        const p = task.mapToGlobal(0, 0);
        task.tasks.requestPublishDelegateGeometry(task.here(), Qt.rect(p.x, p.y, task.width, task.height), task);
    }

    hoverEnabled: true
    acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
    onPressed: mouse => { if (mouse.button === Qt.RightButton) menu.open(mouse.x, mouse.y); }
    onClicked: mouse => {
        if (mouse.button === Qt.LeftButton) task.go();
        else if (mouse.button === Qt.MiddleButton) task.tasks.requestClose(task.here());
    }
    onXChanged: settle.restart()
    onWidthChanged: settle.restart()
    Component.onCompleted: settle.restart()
    Timer { id: settle; interval: 250; onTriggered: task.publish() }

    activeFocusOnTab: true
    Keys.onReturnPressed: task.go()
    Keys.onEnterPressed: task.go()
    Keys.onSpacePressed: task.go()
    Accessible.role: Accessible.Button
    Accessible.name: task.title
    Accessible.description: task.active ? i18n("The window in use") : ""
    Accessible.onPressAction: task.go()

    PlasmaCore.ToolTipArea {
        anchors.fill: parent
        mainText: task.title
        subText: task.app !== task.title ? task.app : ""
        icon: task.model.decoration
    }

    Rectangle {
        anchors.fill: parent
        radius: {{radius_control}}
        color: task.wants ? Pal.c("neutral", Kirigami.Theme.backgroundColor) : Kirigami.Theme.textColor
        opacity: (task.active ? {{state_task_active}} : task.wants ? 0.25 : 0.05)
                 + (task.pressed ? Pal.state.press : task.containsMouse ? Pal.state.hover : 0)
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }
    // the keyboard's focus
    Rectangle {
        anchors.fill: parent
        radius: {{radius_control}}
        visible: task.activeFocus
        color: "transparent"
        border.width: 2
        border.color: Pal.control(Kirigami.Theme.highlightColor)
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: task.iconOnly ? 0 : 10
        anchors.rightMargin: task.iconOnly ? 0 : 10
        spacing: 8
        // a minimised window is quieter, as it is out of sight
        opacity: task.model.IsMinimized === true && !task.containsMouse ? 0.7 : 1

        Kirigami.Icon {
            Layout.alignment: task.iconOnly ? Qt.AlignCenter : Qt.AlignVCenter
            Layout.preferredWidth: 18
            Layout.preferredHeight: 18
            source: task.model.decoration
        }
        PC3.Label {
            visible: !task.iconOnly
            Layout.fillWidth: true
            text: task.title
            textFormat: Text.PlainText
            maximumLineCount: 1
            elide: Text.ElideRight
            color: task.active || task.wants ? Kirigami.Theme.textColor : Pal.c("muted", Kirigami.Theme.backgroundColor)
            font.weight: task.active ? Font.DemiBold : Font.Normal
        }
    }

    PlasmaExtras.Menu {
        id: menu
        visualParent: task
        PlasmaExtras.MenuItem {
            text: task.model.IsMinimized === true ? i18n("Restore") : i18n("Minimize")
            icon: "window-minimize"
            enabled: task.model.IsMinimizable === true
            onClicked: task.tasks.requestToggleMinimized(task.here())
        }
        PlasmaExtras.MenuItem {
            text: i18n("Maximize")
            icon: "window-maximize"
            checkable: true
            checked: task.model.IsMaximized === true
            enabled: task.model.IsMaximizable === true
            onClicked: task.tasks.requestToggleMaximized(task.here())
        }
        PlasmaExtras.MenuItem { separator: true }
        PlasmaExtras.MenuItem {
            text: i18n("Close")
            icon: "window-close-symbolic"
            enabled: task.model.IsClosable === true
            onClicked: task.tasks.requestClose(task.here())
        }
    }
}
