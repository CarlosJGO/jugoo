"""Calculadora del buscador: suma, resta, multiplicación, división y paréntesis.

Con fracciones exactas (0,1 + 0,2 es 0,3) y sin ``eval``. Una cuenta a medio
escribir (``12*(3+``) da el resultado de lo que ya está completo.
"""
from __future__ import annotations

from decimal import Decimal, localcontext
from fractions import Fraction
import re

_MAX = 120
_CUENTA = re.compile(r'[\d\s.,()+\-*/x×÷−]+', re.IGNORECASE)
_PIEZA = re.compile(r'\d+(?:\.\d*)?|\.\d+|[()+\-*/]')
_IGUALES = str.maketrans({'x': '*', 'X': '*', '×': '*', '÷': '/', '−': '-', ',': '.'})


class _Incorrecta(ValueError):
    pass


def calcular(texto: str) -> str | None:
    """El resultado para mostrar, o None si ``texto`` no es una cuenta."""
    if len(texto) > _MAX or not _CUENTA.fullmatch(texto) or texto.lstrip().startswith('/'):
        return None
    limpio = ''.join(texto.translate(_IGUALES).split())
    piezas = _PIEZA.findall(limpio)
    if ''.join(piezas) != limpio:
        return None
    while piezas and piezas[-1] in '+-*/(':
        piezas.pop()
    # Al menos una operación entre dos números: «2048» o «-5» son texto normal.
    if not any(pieza in '+-*/' and previa not in '+-*/(' for previa, pieza in zip(piezas, piezas[1:])):
        return None
    piezas += [')'] * (piezas.count('(') - piezas.count(')'))
    try:
        valor = _suma(piezas)
        if piezas:
            return None
    except _Incorrecta:
        return None
    except ZeroDivisionError:
        return 'No se puede dividir entre cero'
    return _mostrar(valor, ',' if ',' in texto else '.')


def _suma(piezas: list[str]) -> Fraction:
    valor = _producto(piezas)
    while piezas and piezas[0] in '+-':
        valor = valor + _producto(piezas) if piezas.pop(0) == '+' else valor - _producto(piezas)
    return valor


def _producto(piezas: list[str]) -> Fraction:
    valor = _numero(piezas)
    while piezas and piezas[0] in '*/':
        valor = valor * _numero(piezas) if piezas.pop(0) == '*' else valor / _numero(piezas)
    return valor


def _numero(piezas: list[str]) -> Fraction:
    if not piezas:
        raise _Incorrecta
    pieza = piezas.pop(0)
    if pieza in '+-':
        return _numero(piezas) if pieza == '+' else -_numero(piezas)
    if pieza == '(':
        valor = _suma(piezas)
        if not piezas or piezas.pop(0) != ')':
            raise _Incorrecta
        return valor
    if pieza in ')*/':
        raise _Incorrecta
    return Fraction(pieza)


def _mostrar(valor: Fraction, coma: str) -> str:
    if valor.denominator == 1:
        return str(valor.numerator)
    with localcontext() as contexto:
        contexto.prec = 12
        texto = format(Decimal(valor.numerator) / Decimal(valor.denominator), 'f')
    if '.' in texto:
        texto = texto.rstrip('0').rstrip('.')
    return texto.replace('.', coma)


# ── dicho con palabras, a la mascota ──
def _sin_tildes(texto: str) -> str:
    from ..recordatorios.entender import llano

    return llano(texto)


