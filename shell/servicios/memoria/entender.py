"""Qué se le está contando, qué se le pregunta y cómo se lo devuelve a quien se lo contó.

Un recuerdo es la frase tal cual, y si lleva una fecha, también la fecha: «mi mamá
cumple el 12 de marzo» vuelve cada año; «la entrega es el viernes» pasa una vez, y
se guarda con el día escrito, que «el viernes» deja de ser verdad.
"""
from __future__ import annotations

import re
from datetime import date
from difflib import SequenceMatcher

from ..recordatorios.decir import a_ti
from ..recordatorios.entender import _DIA, _MESES, _que_dia, llano
from ..recordatorios.repetir import DIAS

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")

_OYE = r"\W*(?:(?:oye|ey|hey|mira|porfa|por favor)\W+)?"
_APUNTA = re.compile(
    _OYE + r"(?:(?:anota|apunta|memoriza|aprende)(?:te|me|lo)?(?:\s*:|\s+(?:de )?que\b|\s+esto\s*:?)?"
    r"|(?:recuerda(?:te)?|acuerdate|guarda(?:te|me)?|ten en cuenta|quiero que (?:sepas|recuerdes))(?:\s*:|\s+(?:de )?que\b|\s+esto\s*:?))\s*")
_NO_ES_DATO = re.compile(r"(?:una? |como )?(?:nueva )?tareas?\b|recordatorio\b|(?:tengo|hay|toca|debo|necesito) (?:que )?\w+[aei]r\b")
_VERBO = re.compile(r"\b(?:es|son|sera|seran|se llaman?|quedan? en|queda|estan? en|vive en|viven en|cumplen?(?: anos)?)\b")
_AFIRMA = re.compile(_OYE + r"(?:mi|mis|nuestr[oa]s?|el|la|los|las)\s")
_MIO = re.compile(
    _OYE + r"(?:ya )?(?:me llamo|(?:no )?me (?:gustan?|encantan?)|odio|vivo (?:en|con)|naci|cumplo|trabajo (?:en|con|de)|estudio (?:en|\w+ en)|"
    r"(?:mido|peso|calzo) \d|soy (?:de|del|alergic[oa]|intolerante|vegetarian[oa]|vegan[oa]|diabetic[oa]|celiac[oa])|"
    r"(?:deje|guarde|puse|escondi|parquee|estacione)|(?:le|les) (?:preste|debo|di)|preste|[a-z]+(?: [a-z]+)? me deben?)\s")
DATO = re.compile(r"\b(?:clave|contrasena|password|pin|placa|cumple\w*|aniversario|wifi|cita|reunion|entrega|examen|parcial|talla|direccion|"
                   r"telefono|numero|codigo|cedula|nit|cuenta|correo|matricula|vuelo|viaje|boda|concierto|partido|fiesta)\b")
_ES_PREGUNTA = re.compile(r"\W*(?:que|quien|quienes|cuando|cuant[oa]s?|como|por que|donde|cual|cuales|a que|de que|en que)\b")
_CADA_ANO = re.compile(r"\b(?:cumple\w*|cumplo|aniversario|naci|cada ano|todos los anos)\b")
# «Mi papá está en el hospital» no es un dato: que le conteste la charla.
_MALA_NOTICIA = re.compile(r"\b(?:hospital|urgencias|accidente|enferm[oa]s?|grave)\b")
_ANO = re.compile(r" del? (\d{4})\b")
SECRETO = re.compile(r"\b(?:clave|contrasena|password|pin|token)\b")

# Para encontrarlo luego aunque se pregunte con otras palabras.
_IGUALES = {p: grupo[0] for grupo in (
    ("clave", "contrasena", "password", "contra"), ("carro", "coche", "auto"), ("cumple", "cumpleanos", "cumplo", "naci", "nacimiento"),
    ("celular", "cel", "movil"), ("mama", "madre", "mami"), ("papa", "padre", "papi"), ("wifi", "internet", "red"), ("llave", "llaves"),
    ("computador", "computadora", "pc", "ordenador", "portatil"), ("novia", "pareja", "novio", "esposa", "esposo"), ("gusta", "gustan", "encanta", "encantan"),
    ("debe", "deben", "debo"), ("llama", "llamo", "nombre"), ("vive", "vivo", "viven"), ("peso", "pesas"), ("mido", "estatura"), ("calzo", "zapato", "zapatos"),
) for p in grupo}
_VACIAS = frozenset(
    "a al ante ano anos con cual cuales cuando cuanto cuanta cuantos cuantas como de del donde e el en era es esa ese eso esta estan este esto ha han hay la las le les lo los "
    "me mi mis mio mia o para por porque que quien quienes se sera seran si son su sus te tu tus tuyo un una unos unas y ya yo nos nuestro nuestra "
    "deje dejaste guarde guardaste puse pusiste escondi queda quedan tengo tienes tiene dime dame dije dicho conte contado sabes recuerdas acuerdas "
    "recuerda recuerdame muestrame dices favor porfa oye numero hoy dia fecha".split())
_TU = {  # lo que no cambia ``a_ti``
    "deje": "dejaste", "guarde": "guardaste", "puse": "pusiste", "escondi": "escondiste", "parquee": "parqueaste", "estacione": "estacionaste",
    "preste": "prestaste", "di": "diste", "vivo": "vives", "naci": "naciste", "cumplo": "cumples", "trabajo": "trabajas", "estudio": "estudias",
    "mido": "mides", "peso": "pesas", "calzo": "calzas", "soy": "eres", "odio": "odias", "llamo": "llamas", "compre": "compraste",
}


