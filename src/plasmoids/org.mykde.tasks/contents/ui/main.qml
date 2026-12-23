/*
 * Open Windows: the task bar (2026-12-23, the user: the open programs at the bottom, on a bar like the
 * top one, "not icons but wide, side by side"; option A of three, a box each, every window its own).
 * Every window is a pill as the clock's on the top bar, with the app's icon and the window's title; the
 * one in use is a clear step stronger and in the text colour. The pills are one width, at most
 * {{task_width}} px, and narrow together when the bar fills up, down to the icon alone.
 *
 *   click        go to the window; on the one in use, minimise it (Plasma's own task manager's rule)
 *   middle click close it
 *   right click  minimise, maximise, close
 *
 * Plasma's task manager could not be this: it draws labels in frames of the Plasma style, and its
 * rows and widths are compiled. It reads the same model (org.kde.taskmanager). As in the active app's
 * widget, each delegate reads its own roles; an index is made at the moment it is used, never stored.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import org.kde.taskmanager as TaskManager
import "Palette.js" as Pal

PlasmoidItem {
    id: root
    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    toolTipMainText: ""

    TaskManager.ActivityInfo { id: activityInfo }
    TaskManager.TasksModel {
        id: tasksModel
        groupMode: TaskManager.TasksModel.GroupDisabled
        // in the order they were opened, so a pill keeps its place
        sortMode: TaskManager.TasksModel.SortManual
        filterByActivity: true
        activity: activityInfo.currentActivity
    }

    fullRepresentation: Item {
        id: bar
        Layout.fillWidth: true
        Layout.fillHeight: true

        readonly property int gap: Kirigami.Units.smallSpacing
        readonly property real cell: row.count > 0
            ? Math.max(height, Math.min({{task_width}}, Math.floor((width - gap * (row.count - 1)) / row.count))) : 0

        ListView {
            id: row
            anchors.fill: parent
            orientation: ListView.Horizontal
            spacing: bar.gap
            clip: true
            // the pills narrow before there is anything to scroll; past that the wheel moves the row
            interactive: contentWidth > width
            boundsBehavior: Flickable.StopAtBounds
            model: tasksModel
            delegate: Task {
                width: bar.cell
                height: row.height
                tasks: tasksModel
            }
        }
    }
}
