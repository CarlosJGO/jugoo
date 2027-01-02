"""Lo que se repite: sacarlo de la frase, contar cuándo toca otra vez y decirlo.

Una regla es un texto corto, tal cual va en el archivo: ``dias:01234`` (lunes = 0),
``mes:15``, ``cada:7200`` (segundos) o ``vez:86400-172800`` (de vez en cuando: uno
de los dos, al azar). La hora es la del propio recordatorio.
"""
from __future__ import annotations

import calendar
import random
import re
from datetime import datetime, timedelta

DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
REGLA = re.compile(r"dias:[0-6]+|mes:(?:[1-9]|[12]\d|3[01])|cada:[1-9]\d*|vez:[1-9]\d*-[1-9]\d*")
_TODOS = "dias:0123456"
DE_VEZ_EN_CUANDO, _A_RATOS = "vez:86400-172800", "vez:7200-10800"
_DIA = timedelta(days=1)

_D = r"(?:lunes|martes|miercoles|jueves|viernes|sabados?|domingos?)"
_TRAMO = re.compile(rf"\b(?:de |del |desde el )?({_D}) a(?:l)? ({_D})\b")
_LABORABLES = re.compile(r"\b(?:entre semana|(?:tod[oa]s )?(?:los )?dias (?:de semana|habiles|laborales))\b")
_FINDE = re.compile(r"\b(?:(?:todos )?los fines|cada fin|(?:en )?los fines) de semana\b")
_LISTA = re.compile(rf"\b(?:(?:todos )?los|cada) ({_D}(?:(?:, y| y|,) (?:los |el )?{_D})*)\b")
_DIARIO = re.compile(r"\b(?:todos los (?:santos )?dias|cada dia|a diario|diariamente|"
                     r"(?:todas las|cada) (?P<parte>manana|tarde|noche|madrugada)s?)\b")
_MES = re.compile(r"\b(?:(?:(?:el|los|cada) (?:dia )?(?P<d>\d\d?) )?(?:de )?(?:cada mes|todos los meses)|mensualmente)\b")
_SEMANAL = re.compile(r"\b(?:cada semana|todas las semanas|semanalmente)\b")
_SIN_SABER = re.compile(r"\b(?:cada ano|todos los anos|anualmente|cada quincena|todas las quincenas)\b")
_VEZ = re.compile(r"\b(?:de (?:vez|cuando) en (?:cuando|vez)|cada (?:tanto|cierto tiempo|tantos dias|ciertos dias)|(?P<rato>(?:a )?cada rat(?:o|ico|ito)|a ratos))\b")
_QUE_PASE = r"hasta (?:el (?:dia|momento) (?:en )?)?que"
_HASTA = re.compile(rf"\b(?!{_QUE_PASE}\b)(?:hasta|durante)\b")
# «hasta que me pague»: no es una fecha; lo dirá quien lo pidió. «\0» es lo que ya se recortó.
HASTA_QUE = re.compile(rf"\b{_QUE_PASE} (?P<pase>[^,;.\0]+)")


def cada_cuanto(numero: str, unidad: str) -> re.Pattern:
    return re.compile(rf"\bcada (?:(?P<media>media hora)|(?:(?P<n>{numero}) (?:[oua] (?P<max>{numero}) )?)?(?P<u>{unidad}))\b")


def dia_de(palabra: str) -> str:
    """«sabados» → «5»."""
    return next(str(i) for i, dia in enumerate(("lun", "mar", "mie", "jue", "vie", "sab", "dom")) if palabra.startswith(dia))


