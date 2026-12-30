import QtQuick

// A state of the cat made of loose pieces instead of frames: a tree of small
// pictures, each one with its own path over the lap (<cat>/fluido/<state>/,
// written by libreto/gatolib.py). With `running` it plays by itself at 30 fps,
// or at every frame when `smooth` and it has few pieces (or is told `again`); nothing runs the
// rest of the time.
Item {
    id: root
    property url folder
    property string scene: ""       // the text of its escena.json
    property bool running: false
    property bool smooth: false
    property bool mirrored: false
    // [epoch ms of an even beat, ms between beats]: a dance follows the music.
    property var beat: []
    property bool driven: false     // somebody else calls step(), at its own pace
    property int lap: 0             // ms of a lap; 0: the scene's own
    property real drawnSize: 51
    // Outside the bar it must not stop a frame: it is put together little by little,
    // and until `complete` something is missing.
    property bool asynchronous: false
    property int loading: 0         // pictures
    property var queue: []          // pieces to make: [data, parent item, parent node]
    readonly property bool complete: nodes.length > 0 && loading === 0
    // On screen, from the start until it is back in the resting pose.
    property bool shown: false
    readonly property bool moving: shown && (slow.running || fast.running || driven)

    property var nodes: []
    // The bar draws all day; a card, only under the mouse.
    readonly property bool every: smooth && (again || nodes.length <= 60)
    readonly property var unmoved: ({})
    property int lapMs: 1000
    property int beats: 0           // of music in a lap; 0: it is not a dance
    readonly property bool followsBeat: beats > 0 && !!beat && beat.length === 2 && beat[1] > 0
    property int easeMs: 0          // from the resting pose and back to it
    property bool once: false       // a story, not a lap: it stays at its end
    property bool again: false      // but this one tells it over and over
    signal lapped()
    property real clock: 0
    property real last: 0
    property real weight: 1         // 0: the pose of idle/1, 1: the scene

    onSceneChanged: build()
    onRunningChanged: {
        if (running) start()
        else if (easeMs === 0) shown = false
    }
    function start() {
        // Called back while it was leaving: it goes on from there.
        last = Date.now()
        if (!shown) { clock = followsBeat ? beatClock(last) : 0; weight = easeMs > 0 ? 0 : 1 }
        wander()
        pose(phase(), weight)
        shown = nodes.length > 0
    }
    // Another state takes over: no way back to the resting pose.
    function cut() { if (!running) shown = false }

    function phase() { return once && !again ? Math.min(1, clock / lapMs) : (clock % lapMs + lapMs) % lapMs / lapMs }
    function beatClock(nowMs) { return (nowMs - beat[0]) / beat[1] / beats % 1 * lapMs }
    // The pieces with `azar` ([x, y], how far they go) look somewhere else on
    // every lap: jumps at random, each one on its own, and home at both ends.
    function wander() {
        for (var i = 0; i < nodes.length; ++i) {
            var d = nodes[i].data
            if (!d.azar) continue
            var many = Math.max(12, Math.round(lapMs / 60)), xs = [0], ys = [0], x = 0, y = 0
            while (xs.length < many - 5) {
                for (var hold = 3 + Math.floor(Math.random() * 14); hold > 0 && xs.length < many - 5; --hold) { xs.push(x); ys.push(y) }
                // Far enough from where it looks now, or it would not be seen.
                do {
                    var a = Math.random() * 2 * Math.PI, far = 0.6 + 0.4 * Math.random()
                    var nx = Math.cos(a) * far * d.azar[0], ny = Math.sin(a) * far * d.azar[1]
                } while (Math.hypot((nx - x) / d.azar[0], (ny - y) / d.azar[1]) < 0.7)
                xs.push((x + nx) / 2); ys.push((y + ny) / 2)
                x = nx; y = ny
            }
            xs.push(x / 2, 0, 0); ys.push(y / 2, 0, 0)
            d.x = xs; d.y = ys
        }
    }
    function step(nowMs) {
        var ms = Math.max(0, Math.min(200, nowMs - last)), before = clock
        last = nowMs
        if (followsBeat) {
            // At the pace of the music, gliding to its beat. Two beats are a whole
            // swing: a new pulse never makes it cross to the other side.
            var swing = lapMs * 2 / beats
            clock += ms * lapMs / (beat[1] * beats)
            var gap = ((beatClock(nowMs) - clock) % swing + swing) % swing
            clock += (gap > swing / 2 ? gap - swing : gap) * 0.25
        } else clock += ms
        if (Math.floor(before / lapMs) !== Math.floor(clock / lapMs)) { wander(); lapped() }
        if (easeMs > 0) weight = Math.max(0, Math.min(1, weight + (running ? ms : -ms) / easeMs))
        if (!running && weight === 0) { shown = false; return }
        pose(phase(), weight)
    }
    function at(track, f) {
        if (typeof track === "number") return track
        var place = f * (track.length - 1), i = Math.min(track.length - 2, Math.floor(place))
        return track[i] + (track[i + 1] - track[i]) * (place - i)
    }
    // Every piece where it is at `f` (0 to 1) of the lap. What is out of sight,
    // or inside of it, and what has not moved cost nothing.
    function pose(f, w) {
        w = w * w * (3 - 2 * w)
        for (var i = 0; i < nodes.length; ++i) {
            var n = nodes[i], d = n.data
            n.gone = !!n.up && n.up.gone
            if (n.still || n.gone) continue
            if (n.fades) {
                // On or off at the same sample for all: one leaves as the other comes.
                var seen = d.ve === undefined ? 1 : d.corta && typeof d.ve !== "number" ? d.ve[Math.floor(f * (d.ve.length - 1))] : at(d.ve, f)
                seen = n.rest + (seen - n.rest) * w
                if (d.corta) seen = seen > 0.5 ? 1 : 0
                if (seen !== n.seen) n.item.opacity = n.seen = seen
                n.gone = seen === 0
            }
            if (!n.moves || n.gone) continue
            // `r`: where it is in the resting pose, if not as it is drawn.
            var r = d.reposo || unmoved
            var x = r.x || 0, y = r.y || 0
            x += ((d.x === undefined ? 0 : at(d.x, f)) - x) * w
            y += ((d.y === undefined ? 0 : at(d.y, f)) - y) * w
            if (!d.eje) { n.item.x = x; n.item.y = y; continue }
            var a = r.giro || 0
            a = (a + ((d.giro === undefined ? 0 : at(d.giro, f)) - a) * w) * Math.PI / 180
            // What is not in the resting pose grows out of its own axis.
            var sx = d.sx === undefined ? 1 : at(d.sx, f), sy = d.sy === undefined ? 1 : at(d.sy, f)
            var fromX = n.rest ? r.sx || 1 : 0.3 * sx, fromY = n.rest ? r.sy || 1 : 0.3 * sy
            sx = fromX + (sx - fromX) * w
            sy = fromY + (sy - fromY) * w
            if (x === n.x && y === n.y && a === n.a && sx === n.sx && sy === n.sy) continue
            n.x = x; n.y = y; n.a = a; n.sx = sx; n.sy = sy
            var c = Math.cos(a), s = Math.sin(a), ox = d.eje[0], oy = d.eje[1]
            n.matrix.matrix = Qt.matrix4x4(c * sx, -s * sy, 0, x + ox - c * sx * ox + s * sy * oy,
                                           s * sx, c * sy, 0, y + oy - s * sx * ox - c * sy * oy,
                                           0, 0, 1, 0, 0, 0, 0, 1)
        }
    }

    function build() {
        maker.stop()
        nodes.concat(made).forEach(function(node) { if (node.top) node.item.destroy() })
        nodes = []; made = []; queue = []
        shown = false
        if (scene === "") return
        var read = JSON.parse(scene)
        easeMs = read.suave || 0
        beats = read.golpes || 0
        once = !!read.una
        lapMs = Qt.binding(function() { return Math.max(1, root.lap || read.ms) })
        queue = read.piezas.map(function(data) { return [data, canvas, null] })
        if (asynchronous) maker.start()
        else make(Infinity)
    }
    property var made: []
    // Parents before their children, and brothers in order: that is how they are painted.
    function make(ms) {
        var until = Date.now() + ms, next = 0
        while (next < queue.length && Date.now() < until) {
            var data = queue[next][0], up = queue[next][2]
            var item = piece.createObject(queue[next][1], {data_: data, art: data.svg ? folder + "/" + data.svg : ""})
            var rest = data.quieta === undefined ? 1 : data.quieta
            var node = {item: item, data: data, top: !up, up: up, gone: false, seen: -1, rest: rest, fades: data.ve !== undefined || !rest,
                        moves: !!data.eje || !!data.reposo || data.x !== undefined || data.y !== undefined, matrix: null}
            node.still = !node.fades && !node.moves
            var children = data.hijos || []
            if (data.eje) { node.matrix = matrix.createObject(item); item.transform = [node.matrix] }
            if (!node.still || !up || children.length) made.push(node)  // the top ones, to take them away later
            for (var j = 0; j < children.length; ++j) queue.push([children[j], item, node])
            ++next
        }
        queue = queue.slice(next)
        if (queue.length) return
        maker.stop()
        nodes = made; made = []
        pose(0, 1)
        if (running) start()
    }

    Component { id: matrix; Matrix4x4 {} }
    Component {
        id: piece
        Item {
            property var data_
            property url art     // fixed: a scene on its way out does not follow `folder`
            visible: opacity > 0
            Image {
                readonly property var box: parent.data_.caja || [0, 0, 0, 0]
                x: box[0]; y: box[1]; width: box[2]; height: box[3]
                // Twice its size on screen, as the frames.
                sourceSize.width: Math.ceil(box[2] * root.drawnSize / 180)
                sourceSize.height: Math.ceil(box[3] * root.drawnSize / 180)
                asynchronous: root.asynchronous
                source: parent.art
                property bool late: status === Image.Loading
                onLateChanged: root.loading += late ? 1 : -1
                Component.onDestruction: if (late) root.loading--
            }
        }
    }
    // Drawn in the units of the frames: 360 wide, with the floor at 207.
    Item {
        id: canvas
        x: (root.width - root.drawnSize) / 2 + (root.mirrored ? root.drawnSize : 0)
        y: root.height - 207 * root.drawnSize / 360
        transform: Scale { xScale: (root.mirrored ? -1 : 1) * root.drawnSize / 360; yScale: root.drawnSize / 360 }
    }
    Timer { id: maker; interval: 8; repeat: true; onTriggered: root.make(4) }
    Timer { id: slow; interval: 33; repeat: true; running: root.shown && !root.every && !root.driven; onTriggered: root.step(Date.now()) }
    FrameAnimation { id: fast; running: root.shown && root.every && !root.driven; onTriggered: root.step(Date.now()) }
}
