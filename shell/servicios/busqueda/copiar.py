"""«Cópiame la ruta de…», «dame el archivo…», «…cópiamelo»: si lo que se pide es para el portapapeles.

Se reconoce en cualquier parte de la frase, se quita, y lo que queda es lo que hay que buscar.
"""
from __future__ import annotations

import re
from pathlib import Path

from ..portapapeles.servicio import copy_text

RUTA, ARCHIVO = "ruta", "archivo"

CORTESIA = (r"\W*(?:(?:oye|hey|ey|hola|porfa|por favor|me|puedes|podrias|quiero que|quiero|necesito que|necesito|dime|y|ahora|mejor|"
            r"solo|solamente|entonces)\b\W*)*")
_COSA = (r"(?:archivos?|ficheros?|carpetas?|directorios?|documentos?|pdfs?|fotos?|imagen|imagenes|capturas?|videos?|audios?|cancion|word|excel|"
         r"presentacion|zips?|comprimidos?)")
_RUTA = (r"(?:(?:(?:la|el|su|las|sus)\s+)(?:rutas?|path|ubicacion)(?![.\w])|\b(?:rutas?|path|ubicacion)(?=\s+(?:completa\s+|exacta\s+)?del?\b)"
         rf"|(?:la\s+)?direccion(?=\s+del?\s+(?:(?:el|la|mi|un|una)\s+)?{_COSA}\b))(?:\s+(?:completa|exacta|entera|absoluta))?")
_DAR = r"(?:dar?me|pas(?:a|ar)me|mand(?:a|ar)me|envi(?:a|ar)me|regalame|quiero|necesito)"
_DECIR = r"(?:dime|decime|saber|muestra(?:me)?|ensena(?:me)?|busca(?:me)?|encuentra(?:me)?|cual es|cual era)"
_SOLO = r"(?:(?:solo|solamente|nada mas|tambien|mejor)\s+)*"

# «copia» es también un nombre: «busca la copia del contrato», «abre copia de seguridad».
_COPIA = re.compile(r"(?:(?P<antes>\S+)\s+)?(?P<verbo>\b(?:copi(?:a|e|as|es|ar)(?P<cola>(?:me|te)?(?:l[oa]s?)?))\b(?!\.\w))")
_NOMBRE_TRAS = re.compile(r"(?:el|la|las|una|unas|mi|mis|otra|esa|esta|de|abre(?:me)?|abrir|busca(?:me)?|buscar|encuentra(?:me)?|muestra(?:me)?|"
                          r"archivos?|ficheros?|carpetas?)")
_PORTAPAPELES = re.compile(r"\b(?:en|al?)\s+(?:(?:el|mi)\s+)?(?:portapapeles|clipboard)\b(?!\.\w)")
_PONER = re.compile(rf"\b(?:{_DAR}|(?:pon(?:er)?|deja(?:r)?|mete(?:r)?|manda(?:r)?|pasa(?:r)?|guarda(?:r)?|lleva(?:r)?)(?:me)?(?:l[oa]s?)?)\b")
_DA_RUTA = re.compile(rf"\b(?:{_DAR}|{_DECIR})\s+{_SOLO}{_RUTA}|^{CORTESIA}{_RUTA}|\bque\s+(?:ruta|ubicacion)\s+tienen?\b")
_DA_ARCHIVO = re.compile(rf"\b{_DAR}\s+{_SOLO}(?=(?:el|la|los|las|mi|lo)\s+(?:{_COSA}|(?:ultim[oa]s?|mas reciente)\b.*\b(?:{_COSA}|descarg\w+|baj\w+|modific\w+|en)\b))"
                         r"|\b(?:da|pasa|manda|envia)mel[oa]s?\b")
# «La ruta no, el archivo», «el archivo, no la ruta»: lo que no quiere.
_NO_ESE = re.compile(r"\b(?:la|el)\s+(?:ruta|archivo|carpeta)\s+no\b|\bno\s+(?:quiero\s+)?(?:solo\s+)?(?:la|el)\s+(?:ruta|archivo|carpeta)\b")
_ADORNO = re.compile(r"\b(?:en si(?: mism[oa])?|como tal|tal cual|nada mas|pero|es[oa]s?|esto|porfa|por favor)\b")
# Sin decir de qué: lo último que se encontró.
_SUELTO = re.compile(rf"{CORTESIA}(?:{_RUTA}|ruta|el (?:archivo|fichero)|la carpeta)\W*")


def para_copiar(plano: str) -> tuple[str, str]:
    """(RUTA, ARCHIVO o "" si no es para copiar, la frase sin eso). ``plano``, sin tildes ni mayúsculas."""
    limpio = _ADORNO.sub(" ", _NO_ESE.sub(" ", plano))
    verbos = [m for m in _COPIA.finditer(limpio) if m["cola"] or not _NOMBRE_TRAS.fullmatch(m["antes"] or "")]
    destino = _PORTAPAPELES.search(limpio)
    suelto = _SUELTO.fullmatch(limpio)
    if verbos or suelto or destino and _PONER.search(limpio):
        modo = RUTA if re.search(rf"{_RUTA}|\bruta\W*$", limpio) else ARCHIVO
    elif _DA_RUTA.search(limpio) and not re.match(rf"{CORTESIA}abr", limpio):
        modo = RUTA
    elif _DA_ARCHIVO.search(limpio):
        modo = ARCHIVO
    else:
        return "", plano
    for verbo in reversed(verbos):
        limpio = f"{limpio[:verbo.start('verbo')]} {limpio[verbo.end():]}"
    if destino:
        limpio = _PONER.sub(" ", _PORTAPAPELES.sub(" ", limpio), count=1)
    if modo == RUTA:
        limpio = re.sub(rf"\b{_SOLO}{_RUTA}|\bruta\W*$", " ", _DA_RUTA.sub(" ", limpio))
    return modo, _DA_ARCHIVO.sub(" ", limpio)


def copiar(ruta: str, modo: str) -> bool:
    """El archivo va como lo copian los administradores de archivos: se pega en ellos, en un chat o en el navegador."""
    if modo == ARCHIVO:
        return copy_text(Path(ruta).as_uri() + "\r\n", mime="text/uri-list")
    return copy_text(ruta)
