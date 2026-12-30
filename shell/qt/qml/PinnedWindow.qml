import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import "components"

// The pinned applications (QtPinnedPopup). Dragging one onto another sorts
// them; right click unfolds its menu below, in this same window.
BarPopup {
    id: win
    panelView: "pinned"
    title: "Jugoo Qt Pinned Apps"
    panelPieces: grid
    property var apps: []
    property string menuFor: ""
    property string dragged: ""
    property string target: ""
    readonly property var chosen: apps.find(app => app.id === menuFor) || null
    // Only when they change: a new list makes its icons again, also the one being dragged.
    onStateChanged: if (JSON.stringify(state.apps || []) !== JSON.stringify(apps)) apps = state.apps || []
    onOpened: menuFor = ""
    unfolded: !!chosen
    onFold: menuFor = ""

    function picture(name) { return name.indexOf("/") === 0 ? "file://" + name : "image://themeIcon/" + encodeURIComponent(name) }
    readonly property var choices: {
        if (!chosen) return []
        var others = apps.filter(app => app.id !== chosen.id)
        var swap = app => ({kind: "swap", text: app.name, icon: app.icon, other: app.id})
        var bar = others.filter(app => !app.extra).map(swap), extras = others.filter(app => app.extra).map(swap)
        var all = [{kind: "new", text: "Nueva instancia"}]
        if (chosen.extra) all.push({kind: "to_bar", text: "Traer a la barra"})
        else if (extras.length) all.push({kind: "to_extras", text: "Enviar a extras"})
        all.push({kind: "unpin", text: "Desfijar"})
        if (bar.length) all = all.concat([{text: "Intercambiar por"}], bar)
        if (extras.length) all = all.concat([{text: "Extras"}], extras)
        return all
    }
    function choose(entry) {
        var id = menuFor
        menuFor = ""
        act(entry.kind, entry.other ? {id: id, other: entry.other} : {id: id})
    }

    Label { text: "Aplicaciones fijadas"; color: Theme.c("text_muted"); font.pixelSize: 11; font.weight: Font.DemiBold }
    Flickable {
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(win.state.grid_max || 112, grid.height)
        contentHeight: grid.height
        clip: true
        interactive: !win.dragged && contentHeight > height
        boundsBehavior: Flickable.StopAtBounds
        Grid {
            id: grid
            columns: Math.max(1, Math.floor((win.panelWidth - 2 * win.margin) / 38))
            spacing: 2
            Repeater {
                model: win.apps
                delegate: Rectangle {
                    id: cell
                    required property var modelData
                    readonly property string cargo: win.picture(modelData.icon)     // for stage/acts/Cargo.qml
                    readonly property bool flying: win.dragged === modelData.id
                    objectName: "pinned-app-" + modelData.id
                    width: 36; height: 36; radius: Theme.r(8)
                    z: flying ? 1 : 0
                    color: win.target === modelData.id || win.menuFor === modelData.id ? Qt.alpha(Theme.c("accent"), 0.34)
                        : modelData.focused ? Qt.alpha(Theme.c("accent"), 0.2) : mouse.containsMouse ? Theme.surface("surface_hover") : "transparent"
                    border.width: win.target === modelData.id ? 1 : 0
                    border.color: Theme.c("accent")
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.name
                    Accessible.onPressAction: win.act("open", {id: modelData.id})
                    Image {
                        anchors { centerIn: parent; horizontalCenterOffset: cell.flying ? mouse.mouseX - mouse.from.x : 0; verticalCenterOffset: cell.flying ? mouse.mouseY - mouse.from.y : 0 }
                        width: 24; height: 24; sourceSize: Qt.size(48, 48)
                        fillMode: Image.PreserveAspectFit
                        source: cell.cargo
                        opacity: cell.flying ? 0.6 : 1
                    }
                    Rectangle { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 1 } width: cell.modelData.focused ? 18 : 10; height: 2; radius: 1; visible: cell.modelData.running; color: Theme.c("accent"); opacity: cell.modelData.focused ? 1 : 0.6 }
                    MouseArea {
                        id: mouse
                        property point from
                        property bool moved: false
                        anchors.fill: parent
                        hoverEnabled: true
                        preventStealing: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onPressed: function(event) { from = Qt.point(event.x, event.y); moved = false }
                        onPositionChanged: function(event) {
                            if (!(pressedButtons & Qt.LeftButton)) return
                            if (!moved && Math.hypot(event.x - from.x, event.y - from.y) < 8) return
                            moved = true
                            win.dragged = cell.modelData.id
                            var at = mapToItem(grid, event.x, event.y), over = grid.childAt(at.x, at.y)
                            win.target = over && over.cargo !== undefined && over !== cell ? over.modelData.id : ""
                        }
                        onReleased: {
                            var other = win.target, id = win.dragged
                            drop()
                            if (id && other) win.act("reorder", {id: id, other: other})
                        }
                        onCanceled: drop()
                        onClicked: function(event) {
                            if (moved) return
                            if (event.button === Qt.RightButton) win.menuFor = win.menuFor === cell.modelData.id ? "" : cell.modelData.id
                            else win.act("open", {id: cell.modelData.id})
                        }
                        function drop() { win.dragged = ""; win.target = "" }
                    }
                    ToolTip.visible: mouse.containsMouse && !win.dragged && !win.unfolded
                    ToolTip.delay: 500
                    ToolTip.text: modelData.name
                }
            }
        }
    }
    Rectangle { Layout.fillWidth: true; visible: win.unfolded; implicitHeight: 1; color: Theme.c("border") }
    RowLayout {
        visible: win.unfolded
        spacing: 8
        Image { source: win.chosen ? win.picture(win.chosen.icon) : ""; sourceSize: Qt.size(36, 36); Layout.preferredWidth: 18; Layout.preferredHeight: 18 }
        Label { objectName: "pinned-menu-title"; Layout.fillWidth: true; text: win.chosen ? win.chosen.name : ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text"); font.pixelSize: 13; font.bold: true }
    }
    Flickable {
        id: scroll
        visible: win.unfolded
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(win.state.menu_max || 340, menu.implicitHeight)
        contentHeight: menu.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: scroll.contentHeight > scroll.height ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff }
        ColumnLayout {
            id: menu
            width: scroll.width
            spacing: 1
            Repeater {
                model: win.choices
                delegate: AbstractButton {
                    id: entry
                    required property var modelData
                    objectName: "pinned-choice-" + (modelData.kind || "header") + (modelData.other ? "-" + modelData.other : "")
                    Layout.fillWidth: true
                    implicitHeight: modelData.kind ? 28 : 24
                    enabled: !!modelData.kind
                    hoverEnabled: true
                    Accessible.name: modelData.text
                    onClicked: win.choose(modelData)
                    background: Rectangle { radius: Theme.r(8); color: entry.hovered || entry.visualFocus ? Theme.surface("surface_hover") : "transparent" }
                    contentItem: RowLayout {
                        spacing: 8
                        Image { visible: !!entry.modelData.icon; Layout.leftMargin: 8; source: entry.modelData.icon ? win.picture(entry.modelData.icon) : ""; sourceSize: Qt.size(36, 36); Layout.preferredWidth: 18; Layout.preferredHeight: 18 }
                        Label { Layout.fillWidth: true; Layout.leftMargin: entry.modelData.icon ? 0 : 8; text: entry.modelData.text; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c(entry.modelData.kind ? "text" : "text_muted"); font.pixelSize: entry.modelData.kind ? 12 : 11; font.weight: entry.modelData.kind ? Font.Normal : Font.DemiBold }
                    }
                }
            }
        }
    }
}
