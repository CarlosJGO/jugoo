import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// A monitor that has been switched off: a plug comes out of its socket, and the
// question is what is between them. Switched on again they meet, with its spark;
// if it stays off, both cables drop.
Solo {
    id: root
    property bool dropped: false    // on the way out: it stays unplugged
    readonly property bool falls: leaving && dropped
    readonly property color ink: leaving && !dropped && t < 0.4 ? Theme.c("success") : Theme.c("accent")
    readonly property real mx: width / 2
    readonly property real my: height / 2
    ms: 520; msOut: 420

    readonly property real half: falls ? width / 2 - 62 : (width / 2 + 64) * Stage.wave(Stage.part(t, 0.34, 1))
    readonly property real tug: falls ? 0 : 5 * Math.sin(t * 95) * Stage.part(t, 0.12, 0.2) * (1 - Stage.part(t, 0.3, 0.36))
    readonly property real seen: falls ? Stage.part(u, 0, 0.12) : Stage.part(t, 0, 0.1)
    readonly property real size: falls ? 1 : 0.6 + 0.4 * Stage.spring(Stage.part(t, 0, 0.16))
    readonly property real drop: falls ? Stage.part(u, 0.14, 1) : 0
    mask: Component {
        Item {
            Rectangle {
                readonly property real tall: root.falls ? parent.height * (1 - Stage.wave(Stage.part(root.u, 0, 0.55))) : parent.height
                width: root.falls ? parent.width : Math.min(parent.width, 2 * root.half); height: tall
                x: (parent.width - width) / 2; y: (parent.height - tall) / 2
            }
        }
    }
    component Cable: Shape {
        property real length: 0
        property real sag: 0
        ShapePath {
            strokeColor: Qt.darker(root.ink, 1.5); strokeWidth: 7; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathCubic { x: length; y: 0; control1X: length * 0.35; control1Y: sag; control2X: length * 0.65; control2Y: -sag }
        }
    }
    Item {          // the plug
        visible: root.busy; opacity: root.seen; scale: root.size
        x: root.mx - root.half - root.tug; y: root.my + 190 * root.drop * root.drop
        rotation: -65 * root.drop
        transformOrigin: Item.TopLeft
        Cable { x: -48; length: -root.width / 2; sag: 26 * (1 - Stage.part(root.t, 0.3, 0.7)) }
        Rectangle { x: -2; y: -13; width: 17; height: 6; radius: 1; color: "#c9ccdb" }
        Rectangle { x: -2; y: 7; width: 17; height: 6; radius: 1; color: "#c9ccdb" }
        Rectangle { x: -48; y: -13; width: 22; height: 26; radius: 6; color: Qt.darker(root.ink, 1.25) }
        Rectangle { x: -34; y: -22; width: 34; height: 44; radius: 9; color: root.ink }
        Rectangle { x: -28; y: -16; width: 4; height: 32; radius: 2; color: Qt.alpha("white", 0.35) }
    }
    Item {          // the socket, that hides the prongs
        visible: root.busy; opacity: root.seen; scale: root.size
        x: root.mx + root.half + root.tug; y: root.my + 190 * root.drop * root.drop
        rotation: 65 * root.drop
        transformOrigin: Item.TopLeft
        Cable { x: 42; length: root.width / 2; sag: -26 * (1 - Stage.part(root.t, 0.3, 0.7)) }
        Rectangle { y: -25; width: 44; height: 50; radius: 10; color: Qt.alpha(Theme.c("surface_alt"), 1); border.width: 2.5; border.color: root.ink }
        Rectangle { x: 5; y: -13; width: 7; height: 6; radius: 2; color: Theme.c("background") }
        Rectangle { x: 5; y: 7; width: 7; height: 6; radius: 2; color: Theme.c("background") }
        Rectangle { x: 24; y: -4; width: 8; height: 8; radius: 4; color: root.half > 0 ? Theme.c("error") : Theme.c("success") }
    }
    Repeater {      // the spark when they touch
        model: 9
        Rectangle {
            required property int index
            readonly property real k: Stage.part(root.t, 0.32, 0.56)
            visible: root.busy && !root.falls && k > 0 && k < 1
            width: 16 * (1 - k); height: 3; radius: 1.5; color: Theme.c("warning")
            x: root.mx + (12 + 46 * Stage.soft(k)) * Math.cos(rotation * Math.PI / 180) - width / 2
            y: root.my + (12 + 46 * Stage.soft(k)) * Math.sin(rotation * Math.PI / 180) - 1.5
            rotation: index * 40 + 12
        }
    }
}
