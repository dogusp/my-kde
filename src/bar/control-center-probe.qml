// install.sh --doctor: compile every file of the Control Center against the QML modules installed
// now, as Plasma would, and name the ones that no longer resolve (a module gone or a type renamed by
// a Plasma update). Run: qml-qt6 control-center-probe.qml -- <the package's contents/ui>
// Exits 1 when a file fails. Properties renamed inside a type only show at run time, not here.
import QtQuick
QtObject {
    Component.onCompleted: {
        const dir = Qt.application.arguments[Qt.application.arguments.length - 1];
        const files = ["main.qml", "NetworkTile.qml", "QuickTiles.qml", "DisplayTile.qml", "SoundTile.qml", "SoundPage.qml",
                       "NowPlaying.qml", "WifiPage.qml", "MoreTile.qml", "Phones.qml", "Disks.qml", "Klipper.qml", "ClipboardPage.qml",
                       "NotchSlider.qml",
                       "Background.qml"];
        let bad = 0;
        for (const f of files) {
            const c = Qt.createComponent("file://" + dir + "/" + f, Component.PreferSynchronous);
            if (c.status !== Component.Ready) { bad++; console.warn("bad " + f + ": " + c.errorString().trim().replace(/\n/g, " | ")); }
            
        }
        Qt.exit(bad ? 1 : 0);
    }
}