def apuntar(frase: str) -> tuple[str, bool] | None:
    """(lo que hay que guardar, si lo pidió con todas las letras), o None si no está contando nada."""
    texto = " ".join(frase.split())
    plano = llano(texto)
    if "?" in texto or "¿" in texto:
        return None
    if pide := _APUNTA.match(plano):
        resto = texto[pide.end():].strip(" ,;")
        return None if not resto or _NO_ES_DATO.match(llano(resto)) else (resto.rstrip("."), True)
    if _ES_PREGUNTA.match(plano) or _MALA_NOTICIA.search(plano):
        return None
    if _MIO.match(plano):
        return texto.rstrip("."), False
    verbo = _VERBO.search(plano)
    if not verbo or not _AFIRMA.match(plano) or not plano[verbo.end():].strip(" .,"):
        return None
    sujeto = plano[:verbo.start()]
    if re.search(r"\b(?:mi|mis|nuestr[oa]s?)\b", sujeto) or DATO.search(plano) or _DIA.search(plano):
        return texto.rstrip("."), False
    return None


def fechar(texto: str, hoy: date) -> tuple[str, str]:
    """(el texto con su día escrito, «MM-DD» si vuelve cada año, «AAAA-MM-DD» si pasa una vez, o "")."""
    plano = llano(texto)
    dia = _DIA.search(plano)
    if not dia or re.search(r"\b(?:los|cada) $", plano[:dia.start()]):  # «odio los lunes» no es una fecha
        return texto, ""
    fecha = _que_dia(dia, hoy)
    ano = _ANO.match(plano, dia.end()) if dia["d"] else None
    if ano and dia["mes"]:
        try:
            fecha = date(int(ano[1]), _MESES.index(dia["mes"]) + 1, int(dia["d"]))
        except ValueError:
            fecha = None
    if fecha is None:
        return texto, ""
    anual = bool(_CADA_ANO.search(plano))
    if not dia["mes"]:
        escrito = f"el {fecha.day} de {MESES[fecha.month - 1]}" if anual else f"el {DIAS[fecha.weekday()]} {fecha.day} de {MESES[fecha.month - 1]}"
        para = "para " if plano.startswith("para ", dia.start()) else ""
        texto = texto[:dia.start()] + para + escrito + texto[dia.end():]
    return texto, f"{fecha:%m-%d}" if anual else fecha.isoformat()


def proxima(fecha: str, hoy: date) -> date | None:
    """La próxima vez, o la única. El 29 de febrero, en un año normal, es el 28."""
    if not fecha:
        return None
    if len(fecha) > 5:
        return date.fromisoformat(fecha)
    mes, dia = int(fecha[:2]), int(fecha[3:])
    for ano in (hoy.year, hoy.year + 1):
        try:
            vez = date(ano, mes, dia)
        except ValueError:
            vez = date(ano, mes, 28)
        if vez >= hoy:
            return vez
    return None


def claves(texto: str) -> list[str]:
    """Las palabras por las que se busca, en singular y con sus sinónimos juntos."""
    vistas = []
    for palabra in re.findall(r"[^\W_]+", llano(texto)):
        if palabra in _VACIAS:
            continue
        palabra = _IGUALES.get(palabra, palabra)
        if len(palabra) > 4 and palabra.endswith("s"):
            palabra = _IGUALES.get(palabra[:-1], palabra[:-1])
        if palabra not in vistas:
            vistas.append(palabra)
    return vistas


def sujeto(texto: str) -> str:
    """De qué habla: «la clave del wifi es 123» → «la clave del wifi»."""
    verbo = _VERBO.search(llano(texto))
    return texto[:verbo.start()].strip() if verbo and verbo.start() else ""


def parecidas(una: str, otra: str) -> bool:
    return una == otra or min(len(una), len(otra)) >= 5 and SequenceMatcher(None, una, otra).ratio() >= 0.84


def buscar(pregunta: list[str], textos: list[str]) -> list[int]:
    """Cuáles contestan: los que llevan todas las palabras; si alguno habla justo de eso, solo esos."""
    if not pregunta:
        return []
    notas = []
    for n, texto in enumerate(textos):
        suyas = claves(texto)
        if all(any(parecidas(p, s) for s in suyas) for p in pregunta):
            de_que = claves(sujeto(texto)) or suyas
            dentro = sum(any(parecidas(p, s) for s in de_que) for p in pregunta)
            notas.append((dentro / max(len(de_que), len(pregunta)), n))
    justo = [n for nota, n in notas if nota == 1]
    return justo or [n for _nota, n in sorted(notas, key=lambda par: (-par[0], par[1]))]


def a_quien_lo_conto(texto: str) -> str:
    """«mi placa es ABC» → «tu placa es ABC». Lo que va detrás del verbo es un dato: no se toca."""
    verbo = _VERBO.search(llano(texto))
    corte = verbo.start() if verbo and verbo.start() and not _MIO.match(llano(texto)) else len(texto)
    primera = texto[:1].lower() if llano(texto).split(" ", 1)[0] in {"mi", "mis", "me", "el", "la", "los", "las", "le", "les", "no", "ya", "nuestro", "nuestra", *_TU} else texto[:1]
    parte = a_ti(primera + texto[1:corte])
    dichas = parte.split(" ")
    for n, palabra in enumerate(dichas[:3]):  # el verbo va al principio: «le presté», «ya guardé»
        if cambio := _TU.get(llano(palabra)):
            dichas[n] = cambio
            break
    return " ".join(dichas) + texto[corte:]
