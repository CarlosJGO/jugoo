import QtQuick
import theme 1.0

Canvas {
    id: root
    property var payload: ({bars: [], peaks: [], colors: []})
    property string style: "cava"
    property bool motion: Theme.animations
    property var fromBars: []
    property var targetBars: []
    property real progress: 1
    property bool empty: false
    readonly property var displayBars: {
        var values = []
        for (var i = 0; i < targetBars.length; ++i)
            values.push((fromBars[i] || 0) + (targetBars[i] - (fromBars[i] || 0)) * progress)
        return values
    }
    opacity: 1
    onPayloadChanged: if (visible) feed()
    function feed() {
        // Out of sight, or with nothing to draw (levels for the cat), it does not
        // make the bar paint itself again.
        var blank = !payload.visible
        if (blank && empty) return
        empty = blank
        var previous = displayBars.slice()
        interpolation.stop()
        fromBars = previous
        targetBars = payload.bars || []
        if (motion && visible && payload.visible && previous.length === targetBars.length) {
            progress = 0
            interpolation.start()
        } else progress = 1
        requestPaint()
    }
    NumberAnimation { id: interpolation; target: root; property: "progress"; to: 1; duration: 70; easing.type: Easing.OutQuad }
    onProgressChanged: requestPaint()
    onMotionChanged: if (!motion) { interpolation.stop(); progress = 1; requestPaint() }
    onStyleChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onVisibleChanged: if (visible) { empty = false; feed() }
    Connections { target: Theme; function onColorsChanged() { root.requestPaint() } }
    onPaint: {
        var c = getContext("2d"); c.reset()
        var bars = displayBars
        if (!payload.visible || !bars.length) return
        if (style === "waveform") {
            var top = [], bottom = []
            for (var i = 0; i < bars.length; ++i) {
                var local = bars[i] * 0.52 + bars[Math.max(0, i-1)] * 0.24 + bars[Math.min(bars.length-1, i+1)] * 0.24
                var amplitude = Math.pow(local / (0.24 + local), 1.35) * height * 0.44
                var x = width * i / Math.max(1, bars.length-1)
                top.push([x, height/2 - amplitude]); bottom.push([x, height/2 + amplitude])
            }
            c.beginPath(); c.moveTo(top[0][0], top[0][1])
            for (var k = 1; k < top.length; ++k) c.lineTo(top[k][0], top[k][1])
            for (var l = bottom.length-1; l >= 0; --l) c.lineTo(bottom[l][0], bottom[l][1])
            c.closePath()
            var gradient = c.createLinearGradient(0, 0, 0, height)
            gradient.addColorStop(0, Qt.alpha(Theme.c("accent"), 0.78))
            gradient.addColorStop(0.5, Qt.alpha(Theme.c("primary"), 0.54))
            gradient.addColorStop(1, Qt.alpha(Theme.c("secondary"), 0.16))
            c.fillStyle = gradient; c.fill()
            c.strokeStyle = Qt.alpha(Theme.c("accent"), 0.9); c.lineWidth = 1.5; c.stroke()
        } else {
            var slot = width / bars.length
            for (var j = 0; j < bars.length; ++j) {
                var level = Math.max(0, Math.min(1, bars[j]))
                var rgba = (payload.colors || [])[j]
                var alpha = rgba ? rgba[3] : 0.4
                c.fillStyle = rgba ? Qt.rgba(rgba[0], rgba[1], rgba[2], alpha) : Theme.c("accent")
                // Same visible floor and body scale as the original GTK painter.
                var h = Math.max(3, (0.08 + 0.92 * level) * height)
                if (level > 0.001) c.fillRect(j * slot + 1, height - h, Math.max(1, slot - 2), h)
                var peak = (payload.peaks || [])[j] || 0
                if (peak > 0.04) {
                    c.fillStyle = rgba ? Qt.rgba(rgba[0], rgba[1], rgba[2], Math.min(0.55, alpha + 0.18)) : Theme.c("accent")
                    c.fillRect(j * slot + 1, height - Math.max(2, (0.08 + 0.92 * Math.min(1, peak)) * height), Math.max(1, slot - 2), 2)
                }
            }
        }
    }
}
