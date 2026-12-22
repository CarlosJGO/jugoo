"""Clima: MET Norway, Nominatim y el servicio con caché, con HTTP simulado.

Corre con pytest o sola: ``PYTHONPATH=. python3 shell/tests/test_clima.py``.
Nunca sale a la red: todas las respuestas son de mentira y las coordenadas
de ejemplo (Bogotá, Oslo).
"""

from __future__ import annotations

import json
import tempfile
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from shell.eventbus import EventBus
from shell.servicios.clima import geocodificacion, met, presentacion, simbolos
from shell.servicios.clima.geoclue import ErrorUbicacion
from shell.servicios.clima.http import ErrorRed, Respuesta
from shell.servicios.clima.servicio import EVENTO, INTERVALO, ServicioClima, leer_ciudad

BOGOTA = ZoneInfo("America/Bogota")
# 22 dic 2026, 10:30 en Bogotá = 15:30 UTC.
AHORA = datetime(2026, 12, 22, 10, 30, tzinfo=BOGOTA)
INICIO = datetime(2026, 12, 22, 15, 0, tzinfo=timezone.utc)
geocodificacion._INTERVALO = 0  # Nominatim: 1 s entre consultas, aquí no hace falta.


def respuesta_met(inicio=INICIO, horas=48, cada6=4, temp0=14.0):
    """Como Locationforecast compact: horario primero y luego cada 6 h."""
    tramos = []
    for h in range(horas):
        momento = inicio + timedelta(hours=h)
        tramos.append({"time": momento.strftime("%Y-%m-%dT%H:%M:%SZ"), "data": {
            "instant": {"details": {"air_temperature": temp0 + (h % 24) / 2, "relative_humidity": 80.0,
                                    "wind_speed": 2.5}},
            "next_1_hours": {"summary": {"symbol_code": "partlycloudy_day" if h % 24 < 10 else "rain"},
                             "details": {"precipitation_amount": 0.5}},
            "next_6_hours": {"summary": {"symbol_code": "lightrainshowers_day"}, "details": {"precipitation_amount": 2.0}},
        }})
    ultimo = inicio + timedelta(hours=horas)
    for i in range(cada6):
        momento = ultimo + timedelta(hours=6 * i)
        tramos.append({"time": momento.strftime("%Y-%m-%dT%H:%M:%SZ"), "data": {
            "instant": {"details": {"air_temperature": 10.0 + i}},
            "next_6_hours": {"summary": {"symbol_code": "cloudy"}, "details": {"precipitation_amount": 1.0}},
        }})
    return {"type": "Feature", "properties": {"timeseries": tramos}}


class HttpFalso:
    def __init__(self, *respuestas):
        self.respuestas = list(respuestas)
        self.pedidos: list[tuple[str, dict]] = []

    def __call__(self, url, cabeceras):
        self.pedidos.append((url, dict(cabeceras)))
        siguiente = self.respuestas.pop(0)
        if isinstance(siguiente, Exception):
            raise siguiente
        return siguiente


def ok(datos, **cabeceras):
    return Respuesta(200, json.dumps(datos).encode(), cabeceras)


# ------------------------------------------------------------ símbolos

def test_simbolos_de_met_a_icono_y_texto():
    assert simbolos.icono("clearsky_night") == "weather-clear-night-symbolic"
    assert simbolos.icono("partlycloudy_day") == "weather-few-clouds-symbolic"
    assert simbolos.icono("heavyrainandthunder") == "weather-storm-symbolic"
    assert simbolos.icono("lightsleetshowers_day") == "weather-snow-symbolic"
    assert simbolos.icono("rainshowers_night") == "weather-showers-scattered-symbolic"
    assert simbolos.icono("") == simbolos.ICONO_DESCONOCIDO
    assert simbolos.texto("lightrainshowers_day") == "Chubascos débiles"
    assert simbolos.texto("heavyrain") == "Lluvia fuerte"
    assert simbolos.texto("snowshowers_day") == "Chubascos de nieve"
    assert simbolos.texto("fair_day") == "Mayormente despejado"


