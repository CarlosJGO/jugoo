import QtQuick
import stage 1.0

// Cyborg: the picture breaks into lines that lose their place, until there is no signal.
Opening {
    id: root
    starts: 0.02
    coats: 3
    function bands(o, shift) {
        var all = [], n = 20, h = height / n, step = Math.floor(o * 9)
        for (var i = 0; i < n; ++i) {
            var late = 0.5 * noise(i, 7), p = Stage.part(o, late, late + 0.5)
            if (p <= 0) continue
            var half = width * p * (1.02 + 0.1 * noise(i, step)), x = width * Stage.mix(noise(i, 1), 0.5, p) + width * 0.05 * (noise(i, step + 20) - 0.5) * (1 - p)
            all.push(box(x - half + shift, i * h - 0.5, 2 * half, h + 1))
        }
        return all
    }
    function paint(o) { var s = width * 0.014 * (1 - o * 0.5); return [["#25e6ff", bands(o, -s)], ["#ff3d5a", bands(o, s)], [dark, bands(o, 0)]] }
}
