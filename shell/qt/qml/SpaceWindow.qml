import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0

// Over the whole screen while a workspace with its own animation opens or closes.
// Hyprland changes at once (jugoo_windowrules.lua says how); here is only what is
// seen meanwhile. No input, and unmapped as soon as it ends.
Window {
    id: win
    objectName: "jugoo-qt-space"
    title: "Jugoo Qt Space"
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

    readonly property var acts: ({scratch: claw, gaming: invaders, Musica: chord})
    property Item act: null         // the one being played
    property bool opening: false
    property bool seen: false       // it is on the screen: before, it would lose its start
    onFrameSwapped: if (visible && !seen) { seen = true; act.change(opening) }
    onVisibleChanged: if (!visible) act = null
    Timer { interval: 1500; running: win.visible; onTriggered: win.visible = false }
    Connections {
        target: CenterApi
        function onSpaceChanged(name, monitor, open) {
            var next = acts[name]
            if (!next || !next.moves) return
            opening = open
            if (visible && act !== next) {      // straight from one to another
                act.end()
                visible = false
            }
            if (visible) { if (seen) act.change(open); return }    // it changed its mind halfway
            act = next
            place = CenterApi.screenNamed(monitor)
            seen = false
            visible = true
            update()
        }
    }
    Claw {
        id: claw
        objectName: "claw"
        anchors.fill: parent
        paw: Stage.bar && Stage.bar.live.cat && Stage.bar.live.cat.paw || ""
        ray: Stage.bar && Stage.bar.live.cat && Stage.bar.live.cat.ray || ""
        opening: Stage.bar && Stage.bar.live.cat && Stage.bar.live.cat.opening || ""
        onMovesChanged: CenterApi.spacesReady(moves)
        Component.onCompleted: CenterApi.spacesReady(moves)
        onArrived: win.visible = false
        onGone: win.visible = false
    }
    Invaders {
        id: invaders
        objectName: "invaders"
        anchors.fill: parent
        onDark: CenterApi.spaceDark()
        onArrived: win.visible = false
        onGone: win.visible = false
    }
    Chord {
        id: chord
        objectName: "chord"
        anchors.fill: parent
        onDark: CenterApi.spaceDark()
        onArrived: win.visible = false
        onGone: win.visible = false
    }
}
