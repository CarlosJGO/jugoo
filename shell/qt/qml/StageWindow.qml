import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0

// The bar's side of an act: the strip between the bar's icons and the window
// that is opening (which draws the rest of it). No input, and unmapped as soon
// as it ends.
Window {
    id: win
    objectName: "jugoo-qt-stage"
    title: "Jugoo Qt Stage"
    color: "transparent"
    transientParent: null
    flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
    visible: false
    LayerShell.Window.scope: "shell-qt-stage"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.screen: CenterApi.barScreen
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false
    LayerShell.Window.margins: CenterApi.trayMenuMargins(left, 0)

    readonly property var scene: Stage.scene
    property int left: 0
    property bool seen: false
    onSceneChanged: {
        if (!scene || scene.act.alone) { visible = false; return }
        var from = scene.from, panel = scene.panel
        var right = Math.min(screen ? screen.width : 1920, Math.ceil(Math.max(from.x, panel.x + panel.width) + 40))
        left = Math.max(0, Math.floor(Math.min(from.x, panel.x) - 40))
        width = right - left
        height = Math.max(1, scene.window.y)
        seen = false
        visible = true
        update()
    }
    onFrameSwapped: if (visible && scene && !seen) { seen = true; Stage.shown() }
    Loader {
        x: -win.left
        active: !!win.scene && !win.scene.act.alone
        source: active ? Qt.resolvedUrl("stage/acts/" + win.scene.act.file + ".qml") : ""
    }
}
