import QtQuick
import QtQuick.Controls
import theme 1.0
import stage 1.0

Item {
    id: strip
    property var bar
    property var workspaces: []
    property int dragSource: 0
    property real factor: 1
    // What the bar shows of the strip; cells overhang it by 3.5 px on each side.
    property real viewHeight: 44
    property var hoveredWorkspaceId: null
    implicitWidth: workspaceRow.implicitWidth
    implicitHeight: workspaceRow.implicitHeight
    width: implicitWidth
    height: implicitHeight

    // The one whose panel is opening, for its act (stage/Stage.qml).
    property int called: 0
    readonly property Item actor: {
        for (var i = 0; i < cells.count; i++) {
            var cell = cells.itemAt(i)
            if (cell && cell.ws.id === called) return cell
        }
        return null
    }
    readonly property color ink: actor && actor.ws.accent || Theme.c("primary")
    readonly property string mood: actor ? JSON.stringify((actor.ws.icons || []).map(function(app) { return app.icon })) : ""
    Component.onCompleted: Stage.enroll("workspace", strip)

    // For the capsules of the minimized windows (CapsuleWindow.qml).
    function named(name) {
        for (var i = 0; i < cells.count; i++) {
            var cell = cells.itemAt(i)
            if (cell && cell.ws.name === name) return cell
        }
        return null
    }
    function berth(name) {      // in px of the bar's screen
        var cell = named(name)
        var p = cell ? cell.mapToItem(bar.contentItem, cell.width / 2, cell.height / 2)
                     : strip.mapToItem(bar.contentItem, strip.width, strip.height / 2)
        return {x: p.x, y: p.y + bar.topOffset}
    }
    function inkOf(name) { var cell = named(name); return cell && cell.ws.accent || "" }
    function iconOf(address) {
        for (var i = 0; i < workspaces.length; i++) {
            var all = (workspaces[i].icons || []).concat(workspaces[i].more || [])
            for (var k = 0; k < all.length; k++) if (all[k].address === address) return iconSource(all[k].icon)
        }
        return ""
    }
    function iconSource(icon) { return icon.indexOf("/") === 0 ? "file://" + icon : "image://themeIcon/" + encodeURIComponent(icon) }
    function caught(name) { var cell = named(name); if (cell) cell.knock.restart() }
    function focusCell() {
        if (hoveredWorkspaceId !== null) {
            for (var i = 0; i < cells.count; i++) {
                var hoveredCell = cells.itemAt(i)
                if (hoveredCell && hoveredCell.ws.id === hoveredWorkspaceId) return hoveredCell
            }
        }
        for (var i = 0; i < cells.count; i++) {
            var cell = cells.itemAt(i)
            if (cell && cell.ws.special_active) return cell
        }
        for (var i = 0; i < cells.count; i++) {
            var cell = cells.itemAt(i)
            if (cell && cell.ws.active) return cell
        }
        return null
    }
    function idAt(x, y) {
        for (var i = 0; i < cells.count; i++) {
            var cell = cells.itemAt(i)
            if (cell && x >= cell.x && x < cell.x + cell.width && y >= cell.y && y < cell.y + cell.height)
                return cell.ws.id
        }
        return 0
    }
    function report(anchors) {
        for (var i = 0; i < cells.count; i++) {
            var cell = cells.itemAt(i)
            if (cell) anchors["workspace:" + cell.ws.id] = bar.itemRect(cell)
        }
    }
    function specialStart() {
        // The host appends special workspaces after the normal ones.
        for (var i = 0; i < cells.count; i++) {
            var cell = cells.itemAt(i)
            if (cell && cell.ws.id < 1) return cell.x
        }
        return workspaceRow.width
    }
    Halo {
        width: strip.specialStart(); height: parent.height
    }
    Halo {
        id: specialCapsule
        objectName: "workspace-special-capsule"
        x: strip.specialStart() + 2
        y: 2
        width: Math.max(0, workspaceRow.width - x - 2)
        height: strip.height - 4
        visible: width > 0
        tint: Theme.c("accent")
        glow: 0.17
    }
    // The current workspace: a sunrise seen from orbit.
    Image {
        id: activeLight
        objectName: "workspace-active-light"
        property var targetCell: strip.focusCell()
        readonly property bool special: !!targetCell && targetCell.ws.id < 1
        readonly property color ink: targetCell && targetCell.ws.accent ? targetCell.ws.accent : Theme.c("primary")
        // Wider than its cell: it has no edge, so it needs room to fade out.
        x: targetCell ? targetCell.x - 7 : 0
        y: (strip.height - height) / 2
        width: targetCell ? targetCell.width + 14 : 0
        height: strip.viewHeight
        visible: !!targetCell
        sourceSize.width: 96; sourceSize.height: 96
        source: "image://themeIcon/jugoo-horizon-symbolic?tint=" + encodeURIComponent(ink)
        Behavior on x {
            NumberAnimation { duration: 260; easing.type: Easing.OutCubic }
        }
        Behavior on width {
            NumberAnimation { duration: 200; easing.type: Easing.OutCubic }
        }
    }
    Row {
        id: workspaceRow
        spacing: 3
        Repeater {
            id: cells
            model: strip.workspaces.length
            delegate: Rectangle {
                id: cell
                required property int index
                property var ws: strip.workspaces[index] || ({icons: []})
                width: Math.max(27, icons.width + 10) + (ws.extra > 0 ? 15 : 0) + (ws.id < 1 ? 12 : 0)
                height: strip.viewHeight + 7
                radius: 0
                color: "transparent"
                border.width: 0
                border.color: ws.active ? (ws.accent || Theme.c("accent")) : Theme.c("border")
                opacity: strip.dragSource === ws.id ? 0.6 : 1
                property alias knock: knock     // something fell into it
                SequentialAnimation {
                    id: knock
                    NumberAnimation { target: icons; property: "scale"; to: 1.35; duration: 60; easing.type: Easing.OutQuad }
                    NumberAnimation { target: icons; property: "scale"; to: 1; duration: 200; easing.type: Easing.OutBack }
                }
                onWidthChanged: bar.scheduleLayout()
                onXChanged: bar.scheduleLayout()
                onWsChanged: bar.scheduleLayout()
                Spectrum {
                    anchors.fill: parent
                    visible: !!ws.playing && !!bar.state.mini_cava
                    payload: bar.spectrum
                    opacity: 0.25
                }
                Item {
                    id: icons
                    readonly property int count: cell.ws.icons ? cell.ws.icons.length : 0
                    readonly property bool horizontalTriple: count === 3
                    readonly property int columns: horizontalTriple ? count : Math.ceil(count / 2)
                    width: count ? columns * 21 + (columns - 1) * 3 : 15
                    height: strip.viewHeight
                    anchors.centerIn: parent
                    anchors.horizontalCenterOffset: cell.ws.extra > 0 ? -7.5 : 0
                    Image {
                        objectName: "workspace-empty-icon:" + cell.ws.id
                        visible: cell.ws.name !== "gaming" && (!cell.ws.icons || !cell.ws.icons.length)
                        width: visible ? 15 : 0; height: 15
                        anchors.centerIn: parent
                        sourceSize.width: Math.round(15 * strip.factor); sourceSize.height: Math.round(15 * strip.factor)
                        source: "image://themeIcon/" + (cell.ws.empty_icon || "view-paged-symbolic") + "?tint=" + encodeURIComponent(cell.ws.accent || (cell.ws.active || cell.ws.special_active ? Theme.c("primary") : Theme.c("text_muted")))
                    }
                    Item {
                        anchors.centerIn: parent
                        // Pixel invader for the empty gaming workspace.
                        visible: cell.ws.name === "gaming" && (!cell.ws.icons || !cell.ws.icons.length)
                        width: visible ? 14 : 0
                        height: 18
                        Repeater {
                            model: ["00100000100", "00010001000", "00111111100", "01101110110",
                                    "11111111111", "10111111101", "10100000101", "00011011000"]
                            delegate: Item {
                                required property int index
                                required property string modelData
                                property string pixels: modelData
                                y: 4 + index * 1.25
                                Repeater {
                                    model: 11
                                    delegate: Rectangle {
                                        required property int index
                                        x: index * 1.25
                                        width: 1.25; height: 1.25
                                        visible: parent.pixels.charAt(index) === "1"
                                        color: cell.ws.accent || Theme.c("primary")
                                    }
                                }
                            }
                        }
                    }
                    Repeater {
                        model: cell.ws.icons ? cell.ws.icons.length : 0
                        delegate: Image {
                            required property int index
                            property var app: cell.ws.icons[index]
                            width: app.focused ? 18 : 15; height: width
                            // Three icons use one row; other counts fill vertical pairs.
                            x: icons.horizontalTriple
                               ? index * 24 + (21 - width) / 2
                               : (icons.columns - 1 - Math.floor(index / 2)) * 24 + (21 - width) / 2
                            y: icons.count === 1 || icons.horizontalTriple ? (icons.height - height) / 2
                                                                           : (index % 2) * icons.height / 2 + (icons.height / 2 - height) / 2
                            sourceSize.width: Math.round(width * strip.factor); sourceSize.height: Math.round(height * strip.factor)
                            source: strip.iconSource(app.icon)
                        }
                    }
                }
                Text {
                    anchors.right: parent.right; anchors.rightMargin: 3
                    anchors.verticalCenter: parent.verticalCenter
                    visible: cell.ws.extra > 0; text: "+" + cell.ws.extra
                    color: Theme.c("text_muted"); font.pixelSize: 10
                }
                Text { anchors.right: parent.right; anchors.bottom: parent.bottom; text: cell.ws.muted ? "×" : ""; color: Theme.c("warning"); font.pixelSize: 10 }
                MouseArea {
                    id: mouse
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    property real startX: 0
                    property real startY: 0
                    property bool moved: false
                    onEntered: {
                        strip.hoveredWorkspaceId = cell.ws.id
                        bar.send("enter", "workspace:" + cell.ws.id, 1, bar.itemRect(cell), {})
                    }
                    onExited: {
                        bar.send("leave", "workspace:" + cell.ws.id, 1, bar.itemRect(cell), {})
                        Qt.callLater(function() {
                            if (strip.hoveredWorkspaceId === cell.ws.id)
                                strip.hoveredWorkspaceId = null
                        })
                    }
                    onPressed: event => { startX = event.x; startY = event.y; moved = false }
                    onPositionChanged: event => {
                        if (pressedButtons & Qt.LeftButton && Math.abs(event.x - startX) + Math.abs(event.y - startY) > 8) {
                            moved = true
                            strip.dragSource = cell.ws.id
                        }
                    }
                    onReleased: event => {
                        if (moved) {
                            var pos = mapToItem(strip, event.x, event.y)
                            var target = strip.idAt(pos.x, pos.y)
                            bar.send("reorder", "", 1, null, {source: cell.ws.id, destination: target})
                        }
                        strip.dragSource = 0
                    }
                    onCanceled: strip.dragSource = 0
                    onClicked: event => {
                        if (!moved) bar.send("click", "workspace:" + cell.ws.id, event.button === Qt.RightButton ? 3 : 1, bar.itemRect(cell), {})
                    }
                }
            }
        }
    }
}
