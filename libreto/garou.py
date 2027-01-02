"""Dibuja los estados de Garou cósmico: python3 libreto/garou.py shell/assets/cat/keyboard/garou [estado…]

El monstruo que lleva el universo por dentro. Sin original en SVG: se dibuja todo, también idle/1 y
teclear, a partir de una ilustración.
Idea: presume de que sigue siendo él, pero cada vez es más cruel. Lo cuentan sus ojos: fríos cuando se
contiene y rojos cuando disfruta. Lo que toca (el aire, el suelo, el tiempo) se rompe.
"""
import math
import re
import gatolib
from gatolib import alza, capas_patas, aplasta, dentro, foto, grupo, onda, vuelta, Pieza, BAJO, C, G, Gato, P, capas, espejo, estrella, mano

K, HIELO, PELO, MECHA = '#0C0822', '#9BE4FF', '#34416F', '#86BCEB'
FILO, PUA, PUA2 = '#5688C4', '#232C54', '#3F5F9C'                   # lo que va detrás, más apagado, para que mande la cara
NOCHE, CARNE, VETA, UNA = '#1B1040', '#43278A', '#C13FC4', '#D8F6FF'
FRIO, CRUEL, ROSA, BLANCO, CINTA = '#EAFBFF', '#FF2350', '#FF62C8', '#FFFFFF', '#232A4D'
RAYO, AGUA, FUEGO, VERDE = '#B7F3FF', '#3FA9FF', '#FFC23D', '#C9FF4A'
DEFS = ('<defs><radialGradient id="nebula" cx=".5" cy=".42" r=".62"><stop offset="0" stop-color="#E24FD0"/><stop offset=".38" stop-color="#7A2FB4"/><stop offset=".75" stop-color="#2C1A66"/><stop offset="1" stop-color="#140C34"/></radialGradient>'
    '<radialGradient id="rostro" cx=".5" cy=".9" r=".85"><stop offset="0" stop-color="#C23FC6"/><stop offset=".4" stop-color="#5A2A9E"/><stop offset=".8" stop-color="#1D1348"/><stop offset="1" stop-color="#130B30"/></radialGradient>'
    '<radialGradient id="hondo" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#05030F"/><stop offset=".45" stop-color="#2A1766"/><stop offset=".8" stop-color="#9B35BE"/><stop offset="1" stop-color="#FF7AD8"/></radialGradient></defs>')

def sal(d):
    """El mismo dibujo hecho estatua: lo oscuro queda blanco, y lo que brillaba, gris y apagado."""
    def tinta(m):
        r, g, b = (int(m[2][k:k+2], 16) for k in (0, 2, 4)); v = (.3*r+.59*g+.11*b)/255; q = round(246-125*v); return f'{m[1]}="#{q:02X}{q:02X}{min(255, q+7):02X}"'
    return re.sub(r'(fill|stroke)="url\([^)]*\)"', r'\1="#F4F4FA"', re.sub(r'(fill|stroke)="#([0-9A-Fa-f]{6})"', tinta, d))
