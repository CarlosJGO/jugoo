import QtQuick
import theme 1.0

// Beside the cat, while the timer or the stopwatch counts with its window
// closed (a click outside sends it here). It reads runtime/crono.py through
// CenterApi.crono, which says each second once: nothing ticks in QML. A click
// opens the window again, on the clock that is counting.
// No ToolTip: in a bar this short it covers the chip and eats the click.
Item {
    id: root
    objectName: "bar-crono"
    property var bar
    property var crono: null
    property real factor: 1
    readonly property var timer: crono ? crono.timer : null
    readonly property var watch: crono ? crono.stopwatch : null
    readonly property bool timing: !!timer && timer.running
    readonly property bool watching: !!watch && watch.running
    readonly property bool shown: !!crono && !crono.windowVisible && (timing || watching)
    readonly property int timerSec: timer ? timer.seconds : 0
    readonly property int watchSec: watch ? watch.seconds : 0

    visible: width > 0
    width: shown ? chip.width + 10 : 0
    height: 40
    clip: true
    Behavior on width { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(220); easing.type: Easing.OutCubic } }

    function clock(total) {
        var h = Math.floor(total / 3600), m = Math.floor(total % 3600 / 60), s = total % 60
        function two(n) { return (n < 10 ? "0" : "") + n }
        return h ? h + ":" + two(m) + ":" + two(s) : two(m) + ":" + two(s)
    }
    function summary() {
        var parts = []
        if (timing) parts.push("Temporizador: quedan " + clock(timerSec))
        if (watching) parts.push("Cronómetro: " + clock(watchSec))
        return parts.join(" · ") + " · clic: abrir"
    }

    Halo { anchors.fill: parent; tint: root.timing && root.timerSec <= 10 ? Theme.c("warning") : Theme.c("primary"); glow: hover.hovered ? 0.5 : 0.2 }
    Row {
        id: chip
        anchors.centerIn: parent
        spacing: 8
        scale: tap.pressed ? 0.92 : 1
        opacity: root.shown ? 1 : 0
        Behavior on scale { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(120) } }
        Behavior on opacity { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(180) } }

        // Timer: the ring of the window, small, emptying with the time.
        Row {
            visible: root.timing
            spacing: 4
            anchors.verticalCenter: parent.verticalCenter
            Item {
                anchors.verticalCenter: parent.verticalCenter
                width: 15; height: 15
                Rectangle {
                    anchors.fill: parent; radius: width / 2
                    color: "transparent"; border.width: 2; border.color: Qt.alpha(Theme.c("text_muted"), 0.3)
                }
                Canvas {
                    id: ring
                    anchors.fill: parent
                    readonly property real remaining: root.timer && root.timer.total > 0 ? root.timerSec / root.timer.total : 0
                    readonly property color ink: root.timerSec <= 10 ? Theme.c("warning") : Theme.c("accent")
                    onRemainingChanged: requestPaint()
                    onInkChanged: requestPaint()
                    onPaint: {
                        var ctx = getContext("2d")
                        ctx.reset()
                        ctx.strokeStyle = ink
                        ctx.lineWidth = 2
                        ctx.lineCap = "round"
                        ctx.beginPath()
                        ctx.arc(width / 2, height / 2, width / 2 - 1, -Math.PI / 2 + 2 * Math.PI * (1 - remaining), 1.5 * Math.PI)
                        ctx.stroke()
                    }
                }
            }
            Text {
                objectName: "bar-crono-timer"
                anchors.verticalCenter: parent.verticalCenter
                text: root.clock(root.timerSec)
                color: root.timerSec <= 10 ? Theme.c("warning") : Theme.c("text")
                font.pixelSize: 12; font.weight: Font.DemiBold; font.features: {"tnum": 1}
            }
        }

        // Stopwatch: a small dial whose hand moves with the seconds.
        Row {
            visible: root.watching
            spacing: 4
            anchors.verticalCenter: parent.verticalCenter
            Item {
                anchors.verticalCenter: parent.verticalCenter
                width: 15; height: 16
                Rectangle { x: 5.5; y: 0; width: 4; height: 2; radius: 1; color: Theme.c("primary") }
                Rectangle {
                    id: dial
                    x: 0; y: 2; width: 15; height: 14; radius: 7
                    color: "transparent"; border.width: 1.5; border.color: Theme.c("primary")
                    Rectangle {
                        x: dial.width / 2 - width / 2; y: dial.height / 2 - height
                        width: 1.5; height: 5; radius: 1
                        color: Theme.c("primary")
                        transformOrigin: Item.Bottom
                        rotation: (root.watchSec % 60) * 6
                    }
                }
            }
            Text {
                objectName: "bar-crono-stopwatch"
                anchors.verticalCenter: parent.verticalCenter
                text: root.clock(root.watchSec); color: Theme.c("text")
                font.pixelSize: 12; font.weight: Font.DemiBold; font.features: {"tnum": 1}
            }
        }
    }
    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    // The window opens under the chip, on the clock that is counting.
    function open() {
        if (!root.bar || !root.shown) return
        root.crono.mode = root.timing ? "timer" : "stopwatch"
        root.bar.send("click", "crono", 1, root.bar.itemRect(root), {})
    }
    TapHandler { id: tap; onTapped: root.open() }
    Accessible.role: Accessible.Button
    Accessible.name: shown ? summary() : ""
}
