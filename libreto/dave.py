"""Dibuja los estados de Dave el Loco: python3 libreto/dave.py shell/assets/cat/keyboard/dave [estado…]

Un vecino de barba pelirroja con un cazo por sombrero. Sin original en SVG: se dibuja todo,
también idle/1 y teclear, a partir de una ilustración.
Idea: el cazo tiene vida propia, y lo que hay bajo la barra es su jardín.
"""
import math
import gatolib
from gatolib import alza, capas_patas, aplasta, dentro, BAJO, C, G, Gato, P, SUELO, capas, corazon, espejo, estrella, manaza, mano, nota, salto, vuelta

K, PIEL, SOMBRA, ROSA = '#2A1710', '#F4BC92', '#CF8A5F', '#E98F6E'
BARBA, BARBA2, CEJA = '#C9561B', '#E67C33', '#8F3A10'
CAMISA, PLIEGUE, VAQUERO, ZAPATO = '#E6E8F7', '#A9AED0', '#3E4C86', '#A58A66'
ACERO, BRILLO, GRIS = '#9AA3AE', '#D5DBE2', '#6B7480'
TIERRA, TERRON, VERDE, HIERBA, TALLO = '#7A4B2A', '#A36A3D', '#6FBF4A', '#8FDB4F', '#1F5A2B'
ZOMBI, ZOMBI2, SOL, ROJO = '#8FAE7C', '#5E7D52', '#FFCB2E', '#D93A2F'

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba
def abierta():
    d = 'M-13 -18 L-20 -39 M-4 -22 L-6 -47 M7 -22 L9 -46 M16 -17 L24 -35 M12 -8 L31 -14'
    return P(d, s=K, w=18)+C(1, -13, 18, 18, PIEL, K, 6)+P(d, s=PIEL, w=11)+P('M-8 -10 C-2 -16 8 -15 13 -9', s=SOMBRA, w=3)
