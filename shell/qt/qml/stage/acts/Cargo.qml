import QtQuick
import theme 1.0
import stage 1.0

// Pinned applications: the rocket, which stays where it is, lets go its cargo.
// The crate bursts and each application comes down in its parachute to its
// place, where it uncovers its piece of the window. Backwards they are winched up.
Act {
    id: act
    property var drops: []      // {x, y, icon}: where each one lands
    readonly property real far: Math.hypot(pw, ph) + 4
    onTChanged: gather()
    onPiecesChanged: gather()
    // Once, when there is something to see: by then the layout is done.
    function gather() {
        if (!pieces || !panel || t <= 0 || drops.length) return
        var all = []
        for (var cell of pieces.children) {
            if (!cell.cargo || all.length >= 12) continue
            var at = cell.mapToItem(panel, cell.width / 2, cell.height / 2)
            all.push({x: px + at.x, y: py + at.y, icon: cell.cargo})
        }
        drops = all.length ? all : [{x: hx, y: hy, icon: ""}]
    }
    function begin(index) { return (index * 5 % Math.max(1, drops.length)) / Math.max(1, drops.length) * 0.2 }
    mask: Component {
        Item {
            Repeater {
                model: act.drops
                Rectangle {
                    required property var modelData
                    required property int index
                    readonly property real landed: act.begin(index) + 0.3
                    width: 2 * act.far * Stage.wave(Stage.part(act.t, landed, landed + 0.45)); height: width; radius: width / 2
                    x: modelData.x - act.px - width / 2; y: modelData.y - act.py - height / 2
                }
            }
        }
    }
    Repeater {
        model: act.drops
        Item {
            id: drop
            required property var modelData
            required property int index
            readonly property real own: Stage.part(act.t, act.begin(index), act.begin(index) + 0.33)
            readonly property real sway: Math.sin(own * 7 + index * 1.7) * (1 - own)
            // The canopy opens on the way and falls flat on landing.
            readonly property real canopy: Stage.soft(Stage.part(own, 0, 0.35)) * (1 - Stage.part(own, 0.85, 1))
            x: Stage.mix(act.hx, modelData.x, Stage.soft(own)) + 16 * sway
            y: Stage.mix(act.py - 6, modelData.y, own)
            rotation: -16 * sway
            opacity: own > 0 ? 1 - Stage.part(act.t, 0.7, 0.9) : 0
            Item {      // half a disc, with its gores
                x: -17; y: -40; width: 34; height: 17; clip: true
                transform: Scale { origin.x: 17; origin.y: 17; xScale: drop.canopy; yScale: drop.canopy }
                Rectangle { width: 34; height: 34; radius: 17; color: drop.index % 2 ? Theme.c("accent") : act.ink }
                Rectangle { x: 11; width: 12; height: 34; radius: 6; color: Qt.alpha(Theme.c("text"), 0.45) }
            }
            Repeater {      // its cords
                model: [-1, 1]
                Rectangle {
                    required property int modelData
                    width: 1; height: 20 * drop.canopy; color: Theme.c("text_muted")
                    transformOrigin: Item.Bottom
                    anchors.bottom: parent.top; anchors.bottomMargin: 8
                    rotation: modelData * 38
                }
            }
            Image { x: -12; y: -12; width: 24; height: 24; sourceSize: Qt.size(48, 48); source: drop.modelData.icon; fillMode: Image.PreserveAspectFit }
        }
    }
    Rectangle {     // the crate
        readonly property real burst: Stage.part(act.t, 0, 0.16)
        width: 20; height: 18; radius: 3
        x: Stage.mix(act.ix, act.hx, act.cue) - width / 2; y: Stage.mix(act.iy, act.py + 6, act.cue * act.cue) - height / 2
        rotation: 50 * act.cue; scale: Stage.mix(0.4, 1, Stage.soft(act.cue)) * (1 + burst)
        color: Theme.c("surface_alt"); border.width: 2; border.color: act.ink
        opacity: act.cue > 0 ? 1 - burst : 0
        Rectangle { anchors.centerIn: parent; width: 2; height: parent.height; color: act.ink }
        Rectangle { anchors.centerIn: parent; width: parent.width; height: 2; color: act.ink }
    }
}
