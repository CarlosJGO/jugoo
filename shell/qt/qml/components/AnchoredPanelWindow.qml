import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0

// Native layer-shell anchors stay fixed while the actual Wayland surface size
// changes. No oversized toplevel, input mask or compositor resize repair.
Window {
    required property string panelView
    required property var panelPlacement
    transientParent: null
    flags: Qt.FramelessWindowHint
    LayerShell.Window.scope: "shell-qt-panel-" + panelView
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.screen: CenterApi.barScreen
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: visible ? LayerShell.Window.KeyboardInteractivityExclusive : LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.margins: CenterApi.trayMenuMargins(
        Math.max(0, (panelPlacement.popup_x || 0) - (screen ? screen.virtualX : 0)),
        Math.max(0, (panelPlacement.popup_y || 0) - (screen ? screen.virtualY : 0)))
}
