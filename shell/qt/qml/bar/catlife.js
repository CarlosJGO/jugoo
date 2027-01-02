.pragma library
// How each cat is alive while it rests (CatLife.qml). A cat is up to eight `parte`s: a soft
// ellipse of its picture [x, y, radius, radius], the point it turns and grows from, and its
// motions. Units of the drawing: 360 wide, the floor at 207; 7 of them are a pixel of the bar,
// so 6 is a nudge and 15 a lot. A motion is [rhythm, seconds, {x, y, giro, sx, sy, luz}]: how
// far it takes the part; sx, sy and luz are what it adds (0.1: a tenth). Parts with the same
// rhythm and seconds do it at once. An eye has a lid, the colour of its skin, that `cierra`
// (0 to 1) brings down; its ellipse is half as big again as the eye. Who is not here
// breathes and tilts its head.
// See «Vida en reposo» in libreto/GATOS.md.

var STILL = Qt.matrix4x4(0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0)

// ---- rhythms: time -> how much. Those with chance keep what comes next in `m.s`.
function soft(t) { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t) }
function chance(a, b) { return a + Math.random() * (b - a) }
// Every `m.every` seconds, more or less, something that lasts `ms`: how much of it has gone, or -1.
function now_(m, t, ms) {
    var s = m.s
    if (s.at === undefined) s.at = t + chance(0.2, 1.2) * m.every * 1000
    if (t > s.at + ms) s.at = t + chance(0.5, 1.5) * m.every * 1000
    return t < s.at ? -1 : (t - s.at) / ms
}
var RHYTHMS = {
    // In quicker than out, and a moment empty.
    respira: function(m, t) { var f = (t / 1000 / m.every + m.s.phase) % 1; return f < 0.38 ? soft(f / 0.38) : 1 - soft((f - 0.44) / 0.46) },
    mece: function(m, t) { return Math.sin(2 * Math.PI * (t / 1000 / m.every + m.s.phase)) },
    // Two waves that never meet: what floats or burns.
    flota: function(m, t) { var w = 2 * Math.PI * (t / 1000 / m.every + m.s.phase); return 0.6 * Math.sin(w) + 0.4 * Math.sin(w * 1.73 + 1) },
    late: function(m, t) { var f = (t / 1000 / m.every) % 1, b = function(at) { return f < at ? 0 : Math.exp(-(f - at) * 9) * Math.min(1, (f - at) * 25) }; return Math.min(1, b(0) + 0.7 * b(0.24)) },
    // A pendulum that stops at both ends, as a machine.
    maquina: function(m, t) { var f = (t / 1000 / m.every) % 1; return f < 0.5 ? 1 - 2 * soft(f * 5) : 2 * soft((f - 0.5) * 5) - 1 },
    paso: function(m, t) { return t / 1000 / m.every % 1 < 0.5 ? 0 : 1 },
    parpadea: function(m, t) {
        var f = now_(m, t, m.s.twice ? 420 : 180)
        if (f < 0) { m.s.told = false; return 0 }
        if (!m.s.told) { m.s.told = true; if (Math.random() < 0.2 && !m.s.twice) m.s.twice = true; else if (m.s.twice) m.s.twice = false }
        return Math.abs(Math.sin(Math.PI * f * (m.s.twice ? 2 : 1)))
    },
    // A shake that dies out: an ear, a fright.
    tic: function(m, t) { var f = now_(m, t, 520); return f < 0 ? 0 : Math.sin(f * Math.PI * 5) * (1 - f) * (1 - f) * 1.4 },
    // Three in a row: fingers, a laugh, a chew.
    golpea: function(m, t) { var f = now_(m, t, 900); return f < 0 ? 0 : Math.abs(Math.sin(f * Math.PI * 3)) },
    // Up, a while there, and back: a brow.
    levanta: function(m, t) { var f = now_(m, t, 1700); return f < 0 ? 0 : soft(f * 7) * soft((1 - f) * 5) },
    // Falls asleep little by little and wakes up with a start.
    cabecea: function(m, t) { var f = (t / 1000 / m.every + m.s.phase) % 1; return f < 0.72 ? soft(f / 0.72) : f < 0.78 ? 1 - 1.25 * soft((f - 0.72) / 0.06) : f < 0.86 ? -0.25 * (1 - soft((f - 0.78) / 0.08)) : 0 },
    // Somewhere else for a while, and half of the times back to the front: [x, y].
    mira: function(m, t) {
        var s = m.s
        if (s.until === undefined) { s.from = s.to = [0, 0]; s.since = t; s.until = t + chance(0.3, 1) * m.every * 1000 }
        if (t > s.until) {
            s.from = s.to; s.since = t; s.until = t + chance(0.5, 1.5) * m.every * 1000
            s.to = Math.hypot(s.from[0], s.from[1]) > 0 && Math.random() < 0.5 ? [0, 0] : [chance(0.6, 1) * (Math.random() < 0.5 ? -1 : 1), chance(-0.8, 0.8)]
        }
        var k = soft((t - s.since) / 160)
        return [s.from[0] + (s.to[0] - s.from[0]) * k, s.from[1] + (s.to[1] - s.from[1]) * k]
    }
}
function value(m, t) { return RHYTHMS[m.rhythm](m, t) }

