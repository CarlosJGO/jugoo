import QtQuick
import QtQuick.Controls
import QtQuick.Shapes
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "../components"

// The cat speaking (QtAssistant): a balloon whose tail comes out from under it and
// goes with it if it walks. First the three dots of who is about to say
// something, and that same balloon grows until the message fits. It never takes
// the keyboard, goes away by itself, waits while the pointer moves over it and a click sends it away (or
// is its "default" action, if it has one). Its actions are buttons at the bottom.
Window {
    id: root
    objectName: "jugoo-qt-cat-speech"
    title: "Jugoo Qt Cat Speech"
    property real center: 0         // of the cat, in px of the screen
    property int below: 0           // lower edge of the bar
    property bool tailed: true      // no cat, no tail
    property var state: ({})

    readonly property int tail: tailed ? 10 : 0
    readonly property int pad: 14
    readonly property var actions: state.actions || []
    readonly property real most: (state.width || 420) - 2 * pad - 2
    // A choice, or two that do not fit side by side: one under the other.
    readonly property bool listed: actions.length > 2 || keyRow.inRow > most
    readonly property int keyTall: actions.some(function(a) { return !!a.image_url }) ? 46 : 30
    readonly property real keys: actions.length ? keyRow.implicitHeight + 8 : 0
    readonly property real footer: (foot.text ? foot.implicitHeight + 6 : 0) + keys + (picture.height ? picture.height + 8 : 0)
    readonly property int left: Math.round(Math.max(4, Math.min((screen ? screen.width : 1920) - width - 4, center - width / 2)))
    readonly property int tall: Math.min(state.max_height || 420, Math.min(state.message_max || 300, Math.ceil(message.implicitHeight)) + Math.ceil(footer) + 2 * pad - 4)
    width: Math.max(90, Math.min(state.width || 420, Math.ceil(Math.max(message.implicitWidth, foot.implicitWidth, listed ? keyRow.widest : keyRow.inRow, picture.width)) + 2 * pad + 2))
    height: tall + tail
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
    transientParent: null
    visible: false
    LayerShell.Window.scope: "shell-assistant"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.screen: CenterApi.barScreen
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    LayerShell.Window.margins: CenterApi.trayMenuMargins(left, Math.max(0, below) + 1)
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false
    // As in the bar: the new margin travels with the next frame.
    onLeftChanged: update()
    onBelowChanged: update()

    function reload() {
        var next = JSON.parse(CenterApi.assistantJson || "{}")
        if (!next.visible) {    // it keeps what it said while it goes
            if (visible && !say.leaving) say.leave()
            return
        }
        var other = !visible || say.leaving || next.id !== state.id
        state = next
        if (!other) return
        scroll.contentY = 0
        say.arrive()
        visible = true
        hover.settled = false
        if (held) hold(false)
    }
    // A pointer that was already there does not hold it: only one that comes to it.
    property bool held: false
    function hold(on) { held = on; tell("hover", on) }
    function tell(kind, inside, action) { if (visible && !say.leaving) CenterApi.toastEvent(state.id, kind, inside, action || "") }
    function tapped() { tell(actions.some(function(a) { return a.key === "default" }) ? "activate" : "close", false) }
    Connections { target: CenterApi; function onAssistantJsonChanged() { root.reload() } }
    Component.onCompleted: reload()

    // Only the balloon gets the mouse, not the sides of its tail.
    function applyRegion() { CenterApi.setInputRegion(root, [Qt.rect(0, tail, width, tall)]) }
    onVisibleChanged: if (visible) applyRegion()
    onHeightChanged: applyRegion()
    onWidthChanged: applyRegion()

    Solo {
        id: say
        objectName: "say"
        ms: 560; msOut: 320
        onGone: root.visible = false
    }
    Item {
        id: balloon
        objectName: "cat-speech-balloon"
        readonly property real pop: Stage.spring(Stage.part(say.t, 0, 0.18))
        readonly property real open: Stage.part(say.t, 0.45, 1)
        readonly property real corner: Math.min(Stage.mix(16, Theme.r(16), open), width / 2, height / 2)
        // Where the tail ends: under the cat, also when the edge of the screen pushes the balloon aside.
        readonly property real tip: Math.max(20, Math.min(root.width - 20, root.center - root.left))
        width: Math.min(root.width, Stage.mix(62 * pop, root.width, Stage.soft(open)))
        height: Math.max(0, Math.min(root.tall, Stage.mix(32 * pop, root.tall, Stage.wave(open))))
        x: Math.max(0, Math.min(root.width - width, tip - width / 2))
        y: root.tail
        visible: say.t > 0
        HoverHandler {
            id: hover
            property bool settled: false
            property point start
            onHoveredChanged: { settled = false; if (!hovered && root.held) root.hold(false) }
            onPointChanged: {
                var at = point.scenePosition
                if (!hovered || root.held) return
                if (!settled) { start = Qt.point(at.x, at.y); settled = true }
                else if (Math.abs(at.x - start.x) + Math.abs(at.y - start.y) > 4) root.hold(true)
            }
        }
        TapHandler { onTapped: root.tapped() }
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: 1; strokeColor: Theme.c("accent"); fillColor: Theme.c("surface_alt")
                joinStyle: ShapePath.RoundJoin
                PathSvg {
                    path: {
                        var l = 0.5, t = 0.5, r = balloon.width - 0.5, b = balloon.height - 0.5, c = Math.max(0, balloon.corner - 0.5)
                        var arc = "A" + c + " " + c + " 0 0 1 "
                        var at = balloon.tip - balloon.x, half = Math.max(0, Math.min(8, at - l - c, r - c - at))
                        var up = root.tail ? "L" + (at - half) + " " + t + " L" + at + " " + (0.5 - root.tail * Math.min(1, balloon.pop)) + " L" + (at + half) + " " + t : ""
                        return "M" + (l + c) + " " + t + up + " L" + (r - c) + " " + t + arc + r + " " + (t + c)
                            + " L" + r + " " + (b - c) + arc + (r - c) + " " + b + " L" + (l + c) + " " + b + arc + l + " " + (b - c)
                            + " L" + l + " " + (t + c) + arc + (l + c) + " " + t + " Z"
                    }
                }
            }
        }
        Repeater {
            model: 3
            Rectangle {
                required property int index
                readonly property real beat: Stage.part(say.t, 0.12 + 0.08 * index, 0.32 + 0.08 * index)
                visible: say.busy
                width: 8; height: 8; radius: 4
                x: balloon.width / 2 - 4 + (index - 1) * 14
                y: 12 - 7 * Math.sin(Math.PI * beat)
                scale: balloon.pop
                color: Theme.c("accent"); opacity: 1 - Stage.part(say.t, 0.48, 0.66)
            }
        }
        // The words do not move while the balloon opens over them.
        Item {
            anchors.fill: parent
            clip: true
            opacity: Stage.part(say.t, 0.6, 0.95)
            Item {
                x: root.pad - balloon.x; y: root.pad - 2
                width: root.width - 2 * root.pad; height: root.tall - 2 * root.pad + 4
                Flickable {
                    id: scroll
                    objectName: "assistant-scroll"
                    width: parent.width + 8; height: parent.height - root.footer    // its bar goes in the margin
                    contentHeight: message.implicitHeight
                    clip: true
                    interactive: contentHeight > height + 1
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { policy: scroll.interactive ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff }
                    Label {
                        id: message
                        objectName: "assistant-message"
                        width: scroll.width - 8
                        text: root.state.text || ""; textFormat: Text.PlainText; wrapMode: Text.Wrap
                        color: Theme.c("text"); font.pixelSize: 13; lineHeight: 1.15
                        // A message that scrolls keeps the clicks from the balloon.
                        TapHandler { enabled: scroll.interactive; onTapped: root.tapped() }
                    }
                }
                Image {
                    id: picture
                    objectName: "assistant-picture"
                    readonly property real fit: status === Image.Ready
                        ? Math.min(1, root.most / implicitWidth, 200 / implicitHeight) : 0
                    y: scroll.height + 8
                    width: Math.round(implicitWidth * fit); height: Math.round(implicitHeight * fit)
                    sourceSize: Qt.size(784, 400)   // twice what is shown, for scaled screens
                    source: root.state.image_url || ""
                    asynchronous: true; cache: false
                }
                Label {
                    id: foot
                    objectName: "assistant-subtitle"
                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: root.keys }
                    text: root.state.subtitle || ""; textFormat: Text.PlainText; elide: Text.ElideRight
                    color: Theme.c("text_muted"); font.pixelSize: 10
                }
                Grid {
                    id: keyRow
                    anchors { right: parent.right; bottom: parent.bottom }
                    readonly property var naturals: {
                        var all = []
                        for (var i = 0; i < choices.count; i++) { var b = choices.itemAt(i); if (b) all.push(Math.ceil(b.natural)) }
                        return all
                    }
                    readonly property real inRow: naturals.reduce(function(sum, w) { return sum + w }, Math.max(0, naturals.length - 1) * columnSpacing)
                    readonly property real widest: Math.max.apply(null, [0].concat(naturals))
                    columns: root.listed ? 1 : 2
                    columnSpacing: 6; rowSpacing: 4
                    Repeater {
                        id: choices
                        model: root.actions
                        ThemedButton {
                            required property var modelData
                            objectName: "assistant-action-" + modelData.key
                            text: modelData.label
                            wraps: root.listed
                            implicitHeight: Math.max(root.keyTall, textTall + 12)
                            picture: modelData.image_url || ""
                            width: root.listed ? keyRow.parent.width : natural
                            primary: modelData.key === "default"
                            focusPolicy: Qt.NoFocus
                            onClicked: root.tell("action", false, modelData.key)
                        }
                    }
                }
            }
        }
    }
}
