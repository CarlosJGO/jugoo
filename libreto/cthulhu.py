"""Dibuja los estados del mini Cthulhu: python3 libreto/cthulhu.py shell/assets/cat/keyboard/cthulhu [estado…]

Sin original. El usuario lo quiso terrorífico y no tierno: ojos encendidos, niebla verde y sombras.
Idea: es pequeño, pero lo que se ve de él no es todo. Se le encienden más ojos de los que tenía,
su sombra es enorme y siempre vuelve al agua negra de la que sale.
"""
import math
from gatolib import alza, capas_patas, BAJO, C, G, Gato, P, SUELO, aplasta, capas, espejo, estrella, llamas, mano, manaza

K, PIEL, SOMBRA, LUZ, VIENTRE = '#061714', '#2F9270', '#1A5C4A', '#63CF9B', '#8FD8A8'
FUEGO, BRASA, NIEBLA, AGUA, CRESTA, UNA, MEMBRANA = '#FFD84A', '#FF5B1F', '#7BF5A0', '#0B3038', '#3FAF98', '#F3EBD0', '#22715A'
DEFS = ('<defs><radialGradient id="h"><stop offset="0" stop-color="#FFB02E" stop-opacity="0.95"/><stop offset="0.45" stop-color="#FF5B1F" stop-opacity="0.45"/><stop offset="1" stop-color="#FF5B1F" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="n"><stop offset="0" stop-color="#7BF5A0" stop-opacity="0.75"/><stop offset="1" stop-color="#7BF5A0" stop-opacity="0"/></radialGradient></defs>')

# ---- piezas
def tentaculo(x, y, a, largo, riza=0, w=13, onda=0, fase=0, vent=1):
    """Sale de (x, y) hacia ``a`` (90 = abajo) y se afina. ``riza``: grados que gira hasta la punta;
    ``onda`` y ``fase``: serpenteo, que se repite al pasar la fase de 0 a 1. ``vent``: lado de las ventosas."""
    n = 11; p = [(x, y)]; g = []
    for i in range(n+1):
        t = i/n; r = math.radians(a+riza*t**1.4+onda*math.sin(math.tau*(t*1.1-fase))*min(1, t*2.5)); g.append(r); u, v = p[-1]; p.append((u+largo/n*math.cos(r), v+largo/n*math.sin(r)))
    m = lambda i: w*(1-i/n)**.75+2.2
    borde = lambda s: [(p[i][0]-s*m(i)*math.sin(g[i]), p[i][1]+s*m(i)*math.cos(g[i])) for i in range(n+1)]
    d = 'M'+' L'.join(f'{a:.1f} {b:.1f}' for a, b in borde(1)+borde(-1)[::-1])+' Z'
    v = ''.join(C(p[i][0]-vent*m(i)*.5*math.sin(g[i]), p[i][1]+vent*m(i)*.5*math.cos(g[i]), m(i)*.3+.6, m(i)*.3+.6, VIENTRE) for i in range(2, n-1, 2)) if vent else ''
    return P(d, PIEL, K, 7)+P(d, PIEL)+v
def garra():                                # la mano, con la muñeca en 0,0: tres dedos con uña y membrana
    f = ((-13, -20, -24, -44), (0, -24, 0, -52), (13, -20, 24, -44), (12, -6, 32, -18)); r = P('M-24 -44 C-14 -36 -8 -38 0 -52 C8 -38 14 -36 24 -44 L32 -18 L12 0 H-14 Z', MEMBRANA, K, 6)
    for a, b, c, d in f:
        n = math.hypot(c-a, d-b); u, v = (c-a)/n, (d-b)/n; r += P(f'M{c-v*8+u*2:.1f} {d+u*8+v*2:.1f} L{c+u*23:.1f} {d+v*23:.1f} L{c+v*8+u*2:.1f} {d-u*8+v*2:.1f} Z', UNA, K, 4)
    return r+capas([f'M{a} {b} L{c} {d}' for a, b, c, d in f], [(K, 17), (PIEL, 10)])+P('M-2 -8 L2 -14', s=K, w=36)+capas([f'M{a} {b} L{(a+c)/2:g} {(b+d)/2:g}' for a, b, c, d in f], [(PIEL, 10)])+P('M-2 -8 L2 -14', s=PIEL, w=29)
