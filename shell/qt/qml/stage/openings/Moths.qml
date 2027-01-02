import QtQuick
import stage 1.0

// Átropos: moths come out of one point, and where they pass the light goes out.
Opening {
    id: root
    edge: "#d9b36a"
    rim: height * 0.004
    starts: 0
    function hole(o, rim) {
        var all = [round(width / 2, height / 2, function(a, k) { return far * 1.45 * o * o * (0.78 + 0.22 * noise(k, 2)) + rim * Math.min(1, o * 9) }, 40)]
        for (var i = 0; i < 46; ++i) {
            var late = 0.25 * noise(i, 1), p = Stage.part(o, late, late + 0.75)
            if (p <= 0) continue
            // Half of them fly ahead; the others, on the edge of the dark.
            var a = i * 2.4, r = i % 2 ? far * (0.05 + 1.2 * o * o) : far * (0.12 + 1.15 * Stage.soft(p)) * (0.55 + 0.45 * noise(i, 6)), size = height * (0.04 + 0.16 * p) * (0.6 + 0.7 * noise(i, 4)) + rim * 2
            var x = width / 2 + r * Math.cos(a + 0.5 * p), y = height / 2 + r * Math.sin(a + 0.5 * p), flap = 0.45 + 0.55 * Math.abs(Math.sin(p * 16 + i)), lean = a + Math.PI / 2
            var c = Math.cos(lean), s = Math.sin(lean)
            all.push([[0, -0.3], [0.5, -0.75], [1.15, -0.6], [0.95, 0], [0.5, 0.15], [0.62, 0.65], [0.2, 0.6], [0, 0.35], [-0.2, 0.6], [-0.62, 0.65], [-0.5, 0.15], [-0.95, 0], [-1.15, -0.6], [-0.5, -0.75], [0, -0.3]].map(function(q) {
                var dx = q[0] * size * flap, dy = q[1] * size
                return Qt.point(x + dx * c - dy * s, y + dx * s + dy * c)
            }))
        }
        return all
    }
}
