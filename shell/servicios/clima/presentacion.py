"""Serie guardada → lo que muestran la barra y el desplegable.

Se calcula con la hora actual, así un dato viejo de la caché sigue
mostrando la hora y los días que tocan.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from . import simbolos

DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
VIEJO = 3 * 3600  # Desde aquí se avisa de que el dato no es reciente.
DIAS_MOSTRADOS = 6
HORAS_MOSTRADAS = 6


def grados(celsius: float | None, unidad: str) -> str:
    if celsius is None:
        return "--"
    valor = celsius * 9 / 5 + 32 if unidad == "f" else celsius
    return f"{math.floor(valor + 0.5)}°"  # como Math.round; un int nunca da "-0°"


def _local(epoch: float, zona=None) -> datetime:
    return datetime.fromtimestamp(epoch, zona) if zona else datetime.fromtimestamp(epoch).astimezone()


def milimetros(valor: float) -> str:
    """Lluvia del día; menos de 0,1 mm no se muestra."""
    if valor < 0.1:
        return ""
    texto = f"{valor:.1f}".replace(".", ",") if valor < 1 else f"{math.floor(valor + 0.5)}"
    return f"{texto} mm"


def cuando(epoch: float | None, ahora: datetime) -> str:
    if not epoch:
        return ""
    momento = _local(epoch, ahora.tzinfo)
    hora = momento.strftime("%H:%M")
    dias = (ahora.date() - momento.date()).days
    if dias == 0:
        return f"hoy {hora}"
    if dias == 1:
        return f"ayer {hora}"
    return f"{momento.day} {MESES[momento.month - 1]} {hora}"


def nombre_dia(dia: date, hoy: date) -> str:
    if dia == hoy:
        return "Hoy"
    if dia == hoy + timedelta(days=1):
        return "Mañana"
    return DIAS[dia.weekday()].capitalize()


def tramo_actual(serie: list[dict], ahora_epoch: float) -> dict | None:
    actual = None
    for tramo in serie:
        if tramo["t"] <= ahora_epoch:
            actual = tramo
        else:
            break
    if actual is not None and ahora_epoch - actual["t"] > 6 * 3600:
        return None  # La serie entera quedó atrás: no inventar.
    return actual or (serie[0] if serie else None)


def _simbolo(tramo: dict) -> str:
    return tramo.get("s1") or tramo.get("s6") or ""


def dias(serie: list[dict], ahora: datetime) -> list[dict]:
    hoy = ahora.date()
    grupos: dict[date, dict] = {}
    cubierto = 0
    for tramo in serie:
        momento = _local(tramo["t"], ahora.tzinfo)
        if momento.date() < hoy:
            continue
        grupo = grupos.setdefault(momento.date(), {"temps": [], "lluvia": 0.0, "simbolo": "", "distancia": 99})
        grupo["temps"].append(tramo["temp"])
        if tramo["t"] >= cubierto:
            if tramo.get("p1") is not None:
                grupo["lluvia"] += tramo["p1"]
                cubierto = tramo["t"] + 3600
            elif tramo.get("p6") is not None:
                grupo["lluvia"] += tramo["p6"]
                cubierto = tramo["t"] + 6 * 3600
        # El símbolo del día: el de las 6 h que empiezan más cerca de mediodía.
        simbolo = tramo.get("s6") or tramo.get("s1")
        distancia = abs(momento.hour + 3 - 12) if tramo.get("s6") else abs(momento.hour - 12) + 1
        if simbolo and distancia < grupo["distancia"]:
            grupo["simbolo"], grupo["distancia"] = simbolo, distancia
    filas = []
    for dia in sorted(grupos)[:DIAS_MOSTRADOS]:
        grupo = grupos[dia]
        filas.append({"dia": dia, "max": max(grupo["temps"]), "min": min(grupo["temps"]),
                      "simbolo": grupo["simbolo"], "lluvia": grupo["lluvia"]})
    return filas


def horas(serie: list[dict], ahora_epoch: float, ahora: datetime, cada: int = 2) -> list[dict]:
    proximas = [t for t in serie if t["t"] > ahora_epoch and t.get("s1")]
    filas = []
    for tramo in proximas[cada - 1::cada][:HORAS_MOSTRADAS]:
        filas.append({"hora": _local(tramo["t"], ahora.tzinfo).strftime("%H:%M"), "temp": tramo["temp"],
                      "simbolo": tramo["s1"]})
    return filas


def _mensaje_sin_datos(estado: dict) -> str:
    if estado.get("cargando"):
        return "Buscando el clima…"
    return estado.get("error") or "Sin datos del clima todavía"


def barra(estado: dict, ajustes: dict, ahora: datetime | None = None) -> dict:
    if not ajustes.get("mostrar", True):
        return {"visible": False}
    ahora = ahora or datetime.now().astimezone()
    unidad = ajustes.get("unidad", "c")
    lugar = estado.get("lugar") or {}
    actual = tramo_actual(estado.get("serie") or [], ahora.timestamp())
    if actual is None:
        return {"visible": True, "icon": simbolos.ICONO_DESCONOCIDO, "temp": "--", "stale": True,
                "tooltip": _mensaje_sin_datos(estado)}
    simbolo = _simbolo(actual)
    viejo = ahora.timestamp() - (estado.get("obtenido") or 0) > VIEJO
    lineas = [" · ".join(p for p in (lugar.get("nombre", ""), simbolos.texto(simbolo)) if p),
              f"Actualizado {cuando(estado.get('obtenido'), ahora)}"]
    if estado.get("error") and viejo:
        lineas.append(estado["error"])
    return {"visible": True, "icon": simbolos.icono(simbolo), "temp": grados(actual["temp"], unidad),
            "stale": viejo, "tooltip": "\n".join(l for l in lineas if l)}


def panel(estado: dict, ajustes: dict, ahora: datetime | None = None) -> dict:
    ahora = ahora or datetime.now().astimezone()
    unidad = ajustes.get("unidad", "c")
    serie = estado.get("serie") or []
    lugar = estado.get("lugar") or {}
    actual = tramo_actual(serie, ahora.timestamp())
    datos = {"lugar": lugar.get("nombre", ""), "detalle": lugar.get("detalle", ""),
             "origen": lugar.get("origen", ""), "cargando": bool(estado.get("cargando")),
             "error": estado.get("error") or "", "actualizado": cuando(estado.get("obtenido"), ahora),
             "viejo": ahora.timestamp() - (estado.get("obtenido") or 0) > VIEJO,
             "unidad": "°F" if unidad == "f" else "°C",
             "fuente": "Datos: MET Norway" + (" · Lugar: © OpenStreetMap" if lugar else "")}
    if actual is None:
        return datos | {"hay_datos": False, "mensaje": _mensaje_sin_datos(estado)}
    simbolo = _simbolo(actual)
    lista = dias(serie, ahora)
    hoy = lista[0] if lista and lista[0]["dia"] == ahora.date() else None
    detalles = []
    if actual.get("hum") is not None:
        detalles.append(f"Humedad {round(actual['hum'])} %")
    if actual.get("viento") is not None:
        detalles.append(f"Viento {round(actual['viento'] * 3.6)} km/h")
    return datos | {
        "hay_datos": True, "mensaje": "",
        "actual": {"temp": grados(actual["temp"], unidad), "icon": simbolos.icono(simbolo),
                   "texto": simbolos.texto(simbolo), "detalles": " · ".join(detalles),
                   "max": grados(hoy["max"], unidad) if hoy else "", "min": grados(hoy["min"], unidad) if hoy else ""},
        "horas": [{"hora": h["hora"], "temp": grados(h["temp"], unidad), "icon": simbolos.icono(h["simbolo"])}
                  for h in horas(serie, ahora.timestamp(), ahora)],
        "dias": [{"nombre": nombre_dia(d["dia"], ahora.date()), "fecha": f"{d['dia'].day} {MESES[d['dia'].month - 1]}",
                  "max": grados(d["max"], unidad), "min": grados(d["min"], unidad),
                  "icon": simbolos.icono(d["simbolo"]), "texto": simbolos.texto(d["simbolo"]),
                  "lluvia": milimetros(d["lluvia"])}
                 for d in lista],
    }
