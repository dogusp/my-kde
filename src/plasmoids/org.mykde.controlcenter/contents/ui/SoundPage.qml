/*
 * The outputs, opened in place from the Sound tile: every active output device (Plasma's own
 * filter: no dummy output, no inactive ones); a click makes it the default, as the volume
 * widget's own list does (plasma-pa's ListItemBase.setAsDefault).
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCMUtils
import org.kde.plasma.private.volume

ColumnLayout {
    spacing: Kirigami.Units.smallSpacing

    SinkModel { id: sinks }
    PulseObjectFilterModel {
        id: shown
        filterOutInactiveDevices: true
        filterVirtualDevices: true
        sourceModel: sinks
    }

    PageHeader { Layout.fillWidth: true; text: i18n("Sound Output") }
    Repeater {
        model: shown
        delegate: ListRow {
            required property var model
            Layout.fillWidth: true
            icon: "audio-speakers-symbolic"
            text: model.PulseObject.description || model.PulseObject.name
            current: model.PulseObject.default
            onClicked: model.PulseObject.default = true
        }
    }
    ListRow {
        Layout.fillWidth: true
        icon: "configure-symbolic"
        text: i18n("Sound Settings…")
        onClicked: { root.close(); KCMUtils.KCMLauncher.openSystemSettings("kcm_pulseaudio"); }
    }
}
