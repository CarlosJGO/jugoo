"""Dibuja los estados de los pulpitos: python3 libreto/pulpitos.py shell/assets/cat/keyboard/pulpitos [estado…]

Dos pulpitos de ganchillo, hermano (azul) y hermana (rosa), de una foto de los llaveros del usuario. Sin
original en SVG: se dibuja todo, punto a punto.
Idea: salieron del mismo ovillo y una hebra todavía los une. Se quieren a golpes: lo que le pasa a uno, le tira
al otro. Los ojos son cuentas cosidas, así que no parpadean: se descuelgan. No tienen manos: cada uno es una
pata entera (``enteras``). Cada estado va por piezas, a mano, y sus cuadros son fotos de ellas.
"""
import math, re
from gatolib import BAJO, PASO, C, G, Gato, P, Pieza, capas, corazon, dentro, entre, foto, grupo, mano, onda, suave, sube, tramo

HILO = '#17131A'                        # el negro de las cuentas y de las bocas bordadas
#        contorno   hueco      sombra     lana       luz        brillo
AZUL = ('#17353F', '#3F7F92', '#5FA3B5', '#84C4D2', '#A6DDE7', '#DDF6FA')
ROSA = ('#4C1730', '#B8487A', '#DD6E9B', '#F593B8', '#FFB4CF', '#FFE3EE')
EL, ELLA = 0, 1
LANA, CX = (AZUL, ROSA), (94, 266)      # él a la izquierda, ella a la derecha; cada uno se dibuja con el suelo en 0,0
MIRA = (3, 35)                          # hacia dónde mira cada uno en reposo, en grados: ella, a otra parte
BLANCO, ORO, PLATA, PLATA2 = '#FFFFFF', '#FFD75E', '#D5DCE4', '#8893A1'

# ---- la lana: vueltas de punto bajo sobre una campana; cada punto, un grano inclinado
VUELTAS = [(-161, 24), (-150, 42), (-138, 55), (-126, 64), (-114, 70), (-102, 74), (-90, 76), (-78, 76), (-66, 73), (-55, 67)]      # (altura, radio)
def granos(l, c):
    """[(x, y, medio ancho, luz de 0 a 1)…] -> los puntos, por tonos."""
    d = lambda q, a=1, b=0: ' '.join(f'M{x-w*a:.1f} {y+2.4*a-b:.1f} L{x+w*a:.1f} {y-2.4*a-b:.1f}' for x, y, w, _ in q)
    s, m, z = [q for q in l if q[3] < .42], [q for q in l if .42 <= q[3] < .8], [q for q in l if q[3] >= .8]
    return ''.join(P(d(q), s=t, w=8.6) for q, t in ((s, c[2]), (m, c[3]), (z, c[4])) if q)+P(d(z, .6, 1.8), s=c[5], w=2.4)
def campana(c, desde=0):
    """El cuerpo desde la vuelta ``desde``: a medio tejer (o destejer) se le ve la boca del punto."""
    v = VUELTAS[desde:]; borde = []
    for (y, r), (_, s) in zip(v[::-1], v[::-1][1:]+[(0, v[0][1]*.55 if desde == 0 else v[0][1])]): borde.append((r+4.5, y, (r+s)/2, y-6))
    y0, r0 = VUELTAS[-1]; d = f'M{-r0} {y0+8} '+' '.join(f'Q{-a:.1f} {b} {-e:.1f} {f}' for a, b, e, f in borde)
    x, y = borde[-1][2:]; d += f' Q0 {y-(9 if desde == 0 else -5)} {x:.1f} {y} '+' '.join(f'Q{a:.1f} {b} {e:.1f} {f+12 if k < len(borde)-1 else y0+8}' for k, (a, b, e, f) in enumerate(((a, b, borde[len(borde)-2-k][2] if k < len(borde)-1 else r0, f) for k, (a, b, _, f) in enumerate(borde[::-1]))))+' Z'
    l = []
    for i, (y, r) in enumerate(VUELTAS):
        if i < desde: continue
        paso = max(11.5, math.degrees(13/r)); n = int(76/paso)+1
        for k in range(-n, n+1):
            t = (k+.5*(i % 2))*paso
            if abs(t) > 77: continue
            a = math.radians(t); l.append((r*math.sin(a), y, r*math.radians(paso)*math.cos(a)*.3, .5*math.cos(a+.5)+.55*(1-(y+161)/125)+.12))
    return P(d, c[1], c[0], 7)+granos(l, c)+(C(0, v[0][0]-7, v[0][1]*.92, 6, c[0]) if desde else '')
def lobulo(x0, y0, x1, y1, w, c, tono=0):
    """Una onda del volante, de la cintura (x0, y0) a la punta (x1, y1): estrecha arriba e hinchada abajo."""
    a = w*.5; h = y1-y0; d = f'M{x0-a:.1f} {y0:.1f} C{x0-a:.1f} {y0+h*.3:.1f} {x1-w:.1f} {y0+h*.32:.1f} {x1-w:.1f} {y1-h*.32:.1f} C{x1-w:.1f} {y1+h*.1:.1f} {x1+w:.1f} {y1+h*.1:.1f} {x1+w:.1f} {y1-h*.32:.1f} C{x1+w:.1f} {y0+h*.32:.1f} {x0+a:.1f} {y0+h*.3:.1f} {x0+a:.1f} {y0:.1f} Z'
    l = []; n = max(2, round(h/11))
    for i in range(n):
        t = (i+.45)/n; u = min(1, t*1.5); x, y, m = x0+(x1-x0)*u, y0+h*t*.98, (a+(w-a)*u)*(1 if t < .8 else .8)
        for k in (-1, 0, 1): l.append((x+k*m*.56, y-abs(k)*4*max(0, t-.4), m*.14, .88-.32*tono-.2*k*.5-.3*(1-t)))
    return P(d, c[1], c[0], 6)+granos(l, c)
