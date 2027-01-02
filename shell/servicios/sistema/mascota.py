"""«¿Cuánta batería queda?», «¿cómo está el PC?», «¿qué gasta tanta memoria?»: el estado del equipo, por la mascota.

Solo mira cuando se le pregunta. El uso del procesador es una media entre dos
lecturas, así que esas respuestas tardan un segundo.
"""
from __future__ import annotations

import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Callable, Sequence

from gi.repository import GLib

from ... import config
from ..charla.diario import duracion
from ..charla.equipo import gastos, gigas
from ..charla.repertorio import limpiar
from ..recordatorios.entender import llano
from .battery import read_battery

_MEDIR_MS = 1000
_CAPTURA_MS = 700  # que la caja de preguntar ya no esté delante
_MEMORIA_LLENA, _DISCO_LLENO, _CPU_LLENA = 85, 90, 85

_DIME = r"(?:(?:dime|muestrame|dame|sabes|y|a ver) )?"
_PC = r"(?:(?:el|la|mi|este|esta|tu) )?(?:pc|compu|computador|computadora|equipo|portatil|laptop|ordenador|sistema|maquina)"
_BATERIA = re.compile(_DIME + r"(?:(?:cuant[oa]|que|como (?:esta|va|anda)|cuanto (?:me )?(?:queda|dura|falta) (?:de|a|la)?) ?)?(?:(?:porcentaje|nivel|estado) (?:de|tiene) )?(?:(?:de |a )?(?:la |mi )?)?(?:bateria|carga|pila)"
                      r"(?: (?:tengo|queda|me queda|hay|tiene|tenemos|esta|le queda|del?|ahora|" + _PC + r"))*|(?:esta |estoy |se esta )(?:cargando|conectado|enchufado)|cuanto (?:me )?(?:dura|falta para cargar).*")
_DISCO = re.compile(_DIME + r"(?:(?:cuant[oa]|que|como (?:esta|va)) )?(?:(?:el |mi )?(?:espacio|almacenamiento|disco)(?: duro)?)(?: (?:libre|disponible|en (?:el )?disco|tengo|queda|me queda|hay|ocupado|lleno|usado|tiene|de|del|" + _PC + r"))*|(?:esta|tengo) (?:el )?(?:lleno (?:el )?)?disco(?: lleno)?")
_QUIEN = re.compile(_DIME + r"(?:que|quien|cual)(?: (?:app|programa|aplicacion|cosa|proceso|es lo que))?(?: (?:me|se))?(?: (?:esta|anda))? (?:mas )?(?:gasta|gastando|consume|consumiendo|come|comiendo|usa|usando|ocupa|ocupando|pesa|traga|tragando)(?: (?:mas|tanta|tanto|mucha|la|el|toda|de))*(?: (?P<que>memoria|ram|procesador|cpu|recursos|pc))?"
                    r"|por ?que (?:esta|va|anda) (?:tan )?(?:lent[oa]|pegad[oa]|trabad[oa]|caliente) ?(?:" + _PC + r")?|por ?que " + _PC + r" (?:esta|va|anda) (?:tan )?(?:lent[oa]|pegad[oa]|trabad[oa]|caliente)|por ?que suena tanto.*")
