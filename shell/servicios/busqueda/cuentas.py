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
