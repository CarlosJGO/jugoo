import QtQuick
import stage 1.0

// The garden under the bar: it grows until it takes over the screen.
Opening {
    id: root
    edge: "#7ccf4a"
    starts: 0.02
    readonly property int blades: 22
    function hole(o, rim) {
        var all = []
        for (var i = 0; i < blades; ++i) {
            var late = 0.3 * noise(i, 6), p = Stage.part(o, late, late + 0.7), wide = p * p
            if (p <= 0) continue
            var x = width * (i + 0.5) / blades, tall = height * (0.35 + 1.5 * p) * Stage.soft(p), bend = width * 0.07 * (noise(i, 8) - 0.5) * (1 + Math.sin(7 * p))
            var one = [], other = []
            for (var k = 0; k <= 10; ++k) {
                var s = k / 10, half = width / blades * (0.25 + 1.5 * wide) * Math.pow(1 - s, 0.55) * (1 + 0.5 * Math.sin(Math.PI * s)) + rim * (1 - s)
                one.push(Qt.point(x + bend * s * s - half, height + 20 - tall * s)); other.unshift(Qt.point(x + bend * s * s + half, height + 20 - tall * s))
            }
            all.push(one.concat(other, [one[0]]))
        }
        return all
    }
}
