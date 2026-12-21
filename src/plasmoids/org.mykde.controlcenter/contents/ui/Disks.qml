/*
 * Removable disks while one is plugged in (Plasma's hotplug engine: the devices the device
 * notifier listed). A click opens it in the file manager, or mounts it if it is not yet; the eject glyph
 * unmounts and ejects it through Solid, as the notifier's "Safely remove" does.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support

ColumnLayout {
    id: disks
    spacing: 0
    // removable and hot-plugged drives only, as the device notifier lists by default: the hotplug
    // engine also names the internal disk's partitions
    readonly property var removable: hotplug.sources.filter(udi => !!solid.data[udi] && !!solid.data[udi]["Removable"])
    readonly property int count: removable.length

    P5Support.DataSource {
        id: hotplug
        engine: "hotplug"
        connectedSources: sources
        interval: 0
    }
    P5Support.DataSource {
        id: solid
        engine: "soliddevice"
        connectedSources: hotplug.sources
        interval: 0
    }
    function quoted(s) { return "'" + String(s).replace(/'/g, "'\\''") + "'"; }

    Repeater {
        model: disks.removable
        delegate: RowLayout {
            id: disk
            required property string modelData
            readonly property var info: hotplug.data[modelData] || {}
            readonly property var mount: solid.data[modelData] || {}
            readonly property bool mounted: !!mount["Accessible"]
            Layout.fillWidth: true
            spacing: 0
            ListRow {
                Layout.fillWidth: true
                icon: "drive-removable-media-symbolic"
                text: disk.info.text || disk.modelData
                detail: disk.mounted ? i18n("Open") : i18n("Not mounted")
                // mounted: open it; not yet: mount it, and the row turns to Open
                onClicked: {
                    const path = disk.mount["File Path"];
                    if (disk.mounted && path) { root.close(); root.run("xdg-open " + disks.quoted(path)); }
                    else root.run("solid-hardware6 mount " + disks.quoted(disk.modelData));
                }
            }
            PC3.ToolButton {
                icon.name: "media-eject-symbolic"
                display: PC3.AbstractButton.IconOnly
                text: i18n("Eject")
                onClicked: root.run("solid-hardware6 eject " + disks.quoted(disk.modelData))
            }
        }
    }
}
