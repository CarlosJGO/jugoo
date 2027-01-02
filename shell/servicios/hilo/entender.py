"""Lo que hace falta para seguir el hilo: dos órdenes en una frase, «¿y el viernes?» y las erratas."""
from __future__ import annotations

import re
from typing import Iterator, Sequence

from ..recordatorios.entender import _DIA, llano

_OYE = r"\W*(?:(?:oye|hey|ey|porfa|por favor)\W+)?"
# «busca el contrato y cópiame la ruta» es una sola: la ruta es la del contrato.
_COPIA = r"(?:copia(?:me)?|dame(?=\s+(?:la ruta|el archivo|l[oa] ultim)))(?!\s+(?:(?:solo|el|la|su)\s+)*(?:ruta|ubicacion|archivo)?(?:\s+(?:completa|en si|al portapapeles))*\W*$)"
_ORDEN = (rf"(?:{_COPIA}|abre(?:me)?|busca(?:me)?|encuentra(?:me)?|muestra(?:me)?|recuerda(?:me)?|avisa(?:me)?|despiertame|hablame|anota(?:me)?|apunta(?:me)?|"
          r"agrega(?:me)?|tarea|calcula(?:me)?|cuentame|dime|olvida|ponme|pon|(?:que|cuanto|cuando|cual|donde|como) (?:es|son|tengo|hay|hora|dia|falta|faltan|esta|suena|clima|voy))\b")
_EMPIEZA = re.compile(_OYE + _ORDEN)
# Lo que se apunta puede llevar dentro algo que parece otra orden: ahí tiene que decirlo más claro.
_APUNTA = re.compile(_OYE + r"(?:anota|apunta|agrega|tarea)")
_ANOTA = re.compile(_OYE + r"(?:anota|apunta|agrega|tarea|recuerda|avisa|despierta|habla)")
_UNION = re.compile(rf"(?:\s*[,;.]\s*|\s+)(?P<une>y (?:luego|despues|tambien|ademas|de paso)|ademas|tambien|luego|despues|y|e)?,?\s+(?={_ORDEN})|\s*;\s*(?={_ORDEN})")
_Y = re.compile(r"\W*(?:y|e)\s+(?:si\s+|que tal\s+|que hay de\s+|entonces\s+)?(?=\S)")
_NEXO = re.compile(r"(?:(?:la|el|las|los|lo) )?(?P<nexo>del?|en|para|a|con|desde)\b")
_IGUAL = {"del": "de"}

# Las palabras con las que se le piden cosas. Nada que borre: eso se escribe bien o no se hace.
_SABIDAS = {llano(p): p for p in (
    "recuérdame recuerda avísame despiértame háblame ábreme abre búscame busca encuentra encuéntrame muéstrame muestra foto anota apunta tarea tareas recordatorios "
    "recordatorio cuánto cuántos cuántas cuándo dónde falta faltan calcula cuéntame chiste silencio ayuda mañana pasado minutos horas semana agenda "
    "lunes martes miércoles jueves viernes sábado domingo carpeta archivo descargas documentos imágenes música vídeos escritorio cumpleaños llover clima "
    "navidad resumen cópiame cópialo portapapeles último última tengo curiosidad gracias buenos buenas hola días").split()}
_COLA = re.compile(r"(?:[\s,]+(?:a ver|pues|porfa|porfis|por favor|please|plis|gracias|parce|bro|ps|pls|si puedes|cuando puedas))+\W*$")


# Lo que se dice junto a un nombre y deja claro que es para llamar a alguien.
_SALUDA = (r"(?:oye|hey|ey|hola|holi|buen[oa]s?(?: (?:dias?|tardes|noches))?|(?:muchas |mil )?gracias|quiubo|que (?:mas|tal)|chao|adios|"
           r"hasta (?:luego|manana)|nos vemos)")
_CONTESTA = r"(?:si|no|ok|listo|dale|bien|perdon|te (?:quiero|amo|adoro))"
_PREGUNTA = re.compile(r"\W*(?:que|como|cuant[oa]s?|cual|quien|donde|cuando|por que|eres|estas|sabes|puedes|tienes|quieres)\b")


def sin_nombre(frase: str, nombres: Sequence[str], *, dudoso: bool = False) -> str:
    """La frase sin el nombre con el que la llaman: «Kira, abre descargas» → «abre descargas».

    Solo si está claro que la llaman: «Isaac me debe 20» habla de otro. Con ``dudoso``, también ahí.
    Si no dice más que su nombre, se queda igual.
    """
    if not nombres:
        return frase
    plano = llano(frase)
    suyo = "|".join(re.escape(n) for n in sorted(map(llano, nombres), key=len, reverse=True))
    if llama := re.match(rf"\W*(?P<antes>{_SALUDA}\W+)?(?P<nombre>\b(?:{suyo})\b[\s,.:;!?…]*)(?P<resto>.*\w)", plano, re.S):
        if (dudoso or llama["antes"] or re.search(r"[^\w\s]", llama["nombre"])
                or _EMPIEZA.match(llama["resto"]) or _PREGUNTA.match(llama["resto"])):
            return frase[:llama.start("nombre")] + frase[llama.end("nombre"):]
    elif llama := re.match(rf"(?P<resto>.*\w.*?)(?P<nombre>[\s,.:;!?…]+(?:{suyo}))\W*$", plano, re.S):
        if re.fullmatch(r"\W*(?:oye|hey|ey)", llama["resto"]):
            return frase
        # Con más comas es una lista: «invita a Ana, Luis, Isaac».
        if (dudoso or re.search(r"[^\w\s]", llama["nombre"]) and "," not in llama["resto"]
                or re.fullmatch(rf"\W*(?:{_SALUDA}|{_CONTESTA})", llama["resto"])):
            return frase[:llama.start("nombre")] + frase[llama.end("nombre"):]
    return frase