// ---- parts
function parte(region, pivot, motions, hard) { return {region: region, pivot: pivot || [region[0], region[1]], motions: motions, hard: hard || 0.35, lid: [0, 0, 0]} }
function ojo(x, y, rx, ry, skin, motions) {
    var p = parte([x, y, rx * 1.5, ry * 1.5], null, motions, 0.65), rgb = parseInt(skin.slice(1), 16)
    p.lid = [(rgb >> 16) / 255, (rgb >> 8 & 255) / 255, Math.max(1, rgb & 255) / 255]
    return p
}
// Both eyes at once: [x, y] of each one, how big they are, their skin, how far they look,
// the seconds between blinks and between looks.
function ojos(a, b, rx, ry, skin, x, y, every, looks) {
    var both = [["parpadea", every || 4, {cierra: 1}]]
    if (x || y) both.push(["mira", looks || 3, {x: x, y: y}])
    return [ojo(a[0], a[1], rx, ry, skin, both), ojo(b[0], b[1], rx, ry, skin, both)]
}
// Embers: they glow and fade.
function brasas(a, b, rx, ry, skin, luz, every) {
    var both = [["flota", 2.6, {luz: luz}], ["parpadea", every || 6, {cierra: 1}]]
    return [ojo(a[0], a[1], rx, ry, skin, both), ojo(b[0], b[1], rx, ry, skin, both)]
}