_MEMORIA = re.compile(_DIME + r"(?:(?:cuant[oa]|que|como (?:esta|va|anda)) )?(?:la )?(?:memoria|ram)(?: ram)?(?: (?:tengo|queda|me queda|hay|uso|estoy usando|se usa|usada|libre|disponible|gasto|tiene|" + _PC + r"))*")
_CALOR = re.compile(_DIME + r"(?:(?:a )?(?:que|cuant[oa]s?|como (?:esta|va)) )?(?:la )?(?:temperatura|grados)(?: (?:tiene|esta|hay en|de|del?))* ?(?:(?:el |la )?(?:procesador|cpu|grafica|gpu)|" + _PC + r")|esta (?:muy )?caliente " + _PC + r"|" + _PC + r" esta (?:muy )?caliente")
_CPU = re.compile(_DIME + r"(?:(?:cuant[oa]|que tanto|como (?:esta|va|anda)|uso (?:de|del)) )?(?:(?:el |la )?(?:procesador|cpu))(?: (?:tengo|uso|se usa|estoy usando|gasto|ahora))*")
_RED = re.compile(_DIME + r"(?:(?:hay|tengo|tenemos|funciona|sirve|como (?:esta|va|anda)|ya (?:hay|volvio)|se fue|esta) )(?:el |la )?(?:internet|wifi|red|conexion|conectado a internet)|estoy (?:conectad[oa]|en linea)(?: a (?:internet|que red))?|a que (?:red|wifi)(?: \w+){0,3}|en que (?:red|wifi) estoy")
_IP = re.compile(_DIME + r"(?:cual es )?(?:mi|la) (?:direccion )?ip(?: (?:local|del? " + _PC + r"))?")
_PRENDIDO = re.compile(_DIME + r"(?:hace cuanto|desde cuando|cuanto (?:tiempo )?(?:lleva|hace que)|a que horas?)(?: (?:que|se|esta|lleva))*(?: (?:prendi|encendi|prendio|encendio|prendid[oa]|encendid[oa]|arranco|inicio))?(?: (?:que|se|esta))*(?: " + _PC + r")?(?: (?:prendid[oa]|encendid[oa]|sin (?:apagar|reiniciar)))?|uptime")
_COMO = re.compile(_DIME + r"(?:como (?:esta|anda|va|sigue|se siente|ves) |estado (?:de|del) |(?:revisa|chequea|examina|diagnostica)(?:me)? |que tal (?:esta |va )?|(?:todo bien|todo en orden) (?:con|en) )(?:a )?" + _PC + r"|(?:diagnostico|chequeo|revision)(?: (?:de|del) " + _PC + r")?")
_CAPTURA = re.compile(r"(?:(?:puedes|podrias|quiero|necesito) )?(?:(?:haz|toma|saca|hacer|tomar|sacar|dame|tira)(?:me|le|te)? )?(?:un |una )?(?:otra )?(?:captura|pantallazo|screenshot|capture)(?: (?P<zona>de (?:una )?(?:zona|region|parte|area|trozo|pedazo)))?(?: (?:de|a) (?:(?:la|toda la) )?pantalla(?: completa)?)?")


def encendido() -> float:
    """Segundos desde que se encendió, contando lo suspendido."""
    return time.clock_gettime(time.CLOCK_BOOTTIME)


def _lista(partes: Sequence[str]) -> str:
    return " y ".join(filter(None, (", ".join(partes[:-1]), *partes[-1:])))