def pide(frase: str) -> bool:
    """Si empieza pidiendo que se apunte o se recuerde algo."""
    return bool(_ANOTA.match(llano(frase)))


def partir(frase: str) -> list[str]:
    """«abre descargas y recuérdame en 20 comer» → las dos. Si no está claro que son dos, la frase entera."""
    plano = llano(frase)
    if not _EMPIEZA.match(plano):
        return [frase]
    partes, desde = [], 0
    for union in _UNION.finditer(plano):
        if not plano[desde:union.start()].strip() or not _EMPIEZA.match(plano[desde:union.start()]) or not re.search(r"\w\W+\w", plano[desde:union.start()]):
            continue
        if not union["une"] and not re.search(r"[,;.]", union[0]):
            continue
        if (_APUNTA.match(plano[desde:]) and union["une"] in {None, "y", "e"} and ";" not in union[0]
                and not re.search(r"\b(?:a|en) (?:la|mi) lista(?: del?(?: la)? \w+)?$", plano[desde:union.start()])):  # ahí ya acabó lo que se apunta
            continue
        partes.append(frase[desde:union.start()].strip())
        desde = union.end()
    return [*partes, frase[desde:].strip()]


def continuar(frase: str, anterior: str) -> str:
    """«¿y el viernes?» después de «¿qué tengo mañana?» → «¿qué tengo el viernes?». "" si no sigue a nada."""
    plano, antes = llano(frase), llano(anterior)
    y = _Y.match(plano)
    if not y or not antes:
        return ""
    resto = frase[y.end():].strip(" ¿?¡!.")
    suelto = llano(resto)
    dia, dia_antes = _DIA.search(suelto), _DIA.search(antes)
    if dia and dia.start() <= 5 and not suelto[dia.end():].strip():
        if not dia_antes:
            return f"{anterior.rstrip(' ?.!')} {resto}"
        return anterior[:dia_antes.start()] + resto + anterior[dia_antes.end():]
    if nexo := _NEXO.match(suelto):
        cual = _IGUAL.get(nexo["nexo"], nexo["nexo"])
        iguales = [n for n in re.finditer(r"\b(?:del?|en|para|a|con|desde)\b", antes) if _IGUAL.get(n[0], n[0]) == cual]
        return f"{anterior[:iguales[-1].start()]}{resto[nexo.start('nexo'):]}" if iguales else ""
    nexos = list(re.finditer(r"\b(?:en|del?|para)\b", antes))
    return f"{anterior[:nexos[-1].end()]} {resto}" if nexos else ""


def dedazos(una: str, otra: str) -> int:
    """Cuántos dedazos separan dos palabras: letra de más, de menos, cambiada o dos al revés."""
    antes, fila = [], list(range(len(otra) + 1))
    for i, a in enumerate(una, 1):
        nueva = [i]
        for j, b in enumerate(otra, 1):
            coste = min(fila[j] + 1, nueva[j - 1] + 1, fila[j - 1] + (a != b))
            if i > 1 and j > 1 and a == otra[j - 2] and una[i - 2] == b:
                coste = min(coste, antes[j - 2] + 1)
            nueva.append(coste)
        antes, fila = fila, nueva
    return fila[-1]


def _sabida(palabra: str) -> str:
    """La que quiso escribir, o ""."""
    if len(palabra) < 4 or palabra in _SABIDAS:
        return ""
    caben = 1 if len(palabra) < 7 else 2
    lejos, cual = min((dedazos(palabra, sabida), sabida) for sabida in _SABIDAS if abs(len(sabida) - len(palabra)) <= caben)[:2] \
        if any(abs(len(sabida) - len(palabra)) <= caben for sabida in _SABIDAS) else (9, "")
    return _SABIDAS[cual] if lejos <= caben else ""


def erratas(frase: str) -> Iterator[str]:
    """La frase con las palabras que pudo querer escribir, de la corrección más pequeña a la más grande."""
    vistas = {frase}
    limpia = re.sub(r"([^\W\d])\1{2,}", r"\1", frase)  # «holaaaa»
    if cola := _COLA.search(llano(limpia)):
        limpia = limpia[:cola.start()]
    if limpia and limpia not in vistas:
        vistas.add(limpia)
        yield limpia
    cambios = [(p.span(), nueva) for p in re.finditer(r"[^\W\d_]+", limpia) if (nueva := _sabida(llano(p[0])))]
    todas = limpia
    for (desde, hasta), nueva in reversed(cambios):
        todas = todas[:desde] + nueva + todas[hasta:]
    sueltas = [limpia[:desde] + nueva + limpia[hasta:] for (desde, hasta), nueva in cambios]
    # En lo que se apunta, lo demás es suyo: «recuerdme llamar a Dominga» no es «a domingo».
    for otra in (*sueltas, todas) if _ANOTA.match(llano(todas)) else (todas, *sueltas):
        if otra not in vistas:
            vistas.add(otra)
            yield otra
