import QtQuick
import QtQuick.Controls
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

// Barrita de apps abiertas en el borde izquierdo (barra.app_dock_enabled).
// · Sin pantalla completa: sale al llevar el ratón al borde.
// · En pantalla completa: el borde se ilumina tenue y sale con triple clic.
// La capa está siempre montada y transparente; solo recibe ratón en la franja del
// borde (`strip`) y, abierta, en el panel: lo de encima y lo de debajo es de las ventanas.
Window {
    id: win
    objectName: "jugoo-qt-app-dock"
    title: "Jugoo Qt App Dock"
    color: "transparent"
    transientParent: null
    flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
    width: panelWidth + 2 * gap
    height: screen ? screen.height : 720
    // Sin apps que mostrar no hay ni franja sensible (app_dock.py decide cuáles salen).
    visible: !!dock.enabled && CenterApi.connected && (dock.apps || []).length > 0
    LayerShell.Window.scope: "shell-app-dock"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
    LayerShell.Window.screen: CenterApi.barScreen
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false

    readonly property int panelWidth: 56
    readonly property int gap: 8
    readonly property int edge: 2        // franja sensible en reposo
    readonly property int armedEdge: 16  // y con la luz encendida, para no salirse al hacer clic
    property var dock: ({enabled: false, fullscreen: false, apps: []})
    property bool opened: false
    property bool armed: false
    property bool reached: false         // el ratón ya ha llegado al panel desde que se abrió
    property int clicks: 0
    readonly property real progress: pier.t
    onOpenedChanged: opened ? pier.arrive() : pier.leave()
    // La barra de arriba conserva sus clics; en pantalla completa no está.
    readonly property int topInset: dock.fullscreen ? 0 : dock.top || 0
    // En pantalla completa sigue ancha hasta llegar al panel: el triple clic no se sale de ella.
    readonly property int strip: armed || opened && dock.fullscreen && !reached ? armedEdge : edge
    readonly property rect strand: Qt.rect(0, topInset, strip, height - topInset)
    // Desde el borde, para poder ir de la franja al panel sin salirse.
    readonly property rect berth: opened ? Qt.rect(0, panel.y, panel.x + panel.width, panel.height) : Qt.rect(0, 0, 0, 0)

    function applyRegion() { CenterApi.setInputRegion(win, [strand, berth]) }
    onStrandChanged: applyRegion()
    onBerthChanged: applyRegion()
    onVisibleChanged: {
        if (visible) applyRegion()
        else reset()
    }

    function reload() {
        var wasFullscreen = !!dock.fullscreen
        dock = JSON.parse(CenterApi.dockJson || "{}")
        // Al entrar o salir de pantalla completa cambia la forma de abrirla.
        if (wasFullscreen !== !!dock.fullscreen) reset()
    }
    function reset() {
        intent.stop(); leave.stop(); clickGap.stop()
        opened = false; armed = false; reached = false; clicks = 0
    }
    function entered() {
        leave.stop()
        if (opened) return
        if (dock.fullscreen) armed = true
        else intent.restart()
    }
    function left() {
        intent.stop()
        leave.restart()
    }
    function pressed() {
        if (opened || !dock.fullscreen) return
        clicks += 1
        clickGap.restart()
        if (clicks >= 3) { clickGap.stop(); clicks = 0; armed = false; opened = true }
    }

    // Pausa mínima: pasar de largo por el borde no la abre.
    Timer { id: intent; interval: 120; onTriggered: win.opened = true }
    // Abierta desde lejos hay que cruzar zona libre: ese primer viaje tiene más margen.
    Timer { id: leave; interval: !win.opened ? 150 : win.reached ? 350 : 900; onTriggered: win.reset() }
    Timer { id: clickGap; interval: 500; onTriggered: win.clicks = 0 }

    Connections {
        target: CenterApi
        function onDockJsonChanged() { win.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload(); applyRegion() }

    Item {
        anchors.fill: parent
        HoverHandler { id: pointer; onHoveredChanged: hovered ? win.entered() : win.left() }
        MouseArea { anchors.fill: parent; onPressed: win.pressed() }

        // Aviso de zona clicable: sube un poco con cada clic.
        Rectangle {
            objectName: "dock-glow"
            width: win.armedEdge; height: parent.height
            opacity: win.armed ? 0.3 + 0.2 * win.clicks : 0
            visible: opacity > 0
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Theme.c("accent", "#8b5cf6") }
                GradientStop { position: 1; color: Qt.alpha(Theme.c("accent", "#8b5cf6"), 0) }
            }
            Behavior on opacity { NumberAnimation { duration: Theme.duration(220); easing.type: Easing.OutCubic } }
        }

        Rectangle {
            id: panel
            objectName: "dock-panel"
            width: win.panelWidth
            height: Math.min(win.height - 2 * (win.topInset + win.gap), Math.max(win.panelWidth, list.contentHeight + 12))
            x: win.gap
            anchors.verticalCenter: parent.verticalCenter
            visible: win.progress > 0
            radius: Theme.r(16)
            color: Theme.surface("background")
            border.width: 1
            border.color: Theme.c("border", "#3a3358")
            ThemeSurface { anchors.fill: parent; radius: parent.radius }
            HoverHandler { onHoveredChanged: if (hovered && win.opened) win.reached = true }

            Text {
                anchors.centerIn: parent
                visible: list.count === 0
                text: "—"
                color: Theme.c("text_muted")
            }
            ListView {
                id: list
                anchors.fill: parent
                anchors.margins: 6
                clip: true
                spacing: 4
                boundsBehavior: Flickable.StopAtBounds
                model: win.dock.apps || []
                delegate: Rectangle {
                    id: cell
                    required property var modelData
                    objectName: "dock-app:" + modelData.key
                    width: ListView.view.width; height: width
                    radius: Theme.r(10)
                    color: modelData.focused ? Qt.alpha(Theme.c("accent"), 0.22)
                         : mouse.containsMouse ? Theme.surface("surface_alt") : "transparent"
                    // It moors rocking, each time less.
                    readonly property real moored: pier.busy ? pier.own(list.y + y - list.contentY + height / 2) : 1
                    Image {
                        anchors.centerIn: parent
                        anchors.horizontalCenterOffset: -70 * (1 - Stage.soft(cell.moored))
                        anchors.verticalCenterOffset: 4 * Math.sin(cell.moored * 15) * (1 - cell.moored)
                        rotation: 26 * Math.sin(cell.moored * 12) * (1 - cell.moored)
                        width: 28; height: 28
                        sourceSize: Qt.size(56, 56)
                        fillMode: Image.PreserveAspectFit
                        scale: mouse.pressed ? 0.9 : mouse.containsMouse ? 1.1 : 1
                        Behavior on scale { NumberAnimation { duration: Theme.duration(110) } }
                        source: cell.modelData.icon.indexOf("/") === 0 ? "file://" + cell.modelData.icon
                                : "image://themeIcon/" + encodeURIComponent(cell.modelData.icon)
                    }
                    // Un punto por ventana (hasta 3) cuando hay más de una.
                    Column {
                        anchors.left: parent.left; anchors.leftMargin: 1
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 3
                        Repeater {
                            model: cell.modelData.count > 1 ? Math.min(3, cell.modelData.count) : 0
                            Rectangle { width: 4; height: 4; radius: 2; color: Theme.c(cell.modelData.focused ? "accent" : "text_muted") }
                        }
                    }
                    MouseArea {
                        id: mouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: CenterApi.barEvent(JSON.stringify({kind: "dock", target: cell.modelData.key}))
                    }
                    ToolTip.visible: mouse.containsMouse
                    ToolTip.delay: 500
                    ToolTip.text: modelData.tooltip
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.name
                }
            }
        }
        Pier {
            id: pier
            objectName: "pier"
            t: 0
            anchors.fill: panel
            card: panel
            onBusyChanged: if (busy && !leaving) from = Math.max(0, Math.min(height, pointer.point.position.y - panel.y))
        }
    }
}
