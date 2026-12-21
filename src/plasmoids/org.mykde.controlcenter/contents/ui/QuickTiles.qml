/*
 * Do Not Disturb, Night Light and Dark/Light: the column beside the network tile.
 *
 * Do Not Disturb is Plasma's own (the bell's switch writes the same setting): on until turned
 * off, as the bell does it. Night Light switches KWin's Night Light itself, on its own schedule
 * (System Settings sets when), not Plasma's "pause for now", which does nothing while it is off.
 * Dark/Light switches to the other theme of the pair, as Plasma's own switch does; the follower
 * takes every component along.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.notificationmanager as NotificationManager
import org.kde.plasma.workspace.dbus as DBus
import "Palette.js" as Pal

ColumnLayout {
    id: quick
    spacing: root.gap

    NotificationManager.Settings { id: notes; live: true }
    readonly property bool dnd: {
        const until = notes.notificationsInhibitedUntil;
        return (!!until && !isNaN(until.getTime()) && until.getTime() > Date.now()) || notes.notificationsInhibitedByApplication;
    }
    function setDnd(enable) {
        if (enable) {
            const until = new Date();
            until.setFullYear(until.getFullYear() + 1);
            notes.notificationsInhibitedUntil = until;
        } else {
            notes.notificationsInhibitedUntil = undefined;
            notes.revokeApplicationInhibitions();
        }
        notes.save();
    }

    DBus.Properties {
        id: night
        busType: DBus.BusType.Session
        service: "org.kde.KWin.NightLight"
        path: "/org/kde/KWin/NightLight"
        iface: "org.kde.KWin.NightLight"
        readonly property bool available: Boolean(properties.available)
        readonly property bool enabled: Boolean(properties.enabled)
        readonly property bool warm: Boolean(properties.running) && Number(properties.currentTemperature) !== 6500
    }

    readonly property bool dark: Kirigami.Theme.backgroundColor.hslLightness <= 0.5

    Tile {
        Layout.fillWidth: true
        Layout.fillHeight: true
        RoundToggle {
            width: parent.width
            anchors.verticalCenter: parent.verticalCenter
            text: i18n("Do Not Disturb")
            icon: "notifications-disabled-symbolic"
            on: quick.dnd
            onColor: root.onColor
            detail: on ? i18n("On") : ""
            onToggled: quick.setDnd(!quick.dnd)
        }
    }

    RowLayout {
        Layout.fillWidth: true
        Layout.fillHeight: true
        spacing: root.gap
        SmallToggle {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.fillHeight: true
            text: i18n("Night Light")
            icon: "night-light-symbolic"
            on: night.enabled
            available: night.available
            onToggled: root.run("kwriteconfig6 --notify --file kwinrc --group NightColor --key Active " + (night.enabled ? "false" : "true"))
        }
        SmallToggle {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.fillHeight: true
            text: i18n("Dark")             // on in the dark theme, off in the light one, as macOS's Dark Mode
            icon: "my-kde-appearance-symbolic"
            on: quick.dark
            onToggled: root.run("plasma-apply-lookandfeel -a \"$(kreadconfig6 --file kdeglobals --group KDE --key "
                                + (quick.dark ? "DefaultLightLookAndFeel" : "DefaultDarkLookAndFeel") + ")\"")
        }
    }
}
