import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// The scratch workspace: the cat of the bar reaches in, digs its claws and pulls
// back. The four rips open until they are the whole screen; to leave they close
// from end to end and are sewn. `s` goes along a rip, from where the claws dig in
// (0) to where they come out (1). What is behind (Hyprland's) is dark and blurred:
// that is what is seen inside.
Solo {
    id: root
    property alias paw: arm.source
    // The color of its beam, for the one that shoots instead of clawing (Beam.qml).
    property string ray: ""
    readonly property bool shoots: ray !== ""
    // How it opens without claws: a file of openings/, or nothing.
    property string opening: ""
    readonly property bool claws: !shoots && opening === ""
    ms: shoots ? 640 : claws ? 300 : 420; msOut: 400
    function change(open) { open ? arrive() : leave() }

    readonly property color dark: "#07070b"
    readonly property color edge: Theme.c("accent")
    readonly property real size: height * 0.5                  // the paw
    readonly property real lean: 0.6                            // of the arm (rad)
    readonly property point along: Qt.point(Math.sin(lean), -Math.cos(lean))    // where it pulls
    readonly property real length: height * 1.02
    readonly property var lanes: [-0.27, -0.1, 0.1, 0.27]       // its claws, in widths of the paw
    readonly property int joints: 14
    readonly property real digs: 0.2
    readonly property real ends: 0.5

    // Where a claw is along the rip, and when it went by there.
    readonly property real pull: Stage.wave(Stage.part(t, digs, ends))
    function passed(s) { return digs + (ends - digs) * Math.acos(1 - 2 * s) / Math.PI }
    // How open it is there: until 0.2 only the cut.
    function open(s) {
        if (leaving) return Math.max(1 - Stage.wave(Stage.part(u, 0.02 + 0.26 * s, 0.4 + 0.26 * s)), 0.2 * (1 - Stage.part(u, 0.72 + 0.2 * s, 0.8 + 0.2 * s)))
        var at = passed(s)
        return Stage.part(t, at, at + 0.46)
    }
    function rough(i, k, side) { var n = Math.sin(i * 127.1 + k * 311.7 + side * 74.7) * 43758.5453; return 2 * (n - Math.floor(n)) - 1 }
    function point(lane, s, grown, off) {
        var far = (s - 0.42) * length * (1 + 1.5 * grown)
        var side = lane * size * (1 + 1.4 * grown) + 0.07 * height * Math.sin(Math.PI * s) + off
        return Qt.point(width / 2 + along.x * far - along.y * side, height / 2 + along.y * far + along.x * side)
    }
    function rip(i, rim) {
        var one = [], other = []
        for (var k = 0; k <= joints; ++k) {
            var s = k / joints, o = open(s), grown = Math.pow(Stage.part(o, 0.2, 1), 2.2)
            var tip = Math.pow(Math.sin(Math.PI * s), 0.6)      // pointed until it is wide open
            var cut = Stage.part(o, 0, 0.2) * tip
            var half = height * (0.012 * cut + 0.72 * grown * Stage.mix(tip, 1, grown)) + rim * cut
            var bite = Math.min(half * 0.7, height * 0.02)
            one.push(point(lanes[i], s, grown, half + bite * rough(i, k, 1)))
            other.unshift(point(lanes[i], s, grown, -half - bite * rough(i, k, 2)))
        }
        return one.concat(other, [one[0]])
    }
    readonly property bool drawn: busy && claws && (leaving || t > digs)
    readonly property var rips: drawn ? lanes.map(function(_, i) { return rip(i, 0) }) : []
    readonly property var rims: drawn ? lanes.map(function(_, i) { return rip(i, height * 0.006) }) : []

    Item {
        anchors.fill: parent
        visible: root.drawn
        opacity: root.leaving ? Stage.part(root.u, 0, 0.1) : 1 - Stage.part(root.t, 0.5, 1)
        layer.enabled: opacity < 1      // the edge is not seen through the inside
        Shape { ShapePath { strokeWidth: -1; fillColor: root.edge; fillRule: ShapePath.WindingFill; PathMultiline { paths: root.rims } } }
        Shape { ShapePath { strokeWidth: -1; fillColor: root.dark; fillRule: ShapePath.WindingFill; PathMultiline { paths: root.rips } } }
    }
    Repeater {      // the stitches
        model: root.leaving && root.claws ? 28 : 0
        Rectangle {
            required property int index
            readonly property int lane: index % 4
            readonly property real s: 0.11 + 0.13 * Math.floor(index / 4)
            readonly property real tied: Stage.part(root.u, 0.3 + 0.26 * s, 0.42 + 0.26 * s)
            readonly property point at: root.point(root.lanes[lane], s, 0, 0)
            width: root.height * 0.042 * Stage.spring(tied); height: Math.max(2, root.height * 0.0045); radius: height / 2
            x: at.x - width / 2; y: at.y - height / 2
            rotation: root.lean * 180 / Math.PI + (index % 8 < 4 ? 24 : -24)
            color: root.edge
            opacity: tied > 0 ? 1 - Stage.part(root.u, 0.72 + 0.2 * s, 0.8 + 0.2 * s) : 0
        }
    }
    Image {
        id: arm
        readonly property real reach: Stage.soft(Stage.part(root.t, 0, root.digs))
        readonly property real s: root.t < root.digs ? 1.5 * (1 - reach) : root.pull + 1.1 * Math.pow(Stage.part(root.t, 0.42, 0.68), 1.6)
        readonly property point at: root.point(0, s, 0, 0)
        visible: root.busy && root.claws && !root.leaving && root.t < 0.7
        asynchronous: true
        width: root.size; height: width * 760 / 132
        sourceSize: Qt.size(Math.ceil(width), Math.ceil(height))
        x: at.x - width / 2; y: at.y
        transformOrigin: Item.Top
        rotation: 180 + root.lean * 180 / Math.PI + 7 * Math.sin(Math.PI * Math.min(1, s))
    }
    Loader {
        anchors.fill: parent
        active: root.shoots
        visible: root.busy
        sourceComponent: Beam { t: root.t; u: root.u; leaving: root.leaving; hands: root.paw; ray: root.ray }
    }
    Loader {
        anchors.fill: parent
        source: root.opening ? "openings/" + root.opening + ".qml" : ""
        visible: root.busy
        onLoaded: item.act = root
    }
}
