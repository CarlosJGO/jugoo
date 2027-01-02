"""Dibuja los estados de Isaac: python3 libreto/isaac.py shell/assets/cat/keyboard/isaac [estado…]

El único en pixel art. ``ORIGINAL`` es la imagen que dio el usuario, píxel a píxel (28×33), y
idle/1 es exactamente eso. Todo se compone en una rejilla de 51×37: a 51 px de ancho, cada
píxel del dibujo es uno de la pantalla. Por eso aquí nada gira ni se escala suave: se mueve
por píxeles enteros. Una capa es un diccionario {(x, y): color}; el suelo es la fila 36.
Idea: su juego. Llora a chorros, dispara lágrimas, el D6, la trampilla, el pie de mamá.
"""
import math
from gatolib import BAJO, Gato, W

ANCHO, FILAS, ALTO = 51, 37, 262; U = W/ANCHO
COLOR = {'K': '#080000', 'P': '#E3C6C5', 'S': '#CF9C9B', 'D': '#B97371', 'L': '#9CC8CC', 'M': '#67979C', 'W': '#FFFFFF',
         'R': '#D8363A', 'r': '#96202B', 'H': '#FF8A80', 'T': '#A8693C', 't': '#74432A', 'n': '#2A1620', 'G': '#8E8796', 'g': '#5A5364', 'Y': '#FFE07A', 'C': '#DDB08C', 'c': '#B98560', 'B': '#D9E6EE'}
ORIGINAL = '''
..........KKKKKKKK..........
........KKKKKKKKKKKK........
......KKKKSSSSSSSSKKKK......
.....KKKSPPPPPPPPPPSKKK.....
....KKSPPPPPPPPPPPPPPSKK....
...KKSPPPPPPPPPPPPPPPPSKK...
..KKSPPPPPPPPPPPPPPPPPPSKK..
..KKPPPPPPPPPPPPPPPPPPPPKK..
.KKSPPPPPPPPPPPPPPPPPPPPSKK.
.KKPPPPPPPPPPPPPPPPPPPPPPKK.
KKSPPPPPPPPPPPPPPPPPPPPPPSKK
KKSPSKKKKSPPPPPPPPSKKKKSPSKK
KKSPKWWKKKPPPPPPPPKWWKKKPSKK
KKSSKWWKKKPPPPPPPPKWWKKKSSKK
KKDSKKKKKKPPKKKKPPKKKKKKSDKK
.KKSKKKKKKPKKKKKKPKKKKKKSKK.
.KKDSKKKKSPKWWWWKPSKKKKSDKK.
..KKSLLLSPPKKKKKKPPSLLLSKK..
..KKDLLLPPPPPPPPPPPPLLLDKK..
...KKMLLPPPPPPPPPPPPLLMKK...
....KKMLSPPPPPPPPPPSLMKK....
.....KKKMSPPPPPPPPSMKKK.....
......KKKKDSSSSSSDKKKK......
.......KKKKKKKKKKKKKK.......
......KKSPKKKKKKKKPSKK......
.....KKSPPSSSSSSSSPPSKK.....
.....KKSPKSPPPPPPSKPSKK.....
.....KKSPKPPPPPPPPKPSKK.....
......KKKKPPSKKSPPKKKK......
.......KKKPPPKKSPPKKK.......
........KKKPPKKSPKKK........
.........KKKKKKKKKK.........
..........KKK..KKK..........'''.strip('\n').split('\n')
LISA = ORIGINAL[:11]+'''
KKSPPPPPPPPPPPPPPPPPPPPPPSKK
KKSPPPPPPPPPPPPPPPPPPPPPPSKK
KKSSPPPPPPPPPPPPPPPPPPPPSSKK
KKDSPPPPPPPPPPPPPPPPPPPPSDKK
.KKSPPPPPPPPPPPPPPPPPPPPSKK.
.KKDPPPPPPPPPPPPPPPPPPPPDKK.
..KKSPPPPPPPPPPPPPPPPPPSKK..
..KKDPPPPPPPPPPPPPPPPPPDKK..
...KKSPPPPPPPPPPPPPPPPSKK...
....KKSSPPPPPPPPPPPPSSKK....
.....KKKDSPPPPPPPPSDKKK.....'''.strip('\n').split('\n')+ORIGINAL[22:24]        # la cabeza sin cara

