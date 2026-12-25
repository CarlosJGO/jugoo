import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// The volume: the bars of an equalizer jump up and are the card, lit up to the
// level there is; when it goes they drop one by one. The brightness: a sun that
// uncovers it with its rays, and sets.
Solo {
    id: root
    property bool sun: false
    property real level: 0
    property color ink: Theme.c("accent")
    property point middle: Qt.point(40, height / 2)     // where the sun is
    readonly property int bars: 20
    readonly property real wide: width / bars
    ms: 300; msOut: 260

    function own(i) {
        var d = (i * 7 % 11) / 11       // each one at its own time
        return leaving ? 1 - Stage.wave(Stage.part(u, 0.4 * d, 0.4 * d + 0.6)) : Stage.spring(Stage.part(t, 0.32 * d, 0.32 * d + 0.62))
    }
    readonly property real reach: (width + 20) * Stage.soft(t)
    readonly property var rays: {
        var all = [], half = Math.PI / 12 * (0.22 + 0.86 * Stage.part(t, 0.35, 1))
        for (var i = 0; i < 12; ++i) {
            var a = i * Math.PI / 6 + 0.9 * (1 - t)
            all.push([middle, Qt.point(middle.x + reach * Math.cos(a - half), middle.y + reach * Math.sin(a - half)),
                      Qt.point(middle.x + reach * Math.cos(a + half), middle.y + reach * Math.sin(a + half)), middle])
        }
        return all
    }
    readonly property real disc: 25 * Stage.spring(Stage.part(t, 0, 0.45))
    readonly property real fade: 1 - Stage.part(t, 0.5, 1)

    mask: Component {
        Item {
            Repeater {
                model: root.sun ? 0 : root.bars
                Rectangle {
                    required property int index
                    x: index * root.wide; width: root.wide + 0.5
                    y: parent.height * (1 - root.own(index)); height: parent.height * 1.4
                }
            }
            Shape {
                opacity: root.sun ? 1 : 0
                ShapePath { strokeWidth: -1; fillColor: "white"; PathMultiline { paths: root.rays } }
            }
            Rectangle { x: root.middle.x - root.disc; y: root.middle.y - root.disc; width: 2 * root.disc; height: width; radius: root.disc; opacity: root.sun ? 1 : 0 }
        }
    }
    Repeater {
        model: root.sun ? 0 : root.bars
        Item {
            required property int index
            readonly property bool lit: index < root.level * root.bars
            visible: root.busy
            x: index * root.wide + 2; width: root.wide - 4
            y: root.height * (1 - root.own(index)); height: root.height - y
            opacity: root.fade
            Rectangle { anchors.fill: parent; radius: 3; color: parent.lit ? root.ink : Theme.c("text_muted"); opacity: parent.lit ? 0.55 : 0.16 }
            Rectangle { width: parent.width; height: 3; radius: 1.5; color: parent.lit ? root.ink : Theme.c("text_muted") }
        }
    }
    Shape {
        visible: root.busy && root.sun; opacity: 0.4 * root.fade
        ShapePath { strokeWidth: -1; fillColor: root.ink; PathMultiline { paths: root.rays } }
    }
    Rectangle {
        visible: root.busy && root.sun; opacity: root.fade
        x: root.middle.x - root.disc; y: root.middle.y - root.disc; width: 2 * root.disc; height: width; radius: root.disc
        color: root.ink
    }
}