def posada(): return ''.join(P(f'M{x-5} 14 L{x+(x+2)*.18:.1f} 27 L{x+6} 14 Z', UNA, K, 5) for x in (-18, -2, 14))+P('M-26 16 C-30 0 -16 -10 0 -10 C16 -10 28 0 24 16 C12 21 -14 21 -26 16 Z', PIEL, K, 6)+P('M-10 15 V6 M6 15 V6', s=SOMBRA, w=4)
MANOS = {'garra': garra, 'posada': posada}
def brazo(lado, codo, m, giro=0, t='garra', hombro=(112, 176), w=30):
    """Coordenadas del lado izquierdo; el derecho es su espejo."""
    dx, dy = codo[0]-(hombro[0]+m[0])/2, codo[1]-(hombro[1]+m[1])/2; n = math.hypot(dx, dy) or 1; dx /= n; dy /= n; x, y = codo[0]+dx*w*.35, codo[1]+dy*w*.35
    pincho = P(f'M{x-dy*9:.1f} {y+dx*9:.1f} L{x+dx*13:.1f} {y+dy*13-4:.1f} L{x+dy*9:.1f} {y-dx*9:.1f} Z', UNA, K, 5)
    s = pincho+capas(f'M{hombro[0]} {hombro[1]} L{codo[0]} {codo[1]} L{m[0]} {m[1]}', [(K, w+7), (PIEL, w)])+G(f'translate({m[0]} {m[1]}) rotate({giro})', MANOS[t]())
    return espejo(s) if lado > 0 else G('', s)
def ala(abre=.5, x=122, y=150):
    """La izquierda. ``abre``: 0 plegada, 1 desplegada."""
    e = .7+.19*abre; g = 26-38*abre
    d = 'M0 0 C-14 -34 -34 -74 -70 -96 C-78 -76 -98 -58 -118 -52 C-108 -34 -108 -14 -116 4 C-94 -6 -78 -2 -66 14 C-52 2 -34 2 -22 16 Z'
    return G(f'translate({x} {y}) rotate({g:.0f}) scale({e:.2f})', P(d, MEMBRANA, K, 8), P('M0 0 L-70 -96 M-6 -8 L-116 -50 M-6 -4 L-114 3 M-6 2 L-66 13', s=PIEL, w=7), P('M-74 -92 L-82 -116 L-60 -98 Z', UNA, K, 5))
def ojo(x, y, s, t='calma', mira=(0, 0), e=1):
    """Sin blanco ni párpados: una brasa inclinada con la pupila de una raya."""
    if t == 'nada': return ''
    if t == 'cerrado': return P(f'M{x-s*17*e:.1f} {y+5*e:.1f} Q{x:.1f} {y+4*e:.1f} {x+s*18*e:.1f} {y-7*e:.1f}', s=BRASA, w=4.5*max(.6, e))
    k = {'calma': .8, 'abierto': 1, 'furia': 1.16}[t]*e; h = {'calma': 11, 'abierto': 17, 'furia': 19}[t]; hal = {'calma': 26, 'abierto': 36, 'furia': 50}[t]*e
    d = f'M-20 8 L20 -11 C24 {h-13} 12 {h} -2 {h-2} C-12 {h-3} -18 {h-8} -20 8 Z'
    return C(x, y, hal, hal, 'url(#h)')+G(f'translate({x:.1f} {y:.1f}) scale({s*k:.2f} {k:.2f})', P(d, FUEGO, BRASA, 6), P(d, FUEGO), C(2+mira[0]*s, 2+mira[1], 3.2, h*.55, K))
def fauces(x=180, y=146, e=1):
    r = P('M-34 -4 C-26 -20 26 -20 34 -4 C36 26 18 42 0 42 C-18 42 -36 26 -34 -4 Z', '#3A0710', K, 7)+P('M-14 18 C-6 10 6 10 14 18 C10 32 -10 32 -14 18 Z', '#C22740')
    r += ''.join(P(f'M{a} {b} L{c} {d} L{f} {g} Z', UNA) for a, b, c, d, f, g in ((-28, -8, -22, 8, -16, -12), (-14, -13, -8, 4, -2, -14), (2, -14, 8, 4, 14, -13), (16, -12, 22, 8, 28, -8), (-24, 26, -16, 14, -12, 35), (12, 35, 16, 14, 24, 26)))
    return G(f'translate({x} {y}) scale({e})', r)