def volante(c, abre=1, largo=1, sube=0):
    """La falda ondulada. ``abre``: cuánto se despliega; ``largo``: hasta dónde llega; ``sube``: puntas de los lados levantadas."""
    q = lambda x0, x1, y1, w, t: lobulo(x0, -56, x1*abre, -56+(y1+56)*largo, w*(.72+.28*abre), c, t)
    fondo = P(f'M-60 -54 L{-62*abre:.0f} {-56+40*largo:.0f} H{62*abre:.0f} L60 -54 Z', c[0])
    return fondo+q(-24, -31, -6, 19, 1)+q(24, 31, -6, 19, 1)+q(-52, -63, -11-sube, 23, .2)+q(52, 63, -11-sube, 23, .55)+q(0, 0, -3, 24, 0)+granos([(x, -57+3*(1-(x/70)**2), 3.6, .62-.25*x/70) for x in range(-60, 61, 12)], c)

# ---- la cara: cuentas negras cosidas y boca de hilo
Y_OJO, Y_BOCA, SEP = -99, -80, 36       # SEP: grados de cada ojo respecto a la nariz que no tienen
def cuenta(r=17): return C(0, 0, r, r+.5, HILO, '#3B3542', 3)+C(-5.5, -6.5, 5.6, 5.8, BLANCO)+C(6, 6.5, 2.8, 2.8, '#C9CFDA')+P('M-11 7 C-8 12 -3 14 2 13.5', s='#5A5364', w=2.6)
def ojo(t, s, c):
    """``s``: -1 el izquierdo, 1 el derecho."""
    if t == 'cuenta': return cuenta()
    if t == 'grande': return cuenta(20)
    if t == 'malo': return cuenta()+P(f'M{-s*18.5} -1 A19 19.5 0 0 {int(s > 0)} {s*14} -13 Z', c[3])+P(f'M{-s*18} -1 L{s*17} -13', s=HILO, w=7)
    if t == 'harto': return cuenta()+P('M-18.5 -4 A19 19.5 0 0 1 18.5 -4 Z', c[3])+P('M-19 -4 H19', s=HILO, w=7)
    if t == 'feliz': return P('M-15 6 C-9 -13 9 -13 15 6', s=HILO, w=8)
    if t == 'duerme': return P('M-15 -3 C-9 10 9 10 15 -3', s=HILO, w=8)
    if t == 'golpe': return P(f'M{-s*13} -11 L{s*9} 0 L{-s*13} 11', s=HILO, w=8)
    if t == 'hueco': return P('M-8 -8 L8 8 M8 -8 L-8 8', s=HILO, w=6)      # de donde colgaba: solo la puntada
LENGUA = P('M-9 13 C-6 6 6 6 9 13 C6 19 -6 19 -9 13 Z', '#F0647E')
BOCAS = {'u': P('M-19 -5 C-14 7 -7 10 -2 10 C6 10 14 3 18 -6', s=HILO, w=7.5), 'raya': P('M-13 3 L14 1', s=HILO, w=7), 'mala': P('M-17 5 C-6 11 10 8 20 -8 M15 -11 L24 -5', s=HILO, w=7),
    'triste': P('M-15 9 C-8 -3 8 -3 15 9', s=HILO, w=7), 'o': C(0, 3, 8.5, 10, '#6B1B33', HILO, 6), 'abierta': P('M-20 -6 C-8 -2 8 -2 20 -6 C20 24 -20 24 -20 -6 Z', '#6B1B33', HILO, 6.5)+LENGUA,
    'grito': P('M-21 -9 C-8 -13 8 -13 21 -9 C27 27 -27 27 -21 -9 Z', '#6B1B33', HILO, 6.5)+G('translate(0 3) scale(1.25)', LENGUA), 'mareo': P('M-20 3 L-12 -4 L-4 5 L4 -4 L12 5 L20 -3', s=HILO, w=6.5)}

fijo = lambda v: v if callable(v) else lambda f: v
def cara(q, mira=None, ojos='cuenta', boca='u', izq=None, der=None, y=0, rubor=0):
    """``mira``: grados a los que se vuelve, por la superficie de la campana. ``ojos`` y ``boca``: uno, o {cuál: cuándo se ve};
    ``izq`` y ``der``: ese ojo por su cuenta."""
    g = fijo(MIRA[q] if mira is None else mira); c = LANA[q]; cx, r = CX[q], 71
    sitio = lambda a, s=.6: (lambda f: r*math.sin(math.radians(a+g(f))), lambda f: max(s, math.cos(math.radians(a+g(f)))))
    def pon(dib, alto, a, base, s=.6):
        x, sx = sitio(a, s); x0, s0 = x(0), sx(0); l = {k: v for k, v in (dib if isinstance(dib, dict) else {dib: 1}).items()}
        return lambda pinta: grupo(*[Pieza(G(f'translate({cx} {207+alto})', pinta(k)), corta=True, quieta=int(k == base), ve=v) for k, v in l.items()], eje=(cx, 207+alto), x=x, sx=sx, y=y)
    l = []
    if rubor: l += [pon({'r': rubor}, Y_OJO+24, s*(SEP+8), '', .4)(lambda k: C(0, 0, 11, 6, ('#F0567F', '#D22E66')[q], x_=' fill-opacity=".6"')) for s in (-1, 1)]
    for s, o in ((-1, izq), (1, der)): l.append(pon(o or ojos, Y_OJO, s*SEP, 'cuenta')(lambda k, s=s: ojo(k, s, c)))
    return grupo(*l, pon(boca, Y_BOCA, 0, 'u', .72)(lambda k: BOCAS[k]))

def en(q, d): return G(f'translate({CX[q]} 207)', d)
CAMPANA, VOLANTE = [en(q, campana(LANA[q])) for q in (0, 1)], [en(q, volante(LANA[q])) for q in (0, 1)]
def pulpito(q, cara_=None, falda={}, campana_=None, encima=(), **mov):
    """Uno entero; se mueve y se aplasta desde el suelo. ``falda``: cómo se mueve el volante."""
    return grupo(campana_ or Pieza(CAMPANA[q]), Pieza(VOLANTE[q], **{'eje': (CX[q], 152)} | falda), cara_ or cara(q), *encima, **{'eje': (CX[q], 207)} | mov)

# ---- la hebra que los une, de coronilla a coronilla: mitad de cada uno
def coronilla(q, mov={}):
    """Dónde queda la punta de su cabeza con ese movimiento."""
    v = {k: fijo(mov.get(k, 1 if k[0] == 's' else 0)) for k in ('x', 'y', 'giro', 'sx', 'sy')}; a, b = mov.get('eje', (CX[q], 207))
    def f(t):
        X, Y = (CX[q]-a)*v['sx'](t), (207-162-b)*v['sy'](t); g = math.radians(v['giro'](t)); return a+v['x'](t)+X*math.cos(g)-Y*math.sin(g), b+v['y'](t)+X*math.sin(g)+Y*math.cos(g)
    return f
