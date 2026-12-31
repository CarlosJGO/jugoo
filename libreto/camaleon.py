"""Dibuja los estados del camaleón: python3 libreto/camaleon.py shell/assets/cat/keyboard/camaleon [estado…]

Sin original. Idea: cada ojo va por su lado y la piel es su cara. Al tocarlo se disfraza de barra: la piel se
vuelve transparente, así que su color es siempre el del fondo, sea cual sea el tema. Los estados que se mueven
están hechos a mano y sus cuadros son fotos de esas mismas piezas.
"""
import math
from gatolib import BAJO, C, G, Gato, P, Pieza, SUELO, aplasta, capas, corazon, dentro, entre, foto, grupo, nota, onda, suave, tramo

K, LENGUA, BLANCO = '#12291C', '#FF5C86', '#FFFDF0'
# piel, sombra, luz, vientre, acento
VERDE = ('#5FC63A', '#378F35', '#A9EC5C', '#E6F7A4', '#FF9A2E')
MAR = ('#2FC4C0', '#1A8894', '#8DF0DF', '#DDFBEF', '#FFD84A')
ROSA = ('#FF74AB', '#CF4283', '#FFB3D1', '#FFE6EE', '#FFE14D')
ORO = ('#FFC433', '#DA8C17', '#FFE88E', '#FFF6CF', '#E8484A')
LILA = ('#9F70FF', '#6C43CE', '#CFB6FF', '#F0E6FF', '#57E3B0')
LEOPARDO = ('#F6B23C', '#8A4B16', '#FFD884', '#FFF1CC', '#5A2E10')
CEBRA = ('#F3F3EE', '#26262E', '#FFFFFF', '#FFFFFF', '#26262E')
LADRILLO = ('#D2553B', '#F0B9A0', '#E88468', '#F3C6B2', '#F0B9A0')
NOCHE = ('#3D55C9', '#FFE27A', '#7F95F2', '#C9D3FF', '#FFE27A')
X, OJOS, Y, R = 170, (94, 246), 80, 44      # centro, y dónde están los ojos y su radio

# ---- estampados: dentro de una elipse
def estampa(c, x, y, rx, ry):
    if c is LEOPARDO: return ''.join(C(x+u, y+v, 6.5, 5.5, c[0], c[1], 5) for j in range(-6, 7) for i in range(-8, 9) for u, v in [((i+j % 2/2)*25, j*20)] if (u/(rx-6))**2+(v/(ry-5))**2 < 1)
    if c is CEBRA: return P(' '.join(f'M{x+u} {y-h:.0f} q{6 if u < 0 else -6} {h:.0f} 0 {2*h:.0f}' for u in range(-90, 91, 20) if abs(u) < rx-4 for h in [(ry-4)*math.sqrt(1-(u/rx)**2)]), s=c[1], w=8)
    if c is LADRILLO:
        d = ''
        for j in range(-6, 7):
            v = j*17; w = lambda v: rx*math.sqrt(max(0, 1-(v/ry)**2))-3
            if w(v) > 5: d += f'M{x-w(v):.0f} {y+v} H{x+w(v):.0f} '
            for i in range(-6, 7):
                u = i*30+(j % 2)*15
                if abs(u) < min(w(v), w(v+17)): d += f'M{x+u} {y+v} v17 '
        return P(d.strip(), s=c[1], w=4) if d else ''
    if c is NOCHE: return ''.join(C(x+u, y+v, r, r, c[1]) for j in range(-6, 7) for i in range(-6, 7) for u, v, r in [(i*27+(j*13) % 22, j*19, (4.5, 2.6, 3.4)[(i+j) % 3])] if (u/(rx-6))**2+(v/(ry-6))**2 < 1)
    return ''

# ---- piezas, de frente
def rizo(x, y, r, vueltas, desde, sentido, tramo_, w=9.5, fin=.35, nace=0):
    """Cola: un tramo recto y luego la espiral, en una silueta que se afina. ``desde``: ángulo en que entra."""
    n = 46; p = list(tramo_)
    for i in range(n+1):
        t = i/n; a = math.radians(desde)+sentido*math.tau*vueltas*t; q = r*(1-t*.86); p.append((x+q*math.cos(a), y+q*math.sin(a)))
    iz, de = [], []
    for i, (a, b) in enumerate(p):
        u, v = p[max(0, i-1)], p[min(len(p)-1, i+1)]; dx, dy = v[0]-u[0], v[1]-u[1]; m = math.hypot(dx, dy) or 1; t = i/(len(p)-1); k = w*(1-(1-fin)*t)*(min(1, .05+t/nace) if nace else 1)
        iz.append((a-dy/m*k, b+dx/m*k)); de.append((a+dy/m*k, b-dx/m*k))
    return 'M'+' L'.join(f'{a:.1f} {b:.1f}' for a, b in iz+de[::-1])+' Z', p