def niebla(*l): return ''.join(C(x, y, min(rx, x-3, 357-x), min(ry, y+52), 'url(#n)') for x, y, rx, ry in l)     # sin llegar al borde, que se vería el corte
def pompas(*l, c=CRESTA): return ''.join(C(x, y, r, r, AGUA, c, 4) for x, y, r in l)
def mar(y, fase=0, alto=7):
    """Agua negra de borde a borde del lienzo; tapa lo que tenga detrás por debajo de ``y``."""
    f = lambda x: y+alto*math.sin(math.tau*(x/118+fase))+alto*.4*math.sin(math.tau*(x/53-fase)); p = [(x, f(x)) for x in range(12, 349, 12)]
    o = 'M'+' L'.join(f'{a} {b:.1f}' for a, b in p); m = lambda k, a, b: 'M'+' L'.join(f'{x} {v+k:.1f}' for x, v in p[a:b])
    return P(o+' L352 215 H8 Z', AGUA, K, 8)+P(o, s=CRESTA, w=6)+P(m(20, 3, 9)+' '+m(26, 17, 24), s='#1C5A60', w=5)
def salpica(*l): return ''.join(G(f'translate({x} {y}) rotate({g}) scale({s})', P('M0 -17 C10 -3 12 4 9 9 C6 16 -6 16 -9 9 C-12 4 -10 -3 0 -17 Z', '#1C6A6C', K, 5), P('M-3 5 C-4 8 -2 10 0 10', s=NIEBLA, w=3)) for x, y, g, s in l)
def grietas(x, k, e=1):
    """Luz verde en el suelo, donde ha pisado; ``k`` de 0 a 1 se apaga."""
    d = 'M-34 0 L-20 -5 L-10 1 L2 -6 L12 1 L24 -5 L36 0'; return G(f'translate({x:.0f} 199) scale({e})', C(0, 0, 40*(1-k*.5), 17*(1-k), 'url(#n)') if k < .9 else '', capas(d, [(K, 10), (NIEBLA if k < .5 else CRESTA, max(2, 5*(1-k)))]))
def gigante(k, y=0, ojos=True, c='#17604C', op=.8):
    """La sombra: él mismo, enorme. ``k``: cuánto se alza."""
    al = P('M150 150 C120 90 84 40 30 -4 C28 30 18 54 0 74 C16 92 22 116 18 142 C44 130 64 138 80 160 C100 142 124 144 150 170 Z', c)
    t = ''.join(P(f'M{180+j*15-7} 90 C{180+j*18-10} 120 {180+j*26-8} 140 {180+j*30} 168 C{180+j*28+12} 138 {180+j*20+8} 118 {180+j*15+8} 90 Z', c) for j in (-2, -1, 0, 1, 2))
    d = al+espejo(al)+P('M120 74 C104 20 128 -34 180 -34 C232 -34 256 20 240 74 C232 108 210 116 180 116 C150 116 128 108 120 74 Z M116 210 C104 160 130 110 180 110 C230 110 256 160 244 210 Z', c)+t
    luz = ''.join(ojo(180+s*30, 48, s, 'furia', (0, 0), .8) for s in (-1, 1)) if ojos else ''
    return G(f'translate(180 {207+y}) scale({.7+.24*k:.2f} {.62+.36*k:.2f}) translate(-180 -207)', f'<g opacity="{op}">{d}</g>', luz)

