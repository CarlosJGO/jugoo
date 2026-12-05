import QtQuick
import QtQuick.Controls
import theme 1.0

Rectangle {
    id: root
    property var bar
    property var payload: ({})
    width: 174; height: 40; radius: Theme.r(11)
    color: Theme.surface("surface")
    border.width: 1; border.color: Theme.c("border")
    function thermal(level) {
        return Theme.c(level === "hot" ? "error" : level === "warm" ? "warning" : level === "cold" ? "info" : "success")
    }
    Column {
        x: 9; anchors.verticalCenter: parent.verticalCenter; spacing: 2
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
        tooltip: "Memoria y procesos"
        Column {
            anchors.centerIn: parent
            Text { text: "RAM " + (root.payload.memory === null || root.payload.memory === undefined ? "--" : Math.round(root.payload.memory)) + "%"; color: Theme.c("text"); font.pixelSize: 10 }
            Text { text: root.payload.used ? (root.payload.used / 1073741824).toFixed(1) + " GB" : "--"; color: Theme.c("text_muted"); font.pixelSize: 9 }
        }
    }
    Item {
        id: fan
        x: 144; width: 24; height: 24; anchors.verticalCenter: parent.verticalCenter
        Repeater {
            model: 6
            Rectangle {
                required property int index
                x: 11; y: 2; width: 4; height: 9; radius: Theme.r(2)
                color: root.thermal(root.payload.gpu_level)
                transform: Rotation { origin.x: 1; origin.y: 10; angle: index * 60 }
            }
        }
        Rectangle { anchors.centerIn: parent; width: 7; height: 7; radius: 3.5; color: root.thermal(root.payload.gpu_level) }
        RotationAnimator on rotation { from: 0; to: 360; duration: 2000; loops: Animation.Infinite; running: !!root.payload.fan && bar.state.animations && bar.visible }
        MouseArea { id: fanMouse; anchors.fill: parent; hoverEnabled: true }
    }
    function report(anchors) { anchors.memory = bar.itemRect(memory) }
}
