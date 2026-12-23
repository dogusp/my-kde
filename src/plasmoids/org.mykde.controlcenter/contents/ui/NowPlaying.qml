/*
 * Now Playing: the player in front (Plasma's MPRIS multiplexer, the one its media widget follows),
 * its cover, title and artist, and previous, play/pause, next. A click on the title brings the
 * player forward. Hidden while nothing plays or is paused.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.mpris as Mpris
import "Palette.js" as Pal

Tile {
    id: tile
    Mpris.Mpris2Model { id: players }
    readonly property var player: players.currentPlayer
    readonly property bool available: !!player && (player.track || "") !== ""
    readonly property bool playing: !!player && player.playbackStatus === Mpris.PlaybackStatus.Playing

    RowLayout {
        width: parent.width
        spacing: Kirigami.Units.smallSpacing * 2

        MouseArea {
            Layout.fillWidth: true
            implicitHeight: info.implicitHeight
            cursorShape: tile.player && tile.player.canRaise ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: if (tile.player && tile.player.canRaise) { tile.player.Raise(); root.close(); }
            RowLayout {
                id: info
                anchors.left: parent.left
                anchors.right: parent.right
                spacing: Kirigami.Units.smallSpacing * 2
                Rectangle {
                    implicitWidth: Math.round(Kirigami.Units.gridUnit * 2.2)
                    implicitHeight: implicitWidth
                    radius: {{radius_control}}
                    color: Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, Pal.state.press)
                    clip: true
                    Kirigami.Icon {
                        anchors.centerIn: parent
                        width: Pal.glyph
                        height: width
                        visible: cover.status !== Image.Ready
                        source: "audio-x-generic-symbolic"
                        opacity: Pal.state.secondary
                    }
                    Image {
                        id: cover
                        anchors.fill: parent
                        source: tile.player ? tile.player.artUrl : ""
                        fillMode: Image.PreserveAspectCrop
                        sourceSize: Qt.size(width * 2, height * 2)
                        asynchronous: true
                        visible: status === Image.Ready
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    PC3.Label {
                        Layout.fillWidth: true
                        text: tile.player ? tile.player.track : ""
                        font.weight: Font.DemiBold
                        elide: Text.ElideRight
                    }
                    PC3.Label {
                        Layout.fillWidth: true
                        text: tile.player ? [tile.player.artist, tile.player.identity].filter(s => !!s).join(" · ") : ""
                        font: Kirigami.Theme.smallFont
                        opacity: Pal.state.secondary
                        elide: Text.ElideRight
                    }
                }
            }
        }
        PC3.ToolButton {
            icon.name: "media-skip-backward-symbolic"
            display: PC3.AbstractButton.IconOnly
            text: i18n("Previous")
            enabled: !!tile.player && tile.player.canGoPrevious
            onClicked: tile.player.Previous()
        }
        PC3.ToolButton {
            icon.name: tile.playing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"
            display: PC3.AbstractButton.IconOnly
            text: tile.playing ? i18n("Pause") : i18n("Play")
            enabled: !!tile.player && (tile.playing ? tile.player.canPause : tile.player.canPlay)
            onClicked: tile.player.PlayPause()
        }
        PC3.ToolButton {
            icon.name: "media-skip-forward-symbolic"
            display: PC3.AbstractButton.IconOnly
            text: i18n("Next")
            enabled: !!tile.player && tile.player.canGoNext
            onClicked: tile.player.Next()
        }
    }
}
