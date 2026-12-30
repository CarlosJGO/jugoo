import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

Rectangle {
    id: root
    property var definition: ({})
    property var value: ""
    // Stored framing JSON ({"x","y","zoom"}) for this picture; "" = centred.
    property var cropValue: ""

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    readonly property bool isMachine: definition.key === "general.machine_image_path"
    readonly property string cropKey: isMachine ? "general.machine_image_crop" : "general.avatar_crop"
    readonly property string path: String(value || "")
    readonly property string previewUrl: {
        if (!path)
            return ""
        if (path.indexOf("file:") === 0)
            return path
        return "file://" + path
    }

    // Working framing while dragging; committed to settings on release.
    property var draft: parseCrop(cropValue)
    onCropValueChanged: if (!panArea.pressed && !commitTimer.running) draft = parseCrop(cropValue)

    function parseCrop(raw) {
        var data = raw
        if (typeof raw === "string") {
            try { data = raw ? JSON.parse(raw) : {} } catch (e) { data = {} }
        }
        data = data || {}
        function clamp(v, d, lo, hi) {
            var n = Number(v)
            return isFinite(n) ? Math.max(lo, Math.min(hi, n)) : d
        }
        return { x: clamp(data.x, 0.5, 0, 1), y: clamp(data.y, 0.5, 0, 1), zoom: clamp(data.zoom, 1, 1, 4) }
    }

    function setDraft(x, y, zoom) {
        draft = {
            x: Math.max(0, Math.min(1, x)),
            y: Math.max(0, Math.min(1, y)),
            zoom: Math.max(1, Math.min(4, zoom))
        }
    }

    function commit() {
        commitTimer.stop()
        var rounded = {
            x: Math.round(draft.x * 1000) / 1000,
            y: Math.round(draft.y * 1000) / 1000,
            zoom: Math.round(draft.zoom * 100) / 100
        }
        CenterApi.setSettingJson(cropKey, JSON.stringify(rounded))
    }

    Timer { id: commitTimer; interval: 250; onTriggered: root.commit() }

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: definition.label || definition.key || ""
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Text {
            visible: !!(definition.description)
            text: definition.description || ""
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 14

            CircleImage {
                id: preview
                objectName: root.cropKey + "-preview"
                Layout.preferredWidth: 120
                Layout.preferredHeight: 120
                source: root.previewUrl
                crop: root.draft
                fallbackIcon: root.isMachine ? "computer-symbolic" : "avatar-default-symbolic"
                fallbackSize: 40
                ringColor: panArea.containsMouse || panArea.pressed ? Theme.c("accent", "#8b5cf6") : Theme.c("border", "#3a3358")

                MouseArea {
                    id: panArea
                    anchors.fill: parent
                    enabled: preview.ready
                    hoverEnabled: true
                    // Keep the drag on the picture: without this the settings
                    // Flickable takes over and scrolls the whole section.
                    preventStealing: true
                    cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    property point last
                    onPressed: function (mouse) { last = Qt.point(mouse.x, mouse.y) }
                    onPositionChanged: function (mouse) {
                        if (!pressed)
                            return
                        var dx = mouse.x - last.x, dy = mouse.y - last.y
                        last = Qt.point(mouse.x, mouse.y)
                        // Dragging the picture right reveals more of its left side.
                        root.setDraft(
                            preview.overflowX > 0 ? root.draft.x - dx / preview.overflowX : root.draft.x,
                            preview.overflowY > 0 ? root.draft.y - dy / preview.overflowY : root.draft.y,
                            root.draft.zoom)
                    }
                    onReleased: root.commit()
                    onWheel: function (wheel) {
                        var step = wheel.angleDelta.y > 0 ? 1.1 : (wheel.angleDelta.y < 0 ? 1 / 1.1 : 1)
                        root.setDraft(root.draft.x, root.draft.y, root.draft.zoom * step)
                        commitTimer.restart()
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                Text {
                    Layout.fillWidth: true
                    text: root.path || "Sin imagen instalada"
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                    elide: Text.ElideMiddle
                }
                Text {
                    Layout.fillWidth: true
                    visible: preview.ready
                    text: "Arrastra la imagen para elegir qué parte se ve; la rueda o la barra ajustan el zoom."
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
                RowLayout {
                    Layout.fillWidth: true
                    visible: preview.ready
                    spacing: 8
                    Text {
                        text: "Zoom"
                        color: Theme.c("text_muted", "#a9a4d6")
                        font.pixelSize: 11
                    }
                    Slider {
                        objectName: root.cropKey + "-zoom"
                        Layout.fillWidth: true
                        from: 1; to: 4; stepSize: 0.01
                        palette.highlight: Theme.c("accent")
                        value: root.draft.zoom
                        onMoved: root.setDraft(root.draft.x, root.draft.y, value)
                        onPressedChanged: if (!pressed) root.commit()
                        Accessible.name: "Zoom de " + (definition.label || "imagen")
                    }
                }
                RowLayout {
                    spacing: 8
                    ThemedButton {
                        text: "Elegir imagen…"
                        onClicked: {
                            CenterApi.chooseFile(definition.label || "Seleccionar imagen", "image", function(path) {
                                if (!CenterApi.pickImage(definition.key, path)) return
                                // A new picture starts centred.
                                root.setDraft(0.5, 0.5, 1)
                                root.commit()
                            })
                        }
                    }
                    ThemedButton {
                        text: "Centrar"
                        visible: preview.ready
                        enabled: root.draft.x !== 0.5 || root.draft.y !== 0.5 || root.draft.zoom !== 1
                        onClicked: { root.setDraft(0.5, 0.5, 1); root.commit() }
                    }
                }
            }
        }
    }
}