def cuerda(d1, d2): return capas([d1, d2], [('#1E1A24', 14)])+P(d1, s=AZUL[3], w=7.5)+P(d2, s=ROSA[3], w=7.5)+P(d1, s=AZUL[5], w=2, x=' stroke-dasharray="5 6"')+P(d2, s=ROSA[5], w=2, x=' stroke-dasharray="5 6"')
def curva_u(cae, ola=0, n=0):
    """Entre (0, 0) y (100, 0), colgando ``cae``; con ``ola``, vibra."""
    p = [(100*i/24, cae*4*(i/24)*(1-i/24)+ola*math.sin(math.pi*n*i/24)) for i in range(25)]; f = lambda l: 'M'+' L'.join(f'{x:.1f} {y:.1f}' for x, y in l); return f(p[:13]), f(p[12:])
def hebra(a=None, b=None, cae=20, floja=1):
    """De la coronilla ``a`` a la ``b`` (funciones de ``f``). ``floja``: cuánto cuelga; por debajo de .5 es otra, recta, que si no adelgaza al aplastarse."""
    a, b = a or coronilla(EL), b or coronilla(ELLA); fl = fijo(floja); (x0, y0), (x1, _) = coronilla(EL)(0), coronilla(ELLA)(0); L = x1-x0
    X = lambda f: b(f)[0]-a(f)[0]; Y = lambda f: b(f)[1]-a(f)[1]
    return grupo(Pieza(tirante(x0, y0, x1, y0, cae), eje=(x0, y0), sy=lambda f: max(.5, fl(f)), corta=True, ve=lambda f: int(fl(f) >= .5)), Pieza(tirante(x0, y0, x1, y0, 0), quieta=0, corta=True, ve=lambda f: int(fl(f) < .5)),
        eje=(x0, y0), x=lambda f: a(f)[0]-x0, y=lambda f: a(f)[1]-y0, giro=lambda f: math.degrees(math.atan2(Y(f), X(f))), sx=lambda f: max(.02, math.hypot(X(f), Y(f))/L))

def tirante(x0, y0, x1, y1, cae, ola=0, n=0):
    """La hebra quieta, entre dos puntos cualesquiera."""
    e = lambda d: re.sub(r'([ML])(\S+) (\S+)', lambda m: f'{m[1]}{x0+(x1-x0)*float(m[2])/100:.1f} {y0+(y1-y0)*float(m[2])/100+float(m[3]):.1f}', d); return cuerda(*map(e, curva_u(cae, ola, n)))

# ---- cosas
def ovillo(x, y, r, c, c2=None):
    """Una bola de lana; con ``c2``, de las dos."""
    e = lambda *l, s, w: P(' '.join(l), s=s, w=w/40)
    arcos = ('M-.9 -.2 C-.4 -.75 .4 -.75 .9 -.2', 'M-.95 .1 C-.4 -.4 .4 -.4 .95 .1', 'M-.88 .42 C-.4 -.02 .4 -.02 .88 .42'), ('M-.5 .8 C-.7 .4 -.2 0 .5 -.1', 'M-.1 .95 C-.4 .6 .1 .2 .8 .2', 'M.35 .9 C.1 .65 .4 .45 .85 .5')
    return G(f'translate({x} {y}) scale({r})', C(0, 0, 1, 1, c[3], c[0], 7/r), e(*arcos[0], s=c[1], w=7), e(*arcos[0], s=c[4], w=3), e(*arcos[1], s=(c2 or c)[0], w=9), e(*arcos[1], s=(c2 or c)[4], w=5))
def argolla(x, y, r=17): return C(x, y, r, r, 'none', '#3A4150', 12)+C(x, y, r, r, 'none', PLATA, 6)+P(f'M{x-r*.8:.0f} {y-r*.5:.0f} A{r} {r} 0 0 1 {x} {y-r}', s=BLANCO, w=3)
def cadena(x0, y0, x1, y1, paso=17):
    """Eslabones de llavero, uno de frente y otro de canto."""
    n = max(1, round(math.hypot(x1-x0, y1-y0)/paso)); g = math.degrees(math.atan2(y1-y0, x1-x0))-90; r = ''
    for i in range(n):
        t = (i+.5)/n; a = 6.5 if i % 2 else 2; r += G(f'translate({x0+(x1-x0)*t:.1f} {y0+(y1-y0)*t:.1f}) rotate({g:.1f})', C(0, 0, a, 10, 'none', '#3A4150', 9)+C(0, 0, a, 10, 'none', PLATA, 4))
    return r
def zzz(*l): return ''.join(G(f'translate({x} {y}) scale({s}) rotate({g})', capas('M-9 -9 H9 L-9 9 H9', [('#2A1830', 13), (c, 6)])) for x, y, s, g, c in l)
def figura(d, c): return capas(d, [(c[0], 17), (c[3], 9)])+P(d, s=c[5], w=2.2, x=' stroke-dasharray="5 7"')
FIGURAS = (('M0 34 C-56 -2 -36 -46 0 -18 C36 -46 56 -2 0 34 Z', AZUL), ('M-6 32 C-60 -4 -38 -46 -8 -22 L4 -8 L-10 6 L2 18 Z M10 34 C62 -2 42 -46 10 -24 L20 -8 L8 6 L18 18 Z', ROSA),       # él hace un corazón; ella lo parte
    ('M0 -40 L11 -13 L40 -11 L18 8 L25 36 L0 20 L-25 36 L-18 8 L-40 -11 L-11 -13 Z', AZUL), ('M-18 34 V18 C-46 8 -42 -40 0 -40 C42 -40 46 8 18 18 V34 Z M-20 -10 L-8 0 M-8 -10 L-20 0 M8 -10 L20 0 M20 -10 L8 0 M-6 34 V22 M6 34 V22', ROSA))        # él, una estrella; ella, una calavera
