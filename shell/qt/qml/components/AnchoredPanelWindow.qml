import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import stage 1.0

// Native layer-shell anchors stay fixed while the actual Wayland surface size
// changes. No oversized toplevel, input mask or compositor resize repair.
Window {
    id: surface
    required property string panelView
    required property var panelPlacement
    // What comes out of the bar's icon; the window itself never moves.
    required property Item panelItem
    property Item panelPieces: null
    readonly property int marginLeft: Math.max(0, (panelPlacement.popup_x || 0) - (screen ? screen.virtualX : 0))
    readonly property int marginTop: Math.max(0, (panelPlacement.popup_y || 0) - (screen ? screen.virtualY : 0))
    // Before mapping it. An open window that is asked again stays as it is.
    function emerge() {
        if (visible && !emergence.leaving) return
        if (Stage.acts[panelView].alone) emergence.appear()
        else emergence.open(marginLeft, marginTop, width)
    }
    // Back to the bar. False: it cannot, fade out as always.
    function submerge() { return emergence.leave() }
    transientParent: null
    flags: Qt.FramelessWindowHint
    LayerShell.Window.scope: "shell-qt-panel-" + panelView
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.screen: CenterApi.barScreen
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: visible && !emergence.leaving ? LayerShell.Window.KeyboardInteractivityExclusive : LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.margins: CenterApi.trayMenuMargins(marginLeft, marginTop)
    Emerge {
        id: emergence
        objectName: "emerge"
        panel: panelItem
        pieces: panelPieces
        target: panelView
        onGone: surface.visible = false
    }
}
