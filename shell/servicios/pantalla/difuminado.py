"""La pantalla, desenfocada, para ponerla de fondo detrás de una vista completa.

Se calcula una vez y en pequeño: al estirarla queda suave, y dibujarla no cuesta
nada, al revés que el blur de Hyprland, que se repite en cada fotograma.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .captura import Cuadro

_ALTO = 108  # filas de la imagen pequeña
_PASADAS = 3  # tres medias seguidas ya se parecen a un desenfoque gaussiano


def _media(imagen: np.ndarray, eje: int) -> np.ndarray:
    borde = [(0, 0)] * imagen.ndim
    borde[eje] = (2, 2)
    ancha = np.pad(imagen, borde, mode="edge")
    largo = imagen.shape[eje]
    return sum(np.take(ancha, range(i, i + largo), axis=eje) for i in range(5)) / 5


def difuminar(cuadro: Cuadro, ruta: Path) -> Path:
    """Escribe en ``ruta`` (PPM) el cuadro reducido y desenfocado."""
    paso = max(1, cuadro.alto // _ALTO)
    alto, ancho = cuadro.alto // paso, cuadro.ancho // paso
    rgb = np.frombuffer(cuadro.rgb, np.uint8).reshape(cuadro.alto, cuadro.ancho, 3)
    # La mitad de las filas y columnas basta para la media: es cuatro veces más rápido.
    salto = 2 if paso > 3 else 1
    lado = len(range(0, paso, salto))
    muestra = np.zeros((alto, ancho, 3), np.float32)
    for y in range(0, paso, salto):
        for x in range(0, paso, salto):
            muestra += rgb[y:alto * paso:paso, x:ancho * paso:paso]
    muestra /= lado * lado
    for _ in range(_PASADAS):
        muestra = _media(_media(muestra, 0), 1)
    ruta.write_bytes(b"P6\n%d %d\n255\n" % (ancho, alto) + muestra.astype(np.uint8).tobytes())
    return ruta
