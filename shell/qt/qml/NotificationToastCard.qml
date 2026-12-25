import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

Window {
    id: cardWindow
    objectName: "jugoo-qt-notification-toast-" + (note.id || 0)
    title: note.window_title || ("Jugoo Qt Notification Toast " + (note.id || 0))
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
    transientParent: null
    visible: false
    property var note: ({})
    property bool whisper: false
    property int cardHeight: 96
    width: whisper ? 300 : 340
    height: cardHeight
    minimumWidth: width
    maximumWidth: width
    minimumHeight: cardHeight
    maximumHeight: cardHeight
    property bool retiring: false
    property bool motionEnabled: true

    function retire(immediate) {
        if (immediate) {
            visible = false
            destroy()
        } else {
            retiring = true
            if (!whisper && letter.moves) { glass.stop(); CenterApi.glass(title, false) }
            letter.leave()
        }
    }
    Component.onCompleted: letter.arrive()
    // Its rule maps it without blur: there is only an envelope in the middle.
    onVisibleChanged: if (visible && !whisper && !letter.busy) glass.restart()
    Timer { id: glass; interval: 60; onTriggered: CenterApi.glass(cardWindow.title, true) }
    Letter {
        id: letter
        objectName: "letter"
        z: 1
        anchors.fill: parent
        card: cardContent
        still: !cardWindow.motionEnabled
        whisper: cardWindow.whisper
        urgent: cardWindow.note.urgency === 2
        onArrived: if (!cardWindow.whisper) glass.restart()
        onGone: { cardWindow.visible = false; cardWindow.destroy() }
    }
    Rectangle {
        id: cardContent
        enabled: !cardWindow.retiring
        width: cardWindow.width
        height: cardWindow.cardHeight
        radius: Theme.r(cardWindow.whisper ? 16 : 10)
        color: hover.hovered ? Qt.alpha(Theme.c("surface_hover"), 0.28) : "transparent"
        border.width: 1
        ThemeSurface {
            anchors.fill: parent
            z: -1
            radius: cardContent.radius
            drawRim: false
        }

        border.color: cardWindow.note.urgency === 2 ? Theme.c("error", "#f87171") : Theme.c("border", "#3a3358")
        clip: true
        HoverHandler {
            id: hover
            onHoveredChanged: CenterApi.toastEvent(cardWindow.note.id, "hover", hovered, "")
        }
        TapHandler {
            onTapped: CenterApi.toastEvent(cardWindow.note.id, "activate", false, "")
        }
        RowLayout {
            anchors.fill: parent
            anchors.margins: cardWindow.whisper ? 6 : 8
            spacing: 8
            Image {
                Layout.preferredWidth: cardWindow.whisper ? 16 : 24
                Layout.preferredHeight: width
                fillMode: Image.PreserveAspectFit
                source: {
                    var item = cardWindow.note
                    if (item.image_url) return item.image_url
                    var icon = item.icon_name || item.app_icon || "dialog-information-symbolic"
                    if (icon.indexOf("file:") === 0) return icon
                    if (icon.indexOf("/") === 0) return "file://" + icon
                    return "image://themeIcon/" + icon
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Label {
                    visible: !cardWindow.whisper
                    text: cardWindow.note.app_name || "Notificación"
                    textFormat: Text.PlainText
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 10
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
                Label {
                    text: cardWindow.whisper
                          ? (cardWindow.note.whisper_title || cardWindow.note.summary || cardWindow.note.app_name || "Notificación")
                            + ((cardWindow.note.whisper_body || "") ? " · " + cardWindow.note.whisper_body : "")
                          : (cardWindow.note.summary || cardWindow.note.app_name || "Notificación")
                    textFormat: Text.PlainText
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 12
                    font.bold: true
                    maximumLineCount: 1
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
                Label {
                    visible: !cardWindow.whisper && !!cardWindow.note.body
                    text: cardWindow.note.body || ""
                    textFormat: Text.PlainText
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
                Row {
                    visible: !cardWindow.whisper && (cardWindow.note.actions || []).some(function(a) { return a.key !== "default" })
                    spacing: 4
                    Repeater {
                        model: (cardWindow.note.actions || []).filter(function(a) { return a.key !== "default" }).slice(0, 2)
                        delegate: Button {
                            required property var modelData
                            text: modelData.label
                            implicitHeight: 23
                            width: Math.min(120, implicitWidth)
                            onClicked: CenterApi.toastEvent(cardWindow.note.id, "action", false, modelData.key)
                            contentItem: Text {
                                text: parent.text
                                color: Theme.c("text", "#f2f0ff")
                                font.pixelSize: 11
                                elide: Text.ElideRight
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                            background: Rectangle {
                                radius: Theme.r(5)
                                color: parent.hovered ? Theme.c("border", "#3a3358") : Theme.surface("surface_alt")
                            }
                        }
                    }
                }
            }
            ToolButton {
                visible: !cardWindow.whisper
                text: "✕"
                implicitWidth: 24
                implicitHeight: 24
                onClicked: CenterApi.toastEvent(cardWindow.note.id, "close", false, "")
                contentItem: Text {
                    text: parent.text
                    color: Theme.c("text", "#f2f0ff")
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }
    }
}
