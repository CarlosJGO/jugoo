import QtQuick
import QtQuick.Window
import Jugoo.Center 1.0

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
        if (scr) {
            x = Math.round(scr.virtualX + (scr.width - shellWidth) / 2)
            y = Math.round(scr.virtualY + (scr.height - shellHeight) / 2)
        }
        if (!visible)
            visible = true
        raise()
        requestActivate()
        Qt.callLater(function () {
            raise()
            requestActivate()
            shell.forceActiveFocus()
        })
    }

    function dismiss() {
        visible = false
    }

    CenterShell {
        id: shell
        anchors.fill: parent
        anchors.margins: win.shadowPad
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