_PREGUNTA = re.compile(r"\W*(?:oye\W+)?(?:(?:cuanto|que) (?:es|son|da|dan|seria)|cuanto|calcula(?:me)?|saca(?:me)?)?\s*(?:el |la )?")
_MILES = re.compile(r"(?<![\d.,])[1-9]\d{0,2}(?:\.\d{3})+(?![\d.])")
_NUM = r"\d+(?:\.\d+)?"
_PALABRAS = ((r"(?<![.,\d])(\d+) mil\b", r"\g<1>000"), (r"\b(?:la )?mitad del?\b", "0.5*"), (r"\b(?:el )?doble del?\b", "2*"), (r"\b(?:el )?triple del?\b", "3*"), (r"\b(?:la )?tercera parte del?\b", "1/3*"),
             (r"\bcon (?:el |un )?(?=[\d.,]+ ?(?:%|por ?ciento) de descuento)", "-"), (r"\bde descuento\b", ""), (r"\bpor ?ciento\b", "%"), (r"\bmas\b", "+"), (r"\bmenos\b", "-"), (r"\b(?:dividido (?:por|entre|en)|entre)\b", "/"),
             (r"\bpor\b", "*"), (r"\bal cuadrado\b", "^"), (r"\b(?:propina|descuento|iva)(?: del?)?\b|\b(?:personas|amig[oa]s|partes)\b", " "), (r"\$|\bpesos\b|\b(?:el|la)\b", " "))


def pregunta(frase: str) -> str | None:
    """«cuánto es el 19% de 80.000» → «15.200». El punto separa miles y la coma, decimales."""
    from ..recordatorios.entender import llano

    texto = llano(frase)
    texto = texto[_PREGUNTA.match(texto).end():].strip(" ¿?¡!.=")
    for palabra, signo in _PALABRAS:
        texto = re.sub(palabra, signo, texto)
    texto = _MILES.sub(lambda n: n[0].replace(".", ""), texto).replace(",", ".")
    texto = re.sub(rf"({_NUM})\s*\^", r"(\1*\1)", texto)
    texto = re.sub(rf"({_NUM})\s*%\s*de\s*({_NUM})", r"(\1/100*\2)", texto)
    if final := re.fullmatch(rf"(.+?)([+-])\s*({_NUM})\s*%", texto.strip()):  # «80.000 más el 19%»
        texto = f"({final[1]})*(1{final[2]}{final[3]}/100)"
    valor = calcular(texto)
    if valor is None or not valor.lstrip("-").replace(".", "").isdigit():
        return valor
    return _bonito(Decimal(valor))


def _bonito(valor: Decimal) -> str:
    redondo = f"{valor:,.2f}".rstrip("0").rstrip(".")
    return ("más o menos " if Decimal(redondo.replace(",", "")) != valor else "") + redondo.translate(str.maketrans(",.", ".,"))


# ── medidas ──
_MEDIDAS: dict[str, tuple[str, str, str, str]] = {  # nombre dicho → (de qué, cuánto vale, singular, plural)
    dicho: (clase, vale, uno, varios) for clase, vale, uno, varios, dichos in (
        ("largo", "1", "metro", "metros", "m mts mt"), ("largo", "1000", "kilómetro", "kilómetros", "km kms k"), ("largo", "0.01", "centímetro", "centímetros", "cm cms"),
        ("largo", "0.001", "milímetro", "milímetros", "mm"), ("largo", "1609.344", "milla", "millas", "mi"), ("largo", "0.3048", "pie", "pies", "ft"),
        ("largo", "0.0254", "pulgada", "pulgadas", "in pulg"), ("largo", "0.9144", "yarda", "yardas", "yd"),
        ("peso", "1", "kilo", "kilos", "kg kgs kilogramo kilogramos"), ("peso", "0.001", "gramo", "gramos", "g gr grs"), ("peso", "0.45359237", "libra", "libras", "lb lbs"),
        ("peso", "0.028349523125", "onza", "onzas", "oz"), ("peso", "1000", "tonelada", "toneladas", "t ton"),
        ("volumen", "1", "litro", "litros", "l lt lts"), ("volumen", "0.001", "mililitro", "mililitros", "ml"), ("volumen", "3.785411784", "galón", "galones", "gal"),
        ("tiempo", "1", "segundo", "segundos", "s seg"), ("tiempo", "60", "minuto", "minutos", "min mins"), ("tiempo", "3600", "hora", "horas", "h hrs"),
        ("tiempo", "86400", "día", "días", ""), ("tiempo", "604800", "semana", "semanas", ""), ("tiempo", "31536000", "año", "años", ""),
        ("datos", "1", "byte", "bytes", ""), ("datos", "1000", "KB", "KB", "kilobytes kilobyte"), ("datos", "1000000", "MB", "MB", "mega megas megabytes megabyte"),
        ("datos", "1000000000", "GB", "GB", "giga gigas gigabytes gigabyte"), ("datos", "1000000000000", "TB", "TB", "tera teras terabytes terabyte"),
    ) for dicho in {_sin_tildes(uno), _sin_tildes(varios), *dichos.split()}}