class EstadoMascota:
    """``leer`` es un ``SystemStatsService`` propio; ``apps``, las ventanas abiertas (nombre, pid, si es una terminal)."""

    def __init__(self, notifications: Any, *, leer: Callable[[], Any], apps: Callable[[], Sequence[tuple[str, int, bool]]], red: Callable[[], Any],
                 capturar: Callable[[bool], None], bateria: Callable[[], Any] = read_battery, home: Path | None = None) -> None:
        self._avisos, self._leer, self._apps, self._red, self._capturar = notifications, leer, apps, red, capturar
        self._bateria, self._home = bateria, home or Path.home()
        self._source = 0

    def close(self) -> None:
        if self._source:
            GLib.source_remove(self._source)
            self._source = 0

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        limpio = limpiar(llano(frase))
        if captura := _CAPTURA.fullmatch(limpio):
            GLib.timeout_add(_CAPTURA_MS, lambda: bool(self._capturar(bool(captura["zona"]))) and False)
            return True, None
        for patron, responde in ((_BATERIA, self._de_bateria), (_DISCO, self._de_disco), (_MEMORIA, self._de_memoria), (_CALOR, self._de_calor),
                                 (_IP, self._de_ip), (_RED, self._de_red)):
            if patron.fullmatch(limpio):
                self._decir(responde())
                return True, None
        # «¿Hace cuánto?» a secas no dice de qué.
        if _PRENDIDO.fullmatch(limpio) and re.search(r"uptime|prend|encend|arranc|inici|apagar|reiniciar", limpio):
            self._decir(f"Lleva {duracion(encendido())} sin apagarse.")
            return True, None
        if quien := _QUIEN.fullmatch(limpio):
            if not quien["que"] and not re.search(r"lent|pegad|trabad|caliente|suena|consum|gastando", limpio):
                return False, None  # «qué come» es de ella
            self._midiendo(lambda uso, antes, segundos: self._de_quien(quien["que"] or "", uso, antes, segundos))
            return True, None
        if _CPU.fullmatch(limpio):
            self._midiendo(lambda uso, _antes, _s: f"El procesador va al {round(uso)} %{self._grados()}.")
            return True, None
        if _COMO.fullmatch(limpio):
            self._midiendo(self._general)
            return True, None
        return False, None

    def _decir(self, texto: str) -> None:
        self._avisos.post_assistant(body=texto, urgency=0, expire_timeout_ms=12_000 + 70 * len(texto))

    def _midiendo(self, responde: Callable[[float, dict[str, tuple[float, int]], float], str]) -> None:
        self.close()
        self._leer()
        antes, desde = gastos(self._apps()), time.monotonic()

        def ya() -> bool:
            self._source = 0
            self._decir(responde(self._leer().cpu.usage_percent or 0, antes, time.monotonic() - desde))
            return False
        self._source = GLib.timeout_add(_MEDIR_MS, ya)

    # ── una cosa ──
    def _de_bateria(self) -> str:
        b = self._bateria()
        if b is None:
            return "Este equipo no tiene batería: vive del enchufe."
        queda = f" A este paso, {duracion(b.minutes_left * 60)}{' para llenarse' if b.charging else ' más'}." if b.minutes_left else ""
        if b.plugged:
            return f"Batería al {b.percent} %, conectada." + (queda if b.charging else " Puedes soltar el cable." if b.percent >= 95 else "")
        return f"Batería al {b.percent} %.{queda}" + (" Ve buscando el cargador." if b.percent <= 20 else "")

    def _discos(self) -> list[tuple[str, Any]]:
        """El sistema y lo personal; si están en el mismo disco, una vez."""
        vistos, discos = set(), []
        for nombre, ruta in (("tus archivos", self._home), ("el sistema", Path("/"))):
            uso = shutil.disk_usage(ruta)
            if (clave := (uso.total, uso.free)) not in vistos:
                vistos.add(clave)
                discos.append((nombre, uso))
        return discos

    def _de_disco(self) -> str:
        discos = self._discos()
        partes = [f"{gigas(d.free)} libres de {gigas(d.total)}{f' para {nombre}' if len(discos) > 1 else ''}" for nombre, d in discos]
        lleno = any(100 * d.used / d.total >= _DISCO_LLENO for _n, d in discos)
        return f"Quedan {_lista(partes)}." + (" Está casi lleno: la papelera y las descargas suelen dar sorpresas." if lleno else "")

    def _de_memoria(self) -> str:
        m = self._leer().memory
        if not m.total_bytes:
            return "No pude leer la memoria."
        pesadas = [f"{app} ({gigas(peso)})" for app, peso in self._pesadas()[:3]]
        return (f"Memoria al {round(m.usage_percent)} %: {gigas(m.available_bytes or 0)} libres de {gigas(m.total_bytes)}."
                + (f" Lo que más ocupa: {_lista(pesadas)}." if pesadas else ""))

    def _pesadas(self) -> list[tuple[str, int]]:
        pesos = {app: gasto[1] for app, gasto in gastos(self._apps()).items()}
        return sorted(((app, peso) for app, peso in pesos.items() if peso >= 100 * 1024**2), key=lambda par: -par[1])

    def _grados(self) -> str:
        grados = self._leer().cpu.temperature_c
        return f", a {round(grados)} °C" if grados is not None else ""

    def _de_calor(self) -> str:
        e = self._leer()
        partes = [f"{que} a {round(c)} °C" for que, c in (("procesador", e.cpu.temperature_c), ("gráfica", e.gpu.temperature_c)) if c is not None]
        if not partes:
            return "No encuentro los sensores de temperatura."
        caliente = (e.cpu.temperature_c or 0) > config.STATS_CPU_WARM_C or (e.gpu.temperature_c or 0) > config.STATS_GPU_NORMAL_C
        texto = _lista(partes)
        return f"{texto[:1].upper()}{texto[1:]}. " + ("Está caliente: revisa que respire bien." if caliente else "Todo normal.")

    def _de_ip(self) -> str:
        red = self._red().primary
        return f"Tu IP en esta red es {red.ip_address}." if red is not None and red.ip_address else "Ahora no estás en ninguna red."

    def _de_red(self) -> str:
        red = self._red()
        por = "" if red.primary is None else " por cable" if red.primary.device_type == "ethernet" else f" por el wifi {red.primary.connection_name}"
        if red.connectivity.has_internet:
            return f"Sí, hay internet{por}."
        return f"Estás en la red{por}, pero no sale a internet: suele ser el router." if por else "No, no hay ninguna red conectada."

    # ── con una medida ──
    def _trabajan(self, antes: dict[str, tuple[float, int]], segundos: float) -> list[tuple[str, int]]:
        """Cuánto procesador se lleva cada app, de más a menos."""
        ahora = gastos(self._apps())
        partes = ((app, round(100 * (cpu - antes[app][0]) / (segundos * (os.cpu_count() or 1)))) for app, (cpu, _m) in ahora.items() if app in antes)
        return sorted((par for par in partes if par[1] >= 2), key=lambda par: -par[1])

    def _de_quien(self, que: str, uso: float, antes: dict[str, tuple[float, int]], segundos: float) -> str:
        memoria = _lista([f"{app} ({gigas(peso)})" for app, peso in self._pesadas()[:3]])
        cpu = _lista([f"{app} ({parte} %)" for app, parte in self._trabajan(antes, segundos)[:3]])
        lineas = []
        if que not in {"procesador", "cpu"}:
            lineas.append(f"En memoria, {memoria}." if memoria else "En memoria, nada que llame la atención.")
        if que not in {"memoria", "ram"}:
            lineas.append(f"En procesador, {cpu}; en total va al {round(uso)} %." if cpu else f"El procesador va al {round(uso)} % y ninguna app abierta destaca.")
        return " ".join(lineas)

    def _general(self, uso: float, antes: dict[str, tuple[float, int]], segundos: float) -> str:
        """Primero el veredicto y luego los datos."""
        e, b = self._leer(), self._bateria()
        males = []
        if uso >= _CPU_LLENA:
            trabaja = self._trabajan(antes, segundos)
            males.append("el procesador va a tope" + (f" por {trabaja[0][0]}" if trabaja else ""))
        if (e.memory.usage_percent or 0) >= _MEMORIA_LLENA:
            pesa = self._pesadas()
            males.append("queda poca memoria" + (f" y {pesa[0][0]} es lo que más ocupa" if pesa else ""))
        if (e.cpu.temperature_c or 0) > config.STATS_CPU_WARM_C:
            males.append("está caliente")
        if any(100 * d.used / d.total >= _DISCO_LLENO for _n, d in self._discos()):
            males.append("el disco está casi lleno")
        if b is not None and not b.plugged and b.percent <= 20:
            males.append("la batería está baja")
        if not self._red().connectivity.has_internet:
            males.append("no hay internet")
        datos = [f"• Procesador: {round(uso)} %{self._grados()}"]
        if e.memory.total_bytes:
            datos.append(f"• Memoria: {round(e.memory.usage_percent)} %, {gigas(e.memory.available_bytes or 0)} libres")
        datos.append(f"• Disco: {gigas(self._discos()[0][1].free)} libres")
        if b is not None:
            datos.append(f"• Batería: {b.percent} %{', conectada' if b.plugged else ''}")
        datos.append(f"• Encendido hace {duracion(encendido())}")
        return "\n".join([f"Ojo: {_lista(males)}." if males else "Todo en orden por aquí.", *datos])
