import QtQuick
import stage 1.0

// Chick: the screen was the shell. It cracks in a zigzag and the two halves come off.
Opening {
    id: root
    edge: "#fff3d6"
    rim: height * 0.018
    starts: 0
    readonly property real run: leaving ? Stage.part(o, 0, 0.1) : Stage.part(t, 0, 0.26)
    function hole(o, rim) {
        var one = [], other = [], n = 22, apart = height * 0.62 * Math.pow(Stage.part(o, 0.14, 1), 1.3), reach = run * 0.52
        for (var k = 0; k <= n; ++k) {
            var s = Stage.mix(0.5 - reach, 0.5 + reach, k / n), tip = Math.sin(Math.PI * k / n), open = apart > 0 ? Stage.mix(tip, 1, Stage.part(apart, 0, height * 0.1)) : tip
            var zig = height * (k % 2 ? 0.045 : -0.045) * (0.6 + 0.6 * noise(k, 2)), half = (height * 0.006 + rim) * open + apart
            one.push(Qt.point(width * s, height / 2 + zig - half)); other.unshift(Qt.point(width * s, height / 2 + zig + half))
        }
        return [one.concat(other, [one[0]])]
    }
    Repeater {      // bits of shell
        model: 12
        Rectangle {
            required property int index
            readonly property real fly: Stage.part(root.t, 0.18, 0.6)
            visible: !root.leaving && fly > 0
            width: root.height * (0.012 + 0.02 * root.noise(index, 1)); height: width * 0.7; color: root.edge
            x: root.width * (0.1 + 0.8 * (index + root.noise(index, 2)) / 12)
            y: root.height * (0.5 - (0.5 + root.noise(index, 3)) * fly + 1.3 * fly * fly)
            rotation: 400 * fly * (index % 2 ? 1 : -1)
        }
    }
}