COLA, EJE_COLA = rizo(308, 158, 38, 1.55, 90, -1, [(206, 190), (236, 195), (262, 197), (286, 197)])
def cola(c):
    q = [EJE_COLA[i] for i in range(6, len(EJE_COLA)-8, 6)]
    return P(COLA, c[0], K, 8)+P(COLA, c[0])+''.join(C(a, b, 4, 4, c[1]) for a, b in q)
CUERPO = 'M106 214 C96 176 126 148 170 148 C214 148 244 176 234 214 Z'
def cuerpo(c): return P(CUERPO, c[0], K, 8)+(estampa(c, X, 190, 60, 24) or P('M112 196 q10 -4 16 2 M118 180 q8 -2 13 4 M228 196 q-10 -4 -16 2 M222 180 q-8 -2 -13 4', s=c[1], w=6))+P('M138 214 C134 184 206 184 202 214 Z', c[3])+P('M146 200 H194', s=c[2], w=4)
CABEZA = 'M170 18 C194 20 208 44 222 60 C258 74 276 102 272 130 C266 166 218 178 170 178 C122 178 74 166 68 130 C64 102 82 74 118 60 C132 44 146 20 170 18 Z'
def cabeza(c):
    q = P(CABEZA, c[0], K, 8)
    q += estampa(c, X, 116, 92, 54)+estampa(c, X, 48, 24, 24) or P('M170 30 V58', s=c[4], w=9)+P('M150 44 L158 66 M190 44 L182 66', s=c[1], w=6)+''.join(C(X+s*a, b, r, r, c[4]) for s in (-1, 1) for a, b, r in ((26, 92, 4.5), (17, 108, 3.5)))
    return q+P('M86 134 C116 160 224 160 254 134 C254 164 212 173 170 173 C128 173 86 164 86 134 Z', c[3])+P('M162 124 v3 M178 124 v3', s=K, w=5)
BOCAS = {'calma': P('M82 130 C112 162 228 162 258 130', s=K, w=7),
    'feliz': P('M100 142 C126 158 214 158 240 142 C232 176 108 176 100 142 Z', '#7A1636', K, 7)+P('M138 165 C150 154 190 154 202 165 C186 170 154 170 138 165 Z', LENGUA),
    'o': C(X, 154, 13, 12, '#7A1636', K, 7), 'duda': P('M120 152 q12 -10 25 0 t25 0 t25 0 t25 -2', s=K, w=7)}
def bola(l, c):
    x = OJOS[l]; return C(x, Y, R, R, c[0], K, 8)+(estampa(c, x, Y, R-3, R-3) or P(f'M{x-32} {Y+12} A34 34 0 0 0 {x+32} {Y+12}', s=c[1], w=5)+P(f'M{x-30} {Y-16} A34 34 0 0 1 {x-4} {Y-34}', s=c[2], w=6))
def nina(l, r=25, p=10.5, borde='#FF9A2E'):
    x = OJOS[l]; return C(x, Y, r, r, borde, K, 6)+C(x, Y, r-7, r-7, BLANCO)+C(x, Y, p, p, '#0B0F0C')+C(x-4, Y-5, 3.6, 3.6, '#fff')
def lid(l, c, t):                           # párpado: la bola entera, porque la niña puede estar en cualquier lado
    x = OJOS[l]; d = f'M{x-24} {Y-4} Q{x} {Y+18} {x+24} {Y-4}' if t == 'cerrado' else f'M{x-23} {Y+10} Q{x} {Y-26} {x+23} {Y+10}'
    return bola(l, c)+C(x, Y, 29, 27, c[2])+P(d, s=K, w=9)
def ojo(l, c=VERDE, t='abierto', mira=(0, 0)):
    if t in ('cerrado', 'feliz'): return lid(l, c, t)
    return bola(l, c)+G(f'translate({mira[0]*15:.1f} {mira[1]*14:.1f})', nina(l, *((31, 7) if t == 'grande' else (25, 10.5))))
