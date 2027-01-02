"""De una frase saca CUÁNDO y QUÉ, sin importar el orden: «recuérdame en 20 sacar la
ropa» y «ahorita en 20 tengo que sacar la ropa, me recuerdas» son lo mismo.

No compara frases: busca un momento y una señal de que se quiere recordar, los
recorta, y lo que queda es el qué. Si duda, pregunta; nunca adivina la hora.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from . import repetir

RECORDAR, CONFIRMAR, FALTA, NADA = "recordar", "confirmar", "falta", "nada"
# Qué clase de recordatorio es, para decirlo con sus palabras (decir.py).
LLAMADO, DESPERTAR, ALARMA, TENGO = "llamado", "despertar", "alarma", "tengo"


@dataclass(frozen=True)
class Pedido:
    clase: str
    que: str = ""
    cuando: datetime | None = None
    pregunta: str = ""  # con FALTA: lo que hay que añadir a la frase
    repite: str = ""  # regla de repetir.py
    tipo: str = ""
    hasta: str = ""  # «me pague»: lo que tiene que pasar para dejar de repetirlo


_UNIDADES = ("un uno una dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis "
             "diecisiete dieciocho diecinueve veinte veintiuno veintidos veintitres veinticuatro veinticinco "
             "veintiseis veintisiete veintiocho veintinueve").split()
_NUMEROS = {palabra: max(1, indice - 1) for indice, palabra in enumerate(_UNIDADES)}
for _decena, _valor in (("treinta", 30), ("cuarenta", 40), ("cincuenta", 50)):
    _NUMEROS[_decena] = _valor
    _NUMEROS.update({f"{_decena} y {u}": _valor + _NUMEROS[u] for u in _UNIDADES[:11] if _NUMEROS[u] < 10})
_DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")

_N = r"(?:\d{1,3}|" + "|".join(sorted(_NUMEROS, key=len, reverse=True)) + ")"
_U = r"(?:segundos?|segs?|minutos?|minuticos?|minutitos?|mins?|m|horas?|horitas?|hrs?|h|dias?|semanas?)"
_PARTE = r"am|pm|a\. ?m\.?|p\. ?m\.?|(?:de|en|por) la (?:manana|tarde|noche|madrugada)|del mediodia"
_EN = r"\b(?:en|dentro de|de aqui a)(?: (?:unos|unas|como))? "
_DENTRO = re.compile(
    rf"{_EN}(?:(?P<media>media hor(?:a|ita))|(?P<cuarto>(?:un )?cuarto de hora)"
    rf"|(?P<n>{_N}) ?(?P<u>{_U})\b(?: (?:y|con) (?:(?P<fraccion>media|cuarto)|(?P<mas>{_N})(?: ?(?:minutos?|mins?|m))?)\b)?)")
# «en 20», a secas, son minutos; «en un» no («en un rato»).
_DENTRO_SECO = re.compile(rf"{_EN}(?!(?:un|uno|una)\b)(?P<n>{_N})(?![\w:%.])")
_HORA = re.compile(
    rf"\b(?:(?:a|para|tipo|como a|sobre|hacia|a eso de|desde) )?(?:las|la(?= (?:1|una)\b)) (?P<h>{_N})(?::(?P<m>\d\d))?(?![\w:])"
    rf"(?: (?:y (?:(?P<fraccion>media|cuarto)|(?P<mas>{_N}))|menos (?P<menos>cuarto|{_N}))\b)?(?: en punto)?"
    rf"(?: ?(?P<parte>{_PARTE})(?!\w))?"
    rf"|\b(?:(?:a|para) )?(?P<h2>\d{{1,2}})(?::(?P<m2>\d\d))? ?(?P<parte2>am|pm|a\. ?m\.?|p\. ?m\.?)(?!\w)"
    rf"|\b(?P<h3>\d{{1,2}}):(?P<m3>\d\d)\b(?: ?(?P<parte3>{_PARTE})(?!\w))?"
    r"|\b(?:al |a )(?P<fija>mediodia|medio dia|medianoche|media noche)\b")
_DIA = re.compile(
    r"\b(?:(?:para|desde) )?(?:(?:el|este) )?(?:(?:proximo) )?"
    r"(?:(?P<pasado>pasado manana)|(?P<manana>(?<!la )manana)|(?P<hoy>hoy)|(?P<semana>" + "|".join(_DIAS) + r"))\b"
    r"(?: que viene\b)?|\b(?:para )?el (?:dia )?(?P<d>\d{1,2})(?: de (?P<mes>" + "|".join(_MESES) + r"))?(?![\d:%]| por\b)\b")
_MOMENTO = re.compile(r"\b(?:esta|(?:por|en) la) (?P<parte>manana|tarde|noche|madrugada)\b")
_VAGO = re.compile(r"\b(?:(?:en|dentro de) un rat(?:o|ico|ito)|(?:un poco )?mas tarde|al rato|luego|despues)\b(?! de\b)")
_CADA = repetir.cada_cuanto(_N, _U)
_PIDE = re.compile(
    r"\b(?:(?:me|lo|la|haz|hazme|haces|hacer) )*(?:"
    r"re(?:cuerd(?:a|e|as|es)|corda)(?:me|nos)?(?:lo|la)?|recordar(?:me|nos)?(?:lo|la)?|"
    r"acuerd(?:a|e|as|es)(?:me|te)(?:lo|la)?|(?<=me )acuerd(?:as|es)|acorda(?:r|rme|me)|"
    r"avis(?:a|e)(?:me|nos)(?:lo)?|(?<=me )avis(?:as|es|a|ar)|avisar(?:me|nos)(?:lo)?|"
    r"que no se me (?:vaya a )?(?:olvide|olvidar|pase|pasar)|no se me (?:puede|vaya a) olvidar|"
    r"no me dejes olvidar|"
    r"(?:(?:pon|ponme|crea|creame|hazme|haz|quiero|necesito|programa|programame) )?(?:un recordatorio|una alarma|un aviso)|(?<!\w )(?:alarma|recordatorio)(?= (?:a|en|para|de|el|todos|cada|manana)\b)"
    r")\b")
# «Háblame en 3 minutos». Sin un momento no son para aquí: «háblame de los perros».
_LLAMA = re.compile(
    r"\b(?:me (?:(?P<a>despiert|levant)(?:as|es|a|e)|(?:habl|salud|escrib|llam)(?:as|es)|(?P<b>dices|digas))|"
    r"(?P<c>despierta|levanta)me|(?:habla|saluda|escribe|llama)me|(?P<d>di)me|"
    r"(?:puedes|podrias) (?:(?P<e>despertar|levantar)|hablar|saludar|escribir|llamar|(?P<f>decir))me)\b")
_DEBER = re.compile(r"\b(?:tengo|toca|hay que|debo|necesito)\b")
_PREGUNTA = re.compile(r"\W*(?:que|quien|quienes|cuando|cuant[oa]s?|como|por que|donde|cual|cuales)\b")
# Lo que rodea al qué y no es parte de él.
_SOBRA = (r"oye|hey|ey|hola|q|del|si es posible|cuando sean?|porfa|porfis|por favor|ahorita|ahora|es que|puedes|podrias|quiero que|necesito que|"
          r"si|y|de|que|para|a|me|lo|eso|vale|bueno|pues")
_ANTES = re.compile(rf"(?:(?:{_SOBRA}|tengo que|tengo|hay que|debo|me toca|toca|necesito|voy a)(?!\w)|\W)+")
_DESPUES = re.compile(rf"(?:\W|(?<!\w)(?:{_SOBRA})(?!\w))+$")
_CORTE = "\0"


def llano(texto: str) -> str:
    """Sin tildes ni mayúsculas y con las mismas letras, para recortar el original."""
    return "".join(unicodedata.normalize("NFD", letra.lower())[0] for letra in texto)


def _numero(texto: str) -> int:
    return int(texto) if texto.isdigit() else _NUMEROS[texto]


def entender(frase: str, ahora: datetime) -> Pedido:
    texto = " ".join(unicodedata.normalize("NFC", frase).replace(_CORTE, "").split())
    plano = llano(texto)
    pide, llama = _PIDE.search(plano), _LLAMA.search(plano)
    cortes: list[tuple[int, int]] = []
    regla, pregunta, cuando = _repetido(plano, ahora, cortes)
    if not cortes:
        cuando, pregunta = _cuando(plano, ahora, cortes)
    hay_momento = bool(cortes)
    if pide and not hay_momento and repetir.HASTA_QUE.search(plano):
        # «Recuérdame cobrarle hasta que me pague»: insistir, sin decir cada cuánto.
        regla, cuando = repetir.DE_VEZ_EN_CUANDO, ahora + timedelta(days=1)
    if llama and not hay_momento:
        llama = None
    cortes.extend(pieza.span() for pieza in (pide, llama) if pieza)
    tipo = ""
    if llama and not pide:
        tipo = DESPERTAR if llama["a"] or llama["c"] or llama["e"] else "" if llama["b"] or llama["d"] or llama["f"] else LLAMADO
    pide = pide or llama
    debe = _DEBER.search(plano)
    if not pide:
        if regla.startswith("vez:"):
            return Pedido(NADA)  # «de vez en cuando me da sueño» es charla
        if not hay_momento or _PREGUNTA.match(plano) or (cuando is None and not debe):
            return Pedido(NADA)
    hasta = ""
    if regla and (fin := repetir.HASTA_QUE.search(_tapar(plano, cortes))):
        cortes.append(fin.span())
        hasta = texto[slice(*fin.span("pase"))].strip()
    que = _que(texto, cortes)
    if not que and pide and "alarma" in pide.group():
        que, tipo = "alarma", ALARMA
    elif not tipo and re.search(r"\btengo (?!que\b)" + re.escape(llano(que)), plano):
        tipo = TENGO
    if cuando is None:
        return Pedido(FALTA, que, pregunta=pregunta or "¿Cuándo? Añade «en 20» o «mañana a las 9»")
    if not que and tipo not in {LLAMADO, DESPERTAR}:
        return Pedido(FALTA, cuando=cuando, pregunta="¿Qué te recuerdo? Añádelo y pulsa Enter")
    if cuando <= ahora:
        return Pedido(FALTA, que, pregunta="Esa hora ya pasó: dime otra")
    return Pedido(RECORDAR if pide or debe else CONFIRMAR, que, cuando, repite=regla, tipo=tipo, hasta=hasta)


def _tapar(plano: str, cortes: list[tuple[int, int]]) -> str:
    for inicio, fin in cortes:
        plano = plano[:inicio] + _CORTE * (fin - inicio) + plano[fin:]
    return plano


def _que(texto: str, cortes: list[tuple[int, int]]) -> str:
    for inicio, fin in sorted(cortes, reverse=True):
        texto = texto[:inicio] + _CORTE + texto[fin:]
    texto = re.sub(rf"[\s,;.]*{_CORTE}[\s,;.{_CORTE}]*", " ", texto).strip()
    if sobra := _ANTES.match(llano(texto)):
        texto = texto[sobra.end():]
    if sobra := _DESPUES.search(llano(texto)):
        texto = texto[:sobra.start()]
    return texto


def _repetido(plano: str, ahora: datetime, cortes: list[tuple[int, int]]) -> tuple[str, str, datetime | None]:
    """(regla, lo que falta, la primera vez) si la frase dice que se repite."""
    regla, falta, trozos = _regla(plano, _DIA.search(plano))
    if not trozos:
        return "", "", None
    cortes.extend(trozo.span() for trozo in trozos)
    plano = _tapar(plano, cortes)  # que «cada 2 horas» o «los lunes» no se lean otra vez como momento
    clase, _, valor = regla.partition(":")
    paso = timedelta(seconds=int(valor.split("-")[0])) if clase in {"cada", "vez"} else timedelta()
    por_horas = timedelta() < paso < timedelta(days=1)
    cuando, pregunta = _cuando(plano, ahora, cortes, parte=repetir.parte_del_dia(trozos), fijo=not por_horas)
    if falta or pregunta and _HORA.search(plano):
        return "", falta or pregunta, None
    if por_horas or clase == "vez":  # «de vez en cuando», sin hora: a esta, que es cuando está aquí
        return regla, "", cuando or ahora + paso
    if cuando is None:
        return "", "¿A qué hora? Añade, por ejemplo, «a las 9»", None
    if regla.startswith("dias:") and cuando.time() == time() and "noche" in plano + repetir.parte_del_dia(trozos):
        # Las 12 de la noche del lunes ya son martes.
        regla = "dias:" + "".join(sorted(str((int(n) + 1) % 7) for n in regla[5:]))
    if regla.startswith("cada:"):
        return regla, "", cuando if cuando > ahora else cuando + timedelta(days=1)
    return regla, "", repetir.siguiente(cuando, regla, ahora)


def _regla(plano: str, dia: re.Match | None) -> tuple[str, str, list[re.Match]]:
    cada = _CADA.search(plano)
    if cada and cada["u"] and cada["u"].startswith(("dia", "sem")) and not cada["n"]:
        cada = None  # «cada día» y «cada semana» son del calendario, no una cuenta
    segundos = int(_espera(cada).total_seconds()) if cada else 0
    regla, falta, trozos = repetir.regla(plano, cada, segundos, dia)
    if cada and cada["max"] and regla.startswith("cada:"):  # «cada 2 o 3 días»
        regla = f"vez:{segundos}-{segundos // _numero(cada['n']) * _numero(cada['max'])}"
    return regla, falta, trozos


def solo_momento(frase: str, ahora: datetime) -> bool:
    """«a las 6» o «el viernes», sin nada más."""
    pedido = entender(f"recuerdame {frase}", ahora)
    return not pedido.que and (pedido.cuando is not None or not pedido.pregunta.startswith("¿Cuándo?"))


def otro_momento(resto: str, antes: datetime, ahora: datetime) -> datetime | None:
    """«a las 6», «mañana» o «en 30» para algo que era a otra hora: lo que no diga, se queda como estaba."""
    plano = llano(resto)
    espera = _DENTRO.search(plano) or not _HORA.search(plano) and not _DIA.search(plano) and _DENTRO_SECO.search(plano)
    if not espera and not _HORA.search(plano):
        if not _DIA.search(plano):
            return None
        plano += f" a las {antes.hour % 12 or 12}:{antes.minute:02d} {'pm' if antes.hour >= 12 else 'am'}"
    elif not espera and not _DIA.search(plano) and antes.date() != ahora.date():
        plano += f" el {antes.day} de {_MESES[antes.month - 1]}"
    for mitad in ("", " pm" if antes.hour >= 12 else " am"):  # con la duda de «a las 6», la misma mitad del día que antes
        momento = entender(f"recuerdame {_HORA.sub(lambda h: h[0].rstrip() + mitad + ' ', plano, count=1) if mitad else plano}", ahora).cuando
        if momento is not None and momento > ahora:
            return momento
    return None


def entender_dia(frase: str, ahora: datetime) -> tuple[str, date, str, str]:
    """Para lo que tiene día y no hora, como una tarea: (qué, día, regla si se repite, lo que falta)."""
    texto = " ".join(unicodedata.normalize("NFC", frase).split())
    plano = llano(texto)
    dia = _DIA.search(plano)
    regla, falta, trozos = _regla(plano, dia)
    fecha = _que_dia(dia, ahora.date())
    if fecha is None:
        falta = falta or "Ese día no existe: dime otro"
    return _que(texto, [pieza.span() for pieza in (dia, *trozos) if pieza]), fecha or ahora.date(), regla, falta


def _cuando(plano: str, ahora: datetime, cortes: list[tuple[int, int]], *, parte: str = "",
            fijo: bool = False) -> tuple[datetime | None, str]:
    """El momento, o lo que falta para saberlo. Apunta en ``cortes`` lo que era del momento.

    ``fijo``: a esa hora siempre, no «las próximas 8». ``parte``: del día, si ya se sabe.
    """
    vago = _VAGO.search(plano)
    if vago:
        cortes.append(vago.span())
    if dentro := _DENTRO.search(plano):
        cortes.append(dentro.span())
        return ahora + _espera(dentro), ""
    hora, dia, momento = _HORA.search(plano), _DIA.search(plano), _MOMENTO.search(plano)
    if not hora and not dia and (dentro := _DENTRO_SECO.search(plano)):
        cortes.append(dentro.span())
        return ahora + timedelta(minutes=_numero(dentro["n"])), ""
    cortes.extend(pieza.span() for pieza in (hora, dia, momento) if pieza)
    if hora:
        return _a_las(hora, dia, momento["parte"] if momento else parte, ahora, fijo)
    if dia or momento:
        return None, "¿A qué hora? Añade, por ejemplo, «a las 9»"
    return None, "¿En cuánto tiempo? Añade, por ejemplo, «en 20»" if vago else ""


def _espera(dentro: re.Match) -> timedelta:
    dentro = {"cuarto": None, "fraccion": None, "mas": None, **dentro.groupdict()}  # «cada…» trae menos piezas
    if dentro["media"]:
        return timedelta(minutes=30)
    if dentro["cuarto"]:
        return timedelta(minutes=15)
    letra = dentro["u"]
    unidad = timedelta(seconds=1) if letra.startswith("seg") else timedelta(weeks=1) if letra.startswith("sem") else \
        {"m": timedelta(minutes=1), "h": timedelta(hours=1), "d": timedelta(days=1)}[letra[0]]
    total = unidad * _numero(dentro["n"] or "1")
    if dentro["fraccion"]:
        total += unidad / (2 if dentro["fraccion"] == "media" else 4)
    elif dentro["mas"]:
        total += timedelta(minutes=_numero(dentro["mas"]))
    return total


def _que_dia(dia: re.Match | None, hoy: date) -> date | None:
    """``None`` si esa fecha no existe. Sin día, hoy."""
    if dia is None or dia["hoy"]:
        return hoy
    if dia["pasado"] or dia["manana"]:
        return hoy + timedelta(days=2 if dia["pasado"] else 1)
    if dia["semana"]:
        return hoy + timedelta(days=(_DIAS.index(dia["semana"]) - hoy.weekday() - 1) % 7 + 1)
    # «el 15» o «el 15 de enero»: el próximo que haya.
    for meses in range(0, 13):
        año, mes = divmod(hoy.year * 12 + hoy.month - 1 + meses, 12)
        if dia["mes"] and _MESES.index(dia["mes"]) != mes:
            continue
        try:
            fecha = date(año, mes + 1, int(dia["d"]))
        except ValueError:
            continue
        if fecha >= hoy:
            return fecha
    return None


def _a_las(hora: re.Match, dia: re.Match | None, momento: str,
           ahora: datetime, fijo: bool) -> tuple[datetime | None, str]:
    fecha = _que_dia(dia, ahora.date())
    if fecha is None:
        return None, "Ese día no existe: dime otro"
    medianoche = datetime.combine(fecha, time())
    parte = hora["parte"] or hora["parte2"] or hora["parte3"] or momento
    if hora["fija"]:
        horas, minutos = (12 if "dia" in hora["fija"] else 24), 0
    else:
        horas = _numero(hora["h"] or hora["h2"] or hora["h3"])
        minutos = int(hora["m"] or hora["m2"] or hora["m3"] or 0)
        cuartos = {"media": 30, "cuarto": 15}
        if añade := hora["fraccion"] or hora["mas"]:
            minutos += cuartos.get(añade) or _numero(añade)
        elif quita := hora["menos"]:
            minutos -= cuartos.get(quita) or _numero(quita)
        if horas > 23 or minutos > 59:
            return None, "Esa hora no existe: dime otra"
    exacta = bool(parte or hora["fija"] or horas > 12 or horas == 0)
    if parte:
        noche = parte.endswith("noche")
        if noche or parte.endswith("tarde") or parte[0] == "p" and "la" not in parte:
            horas = 24 if noche and horas == 12 else horas + 12 if horas < 12 else horas
        elif horas == 12 and (parte.endswith("madrugada") or parte[0] == "a"):
            horas = 0
    cuando = medianoche + timedelta(hours=horas, minutes=minutos)
    if exacta:
        if cuando <= ahora and dia is None:
            cuando += timedelta(days=1)
        return cuando, ""
    duda = "¿De la mañana, de la tarde o de la noche? Añádelo"
    if fijo or fecha != ahora.date():
        # «mañana a las 9» es por la mañana y «a las 3», por la tarde; a las 6, quién sabe.
        if 5 <= horas <= 7:
            return None, duda
        return cuando + timedelta(hours=12 if horas < 5 else 0), ""
    if dia is None or cuando <= ahora:
        while cuando <= ahora:  # «a las 5»: las próximas 5
            cuando += timedelta(hours=12)
    if cuando.date() != fecha or cuando.hour < 5:
        return None, duda  # de madrugada: casi seguro que no era eso
    return cuando, ""
