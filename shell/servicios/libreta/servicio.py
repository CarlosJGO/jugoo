"""La libreta de la mascota: la lista del mercado, lo que se gasta y las costumbres que se quieren coger o dejar.

Todo se queda en este equipo, en un archivo que solo puede leer su dueño. Aquí no
hay relojes: lo que merece comentarse lo recoge la charla con ``temas``.
"""
from __future__ import annotations

import copy
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from ...eventbus import EventBus
from ...runtime_paths import notebook_path
from ..agenda.fechas import cuenta
from ..charla.diario import mayor, miles
from ..charla.gramatica import Gramatica
from ..memoria.entender import MESES
from ..notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from ..recordatorios.entender import llano
from ..recordatorios.servicio import DESHACER, escribir
from .entender import MERCADO, Consulta, DeLista, Habito, consulta_gastos, de_habito, de_lista, gasto, lo_hizo, misma, quita_gasto
from .frases import GRUPOS

_MAX_COSAS, _MAX_GASTOS, _MAX_VECES = 200, 5000, 800
_VACIA = {"listas": {}, "ultima": MERCADO, "gastos": [], "habitos": {}, "sin": {}}
_METAS_SIN = (3, 7, 14, 21, 30, 60, 90, 100, 180, 365)


def _de(lista: str) -> str:
    return f"del {lista}" if lista == MERCADO else f"de {lista}"


def pesos(cuanto: int) -> str:
    return f"${miles(cuanto)}"


def racha(dias: list[str], hoy: date) -> int:
    """Días seguidos hasta hoy; si hoy aún no, hasta ayer."""
    hechos, dia, n = set(dias), hoy, 0
    if hoy.isoformat() not in hechos:
        dia -= timedelta(days=1)
    while dia.isoformat() in hechos:
        n, dia = n + 1, dia - timedelta(days=1)
    return n


