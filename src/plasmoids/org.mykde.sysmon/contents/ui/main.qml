/*
 * Usage: CPU, memory and network in the bar, as a menu bar stats app shows them.
 *
 * In the bar each one is a short caption over its value, nothing more (small graphs
 * there were tried and read as clutter). Click for the details: larger graphs of the last three minutes,
 * memory in bytes, both network directions, and a way into System Monitor.
 *
 * The numbers come from Plasma's own sensors (org.kde.ksysguard.sensors), the ones
 * System Monitor reads. Graphs are quiet: a muted line that turns amber above 80 %
 * and red above 95 %, so colour appears only when it means something.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.ksysguard.sensors as Sensors
import org.kde.plasma.plasma5support as P5Support
import "Palette.js" as Pal

PlasmoidItem {
    id: root

    preferredRepresentation: compactRepresentation
    toolTipMainText: ""
    toolTipSubText: ""

    readonly property color ground: Kirigami.Theme.backgroundColor
    function pal(name) { return Pal.c(name, root.ground); }

    // ---- samples ------------------------------------------------------------

    readonly property int popupSamples: 90     // three minutes in the details
    readonly property int interval: 2000

    Sensors.Sensor { id: cpu; sensorId: "cpu/all/usage"; updateRateLimit: root.interval }
    Sensors.Sensor { id: mem; sensorId: "memory/physical/usedPercent"; updateRateLimit: root.interval }
    Sensors.Sensor { id: memUsed; sensorId: "memory/physical/used"; updateRateLimit: root.interval }
    Sensors.Sensor { id: memTotal; sensorId: "memory/physical/total"; updateRateLimit: 60000 }
    Sensors.Sensor { id: down; sensorId: "network/all/download"; updateRateLimit: root.interval }
    Sensors.Sensor { id: up; sensorId: "network/all/upload"; updateRateLimit: root.interval }

    property var cpuHist: []
    property var memHist: []
    property var downHist: []
    property var upHist: []

    function num(v) { const n = Number(v); return isFinite(n) ? n : 0; }
    function pushed(list, v) {
        const out = list.slice(Math.max(0, list.length - root.popupSamples + 1));
        out.push(v);
        return out;
    }

    Timer {
        interval: root.interval
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: {
            root.cpuHist = root.pushed(root.cpuHist, root.num(cpu.value));
            root.memHist = root.pushed(root.memHist, root.num(mem.value));
            root.downHist = root.pushed(root.downHist, root.num(down.value));
            root.upHist = root.pushed(root.upHist, root.num(up.value));
        }
    }

    // ---- formatting -----------------------------------------------------------

    // bytes per second, short enough for the bar: 0, 512B, 30K, 1.2M, 12M, 1.1G
    function rate(b) {
        b = root.num(b);
        if (b < 1) return "0";
        const units = ["B", "K", "M", "G"];
        let i = 0;
        while (b >= 1000 && i < units.length - 1) { b /= 1024; ++i; }
        return (b < 10 && i > 0 ? b.toFixed(1) : Math.round(b)) + units[i];
    }
    function bytes(b) {
        b = root.num(b);
        const units = ["B", "KiB", "MiB", "GiB", "TiB"];
        let i = 0;
        while (b >= 1024 && i < units.length - 1) { b /= 1024; ++i; }
        return b.toFixed(i >= 3 ? 1 : 0) + " " + units[i];
    }
    function percent(v) { return Math.round(root.num(v)) + "%"; }

    // muted, amber above 80 %, red above 95 %: the same steps as the disk and memory alarms
    function loadColor(v) {
        v = root.num(v);
        return v > 95 ? root.pal("negative") : v > 80 ? root.pal("neutral") : root.pal("muted");
    }
    // a value in the bar: plain text, amber or red only when the load is high
    function valueColor(v) { return root.num(v) > 80 ? root.loadColor(v) : root.pal("fg_soft"); }
    // a network graph is scaled to its busiest sample, never below 100 KiB/s, so an idle
    // line stays flat instead of magnifying noise
    function netMax(a, b) {
        let m = 100 * 1024;
        for (const v of a) m = Math.max(m, v);
        for (const v of b) m = Math.max(m, v);
        return m;
    }

    // ---- System Monitor -------------------------------------------------------

    P5Support.DataSource {
        id: exec
        engine: "executable"
        onNewData: sourceName => disconnectSource(sourceName)
    }
    function openMonitor() {
        exec.connectSource("plasma-systemmonitor");
        root.expanded = false;
    }

    // ---- in the bar -------------------------------------------------------------

    component Cell: ColumnLayout {
        id: cell
        property string upper
        property string lower
        // the caption in the secondary text colour: faint read 1.7:1 on the light bar (2026-12-21)
        property color upperColor: root.pal("muted")
        property color lowerColor: root.pal("fg_soft")
        property string widest: "100%"
        spacing: -2
        Layout.alignment: Qt.AlignVCenter
        // a fixed width, so the bar does not shift as the numbers change
        Layout.preferredWidth: metrics.advanceWidth
        TextMetrics { id: metrics; font: valueText.font; text: cell.widest }
        Text {
            text: cell.upper
            color: cell.upperColor
            font.family: "{{mono_font}}"
            font.pixelSize: Math.round(Kirigami.Theme.smallFont.pixelSize * 0.9)
            Layout.alignment: Qt.AlignRight
        }
        Text {
            id: valueText
            text: cell.lower
            color: cell.lowerColor
            font.family: "{{mono_font}}"
            font.pixelSize: Math.round(Kirigami.Theme.smallFont.pixelSize * 0.9)
            Layout.alignment: Qt.AlignRight
        }
    }

    compactRepresentation: MouseArea {
        id: compact
        // 3 px less room on the right, where the separator and the tray follow: the tray pads its
        // first icon itself, so with even room the line sat nearer the tray (2026-12-15, 33 / 26
        // screen px at 1.8)
        readonly property real trim: 3
        Layout.minimumWidth: cells.implicitWidth + Kirigami.Units.largeSpacing * 2 - trim
        Layout.preferredWidth: Layout.minimumWidth
        Layout.fillHeight: true
        hoverEnabled: true
        property bool wasExpanded: false
        onPressed: wasExpanded = root.expanded
        onClicked: root.expanded = !wasExpanded

        // the same hover as the launcher button beside it on the bar
        Rectangle {
            anchors.fill: parent
            anchors.margins: 3
            radius: {{radius_control}}
            color: Kirigami.Theme.textColor
            opacity: root.expanded ? Pal.state.press : (compact.containsMouse ? Pal.state.hover : 0)
            Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }

        RowLayout {
            id: cells
            anchors.centerIn: parent
            anchors.horizontalCenterOffset: compact.trim / 2
            spacing: Kirigami.Units.largeSpacing

            Cell {
                upper: "CPU"
                lower: root.percent(cpu.value)
                lowerColor: root.valueColor(cpu.value)
            }
            Cell {
                upper: "MEM"
                lower: root.percent(mem.value)
                lowerColor: root.valueColor(mem.value)
            }
            Cell {
                upper: "↓" + root.rate(down.value)
                lower: "↑" + root.rate(up.value)
                upperColor: root.pal("fg_soft")
                lowerColor: root.pal("muted")
                widest: "↓1.2M"
            }
        }
    }

    // ---- details --------------------------------------------------------------

    component Section: ColumnLayout {
        id: section
        property string title
        property string value
        property color valueColor: root.pal("fg")
        property string detail
        property alias series: big.series
        property alias colors: big.colors
        property alias maximum: big.maximum
        Layout.fillWidth: true
        // the launcher's content line, smallSpacing in from the popup's edge (docs/DESIGN.md, Alignment)
        Layout.leftMargin: Kirigami.Units.smallSpacing
        Layout.rightMargin: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            Layout.fillWidth: true
            PC3.Label { text: section.title; color: root.pal("muted"); Layout.fillWidth: true }
            PC3.Label { text: section.value; color: section.valueColor; font.family: "{{mono_font}}" }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3
            radius: {{radius_control}}
            color: root.pal("bg3")
            opacity: 1
            Spark {
                id: big
                anchors.fill: parent
                anchors.margins: 1
                samples: root.popupSamples
                lineWidth: 1.5
                fillAlpha: 0.22
            }
        }
        PC3.Label {
            visible: text !== ""
            text: section.detail
            color: root.pal("muted")
            font.family: "{{mono_font}}"
            font.pixelSize: Kirigami.Theme.smallFont.pixelSize
        }
    }

    fullRepresentation: ColumnLayout {
        Layout.minimumWidth: Kirigami.Units.gridUnit * 18
        Layout.preferredWidth: Layout.minimumWidth
        Layout.minimumHeight: implicitHeight
        Layout.preferredHeight: implicitHeight
        spacing: Kirigami.Units.largeSpacing

        Section {
            title: "Processor"
            value: root.percent(cpu.value)
            series: [root.cpuHist]
            colors: [root.loadColor(cpu.value)]
            maximum: 100
        }
        Section {
            title: "Memory"
            value: root.percent(mem.value)
            detail: root.bytes(memUsed.value) + " of " + root.bytes(memTotal.value)
            series: [root.memHist]
            colors: [root.loadColor(mem.value)]
            maximum: 100
        }
        Section {
            title: "Network"
            value: "↓" + root.rate(down.value) + "  ↑" + root.rate(up.value)
            detail: "down " + root.bytes(down.value) + "/s · up " + root.bytes(up.value) + "/s"
            series: [root.downHist, root.upHist]
            colors: [root.pal("fg_soft"), root.pal("faint")]
            maximum: root.netMax(root.downHist, root.upHist)
        }

        PC3.ToolButton {
            Layout.alignment: Qt.AlignRight
            // its text ends on the line, its box past it
            Layout.rightMargin: Kirigami.Units.smallSpacing - rightPadding
            text: "System Monitor"
            icon.name: "utilities-system-monitor"
            onClicked: root.openMonitor()
        }
    }
}
