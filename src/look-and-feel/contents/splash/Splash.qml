/*
    my-kde splash: the theme's mark on the panel colour, and a thin line that fills as the session
    starts. No spinner: the line is the progress, nothing moves for attention.
*/

import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    color: "{{bg0}}"

    // set by ksplashqml: 1 (shown) ... 6 (desktop ready); the session ends the splash itself
    property int stage

    readonly property real markSize: Kirigami.Units.gridUnit * 4

    onStageChanged: {
        if (stage == 2) {
            fadeIn.running = true;
        }
    }

    Item {
        id: content
        anchors.fill: parent
        opacity: 0

        // the theme's mark, Ion's orbit and ion, as on the bar where it opens the system menu
        // (2026-12-21; before, the launcher's app grid)
        Kirigami.Icon {
            id: mark
            width: root.markSize
            height: root.markSize
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -root.markSize / 4
            source: "my-kde-mark-symbolic"
            fallback: "view-app-grid-symbolic"
            isMask: true
            color: "{{fg}}"
        }

        // progress: a 2px line under the mark, accent over a quiet track
        Rectangle {
            id: track
            width: root.markSize * 2
            height: 2
            radius: 1
            color: "{{border}}"
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: mark.bottom
            anchors.topMargin: root.markSize * 0.6

            Rectangle {
                height: parent.height
                radius: 1
                color: "{{accent}}"
                width: parent.width * Math.min(1, Math.max(0, root.stage - 1) / 5)
                Behavior on width {
                    NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
                }
            }
        }
    }

    OpacityAnimator {
        id: fadeIn
        running: false
        target: content
        from: 0
        to: 1
        duration: Kirigami.Units.longDuration * 2
        easing.type: Easing.InOutQuad
    }
}
