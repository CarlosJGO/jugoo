import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import "../components"

// The cat's name tag: it hangs under the cat, swings a little as it drops, and
// each line of it is something the cat can do. It never takes the keyboard, and
// it leaves by itself when the mouse goes elsewhere.
Window {
    id: root
    objectName: "jugoo-qt-cat-menu"
    title: "Jugoo Qt Cat Menu"
    color: "transparent"
    transientParent: null
    flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
    property real center: 0         // of the cat, in px of the screen
    property int below: 0           // lower edge of the bar
    property bool held: false       // the mouse is still on the cat
    property bool allowed: true
    // [{key, icon, label}]
    property var options: []
    property bool opened: false
    signal chosen(string key)

    // 0 = put away, 1 = hanging. The room around the tag is for its swing.
    property real t: 0
    property real swing: 0
    readonly property int spare: 12
    readonly property real wanted: center - width / 2
    readonly property int left: Math.round(Math.max(4 - spare, Math.min((screen ? screen.width : 1920) - width - 4 + spare, wanted)))
    width: tag.width + 2 * spare
    height: tag.height + spare
    visible: opened || t > 0
    LayerShell.Window.screen: CenterApi.barScreen
    LayerShell.Window.scope: "shell-qt-stage"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.margins: CenterApi.trayMenuMargins(left, below + 3)
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false

    function open() { if (allowed) opened = true }
    function close() { opened = false }
    function toggle() { if (opened) close(); else open() }
    function choose(key) { close(); chosen(key) }
    onAllowedChanged: if (!allowed) close()
    onOpenedChanged: {
        away.stop()
        if (opened) {
            putAway.stop()
            if (!Theme.animations) { t = 1; return }
            hang.restart()
        } else {
            hang.stop()
            if (!Theme.animations) { t = 0; return }
            putAway.restart()
        }
    }
    // Only the tag gets the mouse, not the room for its swing.
    function applyRegion() { CenterApi.setInputRegion(root, [Qt.rect(tag.x, tag.y, tag.width, tag.height)]) }
    onVisibleChanged: if (visible) applyRegion()
    onHeightChanged: applyRegion()
    onWidthChanged: applyRegion()

    readonly property bool pointed: held || over.hovered
    onPointedChanged: if (pointed) away.stop(); else if (opened) away.restart()
    Timer { id: away; interval: 450; onTriggered: root.close() }

    ParallelAnimation {
        id: hang
        NumberAnimation { target: root; property: "t"; to: 1; duration: Theme.duration(170); easing.type: Easing.OutCubic }
        SequentialAnimation {
            NumberAnimation { target: root; property: "swing"; from: 0; to: 5; duration: Theme.duration(110); easing.type: Easing.OutSine }
            NumberAnimation { target: root; property: "swing"; to: -3; duration: Theme.duration(150); easing.type: Easing.InOutSine }
            NumberAnimation { target: root; property: "swing"; to: 1.2; duration: Theme.duration(140); easing.type: Easing.InOutSine }
            NumberAnimation { target: root; property: "swing"; to: 0; duration: Theme.duration(120); easing.type: Easing.InOutSine }
        }
    }
    ParallelAnimation {
        id: putAway
        NumberAnimation { target: root; property: "t"; to: 0; duration: Theme.duration(110); easing.type: Easing.InCubic }
        NumberAnimation { target: root; property: "swing"; to: 0; duration: Theme.duration(110) }
    }

    Rectangle {
        id: tag
        objectName: "cat-menu-tag"
        x: root.spare
        width: rows.width + 8; height: rows.height + 8
        radius: Theme.r(10)
        color: Theme.surface("background")
        border.width: 1; border.color: Theme.c("border")
        opacity: root.t
        // It hangs from the cat, also when the edge of the screen pushes it aside.
        transform: [
            Scale { origin.x: tag.width / 2 + root.wanted - root.left; xScale: 0.7 + 0.3 * root.t; yScale: root.t },
            Rotation { origin.x: tag.width / 2 + root.wanted - root.left; angle: root.swing }
        ]
        ThemeSurface { anchors.fill: parent; anchors.margins: 1; radius: Math.max(0, parent.radius - 1); drawRim: false; still: true }
        HoverHandler { id: over }
        Column {
            id: rows
            x: 4; y: 4
            // As wide as its longest line.
            readonly property real room: {
                var widest = 0
                for (var i = 0; i < lines.count; ++i) if (lines.itemAt(i)) widest = Math.max(widest, lines.itemAt(i).implicitWidth)
                return widest
            }
            Repeater {
                id: lines
                model: root.options
                delegate: Rectangle {
                    id: line
                    required property var modelData
                    objectName: "cat-menu:" + modelData.key
                    implicitWidth: label.x + label.implicitWidth + 10
                    width: rows.room; height: 26
                    radius: Theme.r(7)
                    color: mouse.containsMouse ? Qt.alpha(Theme.c("accent"), mouse.pressed ? 0.32 : 0.2) : "transparent"
                    Image {
                        id: icon
                        x: 8; anchors.verticalCenter: parent.verticalCenter
                        width: 14; height: 14
                        sourceSize: Qt.size(28, 28)
                        source: "image://themeIcon/" + encodeURIComponent(line.modelData.icon) + "?tint=" + encodeURIComponent(Theme.c(mouse.containsMouse ? "accent" : "text_muted"))
                    }
                    Text {
                        id: label
                        x: 29; anchors.verticalCenter: parent.verticalCenter
                        text: line.modelData.label
                        color: Theme.c("text"); font.pixelSize: 12
                    }
                    MouseArea {
                        id: mouse
                        anchors.fill: parent
                        enabled: root.opened
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.choose(line.modelData.key)
                    }
                    Accessible.role: Accessible.MenuItem
                    Accessible.name: modelData.label
                    Accessible.onPressAction: root.choose(modelData.key)
                }
            }
        }
    }
}
