import QtQuick
import Jugoo.Center 1.0
import theme 1.0

// Two digits that turn like a roulette (drag, flick or mouse wheel) and swing
// when a second hits them.
Item {
    id: root
    property int value: 0          // what the clock says
    property int count: 60         // the wheel goes from 0 to count - 1
    property string unit: ""
    property bool selected: false
    property color ink: Theme.c("text")
    property int rowHeight: 52
    readonly property bool turning: mouse.dragging || spin.running
    signal grabbed()
    signal edited(int value)
    signal released()
    signal picked()

    // Where the wheel is, in digits. Not wrapped while it turns.
    property real position: 0
    property int detent: 0
    // 0: only the current digits. 1: also the ones above and below.
    property real reveal: turning || mouse.containsMouse ? 1 : 0
    Behavior on reveal { NumberAnimation { duration: Theme.duration(160); easing.type: Easing.OutCubic } }

    function wrap(n) { return ((n % count) + count) % count }
    function rest() { position = value; detent = value }
    onValueChanged: if (!turning) rest()
    Component.onCompleted: { rest(); struck = value }

    onPositionChanged: {
        if (!turning || Math.round(position) === detent) return
        detent = Math.round(position)
        CronoApi.detent()
        edited(wrap(detent))
    }

    function roll(target, duration) {
        spin.stop()
        spin.from = position; spin.to = target; spin.duration = Theme.duration(duration)
        spin.start()
    }
    NumberAnimation {
        id: spin
        target: root; property: "position"; easing.type: Easing.OutCubic
        onFinished: { root.edited(root.wrap(Math.round(root.position))); root.rest(); root.released() }
    }

    // ── the hit ──
    property int struck: 0
    property real force: 0
    property real swing: 1          // 0 → 1 while it calms down
    readonly property real angle: force * Math.exp(-4.2 * swing) * Math.sin(swing * Math.PI * 5) * (1 - swing)
    // Digits that change take the whole blow; the others only shake with it.
    function hit(side) {
        var changed = value !== struck
        struck = value
        if (turning) return
        force = side * (changed ? 34 : 9)
        shake.restart()
    }
    NumberAnimation { id: shake; target: root; property: "swing"; from: 0; to: 1; duration: Math.min(800, Theme.duration(650)) }

    Rectangle {
        anchors.centerIn: parent
        width: parent.width; height: root.rowHeight + 6
        radius: Theme.r(12)
        color: Theme.c("primary")
        opacity: root.selected ? 0.16 : mouse.containsMouse ? 0.08 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.duration(140) } }
    }
    Item {
        id: digits
        anchors.fill: parent
        clip: root.reveal > 0
        // Hung from above, so the blow makes it swing like a sign.
        transform: Rotation { origin.x: digits.width / 2; origin.y: digits.height / 2 - root.rowHeight * 0.6; angle: root.angle }
        Repeater {
            model: 5
            Text {
                required property int index
                readonly property int row: Math.round(root.position) + index - 2
                readonly property real away: Math.abs(row - root.position)
                width: digits.width
                height: root.rowHeight
                y: digits.height / 2 - height / 2 + (row - root.position) * root.rowHeight
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: String(root.wrap(row)).padStart(2, "0")
                color: root.ink
                font.pixelSize: 46; font.weight: Font.DemiBold
                font.features: ({ "tnum": 1 })
                scale: 1 - Math.min(1, away) * 0.35
                opacity: Math.max(0, 1 - away * 0.72) * (away <= 0.5 ? 1 : root.reveal)
                visible: opacity > 0.01
            }
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        preventStealing: true
        cursorShape: Qt.SizeVerCursor
        property bool dragging: false
        property real startY: 0
        property real startPosition: 0
        property real lastY: 0
        property real lastTime: 0
        property real speed: 0      // digits per ms
        onPressed: event => {
            root.picked()
            startY = lastY = event.y; lastTime = Date.now(); speed = 0
            if (spin.running) { spin.stop(); dragging = true }
            startPosition = root.position
        }
        onPositionChanged: event => {
            if (!pressed) return
            if (!dragging) {
                if (Math.abs(event.y - startY) < 5) return
                dragging = true
                startY = event.y
                root.grabbed()
            }
            var now = Date.now(), elapsed = Math.max(1, now - lastTime)
            speed = 0.6 * (lastY - event.y) / root.rowHeight / elapsed + 0.4 * speed
            lastY = event.y; lastTime = now
            root.position = startPosition + (startY - event.y) / root.rowHeight
        }
        onReleased: finish()
        onCanceled: finish()
        function finish() {
            if (!dragging) return
            // A flick keeps turning, like a real wheel; holding still stops it.
            var throwBy = Date.now() - lastTime > 80 ? 0 : speed * 260
            var target = Math.round(root.position + Math.max(-30, Math.min(30, throwBy)))
            root.roll(target, 220 + Math.min(900, Math.abs(target - root.position) * 60))
            dragging = false
        }
        property real notches: 0
        onWheel: event => {
            notches += event.angleDelta.y / 120
            var steps = Math.trunc(notches)
            if (!steps) return
            notches -= steps
            root.step(steps)
        }
    }
    // Mouse wheel and arrow keys: up is more.
    function step(steps) {
        if (mouse.dragging) return
        if (!spin.running) grabbed()
        roll((spin.running ? spin.to : Math.round(position)) + steps, 160)
    }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.bottom
        text: root.unit
        color: root.selected ? Theme.c("primary") : Theme.c("text_muted")
        font.pixelSize: 11
    }
    Accessible.role: Accessible.SpinBox
    Accessible.name: root.unit + ": " + root.value
}
