import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

Item {
    id: root
    property string categoryId: CenterApi.category
    property var catalog: ({ categories: [], values: {} })

    // Keys with their own editor, shown where the catalog places them.
    readonly property var editors: ({
        "general.avatar_path": imageEditor,
        "general.machine_image_path": imageEditor,
        "general.profile_fields_json": profileFieldsEditor,
        "general.aplicaciones_inicio_json": startupAppsEditor,
        "tema.active": themeEditor,
        "apariencia.window_border_focus": windowBorderEditor,
        "pantalla.desktop_wallpaper_path": desktopWallpaperEditor,
        "pantalla.lock_wallpaper_mode": lockWallpaperEditor,
        "sddm.background_mode": loginWallpaperEditor,
        "sddm.enabled": sddmEditor,
        "modo_noche.enabled": nightModeEditor,
        "clima.ciudad_json": weatherCityEditor,
        "layout.modules_json": layoutEditor,
        "widgets.workspace_accent_colors_json": accentColorsEditor,
        "widgets.task_categories_json": taskCategoriesEditor,
        "widgets.task_priorities_json": taskPrioritiesEditor,
        "barra.keyboard_cat_style": keyboardCatEditor,
        "barra.keyboard_cat_walk_minutes": catWalkEditor,
        "barra.keyboard_cat_idle_seconds": catIdleEditor,
        "cursores.tema": cursorEditor,
        "barra.widget_scale": widgetSizesEditor,
        "multimedia.notification_sound_path": soundEditor,
        "multimedia.startup_sound_path": soundEditor
    })
    // Saved by the editor of another key.
    readonly property var coveredKeys: CenterApi.coveredSettings
    // Rows of the open page. Replaced only when the page itself changes: a new
    // value must not rebuild the editors (they would lose focus and drafts).
    property var rows: []
    property string rowsSignature: ""

    function reload() {
        try {
            catalog = JSON.parse(CenterApi.settingsJson || "{}")
        } catch (e) {
            catalog = { categories: [], values: {} }
        }
        refreshRows()
    }
    // Where the cat bubble was: vetoing one rebuilds its editor.
    property real catListY: -1
    onCategoryIdChanged: {
        catListY = -1
        refreshRows()
        flick.contentY = 0
    }

    function currentCategory() {
        var cats = catalog.categories || []
        for (var i = 0; i < cats.length; ++i) {
            if (cats[i].id === categoryId)
                return cats[i]
        }
        return cats.length ? cats[0] : null
    }

    function refreshRows() {
        var cat = root.currentCategory()
        var next = ((cat && cat.settings) || []).filter(function (s) {
            return !root.coveredKeys[s.key]
        })
        var signature = JSON.stringify([root.categoryId, next])
        if (signature === rowsSignature)
            return
        rowsSignature = signature
        rows = next
    }

    // A setting opened from the search: bring its card into view and light it up.
    property string litKey: ""
    function reveal(key) {
        litKey = key
        flick.contentY = 0
        litTimer.restart()
        if (key) revealTimer.restart()
    }
    function scrollToLit() {
        for (var i = 0; i < rows.length; ++i) {
            if (rows[i].key !== litKey) continue
            var item = settingRows.itemAt(i)
            if (item) flick.contentY = Math.max(0, Math.min(item.y - 40, flick.contentHeight - flick.height))
            return
        }
    }
    // The cards of the page need a moment to be laid out.
    Timer { id: revealTimer; interval: 60; onTriggered: root.scrollToLit() }
    Timer { id: litTimer; interval: 2200; onTriggered: root.litKey = "" }

    function valueOf(key) {
        return (root.catalog.values || {})[key]
    }

    Connections {
        target: CenterApi
        function onSettingsJsonChanged() { root.reload() }
        function onCategoryChanged() { root.categoryId = CenterApi.category }
        function onSettingRequested(key) { root.reveal(key) }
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
            id: flick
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

                // —— Pantalla: monitores (no SettingDef behind them) ——
                Loader {
                    Layout.fillWidth: true
                    active: root.categoryId === "pantalla"
                    visible: active
                    sourceComponent: MonitorsEditor {}
                }

                // —— Notificaciones: apps silenciadas y bloqueadas (no SettingDef behind them) ——
                Loader {
                    Layout.fillWidth: true
                    active: root.categoryId === "notificaciones"
                    visible: active
                    sourceComponent: AppRulesEditor {}
                }

                // —— Settings of the page, in catalog order ——
                Repeater {
                    id: settingRows
                    model: root.rows
                    delegate: ColumnLayout {
                        id: row
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        spacing: 4

                        Text {
                            objectName: "section-" + row.modelData.section
                            visible: !!row.modelData.section
                                     && (row.index === 0 || root.rows[row.index - 1].section !== row.modelData.section)
                            text: row.modelData.section || ""
                            color: Theme.c("text", "#f2f0ff")
                            font.pixelSize: 13
                            font.bold: true
                            Layout.topMargin: 6
                        }

                        Loader {
                            objectName: "setting-" + row.modelData.key
                            // Read by the editors below through 'parent'.
                            readonly property var definition: row.modelData
                            Layout.fillWidth: true
                            sourceComponent: root.editors[row.modelData.key] || genericRow
                            Rectangle {
                                objectName: "lit-" + row.modelData.key
                                z: 1
                                anchors.fill: parent
                                radius: Theme.r(12)
                                color: "transparent"
                                border.width: 2
                                border.color: Theme.c("accent")
                                opacity: root.litKey === row.modelData.key ? 1 : 0
                                visible: opacity > 0
                                Behavior on opacity { NumberAnimation { duration: Theme.duration(300) } }
                            }
                        }
                    }
                }
            }
        }
    }

    Component {
        id: genericRow
        SettingRow {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key)
        }
    }
    Component {
        id: sddmEditor
        SddmEditor {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key)
        }
    }
    Component {
        id: weatherCityEditor
        WeatherCityEditor {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key) || ""
        }
    }
    Component {
        id: nightModeEditor
        NightModeEditor {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key)
        }
    }
    Component {
        id: imageEditor
        ImagePathEditor {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key) || ""
            cropValue: root.valueOf(cropKey) || ""
        }
    }
    Component {
        id: keyboardCatEditor
        KeyboardCatEditor {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key) || ""
            catalog: root.catalog
            startY: root.catListY
            onListYChanged: root.catListY = listY
        }
    }
    Component {
        id: catWalkEditor
        RangeEditor {
            name: "cat-walk"
            definition: parent ? parent.definition : ({})
            values: root.catalog.values || ({})
        }
    }
    Component {
        id: catIdleEditor
        RangeEditor {
            name: "cat-idle"
            definition: parent ? parent.definition : ({})
            values: root.catalog.values || ({})
        }
    }
    Component {
        id: windowBorderEditor
        WindowBorderEditor {
            definition: parent ? parent.definition : ({})
            values: root.catalog.values || ({})
        }
    }
    Component {
        id: cursorEditor
        CursorEditor {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key) || ""
        }
    }
    Component {
        id: widgetSizesEditor
        WidgetSizesEditor {
            definition: parent ? parent.definition : ({})
            catalog: root.catalog
        }
    }
    Component {
        id: soundEditor
        SoundPathEditor {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key) || ""
        }
    }
    Component {
        id: profileFieldsEditor
        ProfileFieldsEditor { value: root.valueOf("general.profile_fields_json") || "[]" }
    }
    Component {
        id: startupAppsEditor
        StartupAppsEditor { value: root.valueOf("general.aplicaciones_inicio_json") || "[]" }
    }
    Component {
        id: desktopWallpaperEditor
        DesktopWallpaperEditor { value: root.valueOf("pantalla.desktop_wallpaper_path") || "" }
    }
    Component {
        id: lockWallpaperEditor
        WallpaperEditor {
            title: "Fondo de bloqueo"
            description: "Vista previa completa. Aleatorio usa el pool de hyprlock."
            modeKey: "pantalla.lock_wallpaper_mode"
            pathKey: "pantalla.lock_wallpaper_path"
            values: root.catalog.values || {}
        }
    }
    Component {
        id: loginWallpaperEditor
        WallpaperEditor {
            title: "Fondo de inicio (SDDM)"
            description: "Fondo de la pantalla de login."
            modeKey: "sddm.background_mode"
            pathKey: "sddm.background_path"
            values: root.catalog.values || {}
        }
    }
    Component {
        id: layoutEditor
        LayoutPreview { value: root.valueOf("layout.modules_json") || "[]" }
    }
    Component {
        id: accentColorsEditor
        AccentColorsEditor { value: root.valueOf("widgets.workspace_accent_colors_json") || "{}" }
    }
    Component {
        id: taskCategoriesEditor
        JsonListEditor {
            settingKey: "widgets.task_categories_json"
            title: "Categorías de tareas"
            description: "Se eligen al crear una tarea."
            mode: "category"
            maxItems: 24
            value: root.valueOf("widgets.task_categories_json") || "[]"
        }
    }
    Component {
        id: taskPrioritiesEditor
        JsonListEditor {
            settingKey: "widgets.task_priorities_json"
            title: "Prioridades de tareas"
            description: "Orden y peso para clasificar urgencia."
            mode: "priority"
            maxItems: 16
            value: root.valueOf("widgets.task_priorities_json") || "[]"
        }
    }
    Component {
        id: themeEditor
        ThemeEditor {
            definition: parent ? parent.definition : ({})
            value: root.valueOf(definition.key) || ""
            colorMode: root.valueOf("color.mode") || "off"
        }
    }
}