_GRADOS = {"c": "°C", "centigrados": "°C", "celsius": "°C", "f": "°F", "fahrenheit": "°F", "farenheit": "°F"}
_U = "|".join(sorted(map(re.escape, (*_MEDIDAS, *_GRADOS)), key=len, reverse=True))
_CANTIDAD = r"(?P<n>-?\d[\d.,]*|una?|media|medio)"
_A_MEDIDA = re.compile(rf"(?:(?:cuant[oa]s? (?:es|son)|convierte|pasa|convertir|pasar|cuanto es|a cuanto equivalen?) )?{_CANTIDAD} ?(?:grados? |°|º)?(?P<de>{_U}) (?:a|en|son en|es en|cuant[oa]s son en) (?:grados? |°|º)?(?P<a>{_U})")
_CUANTAS = re.compile(rf"cuant[oa]s (?:grados )?(?P<a>{_U}) (?:son|hay en|tienen?|hacen?|es|equivalen a|caben en) (?:{_CANTIDAD} ?)?(?:grados? |°|º)?(?P<de>{_U})")


def convertir(frase: str) -> str | None:
    """«5 millas a km» → «5 millas son más o menos 8,05 kilómetros.»"""
    texto = " ".join(re.sub(r"[¿?¡!]|[.,](?=\s|$)", " ", _sin_tildes(frase)).split())
    pide = _A_MEDIDA.fullmatch(texto) or _CUANTAS.fullmatch(texto)
    if pide is None:
        return None
    dicho = pide["n"] or "1"
    n = {"un": Decimal(1), "una": Decimal(1), "media": Decimal("0.5"), "medio": Decimal("0.5")}.get(dicho)
    if n is None:
        limpio = _MILES.sub(lambda m: m[0].replace(".", ""), dicho).replace(",", ".")
        if not re.fullmatch(r"-?\d+(?:\.\d+)?", limpio) or len(limpio) > 15:
            return None
        n = Decimal(limpio)
    de, a = pide["de"], pide["a"]
    if de in _GRADOS and a in _GRADOS:
        de, a = _GRADOS[de], _GRADOS[a]
        valor = n if de == a else n * 9 / 5 + 32 if a == "°F" else (n - 32) * 5 / 9
        return f"{_bonito(n)} {de} son {_bonito(valor)} {a}."
    if de in _GRADOS or a in _GRADOS or _MEDIDAS[de][0] != _MEDIDAS[a][0]:
        return None
    valor = n * Decimal(_MEDIDAS[de][1]) / Decimal(_MEDIDAS[a][1])
    if 0 < abs(valor) < Decimal("0.01"):
        escrito = format(Decimal(f"{valor:.3g}"), "f").replace(".", ",")
    else:
        escrito = _bonito(valor)
    return f"{_bonito(n)} {_MEDIDAS[de][2 if n == 1 else 3]} {'es' if valor == 1 else 'son'} {escrito} {_MEDIDAS[a][2 if valor == 1 else 3]}."


class Cuentas:
    def __init__(self, notifications) -> None:
        self._avisos = notifications

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        if medida := convertir(frase):
            self._avisos.post_assistant(body=medida)
            return True, None
        valor = pregunta(frase)
        if valor is None:
            return False, None
        self._avisos.post_assistant(body=f"Da {valor}." if valor[-1:].isdigit() else f"{valor}.")
        return True, None
