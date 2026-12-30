import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0

// From 0 to 1. Follows what it is told, except while it is being dragged.
Slider {
    id: slide
    property real told: 0
    property var source: null       // where `told` comes from: also when it says the same as before the hand moved it
    function follow() { if (!pressed) value = told }
    onToldChanged: follow()
    onSourceChanged: follow()
    Component.onCompleted: follow()
    Layout.fillWidth: true
    implicitHeight: 20
    padding: 0
    stepSize: 0.05; snapMode: Slider.NoSnap
    wheelEnabled: true
    opacity: enabled ? 1 : 0.5
    background: Rectangle {
        y: (slide.height - height) / 2
        width: slide.width; height: 5; radius: 2.5
        color: Theme.surface("surface_alt")
        Rectangle { width: slide.visualPosition * parent.width; height: parent.height; radius: parent.radius; color: Theme.c("accent") }
    }
    handle: Rectangle {
        x: slide.visualPosition * (slide.width - width); y: (slide.height - height) / 2
        width: slide.pressed ? 15 : 12; height: width; radius: width / 2
        visible: slide.enabled
        color: Theme.c("text"); border.width: slide.visualFocus ? 3 : 1; border.color: Theme.c("accent")
    }
}
