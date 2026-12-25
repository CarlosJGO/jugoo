import QtQuick
import theme 1.0
import stage 1.0

// The apps dock is a dock: its planks are laid from the edge, the nearest to the
// pointer first, and each app moors at its own, rocking. Then they are taken in.
Solo {
    id: root
    property real from: height / 2      // where the pointer is, in px of the card
    property real plank: 48             // one per app
    readonly property int planks: Math.max(1, Math.round((height - 8) / plank))
    ms: 340; msOut: 240

    // Share of what happens at that height.
    function own(y) {
        var far = Math.abs(y - from) / Math.max(plank, from, height - from)
        return Stage.part(t, 0.42 * Math.min(1, far), 0.42 * Math.min(1, far) + 0.58)
    }
    function head(i) { return i ? 4 + i * plank : 0 }
    function foot(i) { return i === planks - 1 ? height : 4 + (i + 1) * plank }
    function out(i) { return -(width + 12) * (1 - Stage.soft(own((head(i) + foot(i)) / 2))) }
    mask: Component {
        Item {
            Repeater {
                model: root.planks
                Rectangle {
                    required property int index
                    x: root.out(index); y: root.head(index); width: parent.width; height: root.foot(index) - y + 0.5
                }
            }
        }
    }
    Repeater {
        model: root.busy ? root.planks : 0
        Rectangle {
            id: wood
            required property int index
            x: root.out(index); y: root.head(index) + 1; width: root.width; height: root.foot(index) - y - 1
            radius: 5; color: Qt.tint(Theme.c("surface_alt"), Qt.alpha(Theme.c("accent"), 0.3))
            border.width: 1; border.color: Theme.c("accent")
            opacity: 0.8 * (1 - Stage.part(root.own(y + height / 2), 0.55, 1))
            Repeater {      // its nails
                model: 4
                Rectangle {
                    required property int index
                    x: index % 2 ? wood.width - 9 : 5; y: index < 2 ? 5 : wood.height - 9
                    width: 4; height: 4; radius: 2; color: Theme.c("accent")
                }
            }
        }
    }
}
