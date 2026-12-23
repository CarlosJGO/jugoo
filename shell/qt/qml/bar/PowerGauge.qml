import QtQuick
import theme 1.0

// The power symbol, whose ring is the battery level.
Canvas {
    id: root
    property real level: 1
    property color ink: Theme.c("text")
    property color stem: Theme.c("error")
    property real factor: 1
    // Drawn at its real size and scaled back, so a bigger widget stays sharp.
    property real side: 28
    width: side * factor; height: width
    scale: 1 / factor
    onLevelChanged: requestPaint()
    onInkChanged: requestPaint()
    onStemChanged: requestPaint()
    onWidthChanged: requestPaint()
    onPaint: {
        var c = getContext("2d")
        c.reset()
        c.scale(factor, factor)
        var middle = side / 2, radius = side * 0.375, gap = 0.6
        var from = -Math.PI / 2 + gap, sweep = 2 * Math.PI - 2 * gap
        c.lineCap = "round"; c.lineWidth = side * 0.1
        c.strokeStyle = Qt.alpha(ink, 0.2)
        c.beginPath(); c.arc(middle, middle + 1, radius, from, from + sweep); c.stroke()
        if (level > 0) {
            c.strokeStyle = ink
            c.beginPath(); c.arc(middle, middle + 1, radius, from, from + sweep * Math.min(1, level)); c.stroke()
        }
        c.strokeStyle = stem
        c.beginPath(); c.moveTo(middle, side * 0.1); c.lineTo(middle, side * 0.46); c.stroke()
    }
}
