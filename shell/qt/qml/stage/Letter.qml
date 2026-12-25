import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// A notification arrives as a letter: the envelope opens and the card comes out
// of it. When it goes, it is folded into a paper plane that flies to the bar.
// In fullscreen it is only a whisper: three dots that open into the text.
Solo {
    id: root
    property bool whisper: false
    property bool urgent: false
    ms: whisper ? 300 : 420
    msOut: whisper ? 300 : 460
    readonly property color ink: urgent ? Theme.c("error") : Theme.c("accent")
    readonly property real mx: width / 2
    readonly property real my: height / 2
    readonly property real grown: whisper ? Stage.soft(Stage.part(t, 0.35, 1))
                                : leaving ? 1 - 0.86 * Stage.wave(Stage.part(u, 0, 0.32))
                                : 0.16 + 0.84 * Stage.quick(Stage.part(t, 0.38, 1))
    readonly property real shown: whisper ? Stage.part(t, 0.4, 0.75)
                                : leaving ? 1 - Stage.part(u, 0.24, 0.34) : t > 0.38 ? 1 : 0
    transformOrigin: Item.Center
    Scale {
        id: size
        origin.x: root.mx; origin.y: root.my
        xScale: root.grown
        // Folded in half first.
        yScale: root.whisper ? 1 : root.leaving ? root.grown * (1 - 0.5 * Stage.part(root.u, 0, 0.2)) : root.grown
    }
    Binding { target: root.card; property: "opacity"; value: root.shown; when: root.busy; restoreMode: Binding.RestoreBindingOrValue }
    onBusyChanged: if (card) card.transform = busy ? [size] : []

    Item {          // the envelope
        id: envelope
        readonly property real pop: Stage.spring(Stage.part(root.t, 0, 0.24))
        readonly property real open: Stage.part(root.t, 0.22, 0.42)
        readonly property real off: Stage.part(root.t, 0.5, 0.82)
        visible: root.busy && !root.whisper && !root.leaving
        z: root.t > 0.42 ? -1 : 1
        x: root.mx - 48; y: root.my - 31 + 46 * off * off; width: 96; height: 62
        scale: pop; rotation: 9 * Math.sin(root.t * 30) * (1 - Stage.part(root.t, 0, 0.3)); opacity: 1 - off
        Rectangle { anchors.fill: parent; radius: 6; color: Qt.alpha(Theme.c("surface_alt"), 1); border.width: 2; border.color: root.ink }
        Shape {
            ShapePath { strokeColor: root.ink; strokeWidth: 2; fillColor: "transparent"; PathPolyline { path: [Qt.point(3, 59), Qt.point(38, 30), Qt.point(58, 30), Qt.point(93, 59)] } }
        }
        Shape {     // the flap
            transform: Scale { yScale: 1 - 2 * envelope.open }
            ShapePath { strokeColor: root.ink; strokeWidth: 2; fillColor: Qt.alpha(Theme.c("surface"), 1); joinStyle: ShapePath.RoundJoin; PathPolyline { path: [Qt.point(2, 1), Qt.point(48, 38), Qt.point(94, 1), Qt.point(2, 1)] } }
        }
        Rectangle { // the seal
            x: 39; y: 27; width: 18; height: 18; radius: 9; color: root.ink; scale: 1 - envelope.open
            Text { anchors.centerIn: parent; text: root.urgent ? "!" : "J"; color: Theme.c("background"); font.pixelSize: 12; font.weight: Font.Black }
        }
    }
    Shape {         // the plane
        id: plane
        readonly property real k: Stage.part(root.u, 0.3, 1)
        // A dip to gain speed, and up.
        function way(k) { return Qt.point(root.mx - 92 * Math.sin(Math.PI * Math.min(1, k * 1.25)) * (1 - k) + 14 * k, root.my + 24 * Math.sin(Math.PI * Math.min(1, k * 1.9)) - (root.my + 60) * k * k) }
        readonly property point at: way(k)
        readonly property point next: way(k + 0.02)
        visible: root.busy && !root.whisper && root.leaving && root.u > 0.26
        x: at.x; y: at.y
        rotation: Math.atan2(next.y - at.y, next.x - at.x) * 180 / Math.PI
        scale: 1.15 - 0.45 * k
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeWidth: -1; fillColor: Theme.c("text"); PathPolyline { path: [Qt.point(26, 0), Qt.point(-22, -17), Qt.point(-12, 0), Qt.point(26, 0)] } }
        ShapePath { strokeWidth: -1; fillColor: root.ink; PathPolyline { path: [Qt.point(26, 0), Qt.point(-12, 0), Qt.point(-22, 17), Qt.point(26, 0)] } }
    }
    Repeater {      // and its trail
        model: 7
        Rectangle {
            required property int index
            readonly property real k: plane.k - 0.07 * (index + 1)
            visible: plane.visible && k > 0
            x: plane.way(k).x - 2; y: plane.way(k).y - 2; width: 4; height: 4; radius: 2
            color: root.ink; opacity: 0.8 - index * 0.1
        }
    }
    Rectangle {     // the whisper
        visible: root.busy && root.whisper
        readonly property real wide: Math.min(1, root.t / 0.2)
        width: 58 * wide + (root.width - 58) * root.grown; height: root.height; radius: height / 2
        x: root.mx - width / 2; color: Theme.c("surface"); border.width: 1; border.color: root.ink
        opacity: 1 - root.shown; scale: wide
        Row {
            anchors.centerIn: parent; spacing: 6
            Repeater {
                model: 3
                Rectangle {
                    required property int index
                    width: 7; height: 7; radius: 3.5; color: root.ink
                    y: -5 * Math.max(0, Math.sin(root.t * 16 - index * 0.9))
                }
            }
        }
    }
}
