import QtQuick
import stage 1.0

// The bottle: it fills the screen up, all foam and bubbles. Leaving, it is drunk.
Opening {
    id: root
    edge: "#f3dcc0"
    rim: height * 0.035
    starts: 0.02
    function hole(o, rim) {
        var top = Stage.mix(height * 1.08, -height * 0.08, o), line = [Qt.point(-10, height + 20)]
        for (var k = 0; k <= 40; ++k)
            line.push(Qt.point(width * k / 40, top - rim * (1 + 0.5 * Math.abs(Math.sin(k * 1.9))) + height * 0.025 * Math.sin(k * 0.42 + o * 14)))
        line.push(Qt.point(width + 10, height + 20), line[0])
        var all = [line]
        for (var i = 0; i < 26; ++i) {      // those that get ahead of it
            var rise = (noise(i, 2) + 2.2 * o) % 1, size = height * (0.008 + 0.022 * noise(i, 5)) * (1 - rise)
            all.push(round(width * noise(i, 9) + 12 * Math.sin(rise * 9 + i), top - height * 0.3 * rise, size + rim * 0.12, 14))
        }
        return all
    }
}
