import QtQuick
import QtQuick.Controls
import theme 1.0

Rectangle {
    id: root
    property var bar
    property var payload: ({})
    property real factor: 1
    // detailed: CPU/RAM/fan · icon: fan only, data in its tooltip · hidden.
    readonly property string displayMode: payload.display_mode || "detailed"
    readonly property bool compact: displayMode === "icon"
    // Compact always keeps the fan: it is all there is to hover and click.
    readonly property bool showFan: compact || payload.show_fan !== false
    function fmt(value, suffix) {
        return value === null || value === undefined ? "--" : Math.round(value) + suffix
    }
    readonly property string summary: "CPU " + fmt(payload.cpu, "%") + " · " + fmt(payload.temperature, " °C")
        + "\nRAM " + fmt(payload.memory, "%") + (payload.used ? " · " + (payload.used / 1073741824).toFixed(1) + " GB" : "")
        + (payload.gpu_tooltip && payload.show_fan !== false ? "\n" + payload.gpu_tooltip : "")
    visible: displayMode !== "hidden"
    width: !visible ? 0 : compact ? 32 : showFan ? 174 : 144
    height: 40; radius: Theme.r(11)
    color: "transparent"
    Halo { anchors.fill: parent; visible: !root.compact }
    onWidthChanged: if (bar) bar.scheduleLayout()
    function thermal(level) {
        return Theme.c(level === "hot" ? "error" : level === "warm" ? "warning" : level === "cold" ? "info" : "success")
    }
    Column {
        x: 9; anchors.verticalCenter: parent.verticalCenter; spacing: 2
        visible: !root.compact
        Text { text: "CPU " + (root.payload.cpu === null || root.payload.cpu === undefined ? "--" : Math.round(root.payload.cpu)) + "%"; color: Theme.c("text"); font.pixelSize: 10 }
        Row {
            spacing: 4
            Rectangle { width: 28; height: 3; anchors.verticalCenter: parent.verticalCenter; radius: Theme.r(1); color: Theme.surface("surface_alt")
                Rectangle { width: Math.max(0, Math.min(1, root.payload.cpu_fill || 0)) * parent.width; height: 3; radius: Theme.r(1); color: root.thermal(root.payload.cpu_level) }
            }
            Text { text: root.payload.temperature === null || root.payload.temperature === undefined ? "-- °C" : Math.round(root.payload.temperature) + " °C"; color: Theme.c("text_muted"); font.pixelSize: 9 }
        }
    }
    BarButton {
        id: memory
        bar: root.bar; target: "memory"; x: 80; width: 59; height: 40
        visible: !root.compact
        tooltip: "Memoria y procesos"
        actor: memoryText
        Column {
            id: memoryText
            anchors.centerIn: parent
            Text { text: "RAM " + (root.payload.memory === null || root.payload.memory === undefined ? "--" : Math.round(root.payload.memory)) + "%"; color: Theme.c("text"); font.pixelSize: 10 }
            Text { text: root.payload.used ? (root.payload.used / 1073741824).toFixed(1) + " GB" : "--"; color: Theme.c("text_muted"); font.pixelSize: 9 }
        }
    }
    Item {
        id: fan
        objectName: "stats-fan"
        visible: root.showFan
        x: root.compact ? (root.width - width) / 2 : 144
        width: 24; height: 24; anchors.verticalCenter: parent.verticalCenter
        Image {
            anchors.fill: parent
            sourceSize.width: Math.round(width * root.factor); sourceSize.height: Math.round(height * root.factor)
            source: "image://themeIcon/jugoo-fan-symbolic?tint=" + encodeURIComponent(root.thermal(root.payload.gpu_level))
            smooth: true
        }
        RotationAnimator on rotation { from: 0; to: 360; duration: 2000; loops: Animation.Infinite; running: !!root.payload.fan && root.showFan && bar.state.animations && bar.visible && !bar.away }
        MouseArea {
            id: fanMouse; anchors.fill: parent; hoverEnabled: true
            // Compact mode: the fan stands in for the hidden memory button.
            cursorShape: root.compact ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: if (root.compact) root.bar.send("click", "memory", 1, root.bar.itemRect(fan), {})
        }
        ToolTip.visible: root.compact && fanMouse.containsMouse
        ToolTip.text: root.summary
    }
    function report(anchors) {
        if (!root.visible) return
        anchors.memory = bar.itemRect(root.compact ? fan : memory)
    }
}
