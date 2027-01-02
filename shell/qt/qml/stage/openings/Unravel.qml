import QtQuick
import stage 1.0

// The two little octopuses: the screen was knitted. They pull the thread and it comes
// undone row by row, one each; leaving, they knit it back.
Opening {
    id: root
    starts: 0.02
    coats: 3
    rim: height * 0.007
    readonly property int rows: 12
    readonly property var wools: ["#6fa8ff", "#ff8fc0"]
    function done(i, o) { return Stage.part(o, 0.055 * i, 0.055 * i + 0.39) }
    function row(i, o, rim) {
        var p = done(i, o), h = height / rows, n = 36, one = [], other = []
        if (p <= 0) return null
        for (var k = 0; k <= n; ++k) {
            var s = (width + 40) * p * k / n - 20, x = i % 2 ? width - s : s, stitch = h * 0.16 * Math.abs(Math.sin(s / h * 3.2))
            one.push(Qt.point(x, i * h - stitch - rim)); other.unshift(Qt.point(x, (i + 1) * h + stitch + rim))
        }
        var line = one.concat(other, [one[0]])
        return i % 2 ? line.reverse() : line        // all the same way around, or they cancel out where they meet
    }
    function paint(o) {
        var all = [[wools[0], []], [wools[1], []], [dark, []]]
        for (var i = 0; i < rows; ++i) { var wool = row(i, o, rim); if (wool) { all[i % 2][1].push(wool); all[2][1].push(row(i, o, 0)) } }
        return all
    }
    Repeater {      // the thread of each row, still hanging from its last stitch
        model: root.rows
        Rectangle {
            required property int index
            readonly property real p: root.done(index, root.o)
            readonly property real tall: root.height / root.rows
            visible: p > 0 && p < 1
            width: tall * 0.9; height: width; radius: width / 2; color: "transparent"
            border { width: root.height * 0.008; color: root.wools[index % 2] }
            x: (index % 2 ? root.width * (1 - p) : root.width * p) - width / 2; y: (index + 0.05) * tall
        }
    }
}
