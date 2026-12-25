import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// Weather: the sky of now comes down and makes the window as it does things.
// Clear: it lights it. Rain, storm and snow: they fill it. Clouds and fog: the
// wind clears it.
Act {
    id: act
    readonly property bool night: scene.mood.indexOf("night") >= 0
    readonly property bool snow: scene.mood.indexOf("snow") >= 0
    readonly property bool storm: scene.mood.indexOf("storm") >= 0
    readonly property bool wet: snow || storm || scene.mood.indexOf("showers") >= 0
    readonly property bool mist: scene.mood.indexOf("overcast") >= 0 || scene.mood.indexOf("fog") >= 0
    readonly property bool clear: !wet && !mist
    readonly property real mx: px + pw / 2
    readonly property real my: py + (clear ? 96 : 44)
    readonly property real e: Stage.wave(t)
    readonly property real far: Math.hypot(pw / 2, ph) + 10
    readonly property color shine: night ? Theme.c("info") : Theme.c("warning")
    mask: clear ? lit : wet ? filled : blown

    Component {
        id: lit
        Item { Rectangle { x: act.mx - act.px - width / 2; y: act.my - act.py - height / 2; width: 2 * act.far * act.e; height: width; radius: width / 2 } }
    }
    Component {
        id: filled
        Item {
            Shape {
                id: water
                readonly property real level: act.ph * (1 - act.e) + 14 * (1 - act.t)
                readonly property real swell: (act.snow ? 5 : 13) * Math.sin(Math.PI * act.t)
                opacity: act.t > 0 ? 1 : 0
                ShapePath {
                    strokeWidth: -1; fillColor: "white"
                    PathPolyline {
                        path: {
                            var all = [Qt.point(0, act.ph)]
                            for (var i = 0; i <= 24; ++i)
                                all.push(Qt.point(act.pw * i / 24, water.level + water.swell * Math.sin(i * 0.62 + act.t * 9)))
                            all.push(Qt.point(act.pw, act.ph), Qt.point(0, act.ph))
                            return all
                        }
                    }
                }
            }
        }
    }
    Component {
        id: blown
        Item {
            Rectangle {     // solid behind, open in front
                width: parent.width + 240; height: parent.height
                x: Stage.mix(-width, 0, act.e)
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: Math.max(0, 1 - 240 / (act.pw + 240)); color: "white" }
                    GradientStop { position: 1; color: "transparent" }
                }
            }
        }
    }

    Repeater {      // sunbeams
        model: act.clear && !act.night ? 14 : 0
        Rectangle {
            required property int index
            readonly property real near: 34 + 40 * act.e
            width: (act.far * act.e + 30) * (index % 2 ? 0.7 : 1); height: index % 2 ? 5 : 9; radius: height / 2
            x: act.mx + near; y: act.my - height / 2
            transform: Rotation { origin.x: -near; origin.y: height / 2; angle: index * 360 / 14 + 40 * act.t }
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.alpha(act.shine, 0.85) }
                GradientStop { position: 1; color: Qt.alpha(act.shine, 0) }
            }
            opacity: act.t > 0 ? 1 - act.t * act.t : 0
        }
    }
    Repeater {      // stars: they light up as the moon reaches them
        model: act.clear && act.night ? 26 : 0
        Rectangle {
            required property int index
            readonly property real way: ((index * 37) % 100) / 100
            readonly property real own: Stage.part(act.t, way * 0.5, way * 0.5 + 0.4)
            readonly property real angle: index * 2.4
            width: 3 + index % 3; height: width; radius: width / 2
            x: act.mx + Math.cos(angle) * act.far * way * 0.8; y: act.my + Math.sin(angle) * act.far * way * 0.8
            color: "white"; scale: 1 + own
            opacity: Math.sin(Math.PI * own)
        }
    }
    Repeater {      // rain or snow
        model: act.wet ? 34 : 0
        Rectangle {
            required property int index
            readonly property real way: ((index * 61) % 100) / 100
            readonly property real own: Stage.part((act.cue * 0.3 + act.t), way * 0.55, way * 0.55 + 0.5)
            width: act.snow ? 4 + index % 3 : 2.5; height: act.snow ? width : 20; radius: width / 2
            x: act.px + 8 + (act.pw - 16) * ((index * 29) % 34) / 34 + (act.snow ? 10 * Math.sin(own * 7 + index) : 0)
            y: Stage.mix(act.my, act.py + act.ph * (1 - act.e), act.snow ? own : own * own)
            color: act.snow ? "white" : Theme.c("info")
            opacity: own > 0 && own < 1 ? 0.9 : 0
        }
    }
    Rectangle {     // lightning, twice
        visible: act.storm && !act.home
        x: act.px; y: act.py; width: act.pw; height: act.ph; radius: 16; color: "white"
        opacity: Math.max(1 - Math.abs(act.t - 0.2) * 14, 0.7 - Math.abs(act.t - 0.42) * 12, 0)
    }
    Repeater {      // banks of fog going by
        model: act.mist ? 9 : 0
        Image {
            required property int index
            width: 190 + 40 * (index % 3); height: width * 0.6
            x: act.px + Stage.mix(-width, act.pw, act.e) + ((index * 47) % 90) - 45
            y: act.py + act.ph * index / 9 - height / 3
            sourceSize.width: 96; sourceSize.height: 96
            source: "image://themeIcon/jugoo-glow-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
            opacity: 0.45 * Math.sin(Math.PI * act.t)
        }
    }
    Actor {
        cx: Stage.mix(act.ix, act.mx, Stage.wave(act.cue)) + (act.mist ? act.pw * 0.5 * act.e : 0)
        cy: Stage.mix(act.iy, act.my, act.cue)
        scale: Stage.mix(1, 3.4, Stage.soft(act.cue)) + 0.8 * act.t
        rotation: act.clear && !act.night ? 60 * (act.cue + act.t) : 0
        opacity: 1 - Stage.part(act.t, 0.35, 0.85)
    }
}
