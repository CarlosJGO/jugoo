import QtQuick
import stage 1.0

// Chameleon: the tongue sticks to the far side of the screen and pulls it off like a sheet.
Opening {
    id: root
    edge: "#8ee06a"
    starts: 0.2
    readonly property real high: height * 0.42
    function side(y, o) {
        var d = (y - high) / (height * 0.2), pulled = width * 0.2 * Math.sin(Math.PI * Math.min(1, o + 0.08)) * Math.exp(-d * d)
        return Stage.mix(width + 20, -30, o) - pulled
    }
    function hole(o, rim) {
        var line = [Qt.point(width + 20, -10)]
        for (var k = 0; k <= 30; ++k) { var y = -10 + (height + 20) * k / 30; line.push(Qt.point(side(y, o) - rim, y)) }
        line.push(Qt.point(width + 20, height + 10), line[0])
        return [line]
    }
    Rectangle {
        id: tip
        readonly property real size: root.height * 0.085
        readonly property real at: root.o > 0 ? root.side(root.high, root.o) : root.width * root.enter
        x: at - size; y: root.high - size / 2
        width: size; height: size; radius: size / 2; color: "#ff6f91"
    }
    Rectangle {
        readonly property real thick: root.height * 0.032
        x: -thick; y: root.high - thick / 2; height: thick; width: Math.max(0, tip.x + tip.size / 2 + thick); color: tip.color; radius: thick / 2
    }
}
