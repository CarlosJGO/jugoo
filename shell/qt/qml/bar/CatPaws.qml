import QtQuick
import theme 1.0

// The typing cat in layers (<cat>/patas/): a body and two paws that move by
// themselves. Every key drives a paw from wherever it is, with no queue of
// animations, so the paws never fall behind the keyboard. It is also how it
// talks: another body, with the same paws, so it goes on typing meanwhile.
Item {
    id: root
    property url folder
    property bool typing: false
    // Only the idle picture has the paws where these leave them.
    property bool resting: false
    property real drawnSize: 51
    // Its talking bodies while it speaks (<cat>/hablando/): 1 is silent, the last one the
    // emphasis and the others syllables, in any order. Each one gives it a little bounce.
    property url voice
    property int mouths: 0
    readonly property bool talking: String(voice) !== "" && mouths > 1
    property int mouth: 0
    // Each paw is a whole character with its face: it is the paws that talk
    // (<cat>/hablando/izquierda-1, derecha-1…), and the body is what is behind them.
    property bool whole: false
    property int uttered: 0         // pictures already loaded: until all are, the usual one
    readonly property bool speaking: talking && uttered === mouths * (whole ? 3 : 1)
    // Their paws at rest are the face of a blow: until they can talk, the idle picture stays.
    readonly property bool holding: whole && talking && !typing && !speaking
    property real until: 0          // epoch ms when it will have finished, or 0: then the last syllable does not stay half said
    // (picture, ms, emphasis, last one): its voice, one sound for each picture. The first one is silence, and 0 ms the end.
    property real finished: 0       // the `until` whose last syllable has been said
    property var utter: (mouth, ms, strong, last) => {}
    onSpeakingChanged: utter(0, speaking ? 300 : 0, false, false)
    property real sound: 0          // ms left of this syllable, or of this silence
    property int word: 0            // syllables left
    property real stretch: 0        // 0.1: a tenth taller, and thinner
    property real stretchSpeed: 0
    property int side: 1
    property real reach: 1  // short paws rise less
    property int poses: 1  // drawings of each arm, one every 0.13 of height (gatolib.py)
    // Hands that clap instead of paws that hit the floor: [left, right], how each one gets
    // to the other, that waits still ({eje, va, chispa}, see gatos.py). Open is "raised".
    property var clap: []
    readonly property bool claps: !!clap && clap.length === 2
    readonly property real home: claps ? 0.9 : 0  // where they are in the idle picture
    property real spark: 0
    property int sparkSide: 0
    // How far each hand has gone, 0 to 1: at 1 it touches the other, open. If both go,
    // each one goes less, and they meet in the middle without crossing.
    function closing(height) { return claps ? Math.max(-0.1, Math.min(1, 1 - height / 0.9)) : 0 }
    readonly property real leftGone: closing(leftUp) * (1 - 0.45 * Math.max(0, closing(rightUp)))
    readonly property real rightGone: closing(rightUp) * (1 - 0.45 * Math.max(0, closing(leftUp)))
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
        // Already down: it rises a little first, or this key would not be seen.
        hop[i] = (i ? rightUp : leftUp) < 0.3
        speed[i] = 0
        downSince[i] = nowMs
        if (claps) { spark = 1; sparkSide = i }
    }
    // Words of one to four syllables, a breath now and then, and somewhere an emphasis.
    function babble(ms, nowMs) {
        sound -= ms
        if (sound > 0) return
        var left = until > 0 ? until - nowMs : Infinity
        if (left < 170 || until > 0 && finished === until) {
            mouth = word = 0
            return
        }
        if (word <= 0) {
            mouth = 0
            word = 1 + Math.floor(Math.random() * 4)
            sound = left > 700 && Math.random() < 0.25 ? 200 + Math.random() * 160 : 45 + Math.random() * 45
            return
        }
        --word
        var strong = mouth !== mouths - 1 && Math.random() < 0.12, many = mouths - 2
        // Any syllable but the one it is saying.
        mouth = strong ? mouths - 1 : many < 2 ? 1 : mouth >= 1 && mouth <= many ? 1 + (mouth + Math.floor(Math.random() * (many - 1))) % many : 1 + Math.floor(Math.random() * many)
        sound = strong ? 240 + Math.random() * 100 : 85 + Math.random() * 65
        var last = left - sound < 260     // after it there is no room for another one
        if (last) { sound = Math.min(left - 40, 380); finished = until }
        if (speaking) utter(mouth, sound, strong, last)
        stretchSpeed += strong ? 3.6 : 1.6 + Math.random() * 1.1
        side = -side
    }
    function place(i, height) { if (i) rightUp = height; else leftUp = height }
    function pressed(i, nowMs) { return down[i] || nowMs - downSince[i] < minDown }
    function goal(i, nowMs) {
        if (pressed(i, nowMs)) return nowMs - downSince[i] > holdMs ? press : 0
        return typing ? ready : home
    }

    function wake(nowMs) {
        if (!shown) return
        if (Theme.animations) { loop.running = true; return }
        for (var i = 0; i < 2; ++i) place(i, down[i] ? 0 : typing ? ready : home)
        if (!typing && !talking) shown = false
    }
    // One frame. Returns whether anything still has to move.
    function step(ms, nowMs) {
        ms = Math.max(1, Math.min(50, ms))
        var busy = false, weight = [0, 0]
        for (var i = 0; i < 2; ++i) {
            var height = i ? rightUp : leftUp, to = goal(i, nowMs), held = pressed(i, nowMs)
            if (hop[i]) {
                height += (0.52 - height) * (1 - Math.exp(-ms / 14))
                hop[i] = height < 0.33
            } else if (held) {
                height += (to - height) * (1 - Math.exp(-ms / (to < 0 ? 90 : 10)))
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
        if (spark > 0) {
            spark = spark < 0.03 ? 0 : spark * Math.exp(-ms / 110)
            busy = true
        }
        if (talking) {
            babble(ms, nowMs)
            busy = true
        }
        if (talking || stretch !== 0 || stretchSpeed !== 0) {
            // Springy on purpose: it goes past its size and comes back.
            for (var left = ms; left > 0; left -= 4) {
                var t = Math.min(4, left) / 1000
                stretchSpeed += (-stretch * 900 - stretchSpeed * 20) * t
                stretch += stretchSpeed * t
            }
            if (!talking && Math.abs(stretch) < 0.004 && Math.abs(stretchSpeed) < 0.1) stretch = stretchSpeed = 0
            busy = true
        }
        if (!busy && !typing) shown = false
        return busy
    }

    onTypingChanged: turn()
    onTalkingChanged: {
        mouth = word = 0
        sound = 300     // the balloon is still opening
        turn()
    }
    function turn() {
        if (!typing && !talking) {
            if (!resting) shown = false
        } else if (!shown) {
            leftUp = rightUp = home
            lean = squash = spark = stretch = stretchSpeed = 0
            speed = [0, 0]; hop = [false, false]
            if (Date.now() - lastHit > 2000) { rhythm = 0; wild = false }
            shown = true
        }
        wake(Date.now())
    }
    onRestingChanged: if (!typing && !talking && !resting) shown = false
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
    // One of the talking pictures; `who` is the paw it belongs to, if any.
    component Mouth: Layer {
        required property int index
        property string who
        readonly property bool here: status === Image.Ready
        onHereChanged: root.uttered += here ? 1 : -1
        Component.onDestruction: if (here) root.uttered--
        // Taller pictures (air for what jumps off its head), with the same floor.
        y: (body.paintedHeight - paintedHeight) / 2
        visible: root.speaking && index === root.mouth
        asynchronous: true
        source: root.voice + "/" + who + (index + 1) + ".svg"
    }
    component Paw: Item {
        id: paw
        property string side
        property int outward: 1
        property real raised: 0
        property real gone: 0
        readonly property var way: root.claps ? root.clap[outward > 0 ? 1 : 0] : null
        readonly property real unit: width / 360
        // The pose of the arm for this height, and what is left to it: a shoulder never leaves its place.
        readonly property real height_: raised * root.reach
        readonly property int pose: way ? 0 : Math.max(0, Math.min(root.poses - 1, Math.round(height_ / 0.13)))
        readonly property real rest: height_ - pose * 0.13
        width: root.drawnSize; height: root.drawnSize
        x: way ? gone * way.va[0] * unit : outward * rest * width * 0.034
        y: way ? gone * way.va[1] * unit : -rest * width * 0.157
        rotation: way ? 0 : outward * rest * 3
        transform: [Rotation {
            origin.x: paw.way ? paw.way.eje[0] * paw.unit : 0
            origin.y: paw.way ? figure.ground + (paw.way.eje[1] - 207) * paw.unit : 0
            angle: paw.way ? paw.gone * paw.way.va[2] : 0
        }, Scale {
            // The bounce of its syllables, that the others have in the body.
            readonly property real bounce: root.whole ? root.stretch : 0
            origin.x: paw.width * (0.5 + 0.24 * paw.outward)
            origin.y: figure.ground
            xScale: 1 - 0.6 * bounce
            yScale: 1 + bounce
        }]
        transformOrigin: Item.Bottom
        readonly property bool mute: !(root.whole && root.speaking)
        Repeater {
            model: root.poses
            Layer {
                required property int index
                visible: paw.mute && index === paw.pose
                asynchronous: root.asynchronous || index > 0  // not seen yet: they do not stop the bar
                source: root.art(paw.side + (index ? "-" + index : ""))
            }
        }
        Repeater {
            model: root.whole && root.talking ? root.mouths : 0
            Mouth { who: paw.side + "-" }
        }
    }

    Item {
        id: figure
        width: root.drawnSize; height: root.drawnSize
        anchors.horizontalCenter: parent.horizontalCenter
        visible: root.shown && !root.holding
        // Every layer has 92 units of its 360 below the bar's edge.
        readonly property real painted: body.paintedHeight
        readonly property real ground: (height + painted) / 2 - width * 92 / 360
        y: root.height - (height + painted) / 2 + width * 92 / 360
        Item {
            width: parent.width; height: parent.height
            transform: [Scale {
                origin.x: figure.width / 2
                origin.y: root.height - figure.y
                xScale: (1 + 0.02 * root.squash) * (1 - 0.6 * root.stretch)
                yScale: (1 - 0.05 * Math.min(2, root.maxLean / 3.5) * root.squash) * (1 + root.stretch)
            }, Rotation {
                origin.x: figure.width / 2
                origin.y: root.height - figure.y
                angle: root.lean + root.side * root.stretch * 22
            }]
            Layer { id: body; objectName: "keyboard-cat-body"; visible: !root.wild && !root.speaking; source: root.art("cuerpo") }
            Layer { visible: root.wild && !root.speaking; source: root.art("frenesi") }
            Repeater {
                model: root.talking ? root.mouths : 0
                Mouth { objectName: "keyboard-cat-mouth" }
            }
        }
        Paw { objectName: "keyboard-cat-paw-left"; side: "izquierda"; outward: -1; raised: root.leftUp; gone: root.leftGone }
        Paw { objectName: "keyboard-cat-paw-right"; side: "derecha"; raised: root.rightUp; gone: root.rightGone }
        Image {
            readonly property var at: root.claps ? root.clap[root.sparkSide].chispa : [0, 0]
            visible: root.claps && root.spark > 0
            source: root.claps ? root.art("chispa") : ""
            width: figure.width / 3; height: width
            sourceSize.width: root.imageSize / 3; sourceSize.height: root.imageSize / 3
            asynchronous: root.asynchronous
            x: at[0] * figure.width / 360 - width / 2
            y: figure.ground + (at[1] - 207) * figure.width / 360 - height / 2
            opacity: root.spark
            scale: 1.3 - 0.6 * root.spark
        }
    }
}
