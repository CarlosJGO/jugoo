"""Cursores del ratón: cada carpeta de ``assets/cursors/`` es un cursor.

Las genera ``libreto/cursorlib.py`` (guía en ``libreto/CURSORES.md``): traen el
paquete hyprcursor, el mismo en XCursor para las apps que pintan su propio
cursor, y las muestras de Configuración → Cursores.

``base`` es el cursor que Hyprland tendría sin Jugoo. Un cursor de Jugoo se
enlaza en ``~/.local/share/icons`` solo mientras está elegido: sin variables de
entorno, Hyprland carga al arrancar el primer paquete hyprcursor que encuentra.
Así el elegido sale desde el primer momento y ``base`` sigue siendo ``base``.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import struct
import subprocess
import threading
from pathlib import Path

from ...hypr_socket import hypr_query
from ...identity import assets_dir
from ...runtime_paths import cursor_backup_path

BASE = "base"
TAMANO = 24
PREFIJO = "jugoo-"
# Muestras de la página, con el nombre X11 que usan los temas antiguos.
VISTAS = (("default", "left_ptr"), ("pointer", "hand2"), ("text", "xterm"), ("wait", "watch"))
_GSETTINGS = "org.gnome.desktop.interface"


def cursors_root() -> Path:
    return assets_dir() / "cursors"


def available_cursors() -> tuple[str, ...]:
    try:
        return tuple(sorted(p.name for p in cursors_root().iterdir() if (p / "manifest.hl").is_file()))
    except OSError:
        return ()


def cursor_choices() -> tuple[tuple[str, str], ...]:
    return ((BASE, "Hyprland"), *((n, n.replace("_", " ").capitalize()) for n in available_cursors()))


def _iconos_usuario() -> Path:
    return Path.home() / ".local" / "share" / "icons"


def _carpetas_iconos() -> tuple[Path, ...]:
    """Donde buscan los temas Hyprland y libXcursor, en su orden."""
    datos = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    return (_iconos_usuario(), Path.home() / ".icons", *(Path(d) / "icons" for d in datos.split(":") if d))


def _hyprcursor_ajeno() -> str:
    """El primer paquete hyprcursor instalado que no es de Jugoo: el que Hyprland elegiría."""
    for carpeta in _carpetas_iconos():
        try:
            for tema in carpeta.iterdir():
                if not tema.name.startswith(PREFIJO) and any((tema / f"manifest.{e}").is_file() for e in ("hl", "toml")):
                    return tema.name
        except OSError:
            continue
    return ""


def tema_base() -> str:
    return (os.environ.get("HYPRCURSOR_THEME") or _hyprcursor_ajeno()
            or os.environ.get("XCURSOR_THEME") or "default")


# ---- aplicar
class Cursores:
    """Pone el cursor en segundo plano; si llegan varios cambios seguidos, vale el último."""

    def __init__(self) -> None:
        self._pedido: tuple[str, int] | None = None
        self._hecho: tuple[str, int] | None = None
        self._cerrojo = threading.Lock()
        self._trabajando = False

    def poner(self, nombre: object, tamano: object) -> None:
        if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            return
        nombre = str(nombre or BASE)
        if nombre not in available_cursors():
            nombre = BASE
        pedido = (nombre, int(tamano or TAMANO))
        with self._cerrojo:
            if self._pedido is None and pedido == (BASE, TAMANO) and not _hay_restos():
                self._pedido = self._hecho = pedido  # al arrancar: nadie lo ha tocado
                return
            self._pedido = pedido
            if self._trabajando or pedido == self._hecho:
                return
            self._trabajando = True
        threading.Thread(target=self._trabajar, name="jugoo-cursor", daemon=True).start()

    def _trabajar(self) -> None:
        while True:
            with self._cerrojo:
                pedido = self._pedido
                if pedido is None or pedido == self._hecho:
                    self._trabajando = False
                    return
                self._hecho = pedido
            try:
                aplicar(*pedido)
            except Exception as error:  # el hilo no puede morir con _trabajando puesto
                print(f"Jugoo: no se pudo cambiar el cursor a {pedido[0]}: {error}", flush=True)


def _enlaces() -> list[Path]:
    try:
        return [p for p in _iconos_usuario().iterdir() if p.name.startswith(PREFIJO) and p.is_symlink()]
    except OSError:
        return []


def _hay_restos() -> bool:
    return bool(_enlaces()) or cursor_backup_path().is_file()


def aplicar(nombre: str, tamano: int) -> None:
    propio = nombre != BASE
    tema = PREFIJO + nombre if propio else tema_base()
    if propio:
        _enlazar(cursors_root() / nombre, _iconos_usuario() / tema)
    for enlace in _enlaces():
        if enlace.name != tema:
            enlace.unlink(missing_ok=True)
    respuesta = hypr_query(f"setcursor {tema} {tamano}", 5).strip()
    if respuesta != "ok":
        print(f"Jugoo: Hyprland no aceptó el cursor {tema}: {respuesta}", flush=True)
    _avisar_apps(tema, tamano, propio)


def _enlazar(origen: Path, enlace: Path) -> None:
    if enlace.is_symlink():
        if enlace.readlink() == origen:
            return
        enlace.unlink()
    enlace.parent.mkdir(parents=True, exist_ok=True)
    enlace.symlink_to(origen)


def _avisar_apps(tema: str, tamano: int, propio: bool) -> None:
    """Para las apps que no usan el cursor de Hyprland: GTK mira gsettings y las de X11, xrdb.

    Lo que hubiera antes se guarda al salir de ``base`` y se devuelve al volver.
    """
    guardado = cursor_backup_path()
    antes = _temas_apps()
    if propio:
        gtk = x11 = tema
        if not guardado.is_file():
            guardado.parent.mkdir(parents=True, exist_ok=True)
            guardado.write_text(json.dumps(antes), encoding="utf-8")
    else:
        try:
            antes = dict(json.loads(guardado.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            pass
        gtk, x11 = antes.get("gtk") or tema, antes.get("x11") or tema
    if shutil.which("gsettings"):
        _salida("gsettings", "set", _GSETTINGS, "cursor-theme", gtk)
        _salida("gsettings", "set", _GSETTINGS, "cursor-size", str(tamano))
    if shutil.which("xrdb") and os.environ.get("DISPLAY"):
        _salida("xrdb", "-nocpp", "-merge", entrada=f"Xcursor.theme: {x11}\nXcursor.size: {tamano}\n")
    if not propio:
        guardado.unlink(missing_ok=True)


def _temas_apps() -> dict[str, str]:
    """El tema que tienen puesto GTK y X11, vacío si ninguno (o si es uno de Jugoo)."""
    temas = {"gtk": "", "x11": ""}
    if shutil.which("gsettings"):
        temas["gtk"] = _salida("gsettings", "get", _GSETTINGS, "cursor-theme").strip().strip("'")
    if shutil.which("xrdb") and os.environ.get("DISPLAY"):
        hallado = re.search(r"^Xcursor\.theme:\s*(\S+)", _salida("xrdb", "-query"), re.MULTILINE)
        temas["x11"] = hallado[1] if hallado else ""
    return {app: "" if tema.startswith(PREFIJO) else tema for app, tema in temas.items()}


def _salida(*orden: str, entrada: str | None = None) -> str:
    try:
        return subprocess.run(orden, input=entrada, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"Jugoo: {orden[0]} falló: {error}", flush=True)
        return ""


# ---- muestras
def vistas(nombre: str) -> list[str]:
    """Imágenes de muestra: las del cursor o, para ``base``, las del tema del sistema."""
    if nombre != BASE:
        carpeta = cursors_root() / nombre / "vista"
        return [p.as_uri() for forma, _ in VISTAS if (p := carpeta / f"{forma}.png").is_file()]
    if os.environ.get("HYPRCURSOR_THEME") or _hyprcursor_ajeno():
        return []  # otro paquete hyprcursor: no sabemos leerlo y el del sistema no sería el mismo
    carpetas = _carpetas_xcursor(os.environ.get("XCURSOR_THEME") or "default")
    imagenes = []
    for nombres in VISTAS:
        archivo = next((c / n for c in carpetas for n in nombres if (c / n).is_file()), None)
        if archivo is not None and (png := _xcursor_a_png(archivo)):
            imagenes.append("data:image/png;base64," + base64.b64encode(png).decode())
    return imagenes


def _carpetas_xcursor(tema: str) -> list[Path]:
    """Las carpetas ``cursors`` de un tema y de los que hereda."""
    salida: list[Path] = []
    pendientes, vistos = [tema], set()
    while pendientes:
        actual = pendientes.pop(0)
        if actual in vistos:
            continue
        vistos.add(actual)
        for base in _carpetas_iconos():
            if (base / actual / "cursors").is_dir():
                salida.append(base / actual / "cursors")
            try:
                texto = (base / actual / "index.theme").read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for linea in re.findall(r"^\s*Inherits\s*=(.*)$", texto, re.MULTILINE):
                pendientes += [t.strip() for t in re.split("[,;]", linea) if t.strip()]
    return salida


def _xcursor_a_png(archivo: Path, tamano: int = 48) -> bytes:
    """Primer cuadro del tamaño más parecido (formato de Xcursor(3)). Sin numpy: esto corre en Qt."""
    import cairo

    try:
        datos = archivo.read_bytes()
        cabecera, _version, cuantos = struct.unpack_from("<III", datos, 4)
        indice = [struct.unpack_from("<III", datos, cabecera + 12 * k) for k in range(cuantos)]
        _tipo, _nominal, pos = min((i for i in indice if i[0] == 0xFFFD0002), key=lambda i: abs(i[1] - tamano))
        ancho, alto = struct.unpack_from("<II", datos, pos + 16)
        pixeles = bytearray(datos[pos + 36:pos + 36 + ancho * alto * 4])
        salida = io.BytesIO()
        cairo.ImageSurface.create_for_data(pixeles, cairo.FORMAT_ARGB32, ancho, alto).write_to_png(salida)
        return salida.getvalue()
    except (OSError, ValueError, struct.error, cairo.Error, TypeError):
        return b""
