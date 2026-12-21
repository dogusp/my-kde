/*
 * Plasma's slider, moved by a notch (5 % of its range) on a wheel click or an arrow key, as
 * Plasma's own volume and brightness, while a drag stays fine. The notch is not the slider's
 * stepSize: Plasma's slider draws a tick mark per step once there are 20 or fewer, and 5 % gave
 * twenty of them under the Control Center's sliders. moved() fires as for a drag.
 */
import QtQuick
import org.kde.plasma.components as PC3

PC3.Slider {
    id: slider
    // the value the slider drives is a whole number (a volume, a brightness level)
    property bool integral: true
    // a notch: 5 % of the range, a whole step at least for whole numbers
    readonly property real notch: integral ? Math.max(1, Math.round((to - from) / 20)) : (to - from) / 20
    // a drag moves freely (whole numbers: by one), so no tick marks, unless a whole-number range is
    // twenty levels or fewer (a coarse backlight), where Plasma's marks show its real levels
    stepSize: integral ? 1 : 0

    function nudge(by) {
        const old = value;
        const next = Math.max(from, Math.min(to, value + by));
        value = integral ? Math.round(next) : next;
        if (value !== old) {
            moved();
        }
    }

    // over Plasma's own wheel area (declared later, so it lies on top): one notch a click
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.NoButton
        property int delta: 0
        onWheel: wheel => {
            delta += (wheel.angleDelta.y || -wheel.angleDelta.x) * (wheel.inverted ? -1 : 1);
            while (delta >= 120) { delta -= 120; slider.nudge(slider.notch); }
            while (delta <= -120) { delta += 120; slider.nudge(-slider.notch); }
        }
    }

    Keys.onPressed: event => {
        const up = event.key === Qt.Key_Right || event.key === Qt.Key_Up;
        const down = event.key === Qt.Key_Left || event.key === Qt.Key_Down;
        if (up || down) {
            slider.nudge((up !== (slider.mirrored && slider.horizontal) ? 1 : -1) * slider.notch);
            event.accepted = true;
        }
    }
}
