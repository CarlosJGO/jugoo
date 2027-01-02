import QtQuick
import stage 1.0

// Made of squares: the screen goes out square by square, without a single curve.
Opening {
    id: root
    starts: 0
    rim: height * 0.007
    readonly property int across: 16
    readonly property int down: 9
    function hole(o, rim) {
        var all = [], w = width / across, h = height / down
        for (var i = 0; i < across * down; ++i) {
            var cx = i % across, cy = Math.floor(i / across), away = Math.hypot((cx + 0.5) / across - 0.5, (cy + 0.5) / down - 0.5) / 0.71
            var late = 0.5 * away + 0.3 * noise(i, 2), p = Math.ceil(Stage.part(o, late, late + 0.2) * 3) / 3      // in jumps
            if (p > 0) all.push(box((cx + 0.5 - p / 2) * w - rim - 0.5, (cy + 0.5 - p / 2) * h - rim - 0.5, p * w + 2 * rim + 1, p * h + 2 * rim + 1))
        }
        return all
    }
}