def mano(c, x, y, brazo=0):
    """La pinza: dos haces de dedos. ``brazo``: hasta dónde baja desde la muñeca."""
    d = [f'M{x} {y+4} L{x-13} {y-17}', f'M{x} {y+4} L{x+13} {y-17}']; b = [f'M{x} {y+4} V{y+brazo}'] if brazo else []
    return capas(d, [(K, 31)])+capas(b, [(K, 36)])+capas(b, [(c[0], 21)])+capas(d, [(c[0], 17)])+P(f'M{x-1} {y+3} L{x-12} {y-16} M{x+1} {y+3} L{x+12} {y-16}', s=c[3], w=8)
def pie(c, x, y=0):
    return capas([f'M{x-10} {194+y} V{202+y}', f'M{x+10} {194+y} V{202+y}'], [(K, 32), (c[0], 18)])+P(f'M{x-13} {203+y} v2 M{x+13} {203+y} v2', s=c[2], w=6)
PIES = (80, 260)

# ---- disfrazado de barra: solo rayas, sin nada pintado dentro
RAYA = '#82948B'
def raya(d, w=6): return P(d, s=RAYA, w=w, x=' opacity=".8"')
LINEAS = {'cola': raya('M'+' L'.join(f'{a:.1f} {b:.1f}' for a, b in EJE_COLA[2:])), 'cuerpo': raya('M112 184 C106 192 104 200 106 206 M228 184 C234 192 236 200 234 206'),
    'cabeza': raya('M126 52 C138 38 150 20 170 18 C190 20 202 38 214 52 M70 120 C66 164 122 178 170 178 C218 178 274 164 270 120 M86 134 C116 158 224 158 254 134'),
    'bolas': ''.join(raya(f'M{x-R} {Y} a{R} {R} 0 1 0 {2*R} 0 a{R} {R} 0 1 0 {-2*R} 0') for x in OJOS), 'pies': ''.join(raya(f'M{x-22} 206 C{x-24} 180 {x-2} 180 {x} 192 C{x+2} 180 {x+24} 180 {x+22} 206') for x in PIES)}

# ---- de cuerpo entero, mirando a la derecha
COLA_L, EJE_L = rizo(46, 118, 33, 1.5, 90, 1, [(112, 142), (90, 150), (68, 152)], 9)
def pata(c, x, y): return capas(f'M{x} {y} L{x-9} {y+25} L{x+1} {y+45}', [(K, 25), (c, 16)])+capas([f'M{x+1} {y+46} L{x-10} {y+51}', f'M{x+1} {y+46} L{x+14} {y+51}'], [(K, 19), (c, 10)])

