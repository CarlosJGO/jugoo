import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

Item {
    id: root

    property var profile: ({
        display_name: "",
        username: "",
        avatar_url: "",
        machine_image_url: "",
        hostname: "PC",
        fields: [],
        hardware: []
    })

    function reload() {
        try {
            profile = JSON.parse(CenterApi.profileJson || "{}")
        } catch (e) {
            profile = {
                display_name: "",
                username: "",
                avatar_url: "",
                machine_image_url: "",
                hostname: "PC",
                fields: [],
                hardware: []
            }
        }
    }

    Connections {
        target: CenterApi
        function onProfileJsonChanged() { root.reload() }
    }

    Component.onCompleted: reload()

    Flickable {
        anchors.fill: parent
        contentHeight: body.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        ColumnLayout {
            id: body
            width: parent.width
            spacing: 10

            Item {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 120
                Layout.preferredHeight: 120

                Rectangle {
                    anchors.fill: parent
                    radius: width / 2
                    color: Theme.surface("surface_alt")
                    border.width: 1
                    border.color: Theme.c("border", "#3a3358")
                    clip: true

                    Image {
                        id: avatarImg
                        anchors.fill: parent
                        // Decode larger than display so the circle stays sharp.
                        source: root.profile.avatar_url || ""
                        sourceSize.width: 256
                        sourceSize.height: 256
                        fillMode: Image.PreserveAspectCrop
                        smooth: true
                        mipmap: true
                        asynchronous: true
                        visible: status === Image.Ready
                    }

                    Image {
                        anchors.centerIn: parent
                        width: 56
                        height: 56
                        visible: !avatarImg.visible
                        source: "image://themeIcon/avatar-default-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
                        sourceSize.width: 56
                        sourceSize.height: 56
                    }
                }
            }

            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: root.profile.display_name || "Usuario"
                color: Theme.c("text", "#f2f0ff")
                font.pixelSize: 15
                font.bold: true
                wrapMode: Text.WordWrap
            }

            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: root.profile.username ? ("@" + root.profile.username) : ""
                color: Theme.c("text_muted", "#a9a4d6")
                font.pixelSize: 12
                visible: text.length > 0
            }

            Repeater {
                model: root.profile.fields || []
                delegate: ColumnLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 2
                    Text {
                        text: modelData.title || ""
                        color: Theme.c("text_muted", "#a9a4d6")
                        font.pixelSize: 11
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                    }
                    Text {
                        text: modelData.value || ""
                        color: Theme.c("text", "#f2f0ff")
                        font.pixelSize: 12
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.topMargin: 4
                Layout.bottomMargin: 4
                height: 1
                color: Theme.c("border", "#3a3358")
                opacity: 0.7
            }

            Item {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 96
                Layout.preferredHeight: 96

                Rectangle {
                    anchors.fill: parent
                    radius: Theme.r(16)
                    color: Theme.surface("surface_alt")
                    border.width: 1
                    border.color: Theme.c("border", "#3a3358")
                    clip: true

                    Image {
                        id: machineImg
                        anchors.fill: parent
                        source: root.profile.machine_image_url || ""
                        sourceSize.width: 256
                        sourceSize.height: 256
                        fillMode: Image.PreserveAspectCrop
                        smooth: true
                        mipmap: true
                        asynchronous: true
                        visible: status === Image.Ready
                    }

                    Image {
                        anchors.centerIn: parent
                        width: 40
                        height: 40
                        visible: !machineImg.visible
                        source: "image://themeIcon/computer-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
                        sourceSize.width: 40
                        sourceSize.height: 40
                    }
                }
            }

            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: root.profile.hostname || "PC"
                color: Theme.c("text", "#f2f0ff")
                font.pixelSize: 14
                font.bold: true
                wrapMode: Text.WordWrap
            }

            Repeater {
                model: root.profile.hardware || []
                delegate: RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 6
                    Text {
                        text: modelData.key || ""
                        color: Theme.c("text_muted", "#a9a4d6")
                        font.pixelSize: 11
                        font.bold: true
                    }
                    Text {
                        Layout.fillWidth: true
                        text: modelData.value || ""
                        color: Theme.c("text", "#f2f0ff")
                        font.pixelSize: 11
                        elide: Text.ElideRight
                        horizontalAlignment: Text.AlignRight
                    }
                }
            }
        }
    }
}
