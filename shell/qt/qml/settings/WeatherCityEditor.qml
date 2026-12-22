import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// City for the bar weather. Searches only on Enter / Buscar (Nominatim
// forbids autocomplete); "" means automatic location, if it is on.
Rectangle {
    id: root
    property var definition: ({})
    property var value: ""
    readonly property var city: {
        try { var parsed = JSON.parse(String(value || "") || "null"); return parsed && parsed.nombre ? parsed : null }
        catch (e) { return null }
    }
    property var results: []
    property string status: ""
    property bool searching: false
    property string pending: ""

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    function search() {
        var text = query.text.trim()
        if (text.length < 2 || searching) return
        searching = true
        pending = text
        status = "Buscando…"
        results = []
        CenterApi.weatherSearch(text)
    }
    function choose(place) {
        CenterApi.setSettingJson(definition.key, JSON.stringify(place))
        results = []
        status = ""
        query.text = ""
    }
    Connections {
        target: CenterApi
        function onWeatherSearchDone(answer) {
            var data = JSON.parse(answer || "{}")
            if (data.query !== root.pending) return
            root.searching = false
            root.results = data.results || []
            root.status = data.error ? data.error
                : root.results.length ? "" : "No encontré ese lugar. Prueba con otro nombre."
        }
    }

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
            visible: text.length > 0
            text: definition.description || ""
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Text {
                objectName: "clima-ciudad-actual"
                Layout.fillWidth: true
                text: root.city ? root.city.nombre + (root.city.detalle ? " · " + root.city.detalle : "")
                                : "Ninguna: se usa la ubicación automática si está activada"
                color: Theme.c(root.city ? "text" : "text_muted", "#f2f0ff")
                font.pixelSize: 12
                elide: Text.ElideRight
            }
            ThemedButton {
                objectName: "clima-ciudad-quitar"
                visible: !!root.city
                text: "Quitar"
                onClicked: CenterApi.setSettingJson(definition.key, JSON.stringify(""))
            }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            ThemedField {
                id: query
                objectName: "clima-ciudad-buscar"
                Layout.fillWidth: true
                placeholderText: "Escribe una ciudad, p. ej. Medellín"
                maximumLength: 120
                onAccepted: root.search()
            }
            ThemedButton {
                text: "Buscar"
                enabled: query.text.trim().length >= 2 && !root.searching
                onClicked: root.search()
            }
        }
        Text {
            visible: text.length > 0
            text: root.status
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Repeater {
            model: root.results
            delegate: ThemedButton {
                required property var modelData
                Layout.fillWidth: true
                text: modelData.nombre + (modelData.detalle ? " · " + modelData.detalle : "")
                onClicked: root.choose(modelData)
            }
        }
        Text {
            visible: root.results.length > 0
            text: "Lugares: © OpenStreetMap"
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 10
        }
    }
}
