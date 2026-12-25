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
        var from = scene.from, panel = scene.panel, whole = !!scene.act.whole
        var right = Math.min(screen ? screen.width : 1920, Math.ceil(Math.max(from.x, panel.x + panel.width) + (whole ? 150 : 40)))
        left = Math.max(0, Math.floor(Math.min(from.x, panel.x) - (whole ? 150 : 40)))
        width = right - left
        height = whole ? Math.ceil(from.y + 230) : Math.max(1, scene.window.y)
        seen = false
        visible = true
        update()
    }
    onFrameSwapped: if (visible && scene && !seen) { seen = true; Stage.shown() }
    Connections {
        target: CenterApi
        // A GTK popup: Hyprland opens it, here is only what its icon does.
        function onStageFall(name, x, y) {
            var target = name === "power" ? "control" : name, desk = name.split(":")
            if (desk[0] === "workspace") {     // which one of them
                target = desk[0]
                if (Stage.actors.workspace) Stage.actors.workspace.called = parseInt(desk[1])
            }
            var bar = CenterApi.barScreen
            if (!bar || !Stage.acts[target] || !Stage.acts[target].whole) return
            var at = {x: x - bar.geometry.x, y: y - bar.geometry.y}
            Stage.play(target, {window: at, panel: {x: at.x, y: at.y, width: 0}, hit: at}, false)
        }
    }
    Loader {
        x: -win.left
        active: !!win.scene && !win.scene.act.alone
        source: active ? Qt.resolvedUrl("stage/acts/" + win.scene.act.file + ".qml") : ""
    }
}
