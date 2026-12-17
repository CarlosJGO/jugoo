import QtQuick
import QtQuick.Controls
import theme 1.0

// Dona de carga: cada proceso (descarga, actualización…) ocupa una parte igual
// del anillo con su color y la rellena según su progreso. Un proceso sin
// progreso conocido late en su parte. El centro muestra el total.
Item {
    id: root
    // [{label, progress (0–1, -1 = desconocido), color (índice), done}]
    property var segments: []
    property var percent: null
    property string tooltip: ""
    property real thickness: 5
    property real pulse: 0

    readonly property var palette: [Theme.c("accent"), Theme.c("info"), Theme.c("success"),
                                    Theme.c("warning"), Theme.c("secondary"), Theme.c("error")]
    readonly property bool hasUnknown: {
        for (var i = 0; i < segments.length; ++i)
            if (segments[i].progress < 0 && !segments[i].done) return true
        return false
    }

    function colorFor(index) { return palette[index % palette.length] }

    onSegmentsChanged: ring.requestPaint()
    onPulseChanged: if (hasUnknown) ring.requestPaint()
    onPaletteChanged: ring.requestPaint()

    SequentialAnimation on pulse {
        running: root.visible && root.hasUnknown
        loops: Animation.Infinite
        NumberAnimation { from: 0; to: 1; duration: 700; easing.type: Easing.InOutSine }
        NumberAnimation { from: 1; to: 0; duration: 700; easing.type: Easing.InOutSine }
    }

    Canvas {
        id: ring
        objectName: "download-ring-canvas"
        anchors.fill: parent
        antialiasing: true
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            var size = Math.min(width, height)
            var r = size / 2 - root.thickness / 2 - 1
            var cx = width / 2, cy = height / 2
            ctx.lineWidth = root.thickness
            ctx.lineCap = "butt"
            var n = Math.max(1, root.segments.length)
            var full = Math.PI * 2
            // Separación entre partes solo si hay más de una.
            var gap = n > 1 ? 0.08 : 0
            var start = -Math.PI / 2
            if (root.segments.length === 0) {
                ctx.strokeStyle = Qt.alpha(Theme.c("text_muted"), 0.25)
                ctx.beginPath(); ctx.arc(cx, cy, r, 0, full); ctx.stroke()
                return
            }
            for (var i = 0; i < root.segments.length; ++i) {
                var seg = root.segments[i]
                var a0 = start + i * full / n + gap / 2
                var span = full / n - gap
                var color = root.colorFor(seg.color)
                ctx.strokeStyle = Qt.alpha(color, 0.22)
                ctx.beginPath(); ctx.arc(cx, cy, r, a0, a0 + span); ctx.stroke()
                if (seg.progress < 0 && !seg.done) {
                    ctx.strokeStyle = Qt.alpha(color, 0.35 + 0.5 * root.pulse)
                    ctx.beginPath(); ctx.arc(cx, cy, r, a0, a0 + span); ctx.stroke()
                } else {
                    var p = seg.done ? 1 : Math.max(0, Math.min(1, seg.progress))
                    if (p > 0) {
                        ctx.strokeStyle = color
                        ctx.beginPath(); ctx.arc(cx, cy, r, a0, a0 + span * p); ctx.stroke()
                    }
                }
            }
        }
    }

    Text {
        objectName: "download-ring-percent"
        anchors.centerIn: parent
        text: root.percent === null || root.percent === undefined ? "…" : root.percent + "%"
        color: Theme.c("text")
        font.pixelSize: root.percent === 100 ? 10 : 11
        font.bold: true
    }

    HoverHandler { id: hover }
    ToolTip.visible: hover.hovered && root.tooltip !== ""
    ToolTip.text: root.tooltip
}
