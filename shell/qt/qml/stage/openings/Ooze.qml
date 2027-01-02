import QtQuick
import stage 1.0

// Mutant: something spilled upstairs in the laboratory, and it drips down the screen.
Opening {
    id: root
    edge: "#9be83a"
    rim: height * 0.022
    starts: 0.02
    readonly property int drips: 15
    function hole(o, rim) {
        var line = [Qt.point(-20, -40)], n = drips * 8, all = [line]
        for (var k = 0; k <= n; ++k) {
            var i = Math.min(drips - 1, Math.floor(k / 8)), s = (k % 8) / 8, drop = Math.pow(Math.sin(Math.PI * s), rim ? 0.7 : 1.5)       // the edge, also at its sides
            var long = height * (0.12 + 0.55 * noise(i, 3)) * Math.sin(Math.PI * Math.pow(o, 0.6))
            line.push(Qt.point(width * k / n, Stage.mix(-rim - 10, height * 1.05, o) + long * drop + rim))
        }
        line.push(Qt.point(width + 20, -40), line[0])
        for (i = 0; i < drips; i += 2) {        // the ones that let go
            var fall = Stage.part(o, 0.1 + 0.3 * noise(i, 8), 0.5 + 0.3 * noise(i, 8))
            if (fall > 0 && fall < 1) all.push(round(width * (i + 0.5) / drips, height * (0.3 + 0.9 * fall * fall), height * 0.014 + rim, 16).reverse())     // the same way around as the rest
        }
        return all
    }
}
