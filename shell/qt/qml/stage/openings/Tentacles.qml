import QtQuick
import stage 1.0

// From below: what is seen of it is not all of it.
Opening {
    id: root
    edge: "#55e08a"
    starts: 0.02
    readonly property int arms: 8
    function hole(o, rim) {
        var all = []
        for (var i = 0; i < arms; ++i) {
            var late = 0.22 * noise(i, 4), p = Stage.part(o, late, late + 0.78), fat = Math.pow(Stage.part(p, 0.35, 1), 1.6)
            if (p <= 0) continue
            var one = [], other = [], tall = height * 1.25 * Stage.soft(p), n = 18
            for (var k = 0; k <= n; ++k) {
                var s = k / n, y = height + 20 - tall * s
                var x = width * (i + 0.5) / arms + width * 0.045 * (1 - fat) * s * Math.sin(5 * s + i * 1.7 + 8 * p) * 1.6
                var half = width / arms * Stage.mix(0.34 * Math.pow(1 - s, 0.7), 0.62, fat) + rim
                one.push(Qt.point(x - half, y)); other.unshift(Qt.point(x + half, y))
            }
            all.push(one.concat(other, [one[0]]))
        }
        return all
    }
}