# ------------------------------------------------------------ MET Norway

def test_met_pide_con_dos_decimales_y_lee_la_serie():
    http = HttpFalso(ok(respuesta_met(), **{"Last-Modified": "Tue, 22 Dec 2026 15:00:00 GMT",
                                            "Expires": "Tue, 22 Dec 2026 15:45:00 GMT"}))
    resultado = met.pedir(4.711234, -74.072199, http=http)
    url, cabeceras = http.pedidos[0]
    assert url.endswith("compact?lat=4.71&lon=-74.07")
    assert "If-Modified-Since" not in cabeceras
    assert resultado.ultima_modificacion == "Tue, 22 Dec 2026 15:00:00 GMT"
    assert resultado.expira == datetime(2026, 12, 22, 15, 45, tzinfo=timezone.utc).timestamp()
    assert len(resultado.serie) == 52
    primero = resultado.serie[0]
    assert primero["t"] == int(INICIO.timestamp()) and primero["temp"] == 14.0
    assert primero["s1"] == "partlycloudy_day" and primero["p6"] == 2.0 and primero["hum"] == 80.0


def test_met_304_conserva_la_serie_y_respeta_if_modified_since():
    http = HttpFalso(Respuesta(304, b"", {"Expires": "Tue, 22 Dec 2026 16:30:00 GMT"}))
    resultado = met.pedir(59.91, 10.75, ultima_modificacion="Tue, 22 Dec 2026 15:00:00 GMT", http=http)
    assert http.pedidos[0][1]["If-Modified-Since"] == "Tue, 22 Dec 2026 15:00:00 GMT"
    assert resultado.serie is None and resultado.ultima_modificacion.startswith("Tue")


def test_met_errores_claros():
    for estado, texto in ((429, "esperar"), (403, "rechazó"), (500, "500")):
        try:
            met.pedir(1, 2, http=HttpFalso(Respuesta(estado)))
        except met.ErrorProveedor as error:
            assert texto in str(error)
        else:
            raise AssertionError(f"{estado} debía fallar")
    for cuerpo in (b"<html>", json.dumps({"properties": {"timeseries": []}}).encode()):
        try:
            met.pedir(1, 2, http=HttpFalso(Respuesta(200, cuerpo)))
        except met.ErrorProveedor:
            pass
        else:
            raise AssertionError("debía fallar")


# ------------------------------------------------------------ Nominatim

def test_buscar_ciudades_sin_repetir_y_con_detalle():
    datos = [
        {"lat": "4.6533816", "lon": "-74.0836333", "name": "Bogotá", "display_name": "Bogotá, Colombia",
         "address": {"city": "Bogotá", "state": "Bogotá, Distrito Capital", "country": "Colombia"}},
        {"lat": "4.65", "lon": "-74.08", "name": "Bogotá", "address": {"state": "Bogotá, Distrito Capital",
                                                                        "country": "Colombia"}},
        {"lat": "40.85", "lon": "-73.97", "name": "Bogota", "address": {"state": "New Jersey", "country": "Estados Unidos"}},
        {"lat": "x", "lon": "1", "name": "Rota"},
    ]
    http = HttpFalso(ok(datos))
    lugares = geocodificacion.buscar("  bogota  ", http=http)
    url = http.pedidos[0][0]
    assert "q=bogota" in url and "featureType=settlement" in url and "accept-language=es" in url
    assert lugares == [
        {"nombre": "Bogotá", "detalle": "Bogotá, Distrito Capital, Colombia", "lat": 4.65, "lon": -74.08},
        {"nombre": "Bogota", "detalle": "New Jersey, Estados Unidos", "lat": 40.85, "lon": -73.97},
    ]
    assert geocodificacion.buscar("b", http=HttpFalso()) == []


def test_nombre_de_unas_coordenadas_va_redondeado():
    http = HttpFalso(ok({"lat": "59.91", "lon": "10.75", "name": "Oslo", "address": {"country": "Noruega"}}))
    assert geocodificacion.nombre_de(59.913868, 10.752245, http=http)["nombre"] == "Oslo"
    assert "lat=59.91&lon=10.75" in http.pedidos[0][0]


