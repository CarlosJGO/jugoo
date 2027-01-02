"""Lo que nadie le pidió: días que no son como los demás, los que llevan juntos y logros que se ganan sin saberlo."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Callable

from .diario import Diario, dia_de

_REDONDOS = {7, 30, 50, 100, 150, 200, 300, 400, 500, 750, 1000}

_RAROS = {
    (2, 2): "es el día de la marmota. Es el día de la marmota. Es el día de la marmota.",
    (2, 29): "es 29 de febrero, el día que casi nunca existe. Haz algo que no puedas repetir hasta dentro de cuatro años.",
    (3, 14): "es 3,14: el día de pi. Lo correcto es comer algo redondo.",
    (4, 23): "es el día del libro. Una página también cuenta.",
    (5, 4): "es 4 de mayo. Que la fuerza te acompañe.",
    (5, 25): "es el día del orgullo friki y el día de la toalla. No entres en pánico.",
    (8, 8): "es el día internacional del gato. Ahí lo dejo, por si alguien quiere celebrarlo.",
    (8, 25): "Linux cumple años: un 25 de agosto lo anunciaron como «solo un pasatiempo».",
    (9, 19): "es el día internacional de hablar como un pirata. ¡Arrr, grumete, iza esa ventana!",
    (12, 7): "es noche de velitas. Yo pongo la pantalla, que también alumbra.",
}


def dia_raro(ahora: datetime) -> str:
    hoy = ahora.date()
    if hoy.timetuple().tm_yday == 256:
        return "es el día 256 del año: el día de quienes programan. Un byte entero de días."
    if hoy.day == 13 and hoy.weekday() == 4:
        return "es viernes 13. Yo no creo en esas cosas, pero guarda dos veces."
    return _RAROS.get((hoy.month, hoy.day), "")


def redondo(desde: date, hoy: date) -> str:
    """«100 días» o «2 años», si hoy se cumplen."""
    dias = (hoy - desde).days
    if dias > 300 and (hoy.month, hoy.day) == (desde.month, desde.day):
        anos = hoy.year - desde.year
        return f"{anos} año{'s' * (anos > 1)}"
    return f"{dias} días" if dias in _REDONDOS else ""


def _a_las(diario: Diario, *horas: str) -> bool:
    return any(sum(dia["horas"].get(h, {}).values()) >= 900 for dia in diario.dias.values() for h in horas)


# (clave, nombre, por qué, cuándo se cumple). Los que aún no se ganan se enseñan como «???».
LOGROS: tuple[tuple[str, str, str, Callable[[Diario, datetime], bool]], ...] = (
    ("primera", "Nos conocemos", "pasar un día entero por aquí", lambda d, _a: len(d.dias) >= 2),
    ("teclas", "Dedos de fuego", "10.000 teclas y clics en un día", lambda d, _a: any(dia["teclas"] >= 10_000 for dia in d.dias.values())),
    ("teclas_mas", "Pobre teclado", "40.000 teclas y clics en un día", lambda d, _a: any(dia["teclas"] >= 40_000 for dia in d.dias.values())),
    ("buho", "Búho", "trabajar a las tres de la mañana", lambda d, _a: _a_las(d, "3")),
    ("gallo", "Antes que el gallo", "empezar a las cinco de la mañana", lambda d, _a: _a_las(d, "5")),
    ("semana", "Inseparables", "siete días seguidos", lambda d, a: d.racha(a) >= 7),
    ("mes", "Parte de la familia", "treinta días seguidos", lambda d, a: d.racha(a) >= 30),
    ("maraton", "Maratón", "diez horas en un solo día", lambda d, _a: any(dia["total"] >= 36_000 for dia in d.dias.values())),
    ("musica", "Banda sonora", "cinco horas de música en un día", lambda d, _a: any(sum(dia["musica"].values()) >= 18_000 for dia in d.dias.values())),
    ("apps", "Turista", "quince apps distintas en un día", lambda d, _a: any(len(dia["apps"]) >= 15 for dia in d.dias.values())),
    ("aire", "Aire libre", "volver después de tres días sin pantalla",
     lambda d, _a: any((date.fromisoformat(b) - date.fromisoformat(a)).days > 3 for a, b in zip(sorted(d.dias), sorted(d.dias)[1:]))),
    ("cien", "Cien días", "cien días conociéndonos", lambda d, a: d.juntos(a) >= 100),
    ("secreto", "La palabra secreta", "decir algo que casi nadie dice", lambda _d, _a: False),  # se gana al decirla
)
PALABRAS = {"konami", "sesamo", "sudo", "hal", "xyzzy", "respuesta_42", "borra_todo"}  # los temas escondidos del repertorio


def logro_nuevo(diario: Diario, ahora: datetime) -> dict[str, Any] | None:
    """El siguiente que se ha ganado y aún no se ha dicho. Lo apunta; de uno en uno."""
    for clave, nombre, por, cumple in LOGROS:
        if clave not in diario.logros and cumple(diario, ahora):
            diario.logros[clave] = dia_de(ahora)
            return {"que": nombre, "eso": por}
    return None
