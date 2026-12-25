import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0

// Over the whole screen while windows come from or go to the minimized ones, or
// that workspace opens or closes: one capsule for each window. Hyprland says
// which and where (jugoo_windowrules.lua) and hides the ones that arrive until
// their capsule opens. No input, and unmapped as soon as they end.
Window {
    id: win
    objectName: "jugoo-qt-capsules"
    title: "Jugoo Qt Capsules"
    color: "transparent"
    transientParent: null
    flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
    visible: false
    width: screen ? screen.width : 1920
    height: screen ? screen.height : 1080
    property var place: CenterApi.barScreen
    LayerShell.Window.scope: "shell-qt-space"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.screen: win.place
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight | LayerShell.Window.AnchorBottom
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false

    property bool seen: false       // on the screen: before, they would lose their start
    readonly property int count: flock.count
    onFrameSwapped: if (visible && !seen) seen = true
    onVisibleChanged: if (!visible) { flock.clear(); seen = false }
    Timer { interval: 2000; running: win.visible; onTriggered: win.visible = false }

    ListModel { id: flock }
    function local(r) { return r ? {x: r[0] - win.place.geometry.x, y: r[1] - win.place.geometry.y, width: r[2], height: r[3]} : null }
    function find(address) {
        for (var i = 0; i < flock.count; ++i) if (flock.get(i).address === address) return i
        return -1
    }
    function jumping() {
        for (var i = 0; i < balls.count; ++i) { var ball = balls.itemAt(i); if (ball && ball.from && ball.to) return true }
        return false
    }
    function sweep() {      // several can end at once
        for (var i = flock.count - 1; i >= 0; --i) if (balls.itemAt(i) && balls.itemAt(i).done) flock.remove(i)
        if (!flock.count) visible = false
    }
    Connections {
        target: CenterApi
        function onCapsulesMoved(monitor, moves) {
            if (!Theme.animations || Theme.animMs <= 0) return
            var next = CenterApi.screenNamed(monitor), list = JSON.parse(moves)
            if (visible && place !== next) visible = false
            place = next
            var strip = Stage.bar && Stage.bar.visible && Stage.bar.screen.name === next.name ? Stage.actors.workspace : null
            var berth = strip ? strip.berth("special:minimizados") : null
            var gap = Math.min(list[0].from ? 25 : 45, 200 / list.length)
            // While one goes back to its place, the others only make way for it.
            var aside = jumping()
            list.forEach(function(move, i) {
                var old = find(move.address), was = null
                if (old >= 0) {     // it changed its mind halfway
                    was = balls.itemAt(old).pose()
                    flock.remove(old)
                }
                flock.append({address: move.address, plan: JSON.stringify({
                    from: was ? was.box : local(move.from), to: local(move.to), held: was && was.box ? was.gape : aside ? 0.35 : 1,
                    start: was ? {x: was.x, y: was.y} : null, berth: berth || {x: width / 2, y: -40},
                    ink: strip && strip.inkOf("special:minimizados") || "", icon: strip && strip.iconOf(move.address) || "", wait: Math.round(was || aside ? 0 : i * gap)})})
            })
            if (flock.count) { visible = true; update() }
        }
    }
    Repeater {
        id: balls
        model: flock
        Capsule {
            id: capsule
            objectName: "capsule:" + address
            required property string address
            required property string plan
            readonly property var way: JSON.parse(plan)
            anchors.fill: parent
            z: from && to ? 1 : 0
            from: way.from; to: way.to; held: way.held; wait: way.wait
            start: way.start; berth: Qt.point(way.berth.x, way.berth.y)
            ink: way.ink || "#F5C76B"
            icon: way.icon || "image://themeIcon/application-x-executable"
            property bool done: false
            readonly property bool ready: win.seen
            onReadyChanged: if (ready) arrive()
            Component.onCompleted: if (ready) arrive()
            onLanded: CenterApi.capsuleOpened(address)
            onArrived: {
                if (!to && Stage.actors.workspace) Stage.actors.workspace.caught("special:minimizados")
                done = true
                Qt.callLater(win.sweep)
            }
        }
    }
}
