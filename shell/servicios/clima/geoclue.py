"""Ubicación aproximada con GeoClue 2, a nivel de ciudad.

Hyprland no trae agente de GeoClue: hay que autorizar a Jugoo como
componente del sistema en /etc/geoclue/conf.d/90-jugoo.conf (ver README). Se llama
desde un hilo y espera como mucho ``espera`` segundos.
"""

from __future__ import annotations

import time

from ...identity import APPLICATION_ID

_SERVICIO = "org.freedesktop.GeoClue2"
_GESTOR = "/org/freedesktop/GeoClue2/Manager"
_PROPIEDADES = "org.freedesktop.DBus.Properties"
NIVEL_CIUDAD = 4  # GCLUE_ACCURACY_LEVEL_CITY


class ErrorUbicacion(Exception):
    pass


def ubicar(espera: float = 30.0, *, dormir=time.sleep) -> tuple[float, float]:
    try:
        from gi.repository import Gio, GLib
    except (ImportError, ValueError) as error:
        raise ErrorUbicacion("Falta PyGObject para hablar con GeoClue") from error

    def llamar(bus, ruta, interfaz, metodo, parametros=None, tipo=None):
        return bus.call_sync(_SERVICIO, ruta, interfaz, metodo, parametros,
                             GLib.VariantType(tipo) if tipo else None, Gio.DBusCallFlags.NONE, 5000, None)

    def leer(bus, ruta, interfaz, nombre):
        return llamar(bus, ruta, _PROPIEDADES, "Get", GLib.Variant("(ss)", (interfaz, nombre)), "(v)").unpack()[0]

    cliente = None
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        cliente = llamar(bus, _GESTOR, _SERVICIO + ".Manager", "GetClient", None, "(o)").unpack()[0]
        interfaz = _SERVICIO + ".Client"
        for nombre, valor in (("DesktopId", GLib.Variant("s", APPLICATION_ID)),
                              ("RequestedAccuracyLevel", GLib.Variant("u", NIVEL_CIUDAD))):
            llamar(bus, cliente, _PROPIEDADES, "Set", GLib.Variant("(ssv)", (interfaz, nombre, valor)))
        llamar(bus, cliente, interfaz, "Start")
        limite = time.monotonic() + espera
        while time.monotonic() < limite:
            ruta = leer(bus, cliente, interfaz, "Location")
            if ruta and ruta != "/":
                lugar = _SERVICIO + ".Location"
                return float(leer(bus, ruta, lugar, "Latitude")), float(leer(bus, ruta, lugar, "Longitude"))
            dormir(0.5)
        raise ErrorUbicacion("GeoClue no encontró la ubicación a tiempo")
    except GLib.Error as error:
        mensaje = error.message or ""
        if "not allowed" in mensaje.lower() or "denied" in mensaje.lower() or "disabled" in mensaje.lower():
            raise ErrorUbicacion("GeoClue no deja a Jugoo ver la ubicación") from error
        raise ErrorUbicacion("GeoClue no está disponible") from error
    finally:
        if cliente:
            try:
                llamar(bus, cliente, _SERVICIO + ".Client", "Stop")
            except GLib.Error:
                pass