def puno(): return P('M-18 -2 C-23 -26 -15 -35 0 -35 C16 -35 23 -25 19 -2 C10 8 -10 8 -18 -2 Z', PIEL, K, 6)+P('M-7 -32 V-19 M3 -33 V-19 M12 -30 V-19', s=SOMBRA, w=3)
def nudillos(): return P('M-25 21 C-29 4 -16 -9 0 -9 C16 -9 29 4 26 21 Z', PIEL, K, 6)+P('M-11 19 V8 M1 19 V7 M13 19 V8', s=SOMBRA, w=3.5)
MANOS = {'abierta': abierta, 'puno': puno, 'nudillos': nudillos}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(112, 197), w=25):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Manga corta y antebrazo peludo."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; mx, my = a+(c-a)*.62, b+(d-b)*.62
    n = math.hypot(e-c, f-d) or 1; ux, uy = (e-c)/n, (f-d)/n
    pelo = ' '.join(f'M{c+ux*n*t-uy*s*4:.0f} {d+uy*n*t+ux*s*4:.0f} l{-uy*s*7+ux*4:.0f} {ux*s*7+uy*4:.0f}' for t, s in ((.08, 1), (.28, -1), (.46, 1)))
    s = capas(f'M{a} {b} L{c} {d} L{e} {f}', [(K, w+8), (PIEL, w)])+P(pelo, s=BARBA, w=4)+capas(f'M{a} {b} L{mx:.0f} {my:.0f}', [(K, w+22), (CAMISA, w+13)])+G(f'translate({e} {f}) rotate({giro})', MANOS[m]())
    s = espejo(s) if lado > 0 else s; return f'<g class="brazo{lado}">{s}</g>' if gatolib.SUELTO else s      # con nombre, para que anima.py no tome uno por otro
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): el antebrazo peludo."""
    pelo = ' '.join(f'M{a} {v} l{4 if a < 0 else -4} 16' for v in range(34, 860, 46) for a in ((-15, 9) if v % 4 else (-5, 16)))
    return G(f'translate({x} {y})', P('M-27 -14 H27 V880 H-27 Z', PIEL, K, 8), manaza(PIEL, SOMBRA, K), P('M-23 -10 H23 V40 H-23 Z', PIEL), P(pelo, s=BARBA, w=5))

# ---- cosas
def cazo(x=0, y=0, giro=0, s=1, mango=True):
    """Boca abajo, como sombrero; el borde, en y = 52."""
    m = capas('M246 34 L332 24', [(K, 21), (GRIS, 12)])+C(330, 24, 4, 4, K) if mango else ''
    return G(f'translate({x:g} {y:g}) rotate({giro:g} 180 50) translate(180 50) scale({s:g}) translate(-180 -50)', m,
        P('M108 52 L113 20 C116 7 134 5 180 5 C226 5 244 7 247 20 L252 52 Z', ACERO, K, 7), P('M128 40 L131 23 C133 17 146 16 164 15', s=BRILLO, w=8), P('M102 52 H258', s=K, w=17), P('M103 52 H257', s=BRILLO, w=7))
def olla(y=0):
    """El mismo cazo, boca arriba y puesto al fuego en la coronilla."""
    return G(f'translate(0 {y:g})', capas('M246 -2 L334 -18', [(K, 21), (GRIS, 12)]), P('M110 -16 L116 24 C118 36 136 38 180 38 C224 38 242 36 244 24 L250 -16 Z', ACERO, K, 7), P('M130 -2 L134 20', s=BRILLO, w=8), C(180, -17, 74, 12, '#4A3A20', K, 7), C(180, -15, 62, 6, SOL))
def palomita(x, y, giro=0, s=1): return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f}) scale({s:.2f})', P('M-4 14 C-18 18 -24 2 -14 -4 C-18 -18 0 -22 5 -13 C18 -18 24 -2 14 4 C16 18 2 20 -4 14 Z', '#FFF6DA', K, 5), P('M-6 4 C-2 -4 6 -3 7 4', s='#F2B632', w=5))
def tierra(ancho=90, alto=30, x=180):
    a, h = ancho, alto
    return G('', P(f'M{x-a} 214 C{x-a*.95:.0f} {207-h*.7:.0f} {x-a*.6:.0f} {207-h*.6:.0f} {x-a*.45:.0f} {207-h*.8:.0f} C{x-a*.2:.0f} {207-h*1.25:.0f} {x+a*.2:.0f} {207-h*1.2:.0f} {x+a*.42:.0f} {207-h*.8:.0f} C{x+a*.65:.0f} {207-h*.6:.0f} {x+a*.95:.0f} {207-h*.7:.0f} {x+a} 214 Z', TIERRA, K, 7), P(f'M{x-a*.5:.0f} {207-h*.3:.0f} h12 M{x+a*.1:.0f} {207-h*.55:.0f} h14 M{x+a*.55:.0f} {207-h*.2:.0f} h10', s=TERRON, w=7))
def terrones(*l): return ''.join(G(f'translate({x} {y}) rotate({x*7 % 90})', P(f'M{-r} {-r*.5:.0f} L{r*.3:.0f} {-r} L{r} {r*.2:.0f} L{r*.1:.0f} {r} Z', TIERRA, K, 5)) for x, y, r in l)
def brote(x, y, s=1): return G(f'translate({x} {y}) scale({s})', capas('M0 0 C2 -12 -2 -22 0 -32', [(TALLO, 13), (VERDE, 6)]), P('M0 -30 C-8 -52 -30 -52 -40 -42 C-34 -26 -14 -22 0 -30 Z M0 -30 C8 -56 32 -58 42 -46 C34 -28 16 -22 0 -30 Z', HIERBA, TALLO, 6))
def rayas(*l, c=SOL): return capas([' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l)], [(K, 15), (c, 8)])
def garra(x, y, giro=0, cierra=0):
    """Mano de zombi que sale del suelo: brazo largo, manga rota."""
    d = f'M-14 -20 L-24 -44 L{-18+cierra} -60 M-4 -24 L-7 -52 L{-2+cierra} -70 M8 -23 L11 -50 L{16+cierra} -66 M14 -10 L32 -22 L{34+cierra} -38'
    return G(f'translate({x} {y}) rotate({giro})', capas('M0 -6 V260', [(K, 33), (ZOMBI, 23)]), P(d, s=K, w=18), C(0, -14, 18, 18, ZOMBI, K, 6), P(d, s=ZOMBI, w=10), P('M-8 14 H4 M-3 26 H8', s=ZOMBI2, w=5), P('M-24 48 L-14 38 L-5 50 L4 37 L13 50 L24 40 V260 H-24 Z', '#7B5A45', K, 6))
def girasol(x, y, base, canta, giro=0):
    p = lambda r, a: f'{r*math.cos(a):.1f} {r*math.sin(a):.1f}'; paso = math.tau/10
    petalos = f'M{p(19, 0)} '+' '.join(f'C{p(52, a-.04)} {p(52, a+paso+.04)} {p(19, a+paso)}' for a in (paso*k for k in range(10)))+' Z'
    cara = P('M-8 -10 V-3 M8 -10 V-3', s=K, w=6)+(C(0, 9, 8, 8, '#5A1414', K, 4) if canta else P('M-9 6 C-4 13 4 13 9 6', s=K, w=5))
    return G('', capas(f'M{x:.0f} {y+20:.0f} Q{base} {y+80:.0f} {base} 216', [(TALLO, 16), (VERDE, 8)]))+G(f'translate({x:.1f} {y:.1f}) rotate({giro:.1f})', P(petalos, SOL, K, 5), C(0, 0, 21, 20, '#A9652B', K, 4), cara)
def nube(l, c='#E9ECF2'):
    d = [f'M{x-r} {y} a{r} {r} 0 1 0 {2*r} 0 a{r} {r} 0 1 0 {-2*r} 0 Z' for x, y, r in l]; return G('', capas(d, [(K, 14)], c))

class Dave(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, SOL, HIERBA
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.busto()

    # ---- la cabeza
    def ojos(self, t, mira):
        r = ''
        for s, x, y, g in ((-1, 148, 84, 25), (1, 208, 82, 20)):       # uno más grande que el otro, y cada pupila a lo suyo
            if t in ('feliz', 'cerrado'): r += P(f'M{x-18} {y+7} C{x-10} {y-17} {x+10} {y-17} {x+18} {y+7}' if t == 'feliz' else f'M{x-18} {y} C{x-9} {y+13} {x+9} {y+13} {x+18} {y}', s=K, w=8); continue
            if t == 'apretado': r += P(f'M{x+s*15} {y-13} L{x-s*13} {y} L{x+s*15} {y+13}', s=K, w=8); continue
            if t == 'grande': g += 4
            r += G('', C(x, y, g, g, '#FFFFFF', K, 6), P('M'+' L'.join(f'{x+s*a*1.02*math.cos(a*.95):.1f} {y+a*1.02*math.sin(a*.95):.1f}' for a in range(0, 19 if s < 0 else 16)), s=K, w=4.5) if t == 'espiral' else
                C(x+s*4+mira[0], y+(3 if s < 0 else -4)+mira[1], *((5, 5) if t == 'grande' else (7, 7)), K))
        return r
    def boca(self, t):
        if t == 'w': return P('M146 141 C162 147 198 147 216 139 C216 160 200 167 181 167 C162 167 148 160 146 141 Z', '#5A1714', K, 6)+P('M154 145 L156 155 L168 156 L169 147 Z M173 147 L174 159 L187 158 L187 147 Z M193 147 L195 154 L206 152 L208 143 Z', '#FFF8E0')
        if t == 'dientes': return P('M140 142 C160 138 200 138 220 142 C222 170 138 170 140 142 Z', '#FFF8E0', K, 6)+P('M143 154 C160 157 200 157 217 154 M160 142 V164 M180 141 V166 M200 142 V164', s=K, w=3.5)
        if t == 'o': return C(180, 153, 14, 14, '#5A1714', K, 6)
        if t == 'feliz': return P('M138 138 C156 147 204 147 222 138 C222 168 202 176 180 176 C158 176 138 168 138 138 Z', '#5A1714', K, 6)+P('M147 144 L150 155 L164 157 L165 148 Z M171 148 L172 161 L188 160 L188 148 Z M195 148 L197 156 L210 153 L213 143 Z', '#FFF8E0')
        return P('M138 137 C156 145 204 145 222 137 C228 200 132 200 138 137 Z', '#5A1714', K, 6)+P('M152 173 C164 160 196 160 208 173 C198 186 162 186 152 173 Z', '#F2736B')+P('M147 143 L150 156 L164 158 L165 147 Z M171 147 L172 162 L188 161 L188 147 Z M195 147 L197 157 L210 154 L213 142 Z', '#FFF8E0')
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False, gorro=(0, 0, 0), ceja=0):
        """``gorro``: (x, y, giro) del cazo, o el dibujo de lo que lleve en su lugar. ``ceja``: cuánto suben."""
        pelo = P('M112 34 C92 60 94 92 106 114 H254 C266 92 268 60 248 34 C226 22 134 22 112 34 Z', BARBA, K, 6)
        oreja = C(103, 100, 13, 17, PIEL, K, 6)+C(257, 100, 13, 17, PIEL, K, 6)
        cara = P('M116 46 C110 90 112 130 134 148 H226 C248 130 250 90 244 46 Z', PIEL)
        barba = P('M107 96 C98 112 94 130 98 145 L89 151 L101 160 L97 171 L113 174 L115 187 L132 183 L140 195 L154 187 L166 198 L180 189 L194 198 L206 187 L220 195 L228 183 L245 187 L247 174 L263 171 L259 160 L271 151 L262 145 C266 130 262 112 253 96 C246 112 236 121 222 122 C208 123 196 116 180 116 C164 116 152 123 138 122 C124 121 114 112 107 96 Z', BARBA, K, 6)+P('M110 136 L116 154 M128 166 L136 178 M250 136 L244 154 M232 166 L224 178', s=BARBA2, w=6)
        bigote = P('M180 121 C162 116 140 124 130 143 C146 141 160 146 180 137 C200 146 214 141 230 143 C220 124 198 116 180 121 Z', BARBA2, K, 5)
        nariz = P('M164 112 C160 96 170 90 180 90 C190 90 200 96 196 112 C190 124 170 124 164 112 Z', ROSA, K, 5)+C(175, 101, 5, 4, '#FFD9BE')
        cejas = P(f'M122 {62-ceja} L146 {52-ceja} L166 {60-ceja} M192 {60-ceja} L212 {54-ceja} L234 {66-ceja}', s=CEJA, w=10)
        r = C(124, 114, 10, 7, ROSA)+C(236, 114, 10, 7, ROSA) if rubor else ''
        g = gorro if isinstance(gorro, str) else cazo(*gorro)
        return G('', oreja, pelo, cara, barba, r, G('', self.ojos(ojo, mira)), cejas, G('', self.boca(boca)), bigote, nariz, g)

    # ---- medio cuerpo tras la barra
    def cuerpo(self): return G('', P('M88 214 C88 186 106 168 140 164 H220 C254 168 272 186 272 214 Z', CAMISA, K, 7), P('M112 202 L118 214 M248 202 L242 214', s=PLIEGUE, w=5))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (58, 164), (42, 184), 0, 'nudillos'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*132} 214)', brazo(lado, (48, y+40), (48, y), 0, 'abierta', (48, 232)))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, medio='', **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return (G(f'translate({x*.5:g} {max(0, y)})' if x or y > 0 else '', self.cuerpo())+G(f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else '', self.cabeza(**p))+medio+b(-1, izq)+b(1, der))
    def dave(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)
    def hundido(self, baja, *encima, atras='', **p): return self.svg(atras, G(f'translate(0 {baja})', self.busto(**p)), *encima)

    # ---- estados
    def idle(self):                     # el cazo se le cae a los ojos y lo devuelve a su sitio de un golpecito
        q = self.dave; sube = lambda x, y, g: ((40, 122), (x, y), g, 'puno')
        return {1: q(top=0), 2: q(gorro=(-2, 16, -7), mira=(0, -9), ceja=4), 3: q(gorro=(0, 46, 5), boca='o'), 4: q(gorro=(0, 46, 5), boca='dientes', izq=sube(66, 104, 30)),
            5: q(gorro=(6, -26, 12), ojo='grande', boca='o', ceja=8, izq=sube(76, 48, 24)), 6: q(gorro=(0, 3, 0), ojo='feliz', boca='feliz')}
    def hablando(self):                 # farfulla, y el cazo le brinca en la cabeza
        q = lambda boca, *g, **p: self.busto(izq=(), der=(), boca=boca, gorro=g or (0, 0, 0), **p)
        return self.dichos(q('w'), q('o', 0, -7, -3, ceja=3), q('abierta', 0, -15, 4, ceja=5), q('dientes', 0, -4, -5), q('feliz', 0, -10, 3, giro=-3), q('abierta', 8, -40, 16, ojo='espiral', ceja=9, giro=4))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(ojo='abierto', boca='dientes', mira=(0, 7)), q(ojo='grande', boca='abierta', mira=(0, 6), gorro=(0, 0, 3), ceja=4),
            alza(brazo, ((58, 164), (42, 184), 0, 'nudillos'), ((44, 152), (46, 96), -4, 'abierta'), self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        alto, bajo = ((44, 152), (46, 96), -4, 'abierta'), ((46, 162), (54, 206), 180, 'abierta')
        q = lambda l, **p: self.svg(self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, y=6, **p), top=0, bajo=BAJO)
        return [q(-1, ojo='abierto', boca='dientes', mira=(-4, 7)), q(1, ojo='grande', boca='abierta', mira=(4, 6))]
    def saludar(self):                  # brota: primero el mango del cazo, como un tallo, y luego todo él
        hola = lambda x, y, g: ((40, 128), (x, y), g, 'abierta')
        tallo = lambda y: G(f'translate(0 {y})', capas('M180 0 V120', [(K, 24), (GRIS, 14)]), C(180, 6, 4, 4, K), brote(180, 62, .95))
        h = lambda a, **p: self.dave(tierra(150, 13), izq=a, boca='abierta', rubor=True, **p)
        return [self.svg(tallo(140), tierra(54, 24)), self.svg(tallo(78), terrones((96, 160, 9), (262, 150, 10)), tierra(80, 34)),
            self.hundido(90, terrones((52, 118, 9), (322, 122, 11)), tierra(140, 15), izq=(), der=(), ojo='abierto', mira=(-9, 0)),
            self.dave(terrones((24, 0, 13), (84, -26, 10), (290, -32, 12), (338, -2, 13), (16, 120, 9), (344, 128, 9)), tierra(150, 22), y=-10, gorro=(4, -24, 14), ojo='grande', boca='abierta', ceja=8, izq=((48, 118), (46, 66), -14, 'abierta'), der=((48, 118), (46, 78), -14, 'abierta')),
            h(hola(42, 84, -14), ojo='grande', giro=-3), h(hola(58, 78, 16), ojo='feliz', giro=4), h(hola(42, 84, -14), ojo='feliz', giro=-3), h(hola(58, 78, 16), ojo='grande', giro=4, gorro=(0, -8, 6))]
    def despedir(self):                 # dice adiós, y algo del jardín se lo lleva; queda el cazo
        hola = lambda x, g: ((40, 128), (x, 82), g, 'abierta'); susto = ((44, 112), (46, 60), -10, 'abierta')
        return [self.dave(izq=hola(42, -14), ojo='abierto', giro=-3), self.dave(izq=hola(58, 16), ojo='feliz', boca='abierta', rubor=True, giro=4),
            self.dave(G('', garra(304, 112, 4), tierra(44, 22, 308)), terrones((258, 128, 9), (344, 128, 7)), der=(), ojo='grande', mira=(9, 4), boca='o', ceja=8, giro=-5, gorro=(0, -14, -6)),
            self.hundido(48, garra(272, 84, -20, -26), tierra(156, 20), der=(), izq=susto, ojo='grande', boca='abierta', ceja=8, giro=6),
            self.hundido(112, garra(270, 118, -22, -26), terrones((60, 96, 10), (322, 90, 9)), tierra(150, 28), der=(), izq=((44, 92), (46, 36), 12, 'abierta'), ojo='grande', boca='o', ceja=6, giro=-4),
            self.svg(cazo(0, 62, -24), terrones((84, 150, 10), (290, 158, 9)), tierra(120, 36)),
            self.svg(brote(166, 122, 1.15), cazo(0, 124, 7), tierra(118, 24))]
    def pensar(self):                   # bucle: el cazo al fuego en la coronilla, y saltan palomitas
        def q(i):
            f = i/8; saltan = ''
            for j in range(5):
                u = (f+j/5) % 1; s = (-1, 1, -1, 1, -1)[j]; a = (118, 92, 60, 124, 88)[j]
                saltan += palomita(180+s*(12+a*u), -4-96*u*(1-u)*(1 if j % 2 else .8)+236*max(0, u-.42)**1.5, s*300*u, .7+.35*min(1, u*3)) if .03 < u < .97 else ''
            k = int(i) % 8; p = {0: dict(mira=(-7, -9)), 1: dict(mira=(-9, -4)), 2: dict(mira=(-7, 2)), 3: dict(mira=(0, -9), boca='o'), 4: dict(mira=(6, -9)), 5: dict(mira=(8, -4)), 6: dict(mira=(6, 2)), 7: dict(mira=(0, -9), boca='o')}[k]
            return self.svg(self.busto(giro=2.5*math.sin(math.tau*f), izq=((58, 172), (112, 184), 40, 'puno'), gorro=olla(13-3*salto(i)), ojo='abierto', ceja=4, **p), saltan)
        return vuelta(q)
    def caricia(self):                  # le dan en el cazo, que suena como una campana y lo deja mareado
        m = lambda x, y, g=0: mano(x, y, borde=K, manga='#5B8DEF', giro=g)
        ondas = lambda r: capas([f'M{180-s*(92+r)} {-8-r*.3:.0f} C{180-s*(112+r)} {10} {180-s*(112+r)} {34} {180-s*(92+r)} {52+r*.3:.0f}' for s in (-1, 1)], [(K, 15), (SOL, 8)])
        astros = lambda k: ''.join(estrella(180+128*math.cos(a), 28+34*math.sin(a), 17, SOL, K, 5) for a in (math.tau*(n/3+k/6)+.5 for n in range(3)))
        return [self.dave(m(180, -14), ojo='abierto', mira=(0, -10), ceja=5), self.dave(m(180, 22), rayas((92, 6, 70, -8), (268, 6, 290, -8)), y=10, gorro=(0, 40, 0), boca='dientes'),
            self.dave(ondas(4), x=-9, giro=-5, gorro=(-4, 24, -6), ojo='espiral', boca='dientes'), self.dave(ondas(24), x=0, giro=5, gorro=(-6, 12, 6), ojo='espiral', boca='dientes'),
            self.dave(astros(0), x=-5, giro=-7, gorro=(0, 0, -5), ojo='espiral', boca='w'), self.dave(corazon(40, 30, 1.4, borde=K), corazon(322, 62, 1.2, borde=K), giro=4, ojo='feliz', boca='abierta', rubor=True)]

    # ---- de cuerpo entero, detrás del cortacésped
    def segando(self, i, *encima, atras='', cesped=True, **p):
        f = i/8; bota = -4*abs(math.sin(math.tau*f)); tiembla = 2.5*salto(i)
        def pierna(u, c):               # el pie va hacia atrás apoyado y hacia delante en el aire
            u %= 1; x, y, g = (152-76*u*2, 192, 0) if u < .5 else (76+76*(u-.5)*2, 192-30*math.sin(math.pi*(u-.5)*2), 34*math.sin(math.pi*(u-.5)*2)); hx, hy = 112, 146+bota
            dx, dy = x-hx, y-8-hy; n = min(math.hypot(dx, dy), 57.5); h = math.sqrt(29**2-(n/2)**2); r = math.hypot(dx, dy); kx, ky = hx+dx/2+dy/r*h, hy+dy/2-dx/r*h
            return G('', capas(f'M{hx} {hy:.1f} L{kx:.1f} {ky:.1f} L{x:.1f} {y-8:.1f}', [(K, 31), (c, 22)]), G(f'translate({x:.1f} {y:.1f}) rotate({g:.0f})', P('M-14 12 C-16 -4 -10 -9 2 -8 C10 -4 27 -2 27 12 Z', ZAPATO, K, 6), P('M-12 11 H25', s='#F4EFE2', w=4)))
        maq = G(f'translate(0 {tiembla:.1f})', capas('M246 168 L196 112 L182 112', [(K, 16), (GRIS, 8)]), P('M250 160 V142 H288 V160 Z', GRIS, K, 6), P('M260 142 V132 H278 V142', ACERO, K, 5), P('M228 186 C228 166 240 158 262 158 H292 C318 160 330 172 332 188 Z', ROJO, K, 7), P('M246 172 C254 166 270 167 290 167', s='#FF8A73', w=5))
        rueda = lambda x: G(f'translate({x} 192) rotate({f*360:.0f})', C(0, 0, 13, 13, '#3B3F48', K, 5), P('M-7 0 H7 M0 -7 V7', s=BRILLO, w=4))
        briznas = ''
        for j in range(5) if cesped else ():
            u = (f*2+j/5) % 1
            if .04 < u < .96: briznas += G(f'translate({312-118*u+(j % 2)*16:.1f} {164-330*u*(1-u)*(1+.2*(j % 3))+18*u:.1f}) rotate({-420*u+j*50:.0f})', P('M-11 4 Q0 -10 12 -3 Q2 6 -11 4 Z', HIERBA, TALLO, 4))
        mata = G(f'translate(336 210) skewX({6*math.sin(math.tau*f*2):.1f})' if not gatolib.SUELTO else f'translate(336 210) rotate({6*math.sin(math.tau*f*2):.1f})', P('M-14 2 L-18 -22 L-7 -8 L-2 -34 L4 -8 L14 -26 L13 2 Z', VERDE, TALLO, 5)) if cesped else ''
        br = lambda h, c: G('', capas(f'M{h[0]} {h[1]+bota:.1f} L{c[0]} {c[1]+bota:.1f} L190 {112+tiembla:.1f}', [(K, 23), (PIEL, 15)]), capas(f'M{h[0]} {h[1]+bota:.1f} L{(h[0]+c[0])/2:.0f} {(h[1]+c[1])/2+bota:.1f}', [(K, 30), (CAMISA, 22)]), C(191, 112+tiembla, 11, 10, PIEL, K, 5))
        torso = G(f'translate(0 {bota:.1f})', P('M84 152 C74 120 86 84 112 78 C142 76 156 104 150 152 Z', CAMISA, K, 6), P('M82 144 H151 L149 160 C130 166 100 166 84 160 Z', VAQUERO, K, 6), P('M86 146 H148', s='#7A4B2A', w=7))
        cab = G(f'translate(120 {42+bota:.1f}) rotate({6+2*math.sin(math.tau*f):.1f}) scale(.6) translate(-180 -110)', self.cabeza(**p))
        return self.svg(atras, br((132, 98), (166, 126)), pierna(f+.5, '#313D6E'), pierna(f, VAQUERO), torso, mata, maq, rueda(248), rueda(312), cab, br((108, 100), (140, 134)), briznas, *encima)
    def caminar(self): return vuelta(lambda i: self.segando(i, ojo='grande', boca='abierta' if int(i) % 8 < 4 else 'feliz', mira=(6, 0), ceja=4))
    def transformar(self):              # tira del arranque, lo tapa el humo y sale segando
        tira = self.dave(capas('M250 214 L322 74', [(K, 11), ('#F2E6C8', 5)]), nube([(262, 196, 14), (284, 200, 10)]), der=((38, 128), (42, 72), -10, 'puno'), giro=-7, y=4, ojo='apretado', boca='dientes')
        humo = self.svg(nube([(70, 160, 46), (120, 84, 54), (190, 48, 58), (258, 92, 54), (300, 162, 44), (180, 150, 74)]), P('M86 92 C96 66 122 58 140 66 M196 24 C222 14 244 34 242 52 M250 134 C266 122 288 130 292 148 M118 158 C134 140 164 142 172 162', s='#AEB6C4', w=8), cazo(26, -62, 28, .8), rayas((40, 60, 20, 44), (328, 64, 346, 46), (24, 122, 4, 118)))
        sale = self.svg(aplasta(1.06, .88, dentro(self.segando(1, cesped=False, ojo='grande', boca='dientes', mira=(6, 0)))), nube([(30, 184, 22), (56, 192, 16), (20, 150, 13)]))
        return [tira, humo, sale]
    def bailar(self):                   # dos girasoles le hacen los coros y él se toca el cazo como un tambor
        def q(i):
            golpe = i % 2 == 0; s = (1, 0, -1, 0)[i % 4]; alto = i in (2, 6)
            a = ((44, 134), (92, 60) if golpe else (56, 88), 28 if golpe else -6, 'abierta'); b = ((44, 146), (52, 104), -8, 'abierta')
            izq, der = (a, b) if i < 4 else (b, a)
            if alto: izq = der = ((44, 120), (62, 62), 6, 'abierta')
            gs = girasol(54+5*s, 142+(0 if golpe else 12), 40, golpe, 12*s)+girasol(306+5*s, 142+(0 if golpe else 12), 320, not golpe, 12*s)
            n = nota((34, 312)[i//2 % 2], -4, ROJO if i < 4 else HIERBA, K) if golpe else ''
            return self.dave(gs, n, x=6*s, y=-5 if golpe else 10, giro=5*s, izq=izq, der=der, gorro=cazo(0, 0 if not golpe else -8 if alto else 3, 6*s, mango=False), ojo='feliz' if alto else 'grande', boca='abierta' if golpe else 'feliz', rubor=True, ceja=4 if golpe else 0)
        return [q(i) for i in range(8)]

if __name__ == '__main__': Dave.principal()
