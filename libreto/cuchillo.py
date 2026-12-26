"""El cuchillo de mamá (``cuchillo.png``, del usuario): un sprite de 11×28 ampliado e inclinado 35°.

    python3 libreto/cuchillo.py shell/assets/cursors/cuchillo

Los píxeles salen de ``cursorlib.py pixeles libreto/cuchillo.png 35``. Aquí se
dibuja de pie y cada forma lo inclina, lo gira o lo mancha.
"""
import sys

from cursorlib import (AYUDA, COLORES, ENLACE, LUPA_MAS, LUPA_MENOS, MAS, MENU, PROHIBIDO, U,
                       centro, contorno, generar)

C = COLORES | {'W': '#d2cfd0', 'L': '#b9b8b8', 'S': '#999898', 'M': '#7d7c7c', 'd': '#4f413c', 'm': '#68564c', 'n': '#5c4e48'}
CUCHILLO = '''
........KK.
.......KKKK
......KKLKK
.....KKLLKK
....KKLMLKK
....KKLMLKK
...KKLMSLKK
...KKLMSLKK
..KKLMLSLKK
..KKLMLSLKK
.KKLMSLSLKK
.KKLMSLSLKK
.KKLKSLSLKK
.KKLKSLSLKK
KKLKMSLSLKK
KKLKMSLSLKK
KKLKMSLSLKK
KKLKMSLSLKK
KKLKMSLSLKK
KKKKKKKKKKK
.KKKKKKKKK.
...KKdmnKK.
...KKdmnKK.
...KKdmnKK.
...KKdmnKK.
...KKdnnKK.
....KKKKK..
.....KKK...'''.split()
PUNTA = (9, 0)

# Señala con la hoja manchada: hay algo que pulsar.
def _sangre(filas):
    nuevo = []
    for j, f in enumerate(filas):
        corte = 8 - j * .12 if j < 14 else 0     # la mancha se estrecha hacia el mango
        nuevo.append(''.join({'L': 'R', 'S': 'R', 'M': 'r'}.get(l, l) if i <= corte + .5 and j < 12 or j < 7 else l for i, l in enumerate(f)))
    return nuevo
MANCHADO = _sangre(CUCHILLO)

# Hoja de dos puntas con el mango en medio: estirar en dos direcciones.
_media = '''
.....K.....
....KWK....
...KWLSK...
..KWLLSMK..
.KWLLLSMMK.
KWLLLLSMMMK
KKKKLLSKKKK
...KLLSK...
...KLLSK...
...KKKKK...
...KdmnK...
...KdmnK...
...KdmnK...'''.split()
DOBLE = _media + _media[-1:] + _media[::-1]
TOPE = ['KKK'] + ['KLK'] * 19 + ['KKK']

# Un cuchillo tan fino que cabe entre dos letras.
TEXTO = '''
..K..
.KWK.
.KLK.
.KLK.
.KLK.
.KLK.
.KLK.
.KLK.
.KLK.
.KLK.
.KLK.
.KLK.
.KLK.
.KSK.
KKKKK
KdmnK
KKKKK
.KmK.
.KmK.
.KnK.
.KKK.'''.split()
HOJITA = ['.K.', 'KWK', 'KLK', 'KLK', 'KLK', 'KSK', 'KSK', 'KKK']
CELDA = contorno(['...LLS...'] * 3 + ['LLLLLLLLS'] * 2 + ['SSSSSSSSM'] + ['...LLS...'] * 3)
MEDIO = 16.5        # casi todos los dibujos miden impar: centrados aquí caen justo en los píxeles
CHARCO = ['....KKKKKKK....', '..KKRRRRRRRKK..', '.KRRRRRRRRRRRK.', '..KKrrrrrrrKK..', '....KKKKKKK....']


def cuchillo(l, filas=CUCHILLO):
    l.sprite(filas, 7.6, 1, -35, ancla=PUNTA, colores=C)

