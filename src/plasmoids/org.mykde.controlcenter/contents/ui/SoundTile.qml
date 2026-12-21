/*
 * Sound: the output's volume and the output itself, from Plasma's own audio module (the one its
 * volume widget uses; private, so install.sh --doctor checks it after Plasma updates). The glyph
 * mutes, the device's name opens the list of outputs in place (SoundPage.qml).
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.volume
import "Palette.js" as Pal

Tile {
    id: tile
    readonly property var sink: PreferredDevice.sink
    readonly property bool available: !!sink && sink.name !== "auto_null"
    readonly property int percent: sink ? Math.round(sink.volume / PulseAudio.NormalVolume * 100) : 0

    ColumnLayout {
        width: parent.width
        spacing: Kirigami.Units.smallSpacing
        Heading {
            Layout.fillWidth: true
            text: i18n("Sound")
            link: tile.available ? (tile.sink.description || tile.sink.name) : i18n("No output")
            onOpened: root.page = "sound"
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing * 2
            enabled: tile.available
            MouseArea {
                id: mute
                implicitWidth: Kirigami.Units.iconSizes.small
                implicitHeight: implicitWidth
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: tile.sink.muted = !tile.sink.muted
                Accessible.role: Accessible.CheckBox
                Accessible.name: i18n("Mute")
                Accessible.checked: tile.available && tile.sink.muted
                Kirigami.Icon {
                    anchors.fill: parent
                    source: !tile.available || tile.sink.muted || tile.percent === 0 ? "audio-volume-muted-symbolic"
                          : tile.percent < 34 ? "audio-volume-low-symbolic"
                          : tile.percent < 67 ? "audio-volume-medium-symbolic" : "audio-volume-high-symbolic"
                    opacity: mute.containsMouse ? 1 : 0.7
                }
            }
            PC3.Slider {
                Layout.fillWidth: true
                from: 0
                to: PulseAudio.NormalVolume
                // 5 % a wheel notch or an arrow key, as Plasma's own volume: unset, Qt's 0.1 step
                // on a 0..65536 range was rounded back and the wheel did nothing
                stepSize: PulseAudio.NormalVolume / 20
                value: tile.available ? tile.sink.volume : 0
                onMoved: {
                    tile.sink.volume = value;
                    tile.sink.muted = value === 0;
                }
                Accessible.name: i18n("Volume")
            }
        }
    }
}