class Cthulhu(Gato):
    defs, marco, cx, borde, color1, color2 = DEFS, '', 180, K, NIEBLA, BRASA
    def reposo(self): return self.figura_()

    def tentaculos(self, abre=0, fase=0, onda=16, largo=1, sin=()):
        """Los siete de la cara. ``abre``: 0 cuelgan, 1 se abren como una flor."""
        r = ''
        for j in (0, -1, 1, -2, 2, -3, 3):
            if j in sin: continue
            s = (j > 0)-(j < 0); L = (54+6*abs(j)+abre*18)*largo
            r += tentaculo(180+j*15, 138-abs(j)*3, 90-j*(9+24*abre), L, -s*(20+66*abre)*(1 if abs(j) > 1 or abre else .4)+(24 if j == 0 else 0), 12.5-abs(j)*.6, onda, fase+j*.17, s or 1)
        return r
    def cabeza(self, ojo_='calma', mira=(0, 0), mas='nada', abre=0, fase=0, onda=16, boca=False, sin=(), lado=0, largo=1, tuerto=None):
        """``mas``: los otros cuatro ojos. ``tuerto``: estado del ojo izquierdo, si es distinto."""
        aleta = P('M112 96 C92 84 78 62 74 40 C88 46 94 50 98 54 C94 40 96 28 100 18 C112 28 122 42 128 62 Z', MEMBRANA, K, 7)+P('M116 88 L80 48 M122 74 L102 26', s=PIEL, w=5)
        d = 'M110 118 C88 66 108 10 180 10 C252 10 272 66 250 118 C246 148 220 158 180 158 C140 158 114 148 110 118 Z'
        craneo = P(d, PIEL, K, 8)+P('M126 60 C130 38 146 26 164 22', s=LUZ, w=8)+P('M180 16 V40 M158 22 C152 32 150 40 150 50 M202 22 C208 32 210 40 210 50', s=SOMBRA, w=6)+P('M246 74 C250 98 244 122 232 138', s=SOMBRA, w=9)
        cuencas = ''.join(G(f'translate({180+s*36} 96) scale({s} 1)', P('M-30 12 C-22 -10 6 -26 32 -24 C36 4 24 26 -2 24 C-18 22 -28 20 -30 12 Z', '#0D332B')) for s in (-1, 1))
        ceja = capas(['M160 98 C148 82 128 72 112 70', 'M200 98 C212 82 232 72 248 70'], [(K, 16), (PIEL, 9)])
        ex = ''.join(ojo(180+s*x, y, s, mas, (0, 0), e) for x, y, e in ((17, 62, .42), (47, 52, .5)) for s in (-1, 1))
        oj = ojo(144, 100, -1, tuerto or ojo_, mira)+ojo(216, 100, 1, ojo_, mira)
        tent = self.tentaculos(abre, fase, onda, largo, sin); morro = P('M130 132 C140 122 220 122 230 132 C228 146 206 142 180 146 C154 142 132 146 130 132 Z', PIEL) if not boca else ''
        cara = G(f'translate({lado} 0)' if lado else '', cuencas, oj, ceja, ex, *((tent, fauces()) if boca else (tent, morro)))
        return aleta+espejo(aleta)+craneo+cara
    def cuerpo(self): return P('M90 210 C88 178 112 150 140 144 H220 C248 150 272 178 270 210 Z', PIEL, K, 8)+P('M134 210 C132 178 228 178 226 210 Z', VIENTRE)+P('M138 192 H222 M136 204 H224', s=PIEL, w=5)
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (56, 152), (46, 182), 0, 'posada'))
    def palma(self, lado, alza, giro): return brazo(lado, (52, 214-alza*.5), (44, 214-alza), giro)
    def figura_(self, x=0, y=0, giro=0, izq=None, der=None, alas=.4, medio='', cuerpo=True, **p):
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return ala(alas)+espejo(ala(alas))+(self.cuerpo() if cuerpo else '')+G(f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else '', self.cabeza(**p))+medio+b(-1, izq)+b(1, der)
    def q(self, *encima, atras='', top=55, **p): return self.svg(atras, self.figura_(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # parece dormido; abre un ojo, luego seis, y la niebla sube
        return {1: self.q(top=0), 2: self.q(ojo_='cerrado', fase=.3, alas=.25, y=4), 3: self.q(ojo_='cerrado', tuerto='abierto', mira=(-3, 0), fase=.55, alas=.3, y=2, giro=-3),
            4: self.q(niebla((60, 190, 70, 34), (300, 190, 70, 34)), ojo_='abierto', mas='calma', fase=.8, alas=.7, abre=.2), 5: self.q(niebla((50, 176, 80, 50), (310, 176, 80, 50)), atras=niebla((180, 60, 190, 110)), ojo_='furia', mas='abierto', fase=.1, alas=1, abre=.85, boca=True, y=-6),
            6: self.q(niebla((60, 186, 80, 36), (300, 186, 80, 36)), ojo_='abierto', mas='cerrado', fase=.4, alas=.6, abre=.25, giro=3), 7: self.q(ojo_='calma', fase=.7, alas=.4, y=2)}
    def teclear(self):                  # a latigazos con los tentáculos de los lados; bajo 207 no se ve
        def q(s, **p):
            baja = tentaculo(118, 142, 172, 158, -112, 16, 0, 0, -1); sube = tentaculo(242, 142, -8, 150, -128, 16, 0, 0, -1); golpe = capas(['M24 236 L10 224', 'M46 244 V262', 'M74 236 L90 226'], [(K, 15), (NIEBLA, 8)])
            d = self.figura_(ojo_='furia', giro=-3, izq=(), der=(), alas=.7, sin=(-3, 3), abre=.25, medio=baja+sube, **p)+niebla((46, 204, 56, 26))+golpe
            return self.svg(espejo(d) if s > 0 else d, top=0).replace(f'height="{SUELO}"', 'height="299"').replace(f'0 0 360 {SUELO}', '0 0 360 299')
        return [q(-1, fase=.1), q(1, fase=.6, mas='calma', boca=True)]
    def hablando(self):                 # las palabras se abren paso entre los tentáculos; al final se ve quién habla
        q = lambda **p: self.figura_(izq=(), der=(), **p)
        return self.dichos(q(), q(abre=.4, fase=.2), q(abre=.75, fase=.45, alas=.55), q(abre=.2, fase=.7), q(abre=.6, fase=.9, giro=2), q(ojo_='furia', mas='calma', abre=.6, fase=.55, boca=True, alas=.95, y=-4))
    def patas(self):                    # por capas golpea con las garras: un tentáculo no puede subir entero
        q = lambda **p: self.figura_(ojo_='furia', izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(alas=.6, abre=.15, fase=.1), q(alas=1, abre=.5, fase=.6, mas='calma', boca=True),
            alza(brazo, ((56, 152), (46, 182), 0, 'posada'), ((54, 140), (46, 90), -8, 'garra'), self.apoyada))
    def hundido(self, baja, y, ola, *c, atras='', **p): return self.svg(atras, G(f'translate(0 {baja})', self.figura_(**p)), mar(y, ola), *c)
    def saludar(self):                  # ocho cuadros: dos luces bajo el agua, sube, ruge y levanta la garra
        luces = ojo(144, 186, -1, 'calma')+ojo(216, 186, 1, 'calma')
        h = lambda x, g, f, **p: self.q(niebla((40, 196, 70, 28), (320, 196, 70, 28)), izq=((54, 132), (x, 74), g), fase=f, alas=.8, **p)
        return [self.svg(mar(160, 0, 5), luces, pompas((120, 146, 6), (238, 140, 8), (182, 134, 5))), self.hundido(66, 176, .3, pompas((50, 158, 7), (314, 154, 9)), ojo_='abierto', alas=0, izq=(), der=()),
            self.hundido(28, 184, .6, salpica((56, 120, -40, 1), (304, 116, 40, 1.1)), ojo_='abierto', mas='calma', abre=.4, alas=.3, izq=(), der=(), fase=.3), self.hundido(-8, 188, .9, salpica((30, 60, -50, 1.1), (330, 56, 50, 1.1)), atras=niebla((180, 50, 190, 110)), ojo_='furia', mas='abierto', abre=1, boca=True, alas=1, izq=((58, 150), (52, 112), -12), der=((58, 150), (52, 112), -12)),
            h(50, -10, .1, ojo_='abierto', mas='calma', giro=-3), h(62, 12, .35, ojo_='furia', mas='calma', giro=3), h(50, -10, .6, ojo_='abierto', mas='calma', giro=-3), h(62, 12, .85, ojo_='furia', mas='abierto', giro=3)]
    def despedir(self):                 # se hunde; al final solo quedan los ojos a ras del agua
        brasas = lambda y, t: ojo(144, y, -1, t)+ojo(216, y, 1, t)
        return [self.q(der=((54, 132), (50, 74), -10), ojo_='abierto', alas=.8, fase=.1, giro=3), self.q(niebla((60, 196, 90, 30), (300, 196, 90, 30)), der=((54, 132), (62, 74), 12), ojo_='furia', mas='calma', alas=.8, fase=.35, giro=-3),
            self.hundido(14, 176, .1, der=((54, 132), (50, 84), -10), ojo_='abierto', mas='calma', alas=.6, fase=.6), self.hundido(44, 172, .35, pompas((60, 148, 7), (306, 144, 8)), der=((54, 120), (46, 74), 0), ojo_='abierto', alas=.2, fase=.85), self.hundido(70, 178, .6, pompas((40, 160, 8), (318, 154, 6), (300, 166, 9)), ojo_='abierto', alas=0, izq=(), der=()),
            self.hundido(90, 168, .85, brasas(192, 'abierto'), pompas((70, 150, 6), (292, 146, 7)), ojo_='nada', alas=0, izq=(), der=()), self.hundido(100, 172, .1, brasas(194, 'calma'), atras=niebla((180, 170, 172, 60)), ojo_='nada', alas=0, izq=(), der=(), largo=.6)]
    def pensar(self):                   # bucle: las estrellas casi se alinean, y se le escapan
        S = ((-128, 24, 17), (-64, -17, 14), (0, 22, 21), (64, -19, 15), (128, 16, 17))
        def q(i):
            t = i/8; k = .5+.5*math.cos(math.tau*t); p = [(180+x+k*14*math.sin(x), -10-12*(1-(x/128)**2)+dy*k, r) for x, dy, r in S]; cerca = i in (3, 4, 5)
            hilo = capas('M'+' L'.join(f'{x:.0f} {y:.0f}' for x, y, _ in p), [(K, 10), (NIEBLA if cerca else '#2C7A64', 5 if i == 4 else 3.5)])
            est = ''.join((C(x, y, r*2.1, r*2.1, 'url(#n)') if cerca else '')+estrella(x, y, r*(1.15 if cerca else .9), '#E9FFD9' if cerca else NIEBLA, K, 5, 20*k) for x, y, r in p)
            ab = {3: 'abierto', 4: 'furia', 5: 'abierto', 0: 'cerrado'}.get(i, 'calma'); al = .3+.3*(1-k)
            f = self.figura_(ojo_=ab, mira=(4*math.sin(math.tau*t), -2), mas={3: 'calma', 4: 'abierto', 5: 'calma'}.get(i, 'nada'), fase=t, onda=22, alas=al, giro=3*math.sin(math.tau*t))
            return self.svg(niebla((180, -10, 180, 60)) if i == 4 else '', G('translate(180 207) scale(.84) translate(-180 -207)', f), hilo, est)
        return [q(i) for i in range(8)]
    def caricia(self):                  # seis cuadros: lo tocas, despierta, te atrapa la mano… y solo queda la manga
        m = lambda y, s=1.12: G(f'translate(180 {y}) scale({s})', mano(0, 0, borde=K, manga='#5B8DEF'))
        lazo = lambda *l: ''.join(capas(f'M{180-w} {y+6} C{180-w*.4:g} {y+15} {180+w*.4:g} {y+11} {180+w} {y-6}', [(K, 21), (PIEL, 14)])+''.join(C(180+w*u, y+9-6*u-3*abs(u), 2.8, 2.8, VIENTRE) for u in (-.5, 0, .5)) for y, w in l)
        manga = G('translate(180 122) rotate(8) scale(1.2)', P('M-22 -4 L-24 62 L-12 54 L-2 66 L10 54 L22 62 L22 -4 Z', '#5B8DEF', K, 7), P('M-8 8 V44 M8 8 V44', s='#3F69C4', w=5))
        return [self.q(m(6), ojo_='cerrado', fase=.2, alas=.2, y=4), self.q(m(14), ojo_='furia', mira=(0, -3), fase=.45, alas=.6, y=6),
            self.q(tentaculo(96, 96, -100, 118, 96, 13, 0, 0, 1), espejo(tentaculo(96, 96, -100, 104, 88, 13, 0, 0, 1)), atras=m(0), ojo_='furia', mas='calma', fase=.7, alas=.9, abre=.3),
            self.q(m(20), lazo((-34, 36), (-12, 40), (10, 36)), tentaculo(104, 84, -112, 74, 82, 12, 0, 0, 1), espejo(tentaculo(104, 84, -112, 74, 82, 12, 0, 0, 1)), ojo_='furia', mas='abierto', fase=.9, alas=1, abre=.4, y=6),
            self.q(atras=niebla((180, 60, 190, 110)), ojo_='furia', mas='abierto', boca=True, medio=G('translate(232 142) scale(1.05)', mano(0, 0, borde=K, manga='#5B8DEF', giro=66))+''.join(tentaculo(x, y, a, l, z, 12, 0, 0, v) for x, y, a, l, z, v in ((212, 126, 20, 84, 118, 1), (222, 118, -22, 96, 128, 1), (196, 176, 30, 74, -110, -1))), der=(), fase=.2, alas=1, abre=.8, y=-4),
            self.q(niebla((70, 192, 80, 30), (290, 192, 80, 30)), ojo_='calma', mas='cerrado', medio=manga+tentaculo(132, 134, 60, 70, -92, 12, 0, 0, -1)+espejo(tentaculo(132, 134, 60, 70, -92, 12, 0, 0, -1)), fase=.5, alas=.4)]
    # ---- de cuerpo entero
    def entero(self, i, y=0, abre=.35, alas=.6, ojo_='abierto', mas='nada', boca=False, brazos=None, pies=None):
        """De tres cuartos, encorvado, mirando a la derecha. ``pies``: [(x, alza)…], el de atrás primero."""
        y -= 30
        def pata(o, x, alza): kx = (o[0]+x)/2+15; return capas(f'M{o[0]} {o[1]+y:.0f} L{kx:.0f} {(o[1]+y+190-alza)/2:.0f} L{x:.0f} {190-alza:.0f}', [(K, 34), (PIEL, 27)])+G(f'translate({x+6:.0f} {190-alza:.0f}) rotate({-alza*.5:.0f})', P('M-22 14 C-24 -8 -4 -14 10 -8 C22 -4 30 4 28 14 Z', PIEL, K, 6), *[P(f'M{a-6} 3 L{a+13} 14 L{a-7} 15 Z', UNA, K, 4) for a in (30, 17, 4)])
        def br(o, c, m, g): return capas(f'M{o[0]} {o[1]} L{c[0]} {c[1]} L{m[0]} {m[1]}', [(K, 27), (PIEL, 20)])+G(f'translate({m[0]} {m[1]}) rotate({g}) scale(.72)', garra())
        b = brazos or [((236, 128), (262, 104), 40), ((184, 140), (222, 142), 70)]; b = [((c[0], c[1]+y), (m[0], m[1]+y), g) for c, m, g in b]
        al = lambda dx, dy, e: G(f'translate({dx} {dy+y:.0f}) scale({e})', ala(alas, 0, 0)); cab = G(f'translate(206 {62+y:.0f}) rotate(5) scale(.6) translate(-180 -92)', self.cabeza(ojo_, (3, 0), mas, abre, i/8, 18, boca, lado=14))
        torso = P(f'M124 {176+y:.0f} C108 {140+y:.0f} 128 {98+y:.0f} 172 {90+y:.0f} C212 {86+y:.0f} 226 {118+y:.0f} 218 {150+y:.0f} C212 {180+y:.0f} 150 {192+y:.0f} 124 {176+y:.0f} Z', PIEL, K, 8)+P(f'M170 {174+y:.0f} C202 {166+y:.0f} 212 {134+y:.0f} 206 {112+y:.0f} C190 {126+y:.0f} 172 {150+y:.0f} 170 {174+y:.0f} Z', VIENTRE)
        lomo = ''.join(P(f'M{a} {c+y:.0f} L{a-17} {c-13+y:.0f} L{a+7} {c-13+y:.0f} Z', UNA, K, 5) for a, c in ((124, 142), (134, 120)))
        return al(176, 110, .78)+br((206, 116+y), *b[0])+pata((188, 160), *pies[0])+lomo+torso+pata((152, 164), *pies[1])+al(146, 118, .92)+cab+br((168, 122+y), *b[1])
    def caminar(self):                  # pisa despacio y fuerte: el suelo se abre en luz verde
        PASO = 19; pisa = lambda f: (176+38-PASO*f, 0) if f < 4 else (176-38+PASO*(f-4)*1.0, (0, 22, 30, 18)[f-4])
        def q(i):
            y = (6, 1, -4, -2)[i % 4]; g = ''
            for k in range(8):              # cada pisada deja su grieta, que se va con el suelo
                if (i-k) % 4 == 0: x = 176+44-PASO*k; g += grietas(x-6, k/8, 1.25) if x > 44 else ''
            n = niebla((90-i % 4*8, 196, 80, 24), (290-i % 4*8, 198, 70, 20))
            b = (((238, 126), (264, 100+3*(i % 4)), 40), ((186, 142), (226, 146-3*(i % 4)), 70))
            return self.svg(g, self.entero(i, y, .5 if i % 4 == 0 else .25, (.95, .7, .4, .6)[i % 4], 'furia' if i % 4 == 0 else 'abierto', 'calma' if i in (0, 1) else 'nada', i == 0, b, [pisa((i+4) % 8), pisa(i)]), n)
        return [q(i) for i in range(8)]
    def transformar(self):              # lo tapa una ola negra, dentro solo se ven los ojos, y sale andando
        ola = 'M22 210 C16 130 40 40 116 -8 C176 -46 262 -40 312 8 C332 28 336 52 322 66 C308 44 282 36 262 48 C300 74 336 130 340 210 Z'
        agua = P(ola, AGUA, K, 9)+P('M44 178 C46 118 72 52 132 14 C178 -14 246 -16 292 10 M84 190 C86 140 104 96 142 64 M296 190 C290 150 276 116 256 92', s='#1C5A60', w=7)+P('M322 66 C308 44 282 36 262 48', s=CRESTA, w=8)+P('M30 130 C44 66 74 18 124 -4 C178 -34 256 -32 304 6', s=CRESTA, w=6)
        return [self.hundido(20, 172, .2, salpica((40, 120, -30, .9), (322, 118, 30, .9)), ojo_='furia', alas=.2, fase=.2), self.svg(agua, ojo(146, 104, -1, 'furia'), ojo(218, 104, 1, 'furia'), *[ojo(182+s*x, y, s, 'calma', (0, 0), e) for x, y, e in ((17, 66, .42), (47, 56, .5)) for s in (-1, 1)], salpica((30, 6, -40, 1), (340, -14, 40, .9))),
            self.svg(aplasta(.96, 1.05, self.entero(1, 0, 1, 1, 'furia', 'abierto', True, [((240, 100), (268, 66), 24), ((176, 146), (214, 160), 90)], [(208, 0), (140, 0)])), mar(196, .5, 5), salpica((48, 70, -40, 1), (92, 128, -20, .8), (320, 96, 40, 1), (300, 150, 30, .8)))]
    def bailar(self):                   # baila la sombra: él se balancea y ella se alza en cada golpe
        verde = ('#1F9E5F', '#54DB85', '#D6FFC2')
        def q(i):
            golpe = i % 2 == 0; s = (-1, 1)[i//2 % 2]; dob = i == 6; k = 1 if golpe else 0
            f = lambda x, h: llamas([(x-20, 212, 13, h*.6, -4), (x+20, 212, 13, h*.7, 5), (x, 212, 17, h, 3*s)], K, 8, verde)
            alta, baja = ((44, 138), (44, 78), -8), ((48, 156), (36, 136), -40)
            fig = self.figura_(ojo_='furia' if golpe else 'calma', mas='abierto' if dob else 'calma' if golpe else 'nada', abre=.8 if golpe else .05, boca=dob, fase=i/8, onda=24, alas=1 if golpe else .3, giro=7*s if golpe else 0, y=0 if golpe else 10, izq=alta if golpe and (s < 0 or dob) else baja, der=alta if golpe and (s > 0 or dob) else baja)
            return self.svg(G(f'rotate({-4*s if golpe else 0} 180 207)', gigante(k, 0, golpe)), f(48, 84 if golpe else 40), f(312, 84 if golpe else 40), G('translate(180 207) scale(.66) translate(-180 -207)', fig))
        return [q(i) for i in range(8)]

def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): escamas, pinchos y la mano con membranas."""
    b = 'M-28 -6 '+' '.join(f'L-30 {v} L-46 {v+4} L-31 {v+26}' for v in range(60, 860, 88))+' L-30 880 H30 '+' '.join(f'L31 {v+26} L46 {v+4} L30 {v}' for v in range(808, 40, -88))+' L28 -6 Z'
    esc = P(' '.join(f'M{a-8} {v} q8 11 16 0' for r, v in enumerate(range(34, 870, 26)) for a in ((-12, 8) if r % 2 else (-2,))), s=SOMBRA, w=5)
    mem = P('M-30 -88 C-22 -74 -18 -76 -10 -100 C-4 -78 4 -78 10 -100 C18 -76 22 -74 30 -88 L28 -30 H-28 Z M-46 -26 C-38 -36 -34 -44 -28 -56 L-10 -10 Z', MEMBRANA, K, 9)
    return G(f'translate({x} {y})', P(b, PIEL, K, 9), mem, manaza(PIEL, SOMBRA, K), P('M-23 -2 H23 V60 H-23 Z', PIEL), P('M-18 14 V880', s=LUZ, w=5), esc)

if __name__ == '__main__': Cthulhu.principal()