def rayas(*l, c=RAYO): return capas([' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l)], [(K, 15), (c, 8)])
def puntos(*l, c=BLANCO): return P(' '.join(f'M{x} {y} h.1' for x, y in l), s=c, w=5)

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba, que acaban en punta
def dedo(x, y, giro, largo, curva=0, a=7):
    """Una cuchilla: ancha en el nudillo y afilada."""
    m = largo*.62
    return G(f'translate({x} {y}) rotate({giro})', P(f'M{-a} 4 C{-a-1} {-m*.6:.0f} {-a*.7+curva*.4:.0f} {-m:.0f} {curva} {-largo} C{a+curva*.5:.0f} {-m:.0f} {a+1} {-m*.5:.0f} {a} 4 Z', CARNE, HIELO, 5), P(f'M{-a*.55+curva*.45:.0f} {-m*.92:.0f} L{curva} {-largo} L{a*.55+curva*.45:.0f} {-m*.92:.0f} Z', UNA))
def abierta(): return G('', dedo(12, -8, 58, 36, 4), dedo(-12, -18, -30, 40, 3), dedo(-4, -22, -8, 46, 1), dedo(6, -21, 14, 44, -2), C(0, -12, 17, 16, CARNE, HIELO, 5), C(-1, -11, 9, 8, VETA))
def garra(): return G('', dedo(12, -8, 74, 34, -9), dedo(-13, -17, -44, 40, 15), dedo(-5, -22, -18, 44, 13), dedo(6, -21, 10, 42, 9), C(0, -12, 17, 16, CARNE, HIELO, 5), C(-1, -11, 9, 8, VETA))
def puno(): return G('', P('M-18 -2 C-23 -26 -15 -35 0 -35 C16 -35 23 -25 19 -2 C10 8 -10 8 -18 -2 Z', CARNE, HIELO, 6), P('M-8 -32 V-17 M2 -33 V-17 M11 -30 V-17', s=HIELO, w=4), P('M-13 -8 C-4 -2 6 -2 13 -8', s=VETA, w=5))
def plana(): return G('', dedo(9, -6, 40, 30, 0), dedo(-7, -16, -6, 44, 5), dedo(6, -16, 5, 47, -3), dedo(0, -17, 0, 52, 0), C(0, -9, 14, 14, CARNE, HIELO, 5), P('M-8 -14 H8 V-2 H-8 Z', CARNE))
def nudillos(): return G('', *(dedo(x, 6, 180+g, 27, 0, 6) for x, g in ((-19, 8), (-7, 2), (6, -3), (18, -9))), P('M-26 12 C-28 -6 -15 -15 0 -15 C15 -15 28 -6 26 12 C14 17 -14 17 -26 12 Z', CARNE, HIELO, 6), P('M-12 -3 C-4 -7 6 -7 13 -3', s=VETA, w=5))
MANOS = {'abierta': abierta, 'garra': garra, 'puno': puno, 'plana': plana, 'nudillos': nudillos}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(112, 200), w=22, salado=False, s=1):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Con púas por fuera del antebrazo."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; n = math.hypot(e-c, f-d) or 1; ux, uy = (e-c)/n, (f-d)/n; l = -1 if uy < 0 else 1
    pua = lambda t: (lambda x, y: f'M{x:.0f} {y:.0f} L{x+l*uy*25-ux*16:.0f} {y-l*ux*25-uy*16:.0f} L{x+ux*17:.0f} {y+uy*17:.0f} Z')(c+ux*n*t+l*uy*7, d+uy*n*t-l*ux*7)
    r = P(' '.join(map(pua, (.02, .42))), PELO, HIELO, 5)+capas(f'M{a} {b} L{c} {d} L{e} {f}', [(HIELO, w+9), (CARNE, w)])+P(f'M{a} {b} L{c} {d} L{e} {f}', s=VETA, w=7)+puntos((round((a+c)/2), round((b+d)/2)), (round((c+e)/2)+3, round((d+f)/2)))+G(f'translate({e} {f}) rotate({giro})'+(f' scale({s})' if s != 1 else ''), MANOS[m]())
    r = sal(r) if salado else r; r = espejo(r) if lado > 0 else r; return f'<g class="brazo{lado}">{r}</g>' if gatolib.SUELTO else r      # con nombre, para que anima.py no tome uno por otro
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): cuatro dedos como cuchillas, en ±40 y ±14."""
    hoja = lambda b, p, q, g: P(f'M{b-9} -44 C{b-13+g} -84 {p-9} {q+44} {p} {q} C{p+9} {q+44} {b+13+g} -84 {b+9} -44 Z', CARNE, HIELO, 6)+P(f'M{p-6} {q+40} L{p} {q} L{p+6} {q+40} L{p} {q+52} Z', UNA)
    puas = ' '.join(f'M{s*24} {v} L{s*48} {v-34} L{s*24} {v+34} Z' for v in range(70, 860, 96) for s in (-1, 1))
    return G(f'translate({x} {y})', P(puas, PELO, HIELO, 6), P('M-24 -14 H24 V880 H-24 Z', CARNE, HIELO, 8), P('M-8 36 C10 160 -14 300 6 440 C14 600 -10 720 2 880', s=VETA, w=13),
        P('M18 -8 C34 -14 46 -34 52 -66 C36 -56 18 -46 10 -34 Z', CARNE, HIELO, 6), hoja(-23, -40, -128, -4), hoja(23, 40, -128, 4), hoja(-8, -14, -148, -1), hoja(8, 14, -148, 1),
        P('M-34 -40 C-34 -58 34 -58 34 -40 C34 -16 26 -4 22 4 H-22 C-26 -4 -34 -16 -34 -40 Z', CARNE, HIELO, 6), P('M-20 -8 H20 V24 H-20 Z', CARNE), C(0, -26, 17, 14, VETA), puntos((-14, 60), (12, 110), (-6, 190), (14, 260), (-13, 330), (8, 420)))

# ---- cosas
def grieta(x, y, alto, ancho, giro=0):
    """El aire roto: un tajo en zigzag con el espacio al otro lado."""
    ys = [-1, -.62, -.3, .02, .34, .66, 1]; izq = [0, -.7, -.5, -1, -.62, -.8, 0]; der = [0, .5, .9, .6, 1, .45, 0]; z = [0, 7, -7, 6, -6, 5, 0]
    p = [f'{(ancho*a+b):.0f} {alto*c:.0f}' for a, b, c in zip(izq, z, ys)]+[f'{(ancho*a+b):.0f} {alto*c:.0f}' for a, b, c in list(zip(der, z, ys))[::-1]]; d = 'M'+' L'.join(p)+' Z'
    return G(f'translate({x} {y}) rotate({giro})', P(d, s=K, w=20), P(d, s=ROSA, w=12), P(d, 'url(#hondo)' if ancho > 14 else BLANCO, BLANCO, 5))
def dedazos(x, y, s=1):
    """Las puntas de una mano que agarra un borde desde el otro lado."""
    return G(f'translate({x} {y}) scale({s} 1)', *(dedo(6, k*17-26, -84+k*5, 36, -5, 7) for k in range(4)))
def cascote(x, y, r, giro=0, c=HIELO, k=K): return G(f'translate({x} {y}) rotate({giro})', P(f'M{-r} {r*.4:.0f} L{-r*.1:.0f} {-r} L{r} {-r*.1:.0f} L{r*.2:.0f} {r*.8:.0f} Z', c, k, 5))
def portal(rx, ry, f=0):
    arcos = ' '.join(f'M{rx*k*math.cos(a):.1f} {ry*k*math.sin(a):.1f} A{rx*k:.1f} {ry*k:.1f} 0 0 1 {rx*k*math.cos(a+1.5):.1f} {ry*k*math.sin(a+1.5):.1f}' for k, d in ((.78, 0), (.5, 1)) for a in (math.tau*(f+j/2)+d for j in range(2)))
    return C(0, 0, rx, ry, 'none', K, 17)+C(0, 0, rx, ry, 'url(#hondo)', ROSA, 8)+P(arcos, s=RAYO, w=4)
def esfera(x, y, r, a, c=FUEGO):
    """El tiempo, en un reloj roto: ``a`` son los grados de la aguja larga."""
    t = ' '.join(f'M{x+r*.8*math.cos(k*math.tau/12):.1f} {y+r*.8*math.sin(k*math.tau/12):.1f} L{x+r*.97*math.cos(k*math.tau/12):.1f} {y+r*.97*math.sin(k*math.tau/12):.1f}' for k in range(12)); g = math.radians(a)
    return C(x, y, r, r, 'none', K, 17)+C(x, y, r, r, 'none', c, 8)+P(t, s=K, w=11)+P(t, s=c, w=5)+capas(f'M{x} {y} L{x+r*.72*math.sin(g):.0f} {y-r*.72*math.cos(g):.0f} M{x} {y} L{x+r*.45*math.sin(g/12+2):.0f} {y-r*.45*math.cos(g/12+2):.0f}', [(K, 14), (c, 6)])

class Garou(Gato):
    defs, marco, cx, borde, color1, color2 = DEFS, '', 180, K, ROSA, HIELO
    inclina = 3
    movido = {'pensar': dict(fino=4), 'caminar': None}
    def reposo(self): return self.busto()

    # ---- la cabeza
    def ojos(self, t, mira):
        r = ''
        for s in (-1, 1):
            x, y = 180+s*32, 109; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
            if t == 'cerrado': r += P(f'M{q(-17, 7)} L{q(23, -7)}', s=HIELO, w=7); continue
            if t == 'feliz': r += P(f'M{q(-19, 9)} C{q(-10, -12)} {q(12, -20)} {q(27, -12)} C{q(14, -6)} {q(-2, 0)} {q(-19, 9)} Z', CRUEL, BLANCO, 4); continue
            forma, c = {'calma': (f'M{q(-21, 7)} L{q(31, -14)} C{q(30, 10)} {q(6, 20)} {q(-21, 7)} Z', FRIO), 'cruel': (f'M{q(-21, 8)} L{q(32, -17)} C{q(30, 11)} {q(4, 21)} {q(-21, 8)} Z', CRUEL),
                'grande': (f'M{q(-20, 6)} C{q(-14, -14)} {q(16, -27)} {q(29, -14)} C{q(31, 8)} {q(8, 22)} {q(-9, 17)} C{q(-17, 14)} {q(-20, 11)} {q(-20, 6)} Z', CRUEL),
                'susto': (f'M{q(-19, 2)} C{q(-18, -22)} {q(24, -26)} {q(25, 0)} C{q(24, 24)} {q(-16, 24)} {q(-19, 2)} Z', BLANCO)}[t]
            pupila = {'calma': C(x+s*5+mira[0], y+1+mira[1]*.4, 4, 5, '#2F7BE0'), 'cruel': C(x+s*6+mira[0], y+1+mira[1]*.5, 4.5, 6, BLANCO), 'grande': C(x+s*6+mira[0], y-2+mira[1], 5, 6, BLANCO), 'susto': C(x+s*3+mira[0], y+mira[1], 4.5, 4.5, K)}[t]
            r += G('', P(forma, c, K, 5), pupila)
        return r
    def boca(self, t):
        if t == 'w': return P('M160 146 C172 152 188 150 201 140', s=HIELO, w=6)
        if t == 'o': return P('M168 146 C170 134 190 134 192 146 C192 160 168 160 168 146 Z', K, HIELO, 5)
        if t == 'mueca': return P('M152 143 C168 135 192 135 208 143 C202 156 158 156 152 143 Z', BLANCO, K, 5)+P('M163 138 V151 M174 137 V153 M186 137 V153 M197 138 V151', s=K, w=3.5)
        if t == 'feliz': return P('M142 133 C160 146 200 146 218 131 C212 154 198 163 180 163 C162 163 148 154 142 133 Z', BLANCO, K, 5)+P('M147 146 L156 143 L163 154 L171 145 L180 157 L189 145 L197 154 L204 142 L213 143', s=K, w=4)
        return P('M141 131 C160 142 200 142 219 130 C217 162 198 173 180 173 C162 173 143 162 141 131 Z', '#5C0A3C', K, 5)+P('M147 135 L155 148 L163 139 L171 152 L180 141 L189 152 L197 139 L205 148 L213 134 C198 141 162 141 147 135 Z M156 164 L164 156 L172 168 L180 159 L188 168 L196 156 L204 164 C192 172 168 172 156 164 Z', BLANCO)
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False, punta=True):
        """``punta``: False, con un pico del pelo roto (la estatua)."""
        pelo = P('M118 110 C104 82 '+('94 44 88 9' if punta else '100 62 98 46 L112 52 L118 38')+' C124 18 160 34 180 62 C200 34 236 18 272 9 C266 44 256 82 242 110 Z', PELO, HIELO, 7)
        mechas = P(('M102 30 C108 48 116 62 128 74 ' if punta else '')+'M126 36 C136 46 146 56 154 70 M258 30 C252 48 244 62 232 74 M234 36 C224 46 214 56 206 70 M112 78 L122 94 M248 78 L238 94', s=MECHA, w=6)
        cara = P('M116 88 C134 76 160 80 180 92 C200 80 226 76 244 88 C248 126 218 164 180 184 C142 164 112 126 116 88 Z', 'url(#rostro)', HIELO, 7)
        raja = P('M206 84 L201 93 L209 100 M203 122 L208 131 L202 139', s=K, w=5)
        return G('', pelo, mechas, cara, puntos((134, 96), (150, 92), (180, 108), (176, 122), (228, 96), (222, 134), (140, 134), (190, 98), (184, 172)), estrella(180, 126, 9, RAYO), raja, G('', self.ojos(ojo, mira)), G('', self.boca(boca)))

    # ---- medio cuerpo tras la barra
    def cintas(self, v=0):
        a = f'M124 176 C104 148 {88+v*3:.0f} 146 {58+v*5:.0f} 130 C{26+v*8:.0f} 112 {46+v*10:.0f} 74 {18+v*14:.0f} 30 C{66+v*10:.0f} 68 {50+v*8:.0f} 100 {70+v*5:.0f} 112 C{100+v*3:.0f} 126 122 132 146 164 Z'
        b = f'M236 176 C256 148 {270+v*3:.0f} 138 {298+v*5:.0f} 120 C{328+v*8:.0f} 100 {310+v*10:.0f} 64 {342+v*12:.0f} 20 C{294+v*10:.0f} 60 {306+v*8:.0f} 88 {286+v*5:.0f} 102 C{258+v*3:.0f} 118 236 130 214 164 Z'
        return G('', *(P(d, CINTA, FILO, 6) for d in (a, b)))
    def hombrera(self, lado):
        hojas = [(98, 160, 52, 104, 128, 140), (84, 174, 24, 136, 112, 156), (78, 192, 14, 172, 104, 172)]
        d = ''.join(P(f'M{x} {y} C{x-14} {y-22} {(x+a)/2-8:.0f} {b+16} {a} {b} C{(x+a)/2+14:.0f} {b+4} {u-14} {v-12} {u} {v} L132 206 L{x} {y+14} Z', PUA, FILO, 6)+P(f'M{a+18} {b+14} L{x+8} {y-10}', s=PUA2, w=6) for x, y, a, b, u, v in hojas)
        return espejo(d) if lado > 0 else G('', d)
    def cuerpo(self): return G('', self.hombrera(-1), self.hombrera(1), P('M100 216 C102 184 128 166 156 162 H204 C232 166 258 184 260 216 Z', 'url(#nebula)', HIELO, 7), C(180, 200, 15, 13, K, ROSA, 4), puntos((126, 196), (140, 206), (150, 186), (222, 192), (236, 206), (208, 206)))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (68, 166), (52, 178), 0, 'nudillos'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*132} 214)', brazo(lado, (48, y+40), (48, y), 0, 'abierta', (48, 232)))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, cinta=0, salado=(), tras='', **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda.
        ``tras``: lo que va entre la cabeza y los brazos. ``salado``: lo que ya es estatua, de 'izq', 'der', 'cuerpo' y 'cabeza'."""
        f = lambda n, d: sal(d) if n in salado else d
        b = lambda l, n, v: (f(n, self.apoyada(l)) if v is None else brazo(l, *v[:4], salado=n in salado, **(v[4] if len(v) > 4 else {})) if v else '')
        return (f('cuerpo', self.cintas(cinta))+G(f'translate({x*.4:g} {max(0, y)})' if x or y > 0 else '', f('cuerpo', self.cuerpo()))+G(f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else '', f('cabeza', self.cabeza(**p)))+tras+b(-1, 'izq', izq)+b(1, 'der', der))
    def garou(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # pesca una estrella con dos dedos, la mira, la aplasta y le gusta
        q = self.garou; b = lambda x, y, g, m: ((42, 140), (x, y), g, m); polvo = ''.join(estrella(x, y, r, FUEGO, K, 4) for x, y, r in ((22, 52, 9), (40, 26, 11), (72, 18, 9), (92, 44, 7)))
        return {1: q(top=0), 2: q(estrella(56, 26, 20, FUEGO, K, 5), izq=b(50, 104, -8, 'abierta'), mira=(-7, -4), cinta=.4), 3: q(estrella(62, 44, 20, FUEGO, K, 5, 20), izq=b(54, 96, 0, 'garra'), mira=(-7, 0), giro=-4, cinta=.8),
            4: q(polvo, izq=b(54, 92, 0, 'puno'), ojo='grande', boca='feliz', mira=(-5, 0), giro=-5, cinta=.4), 5: q(ojo='feliz', boca='feliz', giro=3, y=3, cinta=-.4), 6: q(ojo='cerrado', y=2)}
    def hablando(self):                 # frío, sin mover una ceja; al final los ojos se le ponen rojos
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return self.dichos(q(), q(boca='o', cinta=.15), q(boca='abierta', cinta=.3), q(boca='mueca', cinta=.1), q(boca='feliz', cinta=.25, giro=2), q(ojo='grande', boca='abierta', cinta=.9, y=-7))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 8)), q(ojo='grande', boca='abierta', mira=(0, 6), cinta=.6),
            alza(brazo, ((68, 166), (52, 178), 0, 'nudillos'), ((46, 156), (50, 100), -4, 'garra'), self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        alto, bajo = ((46, 156), (50, 100), -4, 'garra'), ((48, 166), (56, 206), 180, 'abierta')
        q = lambda l, **p: self.svg(self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, y=4, **p), top=0, bajo=BAJO)
        return [q(-1, mira=(-5, 8)), q(1, ojo='grande', boca='abierta', mira=(5, 6))]
    def saludar(self):                  # raja el aire, abre la herida con las dos manos y sale; luego te llama con la garra
        ven = lambda g, m, **p: self.garou(izq=((42, 138), (46, 92), g, m), rubor=False, **p)
        solo = lambda s, y, **p: G(f'translate({180-180*s:.1f} {y-110*s:.1f}) scale({s})', self.cabeza(**p))
        return [self.svg(grieta(180, 90, 66, 5, 8), rayas((132, 50, 112, 36), (232, 126, 252, 138), c=BLANCO)),
            self.svg(grieta(180, 84, 112, 26, 5), dedazos(166, 92, 1), dedazos(196, 84, -1)),
            self.svg(grieta(180, 82, 124, 74, 3), solo(.62, 88, ojo='cruel', boca='feliz'), dedazos(112, 96, 1), dedazos(250, 90, -1)),
            self.garou(*(cascote(x, y, r, g) for x, y, r, g in ((30, 20, 14, 10), (80, -30, 11, 50), (284, -28, 13, 80), (336, 22, 12, 20))), atras=grieta(180, 78, 128, 112), y=-6, ojo='grande', boca='abierta', izq=((46, 124), (46, 76), -12, 'garra'), der=((46, 124), (46, 76), -12, 'garra')),
            ven(-10, 'abierta', ojo='cruel', boca='feliz', giro=-4, atras=grieta(196, 60, 100, 56, 6)), ven(8, 'garra', ojo='feliz', boca='feliz', giro=3, cinta=.8, atras=grieta(196, 40, 80, 20, 6)), ven(-10, 'abierta', ojo='cruel', boca='feliz', giro=-4), ven(8, 'garra', ojo='feliz', boca='feliz', giro=3, cinta=.8)]
    def despedir(self):                 # enseña el puño del tiempo, y le cuesta volverse una estatua de sal
        g = ((44, 134), (70, 92), 4, 'puno', dict(s=1.25)); golpe = ((40, 184), (66, 162), -6, 'puno', dict(s=2)); ceniza = lambda *l: ''.join(cascote(x, y, r, x*7 % 90, '#EDEEF6', '#7F8598') for x, y, r in l)
        monton = P('M4 214 C34 176 70 188 104 176 C140 188 170 166 206 178 C246 164 296 178 354 214 Z', '#FFFFFF', '#6E748A', 7)+P('M96 206 h16 M206 204 h18 M262 208 h12', s='#B9BDCB', w=5)
        grietas = P('M130 104 L142 112 L138 126 L148 134 M226 92 L218 104 L228 116 M150 190 L160 200 L154 210 M222 186 L214 198', s='#7F8598', w=5)
        dura = dict(izq=golpe, x=22, giro=5, salado=('izq', 'der', 'cuerpo', 'cabeza'))
        return [self.garou(izq=((42, 138), (46, 92), -10, 'abierta'), ojo='cruel', boca='feliz', giro=-3), self.garou(esfera(70, 66, 52, 60), izq=g, ojo='cruel', boca='feliz', mira=(-7, -3), giro=-4, cinta=.5),
            self.garou(tras=esfera(68, 122, 58, -150), atras=esfera(128, 74, 112, 40, ROSA), izq=golpe, ojo='grande', boca='abierta', x=22, y=4, giro=5, cinta=1),
            self.garou(ceniza((28, 72, 10), (62, 58, 8), (98, 74, 9)), izq=golpe, salado=('izq',), ojo='susto', boca='o', mira=(-7, 7), x=22, giro=5),
            self.garou(ceniza((26, 70, 9), (60, 48, 8), (322, 84, 10), (300, 50, 8)), izq=golpe, salado=('izq', 'der', 'cuerpo'), ojo='susto', boca='mueca', mira=(-5, 9), x=22, giro=5),
            self.garou(G('translate(22 0) rotate(5 180 190)', grietas), ojo='susto', boca='mueca', **dura),
            self.garou(G('translate(22 0) rotate(5 180 190)', grietas), monton, ceniza((104, 2, 10), (82, 34, 8), (62, 62, 9), (96, 60, 6)), ojo='cerrado', boca='mueca', punta=False, **dura)]
    def pensar(self):                   # bucle: repasa sus katas con los ojos cerrados, y las manos dejan estela de estrellas
        def q(i):
            f = i/8; r = ''; b = []
            for l, fase in ((-1, 0), (1, .5)):
                a = 360*(f+fase); cx, cy = 180+l*126, 74; h = math.radians(a); x, y = 58+28*math.cos(h), cy+36*math.sin(h)
                arco = 'M'+' L'.join(f'{37*math.cos(-k*.35):.0f} {37*math.sin(-k*.35):.0f}' for k in range(1, 12)); d = G(f'rotate({a:.1f})', capas(arco, [(K, 21), (AGUA, 13), (RAYO, 4)]), *(estrella(37*math.cos(-k), 37*math.sin(-k), n, BLANCO, K, 4) for k, n in ((2, 18), (3.4, 13))))
                r += G(f'translate({cx} {cy}) scale({-l} 1)' if l > 0 else f'translate({cx} {cy})', d); b.append(((40+6*math.cos(h), 150+5*math.sin(h)), (round(x, 1), round(y+14, 1)), 12*math.cos(h), 'plana'))
            return self.garou(tras=r, izq=b[0], der=b[1], ojo='cerrado', giro=2.5*onda(f), y=2+2*onda(f, 2), cinta=onda(f))
        return vuelta(q)
    def visita(self, x, y, como='sana'):
        """La mano que se acerca demasiado. La manga no cambia, y así al moverse es siempre la misma mano."""
        piel, borde = {'sana': ('#FFD0A6', K), 'rayosx': (NOCHE, VERDE), 'quemada': ('#6B4A4E', K)}[como]; d = ''.join(re.findall(r'<path[^>]*/>', mano(0, 0, piel, '#3E9E6B', borde))[2:])
        huesos = ' '.join(f'M{a*.6:.0f} -24 L{a} -13 M{a*1.03:.0f} -7 L{a*1.1:.0f} {b-1}' for a, b in ((-21, 6), (-7, 12), (7, 12), (21, 6)))+' M18 -27 L36 -17'
        return G(f'translate({x} {y})', capas('M0 -34 V-300', [(K, 44), ('#3E9E6B', 32)]), G('', d, P(huesos, s=BLANCO, w=6)+P('M-14 -34 H14', s=BLANCO, w=8) if como == 'rayosx' else ''))
    def caricia(self):                  # la mano no llega: su radiación la para, la deja en los huesos y la echa chamuscada
        m = self.visita
        def onda_(r, c): return capas(f'M{180-r} {66-r*.1:.0f} C{180-r*.8:.0f} {30-r*.62:.0f} {180+r*.8:.0f} {30-r*.62:.0f} {180+r} {66-r*.1:.0f}', [(K, 16), (c, 8)])
        brasas = ''.join(P(f'M{x} {y} q-7 -9 0 -18 q7 -9 0 -18', s=K, w=12)+P(f'M{x} {y} q-7 -9 0 -18 q7 -9 0 -18', s='#C9C6D6', w=5) for x, y in ((128, -4), (236, -8)))
        ofrece = ((42, 134), (48, 90), -8, 'garra')
        return [self.garou(m(180, -16), mira=(0, -8), y=4), self.garou(onda_(96, ROSA), onda_(134, VERDE), m(180, -30), ojo='cruel', boca='w', mira=(0, -8), y=12, cinta=.5),
            self.garou(onda_(116, VERDE), onda_(154, ROSA), m(174, -22, 'rayosx'), ojo='cruel', boca='feliz', mira=(0, -8), y=14, cinta=-.5), self.garou(onda_(98, ROSA), onda_(136, VERDE), m(188, -26, 'rayosx'), ojo='grande', boca='feliz', mira=(0, -6), y=12, cinta=.8),
            self.garou(m(180, -34, 'quemada'), brasas, ojo='feliz', boca='abierta', y=8, giro=-4, cinta=-.6), self.garou(ojo='cruel', boca='feliz', izq=ofrece, giro=4, cinta=.4)]

    # ---- de cuerpo entero: cae sin fin, de un portal al siguiente
    def cayendo(self):
        """[piezas] del cuerpo, que baja hacia la derecha con las garras por delante; la cabeza, en 0,0."""
        pierna = lambda d, c, t, h: G('', G(f'translate({t[0]} {t[1]}) rotate({h})', P('M-13 6 C-14 -10 -8 -34 4 -52 C10 -34 14 -10 13 6 Z', c, HIELO, 6)), capas(d, [(HIELO, 32), (c, 23)]))
        cinta = lambda d, f0, eje: Pieza(capas(d, [(HIELO, 17), (CINTA, 9)]), eje=eje, giro=lambda f: 7*onda(f, 2, f0))
        torso = P('M-26 26 C-62 6 -88 -30 -88 -62 C-74 -78 -54 -80 -42 -72 C-16 -56 12 -28 24 4 Z', 'url(#nebula)', HIELO, 7)+puntos((-66, -56), (-50, -40), (-60, -28), (-30, -30))
        pua = lambda *l: P(' '.join(f'M{a} {b} L{c} {d} L{e} {g} Z' for a, b, c, d, e, g in l), PELO, HIELO, 6)
        garras = lambda t, h: G(f'translate({t[0]} {t[1]}) rotate({h}) scale(1.05)', garra())
        return [cinta('M-44 -40 C-70 -96 -40 -120 -64 -176', 0, (-44, -40)), cinta('M-60 -28 C-112 -56 -112 -96 -150 -112', .4, (-60, -28)),
            Pieza(pierna('M-66 -62 L-68 -104 L-100 -112', '#32206C', (-100, -112), -70), eje=(-66, -62), giro=lambda f: 5*onda(f, 2, .3)), Pieza(pierna('M-56 -64 L-84 -92 L-98 -128', CARNE, (-98, -128), -20), eje=(-56, -64), giro=lambda f: 5*onda(f, 2)),
            Pieza(G('', capas('M8 -18 L52 -4 L62 32', [(HIELO, 28), (CARNE, 19)]), garras((62, 32), 168))), Pieza(pua((-8, -34, 26, -66, 24, -14), (6, -26, 52, -46, 30, -4))+torso+pua((-50, 0, -88, 10, -34, 22), (-36, 14, -64, 40, -14, 30))),
            Pieza(G('', capas('M-26 16 L-34 54 L-6 82', [(HIELO, 28), (CARNE, 19)]), garras((-6, 82), 158)), eje=(-26, 16), giro=lambda f: 4*onda(f, 2)),
            Pieza(G('rotate(14) scale(.56) translate(-180 -110)', self.cabeza('grande', 'abierta', (4, 6))))]
    def caida(self):
        """El portal de arriba lo escupe y el del suelo se lo traga; asoma por uno antes de acabar de irse por el otro."""
        A, S, T = (92, -28), (250, 196), 1.3
        def cae(d):                     # va por su propio eje, y crece según baja con los pies en el portal: así sale de uno y cabe en el otro
            u = lambda f: (f+d if f+d <= T else 1)/T; b = lambda f: 400*u(f)**1.3; t = lambda f: .02+.92*min(1, b(f)/160)
            return grupo(*self.cayendo(), eje=(0, 0), x=lambda f: A[0]+.7*b(f), y=lambda f: A[1]+b(f), sx=t, sy=t, ve=(lambda f: f < T-1 or f == 1) if d else (lambda f: f < 1), corta=True)      # la segunda espera escondida donde acaba la primera, y le toma el relevo
        boca = lambda p, rx, ry, fase: Pieza(G(f'translate({p[0]} {p[1]})', portal(rx, ry)), eje=p, sx=lambda f: 1+.05*onda(f, 2, fase), sy=lambda f: 1+.1*onda(f, 2, fase))
        labio = Pieza(capas(f'M{S[0]-74} {S[1]} C{S[0]-60} {S[1]+18} {S[0]+60} {S[1]+18} {S[0]+74} {S[1]}', [(K, 17), (ROSA, 8)]), eje=S, sx=lambda f: 1+.05*onda(f, 2, .5), sy=lambda f: 1+.1*onda(f, 2, .5))
        return [boca(A, 62, 17, 0), boca(S, 74, 13, .5), cae(1), cae(0), labio]
    def fluido(self): return super().fluido() | {'caminar': (self.caida(), 960, 48, 0, 0)}
    def caminar(self): return [self.svg(foto(self.caida(), i/8)) for i in range(8)]
    def transformar(self):              # abre el suelo de un tajo, se deja caer y sale por arriba
        hoyo = lambda rx, ry: G('translate(180 192)', portal(rx, ry)); labio = lambda rx: capas(f'M{180-rx} 192 C{180-rx*.8:.0f} 212 {180+rx*.8:.0f} 212 {180+rx} 192', [(K, 17), (ROSA, 8)])
        return [self.garou(labio(150), atras=hoyo(150, 24), y=16, ojo='cruel', boca='feliz', mira=(0, 8), izq=((46, 130), (56, 84), -10, 'garra'), der=((46, 130), (56, 84), -10, 'garra')),
            self.svg(hoyo(120, 24), G('translate(0 152)', self.cabeza('cruel')), labio(120), rayas((60, 130, 48, 104), (300, 130, 312, 104), (96, 104, 90, 84), (264, 104, 270, 84))), self.svg(foto(self.caida(), .5))]
    def bailar(self):                   # una técnica definitiva por golpe: agua que rompe rocas, tajos, puño nuclear y rayos gamma
        guardia = ((46, 164), (72, 146), 14, 'puno')
        def agua(): return capas(['M334 78 C344 6 262 -42 180 -34 C110 -26 60 -6 34 44', 'M318 34 C306 -2 250 -18 196 -12 C140 -4 96 10 70 40', 'M336 104 C338 150 324 176 296 192'], [(K, 25), (AGUA, 17), (RAYO, 6)])
        def tajos(): return ''.join(capas([' '.join(f'M{180+l*(98+k*25)} {-34+k*8} Q{180+l*(120+k*22)} {40+k*8} {180+l*(72+k*29)} {112+k*10}' for k in range(3))], [(K, 21), (c, 13), (BLANCO, 5)]) for l, c in ((-1, ROSA), (1, ROSA)))
        def nuclear(x, y):
            pico = lambda r: P('M'+' L'.join(f'{x+(r if k % 2 else r*.6)*math.cos(math.tau*k/20):.0f} {y+(r if k % 2 else r*.6)*math.sin(math.tau*k/20):.0f}' for k in range(20))+' Z', FUEGO if r > 40 else '#FFF6CF', K if r > 40 else None, 7)
            return G('', pico(66), pico(36), *(G(f'translate({x} {y}) rotate({g})', C(0, 0, 66, 20, 'none', K, 15), C(0, 0, 66, 20, 'none', VERDE, 7)) for g in (28, -28)))
        def gamma(): return G('', *(G(f'rotate({-l*6} {180+l*118} 70)', P(f'M{180+l*118-18} 74 L{180+l*118-38} -42 H{180+l*118+38} L{180+l*118+18} 74 Z', ROSA, K, 8), P(f'M{180+l*118-8} 70 L{180+l*118-19} -38 H{180+l*118+19} L{180+l*118+8} 70 Z', BLANCO)) for l in (-1, 1)))
        def q(i):
            s = (1, 0, -1, 0)[i % 4]
            if i % 2: return self.garou(izq=guardia, der=guardia, ojo='cruel', boca='w', y=11, cinta=(.5, -.5)[i//2 % 2])
            if i == 0: return self.garou(atras=agua(), x=7, giro=6, y=-4, ojo='grande', boca='feliz', der=((40, 142), (38, 96), -18, 'plana'), izq=((46, 156), (62, 124), 40, 'plana'), cinta=-1)
            if i == 2: return self.garou(tras=tajos(), y=-6, ojo='feliz', boca='abierta', izq=((42, 150), (58, 118), 24, 'garra'), der=((42, 150), (58, 118), 24, 'garra'), cinta=.4)
            if i == 4: return self.garou(tras=nuclear(74, 18), x=-3, giro=-6, y=-4, ojo='grande', boca='feliz', izq=((44, 146), (68, 92), -4, 'puno', dict(s=1.4)), der=guardia, cinta=1)
            return self.garou(atras=gamma(), y=-6, ojo='grande', boca='abierta', izq=((46, 142), (62, 98), -8, 'abierta'), der=((46, 142), (62, 98), -8, 'abierta'), cinta=-.4)
        return [q(i) for i in range(8)]

if __name__ == '__main__': Garou.principal()