def regla(plano: str, cada: re.Match | None, segundos: int, dia: re.Match | None) -> tuple[str, str, list[re.Match]]:
    """(regla, lo que falta por saber, trozos de la frase que eran de esto). Sin repetición, todo vacío."""
    vistos = {nombre: patron.search(plano) for nombre, patron in (
        ("raro", _SIN_SABER), ("tramo", _TRAMO), ("laborables", _LABORABLES), ("finde", _FINDE), ("lista", _LISTA),
        ("mes", _MES), ("semanal", _SEMANAL), ("diario", _DIARIO))}
    vistos["cada"] = cada
    vagos = list(_VEZ.finditer(plano))
    trozos = [*filter(None, vistos.values()), *vagos]
    if not trozos:
        return "", "", []
    falta = ""
    cual = ""
    if vistos["raro"]:
        falta = "Eso todavía no lo sé repetir: prueba «cada 15 días» o «el 15 de cada mes»"
    elif _HASTA.search(plano):
        falta = "Todavía no sé parar por mi cuenta: quita el «hasta» y luego me dices que lo borre"
    elif tramo := vistos["tramo"]:
        desde, fin = int(dia_de(tramo[1])), int(dia_de(tramo[2]))
        cual = "dias:" + "".join(sorted(str((desde + n) % 7) for n in range((fin - desde) % 7 + 1)))
    elif vistos["laborables"]:
        cual = "dias:01234"
    elif vistos["finde"]:
        cual = "dias:56"
    elif lista := vistos["lista"]:
        cual = "dias:" + "".join(sorted({dia_de(palabra) for palabra in re.findall(_D, lista[1])}))
    elif mes := vistos["mes"]:
        numero = mes["d"] or (dia["d"] if dia else None)
        cual = f"mes:{int(numero)}" if numero else ""
        if not REGLA.fullmatch(cual):
            cual, falta = "", "¿Qué día del mes? Añade, por ejemplo, «el 15»"
    elif vistos["semanal"]:
        cual = f"dias:{dia_de(dia['semana'])}" if dia and dia["semana"] else ""
        falta = "" if cual else "¿Qué día de la semana? Añade, por ejemplo, «el lunes»"
    elif cada:
        cual = f"cada:{segundos}"
        falta = "" if segundos >= 60 else "Eso es demasiado seguido: como poco, cada minuto"
    elif vistos["diario"]:
        cual = _TODOS
    else:
        cual = _A_RATOS if vagos[0]["rato"] else DE_VEZ_EN_CUANDO
    return ("" if falta else cual), falta, trozos


def parte_del_dia(trozos: list[re.Match]) -> str:
    """«todas las noches» → «noche»."""
    return next((t["parte"] for t in trozos if t.re is _DIARIO and t["parte"]), "")


def siguiente(cuando: datetime, cual: str, ahora: datetime) -> datetime:
    """La próxima vez después de ``ahora``, a la hora de ``cuando``."""
    clase, _, valor = cual.partition(":")
    if clase == "cada":
        paso = timedelta(seconds=int(valor))
        return cuando if cuando > ahora else cuando + paso * ((ahora - cuando) // paso + 1)
    if clase == "vez":
        paso = timedelta(seconds=int(random.choice(valor.split("-"))))
        desde = datetime.combine(ahora.date(), cuando.time()) if paso >= _DIA else ahora
        return cuando if cuando > ahora else desde + paso
    if clase == "dias":
        hoy = datetime.combine(ahora.date(), cuando.time())
        return next(dia for n in range(8) if (dia := hoy + timedelta(days=n)) > ahora and str(dia.weekday()) in valor)
    for meses in range(3):
        año, mes = divmod(ahora.year * 12 + ahora.month - 1 + meses, 12)
        # El 31, en un mes corto, es su último día.
        dia = min(int(valor), calendar.monthrange(año, mes + 1)[1])
        vez = datetime(año, mes + 1, dia, cuando.hour, cuando.minute)
        if vez > ahora:
            return vez
    raise ValueError(cual)


def en_palabras(cual: str) -> str:
    clase, _, valor = cual.partition(":")
    if clase == "mes":
        return f"el {valor} de cada mes"
    if clase in {"cada", "vez"}:
        pasos = [int(paso) for paso in valor.split("-")]
        for uno, varios, tamaño in (("semana", "semanas", 604800), ("día", "días", 86400), ("hora", "horas", 3600),
                                    ("minuto", "minutos", 60), ("segundo", "segundos", 1)):
            if all(paso % tamaño == 0 for paso in pasos):
                cuantos = " o ".join(str(paso // tamaño) for paso in pasos)
                return f"cada {uno}" if cuantos == "1" else f"cada {cuantos} {varios}"
    if fijo := {_TODOS: "todos los días", "dias:01234": "de lunes a viernes", "dias:56": "los fines de semana"}.get(cual):
        return fijo
    nombres = [DIAS[int(n)] + ("s" if int(n) > 4 else "") for n in valor]
    return "los " + (", ".join(nombres[:-1]) + " y " if nombres[1:] else "") + nombres[-1]
