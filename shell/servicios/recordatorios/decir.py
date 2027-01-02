"""Cómo lo dice la mascota: le da la vuelta a lo que le pidieron («mi mamá» → «tu
mamá», «tomarme» → «tomarte») y elige la frase según lo que sea.
"""
from __future__ import annotations

import random
import re
from datetime import date, datetime

from .entender import ALARMA, DESPERTAR, LLAMADO, TENGO, llano
from .repetir import DIAS, en_palabras

_CAMBIOS = {
    "mi": "tu", "mis": "tus", "mí": "ti", "mío": "tuyo", "mía": "tuya", "míos": "tuyos", "mías": "tuyas",
    "mio": "tuyo", "mia": "tuya", "conmigo": "contigo", "yo": "tú", "me": "te", "tengo": "tienes", "debo": "debes",
    "estoy": "estás", "voy": "vas", "quiero": "quieres", "puedo": "puedes", "necesito": "necesitas",
}
_PALABRA = re.compile(r"[^\W\d_]+")
# «tomarme», «dármelo», «bañándome»; no «firme» ni «duerme».
_PEGADO = re.compile(r"(.*(?:[aeiáéí]r|ndo))me((?:l[oa]s?)?)")
_NO_PEGADO = {"firme", "confirme", "afirme", "duerme", "arme", "alarme", "desarme", "gendarme", "enferme"}
_INFINITIVO = re.compile(r"(?!(?:mujer|taller|alquiler|lugar|hogar|collar|celular|dolar|azucar|ayer|bar|mar|par|familiar)\b)"
                         r"\w*[aei]r(?:me|te|se|nos|les?)?(?:l[oa]s?)?\b")
# «que ponga a cargar el celular»: dicho a otro lleva una ese.
_ORDEN = re.compile(r"((?:me|lo|la|le|te) )?(ponga|haga|vaya|salga|diga|traiga|tenga|venga|llame|saque|pague|compre|lave|"
                    r"mande|revise|apague|prenda|tome|busque|recoja|lleve|coma|estudie|escriba|baje|suba|cierre|riegue|"
                    r"duerma|entregue|limpie|beba)\b")
_COSA = re.compile(r"(?:el|la|los|las|mi|mis|tu|tus|un|una|unos|unas)\b")


def a_ti(texto: str) -> str:
    """De quien lo pidió a quien se lo dicen."""
    def cambiar(palabra: re.Match) -> str:
        dicha = palabra[0]
        if dicha == "mi" and not re.match(r"\s+\w", texto[palabra.end():]):
            return "ti"  # «algo para mi», sin tilde
        if cambio := _CAMBIOS.get(dicha):
            return cambio
        if dicha not in _NO_PEGADO and (pegado := _PEGADO.fullmatch(dicha)):
            return f"{pegado[1]}te{pegado[2]}"
        return dicha
    return _PALABRA.sub(cambiar, texto)


def _clase(que: str) -> str:
    plano = llano(que)
    if plano.startswith("no ") and _INFINITIVO.match(plano[3:]):
        return "no"
    if _ORDEN.match(plano):
        return "orden"
    return "hacer" if _INFINITIVO.match(plano) else "cosa" if _COSA.match(plano) else "frase"


def _en_orden(que: str) -> str:
    """«ponga a cargar» → «pongas a cargar»; lo que no sea una orden, igual."""
    orden = _ORDEN.match(llano(que))
    return f"{que[:orden.end()]}s{que[orden.end():]}" if orden else que


