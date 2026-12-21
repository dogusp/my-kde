/*
 * my-kde window switcher (Alt+Tab): live previews of the windows in a row, wrapping
 * to more rows when there are many. The chosen one is ringed in the accent over the
 * selection tint; under each preview the app's icon and its title.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kwin as KWin
import org.kde.kirigami as Kirigami
import "Palette.js" as Pal

KWin.TabBoxSwitcher {
    id: tabBox

    Instantiator {
        active: tabBox.visible
        delegate: PlasmaCore.Dialog {
            location: PlasmaCore.Types.Floating
            visible: true
            flags: Qt.ToolTip | Qt.X11BypassWindowManagerHint
            x: tabBox.screenGeometry.x + Math.round((tabBox.screenGeometry.width - main.width) / 2)
            y: tabBox.screenGeometry.y + Math.round((tabBox.screenGeometry.height - main.height) / 2)

            mainItem: FocusScope {
                id: main
                focus: true

                readonly property real screenRatio: tabBox.screenGeometry.width / tabBox.screenGeometry.height
                readonly property int pad: Kirigami.Units.smallSpacing
                readonly property int thumbWidth: Kirigami.Units.gridUnit * 11
                readonly property int thumbHeight: Math.round(thumbWidth / screenRatio)
                readonly property int captionHeight: Kirigami.Units.gridUnit * 1.6
                readonly property int cellW: thumbWidth + pad * 4
                readonly property int cellH: thumbHeight + captionHeight + pad * 5
                readonly property int columns: Math.max(1, Math.min(grid.count, Math.floor(tabBox.screenGeometry.width * 0.85 / cellW)))
                readonly property int rows: Math.max(1, Math.ceil(grid.count / columns))

                width: columns * cellW
                height: Math.min(rows * cellH, tabBox.screenGeometry.height * 0.7)

                GridView {
                    id: grid
                    anchors.fill: parent
                    focus: true
                    clip: true
                    model: tabBox.model
                    currentIndex: tabBox.currentIndex
                    cellWidth: main.cellW
                    cellHeight: main.cellH
                    keyNavigationWraps: true
                    highlightMoveDuration: 0
                    onCurrentIndexChanged: tabBox.currentIndex = currentIndex

                    delegate: MouseArea {
                        id: cell
                        required property int index
                        required property var model
                        readonly property bool current: GridView.isCurrentItem
                        width: grid.cellWidth
                        height: grid.cellHeight
                        hoverEnabled: true
                        Accessible.name: model.caption
                        Accessible.role: Accessible.ListItem
                        onClicked: tabBox.model.activate(index)

                        // chosen: selection tint and an accent ring; pointed at: a faint lift
                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: main.pad / 2
                            radius: {{radius_window}}
                            visible: cell.containsMouse && !cell.current
                            color: Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, Pal.state.hover)
                        }
                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: main.pad / 2
                            radius: {{radius_window}}
                            visible: cell.current
                            // the accent's selected row is full strength since 2026-12-21 (macOS's
                            // selection); behind a preview it stays the quiet tint it was
                            color: Kirigami.Theme.highlightColor
                            opacity: 0.2
                        }
                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: main.pad / 2
                            radius: {{radius_window}}
                            visible: cell.current
                            color: "transparent"
                            border.width: 1.5
                            border.color: Kirigami.Theme.focusColor
                        }

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: main.pad * 2
                            spacing: main.pad

                            // the thumbnail keeps its window's shape inside this box
                            Item {
                                Layout.fillWidth: true
                                Layout.preferredHeight: main.thumbHeight
                                Rectangle {
                                    anchors.fill: parent
                                    radius: {{radius_small}}
                                    color: Qt.rgba(0, 0, 0, 0.25)
                                    visible: cell.model.minimized
                                }
                                KWin.WindowThumbnail {
                                    anchors.fill: parent
                                    wId: cell.model.windowId
                                    opacity: cell.model.minimized ? 0.5 : 1
                                }
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                Layout.preferredHeight: main.captionHeight
                                spacing: main.pad * 1.5
                                Kirigami.Icon {
                                    Layout.preferredWidth: 14
                                    Layout.preferredHeight: 14
                                    source: cell.model.icon
                                }
                                PC3.Label {
                                    Layout.fillWidth: true
                                    text: cell.model.caption
                                    textFormat: Text.PlainText
                                    elide: Text.ElideMiddle
                                    font: Kirigami.Theme.smallFont
                                    color: cell.current ? Kirigami.Theme.textColor : Pal.c("muted", Kirigami.Theme.backgroundColor)
                                }
                            }
                        }
                    }
                }

                PC3.Label {
                    anchors.centerIn: parent
                    visible: grid.count === 0
                    color: Pal.c("muted", Kirigami.Theme.backgroundColor)
                    text: i18ndc("kwin", "@info:placeholder no entries in the task switcher", "No open windows")
                }

                Keys.onPressed: event => {
                    if (event.key === Qt.Key_Left) grid.moveCurrentIndexLeft();
                    else if (event.key === Qt.Key_Right) grid.moveCurrentIndexRight();
                    else if (event.key === Qt.Key_Up) grid.moveCurrentIndexUp();
                    else if (event.key === Qt.Key_Down) grid.moveCurrentIndexDown();
                    else return;
                    tabBox.currentIndex = grid.currentIndex;
                }
            }

            onSceneGraphError: () => {}
        }
    }
}