# ---- capas
def dib(t, x=0, y=0):
    """Un dibujo de letras; el punto y el espacio son transparentes."""
    f = t.strip('\n').split('\n') if isinstance(t, str) else t
    return {(x+i, y+j): c for j, l in enumerate(f) for i, c in enumerate(l) if c not in '. '}
def mueve(d, x=0, y=0): return {(i+x, j+y): c for (i, j), c in d.items()}
def une(*ds):
    r = {}
    for d in ds: r.update(d or {})
    return r
def refleja(d, eje=50): return {(eje-i, j): c for (i, j), c in d.items()}      # Isaac va centrado en 24.5: eje 49
def borde(d, c='K'): return une({(i+a, j+b): c for i, j in d for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))}, d)
def hasta(d, fila): return {p: c for p, c in d.items() if p[1] <= fila}
def linea(x0, y0, x1, y1, w=3, c='P'):
    n = max(abs(x1-x0), abs(y1-y0), 1); r = {}
    for k in range(n+1):
        x, y = round(x0+(x1-x0)*k/n), round(y0+(y1-y0)*k/n)
        for a in range(w):
            for b in range(w): r[x+a-w//2, y+b-w//2] = c
    return r
def caja(x, y, w, h, c): return {(x+i, y+j): c for i in range(w) for j in range(h)}
def aplasta(d, sx, sy, cx=24.5, suelo=36):
    """Aplastar y estirar desde el suelo, por vecino más próximo: sigue siendo pixel art."""
    xs, ys = [p[0] for p in d], [p[1] for p in d]; r = {}
    for j in range(round(suelo-(suelo-min(ys)+1)*sy)-1, suelo+1):
        for i in range(int(cx-(cx-min(xs)+1)*sx)-1, int(cx+(max(xs)-cx+1)*sx)+2):
            c = d.get((round(cx+(i-cx)/sx), suelo-int((suelo-j+.5)/sy)))
            if c: r[i, j] = c
    return r

# ---- la cara: ojos de 6×6 en (4, 11) y (18, 11), boca de 8 en (10, 14)
OJOS = {'calma': 'SKKKKS\nKWWKKK\nKWWKKK\nKKKKKK\nKKKKKK\nSKKKKS', 'derecha': 'SKKKKS\nKKKWWK\nKKKWWK\nKKKKKK\nKKKKKK\nSKKKKS', 'arriba': 'SKWWKS\nKKWWKK\nKKKKKK\nKKKKKK\nKKKKKK\nSKKKKS',
        'abajo': 'SKKKKS\nKKKKKK\nKKKKKK\nKKWWKK\nKKWWKK\nSKKKKS', 'cerrado': '......\n......\nK....K\nKK..KK\n.KKKK.\n......', 'feliz': '......\n.KKKK.\nKKKKKK\nKK..KK\nK....K\n......',
        'medio': '......\n......\nKKKKKK\nKWWKKK\nKKKKKK\nSKKKKS', 'grande': 'KKKKKK\nKWWWKK\nKWWWKK\nKWWKKK\nKKKKWK\nKKKKKK'}
APRETADO = 'KK....\n.KKK..\n...KKK\n...KKK\n.KKK..\nKK....'
BOCAS = {'normal': '..KKKK..\n.KKKKKK.\n.KWWWWK.\n.KKKKKK.', 'abierta': '.KKKKKK.\nKKWWWWKK\nKrrrrrrK\nKrRRRRrK\nKKRRRRKK\n.KKKKKK.', 'feliz': '........\nK......K\nKKKKKKKK\n.KWWWWK.\n..KKKK..',
         'w': '........\n........\nKK....KK\n.KKKKKK.', 'o': '..KKKK..\n..KrrK..\n..KrrK..\n..KKKK..', 'plana': '........\n........\n.KKKKKK.', 'dientes': '.KKKKKK.\nKWKWWKWK\nKWKWWKWK\n.KKKKKK.'}
LLANTO = {0: '', 1: 'SLLLS\n.LLL.\n.MLL.\n..MLS\n....M', 2: 'LLLLL\nLWLLL\nLWLLM\n.MLLL\n...ML', 3: 'LLLLL\nLLLWL\nLLLWM\n.MLWL\n...ML'}
def cabeza(ojo='calma', boca='normal', llanto=1, rubor=False, dx=0):
    """Sin mover: esquina en 0,0. ``dx`` corre la cara (mira hacia un lado)."""
    o = [dib(APRETADO, 4, 11), refleja(dib(APRETADO, 4, 11), 27)] if ojo == 'apretado' else [dib(OJOS[ojo], 4, 11), dib(OJOS[ojo], 18, 11)]
    ll = dib(LLANTO[llanto], 4, 17) if llanto else {}
    if dx: ll = {p: c for p, c in ll.items() if p[1] < 20}
    col = une(caja(4, 18, 3, 2, 'S'), caja(21, 18, 3, 2, 'S')) if rubor else {}
    base = dib(LISA); cara = une(col, *o, ll, refleja(ll, 27), dib(BOCAS[boca], 10, 14))
    return une(base, {p: c for p, c in mueve(cara, dx).items() if base.get(p, 'K') != 'K'})
PIE = dib(ORIGINAL[23:], 0, 23)                 # el cuerpo de pie, con sus brazos
SINBRAZOS = dib('''
.......KKKKKKKKKKKKKK.......
.........KKKKKKKKKK.........
........KKSSSSSSSSKK........
........KKSPPPPPPSKK........
........KKPPPPPPPPKK........
........KKPPSKKSPPKK........
........KKPPPKKSPPKK........
........KKKPPKKSPKKK........
.........KKKKKKKKKK.........
..........KKK..KKK..........''', 0, 23)
SENTADO = dib('''
.......KKKKKKKKKKKKKK.......
.....KKKPSSSSSSSSSSPKKK.....
....KKPPPPKSPPPPSKPPPPKK....
....KKPPPPKKKKKKKKPPPPKK....
.....KKKKKK......KKKKKK.....''', 0, 23)          # la cabeza baja 5: acaba en la misma fila 32
def brazo(lado, pose):
    """Sale del hombro y se pinta detrás de la cabeza: arriba, saluda (abierto) o fuera (en cruz)."""
    d = {'arriba': une(linea(7, 25, 2, 21), linea(2, 21, -1, 16)), 'saluda': une(linea(7, 25, 2, 24), linea(2, 24, -2, 21)), 'fuera': linea(7, 26, -1, 26), 'alto': une(linea(7, 25, 2, 19), linea(2, 19, 0, 11))}[pose]
    d = borde(d); return d if lado < 0 else refleja(d, 27)
def isaac(x=0, y=0, cuerpo='pie', izq=None, der=None, sube=0, **p):
    """En su sitio, de pie en el suelo. ``x, y`` lo mueven entero; ``sube`` solo la cabeza."""
    b = PIE if not (izq or der) else une(SINBRAZOS, {q: c for q, c in PIE.items() if (q[0] < 9 and not izq) or (q[0] > 18 and not der)})
    if cuerpo == 'sentado': b = mueve(SENTADO, 0, 5)
    if cuerpo is None: b = {}
    s = 5+sube if cuerpo == 'sentado' else sube
    return mueve(une(b, mueve(une(izq and brazo(-1, izq), der and brazo(1, der)), 0, s), mueve(cabeza(**p), 0, s)), 11+x, 4+y)

# ---- cosas del juego
GOTA = '.KKK.\nKLWLK\nKWLLK\nKMLLK\n.KKK.'
CHAPOTEO = '..L.....L..\nL...K.K...L\n.K.KLKLK.K.\n.KLKLWLKLK.\nKMLLLLLLLMK'
CHARCO = '..KKKKKKKKK..\nKKLWWLLLLLLKK\n.KKKKKKKKKKK.'
CORAZON = '..KKK.KKK..\n.KRRRKRRRK.\nKRHHRRRRRRK\nKRHRRRRRRRK\nKRRRRRRRRrK\n.KRRRRRRrK.\n..KRRRRrK..\n...KRRrK...\n....KrK....\n.....K.....'
MINI = '.KK.KK.\nKRRKRRK\nKRHRRRK\n.KRRRK.\n..KRK..\n...K...'
def gota(x, y): return dib(GOTA, x, y)
def mosca(x, y, ala=0):
    return dib(('BB...BB\nBBBKBBB\n.KGGGK.\n.KRGRK.\n..KgK..', '.......\n..KKK..\nBBGGGBB\nBBRGRBB\nB.KgK.B')[ala % 2], x, y)
def rayos(x, y, r, paso=0, c='Y'):
    d = {}
    for k in range(12):
        a = math.tau*(k+paso/2)/12
        for q in range(r, r+(5 if k % 2 else 3)): d[round(x+q*math.cos(a)*1.25), round(y+q*math.sin(a))] = c
    return d
PIPAS = {1: ((4, 4),), 2: ((1, 1), (7, 7)), 3: ((1, 7), (4, 4), (7, 1)), 4: ((1, 1), (7, 1), (1, 7), (7, 7)), 5: ((1, 1), (7, 1), (1, 7), (7, 7), (4, 4)), 6: ((1, 1), (7, 1), (1, 4), (7, 4), (1, 7), (7, 7))}
def d6(x, y, n):
    """El dado de frente (n = 1…6) o, si ``n`` son dos caras, a medio girar."""
    if isinstance(n, int): return une(borde(caja(x+1, y+1, 10, 10, 'R')), caja(x+1, y+1, 10, 1, 'H'), caja(x+1, y+10, 10, 1, 'r'), *[caja(x+1+a, y+1+b, 2, 2, 'W') for a, b in PIPAS[n]])
    i, d = n; p = lambda n, x0, c: {(x0+round(a*.55)+0, y+2+b+q): c for a, b in PIPAS[n] for q in (0, 1)}
    return une(borde(une(caja(x, y+1, 6, 10, 'r'), caja(x+6, y+1, 6, 10, 'R'), caja(x+2, y, 8, 1, 'H'))), p(i, x+1, 'P'), p(d, x+7, 'W'))
def trampilla(abre):
    """En el suelo. 0 cerrada, 1 entornada, 2 abierta: (lo de detrás, el canto de delante)."""
    canto = une(borde(caja(7, 35, 37, 1, 'T')), caja(7, 36, 37, 1, 't'))
    if not abre: return {}, une(borde(caja(8, 33, 35, 3, 'T')), {(i, j): 't' for i in (14, 21, 29, 36) for j in range(33, 36)}, caja(23, 33, 5, 1, 'G'), caja(7, 36, 37, 1, 't'))
    h = (0, 5, 14)[abre]; tapa = une(borde(caja(8, 33-h, 35, h, 'T')), {(i, j): 't' for i in (14, 21, 29, 36) for j in range(33-h, 33)}, caja(8, 33-h+h//3, 35, 1, 't'), caja(8, 33-h+2*h//3, 35, 1, 't') if h > 6 else {})
    return une(tapa, borde(caja(7, 33, 37, 3, 'n'))), canto
def mano(x, y):
    """La que acaricia, con los dedos hacia abajo; ``y`` es la yema."""
    return une(borde(caja(x-3, y-60, 8, 50, 'G')), borde(une(caja(x-5, y-11, 12, 7, 'C'), *[caja(x-5+k*3, y-6, 3, 5+(k in (1, 2)), 'C') for k in range(4)], caja(x+7, y-9, 3, 4, 'C'))),
               {(x-6+k*3+1-1, y-j): 'c' for k in (1, 2, 3) for j in range(1, 6)}, caja(x-5, y-12, 12, 1, 'K'))
def pie_mama(y):
    """El pie de mamá, que cae del cielo; ``y`` es la fila de la suela."""
    pierna = une(borde(caja(15, y-60, 15, 50, 'C')), caja(15, y-60, 3, 50, 'c'), caja(26, y-60, 1, 46, 'W'))
    zapato = borde(une(caja(12, y-11, 20, 8, 'R'), caja(12, y-3, 8, 3, 'r'), caja(30, y-8, 6, 6, 'R'), caja(36, y-6, 4, 4, 'R'), caja(24, y-3, 17, 2, 'R'), caja(22, y-1, 19, 1, 'r')))
    return une(pierna, zapato, caja(17, y-12, 11, 3, 'C'), caja(33, y-7, 3, 1, 'H'), caja(14, y-9, 1, 4, 'H'))

def rects(d):
    """Cada color en un solo trazo, juntando píxeles iguales en rectángulos."""
    r, quedan = {}, dict(d)
    for i, j in sorted(quedan, key=lambda p: (p[1], p[0])):
        c = quedan.get((i, j))
        if not c: continue
        w = 1
        while quedan.get((i+w, j)) == c: w += 1
        h = 1
        while all(quedan.get((i+k, j+h)) == c for k in range(w)): h += 1
        for a in range(w):
            for b in range(h): del quedan[i+a, j+b]
        r.setdefault(c, []).append((i, j, w, h))
    return r
def pinta(d, alto=ALTO, filas=FILAS):
    d = {p: c for p, c in d.items() if 0 <= p[0] < ANCHO and 0 <= p[1] < filas}; y0 = ALTO-FILAS*U
    q = lambda l: ''.join(f'M{i*U:.2f} {y0+j*U:.2f}h{w*U:.2f}v{h*U:.2f}h{-w*U:.2f}z' for i, j, w, h in l)
    trazo = lambda l, c: f'<path d="{q(l)}" fill="{c}" stroke="{c}" stroke-width=".9"/>'      # el filo tapa las costuras cuando la barra no va a 51 px
    fondo = trazo(rects(dict.fromkeys(d, 'K')).get('K', []), COLOR['S'])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{alto}" viewBox="0 0 {W} {alto}">{fondo}'+''.join(trazo(l, COLOR[c]) for c, l in rects(d).items())+'</svg>\n')

def zarpa(x, y):
    """La mano de mamá, para el workspace scratch (``zarpazo.py``): píxeles de 4, y cada uña donde se abre un rasgón."""
    d = caja(-12, 24, 25, 16, 'C')
    for a, alto in ((-12, 7), (-5, 2), (1, 0), (8, 5)): d.update(une(caja(a, alto+8, 5, 32, 'C'), caja(a+4, alto+10, 1, 18, 'c'), caja(a, alto+18, 4, 1, 'c')))
    d = une(d, caja(-7, 38, 14, 160, 'C'), caja(4, 40, 3, 158, 'c'), caja(-10, 34, 18, 1, 'c'), caja(-8, 29, 13, 1, 'c')); k = borde(d)
    for a, alto in ((-12, 7), (-5, 2), (1, 0), (8, 5)):
        k.update(borde(une(caja(a+2, alto, 1, 2, 'R'), caja(a+1, alto+2, 3, 2, 'R'), caja(a, alto+4, 5, 6, 'R'), caja(a+1, alto+3, 1, 5, 'H'), caja(a+4, alto+5, 1, 5, 'r'))))
    k.update(borde(caja(-8, 54, 16, 5, 'W'))); k.update(caja(-8, 57, 16, 2, 'B'))      # el puño del vestido
    k.update(borde(caja(-9, 60, 18, 138, 'M'))); k.update({(i, j): 'L' for j in range(63, 196, 7) for i in range(-7+(j//7 % 2)*2, 8, 4)}); k.update(caja(6, 60, 3, 138, 'g'))
    q = lambda l: ''.join(f'M{x+i*4} {y+j*4}h{w*4}v{h*4}h{-w*4}z' for i, j, w, h in l)
    return ''.join(f'<path d="{q(l)}" fill="{COLOR[c]}" stroke="{COLOR[c]}" stroke-width=".9"/>' for c, l in rects(k).items())

class Isaac(Gato):
    movido = dict.fromkeys(('idle', 'pensar', 'caminar', 'caricia', 'bailar', 'saludar'))      # pixel art: todo por cuadros, que suave se estropea
    inclina, recorre = 3, 1.5           # las lágrimas caen desde la mejilla: más recorrido que unas patas

    # ---- teclear: cada tecla es una lágrima de su ojo. En alto cuelga de la mejilla; abajo, revienta
    def capas(self):
        gotas, charcos = gota(13, 32), dib(CHAPOTEO, 9, 32)
        return {'cuerpo': isaac(ojo='abajo'), 'frenesi': isaac(ojo='apretado', boca='abierta', llanto=2, izq='saluda', der='saluda'),
                'izquierda': charcos, 'derecha': refleja(charcos, 49), 'izquierda-1': mueve(gotas, 0, -2), 'derecha-1': mueve(refleja(gotas, 49), 0, -2)}
    def hablando(self):                 # gimotea: cada sílaba, una lágrima
        q = lambda **p: pinta(isaac(**p), ALTO+BAJO, FILAS+13)
        return [q(), q(boca='o', llanto=2), q(boca='abierta', llanto=3), q(boca='plana', llanto=2, dx=-1), q(boca='dientes', llanto=3, dx=1), q(ojo='apretado', boca='abierta', llanto=2, sube=-1)]
    def patas(self): return {n: pinta(d, ALTO+BAJO, FILAS+13) for n, d in self.capas().items()}
    def teclear(self):                  # de respaldo: lo mismo en dos cuadros
        c = self.capas(); sube = lambda d, s: mueve(d, 2*s, -8)
        return [pinta(une(c['cuerpo'], c['izquierda'], sube(c['derecha-1'], 1)), ALTO+BAJO, FILAS+13), pinta(une(c['cuerpo'], c['derecha'], sube(c['izquierda-1'], -1)), ALTO+BAJO, FILAS+13)]

    # ---- estados
    def idle(self):                     # le ronda una mosca, se le posa en la calva y rompe a llorar
        q = lambda *c, **p: pinta(une(isaac(**p), *c))
        return {1: q(), 2: q(mosca(1, 6, 0), ojo='calma', boca='plana'), 3: q(mosca(41, 3, 1), ojo='derecha', boca='plana'), 4: q(mosca(22, 0, 1), ojo='arriba', boca='o'),
                5: q(mosca(22, 0, 1), ojo='apretado', boca='abierta', llanto=2), 6: q(mosca(43, 0, 0), dib(CHARCO, 3, 34), refleja(dib(CHARCO, 3, 34), 49), ojo='apretado', boca='abierta', llanto=3), 7: q(ojo='cerrado')}
    def saludar(self):                  # sale de la trampilla de un salto y saluda
        a0, b0 = trampilla(0); a1, b1 = trampilla(1); a2, b2 = trampilla(2)
        h = lambda pose, **p: pinta(isaac(der=pose, llanto=0, rubor=True, **p))
        return [pinta(b0), pinta(une(a1, hasta(isaac(y=24, ojo='arriba', cuerpo=None), 34), caja(10, 27, 31, 1, 'T'), b1)), pinta(une(a2, hasta(isaac(y=14, ojo='grande', boca='o'), 34), b2)),
                pinta(une(a2, hasta(isaac(y=-3, ojo='feliz', boca='abierta', izq='saluda', der='saluda'), 34), b2)), h('arriba', ojo='grande', boca='feliz'), h('saluda', ojo='feliz', boca='feliz'), h('arriba', ojo='feliz', boca='feliz'), h('saluda', ojo='feliz', boca='feliz')]
    def despedir(self):                 # dice adiós, salta por la trampilla y queda la mosca sobre la tapa
        a2, b2 = trampilla(2); a1, b1 = trampilla(1); _, b0 = trampilla(0)
        cae = lambda y, **p: pinta(une(a2, hasta(isaac(y=y, **p), 34), b2))
        return [pinta(isaac(der='arriba', ojo='calma', boca='w')), pinta(isaac(der='saluda', ojo='feliz', boca='feliz')), cae(-4, izq='saluda', der='saluda', ojo='grande', boca='o'),
                cae(11, izq='alto', der='alto', ojo='arriba', boca='abierta'), cae(22, cuerpo=None, ojo='cerrado', boca='w'), pinta(une(a1, b1, mosca(34, 14, 0))), pinta(une(b0, mosca(22, 27, 1)))]
    def pensar(self):                   # bucle: sentado, tira el D6 una y otra vez; nunca le gusta lo que sale
        caras = (1, 5, 3, 6); alto = (6, 0, 6, 0)
        def q(i):
            n = caras[i//2]; dado = d6(19, 2, n) if i % 2 == 0 else d6(19, 1, (n, caras[(i//2+1) % 4]))
            x = (0, 6, 0, -6)[i//2] if i % 2 else 0
            return pinta(une(isaac(y=0, cuerpo='sentado', sube=1-i % 2, ojo='arriba' if i % 2 else ('calma', 'medio', 'derecha', 'cerrado')[i//2], boca='o' if i % 2 else ('plana', 'normal', 'w', 'plana')[i//2]), mueve(dado, x)))
        return [q(i) for i in range(8)]
    def caricia(self):                  # lo consuelan: deja de llorar y levanta el corazón como un objeto recién cogido
        coge = lambda paso, *c, **p: pinta(une(rayos(24, 7, 11, paso), isaac(y=7, izq='alto', der='alto', llanto=0, rubor=True, **p), dib(CORAZON, 19, 1 if paso else 2), *c))
        baja = lambda s, sx, **p: aplasta(isaac(**p), sx, s)
        return [pinta(une(baja(.94, 1, ojo='arriba'), mano(24, 7))), pinta(une(baja(.72, 1.14, ojo='cerrado', boca='w', llanto=0), mano(24, 14))), pinta(une(baja(.84, 1.08, ojo='feliz', boca='w', llanto=0, rubor=True), mano(28, 10))),
                coge(0, ojo='grande', boca='o'), coge(1, dib(MINI, 2, 8), ojo='feliz', boca='feliz'), coge(0, dib(MINI, 42, 5), dib(MINI, 1, 2), ojo='feliz', boca='abierta')]
    def anda(self, i, **p):
        """De lado, hacia la derecha: la cara corrida y las piernas en tijera. Medio paso cada 4 cuadros."""
        f = i % 4; s = 1 if i < 4 else -1; tijera = (5, 3, 0, -3)[f]*s; salta = (0, 1, 0, -1)[f]
        def pierna(dx, alza, c): return borde(une(linea(13, 27, 13+dx, 31-alza, 3, c), caja(12+dx, 31-alza, 5, 1, c)))
        lejos, cerca = pierna(-tijera, 2 if f in (2, 3) and s < 0 else 0, 'S'), pierna(tijera, 2 if f in (2, 3) and s > 0 else 0, 'P')
        tronco = dib('KKKKKKKKKK\nKKSPPPPPKK\nKSSPPPPPPK\nKSSPPPPPPK\nKKSPPPPPKK', 9, 23); mano_ = linea(13, 25, 13-round(tijera*.6), 27, 2, 'S')
        return mueve(une(lejos, tronco, cerca, mano_, mueve(cabeza(dx=2, **p), 0, salta)), 8, 4)
    def caminar(self):                  # corre disparando lágrimas, una por paso
        def q(i):
            f = i % 4; bala = [gota(36, 15), gota(41, 17), gota(45, 21), {}][f]; revienta = dib('L.K.L\n.LWL.\nK.L.K', 45, 27) if f == 3 else {}
            return pinta(une(self.anda(i, ojo='derecha', boca='abierta' if f == 0 else 'normal', llanto=(2, 3)[i % 2]), bala, revienta))
        return [q(i) for i in range(8)]
    def transformar(self):              # mira arriba, el pie de mamá lo aplasta… y sale corriendo del pisotón
        golpe = une(*[linea(24+s*a, 36-b, 24+s*(a+4), 36-c, 1, 'Y') for s in (-1, 1) for a, b, c in ((19, 1, 3), (18, 6, 10))])
        return [pinta(une(aplasta(isaac(ojo='arriba', boca='abierta'), 1.06, .82), pie_mama(5))), pinta(une(golpe, dib(CHAPOTEO, 1, 32), dib(CHAPOTEO, 39, 32), pie_mama(36))),
                pinta(aplasta(self.anda(0, ojo='grande', boca='dientes', llanto=2), 1.22, .62, 22))]
    def bailar(self):                   # tres moscas en órbita, y en el golpe fuerte llora como un aspersor
        def q(i):
            golpe = i % 2 == 0; fuerte = i in (2, 6); d = (-1, 0, 0, 0, 1, 0, 0, 0)[i]; atras, delante = {}, {}
            for k in range(3):
                a = math.tau*(k/3+i/24); m = mosca(round(21+20*math.cos(a)), round(5+5*math.sin(a)), i+k); (delante if math.sin(a) > 0 else atras).update(m)
            gotas = une(*[f(gota(x, y)) for f in (lambda g: g, lambda g: refleja(g, 49)) for x, y in ((2, 16), (6, 26))]) if fuerte else {}
            if golpe: c = isaac(x=d*2, y=-1, izq='alto' if fuerte or d < 0 else 'saluda', der='alto' if fuerte or d > 0 else 'saluda', ojo='apretado' if fuerte else 'feliz', boca='abierta' if fuerte else 'feliz', llanto=(2 if i == 2 else 3) if fuerte else 0, rubor=not fuerte)
            else: c = aplasta(isaac(x=0, ojo='cerrado', boca='w', llanto=1), 1.06, .86)
            return pinta(une(atras, c, gotas, delante))
        return [q(i) for i in range(8)]

if __name__ == '__main__':
    assert cabeza() == dib(ORIGINAL[:24]) and isaac() == dib(ORIGINAL, 11, 4), 'idle/1 tiene que ser la imagen original'
    Isaac.principal()
