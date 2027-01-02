"""De qué día se habla: «el viernes», «el 3 de mayo de 2028», «navidad», «en 45 días», «semana santa»."""
from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timedelta
from functools import cache
from zoneinfo import ZoneInfo, available_timezones

from ..memoria.entender import MESES
from ..recordatorios.entender import _DIA, _MESES, _N, _numero, _que_dia, llano
from ..recordatorios.repetir import DIAS


def _pascua(ano: int) -> date:
    """Domingo de Resurrección (Meeus)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    e = (32 + 2 * (b % 4) + 2 * (c // 4) - d - c % 4) % 7
    f = d + e - 7 * ((a + 11 * d + 22 * e) // 451) + 114
    return date(ano, f // 31, f % 31 + 1)


def _enesimo(ano: int, mes: int, semana: int, cual: int) -> date:
    primero = date(ano, mes, 1)
    return primero + timedelta(days=(semana - primero.weekday()) % 7 + 7 * (cual - 1))


# Las que se celebran donde se creó Jugoo; las de fecha discutida entre países, las de Colombia.
_FIESTAS = tuple((re.compile(rf"\b(?:{patron})\b"), nombre, cuando) for patron, nombre, cuando in (
    (r"nochebuena", "Nochebuena", (12, 24)), (r"navidad(?:es)?", "Navidad", (12, 25)),
    (r"nochevieja|fin de ano|31 de diciembre", "fin de año", (12, 31)), (r"ano nuevo", "Año Nuevo", (1, 1)),
    (r"(?:dia de )?(?:los )?reyes(?: magos)?", "el día de Reyes", (1, 6)), (r"san valentin", "San Valentín", (2, 14)),
    (r"dia de la mujer", "el día de la Mujer", (3, 8)), (r"dia del trabajo|dia del trabajador", "el día del Trabajo", (5, 1)),
    (r"halloween|noche de brujas", "Halloween", (10, 31)), (r"(?:noche de las |las )?velitas", "las velitas", (12, 7)),
    (r"(?:dia de la )?independencia|20 de julio", "el 20 de julio", (7, 20)),
    (r"domingo de ramos|semana santa", "Semana Santa", lambda a: _pascua(a) - timedelta(days=7)),
    (r"jueves santo", "Jueves Santo", lambda a: _pascua(a) - timedelta(days=3)),
    (r"viernes santo", "Viernes Santo", lambda a: _pascua(a) - timedelta(days=2)),
    (r"pascua|domingo de resurreccion", "el Domingo de Resurrección", _pascua),
    (r"carnaval(?:es)?", "el Carnaval", lambda a: _pascua(a) - timedelta(days=50)),
    (r"dia de (?:la|las) madres?", "el día de la Madre", lambda a: _enesimo(a, 5, 6, 2)),
    (r"dia del? (?:los )?padres?", "el día del Padre", lambda a: _enesimo(a, 6, 6, 3)),
    (r"amor y amistad", "Amor y Amistad", lambda a: _enesimo(a, 9, 5, 3)),
))
_EN = re.compile(rf"\b(?:en|dentro de|de aqui a) (?:unos |unas )?(?P<n>{_N}|\d{{1,4}}) (?P<u>dias?|semanas?|mes(?:es)?|anos?)\b")
_ANO = re.compile(r" del? (\d{4})\b")
_MES = re.compile(rf"\b(?P<d>\d{{1,2}}) de (?P<mes>{'|'.join(_MESES)})\b")


def _fiesta(cuando, ano: int) -> date:
    return cuando(ano) if callable(cuando) else date(ano, *cuando)


def mas_meses(dia: date, meses: int) -> date:
    ano, mes = divmod(dia.year * 12 + dia.month - 1 + meses, 12)
    return date(ano, mes + 1, min(dia.day, calendar.monthrange(ano, mes + 1)[1]))


def que_dia(texto: str, hoy: date, *, pasado: bool = False) -> tuple[date | None, str, str]:
    """(la fecha, su nombre si es una fiesta, lo que sobra). Sin fecha, None. ``pasado``: la última vez, no la próxima."""
    plano = llano(texto)
    for patron, nombre, cuando in _FIESTAS:
        if visto := patron.search(plano):
            ano = _ANO.match(plano, visto.end())
            fin = ano.end() if ano else visto.end()
            if ano:
                fecha = _fiesta(cuando, int(ano[1]))
            else:
                veces = [_fiesta(cuando, hoy.year + n) for n in (-1, 0, 1)]
                fecha = max(v for v in veces if v <= hoy) if pasado else min(v for v in veces if v >= hoy)
            return fecha, nombre, f"{plano[:visto.start()]} {plano[fin:]}"
    if cuanto := _EN.search(plano):
        n, unidad = int(cuanto["n"]) if cuanto["n"].isdigit() else _numero(cuanto["n"]), cuanto["u"]
        fecha = (hoy + timedelta(days=n * (7 if unidad[0] == "s" else 1)) if unidad[0] in "ds"
                 else mas_meses(hoy, n * (12 if unidad[0] == "a" else 1)) if n < 1200 else None)
        return fecha, "", f"{plano[:cuanto.start()]} {plano[cuanto.end():]}"
    if ayer := re.search(r"\b(?:antes de ayer|antier|anteayer|ayer)\b", plano):
        return hoy - timedelta(days=1 if ayer[0] == "ayer" else 2), "", f"{plano[:ayer.start()]} {plano[ayer.end():]}"
    dia = _DIA.search(plano)
    suelto = _MES.search(plano)
    if suelto and not (dia and dia["mes"]):  # «15 de marzo», sin «el»
        plano = f"{plano[:suelto.start()]}el {plano[suelto.start():]}"
        dia = _DIA.search(plano)
    if not dia:
        return None, "", plano
    fin, fecha = dia.end(), _que_dia(dia, hoy)
    if dia["mes"]:
        ano = _ANO.match(plano, fin)
        mes, numero = _MESES.index(dia["mes"]) + 1, int(dia["d"])
        try:
            if ano:
                fecha, fin = date(int(ano[1]), mes, numero), ano.end()
            elif pasado and fecha and fecha > hoy:
                fecha = date(fecha.year - 1, mes, numero)
        except ValueError:
            fecha = None
    elif pasado and fecha and fecha > hoy:
        fecha = fecha - timedelta(days=7) if dia["semana"] else mas_meses(fecha, -1)
    return fecha, "", f"{plano[:dia.start()]} {plano[fin:]}"


def escrita(dia: date, hoy: date) -> str:
    """«viernes 2 de enero», con el año si no es este ni está cerca."""
    texto = f"{DIAS[dia.weekday()]} {dia.day} de {MESES[dia.month - 1]}"
    return texto if abs((dia - hoy).days) < 200 or dia.year == hoy.year else f"{texto} de {dia.year}"


def cuenta(dias: int) -> str:
    """«71 días (10 semanas)»: lo segundo, solo si ayuda."""
    texto = f"{dias} día{'s' * (dias != 1)}"
    if 14 <= dias < 70:
        semanas, resto = divmod(dias, 7)
        return f"{texto} ({semanas} semanas{f' y {resto} día' + 's' * (resto > 1) if resto else ''})"
    if dias >= 70:
        return f"{texto} (unos {round(dias / 30.44)} meses)" if dias < 700 else f"{texto} (unos {dias / 365.25:.1f} años)".replace(".", ",")
    return texto


# ── la hora en otros sitios ──
_SITIOS = {
    "America/Bogota": "colombia bogota medellin cali barranquilla cartagena", "America/Mexico_City": "mexico|ciudad de mexico|cdmx|guadalajara|monterrey",
    "America/Argentina/Buenos_Aires": "argentina|buenos aires", "America/Santiago": "chile|santiago|santiago de chile", "America/Lima": "peru lima",
    "America/Caracas": "venezuela caracas maracaibo", "America/Guayaquil": "ecuador quito guayaquil", "America/La_Paz": "bolivia|la paz",
    "America/Montevideo": "uruguay montevideo", "America/Asuncion": "paraguay asuncion", "America/Sao_Paulo": "brasil|sao paulo|rio de janeiro|brasilia",
    "America/Panama": "panama", "America/Costa_Rica": "costa rica|san jose", "America/Havana": "cuba|la habana", "America/Santo_Domingo": "republica dominicana|santo domingo",
    "America/Puerto_Rico": "puerto rico|san juan", "America/Guatemala": "guatemala", "America/El_Salvador": "el salvador|san salvador",
    "America/New_York": "nueva york|estados unidos|ee uu|eeuu|usa|miami|washington|boston|orlando|florida", "America/Chicago": "chicago texas houston dallas",
    "America/Los_Angeles": "los angeles|california|san francisco|seattle|las vegas", "America/Toronto": "canada toronto ottawa montreal",
    "Europe/Madrid": "espana madrid barcelona valencia sevilla", "Europe/London": "inglaterra|reino unido|londres", "Europe/Paris": "francia paris",
    "Europe/Berlin": "alemania berlin", "Europe/Rome": "italia roma milan", "Europe/Lisbon": "portugal lisboa", "Europe/Amsterdam": "holanda|paises bajos",
    "Europe/Moscow": "rusia moscu", "Europe/Zurich": "suiza", "Europe/Istanbul": "turquia estambul", "Europe/Athens": "grecia atenas",
    "Asia/Tokyo": "japon tokio osaka kioto", "Asia/Shanghai": "china pekin beijing shanghai", "Asia/Seoul": "corea|corea del sur|seul",
    "Asia/Kolkata": "india|nueva delhi|bombay|mumbai", "Asia/Dubai": "dubai|emiratos|emiratos arabes", "Asia/Jerusalem": "israel jerusalen",
    "Australia/Sydney": "australia sidney", "Pacific/Auckland": "nueva zelanda", "Africa/Cairo": "egipto|el cairo", "UTC": "utc gmt",
}


@cache
def _zonas() -> dict[str, str]:
    zonas = {llano(zona.rpartition("/")[2]).replace("_", " "): zona for zona in sorted(available_timezones()) if "/" in zona and not zona.startswith("Etc/")}
    for zona, nombres in _SITIOS.items():
        zonas.update({nombre: zona for nombre in (nombres.split("|") if "|" in nombres else nombres.split())})
    return zonas


def hora_en(sitio: str, ahora: datetime) -> datetime | None:
    zona = _zonas().get(" ".join(re.findall(r"\w+", llano(sitio))))
    return ahora.astimezone(ZoneInfo(zona)) if zona else None
