import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import "components"
import theme 1.0
import stage 1.0

// Floating clipboard card — same process as Qt Center; never compositor fullscreen.
Window {
    id: win
    objectName: "jugoo-qt-clipboard"
    title: "Jugoo Qt Clipboard"
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    visible: false
    width: shellWidth
    height: shellHeight
    minimumWidth: shellWidth
    maximumWidth: shellWidth
    minimumHeight: shellHeight
    maximumHeight: shellHeight

    // Window bounds == card bounds (no transparent shadowPad overhang).
    readonly property int contentWidth: 820
    readonly property int contentHeight: 480
    readonly property int listWidth: 300
    readonly property int shellWidth: contentWidth
    readonly property int shellHeight: contentHeight

    property var entriesModel: []
    property int selectedIndex: 0
    property string queryText: ""

    readonly property Item sheet: panel

    function present() {
        var scr = win.screen
        if (scr) {
            x = Math.round(scr.virtualX + (scr.width - shellWidth) / 2)
            y = Math.round(scr.virtualY + (scr.height - shellHeight) / 2)
        }
        if (!visible || emergence.leaving)
            emergence.appear()
        visible = true
        raise()
        requestActivate()
        Qt.callLater(function () {
            raise()
            requestActivate()
            panel.forceActiveFocus()
            focusSearch()
        })
    }

    function dismiss() {
        if (visible && CenterApi.animateClose && emergence.leave()) return
        visible = false
    }
    Emerge {
        id: emergence
        objectName: "emerge"
        panel: win.sheet
        target: "clipboard"
        blurred: win.title
        onGone: win.visible = false
    }

    function reload() {
        try {
            entriesModel = JSON.parse(CenterApi.filteredClipboardJson(queryText) || "[]")
        } catch (e) {
            entriesModel = []
        }
        if (selectedIndex >= entriesModel.length)
            selectedIndex = Math.max(0, entriesModel.length - 1)
        if (entriesModel.length === 0)
            selectedIndex = 0
    }

    function moveSelection(delta) {
        if (entriesModel.length === 0)
            return
        var next = selectedIndex + delta
        if (next < 0)
            next = 0
        if (next >= entriesModel.length)
            next = entriesModel.length - 1
        selectedIndex = next
        list.positionViewAtIndex(selectedIndex, ListView.Contain)
    }

    function activateSelected() {
        if (entriesModel.length === 0)
            return
        var idx = Math.max(0, Math.min(selectedIndex, entriesModel.length - 1))
        var entry = entriesModel[idx]
        if (entry && entry.id)
            CenterApi.selectClipboard(entry.id)
    }

    function focusSearch() {
        search.forceActiveFocus()
        search.selectAll()
    }

    function selectedEntry() {
        if (entriesModel.length === 0)
            return null
        var idx = Math.max(0, Math.min(selectedIndex, entriesModel.length - 1))
        return entriesModel[idx]
    }

    function detailMeta(entry) {
        if (!entry)
            return ""
        var ago = CenterApi.formatCopiedAgo(entry.copied_at || 0)
        if (entry.is_image)
            return "Imagen · " + (entry.mime || "image/png") + " · " + ago
        var text = entry.text || ""
        var chars = text.length
        var lines = text.length === 0 ? 0 : text.split("\n").length
        return chars + " caracteres · " + lines + " líneas · " + ago
    }

    function fileUrl(path) {
        if (!path)
            return ""
        if (path.indexOf("file:") === 0)
            return path
        return "file://" + path
    }

    Connections {
        target: CenterApi
        function onClipboardJsonChanged() { win.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
        function onFocusClipboardSearchRequested() {
            if (CenterApi.view === "clipboard")
                win.focusSearch()
        }
        function onVisibleChanged() {
            if (CenterApi.visible && CenterApi.view === "clipboard")
                win.present()
            else if (!CenterApi.visible || CenterApi.view !== "clipboard")
                win.dismiss()
        }
        function onViewChanged() {
            if (CenterApi.visible && CenterApi.view === "clipboard")
                win.present()
            else
                win.dismiss()
        }
    }

    Component.onCompleted: {
        Theme.applyJson(CenterApi.themeJson)
        reload()
        if (CenterApi.visible && CenterApi.view === "clipboard")
            win.present()
    }

    Item {
        id: panel
        anchors.fill: parent
        focus: true

        Keys.onPressed: function (event) {
            if (event.key === Qt.Key_Escape) {
                CenterApi.requestHide()
                event.accepted = true
            }
        }

        // Card fills the whole window — no inset transparent frame.
        Rectangle {
            id: card
            anchors.fill: parent
            // No QML radius: Hyprland draws the window without rounding.
            radius: 0
            color: "transparent"
            border.width: 1
        ThemeSurface {
            anchors.fill: parent
            z: -1
            radius: 0
            drawRim: true
        }

            border.color: Theme.c("border", "#3a3358")
            clip: true

            Item {
                id: body
                anchors.fill: parent
                anchors.margins: 12

                ThemedField {
                    id: search
                    anchors.top: parent.top
                    anchors.left: parent.left
                    anchors.right: parent.right
                    height: 36
                    placeholderText: "Pista: un pedazo del texto…"
                    text: win.queryText
                    onTextChanged: {
                        if (text !== win.queryText) {
                            win.queryText = text
                            win.selectedIndex = 0
                            win.reload()
                        }
                    }
                    Keys.onPressed: function (event) {
                        // Arrows move the selection on the first press; focus stays here.
                        if (event.key === Qt.Key_Down) {
                            win.moveSelection(1)
                            event.accepted = true
                        } else if (event.key === Qt.Key_Up) {
                            win.moveSelection(-1)
                            event.accepted = true
                        } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                            win.activateSelected()
                            event.accepted = true
                        } else if (event.key === Qt.Key_Escape) {
                            CenterApi.requestHide()
                            event.accepted = true
                        }
                    }
                }

                Item {
                    id: split
                    anchors.top: search.bottom
                    anchors.topMargin: 10
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom

                    Item {
                        id: listPane
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        anchors.left: parent.left
                        width: win.listWidth

                        ListView {
                            id: list
                            anchors.fill: parent
                            clip: true
                            model: win.entriesModel
                            currentIndex: win.selectedIndex
                            boundsBehavior: Flickable.StopAtBounds
                            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                            delegate: Item {
                                id: row
                                width: list.width
                                height: 56
                                required property var modelData
                                required property int index
                                readonly property bool selected: index === win.selectedIndex

                                Rectangle {
                                    anchors.fill: parent
                                    anchors.margins: 2
                                    radius: Theme.r(10)
                                    color: row.selected
                                           ? Theme.c("accent", "#8b5cf6")
                                           : (rowMa.containsMouse
                                              ? Theme.surface("surface_alt")
                                              : "transparent")
                                    opacity: row.selected ? 0.28 : 1.0
                                }

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 10
                                    anchors.rightMargin: 10
                                    spacing: 10

                                    Item {
                                        Layout.preferredWidth: 40
                                        Layout.preferredHeight: 40
                                        Image {
                                            anchors.fill: parent
                                            visible: !!(row.modelData && row.modelData.is_image && row.modelData.image_path)
                                            source: win.fileUrl(row.modelData ? row.modelData.image_path : "")
                                            fillMode: Image.PreserveAspectCrop
                                            asynchronous: true
                                        }
                                        Image {
                                            anchors.centerIn: parent
                                            width: 28
                                            height: 28
                                            visible: !(row.modelData && row.modelData.is_image && row.modelData.image_path)
                                            source: row.modelData && row.modelData.is_image
                                                    ? "image://themeIcon/image-x-generic"
                                                    : "image://themeIcon/edit-copy"
                                            fillMode: Image.PreserveAspectFit
                                        }
                                    }

                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 2
                                        Label {
                                            Layout.fillWidth: true
                                            text: row.modelData && row.modelData.is_image
                                                  ? "Imagen"
                                                  : CenterApi.clipboardPreview(
                                                        row.modelData ? (row.modelData.text || "") : "",
                                                        win.queryText
                                                    )
                                            color: Theme.c("text", "#f2f0ff")
                                            elide: Text.ElideRight
                                            font.pixelSize: 13
                                        }
                                        Label {
                                            Layout.fillWidth: true
                                            text: CenterApi.formatCopiedAgo(
                                                      row.modelData ? (row.modelData.copied_at || 0) : 0
                                                  )
                                            color: Theme.c("text_muted", "#a9a4d6")
                                            elide: Text.ElideRight
                                            font.pixelSize: 11
                                        }
                                    }
                                }

                                MouseArea {
                                    id: rowMa
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: win.selectedIndex = index
                                    onDoubleClicked: {
                                        win.selectedIndex = index
                                        win.activateSelected()
                                    }
                                }
                            }

                            Keys.onPressed: function (event) {
                                if (event.key === Qt.Key_Up) {
                                    if (win.selectedIndex <= 0) {
                                        win.focusSearch()
                                    } else {
                                        win.moveSelection(-1)
                                    }
                                    event.accepted = true
                                } else if (event.key === Qt.Key_Down) {
                                    win.moveSelection(1)
                                    event.accepted = true
                                } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                                    win.activateSelected()
                                    event.accepted = true
                                } else if (event.key === Qt.Key_Escape) {
                                    CenterApi.requestHide()
                                    event.accepted = true
                                }
                            }
                        }

                        Label {
                            anchors.centerIn: parent
                            visible: win.entriesModel.length === 0
                            text: "Sin resultados"
                            color: Theme.c("text_muted", "#a9a4d6")
                            font.pixelSize: 13
                        }
                    }

                    Rectangle {
                        id: divider
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        anchors.left: listPane.right
                        width: 1
                        color: Theme.c("border", "#3a3358")
                    }

                    Item {
                        id: detailPane
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        anchors.left: divider.right
                        anchors.leftMargin: 12
                        anchors.right: parent.right

                        Label {
                            id: detailMeta
                            anchors.top: parent.top
                            anchors.left: parent.left
                            anchors.right: parent.right
                            text: win.detailMeta(win.selectedEntry())
                            color: Theme.c("text_muted", "#a9a4d6")
                            elide: Text.ElideRight
                            font.pixelSize: 12
                        }

                        StackLayout {
                            anchors.top: detailMeta.bottom
                            anchors.topMargin: 8
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.bottom: parent.bottom
                            currentIndex: {
                                var entry = win.selectedEntry()
                                if (!entry)
                                    return 0
                                return entry.is_image ? 2 : 1
                            }

                            Label {
                                text: "Selecciona una entrada para verla completa"
                                color: Theme.c("text_muted", "#a9a4d6")
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                wrapMode: Text.WordWrap
                            }

                            ScrollView {
                                clip: true
                                TextArea {
                                    id: detailText
                                    width: parent ? parent.availableWidth : 100
                                    readOnly: true
                                    wrapMode: TextArea.Wrap
                                    color: Theme.c("text", "#f2f0ff")
                                    selectedTextColor: Theme.c("text", "#f2f0ff")
                                    selectionColor: Theme.c("accent", "#8b5cf6")
                                    text: {
                                        var entry = win.selectedEntry()
                                        return entry && !entry.is_image ? (entry.text || "") : ""
                                    }
                                    background: Item {}
                                }
                            }

                            Item {
                                Image {
                                    anchors.centerIn: parent
                                    width: Math.min(parent.width - 16, 520)
                                    height: Math.min(parent.height - 16, 520)
                                    fillMode: Image.PreserveAspectFit
                                    asynchronous: true
                                    source: {
                                        var entry = win.selectedEntry()
                                        if (!entry || !entry.is_image)
                                            return ""
                                        return win.fileUrl(entry.image_path || "")
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
