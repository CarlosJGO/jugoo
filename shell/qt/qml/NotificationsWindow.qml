import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

// History height follows its contents; the host keeps its top edge below
// the bell when it resizes. Stacked groups open a separate deck window.
Window {
    id: win
    objectName: "jugoo-qt-notifications"
    title: "Jugoo Qt Notifications"
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    visible: false
    width: shellWidth
    height: shellHeight
    minimumWidth: shellWidth
    maximumWidth: shellWidth
    minimumHeight: shellHeight
    maximumHeight: shellHeight

    readonly property int shellWidth: 360
    readonly property int shellHeight: Math.min(540, Math.max(110, Math.ceil(list.contentHeight) + 88 + (paused ? 28 : 0)))
    onShellHeightChanged: { if (visible) CenterApi.notificationsResize(shellHeight) }
    readonly property int iconSize: 28

    readonly property Item sheet: panel
    property var groupsModel: []
    property var mutedApps: ({})
    property var blockedApps: ({})
    property bool paused: false
    property int unread: 0
    property int count: 0
    property bool groupOpen: false
    property int hoverGroupIndex: -1

    function present() {
        CenterApi.notificationsResize(shellHeight)
        hideAfterFade.stop()
        panel.opacity = 1
        if (!visible || emergence.leaving) {
            var place = JSON.parse(CenterApi.notificationsAnchorJson || "{}")
            var bar = CenterApi.barScreen
            if (place.popup_x !== undefined)
                emergence.open(place.popup_x - bar.geometry.x, place.popup_y - bar.geometry.y, shellWidth)
            visible = true
        }
        raise()
        requestActivate()
        Qt.callLater(function () {
            raise()
            requestActivate()
            panel.forceActiveFocus()
        })
    }

    function dismiss() {
        closeDeck(true)
        if (!visible)
            return
        if (CenterApi.animateClose && emergence.leave())
            return
        if (CenterApi.animateClose) {
            panel.opacity = 0
            if (!hideAfterFade.running)
                hideAfterFade.start()
        } else {
            hideAfterFade.stop()
            visible = false
        }
    }

    Emerge {
        id: emergence
        objectName: "emerge"
        panel: win.sheet
        target: "sound"
        blurred: win.title
        onGone: win.visible = false
    }
    Timer {
        id: hideAfterFade
        interval: Theme.animMs
        onTriggered: win.visible = false
    }

    function reload() {
        try {
            var parsed = JSON.parse(CenterApi.notificationsJson || "{}")
            var nextGroups = parsed.groups || []
            if (JSON.stringify(nextGroups) !== JSON.stringify(groupsModel))
                groupsModel = nextGroups
            mutedApps = parsed.muted_apps || {}
            blockedApps = parsed.blocked_apps || {}
            paused = !!parsed.paused
            unread = Number(parsed.unread || 0)
            count = Number(parsed.count || 0)
        } catch (e) {
            groupsModel = []
            mutedApps = ({})
            blockedApps = ({})
            paused = false
            unread = 0
            count = 0
        }
    }

    function reloadGroup() {
        try {
            var parsed = JSON.parse(CenterApi.notificationsGroupJson || "{}")
            groupOpen = !!parsed.open
            if (!groupOpen)
                hoverGroupIndex = -1
        } catch (e) {
            groupOpen = false
            hoverGroupIndex = -1
        }
    }

    function isMuted(key) { return !!(mutedApps && mutedApps[key]) }
    function isBlocked(key) { return !!(blockedApps && blockedApps[key]) }

    function iconSource(latest) {
        if (!latest)
            return "image://themeIcon/dialog-information-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
        if (latest.image_url)
            return latest.image_url
        var path = latest.image_path || ""
        if (path)
            return path.indexOf("file:") === 0 ? path : ("file://" + path)
        var appIcon = latest.app_icon || ""
        if (appIcon.indexOf("/") === 0)
            return "file://" + appIcon
        if (appIcon.indexOf("file:") === 0)
            return appIcon
        var name = latest.icon_name || appIcon || ""
        if (name && name.indexOf("/") !== 0)
            return "image://themeIcon/" + name
        return "image://themeIcon/dialog-information-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
    }

    function openGroup(group, index) {
        if (!group || !group.ids || (group.count || 0) <= 1)
            return
        if (groupOpen && hoverGroupIndex === index)
            return
        hoverGroupIndex = index
        CenterApi.notificationsOpenGroup(JSON.stringify(group.ids))
    }

    function closeDeck(immediate) {
        hoverOpenTimer.stop()
        hoverCloseTimer.stop()
        hoverGroupIndex = -1
        CenterApi.notificationsCloseGroup()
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

    function armOpenGroup(group, index) {
        hoverCloseTimer.stop()
        hoverOpenTimer.stop()
        if (win.groupOpen && index !== win.hoverGroupIndex) {
            win.openGroup(group, index)
            return
        }
        hoverOpenTimer.group = group
        hoverOpenTimer.index = index
        hoverOpenTimer.start()
    }

    function armCloseDeck() {
        hoverOpenTimer.stop()
        hoverCloseTimer.restart()
    }

    Timer {
        id: hoverOpenTimer
        interval: 140
        property var group: null
        property int index: -1
        onTriggered: win.openGroup(group, index)
    }

    Timer {
        id: hoverCloseTimer
        interval: 220
        onTriggered: {
            if (!CenterApi.notificationsPointerInside)
                win.closeDeck(false)
        }
    }

    Connections {
        target: CenterApi
        function onNotificationsJsonChanged() { win.reload() }
        function onNotificationsGroupJsonChanged() { win.reloadGroup() }
        function onNotificationsPointerInsideChanged() {
            if (CenterApi.notificationsPointerInside)
                hoverCloseTimer.stop()
            else
                win.armCloseDeck()
        }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
        function onFocusNotificationsRequested() {
            if (CenterApi.view === "notifications")
                panel.forceActiveFocus()
        }
        function onVisibleChanged() {
            if (CenterApi.visible && CenterApi.view === "notifications")
                win.present()
            else if (!CenterApi.visible || CenterApi.view !== "notifications")
                win.dismiss()
        }
        function onViewChanged() {
            if (CenterApi.visible && CenterApi.view === "notifications")
                win.present()
            else
                win.dismiss()
        }
    }

    Component.onCompleted: {
        Theme.applyJson(CenterApi.themeJson)
        reload()
        reloadGroup()
        if (CenterApi.visible && CenterApi.view === "notifications")
            win.present()
    }

    Item {
        id: panel
        Behavior on opacity { NumberAnimation { duration: Theme.animMs } }
        anchors.fill: parent
        focus: true
        clip: true

        HoverHandler {
            onHoveredChanged: {
                CenterApi.notificationsZoneHover("history", hovered)
            }
        }

        Keys.onPressed: function (event) {
            if (event.key === Qt.Key_Escape) {
                if (win.groupOpen) {
                    win.closeDeck(false)
                    event.accepted = true
                    return
                }
                CenterApi.requestHide()
                event.accepted = true
            }
        }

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
                spacing: 10
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        Label {
                            text: "Notificaciones"
                            color: Theme.c("text", "#f2f0ff")
                            font.pixelSize: 15
                            font.bold: true
                            Layout.fillWidth: true
                        }

                        Rectangle {
                            visible: unread > 0
                            radius: Theme.r(8)
                            color: Qt.alpha(Theme.c("accent"), 0.22)
                            implicitHeight: 22
                            implicitWidth: unreadLabel.implicitWidth + 12
                            Label {
                                id: unreadLabel
                                anchors.centerIn: parent
                                text: unread > 99 ? "99+" : ("" + unread)
                                color: Theme.c("text", "#f2f0ff")
                                font.pixelSize: 11
                                font.bold: true
                            }
                        }

                        Repeater {
                            // ThemeIconProvider often returns null for *-symbolic media icons;
                            // use compact Unicode glyphs that always paint.
                            model: [
                                {
                                    tip: win.paused ? "Reanudar" : "Pausa",
                                    glyph: win.paused ? "▶" : "❚❚",
                                    go: function () { CenterApi.notificationsTogglePaused() }
                                },
                                {
                                    tip: "Marcar leídas",
                                    glyph: "✓",
                                    enabled: win.unread > 0,
                                    go: function () { CenterApi.notificationsMarkAllRead() }
                                },
                                {
                                    tip: "Limpiar",
                                    glyph: "✕",
                                    enabled: win.count > 0,
                                    go: function () { CenterApi.notificationsClearAll() }
                                }
                            ]

                            delegate: ToolButton {
                                required property var modelData
                                flat: true
                                enabled: modelData.enabled !== false
                                implicitWidth: 30
                                implicitHeight: 30
                                ToolTip.visible: hovered
                                ToolTip.text: modelData.tip
                                ToolTip.delay: 400
                                onClicked: modelData.go()
                                contentItem: Text {
                                    text: modelData.glyph
                                    color: Theme.c("text", "#f2f0ff")
                                    opacity: parent.enabled ? 0.92 : 0.35
                                    font.pixelSize: modelData.glyph === "❚❚" ? 11 : 14
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }
                                background: Rectangle {
                                    radius: Theme.r(7)
                                    color: parent.hovered && parent.enabled
                                           ? Qt.alpha(Theme.c("text"), 0.08) : "transparent"
                                }
                            }
                        }
                    }

                    Label {
                        visible: paused
                        text: "En pausa · no se mostrarán toasts"
                        color: Theme.c("warning", "#fbbf24")
                        font.pixelSize: 11
                        Layout.fillWidth: true
                    }

                    ListView {
                        id: list
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 0
                        model: groupsModel
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: ScrollBar { width: 6; policy: ScrollBar.AsNeeded }

                        delegate: Item {
                            id: row
                            required property var modelData
                            required property int index
                            width: list.width
                            height: body.implicitHeight + 18

                            readonly property bool isGroup: (modelData.count || 0) > 1
                            readonly property bool activeGroup: win.hoverGroupIndex === index && win.groupOpen
                            readonly property var latest: modelData.latest || {}

                            Rectangle {
                                anchors.fill: parent
                                color: {
                                    if (row.activeGroup)
                                        return Qt.alpha(Theme.c("accent"), 0.10)
                                    if (rowHover.containsMouse)
                                        return Qt.alpha(Theme.c("text"), 0.04)
                                    return "transparent"
                                }
                                Behavior on color { ColorAnimation { duration: Theme.duration(120) } }
                            }

                            // Unread / critical accent
                            Rectangle {
                                anchors.left: parent.left
                                anchors.top: parent.top
                                anchors.bottom: parent.bottom
                                anchors.topMargin: 8
                                anchors.bottomMargin: 8
                                width: 3
                                radius: Theme.r(1)
                                visible: !latest.read || latest.urgency === 2
                                color: latest.urgency === 2
                                       ? Theme.c("error", "#f87171")
                                       : Theme.c("accent", "#8b5cf6")
                            }

                            MouseArea {
                                id: rowHover
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.LeftButton
                                cursorShape: Qt.PointingHandCursor
                                onEntered: {
                                    if (row.isGroup)
                                        win.armOpenGroup(modelData, index)
                                    else if (win.groupOpen)
                                        win.armCloseDeck()
                                }
                                // Do NOT close on exit — moving to another stacked
                                // row would fire exit→close before enter→open.
                                onClicked: {
                                    if (row.isGroup)
                                        win.openGroup(modelData, index)
                                    else
                                        win.activateItem(latest)
                                }
                            }

                            ColumnLayout {
                                id: body
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.leftMargin: 12
                                anchors.rightMargin: 8
                                spacing: 4
                                width: parent.width - 20

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 10

                                    Image {
                                        Layout.preferredWidth: win.iconSize
                                        Layout.preferredHeight: win.iconSize
                                        Layout.maximumWidth: win.iconSize
                                        Layout.maximumHeight: win.iconSize
                                        Layout.alignment: Qt.AlignTop
                                        width: win.iconSize
                                        height: win.iconSize
                                        sourceSize.width: win.iconSize
                                        sourceSize.height: win.iconSize
                                        fillMode: Image.PreserveAspectCrop
                                        asynchronous: true
                                        cache: true
                                        source: win.iconSource(latest)
                                    }

                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 1
                                        RowLayout {
                                            Layout.fillWidth: true
                                            spacing: 6
                                            Label {
                                                text: modelData.app_name || "App"
                                                color: Theme.c("text", "#f2f0ff")
                                                font.pixelSize: 12
                                                font.bold: true
                                                elide: Text.ElideRight
                                                Layout.fillWidth: true
                                            }
                                            Rectangle {
                                                visible: row.isGroup
                                                radius: Theme.r(7)
                                                color: Qt.alpha(Theme.c("accent"), 0.2)
                                                implicitHeight: 18
                                                implicitWidth: Math.max(18, countLab.implicitWidth + 8)
                                                Label {
                                                    id: countLab
                                                    anchors.centerIn: parent
                                                    text: "" + (modelData.count || 0)
                                                    color: Theme.c("text", "#f2f0ff")
                                                    font.pixelSize: 10
                                                    font.bold: true
                                                }
                                            }
                                            Label {
                                                text: CenterApi.formatNotificationTime(latest.timestamp || 0)
                                                color: Theme.c("text_muted", "#a9a4d6")
                                                font.pixelSize: 10
                                            }
                                        }
                                        Label {
                                            text: modelData.title || latest.summary || ""
                                            color: Theme.c("text", "#f2f0ff")
                                            font.pixelSize: 12
                                            wrapMode: Text.WordWrap
                                            maximumLineCount: 2
                                            elide: Text.ElideRight
                                            Layout.fillWidth: true
                                        }
                                        Label {
                                            visible: !!(latest.body) && !row.isGroup
                                            text: latest.body || ""
                                            color: Theme.c("text_muted", "#a9a4d6")
                                            font.pixelSize: 11
                                            wrapMode: Text.WordWrap
                                            maximumLineCount: 2
                                            elide: Text.ElideRight
                                            Layout.fillWidth: true
                                        }
                                        Label {
                                            visible: row.isGroup
                                            text: "Pasa el cursor para ver la pila"
                                            color: Theme.c("text_muted", "#a9a4d6")
                                            font.pixelSize: 10
                                            opacity: rowHover.containsMouse || row.activeGroup ? 1 : 0.7
                                        }
                                    }

                                    Row {
                                        spacing: 2
                                        z: 2
                                        ToolButton {
                                            flat: true
                                            implicitWidth: 26
                                            implicitHeight: 26
                                            ToolTip.visible: hovered
                                            ToolTip.text: win.isMuted(modelData.app_key) ? "Activar sonido" : "Silenciar app"
                                            onClicked: CenterApi.notificationsToggleAppMute(modelData.app_key || "")
                                            contentItem: Text {
                                                text: win.isMuted(modelData.app_key) ? "∅" : "♪"
                                                color: Theme.c("text", "#f2f0ff")
                                                font.pixelSize: 13
                                                horizontalAlignment: Text.AlignHCenter
                                                verticalAlignment: Text.AlignVCenter
                                            }
                                            background: Rectangle {
                                                radius: Theme.r(5)
                                                color: parent.hovered ? Qt.alpha(Theme.c("text"), 0.08) : "transparent"
                                            }
                                        }
                                        ToolButton {
                                            flat: true
                                            implicitWidth: 26
                                            implicitHeight: 26
                                            ToolTip.visible: hovered
                                            ToolTip.text: win.isBlocked(modelData.app_key) ? "Permitir app" : "Bloquear app"
                                            onClicked: CenterApi.notificationsToggleAppBlocked(modelData.app_key || "")
                                            contentItem: Text {
                                                text: win.isBlocked(modelData.app_key) ? "⊘" : "◉"
                                                color: Theme.c("text", "#f2f0ff")
                                                font.pixelSize: 13
                                                horizontalAlignment: Text.AlignHCenter
                                                verticalAlignment: Text.AlignVCenter
                                            }
                                            background: Rectangle {
                                                radius: Theme.r(5)
                                                color: parent.hovered ? Qt.alpha(Theme.c("text"), 0.08) : "transparent"
                                            }
                                        }
                                        ToolButton {
                                            flat: true
                                            implicitWidth: 26
                                            implicitHeight: 26
                                            ToolTip.visible: hovered
                                            ToolTip.text: "Descartar"
                                            onClicked: {
                                                if (row.isGroup)
                                                    CenterApi.notificationsDismissMany(JSON.stringify(modelData.ids || []))
                                                else
                                                    CenterApi.notificationsDismiss(latest.id)
                                            }
                                            contentItem: Text {
                                                text: "✕"
                                                color: Theme.c("text_muted", "#a9a4d6")
                                                font.pixelSize: 13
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

                                Flow {
                                    Layout.fillWidth: true
                                    Layout.leftMargin: win.iconSize + 10
                                    spacing: 6
                                    visible: !row.isGroup && (latest.actions || []).length > 0
                                    Repeater {
                                        model: latest.actions || []
                                        delegate: Button {
                                            required property var modelData
                                            flat: true
                                            padding: 6
                                            leftPadding: 10
                                            rightPadding: 10
                                            text: modelData.label || modelData.key
                                            onClicked: CenterApi.notificationsInvoke(latest.id, modelData.key, false)
                                            contentItem: Text {
                                                text: parent.text
                                                color: Theme.c("accent", "#8b5cf6")
                                                font.pixelSize: 11
                                            }
                                            background: Rectangle {
                                                radius: Theme.r(6)
                                                color: parent.hovered
                                                       ? Qt.alpha(Theme.c("accent"), 0.16)
                                                       : Qt.alpha(Theme.c("accent"), 0.08)
                                            }
                                        }
                                    }
                                }
                            }

                            Rectangle {
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.bottom: parent.bottom
                                anchors.leftMargin: 12
                                anchors.rightMargin: 8
                                height: 1
                                color: Theme.c("border", "#3a3358")
                                opacity: 0.45
                            }
                        }

                        Label {
                            anchors.centerIn: parent
                            visible: groupsModel.length === 0
                            text: "Sin notificaciones"
                            color: Theme.c("text_muted", "#a9a4d6")
                            font.pixelSize: 13
                        }
                    }
                }
            }
        }
    }
