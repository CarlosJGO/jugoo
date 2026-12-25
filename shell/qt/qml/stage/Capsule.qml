import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// A minimized window lives in a toy capsule, those of the vending machines with
// a coin slot: two halves squeeze it into a ball, the ball flies, and where it
// lands it splits open. `from` and `to` are the places of the window; without
// one of them, that end is the bar (`berth`).
Solo {
    id: root
    property var from: null         // {x, y, width, height}
    property var to: null
    property point berth
    property var start: null        // {x, y}: it was already in the air, there
    property color ink: "#F5C76B"
    property string icon: ""
    property int wait: 0            // for its turn, when there are several
    property real held: 1           // how open it was, if it turns back halfway
    signal landed()                 // the ball is splitting open over its window

    readonly property int squeeze: from ? 40 + 100 * held : 0
    readonly property int flight: 180
    readonly property int split: to ? 190 : 0
    ms: wait + squeeze + flight + split
    readonly property real now: busy ? t * ms - wait : 0
    readonly property real f: Stage.part(now, squeeze, squeeze + flight)
    readonly property real o: to ? Stage.part(now, squeeze + flight, squeeze + flight + split) : 0
    readonly property bool shut: now >= squeeze && o === 0
    readonly property real gape: o > 0 ? Stage.soft(o) : from ? held * (1 - Math.pow(Stage.part(now, 0, squeeze), 1.6)) : 0
    readonly property var box: o > 0 ? to : from || to || {x: 0, y: 0, width: 1, height: 1}
    onOChanged: if (o > 0 && !open) { open = true; landed() }
    property bool open: false
    onArrived: if (to && !open) { open = true; landed() }

    function middle(r) { return Qt.point(r.x + r.width / 2, r.y + r.height / 2) }
    readonly property point a: from ? middle(from) : start ? Qt.point(start.x, start.y) : berth
    readonly property point b: to ? middle(to) : berth
    // Thrown up to the bar it slows down; dropped from it, it speeds up; from one
    // place to another it jumps.
    readonly property real rise: from && to ? f : from ? 1 - (1 - f) * (1 - f) : f * f
    readonly property real ball: Math.max(72, Math.min(150, height * 0.15))
    readonly property real size: from && to ? ball : Stage.mix(ball, 24, from ? f * f : (1 - f) * (1 - f))
    readonly property real cx: Stage.mix(a.x, b.x, f)
    readonly property real cy: Stage.mix(a.y, b.y, rise) - (from && to ? height * 0.6 * f * (1 - f) : 0)
    // Where it is, for the one that turns it back.
    function pose() {
        return {x: cx, y: cy, gape: gape, box: gape > 0.02 ? box : null}
    }

    readonly property real wide: Stage.mix(size, box.width * 1.02, gape)
    readonly property real apart: box.height / 2 * gape            // of each half to the middle
    readonly property real dome: Stage.mix(size / 2, Math.min(box.height * 0.3, box.width * 0.3), gape)
    readonly property real fading: 1 - Stage.part(o, 0.45, 1)

    component Half: Shape {
        property bool upper: true
        property color paint
        width: root.wide; height: root.dome
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: Math.max(1, root.size * 0.025); strokeColor: Qt.darker(root.ink, 1.5); fillColor: paint
            startX: 0; startY: upper ? root.dome : 0
            PathArc {
                x: root.wide; y: upper ? root.dome : 0
                radiusX: root.wide / 2; radiusY: root.dome
                direction: upper ? PathArc.Clockwise : PathArc.Counterclockwise
            }
            PathLine { x: 0; y: upper ? root.dome : 0 }
        }
    }
    Item {
        visible: root.busy && (root.now >= 0 || !!root.from)
        x: root.cx; y: root.cy
        rotation: root.shut ? (root.b.x < root.a.x ? -360 : 360) * root.f : 0
        Rectangle {     // what is left of the window between the halves
            readonly property real inside: root.shut ? root.size * 0.9 : Math.max(root.size * 0.9 * (1 - root.gape), 2 * root.apart)
            width: root.shut ? inside : Stage.mix(root.size * 0.9, root.box.width, root.gape); height: inside
            x: -width / 2; y: -height / 2
            radius: Stage.mix(root.size * 0.45, 10, root.gape)
            color: Theme.c("surface")
            opacity: root.o > 0 ? 1 - Stage.part(root.o, 0, 0.7) : 0.96
        }
        Half {
            paint: Qt.alpha(Qt.lighter(root.ink, 1.35), 0.42)
            x: -root.wide / 2; y: -root.apart - root.dome
            opacity: root.fading
            rotation: -14 * root.o * root.o
        }
        Half {
            upper: false
            paint: root.ink
            x: -root.wide / 2; y: root.apart
            opacity: root.fading
            rotation: 9 * root.o * root.o
        }
        Image {
            readonly property real side: Stage.mix(root.size * 0.54, Math.min(110, root.box.height * 0.4), root.gape)
            width: side; height: side; x: -side / 2; y: -side / 2
            sourceSize: Qt.size(128, 128)
            source: root.icon
            opacity: root.o > 0 ? 1 - Stage.part(root.o, 0.1, 0.8) : 1
        }
        Rectangle {     // the light on the plastic
            visible: root.gape < 0.3
            width: root.size * 0.3; height: root.size * 0.1; radius: height / 2
            x: -root.size * 0.32; y: -root.size * 0.36
            rotation: -32; color: "white"; opacity: 0.6 * (1 - root.gape / 0.3)
        }
    }
}