def descuelga(q, s, ve, vaiven, mira=None):
    """Un ojo que cuelga de su hilo, con la cuenta columpiándose; ``s``: cuál."""
    a = math.radians((MIRA[q] if mira is None else mira)+s*SEP); x, y = CX[q]+71*math.sin(a), 207+Y_OJO; sale = fijo(ve)
    return Pieza(P(f'M{x:.1f} {y} C{x-5:.1f} {y+14} {x+5:.1f} {y+22} {x:.1f} {y+38}', s=HILO, w=4.5)+G(f'translate({x:.1f} {y+48})', cuenta(16)), eje=(x, y), quieta=0, corta=True, ve=sale, giro=vaiven)
def zarpa(x, y):
    """El tentáculo del workspace scratch: un cordón de las dos lanas que se abre en cuatro puntas (``zarpazo.py``)."""
    punta = lambda a, b, h, c: capas(f'M{a} -20 C{a} -50 {b} -56 {b} {h}', [(c[0], 33), (c[1], 25)])+granos([(a+(b-a)*min(1, t*1.4), -22+(h+22)*t, 5.5, .85-.02*k) for k, t in enumerate((0, .16, .33, .5, .67, .84, 1))], c)
    brazo = P('M-32 -20 H32 V880 H-32 Z', AZUL[1], '#2A1830', 8)
    vueltas = ''.join(P(f'M-27 {k*34+22} C-10 {k*34+16} 12 {k*34-4} 27 {k*34-14}', s=c[0], w=36)+P(f'M-27 {k*34+22} C-10 {k*34+16} 12 {k*34-4} 27 {k*34-14}', s=c[1], w=27)+''.join(granos([(-24+12*j, k*34+20-8.5*j+d, 4.4, .95-.15*j) for j in range(5)], c) for d in (-6, 5)) for k in range(-1, 26) for c in ((AZUL, ROSA)[k % 2],))
    return G(f'translate({x} {y})', punta(-13, -40, -84, AZUL), punta(13, 40, -84, ROSA), brazo, vueltas, punta(-8, -14, -104, ROSA), punta(8, 14, -104, AZUL))

