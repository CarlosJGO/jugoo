import QtQuick
import QtQuick.Controls
import theme 1.0

// Barra circular de descargas: UNA sola barra que avanza desde arriba en
// sentido horario. Cada vez que un proceso termina, la barra se corta en ese
// punto: lo de antes del corte cambia de color (cerrado) y la carga sigue
// desde el corte. Si ningún proceso sabe su progreso, el tramo pendiente late.
Item {
    id: root
    property real progress: 0          // 0–1, lo da el servicio
    property var cuts: []              // posiciones (0–1) de los cortes
    property bool waiting: false
    property bool still: false         // nadie la ve: sin latido
    property var percent: null
    property string tooltip: ""
    property real thickness: 5
    // Mientras se desvanece al terminar se queda como estaba (lleno).
    property bool active: true
    property bool _snap: true

    // Valor que se dibuja: persigue a `progress` con suavidad entre sondeos.
    property real shown: 0
    property real pulse: 0
    // 0→1 al aparecer un corte: el tramo recién cerrado pasa de color.
    property real cutBlend: 1
    property int _cutCount: 0
    property var _cuts: []
    property bool _known: false

    readonly property color activeColor: Theme.c("accent")
    readonly property color doneColor: Theme.c("success")
    readonly property color trackColor: Qt.alpha(Theme.c("text_muted"), 0.22)

    // Retroceso (ciclo nuevo): más corto y con ida y vuelta suave.
    property bool _rewinding: false
    function _sync() {
        _known = percent !== null && percent !== undefined
        var target = Math.max(0, Math.min(1, progress))
        _rewinding = target < shown - 0.001
        shown = target
    }
    onPercentChanged: if (active) _known = percent !== null && percent !== undefined
    onProgressChanged: if (active) _sync()
    onActiveChanged: {
        if (!active) return
        // Ciclo nuevo: arranca desde lo que diga el servicio, sin animar
        // hacia atrás desde el lleno anterior.
        _snap = true
        _cuts = cuts || []
        _cutCount = _cuts.length
        cutBlend = 1
        _sync()
        _snap = false
        ring.requestPaint()
    }
    Component.onCompleted: { _cuts = cuts || []; _cutCount = _cuts.length; _sync(); _snap = false }
    onCutsChanged: {
        if (!active) return
        var n = cuts ? cuts.length : 0
        if (n > _cutCount) { cutBlend = 0; cutAnim.restart() }
        else if (n < _cutCount) cutBlend = 1
        _cutCount = n
        _cuts = cuts || []
        ring.requestPaint()
    }
    onShownChanged: ring.requestPaint()
    onCutBlendChanged: ring.requestPaint()
    onPulseChanged: if (waiting) ring.requestPaint()
    onActiveColorChanged: ring.requestPaint()
    onDoneColorChanged: ring.requestPaint()

    Behavior on shown {
        // Algo más que el intervalo de sondeo (1 s): la barra no se para entre
        // dos lecturas. Al reiniciar (vuelta a 0) no se anima hacia atrás.
        enabled: !root._snap
        NumberAnimation {
            duration: !Theme.animations ? 0 : root._rewinding ? 850 : 1100
            easing.type: root._rewinding ? Easing.InOutCubic : Easing.OutSine
        }
    }
    NumberAnimation {
        id: cutAnim
        target: root; property: "cutBlend"
        from: 0; to: 1; duration: Theme.duration(450); easing.type: Easing.OutCubic
    }
    SequentialAnimation on pulse {
        running: root.visible && root.waiting && !root.still
        loops: Animation.Infinite
        NumberAnimation { from: 0; to: 1; duration: 700; easing.type: Easing.InOutSine }
        NumberAnimation { from: 1; to: 0; duration: 700; easing.type: Easing.InOutSine }
    }

    function mix(a, b, t) {
        return Qt.rgba(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t,
                       a.b + (b.b - a.b) * t, a.a + (b.a - a.a) * t)
    }

    Canvas {
        id: ring
        objectName: "download-ring-canvas"
        anchors.fill: parent
        antialiasing: true
        renderStrategy: Canvas.Cooperative
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            var size = Math.min(width, height)
            var r = size / 2 - root.thickness / 2 - 1
            var cx = width / 2, cy = height / 2
            var full = Math.PI * 2
            var top = -Math.PI / 2
            var gap = 0.09                       // hueco del corte (radianes)
            var value = Math.max(0, Math.min(1, root.shown))
            var cuts = root._cuts
            ctx.lineWidth = root.thickness
            ctx.lineCap = "butt"

            function arc(from, to, color) {
                if (to - from <= 0.0005) return
                ctx.strokeStyle = color
                ctx.beginPath()
                ctx.arc(cx, cy, r, top + from * full, top + to * full)
                ctx.stroke()
            }
            var g = gap / full / 2               // medio hueco en fracción

            // Pista de fondo (lo que falta).
            arc(0, 1, root.trackColor)

            // Tramos cerrados: de corte en corte, con un hueco en cada corte.
            var prev = 0
            for (var i = 0; i < cuts.length; ++i) {
                var c = Math.min(cuts[i], value)
                var color = root.doneColor
                if (i === cuts.length - 1 && root.cutBlend < 1)
                    color = root.mix(root.activeColor, root.doneColor, root.cutBlend)
                arc(prev + (i > 0 ? g : 0), c - g, color)
                prev = c
            }
            var last = cuts.length ? Math.min(cuts[cuts.length - 1], value) : 0
            var startActive = last + (cuts.length ? g : 0)

            // Tramo que sigue cargando, desde el último corte.
            arc(startActive, value, root.activeColor)

            // Sin progreso conocido: late lo que queda.
            if (root.waiting)
                arc(Math.max(startActive, value), 1, Qt.alpha(root.activeColor, 0.15 + 0.4 * root.pulse))
        }
    }

    Text {
        objectName: "download-ring-percent"
        anchors.centerIn: parent
        // El número sigue a la barra animada, no salta entre sondeos.
        readonly property int value: Math.floor(root.shown * 100 + 0.0001)
        text: root._known ? value + "%" : "…"
        color: Theme.c("text")
        font.pixelSize: value >= 100 ? 10 : 11
        font.bold: true
    }

    HoverHandler { id: hover }
    ToolTip.visible: hover.hovered && root.tooltip !== ""
    ToolTip.text: root.tooltip
}
