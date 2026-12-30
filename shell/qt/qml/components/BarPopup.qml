import QtQuick
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0

// A small window under a block of the bar, fed by host/popups.py: its contents
// go in a column and read `state`. Only one of them is open at a time.
AnchoredPanelWindow {
    id: win
    property var placement: ({})
    property var state: ({})
    property int margin: 12
    default property alias content: outer.data
    signal opened()
    property Item focusItem: panel      // who gets the keyboard on opening
    // Something is unfolded inside: Escape folds it before closing the window.
    property bool unfolded: false
    signal fold()

    panelPlacement: placement
    panelItem: panel
    objectName: "jugoo-qt-" + panelView
    color: "transparent"
    visible: false
    readonly property int panelWidth: placement.popup_width || 260
    width: panelWidth
    height: sizing.height
    minimumWidth: panelWidth
    maximumWidth: panelWidth
    minimumHeight: 100
    maximumHeight: sizing.maximumHeight
    PanelSizing {
        id: sizing
        objectName: "panel-sizing"
        window: win
        view: win.panelView
        naturalHeight: outer.implicitHeight + 2 * win.margin
        maximumHeight: win.placement.popup_max_height || win.placement.popup_height || 620
    }

    function act(kind, data) { return CenterApi.popupAction(panelView, kind, data || {}) }
    // The channel is shared: while this one closes, it may already bring another's.
    function mine(json) {
        var data = JSON.parse(json || "{}")
        return data.view === panelView ? data : null
    }
    function reload() { state = mine(CenterApi.popupJson) || state }
    function place() { placement = mine(CenterApi.popupAnchorJson) || placement }
    function present() {
        fade.stop()
        panel.opacity = 1
        place()
        reload()
        opened()
        emerge()
        visible = true
        raise()
        requestActivate()
        Qt.callLater(function() { focusItem.forceActiveFocus() })
    }
    function dismiss() {
        var animated = CenterApi.animateClose && CenterApi.view === panelView
        if (animated && visible && submerge()) return
        if (animated) { panel.opacity = 0; fade.restart() }
        else { fade.stop(); visible = false }
    }
    function sync() { if (CenterApi.visible && CenterApi.view === panelView) present(); else dismiss() }
    // What had the keyboard is gone (a row of a list): Escape must keep working.
    onActiveFocusItemChanged: if (visible && activeFocusItem === contentItem) Qt.callLater(function() { if (win.activeFocusItem === win.contentItem) focusItem.forceActiveFocus() })
    onClosing: function(close) { close.accepted = false; CenterApi.requestHide() }
    Timer { id: fade; interval: Theme.animMs; onTriggered: win.visible = false }
    Connections {
        target: CenterApi
        function onPopupJsonChanged() { win.reload() }
        function onPopupAnchorJsonChanged() { win.place() }
        function onVisibleChanged() { win.sync() }
        function onViewChanged() { win.sync() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: Theme.applyJson(CenterApi.themeJson)

    ThemeSurface {
        id: panel
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: win.height
        sceneHeight: sizing.maximumHeight
        clip: true
        radius: Theme.r(16)
        focus: true
        Keys.onEscapePressed: win.unfolded ? win.fold() : CenterApi.requestHide()
        Behavior on opacity { NumberAnimation { duration: Theme.animMs } }
        ColumnLayout {
            id: outer
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: win.margin }
            height: sizing.targetHeight - 2 * win.margin
            spacing: 6
        }
    }
}
