pragma Singleton
import QtQuick

QtObject {
    id: root

    property var colors: ({
        background: "#0b1020",
        surface: "#141a2e",
        surface_alt: "#1c243c",
        surface_hover: "#18213a",
        surface_active: "#202c50",
        primary: "#8b5cf6",
        secondary: "#a78bfa",
        accent: "#8b5cf6",
        text: "#f2f0ff",
        text_muted: "#a9a4d6",
        border: "#3a3358",
        border_active: "#5264b5",
        text_disabled: "#555b75",
        success: "#34d399",
        warning: "#fbbf24",
        error: "#f87171",
        info: "#60a5fa"
    })

    property string key: "space"
    property string name: "Space"
    property real radius: 12
    property real surfaceOpacity: 0.94
    property int blur: 8
    property string background: "space"
    property bool animations: true
    property int animationDuration: 160
    property bool starfield: true
    readonly property int animMs: animations ? animationDuration : 0
    readonly property string json: JSON.stringify({key: key, name: name, colors: colors,
        effects: {opacity: surfaceOpacity, blur: blur, background: background},
        shape: {radius: radius}, animation: {enabled: animations, duration: animationDuration},
        starfield: starfield})

    // Every window hands over the same theme; applying it again would
    // re-evaluate every color in all of them.
    property string appliedJson: ""

    function applyJson(jsonText) {
        if (jsonText === root.appliedJson) return
        try {
            var parsed = JSON.parse(jsonText || "{}")
            if (parsed.colors) {
                var valid = {}
                for (var role in parsed.colors)
                    if (/^#[0-9a-fA-F]{6}$/.test(parsed.colors[role])) valid[role] = parsed.colors[role]
                root.colors = Object.assign({}, root.colors, valid)
            }
            if (parsed.key !== undefined) root.key = parsed.key
            if (parsed.name !== undefined) root.name = parsed.name
            if (parsed.effects) {
                if (Number.isFinite(parsed.effects.opacity)) root.surfaceOpacity = Math.max(0, Math.min(1, parsed.effects.opacity))
                if (Number.isFinite(parsed.effects.blur)) root.blur = Math.max(0, parsed.effects.blur)
                if (parsed.effects.background === "space" || parsed.effects.background === "matrix") root.background = parsed.effects.background
            }
            if (parsed.shape && Number.isFinite(parsed.shape.radius)) root.radius = Math.max(0, parsed.shape.radius)
            if (parsed.animation) {
                if (typeof parsed.animation.enabled === "boolean") root.animations = parsed.animation.enabled
                if (Number.isFinite(parsed.animation.duration)) root.animationDuration = Math.max(0, parsed.animation.duration)
            }
            if (typeof parsed.starfield === "boolean") root.starfield = parsed.starfield
            root.appliedJson = jsonText
        } catch (e) {
        }
    }

    function r(reference) { return root.radius <= 0 ? 0 : Math.max(1, Math.round(reference * root.radius / 12)) }
    function duration(reference) { return root.animations ? Math.round(reference * root.animationDuration / 160) : 0 }
    function surface(role) { return Qt.alpha(c(role || "surface"), root.surfaceOpacity * 0.92) }

    function networkInk(state) {
        if (state === "connected") return c("success")
        if (state === "connecting") return c("accent")
        if (state === "no-internet" || state === "unavailable") return c("warning")
        return Qt.alpha(c("info"), 0.65)
    }
    function batteryInk(state) {
        if (state === "charging") return c("success")
        if (state === "critical") return c("error")
        if (state === "low") return c("warning")
        return c("text")
    }
    function bluetoothInk(state) {
        if (state === "connected") return c("success")
        if (state === "discovering") return c("accent")
        return Qt.alpha(c("info"), state === "disabled" || state === "unavailable" ? 0.45 : 0.8)
    }

    function c(name, fallback) {
        return root.colors[name] || fallback || "#ffffff"
    }
}