def recordar(que: str, tipo: str, ahora: datetime, *, otra: bool = False) -> str:
    """Lo que dice a su hora. ``otra``: ya lo dijo y le pidieron más tiempo."""
    que, hora = a_ti(que), dia_y_hora(ahora, ahora).removeprefix("a ")
    son = f"{'Es' if ahora.hour == 1 else 'Son'} {hora}"
    clase = _clase(que) if que else ""
    if tipo == DESPERTAR:
        return f"¡Arriba! {son}." + (f" Te toca {que}." if clase == "hacer" else f" {_mayuscula(que)}." if que else "")
    if tipo == ALARMA:
        return f"¡Alarma! {son}."
    if tipo == LLAMADO:
        if not que:
            return random.choice(("¡Aquí estoy! Me pediste que te hablara.", "¡Hola! Ya es la hora que me dijiste."))
        return (random.choice((f"¡Aquí estoy! Querías {que}.", f"¡Hola! Me pediste que te hablara para {que}."))
                if clase == "hacer" else f"¡Aquí estoy! {_mayuscula(que)}.")
    if otra:
        return f"Aquí voy otra vez: {f'te toca {que}' if clase == 'hacer' else que}."
    if tipo == TENGO:
        return random.choice((f"Oye, tienes {que}.", f"¡Ojo, que tienes {que}!"))
    return random.choice({
        "hacer": (f"¡Hora de {que}!", f"Oye, te toca {que}.", f"Que no se te olvide {que}.", f"Ya es momento de {que}."),
        "no": (f"Acuérdate de {que}.",),
        "cosa": (f"Que no se te olvide {que}.", f"Oye, acuérdate: {que}."),
        "orden": (f"Oye, me pediste que te dijera que {_en_orden(que)}.",),
        "frase": (f"¡Ojo! {_mayuscula(que)}.", f"Oye, {que}."),
    }[clase])


def confirmar(que: str, tipo: str, cuando: datetime, ahora: datetime, repite: str = "", que_pase: str = "") -> str:
    momento = dia_y_hora(cuando, ahora)
    if repite:
        fija = not repite.startswith(("cada:", "vez:"))
        proxima = f" La primera, {'hoy ' if cuando.date() == ahora.date() else ''}{momento}."
        momento = en_palabras(repite) + (f" {dia_y_hora(cuando, cuando)}" if fija else "")
    else:
        proxima = ""
    que = a_ti(que)
    if tipo == DESPERTAR:
        dicho = f"{momento} te despierto"
    elif tipo == ALARMA:
        dicho = f"alarma {momento}"
    elif tipo == LLAMADO:
        dicho = f"{momento} te hablo"
    elif tipo == TENGO:
        dicho = f"{momento} te recuerdo que tienes {que}"
    else:
        dicho = f"{momento} te recuerdo" + {"frase": f": {que}", "orden": f" que {_en_orden(que)}"}.get(_clase(que), f" {que}")
    return f"Listo, {dicho}{hasta(que_pase)}.{proxima}"


def hasta(que_pase: str) -> str:
    return f", hasta que {a_ti(que_pase)}" if que_pase else ""


def en_frase(titulo: str) -> str:
    """El título de una tarea en medio de una frase: «Pagar mi luz» → «pagar tu luz»."""
    que = a_ti(titulo)
    return que[:1].lower() + que[1:] if _clase(que) == "hacer" else que


def tarea(titulo: str, minutos: int = 0) -> str:
    """Una tarea que sigue pendiente. ``minutos``: los que llevas distraído."""
    que = en_frase(titulo)
    if _clase(que) == "hacer":
        frases = (f"Para hoy te falta {que}.", f"Oye, te toca {que} antes de que acabe el día.", f"¿Y si aprovechas para {que}?")
    else:
        frases = (f"Para hoy sigue pendiente «{que}».", f"Oye, ¿cómo vas con «{que}»?")
    if minutos:
        frases = (f"Llevas {minutos} minutos de descanso. {frases[0]}", f"El descanso está bien, pero… {frases[1][:1].lower()}{frases[1][1:]}")
    return random.choice(frases)


def en_lista(que: str, tipo: str) -> str:
    """Para «mis recordatorios», donde siempre hace falta algo que leer."""
    nombre = {LLAMADO: "hablarte", DESPERTAR: "despertarte"}.get(tipo, "")
    return " para ".join(filter(None, (nombre, a_ti(que))))


def dia(fecha: date, hoy: date) -> str:
    """«hoy», «mañana», «el viernes 2» o, más lejos, «el viernes 15/1»."""
    dias = (fecha - hoy).days
    if dias in (0, 1):
        return "mañana" if dias else "hoy"
    nombre = f"el {DIAS[fecha.weekday()]} {fecha.day}"
    return nombre if 0 < dias < 7 else f"{nombre}/{fecha.month}"


def dia_y_hora(cuando: datetime, ahora: datetime) -> str:
    hora = f"a la{'' if cuando.hour == 1 else 's'} {cuando.hour}:{cuando.minute:02d}"
    return hora if cuando.date() == ahora.date() else f"{dia(cuando.date(), ahora.date())} {hora}"


def _mayuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]
