import QtQuick
import QtQuick.Shapes
import stage 1.0

// Power: a spark from the button switches the window on like an old screen: a
// point, a line, the picture. Backwards it is switched off.
Act {
    id: act
    readonly property real wide: Stage.soft(Stage.part(t, 0, 0.32))
    readonly property real tall: Stage.quick(Stage.part(t, 0.28, 1))
    readonly property real mx: px + pw / 2
    readonly property real my: py + ph / 2
    growX: wide; growY: Math.max(0.006, tall)
    originX: pw / 2; originY: ph / 2

    Shape {
        id: spark
        readonly property var jags: [0, 0.9, -0.7, 0.5, -1, 0.8, -0.4, 0.7, 0]
        readonly property var points: {
            var all = [], n = jags.length - 1, end = act.cue * n
            for (var i = 0; i <= n && i < end + 1; ++i) {
                var k = Math.min(i, end) / n
                all.push(Qt.point(Stage.mix(act.ix, act.mx, k) + jags[i] * 20, Stage.mix(act.iy + act.ih / 2, act.my, k) + jags[(i * 3) % n] * 8))
            }
            return all.length > 1 ? all : [Qt.point(act.ix, act.iy), Qt.point(act.ix, act.iy)]
        }
        preferredRendererType: Shape.CurveRenderer
        visible: act.cue > 0.02 && opacity > 0
        opacity: 1 - Stage.part(act.t, 0.02, 0.3)
        ShapePath { strokeColor: Qt.alpha(act.ink, 0.45); strokeWidth: 8; fillColor: "transparent"; joinStyle: ShapePath.RoundJoin; capStyle: ShapePath.RoundCap; PathPolyline { path: spark.points } }
        ShapePath { strokeColor: "white"; strokeWidth: 2.2; fillColor: "transparent"; joinStyle: ShapePath.RoundJoin; PathPolyline { path: spark.points } }
    }
    Rectangle {     // the tube's own light
        readonly property real glow: 1 - Stage.part(act.t, 0.3, 0.85)
        width: act.pw * act.wide; height: Math.max(4, act.ph * act.tall)
        x: act.mx - width / 2; y: act.my - height / 2
        radius: Math.min(16, height / 2)
        color: Qt.tint("white", Qt.alpha(act.ink, 0.25)); opacity: act.t > 0 ? glow : 0
    }
}
