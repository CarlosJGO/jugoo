"""Lo que el diario sabe de otros días: «¿qué hice el lunes?», «¿cómo me fue esta semana?», «¿a qué hora rindo más?».

También las costumbres: qué sueles hacer a esta hora. Solo cuenta lo que hay en
``diario.py``: apps, artistas y cantidades.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any, Callable

from ..agenda.fechas import cuenta, que_dia
from ..recordatorios.entender import llano
from ..recordatorios.repetir import DIAS
from .diario import Diario, dia_de, duracion, mayor, miles
from .repertorio import limpiar
from .sorpresas import LOGROS

_UN_RATO = 600  # segundos en una hora: menos que eso es pasar por ahí
_MIRA, _MINIMO, _CASI_SIEMPRE = 14, 4, 0.6  # días que mira, los que hacen costumbre y en qué parte de ellos

_SABES = r"(?:(?:sabes|recuerdas|te acuerdas(?: de)?|dime|cuentame|y|a ver) )?(?:de )?(?:lo )?"
_QUE_HICE = re.compile(_SABES + r"(?:(?:que|en que) (?:hice|estuve haciendo|use|hicimos|estuve|anduve|trabaje)|como (?:me fue|estuvo|fue|me rindio)|(?:resumen|resumeme)(?: del?)?|cuanto (?:tiempo )?(?:estuve|trabaje|use)(?: (?:aqui|en el pc|el pc|el computador))?)(?: (?:el dia de|el dia|mi dia de))? (?P<dia>.+)")
_SEMANA = re.compile(_SABES + r"(?:(?:como (?:me (?:fue|ha ido|va)|va|estuvo|fue|voy)|que (?:hice|he hecho)|resumen(?: de)?|balance(?: de)?|cuanto (?:tiempo )?(?:llevo|estuve|he estado|use el pc))(?: en)?(?: el pc)? )?(?:esta semana|la semana|mi semana)")
_MAS = re.compile(_SABES + r"(?:que|cual) dia(?: fue el que| fue)? (?:(?:use|estuve|trabaje|he usado|he estado)(?: el pc| aqui| en el pc)? (?:mas|mas tiempo)|mas (?:use|estuve|trabaje|largo))(?: (?:el pc|el computador|aqui|en el pc))?")
_PICO = re.compile(_SABES + r"(?:a que horas?|en que horas?|cuando|cual es mi hora|que horas?) (?:(?:es que )?(?:rindo|uso|trabajo|estoy|escribo|soy|me rinde)(?: (?:el pc|aqui|en el pc|activ[oa]|productiv[oa]))* ?mas(?: (?:el pc|aqui|en el pc|activ[oa]|productiv[oa]))*|(?:mas )?(?:activa|productiva|pico|fuerte))")
_AHORA = re.compile(_SABES + r"que (?:suelo hacer|hago(?: yo)?(?: (?:normalmente|siempre|casi siempre))?|acostumbro(?: a)? hacer)(?: (?:normalmente|siempre))? a esta hora(?: (?:normalmente|siempre))?|(?:mi )?rutina|(?:cuales son )?mis costumbres")
_JUNTOS = re.compile(r"(?:(?:hace )?cuanto(?: tiempo)? (?:llevamos(?: (?:juntos|conociendonos|de amigos|de amistad))?|hace que (?:nos conocemos|te conozco|me conoces|estas(?: aqui| conmigo)?)|nos conocemos|llevas (?:aqui|conmigo))|desde cuando (?:nos conocemos|me conoces|estas(?: aqui| conmigo)?|te tengo)|cuando nos conocimos)")
_LOGROS = re.compile(r"(?:(?:cuales son |ver |muestrame |dime )?(?:mis |los |tus )?(?:logros|medallas|trofeos)|que logros (?:tengo|hay|llevo|me faltan))")


def costumbre(diario: Diario, ahora: datetime) -> tuple[str, int] | None:
    """(la app de casi todos los días a esta hora, en cuántos), si la hay."""
    hora, dias, veces = str(ahora.hour), 0, {}
    for n in range(1, _MIRA + 1):
        suyas = diario.dias.get(dia_de(ahora - timedelta(days=n)), {}).get("horas", {}).get(hora)
        if suyas and sum(suyas.values()) >= _UN_RATO:
            dias += 1
            app, segundos = mayor(suyas)
            if segundos >= _UN_RATO:
                veces[app] = veces.get(app, 0) + 1
    app, cuantas = mayor(veces)
    return (app, int(cuantas)) if cuantas >= _MINIMO and cuantas >= _CASI_SIEMPRE * dias else None


def por_horas(diario: Diario) -> dict[int, float]:
    suma: dict[int, float] = {}
    for dia in diario.dias.values():
        for hora, apps in dia["horas"].items():
            suma[int(hora)] = suma.get(int(hora), 0.0) + sum(apps.values())
    return suma


def _en_lista(segundos: dict[str, float], cuantas: int) -> str:
    return ", ".join(f"{que} ({duracion(s)})" for que, s in sorted(segundos.items(), key=lambda par: -par[1])[:cuantas] if s >= 60)


class Historia:
    def __init__(self, diario: Diario, frase: Callable[..., str], contestar: Callable[[str], None], reloj: Callable[[], datetime]) -> None:
        self._diario, self._frase, self._contestar, self._reloj = diario, frase, contestar, reloj

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        limpio, ahora = limpiar(llano(frase)), self._reloj()
        for patron, responde in ((_SEMANA, self._semana), (_MAS, self._dia_mayor), (_PICO, self._pico), (_AHORA, self._a_esta_hora),
                                 (_JUNTOS, self._juntos), (_LOGROS, self._logros)):
            if patron.fullmatch(limpio):
                self._contestar(responde(ahora))
                return True, None
        if hice := _QUE_HICE.fullmatch(limpio):
            hoy = date.fromisoformat(dia_de(ahora))
            cual, _nombre, resto = que_dia(hice["dia"], hoy, pasado=True)
            if cual is not None and cual < hoy and set(resto.split()) <= {"el", "pasado", "dia", "de", "en", "pc"}:
                self._contestar(self._de_dia(cual, hoy))
                return True, None
        return False, None

    def _de_dia(self, cual: date, hoy: date) -> str:
        hace = (hoy - cual).days
        cuando = "ayer" if hace == 1 else "anteayer" if hace == 2 else f"el {DIAS[cual.weekday()]} {cual.day}"
        dia = self._diario.dias.get(cual.isoformat())
        if dia is None or dia["total"] < 60:
            return self._frase("dia_nada", cuando=cuando)
        lineas = [self._frase("dia_fue", cuando=cuando, tiempo=duracion(dia["total"]))]
        if apps := _en_lista(dia["apps"], 3):
            lineas.append(f"• Sobre todo {apps}")
        artista, segundos = mayor(dia["musica"])
        if segundos >= 600:
            lineas.append(f"• Sonó {artista}")
        if dia["teclas"] >= 100:
            lineas.append(f"• {miles(dia['teclas'])} teclas y clics")
        horas = sorted(int(h) for h, suyas in dia["horas"].items() if sum(suyas.values()) >= _UN_RATO)
        if len(horas) > 1:
            horas.sort(key=lambda h: (h - 5) % 24)  # el día empieza a las 5
            lineas.append(f"• De {horas[0]}:00 a {(horas[-1] + 1) % 24}:00, más o menos")
        return "\n".join(lineas)

    def _semana(self, ahora: datetime) -> str:
        d = self._diario
        estos = [d.dia(ahora), *d.anteriores(ahora, 6)]
        total = sum(dia["total"] for dia in estos)
        lineas = [self._frase("semana_fue", tiempo=duracion(total), n=f"{len(estos)} día{'s' * (len(estos) > 1)}")]
        if apps := _en_lista(d.semana(ahora), 3):
            lineas.append(f"• Lo más usado: {apps}")
        artista, segundos = mayor(d.semana(ahora, "musica"))
        if segundos >= 600:
            lineas.append(f"• Lo que más sonó: {artista}")
        if len(estos) > 1:
            lineas.append(f"• {self._dia_mayor(ahora)}")
        antes = [d.dias[dia] for n in range(7, 14) if (dia := dia_de(ahora - timedelta(days=n))) in d.dias]
        if len(antes) >= 3:
            suyo = sum(dia["total"] for dia in antes)
            lineas.append(f"• La anterior fueron {duracion(suyo)}: {'esta va más cargada' if total > suyo else 'esta va más suave'}")
        return "\n".join(lineas)

    def _dia_mayor(self, ahora: datetime) -> str:
        dias = {n: dia["total"] for n in range(7) if (dia := self._diario.dias.get(dia_de(ahora - timedelta(days=n))))}
        if not dias or not max(dias.values()):
            return "Todavía no tengo días para comparar."
        n = max(dias, key=dias.__getitem__)
        dia = (ahora - timedelta(hours=5, days=n)).weekday()
        return f"El día más largo fue {'hoy' if not n else 'ayer' if n == 1 else 'el ' + DIAS[dia]}, con {duracion(dias[n])}"

    def _pico(self, _ahora: datetime) -> str:
        horas = por_horas(self._diario)
        if sum(horas.values()) < 3 * 3600:
            return self._frase("aun_no_se")
        hora = max(horas, key=horas.__getitem__)
        return self._frase("hora_pico", que=f"{hora}:00", hasta=f"{(hora + 1) % 24}:00")

    def _a_esta_hora(self, ahora: datetime) -> str:
        suele = costumbre(self._diario, ahora)
        return self._frase("costumbre_dicha", app=suele[0], n=suele[1]) if suele else self._frase("aun_no_se")

    def _juntos(self, ahora: datetime) -> str:
        dias = self._diario.juntos(ahora)
        return self._frase("juntos", dias=cuenta(dias)) if dias else self._frase("juntos_hoy")

    def _logros(self, _ahora: datetime) -> str:
        suyos = self._diario.logros
        lineas = [f"• {nombre}: {por}" if clave in suyos else "• ???" for clave, nombre, por, _cumple in LOGROS]
        lineas.sort(key=lambda linea: linea == "• ???")
        return "\n".join([f"Logros: {len(suyos)} de {len(LOGROS)}.", *lineas])
