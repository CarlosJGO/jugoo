import QtQuick
import theme 1.0

// One cat takes over from another. Each one brings its own trick, the one it
// changes shape with to go for a walk: the old one leaves with its trick, a puff
// of smoke hides the relief, and the new one bursts out of it with its own. Everything
// hangs from one clock (`t`), and nothing runs the rest of the time.
Item {
    id: root
    property real size: 51
    readonly property bool running: clock.running
    // Meanwhile the real cat is hidden.
    readonly property bool covering: running && t < (arrives.length ? 520 : 240)
    // Height of the new cat as it lands, in times its own.
    readonly property real landing: {
        var k = Math.max(0, Math.min(1, (t - 520) / 200))
        return running ? 1 - 0.16 * Math.sin(2 * Math.PI * k) * (1 - k) : 1
    }
    // How much of the dance is left: smoke does not sway, and it would be cut at the edges.
    readonly property real dance: running ? Math.max(1 - ease(0, 120), ease(620, 100)) : 1
    property real t: 0              // ms at the reference speed
    property var leaves: []         // frames
    property var arrives: []
    property real floor: 1          // part above the bar floor of the frames that leave

    // `tricks`: [on its way, the trick itself], or [] for the cats without one.
    function play(source, factor, tricks, next) {
        // In its other self only the trick: the first frame is the usual self.
        var other = /\/(otra|otra_caricia|volver)\//.test(String(source))
        leaves = tricks.length ? (other ? tricks.slice(1) : tricks) : [source]
        floor = tricks.length ? 1 : factor
        arrives = next.slice().reverse()
        clock.restart()
    }
    function ease(from, ms) { return Math.max(0, Math.min(1, (t - from) / ms)) }
    function pop(k) { var u = k - 1; return 1 + 2.7 * u * u * u + 1.7 * u * u }    // goes past 1 and back

    NumberAnimation { id: clock; objectName: "cat-swap-clock"; target: root; property: "t"; from: 0; to: 720; duration: Theme.duration(720) }

    component Frames: Repeater {
        id: frames
        property int from: 0        // when the first one starts
        property int change: 0      // and the second one
        property int until: 0
        property real floor: 1
        property real grown: 1
        property bool ahead: false  // there is time to load them
        Image {
            required property int index
            required property var modelData
            visible: root.running && root.t >= (index ? frames.change : frames.from)
                     && root.t < (index || frames.count === 1 ? frames.until : frames.change)
            width: root.size; height: root.size
            anchors.horizontalCenter: parent.horizontalCenter
            y: root.height - (height + paintedHeight) / 2 + paintedHeight * (1 - frames.floor)
            sourceSize.width: root.size * 2; sourceSize.height: root.size * 2
            fillMode: Image.PreserveAspectFit
            asynchronous: frames.ahead
            source: modelData
            transform: Scale { origin.x: root.size / 2; origin.y: (root.size + paintedHeight) / 2; xScale: frames.grown; yScale: frames.grown }
        }
    }
    Frames {
        objectName: "cat-swap-leaves"
        model: root.leaves
        from: 0; change: 90; until: 240; floor: root.floor
        grown: 1 - 0.35 * root.ease(180, 60)    // into the smoke
    }
    // The smoke: all the outlines first, so the balls read as a single cloud.
    readonly property var balls: [      // x, height, radius (in widths of the cat), ms late, ms it lasts leaving
        [0.50, 0.40, 0.30, 0, 200], [0.20, 0.22, 0.21, 10, 340], [0.80, 0.22, 0.21, 0, 360], [0.25, 0.54, 0.20, 20, 350],
        [0.76, 0.55, 0.19, 10, 320], [0.51, 0.70, 0.19, 30, 240], [0.50, 0.15, 0.19, 0, 200]
    ]
    component Smoke: Repeater {
        id: smoke
        property color ink
        property real margin: 0         // px less of radius
        property real lift: 0           // px up
        model: root.running ? root.balls : []
        Rectangle {
            required property var modelData
            readonly property real gone: root.ease(260 + modelData[3] * 2, modelData[4])
            readonly property real away: gone * (2 - gone)      // it leaves fast and calms down
            readonly property real ray: modelData[2] * root.size * root.pop(root.ease(150 + modelData[3], 80)) * (1 - gone * gone) - smoke.margin
            visible: ray > 0 && root.t > 150 + modelData[3]
            width: 2 * ray; height: width; radius: ray
            x: root.width / 2 + (modelData[0] - 0.5) * root.size * (1 + 0.7 * away) - ray
            y: root.height - (modelData[1] + 0.22 * away * (0.4 + modelData[1])) * root.size - ray - smoke.lift
            color: smoke.ink
        }
    }
    Smoke { ink: "#1E1B2E" }
    Smoke { ink: "#C9CBE0"; margin: 1.6 }
    Smoke { ink: "#F7F5FF"; margin: 3; lift: 1.2 }
    Frames {        // in front of the smoke, or its trick would not be seen
        objectName: "cat-swap-arrives"
        model: root.arrives
        ahead: true
        from: 240; change: 410; until: 520
        grown: 0.25 + 0.75 * root.pop(root.ease(240, 130))
    }
}
