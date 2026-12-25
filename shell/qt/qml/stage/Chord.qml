import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// The music workspace is behind a guitar string. A pick hooks it at one side,
// carries it over the whole screen, tight, and lets it go: it swings wide, and as
// it calms down it lets the music be seen, until it is still. To leave, it swings
// up again and breaks: each half whips back to its end.
// The string is tied outside the screen, above and below.
Curtain {
    id: root
    ms: 460; msOut: 400
    full: 0.42      // the string has gone by
    shut: 0.28      // it swings as wide as the screen
    readonly property color night: "#08070a"
    readonly property color wire: Theme.c("accent")
    readonly property real mid: height / 2
    readonly property int joints: 28

    // ---- Shapes. `p` goes down the screen, from 0 to 1.
    // Carried by the pick: two straight pieces, so tight it is.
    readonly property real pulled: 1.6 * width * Math.pow(Stage.part(t, 0, full), 1.35)
    function bent(p) {
        var far = Math.abs(p - 0.5) * height, round = height * 0.02
        return pulled * (1 - (Math.sqrt(far * far + round * round) - round) / (1.5 * height))
    }
    // Swinging: how far it gets on both sides, and where it is now.
    readonly property real loose: Stage.part(t, full + 0.06, 1)
    readonly property real sway: out ? 0.9 * width * Math.pow(Stage.part(u, 0.04, shut), 1.6)
                                     : 0.9 * width * Math.exp(-6.5 * loose) * (1 - Stage.part(loose, 0.75, 1))
    function belly(p) { return Math.sin(Math.PI * (p + 0.35) / 1.7) }
    function swung(p, phase) { return width / 2 + sway * belly(p) * Math.cos(phase) + 0.1 * sway * Math.sin(3 * Math.PI * p) * Math.sin(1.7 * phase) }
    readonly property real phase: out ? 34 * u : 30 * loose
    // Broken: where the end of each half is, and its whip.
    readonly property real torn: out ? Stage.part(u, shut + 0.06, 1) : 0
    readonly property real gap: mid * 1.25 * Math.pow(torn, 1.25)
    function lash(q, side) {    // q: from the broken end (0) to where it is tied (1)
        var y = mid + side * (gap + q * (mid * 1.5 - gap))
        var curl = height * 0.2 * Math.sin(Math.PI * Math.min(1, 2 * torn)) * Math.pow(1 - q, 2)
        return Qt.point(width / 2 + side * curl * Math.sin(7 * q - 13 * torn + 1.2) * 1.3 + side * height * 0.1 * torn * Math.sin(9 * q + 15 * torn), y)
    }
    function trace(f) { var all = []; for (var k = 0; k <= joints; ++k) all.push(f(k / joints)); return all }

    readonly property bool carrying: busy && !out && t < full + 0.06
    readonly property bool swinging: busy && !carrying && torn === 0
    readonly property bool broken: busy && torn > 0

    // ---- What is dark: what the string has gone by, all it reaches, or what each half still holds.
    readonly property var shade: {
        if (carrying) return [[Qt.point(-2, -2)].concat(trace(function(p) { return Qt.point(bent(p), p * height) }), [Qt.point(-2, height + 2), Qt.point(-2, -2)])]
        if (swinging) {
            var one = trace(function(p) { return Qt.point(width / 2 - sway * belly(p), p * height) })
            var other = trace(function(p) { return Qt.point(width / 2 + sway * belly(p), p * height) }).reverse()
            return [one.concat(other, [one[0]])]
        }
        if (broken) return [-1, 1].map(function(side) {
            var edge = trace(function(p) {
                // The cut opens from the middle, where it broke.
                var off = Math.abs(p - 0.5) * 2
                return Qt.point(p * width, mid + side * mid * Math.max(0, 2.3 * Stage.soft(torn) - 1.1 * off * (1 - torn) + 0.05 * Math.sin(p * 21 + 20 * torn) * (1 - torn)))
            })
            var end = side < 0 ? Math.min(-2, edge[0].y) : Math.max(height + 2, edge[0].y)
            return edge.concat([Qt.point(width, end), Qt.point(0, end), edge[0]])
        })
        return []
    }
    Shape {
        visible: root.busy
        opacity: root.swinging && !root.out ? 1 - 0.75 * Stage.part(root.loose, 0.12, 0.5) : 1
        ShapePath { strokeWidth: -1; fillColor: root.night; PathMultiline { paths: root.shade } }
    }
    Repeater {      // the frets of the neck
        model: root.busy ? 11 : 0
        Rectangle {
            required property int index
            readonly property real at: root.width * 1.12 * (1 - Math.pow(2, -(index + 1) / 7.5))
            readonly property real half: {  // as much of it as is in the dark
                if (root.carrying) return root.pulled > at ? 1.5 * root.height * (1 - at / root.pulled) : 0
                var share = Math.abs(at - root.width / 2) / Math.max(1, root.sway)
                return share < 1 ? root.height * (1.7 * Math.acos(share) / Math.PI) : 0
            }
            visible: !root.broken && half > 0
            x: at - 1.5; width: 3
            height: Math.min(root.height, 2 * half); y: root.mid - height / 2
            color: Theme.c("text_muted")
            opacity: 0.32 * (root.carrying ? 1 : root.out ? Stage.part(root.u, 0.1, root.shut) : 1 - Stage.part(root.loose, 0, 0.3))
        }
    }

    // ---- The string: its trail, its glow and the wire.
    component Wire: Shape {
        property var lines: []
        property color ink: root.wire
        property real thick: 3
        ShapePath { strokeColor: ink; strokeWidth: thick; fillColor: "transparent"; joinStyle: ShapePath.RoundJoin; capStyle: ShapePath.RoundCap; PathMultiline { paths: lines } }
    }
    function wires(late) {
        if (carrying) return [trace(function(p) { return Qt.point(bent(p) - late * 9 * t, p * height) })]
        if (swinging) return [trace(function(p) { return Qt.point(swung(p, phase - 0.32 * late), p * height) })]
        if (broken) return [-1, 1].map(function(side) { return trace(function(q) { return lash(q, side) }) })
        return []
    }
    readonly property real gauge: Math.max(2, height * 0.006)
    readonly property real calm: out ? Stage.part(u, 0, 0.05) * (1 - Stage.part(u, 0.85, 1)) : 1 - Stage.part(loose, 0.85, 1)
    Repeater {
        model: root.swinging ? 3 : 0
        Wire {
            required property int index
            lines: root.wires(index + 1)
            thick: root.gauge
            opacity: root.calm * [0.5, 0.3, 0.15][index]
        }
    }
    Wire { lines: root.wires(0); thick: root.gauge * 4; opacity: 0.28 * root.calm }
    Wire { lines: root.wires(0); thick: root.gauge * 1.6; opacity: root.calm }
    Wire { lines: root.wires(0); thick: root.gauge * 0.5; ink: "#fff8ee"; opacity: 0.9 * root.calm }

    // ---- The pick, with the string on its tip; and the spark where it breaks.
    Shape {
        id: pick
        readonly property real size: root.height * 0.2
        visible: root.carrying && x < root.width
        width: 100; height: 100
        x: root.pulled - size * 0.12; y: root.mid - size * 0.5
        transformOrigin: Item.TopLeft
        scale: size / 100
        preferredRendererType: Shape.CurveRenderer
        // It lies on its side: the tip is on the left, under the string.
        ShapePath {
            strokeWidth: 4; strokeColor: Qt.darker(root.wire, 1.7); fillColor: root.wire
            startX: 4; startY: 50
            PathCubic { control1X: 6; control1Y: 40; control2X: 56; control2Y: 2; x: 80; y: 6 }
            PathCubic { control1X: 100; control1Y: 12; control2X: 100; control2Y: 88; x: 80; y: 94 }
            PathCubic { control1X: 56; control1Y: 98; control2X: 6; control2Y: 60; x: 4; y: 50 }
        }
        ShapePath {
            strokeWidth: 5; strokeColor: "#66ffffff"; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            startX: 40; startY: 26
            PathCubic { control1X: 54; control1Y: 16; control2X: 68; control2Y: 13; x: 78; y: 16 }
        }
    }
    Repeater {
        model: root.broken ? 10 : 0
        Rectangle {
            required property int index
            readonly property real way: 0.63 * index + 0.3 * (index % 3)
            readonly property real k: Stage.part(root.torn, 0, 0.45)
            visible: k < 1
            width: root.height * 0.05 * (1 - k); height: root.gauge
            x: root.width / 2 + Math.cos(way) * root.height * 0.2 * Stage.soft(k) - width / 2
            y: root.mid + Math.sin(way) * root.height * 0.2 * Stage.soft(k)
            rotation: way * 180 / Math.PI
            color: index % 2 ? "#fff8ee" : root.wire
        }
    }
}
