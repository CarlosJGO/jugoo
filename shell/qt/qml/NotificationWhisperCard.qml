import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0

// A real overlay stays above fullscreen clients without taking keyboard focus.
NotificationToastCard {
    id: chip
    whisper: true
    LayerShell.Window.scope: "shell-notification-whisper"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.margins: CenterApi.whisperMargins(note.slot || 0, cardHeight)
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false
    property bool presentationReported: false
    onVisibleChanged: {
        if (visible && !presentationReported) {
            Qt.callLater(function() {
                if (chip.visible && !chip.retiring && !chip.presentationReported) {
                    chip.presentationReported = true
                    CenterApi.toastEvent(chip.note.id, "presented", false, "")
                }
            })
        }
    }
}
