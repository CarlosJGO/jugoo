import QtQuick
import theme 1.0

Item {
    id: root
    property url source
    property bool typing: false
    // Folder of the typing layers (CatPaws), for the cats that have them.
    property url layers
    property var clap: []  // its other self types clapping (CatPaws)
    // Folder of its talking bodies while it speaks, and how many there are (CatPaws).
    property url talk
    property int mouths: 0
    property var utter: (mouth, ms, strong, last) => {}  // its voice (CatPaws)
    property real talkUntil: 0
    property real lean: 3.5  // degrees towards the paw that strikes
    property real reach: 1  // how far its paws rise, compared to the others
    property int poses: 1  // drawings of each arm (CatPaws)
    property bool whole: false  // each paw is a whole character (CatPaws)
    // Folder of a state made of loose pieces (CatRig) while it plays, how it moves
    // and how long a lap is. The frames of that state are not used.
    property url rig
    property var sceneOf: folder => ""
    // Frames of the trick a cat changes shape with, from its folder (CatSwap).
    property var trickOf: folder => []
    property int rigMs: 0
    property bool rigSmooth: false
    // Something small always moves while it has nothing to do (CatLife), if anybody sees it.
    property bool alive: false
    readonly property bool resting: /\/(idle|otra)\//.test(String(source))
    readonly property bool rigged: rigging.shown && !typing && String(talk) === ""
    readonly property bool layered: paws.active && paws.item.shown && !paws.item.holding
    function hear(left, right, hit) { if (paws.active) paws.item.hear([left, right], hit, Date.now()) }
    // Part of a typing frame above the bar floor (each cat sends its own).
    property real floor: 207 / 299
    property real imageSize: 51
    // Outside the bar (the orbits) nothing may stop a frame while it loads.
    property bool asynchronous: false
    readonly property bool loaded: paws.active && paws.item.loaded
    readonly property bool rigReady: String(rig) !== "" && rigging.complete
    // The frames look to the right.
    property bool mirrored: false
    // Visible height of this cat's tallest frame, in widths: a tall cat shrinks
    // to fit a short bar, by the same amount in every state.
    property real tall: 207 / 360
    readonly property real drawnSize: Math.min(imageSize, height > 0 ? height / tall : imageSize)
    // Music sway: the same bar levels the spectrum draws (bar.spectrum), so no
    // second audio capture. With a known beat the cat reaches one side on each
    // beat and bounces there, at 30 fps: a running Animation would make the
    // whole bar render at 60. Without a clear beat it follows the volume and
    // moves only on spectrum frames.
    property var levels: []
    property bool dance: false
    property real maxAngle: 5
    property real pivot: 2.5  // how far down it leans from, in heights
    // How far out of its width the dance takes it, at most: the lean, from its
    // pivot, and the bounce.
    readonly property real swing: height * pivot * Math.sin(maxAngle * Math.PI / 180) + width * 0.03
    // A silence shorter than this (between songs, a break) does not stop it.
    property int holdMs: 2500
    // [epoch ms of an even beat, ms between beats]; empty when there is none.
    property var beat: []
    readonly property bool hasBeat: !!beat && beat.length === 2 && beat[1] > 0
    property bool swaying: false
    property real loudMs: -100000
    property real bounce: 0
    property real danceAngle: 0
    property int danceSide: 1
    property real danceAverage: 0
    property real lastBeatMs: -100000
    width: imageSize
    clip: !swap.running     // the smoke spreads a little further

    // Bass weighs double: the beat lives there.
    function energy(bars) {
        if (!bars || !bars.length) return 0
        var low = Math.max(1, Math.round(bars.length * 0.4))
        var sum = 0, weight = 0
        for (var i = 0; i < bars.length; ++i) {
            var w = i < low ? 2 : 1
            sum += Math.max(0, Math.min(1, Number(bars[i]) || 0)) * w
            weight += w
        }
        return sum / weight
    }
    // One spectrum frame -> target angle. The side flips on each beat (or
    // after a long stretch without one); the lean grows with the volume.
    function feed(bars, nowMs) {
        var level = energy(bars)
        if (!dance) {
            rest()
            return danceAngle
        }
        if (level >= 0.03) loudMs = nowMs
        swaying = hasBeat && nowMs - loudMs < holdMs
        idle.restart()
        if (swaying) return danceAngle
        bounce = 0
        var target = 0
        if (level >= 0.03) {
            danceAverage += (level - danceAverage) * 0.15
            var since = nowMs - lastBeatMs
            if ((level > danceAverage * 1.18 + 0.02 && since > 220) || since > 900) {
                danceSide = -danceSide
                lastBeatMs = nowMs
            }
            target = danceSide * maxAngle * (0.35 + 0.65 * Math.min(1, level * 1.8))
        } else danceAverage = level
        // Half way per frame: smooth at the spectrum's own rate, back home in
        // a few frames once the music fades.
        var next = danceAngle + (target - danceAngle) * 0.6
        danceAngle = Math.abs(next) < 0.3 && target === 0 ? 0 : Math.round(next * 20) / 20
        return danceAngle
    }
    // The sway peaks exactly on the beat, so it is never late.
    function step(nowMs) {
        var period = beat[1]
        var beats = (nowMs - beat[0]) / period
        var gap = maxAngle * Math.cos(Math.PI * beats) - danceAngle
        // Far from its place (another song, a new beat): glide there.
        danceAngle += gap * (Math.abs(gap) > maxAngle / 2 ? 0.25 : 0.8)
        // Down in the last 60 ms before the beat, back up after it.
        var after = (beats - Math.floor(beats)) * period
        var before = period - after
        bounce = Math.max(before < 60 ? 1 - before / 60 : 0, Math.exp(-after / 110))
        return danceAngle
    }
    function rest() {
        idle.stop()
        swaying = false
        danceAverage = 0
        if (danceAngle !== 0 || bounce !== 0) settle.restart()
    }
    onLevelsChanged: feed(levels, Date.now())
    onDanceChanged: if (dance) settle.stop(); else rest()
    // No frames for a while (player closed, stream cut): back home. Changing
    // song restarts the capture and leaves a shorter gap than this.
    Timer { id: idle; interval: root.holdMs; onTriggered: root.rest() }
    Timer {
        id: swayer
        interval: 33; repeat: true
        running: root.swaying && root.hasBeat && root.dance
        onTriggered: {
            var now = Date.now()
            root.step(now)
            if (rigging.shown) rigging.step(now)    // both in the same frame
        }
    }
    ParallelAnimation {
        id: settle
        NumberAnimation { target: root; property: "danceAngle"; to: 0; duration: 260; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "bounce"; to: 0; duration: 160 }
    }

    transform: [Scale {
        objectName: "keyboard-cat-bounce"
        origin.x: root.width / 2
        origin.y: root.height
        xScale: 1 + 0.05 * root.bounce * swap.dance
        yScale: 1 - 0.1 * root.bounce * swap.dance
    }, Rotation {
        id: sway
        objectName: "keyboard-cat-sway"
        // Pivot well below the cat: a few degrees draw a very flat arc.
        origin.x: root.width / 2
        origin.y: root.height * root.pivot
        angle: root.danceAngle * swap.dance
    }, Scale {
        origin.x: root.width / 2
        origin.y: root.height
        xScale: 2 - swap.landing
        yScale: swap.landing
    }]

    // A sprite from another cat folder is another cat: one takes over from the
    // other (CatSwap), instead of a sudden swap.
    property url shownSource: ""
    property real shownFactor: 1
    function dressOf(url) {  // <cat>/<state>/<frame>, or <cat>/fluido/<state>
        return String(url).split("/").slice(0, -2).join("/")
    }
    // In other clothes (<cat>/trajes/<name>) it is still the same one.
    function catOf(url) { return dressOf(url).replace(/\/trajes\/[^/]+$/, "") }
    onSourceChanged: {
        var old = String(shownSource)
        if (old !== "" && String(source) !== "" && catOf(source) !== catOf(old) && Theme.animations)
            swap.play(old, shownFactor, trickOf(dressOf(old)), trickOf(dressOf(source)))
        shownSource = source
        leaveRig()
        shownFactor = typing ? floor : 1
    }
    onTypingChanged: shownFactor = typing ? floor : 1

    // The folder stays while it goes back to the resting pose.
    onRigChanged: if (String(rig) !== "") {
        if (String(rigging.folder) !== String(rig)) {
            rigging.scene = ""
            rigging.folder = rig
            rigging.scene = sceneOf(rig)
        }
        rigging.running = true
    } else {
        rigging.running = false
        leaveRig()
    }
    // Only the same cat goes back to its resting pose; anything else cuts in.
    function leaveRig() { if (!resting || catOf(rigging.folder) !== catOf(source)) rigging.cut() }
    Item {
        id: figure
        anchors.fill: parent
        Image {
            id: picture
            objectName: "keyboard-cat-picture"
            visible: !root.layered && !root.rigged && !swap.covering
            width: root.drawnSize; height: root.drawnSize
            anchors.horizontalCenter: parent.horizontalCenter
            // The files preserve their original panoramic proportions. Account
            // for Qt's internal letterbox before aligning the actual painted paw.
            y: root.height - (height - paintedHeight) / 2
                           - paintedHeight * (root.typing ? root.floor : 1)
            transformOrigin: Item.Bottom
            source: root.source
            asynchronous: root.asynchronous
            mirror: root.mirrored
            sourceSize.width: root.imageSize * 2
            sourceSize.height: root.imageSize * 2
            fillMode: Image.PreserveAspectFit
        }
        CatRig {
            id: rigging
            objectName: "keyboard-cat-rig"
            anchors.fill: parent
            visible: root.rigged && !swap.covering
            asynchronous: root.asynchronous
            drawnSize: root.drawnSize
            lap: root.rigMs
            beat: root.hasBeat ? root.beat : []
            driven: swayer.running
            // Short gestures with fast hands: at every frame, like a walk.
            smooth: root.rigSmooth || /\/(caricia|saludar|otra_caricia|volver|cambio)$/.test(String(folder))
            mirrored: root.mirrored
        }
        Loader {
            id: paws
            objectName: "keyboard-cat-paws"
            anchors.fill: parent
            visible: !swap.covering
            active: String(root.layers) !== ""
            sourceComponent: CatPaws {
                folder: root.layers
                clap: root.clap
                voice: root.talk
                mouths: root.mouths
                utter: root.utter
                until: root.talkUntil
                typing: root.typing
                resting: root.resting
                drawnSize: root.drawnSize
                imageSize: Math.round(root.imageSize * 2)
                asynchronous: root.asynchronous
                maxLean: root.lean
                reach: root.reach
                poses: root.poses
                whole: root.whole
            }
        }
    }
    CatLife {
        objectName: "keyboard-cat-life"
        anchors.fill: parent
        target: figure
        cat: root.source
        drawnSize: root.drawnSize
        visible: !swap.running
        wanted: root.alive && Theme.animations && root.resting && !root.typing && String(root.talk) === "" && String(root.rig) === "" && !rigging.shown
    }
    CatSwap {
        id: swap
        objectName: "keyboard-cat-swap"
        anchors.fill: parent
        size: root.drawnSize
    }
}
