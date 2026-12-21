/*
 * Control Center: one glyph before the clock opens one glass popup, as macOS's Control Center
 * (2026-12-21, the user; option A of the Control Center canvas).
 *
 *   Wi-Fi, Bluetooth, Airplane      | Do Not Disturb
 *                                   | Night Light | Dark
 *   Display                         brightness
 *   Sound  <output device ›>        volume
 *   Now Playing                     the player in front, previous, play/pause, next
 *   Clipboard History ›, phones (KDE Connect), removable disks, apps in the background
 *
 * Wi-Fi, the output device and the clipboard's history open their list in place, so the whole popup stays one glass
 * surface. The tray's system items moved in here and the tray's arrow went with them.
 *
 * Every tile is its own file, loaded with a Loader: a tile reads one of KDE's modules (network,
 * Bluetooth, PulseAudio, MPRIS, KDE Connect), and if a Plasma update renames something in one of
 * them, only that tile stays empty instead of the whole popup (install.sh --doctor names it).
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support
import "Palette.js" as Pal

PlasmoidItem {
    id: root

    preferredRepresentation: compactRepresentation
    // The popup is made when the shell starts, not on the first click. Made on the click, its tiles
    // filled in only after it showed (Plasma's modules answer late: 270 px tall at first, 363 a
    // second later), and the window sometimes kept its first size, cutting off the lower rows
    // (seen after a shell restart, 2026-12-21). Made early, it has settled before it is opened.
    preloadFullRepresentation: true
    toolTipMainText: i18n("Control Center")
    toolTipSubText: ""

    // the page in the popup: the tiles, or a list opened in place from one of them
    property string page: ""
    onExpandedChanged: () => { if (!root.expanded) page = ""; }

    // the accent's selected tone, white reads on it (the theme's selection, Pal.selected)
    readonly property color onColor: Pal.selected(Kirigami.Theme.highlightColor)
    readonly property color onText: Pal.c("on_accent", Kirigami.Theme.backgroundColor)
    readonly property real gap: {{space_gutter}}

    // commands with no output to read (kwriteconfig6, plasma-apply-lookandfeel, apps)
    P5Support.DataSource {
        id: exec
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => disconnectSource(source)
    }
    function run(cmd) { exec.connectSource(cmd); }

    // keeps Klipper (the clipboard's history, Meta+V) alive while the Control Center is loaded;
    // the tray's clipboard widget did it before (Klipper.qml)
    Loader { source: "Klipper.qml" }
    function close() { root.expanded = false; }

    // the apps whose tray icon went passive: listed in the popup and kept out of the tray, so its
    // arrow never comes back (Background.qml); runs while the popup is closed too
    Loader { id: background; source: "Background.qml" }
    readonly property var backgroundApps: background.item ? background.item.apps : []
    function activateApp(app) { if (background.item) background.item.activate(app); }

    // ---------------------------------------------------------------- bar
    compactRepresentation: MouseArea {
        id: compact
        hoverEnabled: true
        Layout.minimumWidth: height
        Layout.preferredWidth: height
        Layout.maximumWidth: height
        Layout.fillHeight: true
        property bool wasExpanded: false
        onPressed: wasExpanded = root.expanded
        onClicked: root.expanded = !wasExpanded

        Rectangle {
            anchors.centerIn: parent
            width: compact.height - 6
            height: width
            radius: {{radius_control}}
            color: Kirigami.Theme.textColor
            opacity: root.expanded ? Pal.state.press : (compact.containsMouse ? Pal.state.hover : 0)
            Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
        Kirigami.Icon {
            anchors.centerIn: parent
            width: Pal.glyph
            height: width
            roundToIconSize: false
            source: "my-kde-control-center-symbolic"
            fallback: "configure-symbolic"
            active: compact.containsMouse
        }
    }

    // -------------------------------------------------------------- popup
    fullRepresentation: FocusScope {
        id: popup
        readonly property real popupWidth: Kirigami.Units.gridUnit * 20
        Layout.preferredWidth: popupWidth
        Layout.minimumWidth: popupWidth
        Layout.maximumWidth: popupWidth
        Layout.preferredHeight: stack.implicitHeight
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumHeight: Layout.preferredHeight
        focus: true
        Keys.onEscapePressed: root.page !== "" ? root.page = "" : root.close()

        Item {
            id: stack
            anchors.fill: parent
            implicitHeight: root.page === "" ? tiles.implicitHeight
                          : (pageLoader.item ? pageLoader.item.implicitHeight : 0)

            ColumnLayout {
                id: tiles
                anchors.left: parent.left
                anchors.right: parent.right
                spacing: root.gap
                visible: root.page === ""

                RowLayout {
                    Layout.fillWidth: true
                    spacing: root.gap
                    Loader {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.fillHeight: true
                        source: "NetworkTile.qml"
                    }
                    Loader {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.fillHeight: true
                        source: "QuickTiles.qml"
                    }
                }
                Loader { Layout.fillWidth: true; source: "DisplayTile.qml"; visible: item && item.available }
                Loader { Layout.fillWidth: true; source: "SoundTile.qml" }
                Loader { Layout.fillWidth: true; source: "NowPlaying.qml"; visible: item && item.available }
                Loader { Layout.fillWidth: true; source: "MoreTile.qml" }
            }

            Loader {
                id: pageLoader
                anchors.left: parent.left
                anchors.right: parent.right
                active: root.page !== ""
                visible: active
                source: root.page === "wifi" ? "WifiPage.qml" : root.page === "sound" ? "SoundPage.qml"
                      : root.page === "clipboard" ? "ClipboardPage.qml" : ""
            }
        }
    }
}
