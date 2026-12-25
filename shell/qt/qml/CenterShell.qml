import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "components"
import "apps"
import "settings"

Item {
    id: root
    anchors.fill: parent
    focus: true
    // Its window is still on its way back to the bar.
    property bool held: false
    readonly property bool shown: CenterApi.visible || held

    // shell/config.py: LEFT 200, RIGHT 220, CENTER search 440 / settings 560
    readonly property int leftRail: 200
    readonly property int rightRail: 220
    readonly property int centerWidth: CenterApi.view === "settings" ? 560 : 440

    // Soft shadow sits in the Window's shadowPad — must NOT extend past the
    // transparent window or Hyprland/Qt clip the rounded corners.
    Rectangle {
        anchors.fill: card
        anchors.margins: -10
        radius: Theme.radius + 8
        color: Qt.alpha(Theme.c("background"), 0.35)
        z: 0
        opacity: root.shown ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.animMs; easing.type: Easing.OutCubic } }
    }

    Rectangle {
        id: card
        // Fill the padded area exactly (1032×560). A wider fixed width used to
        // overflow the window and shear off left/right radii.
        anchors.fill: parent
        radius: Theme.radius
        color: "transparent"
        border.width: 1
        ThemeSurface {
            anchors.fill: parent
            z: -1
            radius: Theme.radius
            drawRim: true
        }

        border.color: Theme.c("border", "#3a3358")
        clip: true
        z: 1
        scale: root.shown ? 1 : 0.97
        opacity: root.shown ? 1 : 0
        transformOrigin: Item.Center

        Behavior on opacity { NumberAnimation { duration: Theme.animMs; easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: Theme.animMs; easing.type: Easing.OutCubic } }

        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            height: 2
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 0.35; color: Theme.c("accent", "#8b5cf6") }
                GradientStop { position: 0.65; color: Theme.c("secondary", "#a78bfa") }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }

        RowLayout {
            anchors.fill: parent
            anchors.margins: 14
            anchors.topMargin: 18
            spacing: 12

            Rectangle {
                Layout.preferredWidth: root.leftRail
                Layout.maximumWidth: root.leftRail
                Layout.minimumWidth: root.leftRail
                Layout.fillHeight: true
                radius: Math.max(0, Theme.radius - Theme.r(4))
                color: Theme.surface("surface_alt")
                border.width: 1
                border.color: Theme.c("border", "#3a3358")
                clip: true

                UserPane {
                    anchors.fill: parent
                    anchors.margins: 12
                }
            }

            Item {
                Layout.preferredWidth: 560
                Layout.minimumWidth: 560
                Layout.maximumWidth: 560
                Layout.fillHeight: true

                StackLayout {
                    anchors.fill: parent
                    currentIndex: CenterApi.view === "settings" ? 1 : 0
                    AppsView {}
                    SettingsView {}
                }
            }

            Rectangle {
                Layout.preferredWidth: root.rightRail
                Layout.maximumWidth: root.rightRail
                Layout.minimumWidth: root.rightRail
                Layout.fillHeight: true
                radius: Math.max(0, Theme.radius - Theme.r(4))
                color: Theme.surface("surface_alt")
                border.width: 1
                border.color: Theme.c("border", "#3a3358")

                Flickable {
                    anchors.fill: parent
                    anchors.margins: 8
                    contentHeight: navColumn.implicitHeight
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    ColumnLayout {
                        id: navColumn
                        width: parent.width
                        spacing: 4

                        NavButton {
                            Layout.fillWidth: true
                            text: "Buscar"
                            active: CenterApi.view === "search"
                            onClicked: {
                                CenterApi.openSearch()
                            }
                        }

                        Repeater {
                            model: {
                                try {
                                    var parsed = JSON.parse(CenterApi.settingsJson || "{}")
                                    return parsed.categories || []
                                } catch (e) {
                                    return []
                                }
                            }
                            delegate: NavButton {
                                required property var modelData
                                Layout.fillWidth: true
                                text: modelData.title
                                active: CenterApi.view === "settings" && CenterApi.category === modelData.id
                                onClicked: CenterApi.setCategory(modelData.id)
                            }
                        }
                    }
                }
            }
        }
    }

    Keys.onPressed: function (event) {
        if (event.key === Qt.Key_Escape) {
            CenterApi.requestHide()
            event.accepted = true
        }
    }

    Connections {
        target: CenterApi
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
        function onVisibleChanged() {
            if (CenterApi.visible)
                root.forceActiveFocus()
        }
    }

    Component.onCompleted: Theme.applyJson(CenterApi.themeJson)
}
