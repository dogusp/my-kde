/*
 * Wi-Fi's networks, opened in place from the network tile: Plasma's own network model (sorted and
 * de-duplicated by its applet proxy), wireless ones only. Known networks connect on a click, the
 * one in use disconnects; a new secured network asks for its password in the row, as Plasma's
 * network widget does (plasma-nm's ConnectionItem.changeState). Scans while open.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCMUtils
import org.kde.kitemmodels as KItemModels
import org.kde.plasma.networkmanagement as PlasmaNM

ColumnLayout {
    id: page
    spacing: Kirigami.Units.smallSpacing

    PlasmaNM.Handler { id: handler }
    PlasmaNM.NetworkModel { id: networks }
    PlasmaNM.AppletProxyModel { id: sorted; sourceModel: networks }
    KItemModels.KSortFilterProxyModel {
        id: wireless
        sourceModel: sorted
        filterRoleName: "Type"
        filterRowCallback: (row, parent) =>
            sourceModel.data(sourceModel.index(row, 0, parent), filterRole) === PlasmaNM.Enums.Wireless
    }
    Timer {
        interval: 10200
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: handler.requestScan()
    }

    // the network whose password is being typed (its unique name), "" for none
    property string asking: ""

    function staticPassword(security) {
        return security === PlasmaNM.Enums.StaticWep || security === PlasmaNM.Enums.WpaPsk
            || security === PlasmaNM.Enums.Wpa2Psk || security === PlasmaNM.Enums.SAE;
    }
    function choose(m) {
        if (m.ConnectionState !== PlasmaNM.Enums.Deactivated) {
            handler.deactivateConnection(m.ConnectionPath, m.DevicePath);
        } else if (m.Uuid) {
            handler.activateConnection(m.ConnectionPath, m.DevicePath, m.SpecificPath);
        } else if (staticPassword(m.SecurityType)) {
            page.asking = m.ItemUniqueName;
        } else {
            handler.addAndActivateConnection(m.DevicePath, m.SpecificPath);
        }
    }

    PageHeader { Layout.fillWidth: true; text: i18n("Wi-Fi") }

    PC3.ScrollView {
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(list.contentHeight, Kirigami.Units.gridUnit * 16)
        PC3.ScrollBar.horizontal.policy: PC3.ScrollBar.AlwaysOff
        ListView {
            id: list
            model: wireless
            spacing: 2
            clip: true
            delegate: ColumnLayout {
                id: entry
                required property var model
                width: ListView.view.width
                spacing: Kirigami.Units.smallSpacing
                readonly property bool asking: page.asking !== "" && page.asking === model.ItemUniqueName
                ListRow {
                    Layout.fillWidth: true
                    icon: entry.model.ConnectionIcon
                    text: entry.model.ItemUniqueName
                    detail: entry.model.ConnectionState === PlasmaNM.Enums.Activated ? i18n("Connected")
                          : entry.model.ConnectionState === PlasmaNM.Enums.Activating ? i18n("Connecting…")
                          : entry.model.Uuid ? i18n("Known") : ""
                    current: entry.model.ConnectionState === PlasmaNM.Enums.Activated
                    busy: entry.model.ConnectionState === PlasmaNM.Enums.Activating
                    onClicked: page.choose(entry.model)
                }
                PC3.TextField {
                    id: password
                    visible: entry.asking
                    Layout.fillWidth: true
                    Layout.leftMargin: Kirigami.Units.smallSpacing * 2
                    Layout.rightMargin: Kirigami.Units.smallSpacing * 2
                    echoMode: TextInput.Password
                    placeholderText: i18n("Password")
                    onVisibleChanged: if (visible) { text = ""; forceActiveFocus(); }
                    onAccepted: {
                        if (text === "") return;
                        handler.addAndActivateConnection(entry.model.DevicePath, entry.model.SpecificPath, text);
                        text = "";
                        page.asking = "";
                    }
                    Keys.onEscapePressed: (event) => { page.asking = ""; event.accepted = true; }
                }
            }
        }
    }
    ListRow {
        Layout.fillWidth: true
        icon: "configure-symbolic"
        text: i18n("Network Settings…")
        onClicked: { root.close(); KCMUtils.KCMLauncher.openSystemSettings("kcm_networkmanagement"); }
    }
}
