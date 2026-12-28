import QtQuick
import theme 1.0

// The typing cat in layers (<cat>/patas/): a body and two paws that move by
// themselves. Every key drives a paw from wherever it is, with no queue of
// animations, so the paws never fall behind the keyboard.
Item {
    id: root
    property url folder
    property bool typing: false
    // Only the idle picture has the paws where these leave them.
    property bool resting: false
    property real drawnSize: 51
    property real reach: 1  // short paws rise less
    // Outside the bar (the orbits) they are bigger and must not stop a frame.
    property int imageSize: 102
    property bool asynchronous: false
    readonly property bool loaded: body.status === Image.Ready
    // On screen, from the first key until both paws are back on the floor.
    property bool shown: false

    // 0 on the floor, 1 raised and ready; index 0 is the left paw.
    property real leftUp: 0
    property real rightUp: 0
    property var speed: [0, 0]
    property var down: [false, false]
    property var downSince: [0, 0]
    property var hop: [false, false]
    // Fast, steady typing: the paws rise higher and the face goes wild.
    property real rhythm: 0
    property real lastHit: 0
    property real ready: 0.9
    property bool wild: false
    property real lean: 0
    property real squash: 0
    property real maxLean: 3.5  // each cat has its own: one without paws sways more
    readonly property real press: -0.14  // a held key: the paw pushes further
    readonly property int minDown: 60  // a very short tap is still seen
    readonly property int holdMs: 160
    readonly property alias moving: loop.running

    function art(name) { return String(folder) === "" ? "" : folder + "/" + name + ".svg" }

    // One key: `hit` is the paw that strikes (-1 on a release) and `keys` which
    // paws still hold a key.
    function hear(keys, hit, nowMs) {
        down = [!!keys[0], !!keys[1]]
        if (hit === 0 || hit === 1) strike(hit, nowMs)
        wake(nowMs)
    }
    function strike(i, nowMs) {
        var gap = nowMs - lastHit
        lastHit = nowMs
        rhythm = rhythm * Math.exp(-gap / 2500)
        rhythm += (1 - rhythm) * 0.15 * Math.max(0, Math.min(1, (330 - gap) / 200))
        ready = 0.9 + 0.35 * rhythm
        wild = rhythm > (wild ? 0.35 : 0.6)
        // Already down: a small hop, or this key would not be seen.
        var low = (i ? rightUp : leftUp) < 0.35
        if (low) place(i, 0.42)
        hop[i] = low
        speed[i] = 0
        downSince[i] = nowMs
    }
    function place(i, height) { if (i) rightUp = height; else leftUp = height }
    function pressed(i, nowMs) { return down[i] || nowMs - downSince[i] < minDown }
    function goal(i, nowMs) {
        if (pressed(i, nowMs)) return nowMs - downSince[i] > holdMs ? press : 0
        return typing ? ready : 0
    }

    function wake(nowMs) {
        if (!shown) return
        if (Theme.animations) { loop.running = true; return }
        for (var i = 0; i < 2; ++i) place(i, down[i] ? 0 : typing ? ready : 0)
        if (!typing) shown = false
    }
    // One frame. Returns whether anything still has to move.
    function step(ms, nowMs) {
        ms = Math.max(1, Math.min(50, ms))
        var busy = false, weight = [0, 0]
        for (var i = 0; i < 2; ++i) {
            var height = i ? rightUp : leftUp, to = goal(i, nowMs), held = pressed(i, nowMs)
            if (hop[i]) {  // let the hop be painted before it falls
                hop[i] = false
                busy = true
            } else if (held) {
                height += (to - height) * (1 - Math.exp(-ms / (to < 0 ? 90 : 9)))
                speed[i] = 0
            } else {
                // A spring: up in some 120 ms with a little bounce.
                for (var rest = ms; rest > 0; rest -= 4) {
                    var dt = Math.min(4, rest) / 1000
                    speed[i] += ((to - height) * 1070 - speed[i] * (typing ? 38 : 60)) * dt
                    height += speed[i] * dt
                }
            }
            if (Math.abs(to - height) < 0.01 && Math.abs(speed[i]) < 0.1) { height = to; speed[i] = 0 }
            else busy = true
            if (held) {
                weight[i] = 1 - height
                busy = busy || !down[i] || to === 0  // it still has to rise, or to push
            }
            place(i, height)
        }
        var angle = (weight[1] - weight[0]) * maxLean, flat = Math.max(weight[0], weight[1])
        lean += (angle - lean) * (1 - Math.exp(-ms / 35))
        squash += (flat - squash) * (1 - Math.exp(-ms / 25))
        if (Math.abs(angle - lean) < 0.03 && Math.abs(flat - squash) < 0.02) { lean = angle; squash = flat }
        else busy = true
        if (!busy && !typing) shown = false
        return busy
    }

    onTypingChanged: {
        if (!typing) {
            if (!resting) shown = false
        } else if (!shown) {
            leftUp = rightUp = lean = squash = 0
            speed = [0, 0]; hop = [false, false]
            if (Date.now() - lastHit > 2000) { rhythm = 0; wild = false }
            shown = true
        }
        wake(Date.now())
    }
    onRestingChanged: if (!typing && !resting) shown = false
    onShownChanged: if (!shown) loop.running = false

    // Runs only while something moves: a cat waiting with its paws up, or
    // holding a key, does not make the bar render.
    FrameAnimation {
        id: loop
        running: false
        onTriggered: if (!root.step(frameTime * 1000, Date.now())) running = false
    }

    component Layer: Image {
        width: root.drawnSize; height: root.drawnSize
        sourceSize.width: root.imageSize; sourceSize.height: root.imageSize
        asynchronous: root.asynchronous
        fillMode: Image.PreserveAspectFit
    }
    component Paw: Item {
        id: paw
        property string side
        property int outward: 1
        property real raised: 0
        width: root.drawnSize; height: root.drawnSize
        x: outward * raised * root.reach * width * 0.034
        y: -raised * root.reach * width * 0.157
        rotation: outward * raised * root.reach * 3
        transformOrigin: Item.Bottom
        // The back of the hand on the floor, the palm above: same outline there.
        Layer { visible: paw.raised < 0.12; source: root.art(paw.side) }
        Layer { visible: paw.raised >= 0.12; source: root.art("palma-" + paw.side) }
    }

    Item {
        id: figure
        width: root.drawnSize; height: root.drawnSize
        anchors.horizontalCenter: parent.horizontalCenter
        visible: root.shown
        // Every layer has 92 units of its 360 below the bar's edge.
        readonly property real painted: body.paintedHeight
        y: root.height - (height + painted) / 2 + width * 92 / 360
        Item {
            width: parent.width; height: parent.height
            transform: [Scale {
                origin.x: figure.width / 2
                origin.y: root.height - figure.y
                xScale: 1 + 0.02 * root.squash
                yScale: 1 - 0.05 * Math.min(2, root.maxLean / 3.5) * root.squash
            }, Rotation {
                origin.x: figure.width / 2
                origin.y: root.height - figure.y
                angle: root.lean
            }]
            Layer { id: body; objectName: "keyboard-cat-body"; visible: !root.wild; source: root.art("cuerpo") }
            Layer { visible: root.wild; source: root.art("frenesi") }
        }
        Paw { objectName: "keyboard-cat-paw-left"; side: "izquierda"; outward: -1; raised: root.leftUp }
        Paw { objectName: "keyboard-cat-paw-right"; side: "derecha"; raised: root.rightUp }
    }
}
