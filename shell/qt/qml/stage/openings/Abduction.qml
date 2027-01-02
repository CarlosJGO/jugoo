import QtQuick
import stage 1.0

// Alien: a saucer comes down and its light takes the screen away.
Opening {
    id: root
    edge: "#9dffb0"
    rim: height * 0.02
    readonly property real low: height * 0.17
    function hole(o, rim) {
        var top = Stage.mix(low, -20, Stage.part(o, 0.5, 1)), a = width * (0.03 * Math.min(1, o * 8) + 0.6 * o * o * o) + rim, b = width * 0.62 * Math.sqrt(o) + rim
        var end = Stage.mix(low, height + 20, Math.min(1, o * 6))
        return [[Qt.point(width / 2 - a, top), Qt.point(width / 2 + a, top), Qt.point(width / 2 + b, end), Qt.point(width / 2 - b, end), Qt.point(width / 2 - a, top)]]
    }
    Item {
        readonly property real away: root.leaving ? Stage.part(root.u, 0.8, 1) : 1 - root.enter
        x: root.width / 2; y: root.low - away * root.height * 0.4
        rotation: 5 * Math.sin((root.t + root.u) * 22)
        scale: root.height / 1000
        Rectangle { x: -75; y: -95; width: 150; height: 130; radius: 75; color: "#bfefff"; border { width: 8; color: "#22223a" } }
        Rectangle { x: -190; y: -42; width: 380; height: 76; radius: 38; color: "#8d93b8"; border { width: 8; color: "#22223a" } }
        Repeater {
            model: 5
            Rectangle {
                required property int index
                x: -144 + index * 66; y: -16; width: 24; height: 24; radius: 12
                color: (index + Math.floor((root.t + root.u) * 14)) % 2 ? "#ffe66b" : root.edge
            }
        }
    }
}