# ------------------------------------------------------------ presentación

def serie():
    return met.interpretar(respuesta_met())


def test_barra_muestra_la_hora_actual_y_el_lugar():
    estado = {"lugar": {"nombre": "Bogotá"}, "serie": serie(), "obtenido": AHORA.timestamp() - 600}
    datos = presentacion.barra(estado, {"mostrar": True, "unidad": "c"}, AHORA)
    assert datos == {"visible": True, "icon": "weather-few-clouds-symbolic", "temp": "14°", "stale": False,
                     "tooltip": "Bogotá · Parcialmente nublado\nActualizado hoy 10:20"}
    assert presentacion.barra(estado, {"mostrar": True, "unidad": "f"}, AHORA)["temp"] == "57°"
    assert presentacion.barra(estado, {"mostrar": False}, AHORA) == {"visible": False}


def test_barra_con_dato_viejo_avisa_y_sin_dato_no_inventa():
    viejo = {"lugar": {"nombre": "Bogotá"}, "serie": serie(), "obtenido": AHORA.timestamp() - 5 * 3600,
             "error": "Sin conexión: se muestra el último dato"}
    datos = presentacion.barra(viejo, {"mostrar": True}, AHORA + timedelta(hours=3))
    assert datos["stale"] and "Actualizado hoy 05:30" in datos["tooltip"] and "Sin conexión" in datos["tooltip"]
    assert datos["temp"] == "16°"  # 3 h después: otra hora (15,5 °C) de la misma serie
    vencido = presentacion.barra(viejo, {"mostrar": True}, AHORA + timedelta(days=20))
    assert vencido["temp"] == "--" and "Sin conexión" in vencido["tooltip"]


def test_panel_hoy_proximas_horas_y_dias():
    estado = {"lugar": {"nombre": "Bogotá", "detalle": "Colombia", "origen": "ciudad"}, "serie": serie(),
              "obtenido": AHORA.timestamp()}
    datos = presentacion.panel(estado, {"unidad": "c"}, AHORA)
    assert datos["hay_datos"] and datos["lugar"] == "Bogotá" and datos["actualizado"] == "hoy 10:30"
    assert datos["actual"]["temp"] == "14°" and datos["actual"]["detalles"] == "Humedad 80 % · Viento 9 km/h"
    assert [h["hora"] for h in datos["horas"]] == ["12:00", "14:00", "16:00", "18:00", "20:00", "22:00"]
    nombres = [d["nombre"] for d in datos["dias"]]
    assert nombres[:3] == ["Hoy", "Mañana", "Jueves"]
    assert datos["dias"][0]["max"] == datos["actual"]["max"]
    assert "MET Norway" in datos["fuente"] and "OpenStreetMap" in datos["fuente"]


def test_milimetros_legibles():
    assert presentacion.milimetros(0.04) == ""
    assert presentacion.milimetros(0.5) == "0,5 mm"
    assert presentacion.milimetros(2.5) == "3 mm"


def test_dias_no_cuentan_dos_veces_la_lluvia():
    filas = presentacion.dias(serie(), AHORA)
    hoy = filas[0]
    # Hoy: de 10:00 a 23:00 en Bogotá son 14 tramos de 1 h con 0,5 mm.
    assert abs(hoy["lluvia"] - 7.0) < 1e-6


# ------------------------------------------------------------ servicio

class Ajustes(dict):
    def __call__(self, clave):
        return self.get(clave)


class Reloj:
    def __init__(self, momento: datetime):
        self.ahora = momento.timestamp()

    def __call__(self):
        return self.ahora


