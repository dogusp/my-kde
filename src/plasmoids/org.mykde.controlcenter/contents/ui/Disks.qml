/*
 * Removable disks while one is plugged in (Plasma's hotplug engine: the devices the device
 * notifier listed). A click opens it in the file manager, or mounts it if it is not yet; the eject glyph
 * makes it safe to pull out as the notifier's "Safely remove" does: a disc is ejected from its drive,
 * anything else is torn down through Solid (unmounted, its LUKS layer closed; `solid-hardware6 eject`
 * works only on optical drives and failed on every USB stick, silently). The row says what happened:
 * busy while it runs, then "Safe to remove", or the error Solid gave.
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

    // per disk: {busy, text}, what the last mount or removal did
    property var status: ({})
    function setStatus(udi, busy, text) {
        const next = Object.assign({}, status);
        next[udi] = {busy: busy, text: text};
        status = next;
    }
    // each command is its own source, with a counter, so a repeat is never dropped as a duplicate
    property int serial: 0
    property var pending: ({})
    function act(udi, cmd, okText) {
        const source = cmd + " # " + (++serial);
        pending[source] = {udi: udi, ok: okText};
        setStatus(udi, true, "");
        runner.connectSource(source);
    }
    P5Support.DataSource {
        id: runner
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source);
            const job = disks.pending[source];
            if (!job) return;
            delete disks.pending[source];
            // solid-hardware6 exits 0 even when Solid refused (checked on 6.33): its "Error: …" line
            // is the only sign, so a line starting so counts as a failure too
            const out = (String(data["stdout"] || "") + "\n" + String(data["stderr"] || "")).split("\n");
            const errLine = out.find(l => l.indexOf("Error:") === 0) || "";
            const err = errLine.replace(/^Error:\s*/, "") || out.filter(l => l.trim() !== "").pop() || "";
            if (data["exit code"] === 0 && errLine === "") disks.setStatus(job.udi, false, job.ok);
            else {
                disks.setStatus(job.udi, false, err || i18n("Could not do it"));
                console.warn("my-kde disks:", source, data["exit code"], err);
            }
        }
    }
    function remove(udi) {
        const types = (solid.data[udi] || {})["Device Types"] || [];
        const parent = (solid.data[udi] || {})["Parent UDI"] || "";
        if (types.indexOf("Optical Disc") >= 0 && parent)
            act(udi, "solid-hardware6 eject " + quoted(parent), i18n("Ejected"));
        else
            act(udi, "solid-hardware6 unmount " + quoted(udi), i18n("Safe to remove"));
    }

    Repeater {
        model: disks.removable
        delegate: RowLayout {
            id: disk
            required property string modelData
            readonly property var info: hotplug.data[modelData] || {}
            readonly property var mount: solid.data[modelData] || {}
            readonly property bool mounted: !!mount["Accessible"]
            readonly property var state: disks.status[modelData] || {busy: false, text: ""}
            // mounted again (here or elsewhere): an old "Safe to remove" no longer holds
            onMountedChanged: if (mounted && !state.busy && state.text !== "") disks.setStatus(modelData, false, "")
            Layout.fillWidth: true
            spacing: 0
            ListRow {
                Layout.fillWidth: true
                icon: "drive-removable-media-symbolic"
                text: disk.info.text || disk.modelData
                // what the last action said wins over the plain state, until the next one
                detail: disk.state.text !== "" ? disk.state.text : (disk.mounted ? i18n("Open") : i18n("Not mounted"))
                busy: disk.state.busy
                // mounted: open it; not yet: mount it, and the row turns to Open
                onClicked: {
                    if (disk.state.busy) return;
                    const path = disk.mount["File Path"];
                    if (disk.mounted && path) { root.close(); root.run("xdg-open " + disks.quoted(path)); }
                    else disks.act(disk.modelData, "solid-hardware6 mount " + disks.quoted(disk.modelData), "");
                }
            }
            PC3.ToolButton {
                icon.name: "media-eject-symbolic"
                display: PC3.AbstractButton.IconOnly
                text: i18n("Eject")
                enabled: !disk.state.busy
                onClicked: disks.remove(disk.modelData)
            }
        }
    }
}
