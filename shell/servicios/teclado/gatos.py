"""Gatos de la barra: cada carpeta de ``assets/cat/keyboard/`` es un gato.

Dentro hay una carpeta por estado y dentro de ella los cuadros de su
animación, con un número como nombre que dice el orden::

    morado/
        idle/1.svg
        teclear/1.svg 2.svg
        saludar/1.png 2.png 3.png 4.png

Solo ``idle`` es obligatorio. Un estado sin carpeta, o con la carpeta vacía,
es un estado que ese gato no tiene. Valen SVG, PNG y WebP. El nombre que se
muestra sale del de la carpeta, sin el sufijo ``_svg`` que trae el zip
(``demonio_negro_svg`` -> «Demonio negro»).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
import struct

from ...identity import assets_dir

IDLE = "idle"
TECLEAR = "teclear"
SALUDAR = "saludar"
DESPEDIR = "despedir"
PENSAR = "pensar"
CARICIA = "caricia"
CAMINAR = "caminar"
BAILAR = "bailar"
ESTADOS = (IDLE, TECLEAR, SALUDAR, DESPEDIR, PENSAR, CARICIA, CAMINAR, BAILAR)

_EXTENSIONES = (".svg", ".png", ".webp")
# Parte de un cuadro de ``teclear`` que queda sobre el suelo, si no se puede medir.
_SUELO = 207 / 299


@dataclass(frozen=True)
class Gato:
    carpeta: Path
    estados: dict[str, tuple[Path, ...]] = field(default_factory=dict)
    # Los cuadros de ``teclear`` traen la pata bajada y sus marcas por debajo
    # del borde de la barra: solo esta fracción, desde arriba, queda a la vista.
    suelo: float = 1.0
    # Alto visible del cuadro más alto, respecto al ancho del gato: con él la
    # barra lo encoge si no cabe, igual en todos los estados.
    alto: float = 1.0

    def tiene(self, estado: str) -> bool:
        return bool(self.estados.get(estado))


def cats_root() -> Path:
    return assets_dir() / "cat" / "keyboard"


def cuadros(carpeta: Path, estado: str) -> tuple[Path, ...]:
    """Cuadros de un estado en orden numérico (el 10 va después del 9)."""
    try:
        numerados = {int(p.stem): p for p in (carpeta / estado).iterdir()
                     if p.stem.isdecimal() and p.suffix.lower() in _EXTENSIONES and p.is_file()}
    except OSError:
        return ()
    return tuple(numerados[numero] for numero in sorted(numerados))


def available_cats() -> tuple[str, ...]:
    try:
        return tuple(sorted(p.name for p in cats_root().iterdir() if cuadros(p, IDLE)))
    except OSError:
        return ()


def cat_dir(name: object) -> Path:
    """Carpeta del gato pedido; si no existe, la del primero que haya."""
    cats = available_cats()
    chosen = str(name or "")
    if chosen not in cats:
        chosen = cats[0] if cats else chosen
    return cats_root() / chosen


def _proporcion(cuadro: Path) -> float:
    """Alto entre ancho, o 0 si no se puede leer. Solo mira la cabecera:
    GdkPixbuf tarda unos 70 ms por SVG, demasiado para el hilo de la barra."""
    try:
        with cuadro.open("rb") as archivo:
            cabecera = archivo.read(4096)
    except OSError:
        return 0.0
    if cabecera.startswith(b"\x89PNG") and len(cabecera) >= 24:  # aunque se llame .svg
        ancho, alto = struct.unpack(">II", cabecera[16:24])
    elif etiqueta := re.search(rb"<svg\b[^>]*>", cabecera):
        medida = lambda nombre: re.search(rb"\s" + nombre + rb"\s*=\s*[\"']\s*([\d.]+)(?:px)?\s*[\"']", etiqueta[0])
        caja = re.search(rb"\sviewBox\s*=\s*[\"']([^\"']+)[\"']", etiqueta[0])
        try:
            if (w := medida(b"width")) and (h := medida(b"height")):
                ancho, alto = float(w[1]), float(h[1])
            else:
                ancho, alto = map(float, caja[1].replace(b",", b" ").split()[2:4])
        except (TypeError, ValueError):
            return 0.0
    else:
        from gi.repository import GdkPixbuf

        _formato, ancho, alto = GdkPixbuf.Pixbuf.get_file_info(str(cuadro))
    return alto / ancho if ancho > 0 and alto > 0 else 0.0


def cargar_gato(carpeta: Path) -> Gato:
    estados = {estado: lista for estado in ESTADOS if (lista := cuadros(carpeta, estado))}
    reposo = _proporcion(estados[IDLE][0]) if IDLE in estados else 0.0
    suelo = 1.0
    if TECLEAR in estados:
        tecleo = _proporcion(estados[TECLEAR][0])
        # El cuerpo queda a la misma altura que en reposo.
        suelo = max(0.05, min(1.0, reposo / tecleo)) if reposo and tecleo else _SUELO
    altos = [min(1.0, _proporcion(cuadro)) * (suelo if estado == TECLEAR else 1.0)
             for estado, lista in estados.items() for cuadro in lista]
    return Gato(carpeta, estados, suelo, max((alto for alto in altos if alto), default=1.0))


def cat_label(name: str) -> str:
    words = name.replace("-", " ").replace("_", " ").split()
    if len(words) > 1 and words[-1].lower() == "svg":
        words.pop()
    return " ".join(words).capitalize()


def cat_choices() -> tuple[tuple[str, str], ...]:
    return tuple((name, cat_label(name)) for name in available_cats())


def idle_uri(name: str) -> str:
    """Primer cuadro de reposo de un gato existente (vista previa en Configuración)."""
    if name not in available_cats():
        return ""
    return cuadros(cats_root() / name, IDLE)[0].as_uri()
