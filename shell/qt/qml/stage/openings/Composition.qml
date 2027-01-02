import QtQuick
import stage 1.0

// Bauhaus: the screen is a canvas, and is composed again with circles, squares and triangles.
Opening {
    id: root
    starts: 0.02
    coats: 4
    readonly property var inks: ["#e2382e", "#2457c5", "#f6c02c"]
    function piece(i, o, grow) {
        var w = width / 5, h = height / 3, x = (i % 5 + 0.5) * w, y = (Math.floor(i / 5) + 0.5) * h
        var late = 0.45 * noise(i, 3), p = Stage.part(o, late, late + 0.55), r = Math.hypot(w, h) * 0.53 * Stage.spring(p) * grow
        if (p <= 0) return []
        var kind = (i * 2 + Math.floor(i / 5)) % 3, turn = (1 - p) * 1.6
        if (kind === 0) return round(x, y, r, 32)
        if (kind === 1) r *= 1.42; else r *= 2.05
        return round(x, y, function(a, k) { return r }, kind === 1 ? 4 : 3).map(function(q) {
            var dx = q.x - x, dy = q.y - y, c = Math.cos(turn + 0.785 * kind), s = Math.sin(turn + 0.785 * kind)
            return Qt.point(x + dx * c - dy * s, y + dx * s + dy * c)
        })
    }
    function paint(o) {
        var all = [[inks[0], []], [inks[1], []], [inks[2], []], [dark, []]]
        for (var i = 0; i < 15; ++i) { all[i % 3][1].push(piece(i, Math.min(1, o * 1.5), 1)); all[3][1].push(piece(i, Stage.part(o, 0.25, 1), 1)) }
        return all.map(function(coat) { return [coat[0], coat[1].filter(function(line) { return line.length })] })
    }
}