class Camaleon(Gato):
    defs, marco, cx, borde, color1, color2, recorre = '', '', X, K, ORO[0], ROSA[0], .85

    # ---- de frente, para los cuadros sueltos y para teclear
    def cuerpo(self): return cuerpo(VERDE)
    def apoyada(self, lado, alza=0): return pie(VERDE, PIES[lado > 0], -alza)
    def palma(self, lado, alza, giro=0): x = PIES[lado > 0]; return G(f'rotate({giro} {x} 230)' if giro else '', mano(VERDE, x, 214-alza, alza+30))
    def figura_(self, c=VERDE, ojos=('abierto', 'abierto'), mira=((0, 0), (0, 0)), boca='calma', izq=None, der=None, y=0, giro=0, partes=None):
        """``c``: una paleta; ``partes`` cambia la de cada una (cola, cuerpo, cabeza, pies); None = transparente."""
        q = {n: c for n in ('cola', 'cuerpo', 'cabeza', 'pies')} | (partes or {}); r = lambda n, f: f(q[n]) if q[n] else LINEAS[n]
        def pat(l, v):
            if v == '': return ''
            if v:
                x = PIES[l]+(2*l-1)*v[2]; return G(f'rotate({v[1]} {x} 230)', mano(q['pies'] or c, x, 214-v[0], v[0]+30))
            return pie(q['pies'], PIES[l]) if q['pies'] else ''
        cab = r('cabeza', cabeza)+(BOCAS[boca]+''.join(ojo(l, q['cabeza'], ojos[l], mira[l]) for l in (0, 1)) if q['cabeza'] else LINEAS['bolas']+''.join(self.suelto(l, ojos[l], mira[l]) for l in (0, 1)))
        return r('cola', cola)+r('cuerpo', cuerpo)+G(f'translate(0 {y}) rotate({giro} {X} 190)' if y or giro else '', cab)+pat(0, izq)+pat(1, der)+(LINEAS['pies'] if not q['pies'] else '')
    def suelto(self, l, t, mira=(0, 0)):    # un ojo sin piel alrededor
        if t in ('cerrado', 'feliz'): return P(f'M{OJOS[l]-23} {Y} Q{OJOS[l]} {Y+20} {OJOS[l]+23} {Y}', s=K, w=13)+P(f'M{OJOS[l]-23} {Y} Q{OJOS[l]} {Y+20} {OJOS[l]+23} {Y}', s='#FFB45E', w=6)
        return G(f'translate({mira[0]*15:.1f} {mira[1]*14:.1f})', nina(l))
    def reposo(self): return self.figura_()
    def hablando(self):                 # un ojo te mira y el otro va por libre; con el énfasis se pone colorado
        q = lambda boca, a=(0, 0), b=(0, 0), **p: self.figura_(mira=(a, b), boca=boca, izq='', der='', **p)
        return self.dichos(q('calma'), q('o', (.5, 0), (-.6, -.7)), q('feliz', (0, .3), (.7, .5)), q('duda', (.4, -.8), (0, 0)), q('feliz', (-.7, -.3), (-.2, .8), giro=2), q('feliz', ojos=('grande', 'grande'), partes={'cabeza': ROSA}, y=-8, giro=-3))
    def caras(self):
        return self.figura_(ojos=('abierto', 'abierto'), mira=((.3, .95), (-.3, .95)), izq='', der=''), self.figura_(VERDE, ('grande', 'grande'), ((-.7, -.4), (.5, .6)), 'feliz', '', '', partes={'cabeza': ROSA})
    def arriba(self, lado): return self.palma(lado, 100)
    def teclear(self):
        def q(baja, **p):
            x = PIES[baja]; golpe = capas([f'M{x-26} 234 l-12 12', f'M{x} 238 v18', f'M{x+26} 234 l12 12'], [(K, 15), (LENGUA, 8)])
            return self.svg(self.figura_(**{('izq', 'der')[1-baja]: (60, 0, 0)}, **p), golpe, top=0, bajo=BAJO)
        return [q(0, mira=((.2, 1), (-.8, .5))), q(1, mira=((.8, .5), (-.2, 1)))]

    # ---- a mano, por piezas
    def piel(self, n, dibuja, pinta, **mov):
        """Una parte en varias paletas, una encima de otra: ``pinta`` son [(paleta, ve, opciones)…]."""
        return grupo(*(Pieza(dibuja(c), ve=ve, **op) for c, ve, op in pinta), **mov)
    def cabeza_(self, pinta, ninas, bocas, *mas, tapa=(), ve_boca=1, encima=(), **mov):
        """``ninas``: las opciones de cada una; ``tapa``: [(ojo, párpado, paleta, ve)…]"""
        q = lambda b, v: dict(ve=v, corta=True, quieta=int(b == 'calma'))
        return grupo(self.piel('cabeza', cabeza, pinta), grupo(*(Pieza(BOCAS[b], **q(b, v)) for b, v in bocas.items()), ve=ve_boca), *(self.piel('bola', lambda c, l=l: bola(l, c), pinta) for l in (0, 1)), *mas,
            *(Pieza(nina(l), eje=(OJOS[l], Y), **ninas[l]) for l in (0, 1)), *(Pieza(lid(l, c, t), ve=v, corta=True, quieta=0) for l, t, c, v in tapa), *encima, **{'eje': (X, 190)} | mov)
    def fluido(self): return {'idle': (self.mira(), 7000, 140, 0), 'pensar': (self.probador(), 4800, 96, 350), 'caricia': (self.disfraz(), 4200, 126, 0), 'caminar': (self.radar(), 960, 32, 0), 'bailar': (self.disco(), 2720, 128, 350, 4), 'saludar': self.de_cuadros('saludar')}
    def mira(self):                         # cada ojo va por libre, adonde le toque; y parpadean cuando quieren
        V = [(VERDE, 1, {})]
        return [Pieza(cola(VERDE), eje=(236, 196), giro=lambda f: -3*onda(f, 2)*suave(f*6)*suave((1-f)*6)), Pieza(cuerpo(VERDE), eje=(X, 212), sy=lambda f: 1+.02*onda(f, 3)),
            self.cabeza_(V, [dict(azar=(15, 14))]*2, {'calma': 1}, tapa=((0, 'cerrado', VERDE, entre((.31, .335), (.74, .765))), (1, 'cerrado', VERDE, entre((.31, .335), (.56, .585)))), y=lambda f: 1.5*onda(f, 3), giro=lambda f: 2*onda(f)), *(Pieza(pie(VERDE, x)) for x in PIES)]
    def disfraz(self):                      # del susto se le va el color, de atrás adelante; vuelve colorado de vergüenza
        A, B = .13, .74
        def pinta(k):                       # cada parte se borra y vuelve a su hora
            va, viene = A+.028*k, B+.022*(3-k); fuera = lambda f: 1-suave((f-va)/.045)*(1-suave((f-viene)/.045))
            return [(VERDE, fuera, {}), (ROSA, lambda f: suave((f-viene)/.045)*(1-suave((f-.89)/.03)), {'quieta': 0, 'eje': (X, 150)})]
        ra = lambda k, n: Pieza(LINEAS[n], quieta=0, ve=lambda f: suave((f-A-.028*k)/.05)*(1-suave((f-B-.022*(3-k))/.04)))
        susto = entre((.012, .14)); feliz = entre((.83, .95)); guino = entre((.57, .6)); r = suave
        # escondido, cada ojo vigila un lado; luego los dos miran a quien lo tocó
        mi = tramo((.02, 0), (.2, 0), (.24, -15), (.36, -15), (.39, 13), (.5, 13), (.53, 0), (.62, 0), (.65, -14), (.7, -14), (.74, 0)); md = tramo((.02, 0), (.2, 0), (.24, 15), (.32, 15), (.36, -12), (.5, -12), (.54, 0), (.62, 0), (.66, 14), (.7, 14), (.74, 0))
        yi = tramo((.24, 0), (.39, -8), (.5, 6), (.54, 3), (.7, -6), (.75, 0)); yd = tramo((.24, 0), (.32, 8), (.37, -9), (.5, -4), (.54, 3), (.7, 5), (.75, 0))
        s = tramo((.012, 1), (.035, 1.28), (.14, 1.28), (.2, 1), (.53, 1), (.56, 1.14), (.7, 1.14), (.74, 1)); bote = tramo((0, 0), (.025, 1), (.055, -.6), (.09, .15), (.12, 0), (.2, .25), (.72, .25), (.77, -.7), (.82, .3), (.87, 0))
        cor = lambda x, y, k, d: Pieza(corazon(x, y, k, '#FF4F86', K, 6), eje=(x, y+10), quieta=0, ve=tramo((.82+d, 0), (.85+d, 1), (.93+d, 1), (.97+d, 0)), y=tramo((.82+d, 20), (.97+d, -14)), sx=(z := tramo((.82+d, .3), (.87+d, 1.1), (.95+d, 1))), sy=z)
        return [grupo(self.piel('cola', cola, pinta(0)), ra(0, 'cola'), self.piel('cuerpo', cuerpo, pinta(1)), ra(1, 'cuerpo'),
                self.cabeza_(pinta(3), [dict(x=mi, y=yi, sx=s, sy=s), dict(x=md, y=yd, sx=s, sy=s)], {'calma': lambda f: 1-susto(f)-feliz(f), 'o': susto, 'feliz': feliz}, ra(3, 'cabeza'), ra(3, 'bolas'), ve_boca=pinta(3)[0][1],
                    tapa=[(l, 'feliz', ROSA, entre((.83, .905))) for l in (0, 1)]+[(l, 'feliz', VERDE, entre((.905, .95))) for l in (0, 1)], y=tramo((.02, 0), (.05, -9), (.12, 0), (.2, 5), (.72, 5), (.78, -6), (.84, 0))),
                *(self.piel('pies', lambda c, x=x: pie(c, x), pinta(2)) for x in PIES), ra(2, 'pies'), eje=(180, 207), sx=lambda f: 1+.07*bote(f), sy=lambda f: 1-.11*bote(f)), cor(30, 34, 1.1, 0), cor(312, 22, 1.25, .012)]
    def probador(self):                     # se prueba pieles, una tras otra, y ninguna le convence
        T = (LEOPARDO, CEBRA, LADRILLO, NOCHE); d = .05
        def ve(k):
            if k == 0: return lambda f: int(f < .25+d or f > .999)
            if k == 3: return lambda f: 1-f/d if f < d else suave((f-.75)/d)
            return lambda f: suave((f-k/4)/d) if f < k/4+d else int(f < (k+1)/4+d+.012)
        pinta = [(VERDE, 0, {})]+[(c, ve(k), {'quieta': 0, 'eje': (X, 130)}) for k, c in enumerate(T)]
        golpe = lambda f: max(0, 1-((f*4) % 1)/.28)*math.sin(math.pi*min(1, ((f*4) % 1)/.28)); a = lambda f: math.tau*3*f
        return [self.piel('cola', cola, pinta, eje=(236, 196), giro=lambda f: 4*onda(f, 2)), self.piel('cuerpo', cuerpo, pinta),
            self.cabeza_(pinta, [dict(x=lambda f: 14*math.sin(a(f)), y=lambda f: -13*math.cos(a(f))), dict(x=lambda f: -14*math.sin(a(f)), y=lambda f: -13*math.cos(a(f)))], {'calma': 0, 'duda': 1}, giro=lambda f: 5*onda(f, 2), sx=lambda f: 1+.09*golpe(f), sy=lambda f: 1-.1*golpe(f)),
            *(self.piel('pies', lambda c, x=x: pie(c, x), pinta) for x in PIES)]
    def disco(self):                        # un color por golpe, y la lengua se desenrolla como un matasuegras
        T = (MAR, ROSA, ORO, LILA); D = lambda f: math.cos(math.pi*4*f); alto = lambda f: .5+.5*math.cos(math.tau*4*f)
        pinta = [(VERDE, 0, {'corta': True})]+[(c, entre((k/4, (k+1)/4), *[(1, 2)]*(k == 0)), {'corta': True, 'quieta': 0, 'eje': (X, 150)}) for k, c in enumerate(T)]
        largo = lambda f: suave(alto(f)*1.5-.35); sopla = lambda f: int(largo(f) > .06); lado = lambda f: 1 if round(4*f) % 2 == 0 else -1; a = lambda f: math.tau*4*f
        def lengua(s):
            ve = lambda f: int(sopla(f) and lado(f) == s); punta = lambda f: s*128*largo(f)
            return grupo(Pieza(capas(f'M{X} 156 H{X+s*128}', [(K, 25), (LENGUA, 15)]), eje=(X, 156), quieta=0, sx=lambda f: max(.05, largo(f))),
                Pieza(C(X, 152, 18, 18, LENGUA, K, 6)+P(f'M{X+8*s} 150 a9 9 0 1 0 {-6*s} 10', s='#B92A58', w=5), eje=(X, 152), quieta=0, x=punta, giro=lambda f: -s*300*largo(f)), ve=ve, corta=True, quieta=0, eje=(X, 156), giro=-s*7)
        def brazo(l): x = PIES[l]; s = 2*l-1; return self.piel('mano', lambda c: mano(c, x, 150, 100), pinta[1:], eje=(x, 230), quieta=0, x=s*24, y=lambda f: 30-44*max(0, -s*D(f))*alto(f), giro=lambda f: 6*D(f))
        nt = lambda x, y, c, *ks: Pieza(nota(x, y, c, K), eje=(x, y-18), quieta=0, ve=(v := lambda f: max(0, 1-2.2*min(abs((4*f-k+2) % 4-2) for k in ks))**.6), sx=lambda f: .5+.5*v(f), sy=lambda f: .5+.5*v(f))
        return [self.piel('cola', cola, pinta, eje=(236, 196), giro=lambda f: 7*D(f), sy=lambda f: .9+.12*alto(f)), self.piel('cuerpo', cuerpo, pinta, eje=(X, 212), sy=lambda f: .92+.12*alto(f)),
            self.cabeza_(pinta, [dict(x=lambda f, s=s: 14*s*math.sin(a(f)), y=lambda f: -13*math.cos(a(f))) for s in (1, -1)], {'calma': lambda f: 1-sopla(f), 'o': sopla}, encima=(lengua(-1), lengua(1)), x=lambda f: 7*D(f), y=lambda f: 8-20*alto(f), giro=lambda f: 6*D(f)),
            *(Pieza(pie(VERDE, x), ve=0) for x in PIES), brazo(0), brazo(1), nt(24, 14, ORO[0], 1, 3), nt(306, 8, MAR[0], 0, 2)]
    def radar(self):                        # a tirones, como una hoja al viento, con la mirada dando vueltas y el color corriéndole por el lomo
        tira = lambda f: 8*onda(f, 2); S = '#2F7D31'
        def p(x, y, fase, c): g = lambda f: math.tau*(f+fase); return Pieza(pata(c, x, y), eje=(x, y), giro=lambda f: -21*math.cos(g(f)), sy=lambda f: 1-.24*max(0, -math.sin(g(f))))
        lomo = 'M74 152 C78 100 140 74 198 92 C236 102 240 142 212 158 C172 176 92 178 74 152 Z'; pico = ''.join(P(f'M{x-9} {y+4} L{x-3} {y-13} L{x+9} {y} Z', VERDE[4], K, 5) for x, y in ((88, 110), (110, 92), (135, 81), (161, 77)))
        franja = lambda k, x, h, c: Pieza(P(f'M{x} {128-h} q-9 {h} 0 {2*h}', s=c, w=11), quieta=0, ve=lambda f: .5+.5*onda(f, 1, k/5))
        testa = P('M196 138 C180 106 184 62 206 34 C232 48 266 72 300 98 C326 114 328 138 304 147 C268 160 214 162 196 138 Z', VERDE[0], K, 8)+P('M218 142 C250 152 296 146 316 128 C312 142 306 146 298 148 C264 156 228 156 218 142 Z', VERDE[3])+P('M318 124 C292 144 246 146 222 132', s=K, w=7)+P('M206 52 C200 72 199 90 203 106', s=VERDE[4], w=8)+C(306, 110, 3, 3, K)
        ojo_ = lambda x, y, r: C(x, y, r, r, VERDE[0], K, 8)+P(f'M{x-r*.7:.0f} {y+r*.4:.0f} A{r*.8:.0f} {r*.8:.0f} 0 0 0 {x+r*.7:.0f} {y+r*.4:.0f}', s=VERDE[1], w=5)
        nin = lambda x, y, r, p, s: Pieza(C(x, y, r, r, '#FF9A2E', K, 6)+C(x, y, r-6, r-6, BLANCO)+C(x, y, p, p, '#0B0F0C'), eje=(x, y), x=lambda f: 11*math.sin(math.tau*f*s), y=lambda f: -10*math.cos(math.tau*f*s))
        lejos = grupo(Pieza(ojo_(284, 72, 25)), nin(284, 72, 14, 6, -1))
        return [grupo(p(126, 150, .5, S), p(214, 148, 0, S), Pieza(P(COLA_L, VERDE[0], K, 8)+P(COLA_L, VERDE[0])+''.join(C(*EJE_L[i], 3.6, 3.6, VERDE[1]) for i in range(6, len(EJE_L)-8, 6)), eje=(84, 150), giro=lambda f: 4*onda(f, 2, .2)), Pieza(pico+P(lomo, VERDE[0], K, 8)+P('M90 160 C120 172 176 172 208 156 C190 166 110 166 90 160 Z', VERDE[3])),
                *(franja(k, x, h, c) for k, (x, h, c) in enumerate(((196, 26, MAR[0]), (172, 31, ORO[0]), (147, 31, ROSA[0]), (122, 27, LILA[0]), (99, 19, MAR[0])))), p(104, 152, 0, VERDE[0]), p(192, 150, .5, VERDE[0]),
                grupo(lejos, Pieza(testa), Pieza(ojo_(246, 88, 35)), nin(246, 88, 21, 9, 1), eje=(204, 130), giro=lambda f: 3*onda(f, 2, .1), x=lambda f: 3*onda(f, 2, .15)), eje=(172, 207), sx=.94, sy=.94, x=tira, y=lambda f: -2*abs(onda(f, 2)))]

    # ---- los cuadros: fotos de lo de arriba
    def fotos(self, piezas, *fs, top=55): return [self.svg(foto(piezas, f), top=top) for f in fs]
    def idle(self):
        q = lambda *m: self.svg(foto(self.mira(), .1, m), top=0)
        return {1: self.svg(self.reposo(), top=0), 2: q((-1, -.3), (.2, -1)), 3: q((-.2, 1), (.9, .4)), 4: q((.9, -.4), (-.9, .5)), 5: q((-.8, .6), (.8, -.6)), 6: self.svg(self.figura_(ojos=('cerrado', 'abierto'), mira=((0, 0), (.6, .3))), top=0)}
    def pensar(self): return self.fotos(self.probador(), *[(i+.62)/8 for i in range(8)])
    def caricia(self): return self.fotos(self.disfraz(), .06, .185, .3, .45, .8, .885)
    def caminar(self): return self.fotos(self.radar(), *[i/8 for i in range(8)])
    def bailar(self): return self.fotos(self.disco(), *[i/8+.001 for i in range(8)])
    def saludar(self):                      # estaba ahí todo el rato: primero los ojos, luego el color, y saluda
        q = lambda *a, **p: self.svg(self.figura_(*a, **p)); nada = dict.fromkeys(('cola', 'cuerpo', 'cabeza', 'pies')); a = 74
        return [self.svg(self.suelto(0, 'abierto', (-.9, 0)), self.suelto(1, 'abierto', (.9, 0))), q(partes=nada, mira=((.9, .2), (-.9, .2))), q(MAR, partes={'cola': None, 'cuerpo': None, 'pies': None}, ojos=('grande',)*2, boca='o', y=-4),
            q(ORO, ojos=('grande',)*2, boca='feliz', y=-6), q(ojos=('feliz',)*2, boca='feliz', izq=(a, -7, 31), giro=-4), q(ojos=('feliz', 'abierto'), mira=((0, 0), (-.7, 0)), boca='feliz', izq=(a, 11, 31), giro=4), q(ojos=('abierto', 'feliz'), mira=((-.8, .3), (0, 0)), boca='feliz', izq=(a, -7, 31), giro=-4), q(ojos=('feliz',)*2, boca='feliz', izq=(a, 11, 31), giro=4)]
    def ovillo(self, r, giro, c, t='cerrado', x=X, sube=0):
        """Enrollado en su propia cola, con los ojos asomando por arriba."""
        y = SUELO-r-2-sube; d, _ = rizo(x, y, r-13, 2.1, 90+giro, 1, [], r*.15, .5, .16); k = r/80
        o = G(f'translate({x} {y-r*.74:.1f}) scale({.62*k+.12:.2f}) translate({-X} {-Y})', *(ojo(l, c, t, (0, .6)) for l in (0, 1)))
        return o+C(x, y, r, r, c[1], K, 9)+P(d, c[0], K, 5)+P(d, c[0])
    def despedir(self):                     # dice adiós, se enrosca en su cola y se queda dormido hecho una espiral
        q = lambda **p: self.svg(self.figura_(**p)); a = 74
        return [q(izq=(a, -7, 31), boca='feliz', giro=-4), q(izq=(a, 11, 31), ojos=('feliz',)*2, boca='feliz', giro=4), self.svg(self.figura_(MAR, ('cerrado', 'abierto'), ((0, 0), (0, .8)), y=8)),
            self.svg(self.ovillo(96, 0, MAR, 'abierto', sube=6)), self.svg(self.ovillo(86, 150, LILA, 'abierto')), self.svg(self.ovillo(80, 260, LILA)), self.svg(self.ovillo(76, 300, LILA))]
    def transformar(self):                  # se derrite en una mancha de pintura y de ella sale andando
        lob = 'M30 208 C10 190 34 170 58 176 C54 140 92 128 112 146 C118 96 176 84 200 122 C226 100 268 116 262 152 C296 142 326 164 312 186 C336 190 340 206 326 208 Z'
        man = P(lob, VERDE[0], K, 9)+P('M44 206 C40 188 64 180 82 192 C96 176 122 184 120 206 Z', ROSA[0])+P('M206 206 C200 176 240 168 254 188 C276 178 300 190 296 206 Z', MAR[0])+P('M128 206 C126 176 192 170 198 206 Z', ORO[0])
        gota = lambda x, y, r, c: C(x, y, r, r*1.15, c, K, 6)
        nin = lambda x, y, m: C(x, y, 34, 34, VERDE[0], K, 8)+C(x+m, y, 21, 21, '#FF9A2E', K, 6)+C(x+m, y, 15, 15, BLANCO)+C(x+m, y, 8, 8, '#0B0F0C')
        return [self.svg(aplasta(1.03, .8, self.figura_(MAR, ('grande',)*2, ((.9, 0), (.9, 0)), 'o'))), self.svg(man, gota(60, 118, 12, ROSA[0]), gota(292, 92, 14, MAR[0]), gota(216, 40, 10, ORO[0]), gota(98, 62, 9, LILA[0]), nin(134, 120, 9), nin(218, 112, 9)), self.svg(aplasta(1.05, .88, dentro(self.caminar()[0])))]

def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): la pinza en grande, con escamas."""
    esc = ''.join(C(x+a, y+v, 5, 5, VERDE[1]) for r, v in enumerate(range(50, 880, 27)) for a in ((-13, 9) if r % 2 else (-2,)))
    return G(f'translate({x} {y-34}) scale(1.75) translate({-x} {-y})', mano(VERDE, x, y, 520))+esc

if __name__ == '__main__': Camaleon.principal()