def servicio(http, ajustes=None, ubicar=None, ruta=None, reloj=None):
    bus = EventBus()
    avisos = []
    bus.subscribe(EVENTO, lambda _payload=None: avisos.append(1))
    ajustes = ajustes if ajustes is not None else Ajustes({
        "clima.mostrar": True, "clima.unidad": "c", "clima.automatica": False,
        "clima.ciudad_json": json.dumps({"nombre": "Bogotá", "detalle": "Colombia", "lat": 4.6533, "lon": -74.0836})})
    ruta = ruta or Path(tempfile.mkdtemp()) / "clima.json"
    clima = ServicioClima(bus, ajustes, http=http, ruta=ruta, reloj=reloj or Reloj(AHORA),
                          ubicar=ubicar or (lambda: (_ for _ in ()).throw(ErrorUbicacion("sin GeoClue"))),
                          lanzar=lambda trabajo: trabajo(), programar=lambda s, f: 0)
    return clima, bus, avisos, ruta


def test_servicio_pide_guarda_cache_y_no_repite_antes_de_30_min():
    reloj = Reloj(AHORA)
    http = HttpFalso(ok(respuesta_met(), **{"Last-Modified": "Tue, 22 Dec 2026 15:00:00 GMT"}))
    clima, bus, avisos, ruta = servicio(http, reloj=reloj)
    clima.start()
    assert len(http.pedidos) == 1 and "lat=4.65&lon=-74.08" in http.pedidos[0][0]
    guardado = json.loads(ruta.read_text())
    assert guardado["version"] == 1 and guardado["lugar"]["nombre"] == "Bogotá" and len(guardado["serie"]) == 52
    assert "error" not in guardado and avisos
    reloj.ahora += INTERVALO - 60
    clima.revisar()
    assert len(http.pedidos) == 1  # todavía no toca
    http.respuestas.append(Respuesta(304, b""))
    reloj.ahora += 120
    clima.revisar()
    assert len(http.pedidos) == 2
    assert http.pedidos[1][1]["If-Modified-Since"] == "Tue, 22 Dec 2026 15:00:00 GMT"
    assert clima.estado()["serie"] and clima.estado()["obtenido"] == reloj.ahora
    clima.close()


def test_servicio_respeta_expires_mas_largo():
    reloj = Reloj(AHORA)
    # Como un servidor HTTP: en inglés aunque el sistema esté en español.
    expira = format_datetime((AHORA + timedelta(hours=2)).astimezone(timezone.utc), usegmt=True)
    http = HttpFalso(ok(respuesta_met(), Expires=expira))
    clima, *_ = servicio(http, reloj=reloj)
    clima.start()
    reloj.ahora += INTERVALO + 60
    clima.revisar()
    assert len(http.pedidos) == 1
    http.respuestas.append(ok(respuesta_met()))
    reloj.ahora += 2 * 3600
    clima.revisar()
    assert len(http.pedidos) == 2


def test_sin_red_arranca_con_la_cache_y_reintenta_al_volver_la_red():
    reloj = Reloj(AHORA)
    clima, _, _, ruta = servicio(HttpFalso(ok(respuesta_met())), reloj=reloj)
    clima.start()
    # Otro arranque, 2 h después, sin red.
    reloj.ahora += 2 * 3600
    http = HttpFalso(ErrorRed("sin red"))
    clima2, bus, _, _ = servicio(http, ruta=ruta, reloj=reloj)
    clima2.start()
    barra = clima2.payload_barra()
    assert barra["temp"] != "--" and "Actualizado hoy 10:30" in barra["tooltip"]
    assert clima2.estado()["error"].startswith("Sin conexión")
    # La red vuelve antes del minuto: no insiste.
    http.respuestas.append(ok(respuesta_met()))
    bus.emit("network_changed")
    assert len(http.pedidos) == 1
    reloj.ahora += 61
    bus.emit("network_changed")
    assert len(http.pedidos) == 2 and clima2.estado()["error"] == ""


def test_cambiar_de_ciudad_pide_al_momento_sin_if_modified_since():
    reloj = Reloj(AHORA)
    http = HttpFalso(ok(respuesta_met(), **{"Last-Modified": "x"}), ok(respuesta_met()))
    clima, bus, _, _ = servicio(http, reloj=reloj)
    clima.start()
    clima._ajuste["clima.ciudad_json"] = json.dumps({"nombre": "Oslo", "lat": 59.9139, "lon": 10.7522})
    bus.emit("settings_changed", {"key": "clima.ciudad_json"})
    assert len(http.pedidos) == 2 and "lat=59.91&lon=10.75" in http.pedidos[1][0]
    assert "If-Modified-Since" not in http.pedidos[1][1]
    assert clima.payload_panel()["lugar"] == "Oslo"


