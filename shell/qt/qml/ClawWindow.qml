import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0

// Over the whole screen while the scratch workspace opens or closes. Hyprland
// changes at once and fades it (jugoo_windowrules.lua); here is only what is
// seen meanwhile. No input, and unmapped as soon as it ends.
Window {
    id: win
    objectName: "jugoo-qt-claw"
    title: "Jugoo Qt Claw"
    color: "transparent"
    transientParent: null
    flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
    visible: false
    width: screen ? screen.width : 1920
    height: screen ? screen.height : 1080
    property var place: CenterApi.barScreen
    LayerShell.Window.scope: "shell-qt-claw"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.screen: win.place
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight | LayerShell.Window.AnchorBottom
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false

    property bool seen: false       // it is on the screen: before, it would lose its start
    property bool opening: false
    function go() { opening ? claw.arrive() : claw.leave() }
    onFrameSwapped: if (visible && !seen) { seen = true; go() }
    Timer { interval: 1500; running: win.visible; onTriggered: win.visible = false }
    Connections {
        target: CenterApi
        function onSpecialChanged(name, monitor, open) {
            if (name !== "scratch" || !claw.moves) return
            win.opening = open
            if (win.visible) { if (win.seen) win.go(); return }    // it changed its mind halfway
            win.place = CenterApi.screenNamed(monitor)
            win.seen = false
            win.visible = true
            win.update()
        }
    }
    Claw {
        id: claw
        objectName: "claw"
        anchors.fill: parent
        paw: Stage.bar && Stage.bar.live.cat && Stage.bar.live.cat.paw || ""
        onMovesChanged: CenterApi.clawReady(moves)
        Component.onCompleted: CenterApi.clawReady(moves)
        onArrived: win.visible = false
        onGone: win.visible = false
    }
}
