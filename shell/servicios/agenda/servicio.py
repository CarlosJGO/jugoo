"""«¿Qué tengo mañana?», «¿cuánto falta para navidad?», «¿va a llover el viernes?», «¿qué hora es en Tokio?».

No guarda nada: junta lo que ya saben los recordatorios, las tareas, la memoria y el clima.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any, Callable, Sequence

from ..charla.diario import duracion
from ..charla.gramatica import Gramatica
from ..clima import presentacion, simbolos
from ..hilo.entender import erratas
from ..memoria.entender import sujeto
from ..recordatorios import decir
from ..recordatorios.entender import entender, llano
from .fechas import cuenta, escrita, hora_en, que_dia
from .frases import GRUPOS

_LLUVIA_HORA, _LLUVIA_DIA = 0.2, 1.0  # mm
_SEMANA = 7

_OYE = r"(?:(?:oye|hey|ey|porfa|por favor|dime|me dices|sabes)\s+)?"
_HORA = re.compile(_OYE + r"(?:(?:a )?que horas? (?:es|son)(?: ahora)?|(?:que|la) hora)(?: (?:hay |es )?en (?P<sitio>.+?))?(?: ahora)?")
_HOY = re.compile(_OYE + r"(?:que dia|que (?:dia|fecha) (?:es|estamos)(?: hoy)?|que (?:dia|fecha) es hoy|a (?:que|cuanto)s? estamos(?: hoy)?|en que (?:dia|fecha|mes|ano) estamos|(?:la )?fecha(?: de hoy)?)")
_CAE = re.compile(_OYE + r"(?:(?:en |a )?que (?:dia|fecha)(?: de la semana)? (?:cae|caen|es|son|sera|seran|fue|va a ser)|cuando (?:es|cae|sera|empieza|son))\s+(?P<que>.+)")
_FALTA = re.compile(_OYE + r"(?:cuant[oa]s?(?: (?:dias?|tiempo|semanas?|meses|horas?|minutos?))? (?:faltan?|quedan?)(?: (?:dias?|tiempo))?|(?:dias|tiempo) (?:faltan?|que faltan?)) (?:para|pa|hasta) (?:que (?:sea[n]?|llegue)\s+)?(?P<que>.+)")
_PASO = re.compile(_OYE + r"(?:hace cuant[oa]s?(?: (?:dias?|tiempo))?(?: (?:fue|paso|es|era))?|cuant[oa]s?(?: (?:dias?|tiempo|semanas?|meses))? (?:hace|han pasado|ha pasado|pasaron|van|llevo|llevamos)(?: (?:desde|de))?)(?: que fue)?\s+(?P<que>.+)")
# Estas se miran con el día ya quitado: «que tengo para mañana» → «que tengo para».
_AGENDA = re.compile(_OYE + r"(?:(?:que|cuales) (?:tengo|hay|me toca|me espera|planes (?:tengo|hay)|cosas tengo)(?: (?:que hacer|pendientes?|planead[oa]|apuntado|en (?:la|mi) agenda))*|"
                     r"como (?:pinta|viene|se ve|tengo|esta)(?: (?:mi|el|la|lo))?(?: (?:dia|agenda|cosa))?|(?:(?:dime|muestrame|ver) )?(?:mi|la) agenda|agenda|"
                     r"(?:estoy|tengo) libre|(?:tengo|hay) algo|resume(?:me)? (?:el |mi )?(?:dia)?)(?: (?:para|en|de|del|el|la|mi|dia))*")
_ESTA_SEMANA = re.compile(r"\b(?:(?:para|de|en) )?(?:(?:esta|la|mi) (?:proxima )?semana(?: que viene)?|(?:los )?proximos (?:siete |7 )?dias)\b")
_LLUVIA = re.compile(_OYE + r"(?:(?:va|ira) a llover|(?:llueve|llovera|hay lluvia|habra lluvia)|(?:hoy |manana )?(?:necesito|llevo|debo llevar|me llevo|saco) (?:la |una |el |un )?(?:sombrilla|paraguas|impermeable)|cuando (?:va a llover|llueve))(?: .{0,20})?")
_CLIMA = re.compile(_OYE + r"(?:(?:que|como)(?: tal)? (?:clima|tiempo|temperatura|calor|frio)?\s*(?:hace|hara|va a hacer|esta|estara|va a estar|hay|habra|tendremos)?(?: (?:el|de|la))?(?: (?:clima|tiempo|temperatura|cielo|calor|frio))?|"
                    r"(?:el |la )?(?:clima|temperatura|pronostico)|cuant[oa]s? (?:grados|calor|frio) (?:hace|hay|hara)|(?:va a hacer|hara|hace) (?:mucho )?(?:calor|frio|sol))(?: (?:para|en|de|del|el|la|afuera|ahora|aqui))*")
_DE_CLIMA = re.compile(r"\b(?:clima|temperatura|cielo|calor|frio|pronostico|grados|sol|tiempo (?:hace|hara|va a hacer))\b")
_HORA_DICHA = re.compile(r"\b(?:las? |mediodia|medianoche|medio dia)")


class Agenda:
    def __init__(self, notifications: Any, *, recordatorios: Any, tareas: Callable[[date], Sequence[Any]], memoria: Any, clima: Any,
                 reloj: Callable[[], datetime] = datetime.now) -> None:
        self._avisos, self._recordatorios, self._tareas, self._memoria, self._clima = notifications, recordatorios, tareas, memoria, clima
        self._reloj = reloj
        self._gramatica, self._usadas = Gramatica(GRUPOS), []

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        plano = " ".join(re.sub(r"[¿?¡!.,;]+(?=\s|$)|[¿¡]", " ", llano(frase)).split())
        ahora = self._reloj()
        texto = self._hora(plano, ahora) or self._fecha(plano, ahora) or self._del_dia(plano, ahora)
        if not texto:
            return False, None
        # Una lista se lee entera; lo demás es charla y no se queda en el historial.
        self._avisos.post_assistant(body=texto, urgency=0, expire_timeout_ms=12_000 + 70 * len(texto))
        return True, None

    def _frase(self, tema: str, **datos: Any) -> str:
        del self._usadas[:-200]
        return self._gramatica.armar(tema, datos, self._usadas)

    # ── horas y fechas ──
    def _hora(self, plano: str, ahora: datetime) -> str:
        if not (pide := _HORA.fullmatch(plano)) or plano == "la hora en":
            return ""
        alla = hora_en(pide["sitio"], ahora.astimezone()) if pide["sitio"] else ahora
        if alla is None:
            return f"No sé dónde queda «{pide['sitio']}». Prueba con la capital o una ciudad grande."
        datos = {"Son": "Es la" if alla.hour == 1 else "Son las", "son": "es la" if alla.hour == 1 else "son las", "hora": f"{alla.hour}:{alla.minute:02d}"}
        if not pide["sitio"]:
            return self._frase("son_las", **datos)
        if alla.date() != ahora.date():
            datos["hora"] += f" del {decir.DIAS[alla.weekday()]}"
        minutos = round((alla.utcoffset() - ahora.astimezone().utcoffset()).total_seconds() / 60)
        desfase = f"{duracion(abs(minutos) * 60)} {'más' if minutos > 0 else 'menos'} que aquí" if minutos else "la misma hora que aquí"
        return self._frase("hora_en", **datos, sitio=_como_nombre(pide["sitio"]), desfase=desfase)

    def _fecha(self, plano: str, ahora: datetime) -> str:
        hoy = ahora.date()
        if _HOY.fullmatch(plano):
            fecha = f"{escrita(hoy, hoy)} de {hoy.year}"
            fin = date(hoy.year, 12, 31)
            return self._frase("hoy_es", fecha=fecha, Fecha=fecha[:1].upper() + fecha[1:], n=hoy.timetuple().tm_yday, quedan=cuenta((fin - hoy).days))
        if falta := _FALTA.fullmatch(plano):
            return self._faltan(falta["que"], ahora)
        if paso := _PASO.fullmatch(plano):
            vez, nombre, resto = que_dia(paso["que"], hoy, pasado=True)
            if vez is None or vez > hoy or _sobra(resto):
                return ""
            if vez == hoy and "llevo" in plano:
                return ""  # «cuánto llevo hoy» es del diario
            if vez == hoy:
                return self._frase("es_hoy", que=nombre or "hoy")
            return self._frase("pasaron", dias=cuenta((hoy - vez).days), que=nombre or paso["que"], fecha=escrita(vez, hoy))
        if cae := _CAE.fullmatch(plano):
            vez, nombre, resto = que_dia(cae["que"], hoy, pasado=" fue " in plano)
            if vez is None or _sobra(resto):
                return ""  # «cuándo es mi cumpleaños» ya lo contestó la memoria, si lo sabía
            escrito = escrita(vez, hoy)
            dicho = self._frase("cae_en", que=nombre, Que=nombre[:1].upper() + nombre[1:], fecha=escrito) if nombre else self._frase("sera", fecha=escrito)
            return dicho + (f" {_lejos(vez, hoy)}" if vez > hoy and (nombre or re.search(r"\d de ", cae["que"])) else "")
        return ""

    def _faltan(self, que: str, ahora: datetime) -> str:
        hoy = ahora.date()
        if _HORA_DICHA.search(que):  # «para las 5»
            cuando = entender(f"recuérdame x {que}", ahora).cuando
            if cuando is not None and cuando - ahora < timedelta(days=1):
                return self._frase("falta_hora", dias=duracion((cuando - ahora).total_seconds() + 59), hora_dicha=f"{cuando.hour}:{cuando.minute:02d}")
        for dicho in (que, *erratas(que)):  # «navida»
            vez, nombre, resto = que_dia(dicho, hoy)
            if vez is not None and not (sobra := _sobra(resto)):
                break
        if vez is None or sobra:
            contado = self._memoria.fecha_de(que)
            if contado is None:
                return f"No sé cuándo es eso. Cuéntamelo, «{que} es el 12 de marzo», y llevo la cuenta." if len(que) < 60 else ""
            texto, vez = contado
            nombre = sujeto(texto) or texto
        dias, que = (vez - hoy).days, nombre or que
        if dias < 0:
            return self._frase("pasaron", dias=cuenta(-dias), que=que, fecha=escrita(vez, hoy))
        return self._frase("es_hoy" if not dias else "falta_uno" if dias == 1 else "faltan", dias=cuenta(dias), que=que, fecha=escrita(vez, hoy))

    # ── qué hay ese día ──
    def _del_dia(self, plano: str, ahora: datetime) -> str:
        hoy = ahora.date()
        semana = _ESTA_SEMANA.search(plano)
        if semana and _AGENDA.fullmatch(" ".join((plano[:semana.start()] + plano[semana.end():]).split())):
            return self._semana(hoy)
        vez, _nombre, resto = que_dia(plano, hoy)
        resto = " ".join(resto.split())
        dia = vez or hoy
        if _LLUVIA.fullmatch(resto):
            return self._tiempo(dia, ahora, solo_lluvia=True)
        if _DE_CLIMA.search(resto) and _CLIMA.fullmatch(resto):
            return self._tiempo(dia, ahora)
        if not _AGENDA.fullmatch(resto) or vez is None and not re.search(r"\b(?:agenda|dia)\b", resto):
            return ""
        cuando = decir.dia(dia, hoy)
        cosas = self._cosas(dia)
        lineas = [self._frase("dia_con" if cosas else "dia_sin", cuando=cuando), *(f"• {cosa}" for cosa in cosas)]
        if cielo := self._cielo(dia, ahora):
            lineas.append(f"{'• ' if cosas else ''}{cielo}")
        return "\n".join(lineas)

    def _cosas(self, dia: date) -> list[str]:
        citas = [f"{hora}: {decir.en_lista(item['que'], item['tipo'])}" for hora, item in self._recordatorios.del_dia(dia)]
        return [*self._memoria.del_dia(dia), *citas, *(f"Tarea: {tarea.title}" for tarea in self._tareas(dia))]

    def _semana(self, hoy: date) -> str:
        lineas = []
        for dia in (hoy + timedelta(days=n) for n in range(_SEMANA)):
            if cosas := self._cosas(dia):
                cuando = decir.dia(dia, hoy).removeprefix("el ")
                mas = f" y {len(cosas) - 3} más" if len(cosas) > 3 else ""
                lineas.append(f"• {cuando[:1].upper()}{cuando[1:]}: {'; '.join(cosas[:3])}{mas}")
        return "\n".join([self._frase("semana_con"), *lineas]) if lineas else self._frase("semana_sin")

    # ── el cielo ──
    def _pronostico(self, dia: date, ahora: datetime) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
        estado = self._clima.estado()
        if not self._clima.ajustes()["mostrar"] or ahora.timestamp() - (estado.get("obtenido") or 0) > 24 * 3600:
            return None, []
        serie = [t for t in estado.get("serie") or [] if t["t"] > ahora.timestamp() - 3600]
        return next((d for d in presentacion.dias(serie, ahora.astimezone()) if d["dia"] == dia), None), serie

    def _grados(self, celsius: float | None) -> str:
        return presentacion.grados(celsius, self._clima.ajustes()["unidad"])

    @staticmethod
    def _lluvia(del_dia: dict[str, Any], serie: list[dict[str, Any]]) -> str:
        """«lluvia desde las 15:00 (4 mm)», o "" si ese día no llueve."""
        horas = [datetime.fromtimestamp(t["t"]) for t in serie if (t.get("p1") or 0) >= _LLUVIA_HORA]
        primera = next((h for h in horas if h.date() == del_dia["dia"]), None)
        if primera is None and del_dia["lluvia"] < _LLUVIA_DIA:
            return ""
        cuanta = f" ({agua})" if (agua := presentacion.milimetros(del_dia["lluvia"])) else ""
        return f"lluvia desde {'la' if primera.hour == 1 else 'las'} {primera.hour}:00{cuanta}" if primera else f"lluvia a ratos{cuanta}"

    def _cielo(self, dia: date, ahora: datetime) -> str:
        """Una línea para la agenda, si se sabe."""
        del_dia, serie = self._pronostico(dia, ahora)
        if del_dia is None:
            return ""
        lluvia = self._lluvia(del_dia, serie)
        return f"Cielo: de {self._grados(del_dia['min'])} a {self._grados(del_dia['max'])}" + (f", {lluvia}" if lluvia else "")

    def _tiempo(self, dia: date, ahora: datetime, *, solo_lluvia: bool = False) -> str:
        del_dia, serie = self._pronostico(dia, ahora)
        if del_dia is None:
            return ("Hasta ese día no llega el pronóstico." if serie else
                    "Ahora no tengo el clima. Mira que haya internet y una ciudad en Configuración → Barra → Clima.")
        cuando, lluvia = decir.dia(dia, ahora.date()), self._lluvia(del_dia, serie)
        if solo_lluvia:
            return self._frase("llueve_si" if lluvia else "llueve_no", lluvia=lluvia, cuando=cuando)
        datos = {"min": self._grados(del_dia["min"]), "max": self._grados(del_dia["max"]), "lluvia": lluvia, "cuando": cuando}
        tramo = presentacion.tramo_actual(serie, ahora.timestamp()) if dia == ahora.date() else None
        if tramo is not None:
            return self._frase("clima_ahora", **datos, temp=self._grados(tramo["temp"]), cielo=_cielo_dicho(tramo.get("s1") or tramo.get("s6")))
        return self._frase("clima_dia", **datos, cielo=_cielo_dicho(del_dia["simbolo"]))


def _sobra(resto: str) -> bool:
    """Si, quitada la fecha, queda algo que no se entendió."""
    return not set(resto.split()) <= {"el", "la", "los", "las", "del", "de"}


def _cielo_dicho(simbolo: str | None) -> str:
    return simbolos.texto(simbolo or "").lower() or "sin más detalle"


def _lejos(vez: date, hoy: date) -> str:
    dias = (vez - hoy).days
    return "Es mañana." if dias == 1 else f"Faltan {cuenta(dias)}."


def _como_nombre(sitio: str) -> str:
    return " ".join(p if p in {"de", "del", "la", "el", "los", "las"} and n else p[:1].upper() + p[1:] for n, p in enumerate(sitio.split()))