def con(insignia, x=25.5, y=6.5):
    """El cuchillo normal y, a la derecha de la punta, la insignia."""
    def dibujar(l):
        cuchillo(l)
        ancho, alto = centro(insignia)
        l.sprite(insignia, int(x - ancho), int(y - alto))   # a píxel entero: si no, se emborrona
    return [dibujar]

def pulsar(l):
    cuchillo(l, MANCHADO)

def girando(k, n, x=U / 2, y=U / 2, escala=1):
    return lambda l: l.sprite(CUCHILLO, x, y, 360 * k / n, escala, centro(CUCHILLO), C)

def esperando(k, n):
    def dibujar(l):
        cuchillo(l); girando(k, n, 25, 7, .44)(l)
    return dibujar

def doble(giro, tope=False):
    def dibujar(l):
        l.sprite(DOBLE, MEDIO, MEDIO, giro, ancla=centro(DOBLE), colores=C)
        if tope:
            l.sprite(TOPE, MEDIO, MEDIO, giro + 90, ancla=centro(TOPE), colores=C)
    return [dibujar]

def mover(l):
    for giro in (0, 90):
        l.sprite(DOBLE, MEDIO, MEDIO, giro, ancla=centro(DOBLE), colores=C)
    l.sprite(['KdmnK'] * 5, MEDIO, MEDIO, ancla=(2.5, 2.5), colores=C)

def mira(l):
    for giro in range(0, 360, 90):
        l.sprite(HOJITA, MEDIO, MEDIO, giro, ancla=(1.5, -2.5), colores=C)

def agarrar(l):
    l.sprite(CUCHILLO, MEDIO, 16, 180, ancla=centro(CUCHILLO), colores=C)

def agarrado(l):
    l.sprite(CHARCO, MEDIO, 27.5, ancla=centro(CHARCO))
    l.sprite(CUCHILLO, MEDIO, 20, 180, ancla=centro(CUCHILLO), colores=C, hasta=27)

CLIC, CENTRO = (7.6, 1.4), (MEDIO, MEDIO)
FORMAS = {
    'default': (CLIC, [cuchillo], 0),
    'pointer': (CLIC, [pulsar], 0),
    'text': (CENTRO, [lambda l: l.sprite(TEXTO, MEDIO, MEDIO, ancla=centro(TEXTO), colores=C)], 0),
    'vertical-text': (CENTRO, [lambda l: l.sprite(TEXTO, MEDIO, MEDIO, 90, ancla=centro(TEXTO), colores=C)], 0),
    'wait': (CENTRO, [girando(k, 12) for k in range(12)], 50),
    'progress': (CLIC, [esperando(k, 12) for k in range(12)], 50),
    'help': (CLIC, con(AYUDA), 0),
    'context-menu': (CLIC, con(MENU), 0),
    'copy': (CLIC, con(MAS), 0),
    'alias': (CLIC, con(ENLACE), 0),
    'not-allowed': (CLIC, con(PROHIBIDO), 0),
    'zoom-in': (CLIC, con(LUPA_MAS), 0),
    'zoom-out': (CLIC, con(LUPA_MENOS), 0),
    'crosshair': (CENTRO, [mira], 0),
    'cell': (CENTRO, [lambda l: l.sprite(CELDA, MEDIO, MEDIO, ancla=centro(CELDA), colores=C)], 0),
    'grab': (CENTRO, [agarrar], 0),
    'grabbing': (CENTRO, [agarrado], 0),
    'move': (CENTRO, [mover], 0),
    'ns-resize': (CENTRO, doble(0), 0),
    'ew-resize': (CENTRO, doble(90), 0),
    'nwse-resize': (CENTRO, doble(-45), 0),
    'nesw-resize': (CENTRO, doble(45), 0),
    'row-resize': (CENTRO, doble(0, True), 0),
    'col-resize': (CENTRO, doble(90, True), 0),
}

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    generar(sys.argv[1], 'Cuchillo', 'El cuchillo de mama', FORMAS)