var CATS = {
    // Gas: the cap jumps, and it flirts.
    "CC": ojos([148, 84], [209, 84], 22, 17, "#F28CA8", 5, 3, 3.5).concat([
        parte([180, 15, 36, 26], null, [["golpea", 6, {y: -6}]], 0.6),
        parte([180, 120, 110, 120], [180, 207], [["respira", 3.6, {sx: 0.02, sy: -0.02}], ["mece", 5, {giro: 1.5}]])]),
    // The planet goes round its head, that looks at you askance.
    "alien_svg": ojos([122, 139], [222, 139], 32, 24, "#93D61E", 5, 2, 6).concat([
        parte([306, 48, 46, 38], null, [["mece", 4.5, {y: 7, x: 3}, 0]]),
        parte([48, 76, 42, 32], null, [["mece", 4.5, {y: -7, x: -3}, 0]]),
        parte([181, 110, 130, 115], [181, 195], [["mira", 4, {giro: 2.5}], ["respira", 4.4, {y: -4}]])]),
    // A moth: feathery antennae and two embers.
    "atropos": brasas([140, 117], [219, 117], 26, 16, "#1A131D", 0.45, 7).concat([
        parte([110, 32, 58, 48], [152, 56], [["mece", 3.8, {giro: 5}, 0], ["tic", 6, {giro: 7}]]),
        parte([250, 32, 58, 48], [208, 56], [["mece", 3.8, {giro: -5}, 0], ["tic", 7, {giro: -7}]]),
        parte([180, 120, 150, 110], [180, 207], [["respira", 5.2, {y: -5}]])]),
    // He watches. He hardly moves: the gaze, the jaw, and a cape with wind.
    "batman": ojos([145, 108], [214, 108], 26, 14, "#1E222D", 0, 0, 6).concat([
        parte([180, 95, 90, 105], [180, 190], [["mira", 4.5, {x: 5, giro: 1.2}], ["respira", 5.5, {y: -3}]]),
        parte([20, 178, 40, 30], [60, 190], [["flota", 2.4, {giro: 7}]]),
        parte([340, 178, 40, 30], [300, 190], [["flota", 2.7, {giro: -7}]])]),
    // Its tail is a metronome, and the eyes follow it.
    "bauhaus": [parte([328, 110, 46, 95], [318, 190], [["maquina", 2.4, {giro: 7}]]),
        ojo(130, 119, 32, 18, "#F2503B", [["maquina", 2.4, {x: 5}], ["parpadea", 5, {cierra: 1}]]),
        ojo(214, 119, 32, 18, "#2A52D8", [["maquina", 2.4, {x: 5}], ["parpadea", 5, {cierra: 1}]]),
        parte([172, 110, 115, 110], [172, 207], [["respira", 4, {y: -4}]])],
    // A lazy god: the tail says it all.
    "bills": ojos([143, 122], [218, 122], 22, 13, "#9A7EC4", 4, 1, 5, 4).concat([
        parte([325, 118, 42, 88], [328, 190], [["mece", 4.4, {giro: 6}], ["tic", 9, {giro: 4}]]),
        parte([108, 42, 42, 55], [130, 82], [["tic", 5, {giro: 9}]]),
        parte([255, 42, 46, 55], [230, 82], [["tic", 8, {giro: -9}]]),
        parte([181, 115, 100, 95], [181, 200], [["respira", 5.5, {y: -4}], ["mece", 8, {giro: 1.5}]])]),
    // The legs drum by turns, and the jaws chew.
    "biter": ojos([145, 105], [210, 105], 22, 22, "#8A5F4F", 4, 3, 5).concat([
        parte([38, 95, 48, 75], [25, 200], [["golpea", 4, {giro: 4, y: -5}]]),
        parte([322, 95, 48, 75], [335, 200], [["golpea", 5, {giro: -4, y: -5}]]),
        parte([178, 178, 36, 26], [178, 160], [["golpea", 3.5, {sy: 0.14}]]),
        parte([180, 70, 120, 85], [180, 150], [["respira", 3.4, {y: -5, sx: 0.015}]])]),
    // The ring rocks round it, and the star of the tail twinkles.
    "blackhole_svg": brasas([138, 109], [208, 109], 24, 13, "#0A0510", 0.4, 6).concat([
        parte([55, 142, 46, 34], null, [["mece", 4.2, {y: 7}, 0]]),
        parte([292, 104, 38, 30], null, [["mece", 4.2, {y: -7}, 0]]),
        parte([323, 84, 22, 24], null, [["flota", 1.9, {luz: 0.5, sx: 0.18, sy: 0.18}]]),
        parte([322, 135, 40, 75], [318, 195], [["mece", 3.6, {giro: 6}]]),
        parte([172, 90, 110, 110], [172, 207], [["respira", 4.6, {y: -4}]])]),
    // Bongo cat asleep: it swells as dough, and one hand dreams of the drum.
    "blanco": ojos([118, 159], [221, 168], 13, 13, "#FFFFFF", 0, 0, 4).concat([
        parte([195, 130, 190, 90], [195, 207], [["respira", 4.4, {sy: 0.06}]], 0.5),
        parte([42, 168, 46, 44], [60, 205], [["golpea", 6, {giro: -9, y: -4}]]),
        parte([139, 70, 32, 28], [140, 92], [["tic", 7, {giro: 9}]]),
        parte([310, 90, 24, 28], [302, 108], [["tic", 5, {giro: 10}]])]),
    // Each eye on its own, as they are.
    "camaleon": [parte([94, 80, 26, 26], null, [["mira", 1.5, {x: 10, y: 9}]], 0.45),
        parte([246, 80, 26, 26], null, [["mira", 2.1, {x: 10, y: 9}]], 0.45),
        ojo(94, 80, 26, 26, "#5CC234", [["parpadea", 6, {cierra: 1}]]),
        ojo(246, 80, 26, 26, "#5CC234", [["parpadea", 7.5, {cierra: 1}]]),
        parte([314, 163, 52, 52], null, [["mece", 5, {giro: 9, sx: 0.03, sy: 0.03}]]),
        parte([170, 110, 130, 100], [170, 207], [["respira", 4.8, {y: -4}]])],
    // It chews a leaf and falls asleep in the middle.
    "capibara": [ojo(131, 95, 17, 10, "#8A5A35", [["cabecea", 11, {cierra: 1}, 0]]),
        ojo(230, 95, 17, 10, "#8A5A35", [["cabecea", 11, {cierra: 1}, 0]]),
        parte([262, 135, 52, 45], [210, 162], [["mece", 1.5, {giro: 4}]]),
        parte([110, 46, 32, 34], [122, 66], [["tic", 5, {giro: 10}]]),
        parte([251, 46, 32, 34], [240, 66], [["tic", 7, {giro: -10}]]),
        parte([180, 110, 140, 110], [180, 207], [["cabecea", 11, {y: 8}, 0], ["respira", 4.2, {y: -3}]])],
    // Half purrs, half ticks: the flesh blinks and the machine moves in steps.
    "ciborg_svg": [ojo(127, 119, 26, 23, "#F59A3C", [["parpadea", 4, {cierra: 1}], ["mira", 3, {x: 4, y: 2}]]),
        parte([220, 120, 36, 34], null, [["flota", 2.2, {luz: 0.35}], ["maquina", 3.2, {x: 4}]], 0.5),
        parte([108, 45, 36, 38], [122, 70], [["tic", 5, {giro: 10}]]),
        parte([262, 32, 24, 24], [248, 52], [["late", 1.6, {luz: 0.6, sx: 0.12, sy: 0.12}]]),
        parte([317, 135, 38, 80], [316, 195], [["maquina", 3.2, {giro: 6}]]),
        parte([175, 120, 120, 105], [175, 207], [["respira", 4.2, {y: -4}]])],
    // The deep breathes: wings, embers and tentacles that never agree.
    "cthulhu": brasas([143, 101], [217, 101], 24, 13, "#1F6B52", 0.4, 8).concat([
        parte([138, 172, 30, 40], [140, 138], [["flota", 3.4, {giro: 7}]]),
        parte([180, 176, 30, 40], [180, 138], [["flota", 2.9, {giro: -7}]]),
        parte([218, 172, 30, 40], [216, 138], [["flota", 3.7, {giro: 7}]]),
        parte([48, 100, 52, 62], [95, 105], [["respira", 5, {giro: 5}, 0]]),
        parte([312, 100, 52, 62], [265, 105], [["respira", 5, {giro: -5}, 0]]),
        parte([180, 70, 105, 95], [180, 200], [["respira", 5, {y: -5}, 0]])]),
    // It plays with its own blade: click, click, click.
    "cuter": ojos([150, 139], [210, 139], 22, 20, "#E29A00", 5, 3, 4).concat([
        parte([180, 38, 60, 52], null, [["golpea", 4, {y: -7}]], 0.7),
        parte([178, 140, 110, 90], [178, 207], [["respira", 3.8, {y: -4}], ["mira", 5, {giro: 2}]])]),
    // Each eye minds its own business, and the pan wobbles.
    "dave": [parte([144, 87, 22, 22], null, [["mira", 1.7, {x: 8, y: 8}]], 0.45),
        parte([211, 80, 20, 20], null, [["mira", 1.3, {x: 7, y: 7}]], 0.45),
        ojo(147, 85, 25, 25, "#F3B98C", [["parpadea", 4, {cierra: 1}]]),
        ojo(209, 83, 20, 20, "#F3B98C", [["parpadea", 4, {cierra: 1}]]),
        parte([179, 106, 24, 22], null, [["tic", 5, {x: 4, sx: 0.12}]]),
        parte([182, 150, 62, 42], [182, 138], [["golpea", 3.5, {sy: 0.1}]]),
        parte([215, 28, 145, 46], [180, 50], [["mece", 2.8, {giro: 2.2}], ["golpea", 6, {y: -4}]]),
        parte([180, 110, 120, 110], [180, 207], [["respira", 3.2, {y: -4}]])],
    // The rune beats as a heart.
    "demonio_negro": brasas([112, 127], [207, 127], 24, 14, "#2E2733", 0.35, 5).concat([
        parte([159, 82, 24, 36], null, [["late", 1.7, {luz: 0.6, sx: 0.12, sy: 0.1}]]),
        parte([318, 100, 48, 90], [308, 190], [["mece", 3.4, {giro: 6}], ["tic", 8, {giro: 5}]]),
        parte([100, 42, 34, 36], [115, 68], [["tic", 5, {giro: 9}]]),
        parte([222, 42, 34, 36], [210, 68], [["tic", 6.5, {giro: -9}]]),
        parte([160, 115, 140, 105], [160, 207], [["respira", 4.2, {y: -5}]])]),
    // The cocky one leans; his Stand does not touch the floor.
    "diego": ojos([99, 109], [144, 109], 13, 9, "#F5C9A0", 3, 1, 4.5).concat([
        parte([121, 95, 78, 75], [121, 170], [["mece", 5.5, {giro: 2.5}], ["respira", 3.6, {y: -3}]]),
        parte([234, 58, 20, 15], null, [["flota", 2.4, {luz: 0.5}]], 0.5),
        parte([273, 58, 20, 15], null, [["flota", 2.4, {luz: 0.5}]], 0.5),
        parte([256, 50, 72, 125], [256, 180], [["flota", 5, {y: 6}], ["mece", 7, {giro: 1}]])]),
    // The needle of the compass looks for the north, and there is wind for the flag.
    "explorador": ojos([125, 112], [213, 112], 24, 22, "#F08C3A", 5, 3, 4).concat([
        parte([170, 23, 23, 23], null, [["mira", 1.8, {giro: 28}]], 0.7),
        parte([342, 26, 32, 36], [322, 26], [["flota", 1.5, {giro: 9, sx: -0.1}]]),
        parte([52, 22, 34, 42], [78, 50], [["tic", 6, {giro: 8}]]),
        parte([289, 22, 34, 42], [262, 50], [["tic", 7.5, {giro: -8}]]),
        parte([170, 75, 150, 135], [170, 207], [["respira", 4.2, {y: -4}], ["mece", 6, {giro: 1}]])]),
    // Cosmic fear: everything about him drifts.
    "garou": brasas([142, 112], [217, 112], 24, 12, "#2C1C60", 0.35, 7).concat([
        parte([180, 126, 15, 15], null, [["late", 2.2, {luz: 0.5, sx: 0.5, sy: 0.5}]]),
        parte([180, 197, 20, 18], null, [["late", 2.2, {luz: 0.5}]]),
        parte([45, 95, 56, 90], [100, 180], [["flota", 3.6, {giro: 5}]]),
        parte([317, 95, 56, 90], [262, 180], [["flota", 4.1, {giro: -5}]]),
        parte([180, 85, 110, 105], [180, 200], [["respira", 5, {y: -5}]])]),
    // He cannot wait: short breath, and hair in the wind.
    "goku": ojos([157, 120], [206, 120], 15, 15, "#F6CDA5", 4, 2, 3.5).concat([
        parte([82, 52, 62, 62], [135, 95], [["flota", 2.6, {giro: 4}]]),
        parte([282, 60, 56, 66], [228, 95], [["flota", 2.9, {giro: -4}]]),
        parte([165, 20, 60, 36], [180, 70], [["flota", 2.3, {giro: 3, y: -2}]]),
        parte([180, 110, 110, 105], [180, 207], [["respira", 2.4, {y: -6}], ["mira", 4, {giro: 1.8}]])]),
    "goku/otra": ojos([155, 121], [205, 121], 15, 15, "#F6CDA5", 0, 0, 5).concat([
        parte([30, 70, 50, 120], [45, 190], [["flota", 0.9, {giro: 4, sy: 0.05, luz: 0.12}]]),
        parte([328, 80, 46, 120], [310, 190], [["flota", 1.1, {giro: -4, sy: 0.05, luz: 0.12}]]),
        parte([165, 5, 120, 75], [180, 90], [["flota", 1.3, {y: -4, sy: 0.03, luz: 0.1}]]),
        parte([180, 110, 110, 100], [180, 207], [["respira", 2.2, {y: -5}]])]),
    // All eyes, and she knows it.
    "iride": ojos([130, 124], [230, 124], 33, 22, "#6B3F7A", 6, 2, 4, 3.5).concat([
        parte([78, 42, 48, 46], [106, 74], [["tic", 5, {giro: 8}]]),
        parte([283, 42, 48, 46], [255, 74], [["tic", 7, {giro: -8}]]),
        parte([180, 160, 22, 18], null, [["golpea", 5, {y: -3, sx: 0.1}]]),
        parte([322, 130, 42, 82], [316, 195], [["mece", 3.8, {giro: 7}]]),
        parte([180, 120, 125, 100], [180, 207], [["respira", 4.4, {y: -4}], ["mece", 7.5, {giro: 1.4}]])]),
    // Pixels do not bend: the head moves whole, and a pixel each time. His tears shine.
    "isaac": [parte([180, -460, 1000, 600], null, [["paso", 2.4, {y: 7.06}]], 0.995),
        ojo(131, 69, 21, 21, "#E4C4C4", [["parpadea", 4, {cierra: 1}]]),
        ojo(224, 69, 21, 21, "#E4C4C4", [["parpadea", 4, {cierra: 1}]]),
        parte([123, 108, 20, 24], null, [["flota", 1.4, {luz: 0.3}]]),
        parte([229, 108, 20, 24], null, [["flota", 1.4, {luz: 0.3}]])],
    // Peace: he breathes slowly and the halo with him.
    "jesus": ojos([154, 104], [207, 104], 18, 13, "#CF9A6C", 3, 1, 5, 5).concat([
        parte([181, 0, 130, 36], null, [["respira", 6, {luz: 0.22}, 0]]),
        parte([181, 90, 120, 120], [181, 190], [["respira", 6, {y: -4}, 0], ["mece", 9, {giro: 1.8}]])]),
    // The pendant swings and his mark remembers.
    "julius": ojos([148, 109], [210, 109], 16, 10, "#F6CDA8", 3, 1, 4.5).concat([
        parte([208, 73, 18, 18], null, [["late", 2.6, {luz: 0.5, sx: 0.15, sy: 0.15}]]),
        parte([219, 182, 28, 32], [219, 158], [["mece", 2.2, {giro: 7}]]),
        parte([180, 80, 100, 95], [180, 165], [["mece", 6, {giro: 2.4}], ["respira", 4.2, {y: -4}]])]),
    "julius/otra": ojos([148, 86], [211, 86], 16, 10, "#F6CDA8", 0, 0, 5).concat([
        parte([180, -12, 130, 40], null, [["flota", 3.4, {luz: 0.25}]]),
        parte([105, 145, 50, 50], [70, 185], [["mece", 3.2, {giro: 5}, 0]]),
        parte([284, 122, 44, 50], [296, 180], [["mece", 3.2, {giro: -5}, 0.25]]),
        parte([180, 75, 100, 100], [180, 170], [["mece", 6, {giro: 2}], ["respira", 3.8, {y: -4}]])]),
    // He wants a quiet life; the cat behind him moves its ears at any noise.
    "kira": ojos([100, 110], [144, 110], 13, 8, "#F8D3A8", 2, 1, 5).concat([
        parte([121, 95, 75, 75], [121, 165], [["mece", 7, {giro: 1.6}], ["respira", 5, {y: -3}]]),
        parte([252, 60, 48, 20], null, [["flota", 2.8, {luz: 0.35}]], 0.5),
        parte([205, -8, 26, 44], [218, 28], [["tic", 4.5, {giro: 7}]]),
        parte([299, -8, 26, 44], [286, 28], [["tic", 6, {giro: -7}]]),
        parte([252, 50, 75, 125], [252, 180], [["flota", 5, {y: 6}]])]),
    // Nerves: she looks everywhere, blinks too much and shivers.
    "kobeni": ojos([147, 110], [214, 110], 20, 20, "#FBDCC4", 6, 3, 1.9, 0.9).concat([
        parte([181, 149, 20, 11], null, [["tic", 2.6, {sx: 0.2, x: 2}]]),
        parte([282, 142, 42, 48], [250, 128], [["mece", 2.1, {giro: 5}]]),
        parte([178, 95, 115, 105], [178, 200], [["tic", 3.2, {x: 4}], ["respira", 1.9, {y: -4}]])]),
    // A sheep's ears and a wolf's eyes, that look sideways.
    "lobo_oveja": ojos([148, 95], [211, 95], 23, 15, "#2A2A36", 6, 0, 5, 2.6).concat([
        parte([60, 95, 56, 40], [106, 92], [["tic", 4, {giro: 9}], ["mece", 4, {giro: 3}]]),
        parte([300, 92, 56, 40], [255, 92], [["tic", 5.5, {giro: -9}], ["mece", 4, {giro: -3}]]),
        parte([180, 40, 95, 52], [180, 75], [["respira", 4, {sy: 0.06, sx: 0.03}]]),
        parte([180, 158, 50, 26], [180, 140], [["golpea", 6, {sy: 0.14}]]),
        parte([180, 110, 110, 100], [180, 207], [["respira", 4, {y: -4}]])]),
    // In the ring: from foot to foot, and the bell of the tail keeps the time.
    "luchador_svg": ojos([128, 131], [208, 131], 26, 13, "#F3E0C8", 5, 1, 4).concat([
        parte([315, 130, 42, 88], [318, 195], [["mece", 2.8, {giro: 7}, 0]]),
        parte([107, 42, 32, 36], [118, 64], [["tic", 6, {giro: 9}]]),
        parte([236, 42, 32, 36], [226, 64], [["tic", 7, {giro: -9}]]),
        parte([172, 115, 125, 105], [172, 207], [["mece", 2.8, {x: 5, giro: 1}, 0.25], ["mece", 1.4, {y: 2}]])]),
    // A laugh he cannot hold in, and the straw hat that jumps with it.
    "luffy": ojos([151, 118], [209, 118], 17, 17, "#F9D0A6", 4, 3, 3.5).concat([
        parte([180, 160, 52, 30], [180, 148], [["golpea", 3.8, {sy: 0.16}]]),
        parte([58, 105, 46, 46], [110, 90], [["golpea", 3.8, {giro: 4}], ["flota", 2.6, {giro: 3}]]),
        parte([303, 105, 46, 46], [250, 90], [["golpea", 3.8, {giro: -4}], ["flota", 2.9, {giro: -3}]]),
        parte([180, 90, 115, 105], [180, 200], [["golpea", 3.8, {y: -4}], ["respira", 2.8, {y: -4}]])]),
    // Nobody is inside, but the hood breathes and the gem answers.
    "mago": [parte([225, 22, 46, 40], [195, 66], [["flota", 4, {giro: 9}]]),
        parte([180, 196, 18, 16], null, [["late", 2.4, {luz: 0.6}]]),
        parte([180, 115, 115, 115], [180, 207], [["flota", 5.5, {y: 6}], ["respira", 4.4, {sx: 0.02}], ["mira", 5, {giro: 2}]])],
    // She does not look away. She hardly ever blinks.
    "makima": brasas([144, 114], [216, 114], 20, 17, "#F6D3C0", 0.35, 12).concat([
        parte([300, 148, 42, 48], [272, 122], [["mece", 4.2, {giro: 5}]]),
        parte([180, 95, 120, 115], [180, 190], [["mece", 10, {giro: 2.2}], ["respira", 6, {y: -3}]])]),
    // A piece of sky: the star of the tail twinkles.
    "morado": ojos([112, 107], [217, 113], 24, 20, "#6A84F0", 4, 2, 4.5).concat([
        parte([330, 53, 26, 28], null, [["flota", 1.8, {luz: 0.3, sx: 0.12, sy: 0.12}]]),
        parte([328, 110, 42, 90], [322, 195], [["mece", 3.4, {giro: 7}]]),
        parte([60, 38, 36, 42], [82, 66], [["tic", 5, {giro: 9}]]),
        parte([260, 38, 36, 42], [240, 66], [["tic", 6.5, {giro: -9}]]),
        parte([165, 115, 145, 105], [165, 207], [["respira", 4.2, {y: -5}]])]),
    // The brain throbs, the eyes do not get on, and the tail is someone else.
    "mutante": [ojo(106, 116, 31, 27, "#F29A94", [["mira", 3, {x: 6, y: 2}], ["parpadea", 5, {cierra: 1}]]),
        parte([179, 106, 20, 20], null, [["mira", 1.2, {x: 6, y: 6}]], 0.5),
        parte([205, 129, 18, 18], null, [["mira", 0.9, {x: 5, y: 5}]], 0.5),
        parte([151, 45, 84, 44], [151, 74], [["late", 1.5, {sy: 0.09, sx: 0.03}]], 0.6),
        parte([139, 175, 11, 24], [139, 160], [["respira", 3, {sy: 0.3}]]),
        parte([48, 55, 46, 42], [84, 78], [["tic", 4.5, {giro: 9}]]),
        parte([323, 105, 46, 90], [322, 190], [["mece", 3.2, {giro: 7}]]),
        parte([165, 120, 140, 100], [165, 207], [["respira", 3.8, {y: -4}]])],
    // It wants to fly, and it has just been born.
    "pollito": ojos([179, 21], [219, 21], 9, 9, "#FFD21F", 0, 0, 3).concat([
        parte([116, 32, 36, 40], [142, 46], [["golpea", 3, {giro: 14}]]),
        parte([275, 55, 36, 42], [250, 46], [["golpea", 3, {giro: -14}]]),
        parte([222, -34, 46, 30], [205, -14], [["flota", 2.2, {giro: 7}]]),
        parte([199, 30, 95, 100], [199, 110], [["respira", 2.2, {y: -5}], ["golpea", 3, {y: -4}], ["mira", 2.6, {giro: 3}]])]),
    // Two of them: when one breathes in, the other out, and they blink each in its turn.
    "pulpitos": [ojo(59, 112, 15, 19, "#7CC4CF", [["parpadea", 3.5, {cierra: 1}]]),
        ojo(140, 112, 15, 19, "#7CC4CF", [["parpadea", 3.5, {cierra: 1}]]),
        ojo(261, 112, 18, 19, "#F288B4", [["parpadea", 4.2, {cierra: 1}]]),
        ojo(327, 112, 11, 19, "#F288B4", [["parpadea", 4.2, {cierra: 1}]]),
        parte([180, 70, 40, 22], null, [["mece", 4, {y: 4}, 0.25]]),
        parte([98, 110, 90, 105], [98, 200], [["mece", 4, {y: -4, sx: -0.02, giro: 2}, 0]]),
        parte([262, 110, 90, 105], [262, 200], [["mece", 4, {y: -4, sx: -0.02, giro: 2}, 0.5]])],
    // Too cool: a brow, half a blink, and curls that are springs.
    "rizos": [ojo(161, 114, 27, 13, "#F0CBA8", [["parpadea", 5, {cierra: 1}], ["mira", 3.5, {x: 4}]]),
        ojo(240, 109, 16, 12, "#F0CBA8", [["parpadea", 5, {cierra: 1}], ["mira", 3.5, {x: 4}]]),
        parte([178, 86, 34, 17], null, [["levanta", 5, {y: -7, giro: -5}]]),
        parte([58, 100, 56, 85], [115, 120], [["flota", 2.3, {giro: 4}]]),
        parte([300, 110, 50, 80], [250, 120], [["flota", 2.6, {giro: -4}]]),
        parte([172, 26, 110, 48], [172, 75], [["flota", 1.9, {sy: 0.05, x: 2}]]),
        parte([190, 115, 110, 95], [190, 207], [["mece", 5, {giro: 2}], ["respira", 4, {y: -4}]])],
    // Ho, ho, ho: the beard laughs, and the pompom with it.
    "santa_y_krampus": ojos([153, 106], [206, 106], 12, 13, "#F5C7A0", 3, 2, 4).concat([
        parte([180, 124, 18, 16], null, [["flota", 3, {luz: 0.3}]]),
        parte([180, 165, 90, 44], [180, 140], [["golpea", 4.5, {sy: 0.08, y: 2}]]),
        parte([82, 72, 34, 38], [105, 42], [["mece", 2.6, {giro: 8}], ["golpea", 4.5, {giro: 9}]]),
        parte([298, 155, 46, 60], [298, 205], [["tic", 8, {x: 5}]]),
        parte([180, 95, 115, 95], [180, 200], [["golpea", 4.5, {y: -3}], ["respira", 4, {y: -4}]])]),
    // It pants: the tongue, the breath, the embers.
    "santa_y_krampus/otra": brasas([155, 111], [206, 111], 20, 12, "#4A3630", 0.45, 7).concat([
        parte([222, 183, 56, 30], [186, 170], [["flota", 1.7, {giro: 7}]]),
        parte([103, 108, 38, 28], [132, 108], [["tic", 4, {giro: 11}]]),
        parte([258, 108, 38, 28], [229, 108], [["tic", 5.5, {giro: -11}]]),
        parte([180, 75, 130, 125], [180, 205], [["respira", 2.8, {y: -6}], ["mira", 5, {giro: 2}]])]),
    // The wings open with her breath and the snakes of the crown look for someone.
    "satanas": ojos([152, 117], [208, 117], 18, 10, "#F3E8E0", 4, 1, 5.5, 4).concat([
        parte([220, 140, 18, 32], null, [["flota", 2.2, {luz: 0.5}]]),
        parte([138, -4, 34, 48], [128, 38], [["flota", 4.2, {giro: 5}]]),
        parte([222, -4, 34, 48], [234, 38], [["flota", 3.7, {giro: -5}]]),
        parte([55, 105, 62, 85], [112, 130], [["respira", 5, {giro: 4}, 0]]),
        parte([306, 105, 62, 85], [250, 130], [["respira", 5, {giro: -4}, 0]]),
        parte([180, 110, 90, 95], [180, 200], [["respira", 5, {y: -4}, 0], ["mece", 8, {giro: 1.4}]])]),
    "satanas/otra": [parte([82, 130, 16, 48], null, [["flota", 1.5, {luz: 0.18, x: 1.5}]]),
        parte([139, 148, 16, 50], null, [["flota", 1.7, {luz: 0.18, x: 1.5}]]),
        parte([276, 130, 16, 48], null, [["flota", 1.4, {luz: 0.18, x: 1.5}]]),
        parte([219, 140, 18, 32], null, [["flota", 2, {luz: 0.5}]]),
        parte([45, 45, 62, 100], [95, 110], [["respira", 3.4, {giro: 4}, 0]]),
        parte([315, 45, 62, 100], [265, 110], [["respira", 3.4, {giro: -4}, 0]]),
        parte([180, 110, 130, 100], [180, 207], [["respira", 3.4, {y: -6}, 0]])],
    // Too many eyes, and no two blink together; the wings never rest.
    "serafin": [ojo(108, 135, 15, 11, "#FBB45A", [["parpadea", 4, {cierra: 1}]]),
        ojo(251, 135, 15, 11, "#FBB45A", [["parpadea", 5, {cierra: 1}]]),
        ojo(180, 120, 13, 12, "#FFF3E2", [["parpadea", 6.5, {cierra: 1}], ["mira", 2.4, {x: 3, y: 2}]]),
        ojo(180, 37, 14, 10, "#F2B632", [["parpadea", 7, {cierra: 1}], ["mira", 1.8, {x: 4}]]),
        parte([62, 62, 54, 54], [110, 95], [["respira", 2.9, {giro: 8}, 0]]),
        parte([298, 62, 54, 54], [250, 95], [["respira", 2.9, {giro: -8}, 0]]),
        parte([45, 140, 44, 40], [88, 145], [["respira", 2.9, {giro: 6}, 0.85]]),
        parte([316, 140, 44, 40], [272, 145], [["respira", 2.9, {giro: -6}, 0.85]])],
    // He whistles, and the bones in the sack answer.
    "silbon": ojos([152, 126], [207, 126], 14, 9, "#55555C", 3, 0, 8, 4).concat([
        parte([179, 164, 40, 18], null, [["levanta", 5, {sx: -0.22}]]),
        parte([60, 108, 54, 34], [60, 135], [["tic", 5, {giro: 8, y: -3}]]),
        parte([46, 176, 36, 30], [48, 200], [["golpea", 6, {y: -5}]]),
        parte([180, 75, 190, 105], [180, 195], [["mece", 8, {giro: 2.2}], ["respira", 5.5, {y: -3}]])]),
    // Curious: he looks at everything and tilts his head to think about it.
    "simio": [parte([153, 88, 22, 22], null, [["mira", 1.9, {x: 8, y: 6}]], 0.5),
        parte([210, 88, 22, 22], null, [["mira", 1.9, {x: 8, y: 6}]], 0.5),
        ojo(150, 92, 20, 21, "#DDA97A", [["parpadea", 3.6, {cierra: 1}]]),
        ojo(207, 92, 20, 21, "#DDA97A", [["parpadea", 3.6, {cierra: 1}]]),
        parte([78, 102, 34, 38], [104, 102], [["tic", 4, {sx: 0.12, giro: 8}]]),
        parte([283, 102, 34, 38], [256, 102], [["tic", 5, {sx: 0.12, giro: -8}]]),
        parte([180, 152, 68, 34], null, [["golpea", 4.5, {sx: 0.06, sy: -0.08}]]),
        parte([180, 95, 125, 110], [180, 195], [["mira", 3.6, {giro: 3.5}], ["respira", 3.4, {y: -4}]])],
    // It waddles on the spot, and now and then it flaps.
    "tux": [ojo(159, 77, 22, 29, "#39425C", [["parpadea", 4, {cierra: 1}], ["mira", 2.8, {x: 3, y: 2}]]),
        ojo(202, 77, 22, 29, "#39425C", [["parpadea", 4, {cierra: 1}], ["mira", 2.8, {x: 3, y: 2}]]),
        parte([180, 118, 62, 30], null, [["golpea", 6, {sy: 0.12}]]),
        parte([78, 172, 46, 52], [112, 140], [["golpea", 4.5, {giro: 9}]]),
        parte([282, 172, 46, 52], [248, 140], [["golpea", 4.5, {giro: -9}]]),
        parte([180, 100, 110, 110], [180, 205], [["mece", 2.8, {giro: 2.4, x: 2}, 0], ["mece", 1.4, {y: 2}, 0]])],
    // Quick as a flash: everything is still, and then an ear.
    "yoruichi": ojos([146, 116], [213, 116], 22, 11, "#9A5C3A", 5, 1, 4.5).concat([
        parte([40, 125, 40, 88], [38, 195], [["mece", 3.6, {giro: 7}], ["tic", 7, {giro: 6}]]),
        parte([118, 42, 40, 42], [134, 72], [["tic", 3.8, {giro: 9}]]),
        parte([240, 42, 40, 42], [224, 72], [["tic", 5, {giro: -9}]]),
        parte([300, 95, 46, 88], [262, 50], [["mece", 4.4, {giro: 4}]]),
        parte([180, 105, 110, 100], [180, 200], [["respira", 4.4, {y: -4}], ["mece", 7, {giro: 1.4}]])])
}
var ANYONE = [parte([180, 100, 190, 150], [180, 207], [["respira", 4, {y: -4, sy: 0.015}], ["mece", 7, {giro: 1.2}]])]