pico = lambda t, a, m=.05: max(0, 1-abs(t-a)/m)          # un golpe: 1 en ``a`` y 0 a ``m`` de ahí
salto_ = lambda t: 4*t*(1-t) if 0 < t < 1 else 0          # un brinco de 0 a 1
class Pulpitos(Gato):
    marco = 'translate(180 207) scale(.96) translate(-180 -207)'
    borde, color1, color2 = '#2A1830', AZUL[4], ROSA[4]
    enteras, recorre, inclina = True, .75, 2
    def monta(self, el={}, ella={}, hilo={}, *encima):
        """Los dos y su hebra. ``el`` y ``ella``: lo de ``pulpito``."""
        p = [dict(el), dict(ella)]; m = [{k: v for k, v in d.items() if k in ('x', 'y', 'giro', 'sx', 'sy', 'eje')} for d in p]
        return [hebra(coronilla(EL, m[0]), coronilla(ELLA, m[1]), **hilo), pulpito(EL, **p[0]), pulpito(ELLA, **p[1]), *encima]
    def reposo(self): return foto(self.monta(), 0)
    def fotos(self, l, n): return [self.svg(foto(l, k/n)) for k in range(n)]
    def pose(self, el={}, ella={}, hilo={}, *encima, atras=''): return self.svg(atras, foto(self.monta(el, ella, hilo), 0), *encima)

    # ---- teclear: cada uno es una pata. Él lo sufre; ella lo disfruta
    def caidos(self): return [foto([pulpito(q, cara(q, m, o, b), dict(sx=1.05), sx=1.05, sy=.86)], 0) for q, m, o, b in ((EL, 8, 'golpe', 'mareo'), (ELLA, -4, 'feliz', 'abierta'))]
    def saltan(self): return [foto([pulpito(q, cara(q, m, o, b), campana_=Pieza(CAMPANA[q]), falda=dict(sx=.84, sy=1.1), sx=.97, sy=1.04)], 0) for q, m, o, b in ((EL, 10, 'grande', 'o'), (ELLA, -8, 'malo', 'mala'))]
    def patas(self):
        q = lambda *c: self.svg(*c, top=0, bajo=BAJO); a, b = self.caidos(), self.saltan()
        return {'cuerpo': q(tirante(100, 92, 260, 92, 22)), 'frenesi': q(tirante(100, 92, 260, 92, 4, 15, 9)), 'izquierda': q(a[0]), 'derecha': q(a[1]), 'izquierda-1': q(sube(-1, PASO, b[0])), 'derecha-1': q(sube(1, PASO, b[1]))}
    def teclear(self):                  # de respaldo
        a, b = self.caidos(), self.saltan(); alto = lambda d, x: G(f'translate({x} -26)', d); t = tirante(100, 92, 260, 92, 16)
        return [self.svg(t, a[0], alto(b[1], 4), top=0, bajo=BAJO), self.svg(t, alto(b[0], -4), a[1], top=0, bajo=BAJO)]
    # hablar: uno empieza la palabra y el otro la termina; al final, los dos a la vez y a gritos
    def hablando(self): return self.dichos(tirante(94, 45, 266, 45, 20), *(tirante(122, 62, 238, 62, c, o, n) for c, o, n in ((8, 7, 4), (0, 11, 5), (8, -7, 4), (0, -11, 5), (-4, 17, 7))))
    def voces(self):
        """Las caras de cada uno, para ``hablando`` (van con su salto)."""
        l = {'izquierda': (EL, [{}, dict(boca='o'), dict(boca='abierta', g=-3), dict(boca='raya'), {}, dict(mira=22, ojos='malo', boca='grito', g=-6)]), 'derecha': (ELLA, [{}, {}, dict(boca='raya'), dict(mira=14, boca='o'), dict(mira=14, boca='abierta', g=3), dict(mira=-22, ojos='malo', boca='grito', g=6)])}
        return {f'{n}-{k}': self.svg(foto([pulpito(q, cara(q, **{a: v for a, v in c.items() if a != 'g'}), giro=c.get('g', 0))], 0), bajo=BAJO) for n, (q, cs) in l.items() for k, c in enumerate(cs, 1)}

    # ---- por piezas
    def fluido(self): return {'idle': (self.empujon(), 4600, 115, 0), 'pensar': (self.cunitas(), 5600, 140, 350), 'caminar': (self.a_tirones(), 960, 48, 0), 'caricia': (self.celos(), 4000, 120, 0),
        'bailar': (self.pendulo(), 2720, 96, 350, 4), 'saludar': (self.tejerse(), 3000, 120, 0, 0, 1)}
    def empujon(self):                  # él le da un toquecito; ella se lo devuelve de un cabezazo, le descuelga un ojo y se le recuesta, tan tierna
        zas = .47; cose = .84; mareo = tramo((zas, 0), (zas+.01, 1), (cose, 0))
        el = dict(cara_=cara(EL, tramo((.02, 3), (.08, 36), (.2, 36), (.26, -26), (.42, -26), (zas, 3)), 'cuenta', {'u': entre((0, .06), (.92, 2)), 'mala': entre((.06, .25)), 'o': entre((.25, zas), (cose, .92)), 'mareo': entre((zas, cose))},
                izq={'cuenta': entre((0, zas), (cose, 2)), 'hueco': entre((zas, cose))}),
            encima=[descuelga(EL, -1, entre((zas, cose)), lambda f: 38*mareo(f)*math.sin(math.tau*(f-zas)*7.5))],
            eje=(10, 207), x=tramo((.1, 0), (.14, -3), (.165, 12), (.21, 0)), giro=lambda f: 7*pico(f, .165, .035)-6*pico(f, zas+.015, .05)+1.5*mareo(f)*math.sin(math.tau*f*7), sx=lambda f: 1-.22*pico(f, zas+.012, .06)+.07*pico(f, cose, .03), sy=lambda f: 1+.08*pico(f, zas+.012, .06)-.08*pico(f, cose, .03))
        ella = dict(cara_=cara(ELLA, tramo((.2, 35), (.24, 42), (.31, 42), (.38, -34), (.9, -26), (.97, 35)), {'cuenta': entre((0, .17), (.25, .36), (.9, 2)), 'grande': entre((.17, .25)), 'malo': entre((.36, .54)), 'feliz': entre((.54, .9))},
                {'u': entre((0, .17), (.54, 2)), 'o': entre((.17, .27)), 'raya': entre((.27, .44)), 'mala': entre((.44, .54))}, rubor=entre((.56, .92))),
            eje=(350, 207), x=tramo((.41, 0), (.45, 5), (zas, -20), (.52, -6), (.6, -9), (.88, -9), (.95, 0)), giro=lambda f: 5*pico(f, .18, .035)+tramo((.4, 0), (.45, 7), (zas, -13), (.52, 0), (.6, -6), (.88, -6), (.95, 0))(f), sx=lambda f: 1-.13*pico(f, .175, .045), sy=lambda f: 1+.05*pico(f, .175, .045))
        return self.monta(el, ella)
    def cunitas(self):                  # con la hebra hacen figuras: a él le salen bonitas y ella se las estropea
        T = lambda f: f*4; k = lambda f: int(T(f)) % 4; suya = entre((0, .25), (.5, .75)); de_ella = lambda f: 1-suya(f); u = lambda f: T(f) % 1
        abre = lambda i: lambda f: max(.03, tramo((0, .03), (.1, 1.16), (.17, .95), (.23, 1), (.88, 1), (1, .03))(u(f))) if k(f) == i else .03
        tira = lambda s: lambda f: s*(6*pico(u(f), .06, .09)-2)
        figs = [Pieza(G('translate(180 4) scale(1.12)', figura(d, c)), eje=(180, 4), quieta=0, corta=True, ve=entre((i/4+.006, (i+1)/4-.006)), sy=abre(i), sx=lambda f, i=i: 1.12-.12*min(1, abre(i)(f)), giro=lambda f: 3*onda(f, 4)) for i, (d, c) in enumerate(FIGURAS)]
        hilos = Pieza(cuerda('M94 50 C104 20 120 4 146 4', 'M266 50 C256 20 240 4 214 4')+'', eje=(180, 4), quieta=0); raya = Pieza(cuerda('M146 4 H181', 'M180 4 H214'), eje=(180, 4), quieta=0, corta=True, ve=lambda f: int(u(f) < .05 or u(f) > .95))
        el = dict(cara_=cara(EL, lambda f: 24+3*onda(f, 2), {'cuenta': suya, 'grande': de_ella}, {'u': suya, 'triste': de_ella}, y=-6), y=0, giro=tira(-1), sy=lambda f: 1+.035*pico(u(f), .06, .1)*suya(f))
        ella = dict(cara_=cara(ELLA, lambda f: -24+3*onda(f, 2), {'harto': suya, 'malo': de_ella}, {'raya': suya, 'mala': de_ella}, y=-6), giro=tira(1), sy=lambda f: 1+.035*pico(u(f), .06, .1)*de_ella(f))
        return [hilos, raya, pulpito(EL, **el), pulpito(ELLA, **ella), *figs]
    def celos(self):                    # lo acarician a él: ella lo aparta y se mete debajo; la mano se le lleva un hilo, él se ríe un rato… y la baja de un tirón
        quita, sube, tiron = .31, .57, .78; frota = tramo((.09, 0), (.12, 1), (.27, 1), (.3, 0)); frota2 = tramo((.38, 0), (.41, 1), (.52, 1), (.55, 0)); apreta = tramo((quita-.02, 0), (quita+.03, 1.12), (quita+.06, 1), (.58, 1), (.64, 0)); estira = tramo((sube, 0), (.66, 1), (tiron-.02, 1), (tiron, 0))
        el = dict(cara_=cara(EL, tramo((.02, 3), (.08, 0), (.3, 0), (.35, 26), (.94, 26), (1, 3)), {'cuenta': entre((0, .1), (.6, .67), (.92, 2)), 'feliz': entre((.1, quita), (.67, .75), (tiron+.02, .92)), 'golpe': entre((quita, .39)), 'harto': entre((.39, .6)), 'malo': entre((.75, tiron+.02))},
                {'u': entre((0, quita), (tiron+.02, 2)), 'mareo': entre((quita, .39)), 'raya': entre((.39, .6)), 'mala': entre((.6, .67), (.75, tiron+.02)), 'abierta': entre((.67, .75))}, y=lambda f: 4*frota(f), rubor=entre((.1, quita))),
            eje=(8, 207), sx=lambda f: 1-.4*apreta(f), sy=lambda f: 1-.05*frota(f)+.07*apreta(f)+.035*onda(f, 34)*entre((.67, .75))(f), giro=lambda f: 2.5*onda(f, 16)*frota(f)-11*pico(f, tiron, .04))
        ella = dict(cara_=cara(ELLA, tramo((.08, 35), (.15, -34), (.3, -34), (.36, 0), (.93, 0), (1, 35)), {'cuenta': entre((0, .15), (.92, 2)), 'malo': entre((.15, .38)), 'feliz': entre((.38, sube)), 'grande': entre((sube, tiron)), 'golpe': entre((tiron, .92))},
                {'u': entre((0, .15), (.38, sube), (.92, 2)), 'raya': entre((.15, quita)), 'mala': entre((quita, .38)), 'o': entre((sube, .65)), 'grito': entre((.65, tiron)), 'mareo': entre((tiron, .92))}, y=lambda f: 4*frota2(f), rubor=entre((.38, sube))),
            x=lambda f: tramo((.24, 0), (.28, 10), (quita+.02, -82), (.36, -76), (.8, -76), (.88, -30), (.95, 0))(f), y=lambda f: -26*estira(f)-14*salto_((f-.8)/.08)-10*salto_((f-.88)/.07), sy=lambda f: 1-.05*frota2(f)+.2*estira(f)-.32*pico(f, tiron+.015, .035), sx=lambda f: 1-.13*estira(f)+.16*pico(f, tiron+.015, .035), giro=lambda f: 2.5*onda(f, 16)*frota2(f)+3*onda(f, 9)*estira(f)-9*pico(f, quita, .03), falda=dict(sx=lambda f: 1-.14*estira(f), sy=lambda f: 1+.1*estira(f)))
        mx = lambda f: tramo((0, 94), (.3, 94), (.38, 190), (1, 190))(f)+8*onda(f, 16)*(frota(f)+frota2(f)); my = tramo((0, -190), (.09, 26), (.3, 26), (.34, -12), (.39, 26), (.55, 26), (.66, -62), (tiron, -66), (.86, -330), (1, -330))
        manita = Pieza(mano(0, 0, borde='#2A1830', manga='#FFD75E'), eje=(0, 0), quieta=0, corta=True, ve=entre((.004, .87)), x=mx, y=my)
        punta = coronilla(ELLA, {k: ella[k] for k in ('x', 'y', 'giro', 'sx', 'sy')}); largo = lambda f: max(1, punta(f)[1]+4-my(f))
        tira = Pieza(capas('M0 0 V100', [(ROSA[0], 13), (ROSA[3], 7)])+P('M0 4 V98', s=ROSA[5], w=2, x=' stroke-dasharray="5 6"'), eje=(0, 0), quieta=0, corta=True, ve=entre((sube, tiron)), x=lambda f: punta(f)[0], y=my, sy=lambda f: largo(f)/100)
        pelo = Pieza(capas('M266 48 C262 26 282 22 280 36 C278 46 264 38 272 20 C276 10 288 10 292 16', [(ROSA[0], 13), (ROSA[3], 7)]), eje=(266, 48), quieta=0, corta=True, ve=entre((tiron, .95)), giro=lambda f: 14*onda(f, 9), sy=tramo((tiron, .4), (tiron+.04, 1), (.92, 1), (.95, .2)))
        amor = lambda x, y, a: Pieza(corazon(0, 0, 1.3, borde='#2A1830'), eje=(0, 0), quieta=0, x=x, y=lambda f: y-34*suave((f-a)/.12), ve=tramo((a, 0), (a+.02, 1), (a+.09, 1), (a+.12, 0)))
        ella['encima'] = [pelo]; l = self.monta(el, ella); return [*l[:1], *l[1:], tira, manita, amor(34, 40, .14), amor(150, 26, .19), amor(258, 40, .42), amor(276, 14, .47)]
    def pendulo(self):                  # cuelgan de sus llaveros y se estrellan, un golpe por compás; en el tercero a él se le sale un ojo
        T = lambda f: f*4; e = .7; ALTO = -170
        def vuelo(q):                   # ella se va en el 1.º y el 3.º; él, en el 2.º y el 4.º
            p = 1 if q == EL else 0; return lambda f: math.sin(math.pi*(T(f) % 1)) if int(T(f)+1e-9) % 2 == p and f < 1 else 0
        choca = lambda f: max(0, 1-min(T(f) % 1, 1-T(f) % 1)/.16)
        def cuelga(q, c, encima=()):
            s = -1 if q == EL else 1; x = 180+s*60; v = vuelo(q); ang = lambda f: -s*10.5*v(f)+s*1.2*choca(f)
            dentro_ = pulpito(q, c, dict(sx=lambda f: 1+.12*v(f), sy=lambda f: 1-.08*v(f)), encima=encima, eje=(CX[q], 45), x=x-CX[q], y=17, giro=lambda f: s*9*v(f), sx=lambda f: e*(1-.13*choca(f)), sy=lambda f: e*(1+.07*choca(f)))
            punta = lambda f: (x-(62-ALTO)*math.sin(math.radians(ang(f))), ALTO+(62-ALTO)*math.cos(math.radians(ang(f))))
            return punta, grupo(Pieza(cadena(x, ALTO, x, 56), eje=(x, ALTO), quieta=0), dentro_, eje=(x, ALTO), giro=ang)
        el = cara(EL, lambda f: 6+20*choca(f), {'cuenta': entre((0, .22), (.31, .47), (.56, .72), (.98, 2)), 'golpe': entre((.22, .31), (.47, .56), (.72, .98))}, {'u': entre((0, .22), (.98, 2)), 'mareo': entre((.22, .3), (.72, .98)), 'abierta': entre((.3, .47)), 'raya': entre((.47, .72))}, izq={'cuenta': entre((0, .22), (.31, .47), (.56, .75), (.98, 2)), 'golpe': entre((.22, .31), (.47, .56)), 'hueco': entre((.75, .98))})
        ella = cara(ELLA, lambda f: -6-18*choca(f), {'cuenta': entre((.03, .2), (.53, .7)), 'golpe': entre((.47, .53), (.97, 2), (0, .03)), 'feliz': entre((.2, .47), (.7, .97))}, {'abierta': entre((.03, .47), (.53, .97)), 'mareo': entre((.47, .53), (.97, 2), (0, .03))})
        a, uno = cuelga(EL, el, [descuelga(EL, -1, entre((.75, .98)), lambda f: 60*onda(f, 8))]); b, otra = cuelga(ELLA, ella)
        chispa = Pieza(P('M180 96 V74 M164 102 L150 86 M196 102 L210 86', s='#2A1830', w=15)+P('M180 96 V74 M164 102 L150 86 M196 102 L210 86', s=ORO, w=8), eje=(180, 110), quieta=0, corta=True, ve=lambda f: int(choca(f) > .35), sy=lambda f: 1.25-.4*choca(f), sx=lambda f: 1.25-.4*choca(f))
        return [hebra(a, b, floja=.6), uno, otra, chispa]
    def a_tirones(self, hebra_=True):   # ella brinca y tira; él llega volando detrás, a tumbos, y aterriza de cara
        e = .6; va, viene = .42, .8; brinco = lambda f: salto_(f/va); vuela = lambda f: salto_((f-.36)/(viene-.36)); cae = lambda f, a: pico(f, a, .07)+pico(f, a+1, .07)+pico(f, a-1, .07)
        x1 = tramo((0, -14), (va, 20), (1, -14)); x0 = tramo((0, 4), (.36, -16), (viene, 14), (1, 4)); rueda = lambda f: 360*suave((f-.36)/(viene-.36))
        ella = pulpito(ELLA, cara(ELLA, 34, {'feliz': entre((0, va)), 'cuenta': entre((va, 2))}, {'abierta': entre((0, .6)), 'mala': entre((.6, 2))}), dict(sx=lambda f: 1-.16*brinco(f), sy=lambda f: 1+.12*brinco(f)), x=lambda f: -2+x1(f), y=lambda f: -44*brinco(f), giro=lambda f: 9-16*suave(f/va)*brinco(f)-5*brinco(f), sx=lambda f: e*(1+.14*cae(f, va+.03)-.05*brinco(f)), sy=lambda f: e*(1-.2*cae(f, va+.03)+.08*brinco(f)))
        medio = 207-88*e; bola = pulpito(EL, cara(EL, 14, {'golpe': entre((0, .36), (viene, 2)), 'grande': entre((.36, viene))}, {'mareo': entre((0, .36), (viene, 2)), 'grito': entre((.36, viene))}), dict(sx=lambda f: 1+.14*vuela(f)), sx=e, sy=e)
        el = grupo(grupo(bola, eje=(94, medio), giro=rueda), eje=(94, 207), x=lambda f: x0(f), y=lambda f: -52*vuela(f), sx=lambda f: 1+.2*cae(f, viene+.02), sy=lambda f: 1-.26*cae(f, viene+.02))
        p1 = coronilla(ELLA, dict(x=lambda f: -2+x1(f), y=lambda f: -44*brinco(f), sx=e, sy=e)); return [hebra(lambda f: (94+x0(f), medio-52*vuela(f)), lambda f: (p1(f)[0]-10, p1(f)[1]+30), floja=lambda f: .2+.9*(1-brinco(f))*(1-vuela(f)))]*hebra_+[el, ella]
    def tejerse(self):                  # llega rodando un ovillo de los dos colores, se reparten la lana y se tejen de abajo arriba; ella se queda un ojo de él
        parte, pasos = .2, (.31, .37, .43, .49); ojos_, da = .57, .74; hop = lambda f: salto_((f-.83)/.08)+.45*salto_((f-.91)/.06)
        doble = Pieza(ovillo(180, 165, 40, AZUL, ROSA), eje=(180, 165), quieta=0, corta=True, ve=entre((0, parte)), x=tramo((0, -205), (parte-.02, 0)), giro=tramo((0, -430), (parte-.02, 0)), sx=lambda f: 1+.2*pico(f, parte, .02))
        def uno(q, cara_, encima=(), **mov):
            s = -1 if q == EL else 1; c = LANA[q]; alto = tramo((parte, 165), (.25, 90), (.3, 150), *((t+.03, a) for t, a in zip(pasos, (132, 96, 66, 44)))); talla = tramo((parte, .8), (.3, .95), (pasos[-1]+.03, .12))
            bola = Pieza(ovillo(CX[q], 165, 36, c), eje=(CX[q], 165), quieta=0, corta=True, ve=entre((parte, pasos[-1]+.02)), x=tramo((parte, -s*78), (.3, 0)), y=lambda f: alto(f)-165, giro=lambda f: s*(f-parte)*2300, sx=talla, sy=talla)
            brota = lambda f: 1+.12*sum(pico(f, t+.012, .016) for t in pasos)
            vueltas = [Pieza(en(q, campana(c, d)), corta=True, quieta=int(d == 0), ve=entre((a, b)), sy=1) for d, a, b in zip((7, 5, 2, 0), pasos, (*pasos[1:], 2))]
            falda = Pieza(VOLANTE[q], eje=(CX[q], 207), corta=True, ve=entre((.27, 2)), sy=tramo((.27, .1), (.31, 1)), sx=tramo((.27, .5), (.31, 1)))
            return grupo(grupo(*vueltas, falda, grupo(cara_, corta=True, ve=entre((ojos_-.03, 2))), *encima, eje=(CX[q], 207), sy=lambda f: brota(f)*(1-.1*hop_(f)), **mov), bola)
        hop_ = lambda f: pico(f, .91, .02)+pico(f, .97, .02); pon = lambda f: .1+.9*suave((f-ojos_+.03)/.02)+.2*pico(f, ojos_, .02)
        el = uno(EL, cara(EL, tramo((ojos_+.02, 3), (.63, 34), (.8, 34), (.86, 3)), 'cuenta', {'raya': entre((0, .64)), 'triste': entre((.64, .7)), 'mala': entre((.7, da+.05)), 'abierta': entre((da+.05, .96)), 'u': entre((.96, 2))}, izq={'hueco': entre((0, da+.05)), 'cuenta': entre((da+.05, 2))}), x=lambda f: 26*pico(f, da, .035), y=lambda f: -34*hop(f), giro=lambda f: 9*pico(f, da, .035)-5*hop(f))
        ella = uno(ELLA, cara(ELLA, tramo((.6, 0), (.8, 0), (.88, 35)), {'cuenta': entre((0, da), (.82, 2)), 'golpe': entre((da, .82))}, {'u': entre((0, .6), (.96, 2)), 'mala': entre((.6, da)), 'mareo': entre((da, .82)), 'abierta': entre((.82, .96))}), x=lambda f: 6*pico(f, da+.01, .04), y=lambda f: -34*hop(f-.012), giro=lambda f: 7*pico(f, da+.01, .04)+5*hop(f-.012))
        x0, y0, x1, y1 = 266, 72, 94+71*math.sin(math.radians(3-SEP)), 207+Y_OJO; w = tramo((da, 0), (da+.05, 1)); tercero = Pieza(G(f'translate({x0} {y0})', cuenta()), eje=(x0, y0), quieta=0, corta=True, ve=entre((ojos_-.03, da+.05)), x=lambda f: (x1-x0)*w(f), y=lambda f: (y1-y0)*w(f)-70*salto_(w(f)), giro=lambda f: -300*w(f), sx=pon, sy=pon)
        h = hebra(lambda f: (94, 45-34*hop(f)), lambda f: (266, 45-34*hop(f-.012)), floja=lambda f: 1+.8*pico(f, .53, .05)); h.corta = True; h.mov['ve'] = entre((pasos[-1], 2))
        return [doble, h, el, ella, tercero]

    # ---- cuadros
    def idle(self): return {1: self.svg(self.reposo(), top=0)} | {k+2: self.svg(foto(self.empujon(), f)) for k, f in enumerate((.165, .4, .475, .56, .7, 1))}
    def saludar(self): return [self.svg(foto(self.tejerse(), f)) for f in (.1, .27, .35, .46, .66, .77, .87, 1)]
    def pensar(self): return self.fotos(self.cunitas(), 8)
    def caricia(self): return [self.svg(foto(self.celos(), f)) for f in (.2, .325, .47, .71, .8, .95)]
    def caminar(self): return self.fotos(self.a_tirones(), 8)
    def bailar(self): return self.fotos(self.pendulo(), 8)
    def transformar(self):              # se destejen hasta quedar en dos ovillos con ojos, y de ahí salen a brincos
        suelto = lambda q: Pieza(en(q, campana(LANA[q], 2)))
        rizo = lambda x, c, s: G(f'translate({x} 76) scale({s} 1)', capas('M0 0 C-14 -26 26 -34 18 -12 C12 4 -10 -14 8 -40 C18 -54 40 -50 36 -36', [(c[0], 14), (c[3], 8)]))
        def bola(q, x, y, r, g): c = LANA[q]; return G(f'rotate({g} {x} {y})', ovillo(x, y, r, c), G(f'translate({x-r*.36:.0f} {y-r*.12:.0f})', cuenta(16)), G(f'translate({x+r*.4:.0f} {y-r*.12:.0f})', cuenta(16)), G(f'translate({x} {y+r*.32:.0f})', BOCAS['o']))
        return [self.pose(dict(campana_=suelto(EL), cara_=cara(EL, 16, 'grande', 'o'), sx=1.05, sy=.92), dict(campana_=suelto(ELLA), cara_=cara(ELLA, -14, 'grande', 'o'), sx=1.05, sy=.92), dict(floja=.6), rizo(92, AZUL, -1), rizo(268, ROSA, 1)),
            self.svg(tirante(98, 190, 250, 110, 26), bola(EL, 96, 148, 54, -18), bola(ELLA, 262, 112, 54, 20)),
            self.svg(G('translate(180 207) scale(1.06 .86) translate(-180 -207)', foto(self.a_tirones(), .1)))]
    def despedir(self):                 # el llavero los pesca, se dan el último golpe y se quedan dormidos uno contra el otro
        dos = lambda a, b, *d, **p: self.pose(a, b, p, *d); baja = lambda x, y, y2: cadena(x, -90, x, y-14)+argolla(x, y, 13)
        def cuelgan(g0, g1, c0, c1, *encima, e=.78):        # de la misma argolla
            x, y = 180, -22; pieza = lambda q, g, c, s: grupo(Pieza(cadena(x, y+12, x, 64)), pulpito(q, c, eje=(CX[q], 45), x=x-CX[q], y=16, giro=s*-7, sx=e, sy=e), eje=(x, y), giro=g)
            return self.svg(foto([pieza(EL, g0, c0, -1), pieza(ELLA, g1, c1, 1)], 0), cadena(x, -90, x, y-14), argolla(x, y), *encima)
        return [dos(dict(cara_=cara(EL, 0, 'feliz', 'abierta'), giro=-6, y=-10), dict(cara_=cara(ELLA, 0, 'feliz', 'abierta'), giro=6)),
            dos(dict(cara_=cara(EL, 0, 'feliz', 'abierta'), giro=5), dict(cara_=cara(ELLA, 10, 'grande', 'o', y=-8), y=0), baja(94, 14, 0), baja(266, 26, 0)),
            dos(dict(cara_=cara(EL, 0, 'grande', 'grito'), y=-26, sx=.9, sy=1.1, falda=dict(sx=.85)), dict(cara_=cara(ELLA, 0, 'grande', 'grito'), y=-18, sx=.9, sy=1.1, falda=dict(sx=.85)), cadena(94, -90, 94, 2), cadena(266, -90, 266, 8), floja=.2),
            cuelgan(36, -36, cara(EL, 20, 'malo', 'mala'), cara(ELLA, -20, 'malo', 'mala')),
            cuelgan(27, -20, cara(EL, 20, 'golpe', 'mareo'), cara(ELLA, -20, 'golpe', 'mareo'), P('M180 70 V46 M160 76 L146 60 M200 76 L214 60', s='#2A1830', w=15), P('M180 70 V46 M160 76 L146 60 M200 76 L214 60', s=ORO, w=8)),
            cuelgan(27, -23, cara(EL, 24, 'harto', 'raya'), cara(ELLA, -16, 'duerme', 'u'), zzz((282, 26, 1, 8, ROSA[4]))),
            cuelgan(25, -25, cara(EL, 12, 'duerme', 'u'), cara(ELLA, -14, 'duerme', 'u'), zzz((288, 20, 1, 8, ROSA[4]), (312, -8, 1.3, 14, ROSA[4]), (74, 24, 1, -8, AZUL[4])))]

if __name__ == '__main__': Pulpitos.principal()
