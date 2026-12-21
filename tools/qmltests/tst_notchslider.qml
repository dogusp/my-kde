// The Control Center's slider (NotchSlider.qml): a wheel click and an arrow key move it 5 %,
// moved() fires for each, whole-number values stay whole, and no tick marks are drawn.
// Run by tools/check.py where Plasma's QML modules and qmltestrunner are installed.
import QtQuick
import QtTest
import "../../src/plasmoids/org.mykde.controlcenter/contents/ui"

Item {
    width: 400
    height: 60

    NotchSlider {
        id: volume
        width: 300
        from: 0
        to: 65536
        value: 32768
        property int moves: 0
        onMoved: moves++
    }

    TestCase {
        name: "NotchSlider"
        when: windowShown

        function init() {
            volume.value = 32768;
            volume.moves = 0;
            volume.forceActiveFocus();
        }

        function test_wheel() {
            mouseWheel(volume, 150, 10, 0, 120);
            compare(volume.value, 32768 + 3277);
            compare(volume.moves, 1);
            mouseWheel(volume, 150, 10, 0, -240);
            compare(volume.value, 32768 - 3277);
            compare(volume.moves, 3);
        }

        function test_keys() {
            keyClick(Qt.Key_Right);
            compare(volume.value, 32768 + 3277);
            keyClick(Qt.Key_Down);
            keyClick(Qt.Key_Down);
            compare(volume.value, 32768 - 3277);
            compare(volume.moves, 3);
        }

        function test_clamped() {
            volume.value = 65000;
            mouseWheel(volume, 150, 10, 0, 120);
            compare(volume.value, 65536);
            mouseWheel(volume, 150, 10, 0, 120);
            compare(volume.moves, 1);   // already at the end: no move
        }

        function test_no_tick_marks() {
            // Plasma's slider draws tick marks while (to - from) / stepSize is 1 to 20
            const steps = Math.floor((volume.to - volume.from) / volume.stepSize);
            verify(steps > 20, "steps " + steps);
            compare(volume.value % 1, 0);
        }
    }
}
