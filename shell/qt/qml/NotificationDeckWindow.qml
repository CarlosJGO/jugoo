import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import "components"

// Separate toplevel beside the history popup. Hyprland pins its geometry;
// QML only slides the panel *inside* the window (Wayland ignores Window.x).
Window {
    id: win
    objectName: "jugoo-qt-notification-deck"
    title: "Jugoo Qt Notification Deck"
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
    visible: false
    width: shellWidth
    height: shellHeight
    minimumWidth: shellWidth
    maximumWidth: shellWidth
    minimumHeight: shellHeight
    maximumHeight: shellHeight

    readonly property int shellWidth: 300
    readonly property int shellHeight: CenterApi.notificationPopupHeight
    readonly property int slideMs: 420
    readonly property int peekCount: 6

    property var itemsModel: []
    property string titleText: ""
    property string appName: ""
    property bool groupOpen: false
    property bool showAll: false
    property bool panelIn: false
    property bool closingLocally: false

    function present() {
        showAll = false
        closingLocally = false
        hideAfterSlide.stop()
        // Hyprland owns windowsIn; start with the card fully rendered.
        // The lateral QML slide remains the fallback for closing a group.
        panelIn = true
        if (!visible)
            visible = true
        raise()
    }

    function dismissAnimated() {
        if (!visible) {
            groupOpen = false
            panelIn = false
            return
        }
        closingLocally = true
        panelIn = false
        hideAfterSlide.restart()
    }

    Timer {
        id: hideAfterSlide
        interval: slideMs + 20
        onTriggered: {
            win.visible = false
            win.closingLocally = false
            // Keep the host state authoritative when a close is reversed.
        }
    }

    function reload() {
        try {
            var parsed = JSON.parse(CenterApi.notificationsGroupJson || "{}")
            var wasOpen = groupOpen
            groupOpen = !!parsed.open
            // Retain the rendered cards until the exit animation finishes.
            if (groupOpen || !visible) {
                titleText = parsed.title || ""
                appName = parsed.app_name || ""
                var nextItems = parsed.items || []
                if (JSON.stringify(nextItems) !== JSON.stringify(itemsModel))
                    itemsModel = nextItems
            }
            if (groupOpen) {
                if (closingLocally) {
                    hideAfterSlide.stop()
                    closingLocally = false
                    panelIn = true
                } else if (!visible || !wasOpen)
                    present()
            } else if (visible && !closingLocally) {
                dismissAnimated()
            }
        } catch (e) {
            groupOpen = false
            itemsModel = []
            if (visible)
                dismissAnimated()
        }
    }

    function visibleItems() {
        if (showAll || itemsModel.length <= peekCount)
            return itemsModel
        return itemsModel.slice(0, peekCount)
    }

    function activateItem(item) {
        if (!item)
            return
        var action = "default"
        var actions = item.actions || []
        for (var i = 0; i < actions.length; i++) {
            if (actions[i].key === "default") {
                action = actions[i].key
                break
            }
        }
        if (action === "default" && actions.length > 0 && actions[0].key !== "default")
            action = actions[0].key
        CenterApi.notificationsInvoke(item.id, action, true)
    }

    Connections {
        target: CenterApi
        function onNotificationsGroupJsonChanged() { win.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
        function onVisibleChanged() {
            if (!CenterApi.visible || CenterApi.view !== "notifications") {
                groupOpen = false
                if (CenterApi.animateClose) {
                    if (!closingLocally)
                        dismissAnimated()
                } else {
                    hideAfterSlide.stop()
                    panelIn = false
                    closingLocally = false
                    visible = false
                }
            }
        }
        function onViewChanged() {
            if (!CenterApi.visible || CenterApi.view !== "notifications") {
                groupOpen = false
                if (CenterApi.animateClose) {
                    if (!closingLocally)
                        dismissAnimated()
                } else {
                    hideAfterSlide.stop()
                    panelIn = false
                    closingLocally = false
                    visible = false
                }
            }
        }
    }

    Component.onCompleted: {
        Theme.applyJson(CenterApi.themeJson)
        reload()
    }

    Item {
        id: panel
        anchors.fill: parent
        focus: true
        clip: true

        HoverHandler {
            onHoveredChanged: CenterApi.notificationsZoneHover("deck", hovered)
        }

        Keys.onPressed: function (event) {
            if (event.key === Qt.Key_Escape) {
                CenterApi.notificationsCloseGroup()
                event.accepted = true
            }
        }

        // Slides in from the right (from under the history popup).
        Item {
            id: slider
            objectName: "notification-deck-slider"
            width: parent.width
            height: parent.height
            x: win.panelIn ? 0 : parent.width
            opacity: win.panelIn ? 1 : 0

            Behavior on x {
                enabled: win.visible
                NumberAnimation { duration: slideMs; easing.type: Easing.OutCubic }
            }
            Behavior on opacity { enabled: win.visible; NumberAnimation { duration: Theme.duration(160) } }

            Rectangle {
                anchors.fill: parent
                color: "transparent"
                border.width: 1
        ThemeSurface {
            anchors.fill: parent
            z: -1
            radius: 0
            drawRim: true
        }

                border.color: Theme.c("border", "#3a3358")

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Label {
                            text: titleText || appName || "Grupo"
                            color: Theme.c("text", "#f2f0ff")
                            font.pixelSize: 13
                            font.bold: true
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                        ToolButton {
                            flat: true
                            implicitWidth: 28
                            implicitHeight: 28
                            onClicked: CenterApi.notificationsCloseGroup()
                            contentItem: Text {
                                text: "✕"
                                color: Theme.c("text_muted", "#a9a4d6")
                                font.pixelSize: 14
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                            background: Rectangle {
                                radius: Theme.r(6)
                                color: parent.hovered ? Qt.alpha(Theme.c("text"), 0.08) : "transparent"
                            }
                        }
                    }

                    ListView {
                        id: list
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 2
                        model: win.visibleItems()
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: ScrollBar { width: 6; policy: ScrollBar.AsNeeded }

                        delegate: Item {
                            required property var modelData
                            width: list.width
                            height: miniCol.implicitHeight + 14

                            Rectangle {
                                anchors.fill: parent
                                radius: Theme.r(6)
                                color: miniHover.containsMouse ? Qt.alpha(Theme.c("text"), 0.05) : "transparent"
                            }

                            MouseArea {
                                id: miniHover
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.LeftButton
                                onClicked: win.activateItem(modelData)
                            }

                            RowLayout {
                                id: miniCol
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.leftMargin: 6
                                anchors.rightMargin: 4
                                spacing: 8

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Label {
                                        text: modelData.summary || ""
                                        color: Theme.c("text", "#f2f0ff")
                                        font.pixelSize: 12
                                        wrapMode: Text.WordWrap
                                        maximumLineCount: 2
                                        elide: Text.ElideRight
                                        Layout.fillWidth: true
                                    }
                                    Label {
                                        visible: !!(modelData.body)
                                        text: modelData.body || ""
                                        color: Theme.c("text_muted", "#a9a4d6")
                                        font.pixelSize: 11
                                        wrapMode: Text.WordWrap
                                        maximumLineCount: 3
                                        elide: Text.ElideRight
                                        Layout.fillWidth: true
                                    }
                                    Label {
                                        text: CenterApi.formatNotificationTime(modelData.timestamp || 0)
                                        color: Theme.c("text_muted", "#a9a4d6")
                                        font.pixelSize: 10
                                    }
                                }

                                ToolButton {
                                    flat: true
                                    implicitWidth: 26
                                    implicitHeight: 26
                                    onClicked: CenterApi.notificationsDismiss(modelData.id)
                                    contentItem: Text {
                                        text: "✕"
                                        color: Theme.c("text_muted", "#a9a4d6")
                                        font.pixelSize: 12
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                    background: Rectangle {
                                        radius: Theme.r(5)
                                        color: parent.hovered ? Qt.alpha(Theme.c("text"), 0.08) : "transparent"
                                    }
                                }
                            }
                        }
                    }

                    Button {
                        visible: !showAll && itemsModel.length > peekCount
                        text: "Ver todas (" + itemsModel.length + ")"
                        flat: true
                        Layout.fillWidth: true
                        onClicked: showAll = true
                        contentItem: Text {
                            text: parent.text
                            color: Theme.c("accent", "#8b5cf6")
                            font.pixelSize: 12
                            horizontalAlignment: Text.AlignHCenter
                        }
                        background: Rectangle {
                            radius: Theme.r(6)
                            color: parent.hovered ? Qt.alpha(Theme.c("accent"), 0.12) : "transparent"
                        }
                    }
                }
            }
        }
    }
}
