import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

Item {
    id: root
    focus: true

    property var appsModel: []
    property int selectedIndex: 0
    property string errorText: ""

    function reload() {
        try {
            appsModel = JSON.parse(CenterApi.appsJson || "[]")
        } catch (e) {
            appsModel = []
        }
        if (selectedIndex >= appsModel.length)
            selectedIndex = Math.max(0, appsModel.length - 1)
    }

    function moveSelection(delta) {
        if (appsModel.length === 0)
            return
        var next = selectedIndex + delta
        if (next < 0)
            next = 0
        if (next >= appsModel.length)
            next = appsModel.length - 1
        selectedIndex = next
        list.positionViewAtIndex(selectedIndex, ListView.Contain)
    }

    function launchSelected() {
        if (appsModel.length === 0)
            return
        var idx = Math.max(0, Math.min(selectedIndex, appsModel.length - 1))
        root.openRow(appsModel[idx])
    }

    // Rows with a kind are not apps: a sum, a setting or a folder.
    function openRow(row) {
        if (!row || !row.id)
            return
        if (row.kind)
            root.errorText = CenterApi.openResult(row.kind, row.id)
        else
            CenterApi.launchApp(row.id)
    }

    function focusSearch() {
        search.forceActiveFocus()
        search.selectAll()
    }

    Connections {
        target: CenterApi
        function onAppsJsonChanged() { root.reload() }
        function onFocusSearchRequested() {
            if (CenterApi.view === "search")
                root.focusSearch()
        }
        function onVisibleChanged() {
            if (CenterApi.visible && CenterApi.view === "search")
                Qt.callLater(root.focusSearch)
        }
        function onViewChanged() {
            if (CenterApi.visible && CenterApi.view === "search")
                Qt.callLater(root.focusSearch)
        }
    }

    Component.onCompleted: reload()

    ColumnLayout {
        anchors.fill: parent
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            ThemedField {
                id: search
                Layout.fillWidth: true
                placeholderText: "Apps, cuentas, :ajustes o /carpetas…"
                text: CenterApi.query
                onTextChanged: {
                    if (text !== CenterApi.query)
                        CenterApi.setQuery(text)
                    root.selectedIndex = 0
                    root.errorText = ""
                }
                Keys.onPressed: function (event) {
                    // Arrows move the selection straight away; focus stays in the
                    // field so typing keeps filtering (no extra "focus the list" press).
                    if (event.key === Qt.Key_Down) {
                        root.moveSelection(1)
                        event.accepted = true
                    } else if (event.key === Qt.Key_Up) {
                        root.moveSelection(-1)
                        event.accepted = true
                    } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                        root.launchSelected()
                        event.accepted = true
                    } else if (event.key === Qt.Key_Escape) {
                        CenterApi.requestHide()
                        event.accepted = true
                    }
                }
            }

            ThemedCheckBox {
                id: hiddenBox
                text: "Ocultas"
                checked: CenterApi.includeHidden
                onToggled: CenterApi.setIncludeHidden(checked)
            }
            ThemedCheckBox {
                id: ignoredBox
                text: "Ignoradas"
                checked: CenterApi.includeIgnored
                onToggled: CenterApi.setIncludeIgnored(checked)
            }
        }

        Text {
            objectName: "search-error"
            Layout.fillWidth: true
            visible: text !== ""
            text: root.errorText
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            color: Theme.c("error", "#ff6b8a")
            font.pixelSize: 12
        }

        ListView {
            id: list
            objectName: "search-results"
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 4
            model: root.appsModel
            currentIndex: root.selectedIndex
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            keyNavigationEnabled: true
            focus: true

            Keys.onPressed: function (event) {
                if (event.key === Qt.Key_Up) {
                    if (root.selectedIndex <= 0) {
                        root.focusSearch()
                        event.accepted = true
                    } else {
                        root.moveSelection(-1)
                        event.accepted = true
                    }
                } else if (event.key === Qt.Key_Down) {
                    root.moveSelection(1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                    root.launchSelected()
                    event.accepted = true
                } else if (event.key === Qt.Key_Escape) {
                    CenterApi.requestHide()
                    event.accepted = true
                } else if (event.text && event.text.length === 1 && event.text >= " ") {
                    // Typing returns focus to search and appends.
                    root.focusSearch()
                    search.text = search.text + event.text
                    event.accepted = true
                }
            }

            onCurrentIndexChanged: {
                if (currentIndex >= 0)
                    root.selectedIndex = currentIndex
            }

            delegate: Item {
                id: rowRoot
                width: list.width
                height: 56

                required property var modelData
                required property int index

                Rectangle {
                    anchors.fill: parent
                    radius: Theme.r(12)
                    color: {
                        if (rowRoot.index === root.selectedIndex)
                            return Qt.alpha(Theme.c("accent"), 0.22)
                        if (rowMouse.containsMouse)
                            return Theme.surface("surface_alt")
                        return "transparent"
                    }
                    border.width: modelData.favorite ? 0 : 0

                    // Favorite accent strip (GTK launcher-row-favorite).
                    Rectangle {
                        visible: !!modelData.favorite
                        anchors.left: parent.left
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        anchors.margins: 6
                        width: 3
                        radius: Theme.r(2)
                        color: Theme.c("accent", "#8b5cf6")
                    }

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 8
                        anchors.leftMargin: modelData.favorite ? 14 : 8
                        spacing: 10

                        Rectangle {
                            width: 36
                            height: 36
                            radius: Theme.r(10)
                            color: Theme.surface("surface_alt")
                            clip: true

                            Image {
                                anchors.centerIn: parent
                                width: 28
                                height: 28
                                source: "image://themeIcon/" + encodeURIComponent(modelData.icon || "application-x-executable")
                                        + (modelData.kind === "setting" ? "?tint=" + encodeURIComponent(Theme.c("text")) : "")
                                sourceSize.width: 28
                                sourceSize.height: 28
                                fillMode: Image.PreserveAspectFit
                                asynchronous: true
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: modelData.name || ""
                                textFormat: Text.PlainText
                                color: Theme.c("text", "#f2f0ff")
                                font.pixelSize: modelData.kind === "sum" ? 18 : 14
                                font.bold: !!modelData.favorite
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            Text {
                                text: modelData.comment || modelData.id || ""
                                textFormat: Text.PlainText
                                color: Theme.c("text_muted", "#a9a4d6")
                                font.pixelSize: 11
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                                visible: text.length > 0
                            }
                        }

                        Image {
                            visible: !!modelData.pinned
                            width: 18
                            height: 18
                            source: "image://themeIcon/view-pin-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
                            sourceSize.width: 18
                            sourceSize.height: 18
                            opacity: 0.9
                        }

                        ToolButton {
                            visible: !modelData.kind
                            flat: true
                            implicitWidth: 28
                            implicitHeight: 28
                            onClicked: CenterApi.toggleFavorite(modelData.id)
                            contentItem: Image {
                                anchors.centerIn: parent
                                width: 16
                                height: 16
                                source: modelData.favorite
                                        ? "image://themeIcon/starred-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
                                        : "image://themeIcon/non-starred-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }
                        }
                    }

                    MouseArea {
                        id: rowMouse
                        anchors.fill: parent
                        anchors.rightMargin: modelData.kind ? 0 : 36
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onClicked: function (mouse) {
                            root.selectedIndex = rowRoot.index
                            list.currentIndex = rowRoot.index
                            if (mouse.button === Qt.RightButton) {
                                if (modelData.kind) return
                                contextMenu.app = modelData
                                contextMenu.popup()
                            } else if (mouse.button === Qt.LeftButton) {
                                root.openRow(modelData)
                            }
                        }
                    }
                }
            }

            Text {
                anchors.centerIn: parent
                visible: list.count === 0
                text: "Sin resultados"
                color: Theme.c("text_muted", "#a9a4d6")
            }
        }
    }

    ThemedMenu {
        id: contextMenu
        objectName: "apps-context-menu"
        property var app: ({})
        readonly property string appId: app.id || ""
        ThemedMenuItem { text: "Abrir"; iconName: "media-playback-start-symbolic"; onTriggered: CenterApi.launchApp(contextMenu.appId) }
        ThemedMenuItem { text: "Nueva instancia"; iconName: "window-new-symbolic"; onTriggered: CenterApi.newInstance(contextMenu.appId) }
        ThemedMenuSeparator {}
        ThemedMenuItem {
            text: contextMenu.app.favorite ? "Quitar de favoritos" : "Añadir a favoritos"
            iconName: contextMenu.app.favorite ? "starred-symbolic" : "non-starred-symbolic"
            onTriggered: CenterApi.toggleFavorite(contextMenu.appId)
        }
        ThemedMenuItem {
            text: contextMenu.app.pinned ? "Desfijar del radial" : "Fijar en el radial"
            iconName: "view-pin-symbolic"
            onTriggered: CenterApi.togglePin(contextMenu.appId)
        }
        ThemedMenuItem {
            text: contextMenu.app.ignored ? "Dejar de ignorar" : "Ignorar"
            iconName: contextMenu.app.ignored ? "view-reveal-symbolic" : "view-conceal-symbolic"
            destructive: !contextMenu.app.ignored
            onTriggered: CenterApi.toggleIgnore(contextMenu.appId)
        }
    }
}
