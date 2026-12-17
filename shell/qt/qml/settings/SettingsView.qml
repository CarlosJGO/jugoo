import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

Item {
    id: root
    property string categoryId: CenterApi.category
    property var catalog: ({ categories: [], values: {} })

    // Keys rendered by dedicated editors (skip generic SettingRow).
    readonly property var customKeys: ({
        "general.profile_fields_json": true,
        "general.aplicaciones_inicio_json": true,
        "general.avatar_path": true,
        "general.machine_image_path": true,
        "general.avatar_crop": true,
        "general.machine_image_crop": true,
        "pantalla.lock_wallpaper_mode": true,
        "pantalla.lock_wallpaper_path": true,
        "pantalla.desktop_wallpaper_path": true,
        "sddm.background_mode": true,
        "sddm.background_path": true,
        "layout.modules_json": true,
        "widgets.workspace_accent_colors_json": true,
        "widgets.task_categories_json": true,
        "widgets.task_priorities_json": true,
        "tema.active": true
    })

    function reload() {
        try {
            catalog = JSON.parse(CenterApi.settingsJson || "{}")
        } catch (e) {
            catalog = { categories: [], values: {} }
        }
    }

    function currentCategory() {
        var cats = catalog.categories || []
        for (var i = 0; i < cats.length; ++i) {
            if (cats[i].id === categoryId)
                return cats[i]
        }
        return cats.length ? cats[0] : null
    }

    function genericSettings() {
        var cat = root.currentCategory()
        if (!cat)
            return []
        return (cat.settings || []).filter(function (s) {
            return !root.customKeys[s.key]
        })
    }

    function settingDef(key) {
        var cat = root.currentCategory()
        if (!cat)
            return null
        var settings = cat.settings || []
        for (var i = 0; i < settings.length; ++i) {
            if (settings[i].key === key)
                return settings[i]
        }
        // Search all categories (avatar defs live in general).
        var cats = catalog.categories || []
        for (var c = 0; c < cats.length; ++c) {
            var list = cats[c].settings || []
            for (var j = 0; j < list.length; ++j) {
                if (list[j].key === key)
                    return list[j]
            }
        }
        return null
    }

    Connections {
        target: CenterApi
        function onSettingsJsonChanged() { root.reload() }
        function onCategoryChanged() { root.categoryId = CenterApi.category }
    }

    Component.onCompleted: reload()

    ColumnLayout {
        anchors.fill: parent
        spacing: 8

        Text {
            text: {
                var cat = root.currentCategory()
                return cat ? cat.title : "Configuración"
            }
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 18
            font.bold: true
        }
        Text {
            visible: {
                var cat = root.currentCategory()
                return !!(cat && cat.subtitle)
            }
            text: {
                var cat = root.currentCategory()
                return cat ? (cat.subtitle || "") : ""
            }
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 12
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        Flickable {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: width
            contentHeight: settingsColumn.implicitHeight
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            ColumnLayout {
                id: settingsColumn
                width: parent.width
                spacing: 10

                // —— Atajos ——
                Loader {
                    Layout.fillWidth: true
                    active: root.categoryId === "atajos"
                    visible: active
                    height: active && item ? item.implicitHeight : 0
                    sourceComponent: ShortcutSettings { width: settingsColumn.width }
                }

                // —— General ——
                Loader {
                    Layout.fillWidth: true
                    active: root.categoryId === "general"
                    visible: active
                    height: active && item ? item.implicitHeight : 0
                    sourceComponent: ColumnLayout {
                        spacing: 10
                        width: settingsColumn.width
                        ImagePathEditor {
                            Layout.fillWidth: true
                            definition: root.settingDef("general.avatar_path") || ({ key: "general.avatar_path", label: "Avatar" })
                            value: (root.catalog.values || {})["general.avatar_path"] || ""
                            cropValue: (root.catalog.values || {})["general.avatar_crop"] || ""
                        }
                        ImagePathEditor {
                            Layout.fillWidth: true
                            definition: root.settingDef("general.machine_image_path") || ({ key: "general.machine_image_path", label: "Foto de la PC" })
                            value: (root.catalog.values || {})["general.machine_image_path"] || ""
                            cropValue: (root.catalog.values || {})["general.machine_image_crop"] || ""
                        }
                        ProfileFieldsEditor {
                            Layout.fillWidth: true
                            value: (root.catalog.values || {})["general.profile_fields_json"] || "[]"
                        }
                        StartupAppsEditor {
                            Layout.fillWidth: true
                            value: (root.catalog.values || {})["general.aplicaciones_inicio_json"] || "[]"
                        }
                    }
                }

                // —— Pantalla y bloqueo ——
                Loader {
                    Layout.fillWidth: true
                    active: root.categoryId === "pantalla_bloqueo"
                    visible: active
                    height: active && item ? item.implicitHeight : 0
                    sourceComponent: ColumnLayout {
                        spacing: 10
                        width: settingsColumn.width
                        MonitorsEditor {
                            Layout.fillWidth: true
                        }
                        DesktopWallpaperEditor {
                            Layout.fillWidth: true
                            value: (root.catalog.values || {})["pantalla.desktop_wallpaper_path"] || ""
                        }
                        WallpaperEditor {
                            Layout.fillWidth: true
                            title: "Fondo de bloqueo"
                            description: "Vista previa completa. Aleatorio usa el pool de hyprlock."
                            modeKey: "pantalla.lock_wallpaper_mode"
                            pathKey: "pantalla.lock_wallpaper_path"
                            values: root.catalog.values || {}
                        }
                        WallpaperEditor {
                            Layout.fillWidth: true
                            title: "Fondo de inicio (SDDM)"
                            description: "Fondo de la pantalla de login."
                            modeKey: "sddm.background_mode"
                            pathKey: "sddm.background_path"
                            values: root.catalog.values || {}
                        }
                    }
                }

                // —— Layout ——
                Loader {
                    Layout.fillWidth: true
                    active: root.categoryId === "layout"
                    visible: active
                    height: active && item ? item.implicitHeight : 0
                    sourceComponent: LayoutPreview {
                        value: (root.catalog.values || {})["layout.modules_json"] || "[]"
                    }
                }

                // —— Widgets: accents + taxonomies ——
                Loader {
                    Layout.fillWidth: true
                    active: root.categoryId === "widgets"
                    visible: active
                    height: active && item ? item.implicitHeight : 0
                    sourceComponent: ColumnLayout {
                        spacing: 10
                        width: settingsColumn.width
                        AccentColorsEditor {
                            Layout.fillWidth: true
                            value: (root.catalog.values || {})["widgets.workspace_accent_colors_json"] || "{}"
                        }
                        JsonListEditor {
                            Layout.fillWidth: true
                            settingKey: "widgets.task_categories_json"
                            title: "Categorías de tareas"
                            description: "Se eligen al crear una tarea."
                            mode: "category"
                            maxItems: 24
                            value: (root.catalog.values || {})["widgets.task_categories_json"] || "[]"
                        }
                        JsonListEditor {
                            Layout.fillWidth: true
                            settingKey: "widgets.task_priorities_json"
                            title: "Prioridades de tareas"
                            description: "Orden y peso para clasificar urgencia."
                            mode: "priority"
                            maxItems: 16
                            value: (root.catalog.values || {})["widgets.task_priorities_json"] || "[]"
                        }
                    }
                }

                // —— Tema (selector de temas pendiente en Qt) ——
                Loader {
                    Layout.fillWidth: true
                    active: root.categoryId === "tema"
                    visible: active
                    height: active && item ? item.implicitHeight : 0
                    sourceComponent: Rectangle {
                        radius: Theme.r(12)
                        color: Theme.surface("surface_alt")
                        border.color: Theme.c("border", "#3a3358")
                        border.width: 1
                        implicitHeight: temaNote.implicitHeight + 24
                        Text {
                            id: temaNote
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 12
                            wrapMode: Text.WordWrap
                            color: Theme.c("text_muted", "#a9a4d6")
                            font.pixelSize: 12
                            text: "El selector de temas activos aún no está migrado a Qt. Usa el menú GTK o deja este apartado vacío por ahora; el resto de opciones de Tema siguen abajo."
                        }
                    }
                }

                // —— Generic rows ——
                Repeater {
                    model: root.genericSettings()
                    delegate: ColumnLayout {
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        spacing: 4

                        Text {
                            visible: {
                                var section = modelData.section || ""
                                if (!section)
                                    return false
                                var settings = root.genericSettings()
                                var idx = index
                                if (idx <= 0)
                                    return true
                                return (settings[idx - 1].section || "") !== section
                            }
                            text: modelData.section || ""
                            color: Theme.c("text", "#f2f0ff")
                            font.pixelSize: 13
                            font.bold: true
                            Layout.topMargin: 6
                        }

                        SettingRow {
                            Layout.fillWidth: true
                            definition: modelData
                            value: (root.catalog.values || {})[modelData.key]
                        }
                    }
                }
            }
        }
    }
}