def test_automatica_usa_geoclue_y_nombra_el_lugar_una_vez():
    reloj = Reloj(AHORA)
    pedidos = []
    ajustes = Ajustes({"clima.mostrar": True, "clima.automatica": True, "clima.ciudad_json": ""})
    http = HttpFalso(ok({"lat": "4.6", "lon": "-74.1", "name": "Bogotá", "address": {"country": "Colombia"}}),
                     ok(respuesta_met()), ok(respuesta_met()))

    def ubicar():
        pedidos.append(1)
        return 4.6097, -74.0817

    clima, *_ = servicio(http, ajustes=ajustes, ubicar=ubicar, reloj=reloj)
    clima.start()
    assert pedidos == [1] and "reverse" in http.pedidos[0][0] and "lat=4.61&lon=-74.08" in http.pedidos[0][0]
    assert "lat=4.61&lon=-74.08" in http.pedidos[1][0]
    assert clima.payload_panel()["lugar"] == "Bogotá" and clima.payload_panel()["origen"] == "auto"
    reloj.ahora += INTERVALO + 1
    clima.revisar()
    assert pedidos == [1] and len(http.pedidos) == 3  # ubicación aún vale: solo el pronóstico


def test_geoclue_sin_permiso_explica_que_hacer_y_no_insiste_cada_minuto():
    reloj = Reloj(AHORA)
    ajustes = Ajustes({"clima.mostrar": True, "clima.automatica": True, "clima.ciudad_json": ""})
    http = HttpFalso()
    clima, *_ = servicio(http, ajustes=ajustes, reloj=reloj)
    clima.start()
    assert "Configuración" in clima.estado()["error"]
    reloj.ahora += 120
    clima.revisar()
    assert http.pedidos == [] and "Configuración" in clima.payload_barra()["tooltip"]


def test_sin_ubicacion_ni_automatica_pide_elegir_ciudad():
    ajustes = Ajustes({"clima.mostrar": True, "clima.automatica": False, "clima.ciudad_json": ""})
    http = HttpFalso()
    clima, *_ = servicio(http, ajustes=ajustes)
    clima.start()
    assert http.pedidos == []
    assert "Elige tu ciudad" in clima.payload_panel()["mensaje"]


def test_oculto_no_consulta_nada():
    ajustes = Ajustes({"clima.mostrar": False, "clima.ciudad_json": json.dumps({"lat": 1, "lon": 2})})
    http = HttpFalso()
    clima, *_ = servicio(http, ajustes=ajustes)
    clima.start()
    assert http.pedidos == [] and clima.payload_barra() == {"visible": False}


def test_cache_rota_se_ignora():
    ruta = Path(tempfile.mkdtemp()) / "clima.json"
    ruta.write_text("{no es json")
    clima, *_ = servicio(HttpFalso(ok(respuesta_met())), ruta=ruta)
    clima.start()
    assert json.loads(ruta.read_text())["version"] == 1


def test_leer_ciudad_valida_lo_guardado():
    assert leer_ciudad("") is None and leer_ciudad("[]") is None and leer_ciudad('{"lat": "x"}') is None
    assert leer_ciudad('{"lat": 4.65338, "lon": -74.0836}') == {
        "nombre": "Ciudad elegida", "detalle": "", "lat": 4.65, "lon": -74.08}


if __name__ == "__main__":
    import sys
    pruebas = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    fallos = 0
    for nombre, prueba in pruebas:
        try:
            prueba()
            print(f"ok   {nombre}")
        except Exception as error:  # noqa: BLE001
            fallos += 1
            print(f"FALLA {nombre}: {error!r}")
            import traceback
            traceback.print_exc()
    print(f"{len(pruebas) - fallos}/{len(pruebas)} bien")
    sys.exit(1 if fallos else 0)
