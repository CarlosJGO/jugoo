import QtQuick
import QtQuick.Window
import Jugoo.Center 1.0
import stage 1.0

// Floating card — never compositor fullscreen. Use ONLY `visible` (not
// `visibility`): mixing both breaks reopen after dismiss on Wayland.
Window {
    id: win
    objectName: "jugoo-qt-center"
    title: "Jugoo Qt Center"
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    visible: false
    width: shellWidth
    height: shellHeight
    minimumWidth: shellWidth
    maximumWidth: shellWidth
    minimumHeight: shellHeight
    maximumHeight: shellHeight

    // Card content 1032×560 (rails + center + chrome) + shadowPad on each side
    // so rounded corners and drop-shadow are not clipped by the window edge.
    readonly property int contentWidth: 1032
    readonly property int contentHeight: 560
    readonly property int shadowPad: 14
    readonly property int shellWidth: contentWidth + shadowPad * 2
    readonly property int shellHeight: contentHeight + shadowPad * 2

    function present() {
        var scr = win.screen
        // Kept apart: in Wayland a window does not know where it is, and x and y read 0.
        var left = scr ? Math.round((scr.width - shellWidth) / 2) : 0
        var top = scr ? Math.round((scr.height - shellHeight) / 2) : 0
        if (scr) { x = scr.virtualX + left; y = scr.virtualY + top }
        if (!visible || emergence.leaving) {
            emergence.become(CenterApi.view === "settings" && scr && scr.name === CenterApi.barScreen.name ? "settings" : "search")
            if (emergence.target === "settings")
                // Hyprland centers it in the room the bar leaves.
                emergence.open(left, top + (Stage.bar ? Stage.bar.height / 2 : 0), contentWidth, shadowPad)
            else
                emergence.appear()
            visible = true
        }
        raise()
        requestActivate()
        Qt.callLater(function () {
            raise()
            requestActivate()
            shell.forceActiveFocus()
        })
    }

    function dismiss() {
        if (visible && CenterApi.animateClose && emergence.leave()) return
        visible = false
    }

    Emerge {
        id: emergence
        objectName: "emerge"
        panel: shell
        target: "search"
        blurred: win.title
        onGone: win.visible = false
    }
    CenterShell {
        id: shell
        anchors.fill: parent
        anchors.margins: win.shadowPad
        held: emergence.leaving
        focus: true
    }

    Connections {
        target: CenterApi
        function onVisibleChanged() {
            if (CenterApi.visible && (CenterApi.view === "search" || CenterApi.view === "settings"))
                win.present()
            else
                win.dismiss()
        }
        function onViewChanged() {
            if (CenterApi.visible && (CenterApi.view === "search" || CenterApi.view === "settings"))
                win.present()
            else
                win.dismiss()
        }
    }

    Component.onCompleted: {
        if (CenterApi.visible && (CenterApi.view === "search" || CenterApi.view === "settings"))
            win.present()
    }
}
