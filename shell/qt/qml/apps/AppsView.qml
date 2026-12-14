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
        var app = appsModel[idx]
        if (app && app.id)
            CenterApi.launchApp(app.id)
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
                placeholderText: "Buscar aplicaciones…"
                text: CenterApi.query
                onTextChanged: {
                    if (text !== CenterApi.query)
                        CenterApi.setQuery(text)
                    root.selectedIndex = 0
                }
                Keys.onPressed: function (event) {
                    if (event.key === Qt.Key_Down) {
                        if (root.appsModel.length > 0) {
                            list.forceActiveFocus()
                            if (root.selectedIndex < 0)
                                root.selectedIndex = 0
                            event.accepted = true
                        }
                    } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                        root.launchSelected()
                        event.accepted = true
                    } else if (event.key === Qt.Key_Escape) {
                        CenterApi.requestHide()
                        event.accepted = true
                    }
                }
            }

            CheckBox {
                id: hiddenBox
                text: "Ocultas"
                checked: CenterApi.includeHidden
                onToggled: CenterApi.setIncludeHidden(checked)
                contentItem: Text {
                    text: hiddenBox.text
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 12
                    leftPadding: hiddenBox.indicator.width + 6
                    verticalAlignment: Text.AlignVCenter
                }
            }
            CheckBox {
                id: ignoredBox
                text: "Ignoradas"
                checked: CenterApi.includeIgnored
                onToggled: CenterApi.setIncludeIgnored(checked)
                contentItem: Text {
                    text: ignoredBox.text
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 12
                    leftPadding: ignoredBox.indicator.width + 6
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }

        ListView {
            id: list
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
                                color: Theme.c("text", "#f2f0ff")
                                font.pixelSize: 14
                                font.bold: !!modelData.favorite
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            Text {
                                text: modelData.comment || modelData.id || ""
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
                        anchors.rightMargin: 36
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onDoubleClicked: CenterApi.launchApp(modelData.id)
                        onClicked: function (mouse) {
                            root.selectedIndex = rowRoot.index
                            list.currentIndex = rowRoot.index
                            if (mouse.button === Qt.RightButton) {
                                contextMenu.app = modelData
                                contextMenu.popup()
                            } else if (mouse.button === Qt.LeftButton && (mouse.modifiers & Qt.ControlModifier)) {
                                CenterApi.launchApp(modelData.id)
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