class Libreta:
    def __init__(self, event_bus: EventBus, notifications: Any, *, path: Path | None = None, reloj: Callable[[], datetime] = datetime.now) -> None:
        self._bus, self._avisos, self._reloj = event_bus, notifications, reloj
        self._path = path or notebook_path()
        self._datos: dict[str, Any] = copy.deepcopy(_VACIA)
        self._gramatica, self._usadas = Gramatica(GRUPOS), []
        self._deshacer: dict[int, dict[str, Any]] = {}  # aviso → cómo estaba todo antes

    def start(self) -> None:
        self._datos = self._leer()
        self._bus.subscribe(NOTIFICATION_ACTION_INVOKED, self._contestado)

    def close(self) -> None:
        self._bus.unsubscribe(NOTIFICATION_ACTION_INVOKED, self._contestado)

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        hoy = self._reloj().date()
        if pide := consulta_gastos(frase):
            return self._gastado(pide, hoy)
        if quita_gasto(frase):
            return self._quitar_gasto()
        if nuevo := gasto(frase, hoy):
            return self._gastar(nuevo.cuanto, nuevo.que, nuevo.dia, hoy)
        if habito := de_habito(frase, hoy):
            return self._habito(habito, hoy)
        if lista := de_lista(frase):
            return self._lista(lista)
        for que in self._datos["habitos"]:
            if lo_hizo(frase, que):
                return self._cumplir(que, hoy - timedelta(days=1) if "ayer" in frase.lower() or "anoche" in frase.lower() else hoy)
        return False, None

    # ── listas ──
    def _lista(self, pide: DeLista) -> tuple[bool, str | None]:
        listas = self._datos["listas"]
        pide = pide._replace(lista=next((n for n in listas if llano(n) == llano(pide.lista)), pide.lista))  # con tilde o sin ella
        if pide.hace == "listas":
            con = [f"• {nombre[:1].upper()}{nombre[1:]}: {', '.join(suyas[:5])}{f' y {len(suyas) - 5} más' if len(suyas) > 5 else ''}" for nombre, suyas in listas.items() if suyas]
            return self._decir("\n".join(con) or "No tienes ninguna lista. Prueba «agrega leche a la lista».")
        if pide.hace == "menos":
            return self._tachar(pide)
        nombre = pide.lista or self._datos["ultima"]
        suyas = listas.get(nombre, [])
        if pide.hace == "ver":
            self._datos["ultima"] = nombre
            return self._decir("\n".join([self._frase("lista_ver", lista=_de(nombre)), *(f"• {una}" for una in suyas)]) if suyas else self._frase("lista_vacia", lista=_de(nombre)))
        if pide.hace == "vaciar":
            if not suyas:
                return self._decir(self._frase("lista_vacia", lista=_de(nombre))) if pide.seguro else (False, None)
            return self._cambiar({"listas": {k: v for k, v in listas.items() if k != nombre}}, self._frase("lista_vaciada", lista=_de(nombre)))
        nuevas = [una for una in pide.cosas if not any(misma(una, otra) for otra in suyas)]
        if not nuevas:
            return self._decir(self._frase("lista_ya", que=", ".join(pide.cosas)))
        if len(suyas) + len(nuevas) > _MAX_COSAS:
            return True, "Esa lista ya no da más: tacha algo primero"
        van = len(suyas) + len(nuevas)
        return self._cambiar({"listas": {**listas, nombre: [*suyas, *nuevas]}, "ultima": nombre},
                             self._frase("lista_mas", que=", ".join(nuevas), lista=_de(nombre), otra=nombre != MERCADO, van="Ya es una" if van == 1 else f"Van {van}"))

    def _tachar(self, pide: DeLista) -> tuple[bool, str | None]:
        """Sin decir cuál, en la última que se usó y, si no, en la que lo tenga."""
        listas = self._datos["listas"]
        nombres = [pide.lista] if pide.lista else [self._datos["ultima"], *listas]
        for nombre in nombres:
            suyas = listas.get(nombre, [])
            fuera = [una for una in suyas if any(misma(una, otra) for otra in pide.cosas)]
            if fuera:
                quedan = [una for una in suyas if una not in fuera]
                dicho = (self._frase("lista_menos", que=", ".join(fuera), quedan="Queda una" if len(quedan) == 1 else f"Quedan {len(quedan)}") if quedan
                         else self._frase("lista_fin", que=", ".join(fuera)))
                return self._cambiar({"listas": {**listas, nombre: quedan}, "ultima": nombre}, dicho)
        return (True, "Eso no está en ninguna lista") if pide.seguro else (False, None)

    # ── gastos ──
    def _suma(self, desde: date, hasta: date, que: str = "") -> dict[str, int]:
        suma: dict[str, int] = {}
        for uno in self._datos["gastos"]:
            if desde.isoformat() <= uno["dia"] <= hasta.isoformat() and (not que or misma(que, uno["que"])):
                suma[uno["que"]] = suma.get(uno["que"], 0) + uno["cuanto"]
        return suma

    def _gastar(self, cuanto: int, que: str, dia: date, hoy: date) -> tuple[bool, str | None]:
        gastos = [*self._datos["gastos"], {"cuanto": cuanto, "que": que, "dia": dia.isoformat()}][-_MAX_GASTOS:]
        mes = sum(self._suma(hoy.replace(day=1), hoy).values()) + (cuanto if dia >= hoy.replace(day=1) else 0)
        van = f"Este mes van {pesos(mes)}." if mes > cuanto else ""
        return self._cambiar({"gastos": gastos}, self._frase("gasto" if que else "gasto_solo", cuanto=pesos(cuanto), que=que, van=van or "Es lo primero del mes."))

    def _quitar_gasto(self) -> tuple[bool, str | None]:
        if not self._datos["gastos"]:
            return True, "No hay gastos anotados"
        *quedan, ultimo = self._datos["gastos"]
        return self._cambiar({"gastos": quedan}, f"Borrado: {pesos(ultimo['cuanto'])}{' en ' + ultimo['que'] if ultimo['que'] else ''}.")

    def _gastado(self, pide: Consulta, hoy: date) -> tuple[bool, str | None]:
        lunes, primero = hoy - timedelta(days=hoy.weekday()), hoy.replace(day=1)
        fin_de_antes = primero - timedelta(days=1)
        desde, hasta, cuando = {
            "hoy": (hoy, hoy, "hoy"), "ayer": (hoy - timedelta(days=1), hoy - timedelta(days=1), "ayer"), "semana": (lunes, hoy, "esta semana"),
            "semana pasada": (lunes - timedelta(days=7), lunes - timedelta(days=1), "la semana pasada"), "mes": (primero, hoy, "este mes"),
            "mes pasado": (fin_de_antes.replace(day=1), fin_de_antes, f"en {MESES[fin_de_antes.month - 1]}"), "ano": (date(hoy.year, 1, 1), hoy, "este año"),
        }.get(pide.periodo, (date.min, hoy, "en total"))
        suma = self._suma(desde, hasta, pide.que)
        if not suma:
            return self._decir(self._frase("gastado_nada", cuando=f"{cuando}{' en ' + pide.que if pide.que else ''}"))
        total = sum(suma.values())
        lineas = [self._frase("gastado", cuando=f"{cuando}{', en ' + pide.que if pide.que else ''}", cuanto=pesos(total))]
        if len(suma) > 1:
            grandes = sorted(suma.items(), key=lambda par: -par[1])
            lineas += [f"• {(que or 'sin decir en qué').capitalize()}: {pesos(cuanto)}" for que, cuanto in grandes[:5]]
            if len(grandes) > 5:
                lineas.append(f"• Lo demás: {pesos(sum(cuanto for _q, cuanto in grandes[5:]))}")
        # Contra los mismos días de antes: medio mes no se compara con uno entero.
        antes = {"semana": (lunes - timedelta(days=7), hoy - timedelta(days=7)),
                 "mes": (fin_de_antes.replace(day=1), fin_de_antes.replace(day=min(hoy.day, fin_de_antes.day)))}.get(pide.periodo)
        if antes and (otra := sum(self._suma(*antes, pide.que).values())):
            lineas.append(f"A estas alturas {'de la semana' if pide.periodo == 'semana' else 'del mes'} pasad{'a' if pide.periodo == 'semana' else 'o'} iban {pesos(otra)}.")
        return self._decir("\n".join(lineas))

    # ── hábitos ──
    def _cual(self, clase: str, que: str) -> str:
        """El que se llama así, o el único que hay si no se dice."""
        suyos = self._datos[clase]
        if not que:
            return next(iter(suyos)) if len(suyos) == 1 else ""
        return next((uno for uno in suyos if misma(uno, que) or lo_hizo(que, uno)), "")

    def _habito(self, pide: Habito, hoy: date) -> tuple[bool, str | None]:
        habitos, sin = self._datos["habitos"], self._datos["sin"]
        if pide.hace == "todos":
            lineas = [f"• {que[:1].upper()}{que[1:]}: {self._racha(dias, hoy)}" for que, dias in habitos.items()]
            lineas += [f"• Sin {que}: {cuenta((hoy - date.fromisoformat(desde)).days)}" for que, desde in sin.items()]
            return self._decir("\n".join(lineas) or "Todavía no llevo ninguna cuenta. Prueba «lleva la cuenta de ejercicio» o «dejé de fumar hoy».")
        if pide.hace == "crear":
            if self._cual("habitos", pide.que):
                return self._habito(Habito("ver", pide.que), hoy)
            return self._cambiar({"habitos": {**habitos, pide.que: []}}, self._frase("habito_nuevo", que=pide.que))
        if pide.hace == "sin":
            cual = self._cual("sin", pide.que) or pide.que
            return self._cambiar({"sin": {**sin, cual: pide.desde.isoformat()}}, self._frase("sin_hoy" if pide.desde == hoy else "sin_nuevo", que=cual, **self._desde(pide.desde, hoy)))
        if pide.hace == "recaer":
            cual = self._cual("sin", pide.que)
            if not cual:
                return False, None
            llevaba = cuenta((hoy - date.fromisoformat(sin[cual])).days)
            return self._cambiar({"sin": {**sin, cual: hoy.isoformat()}}, self._frase("recaer", dias=llevaba))
        if pide.hace == "borrar":
            for clase in ("habitos", "sin"):
                if cual := self._cual(clase, pide.que):
                    return self._cambiar({clase: {k: v for k, v in self._datos[clase].items() if k != cual}}, f"Listo, ya no llevo la cuenta de {cual}.")
            return False, None
        if cual := self._cual("sin", pide.que):
            return self._decir(self._frase("sin_hoy" if sin[cual] == hoy.isoformat() else "sin_va", que=cual, **self._desde(date.fromisoformat(sin[cual]), hoy)))
        if pide.hace == "ver_sin":
            return True, f"De eso no llevo la cuenta. Dime «llevo 3 días sin {pide.que}» y empiezo"
        if cual := self._cual("habitos", pide.que):
            dias = habitos[cual]
            return self._decir(f"{cual[:1].upper()}{cual[1:]}: {self._racha(dias, hoy)}. En los últimos 30 días, {sum(d > (hoy - timedelta(days=30)).isoformat() for d in dias)} veces.")
        return False, None

    @staticmethod
    def _desde(desde: date, hoy: date) -> dict[str, str]:
        return {"dias": cuenta((hoy - desde).days), "desde": "hoy" if desde == hoy else "ayer" if (hoy - desde).days == 1 else f"el {desde.day} de {MESES[desde.month - 1]}"}

    @staticmethod
    def _racha(dias: list[str], hoy: date) -> str:
        if not dias:
            return "aún sin estrenar"
        if (n := racha(dias, hoy)) > 1:
            return f"{n} días seguidos"
        hace = (hoy - date.fromisoformat(max(dias))).days
        return "hoy" if not hace else "ayer" if hace == 1 else f"la última vez, hace {hace} días"

    def _cumplir(self, que: str, dia: date) -> tuple[bool, str | None]:
        dias = self._datos["habitos"][que]
        if dia.isoformat() in dias:
            return self._decir(self._frase("habito_ya"))
        nuevos = sorted([*dias, dia.isoformat()])[-_MAX_VECES:]
        n, hoy = racha(nuevos, self._reloj().date()), self._reloj().date()
        semana = sum(d > (hoy - timedelta(days=7)).isoformat() for d in nuevos)
        dicho = f"Van {n} días seguidos." if n > 1 else "La primera de muchas." if not dias else f"{semana} en los últimos siete días." if semana > 1 else "De vuelta."
        return self._cambiar({"habitos": {**self._datos["habitos"], que: nuevos}}, self._frase("habito_va", que=que, racha=dicho))

    # ── lo que comenta por su cuenta ──
    def temas(self, ahora: datetime) -> dict[str, dict[str, Any]]:
        """Lo que sabe la libreta y vale la pena decir ahora, para la charla."""
        hoy, temas = ahora.date(), {}
        if (compra := self._datos["listas"].get(MERCADO, [])) and len(compra) >= 3 and ahora.hour >= 9:
            temas["lista_llena"] = {"n": len(compra), "que": compra[0]}
        lunes = hoy - timedelta(days=hoy.weekday())
        semana = self._suma(lunes, hoy)
        if len(semana) >= 2 and hoy.weekday() >= 4:
            en, _cuanto = mayor({que: cuanto for que, cuanto in semana.items() if que})
            temas["gasto_semana"] = {"cuanto": pesos(sum(semana.values())), "que": en}
        flojos = [(que, (hoy - date.fromisoformat(max(dias))).days) for que, dias in self._datos["habitos"].items() if dias]
        if flojo := max((f for f in flojos if 2 <= f[1] <= 10), key=lambda f: f[1], default=None):
            temas["habito_flojo"] = {"que": flojo[0], "n": flojo[1]}
        for que, desde in self._datos["sin"].items():
            if (dias := (hoy - date.fromisoformat(desde)).days) in _METAS_SIN:
                temas["sin_meta"] = {"que": que, "n": dias}
        return temas

    # ── decirlo y guardarlo ──
    def _frase(self, tema: str, **datos: Any) -> str:
        del self._usadas[:-200]
        return self._gramatica.armar(tema, datos, self._usadas)

    def _decir(self, texto: str) -> tuple[bool, None]:
        self._avisos.post_assistant(body=texto, urgency=0, expire_timeout_ms=12_000 + 70 * len(texto))
        return True, None

    def _cambiar(self, cambio: dict[str, Any], dicho: str) -> tuple[bool, str | None]:
        antes = self._datos
        if not self._guardar({**antes, **cambio}):
            return True, "No pude guardarlo en el disco, así que no cuentes con ello"
        aviso = self._avisos.post_assistant(body=dicho, urgency=0, expire_timeout_ms=9_000 + 70 * len(dicho), actions=((DESHACER, "Deshacer"),))
        if aviso is not None:
            self._deshacer = {aviso.id: antes}  # solo lo último: deshacer algo de antes se llevaría lo nuevo
        return True, None

    def _contestado(self, payload: tuple[int, str]) -> None:
        numero, accion = payload
        if accion == DESHACER and numero in self._deshacer:
            self._guardar(self._deshacer.pop(numero))

    def _leer(self) -> dict[str, Any]:
        try:
            d = json.loads(self._path.read_text(encoding="utf-8"))
            return {"listas": {str(n): [str(c) for c in suyas] for n, suyas in d["listas"].items()}, "ultima": str(d["ultima"]),
                    "gastos": [{"cuanto": int(g["cuanto"]), "que": str(g["que"]), "dia": date.fromisoformat(g["dia"]).isoformat()} for g in d["gastos"]],
                    "habitos": {str(h): sorted(date.fromisoformat(x).isoformat() for x in dias) for h, dias in d["habitos"].items()},
                    "sin": {str(s): date.fromisoformat(desde).isoformat() for s, desde in d["sin"].items()}}
        except FileNotFoundError:
            return copy.deepcopy(_VACIA)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"shell: libreta: no se pudo leer {self._path}: {error}", flush=True)
            try:  # que el siguiente no lo pise
                self._path.replace(self._path.with_suffix(".roto"))
            except OSError:
                pass
            return copy.deepcopy(_VACIA)

    def _guardar(self, datos: dict[str, Any]) -> bool:
        try:
            escribir(self._path, json.dumps(datos, indent=1, ensure_ascii=False) + "\n")
        except OSError as error:
            print(f"shell: libreta: no se pudo guardar: {error}", flush=True)
            return False
        self._datos = datos
        return True
