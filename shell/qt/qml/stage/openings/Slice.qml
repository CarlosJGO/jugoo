import QtQuick
import stage 1.0

// Cutter: one straight cut, click by click, and the two halves come apart.
Opening {
    id: root
    edge: "#ffd21f"
    rim: height * 0.005
    starts: 0.04
    readonly property real lean: Math.atan2(-height, width)
    readonly property real clicks: { var p = Stage.part(t, 0.04, 0.32) * 6; return leaving ? 1 : Math.min(1, (Math.floor(p) + Stage.soft(p % 1)) / 6) }
    function spot(along, off) { return Qt.point(width / 2 + along * Math.cos(lean) - off * Math.sin(lean), height / 2 + along * Math.sin(lean) + off * Math.cos(lean)) }
    function hole(o, rim) {
        var grown = Stage.part(o, 0.3, 1), half = height * 0.004 + far * 1.05 * grown * grown + rim
        var from = -far * 1.1, to = Stage.mix(from, far * 1.1, clicks)
        if (leaving) half = Math.max(0, half * Stage.part(o, 0, 0.05))
        var slack = far * grown, tip = Math.min(half, height * 0.02)
        return [[spot(from - slack, -half), spot(to + slack - tip, -half), spot(to + slack + tip, 0), spot(to + slack - tip, half), spot(from - slack, half), spot(from - slack, -half)]]
    }
    Item {
        readonly property point at: root.spot(Stage.mix(-root.far * 1.1, root.far * 1.1, root.clicks), 0)
        visible: !root.leaving && root.clicks < 1
        x: at.x; y: at.y; rotation: root.lean * 180 / Math.PI + 62
        scale: root.height / 1000
        Repeater {      // the blade, by segments
            model: 7
            Rectangle {
                required property int index
                x: -index * 46 - 46; y: -58; width: 44; height: 58; color: index % 2 ? "#c9d2dc" : "#e6ecf2"
                transform: Matrix4x4 { matrix: Qt.matrix4x4(1, 0.35, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) }
            }
        }
    }
}
