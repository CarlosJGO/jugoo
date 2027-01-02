import QtQuick
import stage 1.0

// Seraph: a line of light from top to bottom, that opens like two wings.
Opening {
    id: root
    coats: 3
    starts: 0.14
    function pair(o, rim) {
        var one = [], other = [], n = 54, whole = Stage.part(o, 0.45, 1)
        for (var k = 0; k <= n; ++k) {
            var s = k / n, plume = Math.abs(Math.sin(s * Math.PI * 9)), arch = Math.pow(Math.sin(Math.PI * Math.min(1, s * 0.8 + 0.12)), 1.5)
            var half = width * 0.56 * o * Stage.mix(arch * (0.72 + 0.28 * plume), 1, whole) + rim * (1 + 0.6 * plume)
            one.push(Qt.point(width / 2 - half, -10 + (height + 20) * s)); other.unshift(Qt.point(width / 2 + half, -10 + (height + 20) * s))
        }
        return [one.concat(other, [one[0]])]
    }
    function paint(o) { var r = height * 0.016 * Math.min(1, o * 20); return [["#ffcf6b", pair(o, r * 2)], ["#fffaf0", pair(o, r)], [dark, pair(o, 0)]] }
    Rectangle {     // the light
        readonly property real thin: root.leaving ? Stage.part(root.u, 0.8, 0.92) : 1
        visible: root.leaving ? root.u > 0.8 : root.o <= 0.02
        width: root.height * 0.012 * thin; height: root.height * root.enter; radius: width / 2; color: "#fffaf0"
        anchors.centerIn: parent
    }
}
