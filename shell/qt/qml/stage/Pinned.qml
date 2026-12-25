import QtQuick
import QtQuick.Shapes
import stage 1.0

// A loose note: it is nailed with its pin and swings from it. Closed, the pin
// jumps off and the paper falls; if there was nothing on it, it is crumpled up
// and thrown away.
Solo {
    id: root
    property bool blank: false
    property color paper: "#fffdf7"
    property color pin: "#df6969"
    readonly property real mx: width / 2
    readonly property real my: height / 2
    readonly property bool balled: leaving && blank
    ms: 460; msOut: blank ? 480 : 380

    readonly property real swing: Stage.part(t, 0.2, 1)
    readonly property real calm: (1 - swing) * (1 - swing)
    readonly property real fall: leaving && !blank ? Stage.part(u, 0.16, 1) : 0
    readonly property real press: balled ? Stage.part(u, 0, 0.42) : 0
    readonly property real toss: balled ? Stage.part(u, 0.42, 1) : 0
    readonly property real size: balled ? 1 - 0.8 * Stage.wave(press) : leaving ? 1 - 0.62 * Stage.soft(fall)
                                // Smaller while it swings: the window ends where the paper does.
                                : (0.75 + 0.25 * Stage.soft(Stage.part(t, 0, 0.2))) * (1 - 0.13 * calm)
    readonly property real shown: balled ? 1 - Stage.part(press, 0.8, 1) : leaving ? 1 - Stage.part(fall, 0.62, 1) : Stage.part(t, 0, 0.12)

    readonly property list<QtObject> moves: [
        Scale { origin.x: root.mx; origin.y: root.leaving ? root.my : 16; xScale: root.size; yScale: root.size },
        Rotation {  // the paper leaves the wall and comes back
            origin.x: root.mx; origin.y: 16; axis { x: 1; y: 0; z: 0 }
            angle: root.leaving ? 0 : 46 * Math.cos(root.swing * 13) * root.calm
        },
        Rotation {
            origin.x: root.mx; origin.y: root.leaving ? root.my : 16
            angle: root.balled ? 9 * Math.sin(root.press * 24) : root.leaving ? 15 * Math.sin(root.fall * 7) : 5 * Math.sin(root.swing * 12) * root.calm
        },
        Translate { x: 30 * Math.sin(root.fall * 6); y: root.height * 0.55 * root.fall * root.fall }
    ]
    onBusyChanged: if (card) card.transform = busy ? moves : []
    Binding { target: root.card; property: "opacity"; value: root.shown; when: root.busy; restoreMode: Binding.RestoreBindingOrValue }

    Item {          // the pin
        readonly property real off: root.leaving ? Stage.soft(Stage.part(root.u, 0, 0.3)) : 1 - Stage.part(root.t, 0, 0.2)
        visible: root.busy; opacity: root.leaving ? 1 - off : 1
        x: root.mx + (root.leaving ? 34 * off : 0); y: 16 - (root.leaving ? 16 : 30) * off
        scale: 1 + 1.6 * off
        Rectangle { x: -6.5; y: -6; width: 13; height: 13; radius: 7; color: root.pin }
        Rectangle { x: -3.5; y: -4; width: 4; height: 3; radius: 2; color: "white"; opacity: 0.55 }
        Rectangle { // the knock
            readonly property real k: Stage.part(root.t, 0.2, 0.42)
            visible: !root.leaving && k > 0 && k < 1
            width: 14 + 44 * k; height: width; radius: width / 2; x: -width / 2; y: x
            color: "transparent"; border.width: 2; border.color: root.pin; opacity: 1 - k
        }
    }
    Item {          // the ball of paper
        visible: root.balled && root.press > 0.55
        opacity: Stage.part(root.press, 0.55, 0.85)
        x: root.mx + root.width * 0.34 * root.toss
        y: root.my - 230 * root.toss * (1 - root.toss) + (root.my + 60) * root.toss * root.toss
        rotation: 420 * root.toss; scale: 1.25 - 0.45 * root.toss
        Shape {
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: Qt.darker(root.paper, 1.35); strokeWidth: 1.5; fillColor: root.paper; joinStyle: ShapePath.RoundJoin
                PathPolyline { path: [Qt.point(-30, -8), Qt.point(-18, -27), Qt.point(3, -31), Qt.point(22, -24), Qt.point(31, -4), Qt.point(25, 17), Qt.point(8, 30), Qt.point(-14, 27), Qt.point(-29, 13), Qt.point(-30, -8)] }
            }
            ShapePath { strokeWidth: -1; fillColor: Qt.darker(root.paper, 1.13); PathPolyline { path: [Qt.point(31, -4), Qt.point(25, 17), Qt.point(8, 30), Qt.point(-14, 27), Qt.point(4, 8), Qt.point(31, -4)] } }
            ShapePath {
                strokeColor: Qt.darker(root.paper, 1.35); strokeWidth: 1.2; fillColor: "transparent"
                PathMultiline { paths: [[Qt.point(-18, -27), Qt.point(-6, -6), Qt.point(22, -24)], [Qt.point(-30, -8), Qt.point(-6, -6), Qt.point(4, 8), Qt.point(31, -4)], [Qt.point(4, 8), Qt.point(-14, 27)], [Qt.point(-6, -6), Qt.point(-16, 10), Qt.point(-29, 13)]] }
            }
        }
    }
}