// «<cat>», or «<cat>/otra» in its other self.
function nameOf(url) {
    var found = /\/([^\/]+)(?:\/trajes\/[^\/]+)?\/(idle|otra)\/[^\/]+$/.exec(url)
    return found ? found[1] + (found[2] === "otra" ? "/otra" : "") : ""
}
// Its parts, each motion with its own clock; those written the same share it.
function wake(name) {
    var clocks = {}
    function clock(written) {
        var key = written[0] + written[1], phase = written[3]
        if (!clocks[key]) clocks[key] = {phase: Math.random()}
        return {rhythm: written[0], every: written[1], to: written[2], s: phase === undefined ? clocks[key] : {phase: phase}}
    }
    return (CATS[name] || ANYONE).map(function(p) { return {region: p.region, pivot: p.pivot, hard: p.hard, lid: p.lid, motions: p.motions.map(clock)} })
}
// The eight matrices of life.frag, with `value(motion)` of each motion and this much of everything.
function pose(parts, value, weight) {
    var result = []
    for (var i = 0; i < 8; ++i) {
        var p = parts[i]
        if (!p) { result.push(STILL); continue }
        var x = 0, y = 0, turn = 0, sx = 1, sy = 1, light = 0, shut = 0
        for (var j = 0; j < p.motions.length; ++j) {
            var v = value(p.motions[j]), to = p.motions[j].to, two = typeof v !== "number"
            x += (two ? v[0] : v) * (to.x || 0); y += (two ? v[1] : v) * (to.y || 0)
            if (two) v = v[0]
            turn += v * (to.giro || 0); sx += v * (to.sx || 0); sy += v * (to.sy || 0); light += (v < 0 ? v * 0.4 : v) * (to.luz || 0); shut += v * (to.cierra || 0)
        }
        var r = p.region, e = p.pivot, l = p.lid
        result.push(Qt.matrix4x4(r[0], e[0], l[2] ? Math.min(1, shut * weight) : turn * weight * Math.PI / 180, p.hard,
                                 r[1], e[1], 1 + (sx - 1) * weight, l[0],
                                 r[2], x * weight, 1 + (sy - 1) * weight, l[1],
                                 r[3], y * weight, light * weight, l[2]))
    }
    return result
}
