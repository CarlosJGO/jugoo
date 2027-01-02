import QtQuick
import stage 1.0

// The screen was thinner than it looked: it cracks from a point and the cracks widen.
Opening {
    id: root
    edge: "#d8f3ff"
    rim: height * 0.005
    starts: 0
    readonly property int cracks: 11
    readonly property real run: leaving ? Stage.part(o, 0, 0.12) : Stage.soft(Stage.part(t, 0, 0.26))
    function hole(o, rim) {
        var all = [], wide = Math.pow(Stage.part(o, 0.12, 1), 1.5)
        for (var i = 0; i < cracks; ++i) {
            var a = 2 * Math.PI * (i + 0.5 * noise(i, 1) * (1 - wide)) / cracks, one = [], other = [], n = 9
            for (var k = 0; k <= n; ++k) {
                var s = k / n, r = far * 1.25 * s * run, bent = a + 0.16 * (noise(i * 10 + k, 5) - 0.5) * (1 - wide)
                var half = Math.PI / cracks * 1.15 * wide, thin = (height * 0.005 * (1 - s) + rim * (1 - 0.7 * s)) 
                var left = bent - half, right = bent + half
                one.push(Qt.point(width / 2 + r * Math.cos(left) + thin * Math.sin(left), height / 2 + r * Math.sin(left) - thin * Math.cos(left)))
                other.unshift(Qt.point(width / 2 + r * Math.cos(right) - thin * Math.sin(right), height / 2 + r * Math.sin(right) + thin * Math.cos(right)))
            }
            all.push(one.concat(other, [one[0]]))
        }
        return all
    }
}
