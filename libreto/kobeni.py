"""Dibuja los estados de Kobeni: python3 libreto/kobeni.py shell/assets/cat/keyboard/kobeni [estado…]

Una cazadora de demonios que preferiría estar en su casa. Sin original en SVG: se dibuja todo,
también idle/1 y teclear, a partir de una ilustración.
Idea: todo le da miedo o vergüenza, y lo hace igual, llorando. Su baile es el de la máquina de
baile del manga; pasea en su coche.
"""
import math
import gatolib
from gatolib import alza, capas_patas, aplasta, dentro, salto, vuelta, BAJO, C, G, Gato, P, capas, corazon, espejo, manaza, mano

K, PIEL, SOMBRA, ROSA = '#20131A', '#FFDCC4', '#E3A78C', '#FF8E8E'
PELO, MECHA, CEJA, ROJO = '#5B4036', '#80594A', '#4A3029', '#E23A34'
TRAJE, SOLAPA, CAMISA, PUNO, CORBATA = '#596080', '#434964', '#FFFFFF', '#D8DCEB', '#262835'
IRIS, BOCA, AGUA, AGUA2, SOL = '#94452F', '#8C2F35', '#7CCBFF', '#D8F1FF', '#FFD23F'
COCHE, COCHE2, CRISTAL, GOMA, HUMO = '#F1EEE4', '#C9C4B6', '#8FB9CE', '#3A3B45', '#D9DCE6'
FLECHAS = ('#FF5FA2', '#4FC3FF', '#7BE05A', '#FFD23F')

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba
def abierta():
    d = 'M-12 -18 L-19 -38 M-4 -22 L-6 -46 M6 -22 L8 -45 M14 -17 L21 -35 M11 -8 L27 -16'
    return P(d, s=K, w=16)+C(0, -12, 16, 17, PIEL, K, 6)+P(d, s=PIEL, w=9)
def paz():                                  # dos dedos en V, los otros recogidos bajo el pulgar
    d = 'M-7 -20 L-18 -58 M7 -20 L17 -58'
    return G('scale(1.18)', P(d, s=K, w=19)+P('M-18 -4 C-22 -22 -14 -31 0 -31 C14 -31 22 -22 18 -4 C10 7 -10 7 -18 -4 Z', PIEL, K, 6)+P(d, s=PIEL, w=11)+P('M-9 -8 C-6 -17 6 -18 10 -11 M4 -4 C6 -8 12 -9 14 -6', s=SOMBRA, w=4))
def puno(): return P('M-17 -2 C-22 -25 -14 -33 0 -33 C15 -33 22 -24 18 -2 C10 7 -10 7 -17 -2 Z', PIEL, K, 6)+P('M-6 -30 V-18 M4 -31 V-18', s=SOMBRA, w=3)
def nudillos(): return P('M-23 21 C-27 4 -15 -8 0 -8 C15 -8 27 4 24 21 Z', PIEL, K, 6)+P('M-10 19 V8 M1 19 V7 M12 19 V8', s=SOMBRA, w=3.5)
MANOS = {'abierta': abierta, 'paz': paz, 'puno': puno, 'nudillos': nudillos}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(112, 202), w=27, s_=1):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Manga de traje y puño de camisa."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; n = math.hypot(e-c, f-d) or 1; ux, uy = (e-c)/n, (f-d)/n; q = lambda t: f'{e-ux*t:.0f} {f-uy*t:.0f}'
    s = capas(f'M{q(3)} L{q(9)}', [(K, w+8), (CAMISA, w-1)])+capas(f'M{a} {b} L{c} {d} L{q(15)}', [(K, w+8), (TRAJE, w)])+G(f'translate({e} {f}) rotate({giro})'+(f' scale({s_})' if s_ != 1 else ''), MANOS[m]())
    s = espejo(s) if lado > 0 else s; return f'<g class="brazo{lado}">{s}</g>' if gatolib.SUELTO else s      # con nombre, para que anima.py no tome uno por otro
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): una mano normal, sin uñas."""
    return G(f'translate({x} {y})', P('M-33 40 H33 V880 H-33 Z', TRAJE, K, 8), P('M-20 -14 H20 V30 H-20 Z', PIEL, K, 8), G('scale(1.1)', manaza(PIEL, SOMBRA, K)), P('M-16 -12 H16 V24 H-16 Z', PIEL), P('M-31 14 H31 V46 H-31 Z', CAMISA, K, 8), P('M20 80 V860', s=SOLAPA, w=7))

# ---- cosas
def gota(x, y, s=1, giro=0, c=AGUA): return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f}) scale({s:.2f})', P('M0 -17 C9 -5 12 1 12 6 C12 20 -12 20 -12 6 C-12 1 -9 -5 0 -17 Z', c, K, 5), P('M-5 6 C-5 10 -3 12 0 12', s=AGUA2, w=4))
def rayas(*l, c=SOL): return capas([' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l)], [(K, 15), (c, 8)])
def horquilla(x, y, giro, s=1): return G(f'translate({x} {y}) rotate({giro}) scale({s})', P('M-16 0 L10 -9 C16 -8 16 8 10 9 Z', ROJO, K, 5), P('M-4 0 H7', s='#FFA79C', w=4))
def carta(x, y, giro=0, s=1): return G(f'translate({x} {y}) rotate({giro}) scale({s})', P('M-32 -44 H32 V44 H-32 Z', '#FFFDF2', K, 7), P('M-32 -44 L0 -18 L32 -44', s=K, w=5), P('M0 -6 V30 M-10 2 H10 M-10 16 H10', s=ROJO, w=6))
def flecha(x, y, giro, c): return G(f'translate({x:.1f} {y:.1f}) rotate({giro})', P('M0 -21 L21 2 H9 V19 H-9 V2 H-21 Z', c, K, 6))
def nube(l, c=HUMO): return G('', capas([f'M{x-r} {y} a{r} {r} 0 1 0 {2*r} 0 a{r} {r} 0 1 0 {-2*r} 0 Z' for x, y, r in l], [(K, 14)], c))
def chorros(x=180, y=112, s=1, v=0):
    """Llanto de dibujos: dos arcos que salen de los ojos y sus salpicaduras. ``v``: de 0 a 1, para que corra."""
    a = f'M0 0 C16 {-26-6*v:.0f} 52 {-24-6*v:.0f} {66+4*v:.0f} 22'; l = lambda lado: G(f'translate({x+lado*46*s:.0f} {y}) scale({lado*s:g} {s:g})', capas(a, [(K, 20), (AGUA, 12), (AGUA2, 4)]), gota(72+4*v, 44+12*v, .8, -14))
    return G('', l(-1))+G('', l(1))

class Kobeni(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, SOL, AGUA
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.busto()

    # ---- la cabeza
    def ojos(self, t, mira):
        r = ''
        for s in (-1, 1):
            x, y = 180+s*34, 108; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
            if t in ('feliz', 'cerrado'): r += P(f'M{q(-18, 6)} C{q(-10, -14)} {q(10, -14)} {q(20, 5)}' if t == 'feliz' else f'M{q(-18, 2)} C{q(-8, 14)} {q(10, 14)} {q(21, 0)}', s=K, w=8); continue
            if t == 'apretado': r += P(f'M{q(18, -13)} L{q(-13, 0)} L{q(18, 12)}', s=K, w=8); continue
            if t == 'espiral': r += G('', C(x, y, 22, 22, '#FFFFFF', K, 5), P('M'+' L'.join(f'{x+s*a*math.cos(a*.95):.1f} {y+a*math.sin(a*.95):.1f}' for a in range(0, 18)), s=K, w=4.5)); continue
            h, i = {'calma': (18, 11), 'abierto': (21, 11), 'grande': (25, 8)}[t]
            r += G('', C(x, y+2, 22, h, '#FFFFFF'), G('', C(x+mira[0], y+2+mira[1], i, i+1, IRIS, K, 4), C(x+mira[0], y+2+mira[1], i*.4, i*.45, K), C(x+mira[0]-i*.35, y+mira[1]-i*.2, i*.33, i*.33, '#FFFFFF')),
                P(f'M{q(-23, 2)} C{q(-19, -h-3)} {q(17, -h-6)} {q(25, -4)} L{q(31, -9)}', s=K, w=7), P(f'M{q(-14, h-1)} C{q(-5, h+5)} {q(9, h+5)} {q(18, h-3)}', s=SOMBRA, w=4))
        return r
    def boca(self, t):
        if t == 'w': return P('M165 149 C172 143 188 143 196 149 C192 156 170 156 165 149 Z', BOCA, K, 5)
        if t == 'o': return C(180, 150, 10, 10, BOCA, K, 5)
        if t == 'onda': return P('M158 151 C164 142 170 142 175 149 C180 156 186 156 190 149 C194 142 199 143 203 150', s=K, w=6)
        if t == 'feliz': return P('M162 146 C170 157 190 157 198 146', s=K, w=6)
        if t == 'dientes': return P('M156 145 C168 140 192 140 204 145 C206 163 154 163 156 145 Z', '#FFFFFF', K, 5)+P('M158 152 H202 M172 143 V159 M188 143 V159', s=K, w=3)
        return P('M156 144 C166 138 194 138 204 144 C212 172 148 172 156 144 Z', BOCA, K, 5)+P('M165 160 C172 153 188 153 195 160 C188 166 172 166 165 160 Z', '#F5838C')
    def coleta(self, v=0): return G(f'rotate({v*9:.1f} 246 146)', P('M236 132 L290 118 L280 136 L304 140 L286 153 L304 172 L276 168 L276 190 L258 172 L240 178 Z', PELO, K, 6), P('M254 146 L282 144 M254 156 L276 164', s=MECHA, w=5))
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=0, ceja=0, coleta=0, encima=''):
        """``rubor``: 1 las mejillas, 2 la cara entera. ``ceja``: cuánto suben por el centro."""
        nuca = P('M108 146 C88 96 98 16 182 14 C262 16 274 92 254 140 Z', PELO, K, 7)
        oreja = C(253, 120, 11, 15, PIEL, K, 6)
        cara = P('M110 84 C108 116 116 140 138 154 C152 164 166 170 180 170 C194 170 208 164 222 154 C244 140 252 116 250 84 C240 34 120 34 110 84 Z', PIEL, K, 6)
        r = (C(180, 132, 64, 15, ROSA) if rubor > 1 else '')+(G('', C(136, 134, 14, 8, ROSA), C(224, 134, 14, 8, ROSA)) if rubor == 1 else '')
        lunar = C(231, 136, 3.4, 3.4, K)+C(158, 158, 3.4, 3.4, K)
        cejas = P(f'M122 {84-ceja*.2:.0f} C134 {76-ceja*.6:.0f} 146 {71-ceja} 158 {70-ceja} M238 {84-ceja*.2:.0f} C226 {76-ceja*.6:.0f} 214 {71-ceja} 202 {70-ceja}', s=CEJA, w=6)
        flequillo = P('M112 176 C94 152 90 108 97 78 C105 34 140 15 184 15 C236 15 264 46 263 94 C263 104 261 112 257 118 C252 94 238 70 212 48 C208 62 200 72 188 78 L190 58 C182 72 170 80 156 84 L160 66 C150 80 140 88 128 94 C124 122 126 152 112 176 Z', PELO, K, 6)+P('M118 60 C126 42 144 30 164 28 M108 104 C106 122 108 138 112 150 M200 28 C220 32 238 46 246 66', s=MECHA, w=6)
        return G('', G('', self.coleta(coleta)), nuca, oreja, cara, r, lunar, G('', self.ojos(ojo, mira)), P('M180 128 L177 134 H182', s=SOMBRA, w=4), G('', self.boca(boca)), flequillo, cejas, horquilla(231, 47, 48), horquilla(247, 68, 56), encima)
    def coronilla(self):                    # la cabeza en plena reverencia: solo pelo
        return G('', G('translate(-32 -56) rotate(-52 246 146)', self.coleta(0)), P('M94 168 C78 116 110 66 180 64 C250 66 282 116 266 168 C250 190 232 178 222 188 C206 180 194 192 180 184 C166 192 152 180 138 188 C128 178 108 190 94 168 Z', PELO, K, 7), P('M180 68 C176 92 178 108 182 126 M160 74 C140 92 126 118 124 146 M202 74 C222 92 234 118 236 146', s=MECHA, w=6), horquilla(240, 118, 70), horquilla(248, 142, 80))

    # ---- medio cuerpo tras la barra
    def cuerpo(self): return G('', P('M86 216 C88 192 112 180 146 174 H214 C248 180 272 192 274 216 Z', TRAJE, K, 7), P('M160 158 H200 V184 H160 Z', PIEL, K, 5), P('M146 174 L160 168 L180 190 L200 168 L214 174 L200 216 H160 Z', CAMISA, K, 5), P('M172 188 H188 L193 216 H167 Z', CORBATA, K, 4), P('M146 174 L134 190 L156 216 M214 174 L226 190 L204 216', s=SOLAPA, w=8))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (66, 176), (50, 184), 0, 'nudillos'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*132} 214)', brazo(lado, (48, y+40), (48, y), 0, 'abierta', (48, 232)))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, medio='', reverencia=False, **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return (G(f'translate({x*.5:g} {max(0, y*.7):g})' if x or y > 0 else '', self.cuerpo())+G(f'translate({x} {y}) rotate({giro} 180 185)' if x or y or giro else '', self.coronilla() if reverencia else self.cabeza(**p))+medio+b(-1, izq)+b(1, der))
    def kobeni(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)
    def asoma(self, x, baja, *encima, **p): return self.svg(G(f'translate({x} {baja})', self.busto(izq=(), der=(), **p)), *encima)

    # ---- estados
    def idle(self):                     # nerviosa, saca la doble señal de la paz y la aguanta sudando
        q = self.kobeni; v = lambda x=0, g=0: ((56, 224), (62+x, 172), -8+g, 'paz')
        return {1: q(top=0), 2: q(mira=(-9, 0), ceja=2, coleta=.4), 3: q(gota(282, 66, .9), izq=v(), der=v(), ojo='abierto', ceja=5, y=-3, coleta=-.6), 4: q(gota(286, 92, 1), izq=v(3, 6), der=v(3, 6), ojo='grande', ceja=7, giro=-3, y=-3, coleta=.6),
            5: q(gota(78, 60, 1), izq=v(), der=v(), ojo='grande', mira=(7, 1), boca='onda', ceja=7, giro=3, y=-3, coleta=-.6), 6: q(izq=v(3, 6), der=v(3, 6), ojo='abierto', boca='feliz', rubor=1, ceja=5, coleta=.3)}
    def hablando(self):                 # tartamudea: tiembla a los lados y suda; al final rompe a llorar
        q = lambda *a, **p: self.busto(izq=(), der=(), **p)+''.join(a)
        return self.dichos(q(), q(gota(290, 40, .8), boca='o', x=4, ceja=3), q(gota(296, 26, .9), boca='abierta', x=-4, ceja=5), q(boca='onda', x=3, ceja=4), q(gota(70, 34, .8), boca='dientes', x=-3, ceja=6), q(chorros(), ojo='apretado', boca='abierta', ceja=9, rubor=1, y=-5))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda *a, **p: self.busto(izq=(), der=(), **p)+''.join(a)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(gota(290, 34, .9), ojo='abierto', mira=(0, 6), ceja=3), q(chorros(), ojo='apretado', boca='abierta', ceja=7, rubor=1),
            alza(brazo, ((66, 176), (50, 184), 0, 'nudillos'), ((52, 162), (48, 104), -4, 'abierta'), self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        alto, bajo = ((52, 162), (48, 104), -4, 'abierta'), ((54, 172), (56, 206), 180, 'abierta')
        q = lambda l, *a, **p: self.svg(self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, **p), *a, top=0, bajo=BAJO)
        return [q(-1, gota(290, 34, .9), ojo='abierto', mira=(-4, 6), ceja=3), q(1, chorros(), ojo='apretado', boca='abierta', ceja=7, rubor=1)]
    def saludar(self):                  # se asoma, se esconde, se asoma por el otro lado y saluda a reverencias
        nada = dict(izq=(), der=())
        return [self.asoma(-64, 88, ojo='abierto', mira=(9, 0), ceja=5), self.asoma(-40, 158, coleta=-1), self.asoma(58, 84, ojo='grande', mira=(-9, 0), ceja=7),
            self.kobeni(rayas((52, 60, 36, 46), (308, 60, 324, 46), (180, 0, 180, -20)), y=-10, ojo='grande', boca='o', ceja=10, coleta=-1, izq=((56, 170), (52, 116), -10, 'abierta'), der=((56, 170), (52, 116), -10, 'abierta')),
            self.kobeni(gota(74, 56, 1, -30), gota(290, 60, 1, 30), reverencia=True, y=14), self.kobeni(ojo='abierto', boca='onda', ceja=6, rubor=1, y=-4, coleta=1), self.kobeni(gota(60, 50, 1, -30), gota(304, 54, 1, 30), reverencia=True, y=14),
            self.kobeni(ojo='abierto', boca='feliz', rubor=1, ceja=6, giro=4, izq=((50, 168), (56, 112), 6, 'abierta'))]
    def despedir(self):                 # entrega la renuncia, sale corriendo y ahí queda la carta con su horquilla
        return [self.kobeni(carta(180, 172, 0, .8), izq=((86, 206), (134, 190), 60, 'puno'), der=((86, 206), (134, 190), 60, 'puno'), ojo='abierto', boca='onda', ceja=8), self.kobeni(carta(180, 172, -5, .8), chorros(), izq=((86, 206), (134, 190), 60, 'puno'), der=((86, 206), (134, 190), 60, 'puno'), ojo='apretado', boca='abierta', rubor=1, ceja=8, y=-3),
            self.svg(self.busto(reverencia=True, y=30, izq=(), der=()), G('', brazo(-1, (84, 100), (142, 58), 50, 'puno', (70, 214)), brazo(1, (84, 100), (142, 58), 50, 'puno', (70, 214))), carta(180, 14, 0, .86)),
            self.svg(carta(150, 60, -16), nube([(214, 178, 34), (262, 160, 40), (312, 182, 30)]), G('translate(268 72) rotate(16) scale(.52) translate(-180 -110)', self.cabeza(ojo='apretado', boca='abierta', ceja=8, coleta=-1)), rayas((196, 96, 168, 100), (190, 122, 158, 126))),
            self.svg(carta(150, 124, 10), nube([(262, 190, 20), (296, 180, 26), (332, 194, 18)]), gota(230, 120, .9, 60), gota(272, 104, .9, 60)), self.svg(G('translate(180 176) scale(1 .62)', carta(0, 0, -72, 1.2)), horquilla(252, 190, -14, 1.5), gota(112, 150, 1))]
    def pensar(self):                   # bucle: la madeja de nervios da vueltas y ella no sabe adónde mirar
        lio = 'M'+' L'.join(f'{(25+17*math.sin(a*2.3))*math.cos(a)*1.25:.1f} {(25+17*math.sin(a*2.3))*math.sin(a)*.95:.1f}' for a in (k*.27 for k in range(94)))
        def q(i):
            f = i/8; v = math.sin(math.tau*f); cosas = G(f'translate(180 {-10+3*math.cos(math.tau*f*2):.1f}) scale(1.1 .68) rotate({360*f:.1f})', P(lio, s=K, w=9), P(lio, s='#B9A3FF', w=4.5))
            for j in range(4):
                u = (f+j/4) % 1; s = (-1, 1, -1, 1)[j]
                if .04 < u < .9: cosas += gota(180+s*(74+66*u), 24-70*u*(1-u)*1.6+84*u*u, .62+.3*u, s*(30+50*u))
            ag = ((48, 150), (90, 88), 24, 'abierta')
            return self.svg(self.busto(izq=ag, der=ag, x=0, giro=2.5*v, ojo='grande', mira=(8*math.cos(math.tau*f), 5*v), boca='onda', ceja=7, coleta=v), cosas)
        return vuelta(q)
    def caricia(self):                  # le da pena: se pone roja, se tapa la cara, espía entre los dedos y tiembla
        m = lambda x, y: mano(x, y, borde=K, manga='#5B8DEF'); tapa = lambda y, g=22: ((60, 176), (120, y), g, 'abierta')
        vapor = G('', *[capas(f'M{x} {y} c{-8*s} -8 {8*s} -14 0 -24 c{-7*s} -8 {5*s} -12 {2*s} -18', [(K, 15), ('#FFD9D9', 8)]) for x, y, s in ((74, 72, 1), (288, 72, -1))])
        return [self.kobeni(m(180, -14), ojo='abierto', mira=(0, -9), ceja=6), self.kobeni(m(176, 24), gota(292, 74, .9), ojo='grande', boca='onda', rubor=1, ceja=9, y=6, coleta=1),
            self.kobeni(m(184, 24), vapor, ojo='espiral', boca='onda', rubor=2, ceja=9, y=7, giro=-4, coleta=-1), self.kobeni(vapor, gota(52, 100, .9, -20), ojo='apretado', rubor=2, ceja=6, x=-5, y=10, giro=-4, izq=tapa(156), der=tapa(156), coleta=1),
            self.kobeni(gota(306, 96, .9, 20), ojo='grande', boca='onda', rubor=2, ceja=8, x=6, y=10, giro=4, izq=tapa(190, 12), der=tapa(190, 12), coleta=-1), self.kobeni(corazon(306, 34, 1.1, borde=K), ojo='cerrado', boca='feliz', rubor=2, ceja=5, giro=-3, y=3, izq=((70, 214), (150, 196), 62, 'puno'), der=((70, 214), (150, 196), 62, 'puno'), coleta=.4)]

    # ---- el coche
    def coche(self, i, *encima, humo=True, **p):
        f = i/8; bota = -3*salto(i); v = math.sin(math.tau*f)
        rueda = lambda x: G(f'translate({x} 183) rotate({f*360:.1f})', C(0, 0, 24, 24, GOMA, K, 6), C(0, 0, 12, 12, COCHE2, K, 4), P('M0 -8 V-1', s=K, w=6))
        caja = P('M20 184 V148 C20 136 30 130 46 128 L66 76 C70 66 78 62 90 62 H214 C226 62 234 66 240 76 L268 124 L326 134 C342 138 348 148 348 160 V184 C348 190 344 192 338 192 H30 C24 192 20 190 20 184 Z', COCHE, K, 7)
        dentro_ = P('M80 126 L94 82 H210 L236 126 Z', '#4C5F75', K, 6)+P('M216 92 L232 122', s=CRISTAL, w=8)
        volante = capas('M232 96 L214 126', [(K, 15), (GOMA, 7)])
        puerta = P('M74 126 H246 V178 H74 Z', COCHE, K, 6)+P('M210 142 H230', s=K, w=7)+P('M28 160 H70 M250 160 H338', s=COCHE2, w=7)+C(334, 150, 9, 11, SOL, K, 5)+P('M20 150 H32 V166 H20 Z', ROJO, K, 5)+P('M322 178 H352 M16 178 H44', s=K, w=15)+P('M322 178 H351 M17 178 H44', s=COCHE2, w=7)
        manos = G('', capas('M150 134 L196 128', [(K, 27), (TRAJE, 18)]), C(212, 122, 13, 12, PIEL, K, 5))
        cab = G(f'translate(150 {62+2*v:.1f}) rotate({4*v:.1f}) scale(.74) translate(-180 -112)', self.cabeza(coleta=.6*v, **p))
        cosas = ''
        for j in range(4) if humo else ():
            u = (f+j/4) % 1
            if .04 < u < .94: cosas += gota(98-92*u, 52-60*u*(1-u)+26*u*u, .55+.25*u, 60+40*u)
        gases = ''.join(G(f'translate({16-26*u:.1f} {184-16*u:.1f}) scale({.5+.8*u:.2f})', C(0, 0, 13, 12, HUMO, K, 5)) for u in ((f*2+j/2) % 1 for j in range(2)) if .06 < u < .9) if humo else ''
        return self.svg(G('translate(10.8 12.4) scale(.94)', gases, G(f'translate(0 {bota:.1f})', caja, dentro_, volante, cab, puerta, manos), rueda(86), rueda(284), cosas), *encima)
    def caminar(self): return vuelta(lambda i: self.coche(i, ojo='grande', mira=(7, 0), boca='abierta' if int(i) % 8 < 4 else 'onda', ceja=8))
    def transformar(self):              # oye el claxon, su propio coche se le echa encima y ya va dentro
        frente = P('M40 214 V122 C40 108 50 102 64 100 L88 34 C92 22 102 16 116 16 H244 C258 16 268 22 272 34 L296 100 C310 102 320 108 320 122 V214 Z', COCHE, K, 8)+P('M84 98 L104 42 C106 36 110 34 116 34 H244 C250 34 254 36 256 42 L276 98 Z', CRISTAL, K, 7)+P('M128 48 L108 88 M160 48 L144 78', s='#DDF3FF', w=10)
        frente += C(86, 138, 25, 22, SOL, K, 7)+C(274, 138, 25, 22, SOL, K, 7)+C(82, 134, 11, 9, '#FFF8D0')+C(270, 134, 11, 9, '#FFF8D0')+P('M130 130 H230 M130 146 H230', s=K, w=8)+P('M28 172 H332 V194 H28 Z', COCHE2, K, 7)+P('M146 166 H214 V198 H146 Z', '#FFFFFF', K, 6)+P('M160 182 H200', s='#3F8F5A', w=8)
        return [self.kobeni(rayas((22, 60, 40, 66), (22, 100, 40, 98), (30, 24, 46, 38)), ojo='grande', mira=(-9, 0), boca='abierta', ceja=10, giro=6, x=8, izq=((56, 170), (52, 116), -10, 'abierta'), der=((56, 170), (52, 116), -10, 'abierta')),
            self.svg(frente, rayas((24, 84, 8, 74), (336, 84, 352, 74), (180, -6, 180, -26), (92, 0, 82, -16), (268, 0, 278, -16))), self.svg(aplasta(1.02, .84, dentro(self.coche(1, humo=False, ojo='apretado', boca='abierta', ceja=8))))]

    # ---- su baile: la máquina de baile
    def bailar(self):                   # un paso por golpe, llorando; las flechas suben y la baldosa que pisa se enciende
        def miembro(pts, c, w): return capas('M'+' L'.join(f'{x} {y}' for x, y in pts), [(K, w+9), (c, w)])
        def q(i):
            golpe = i % 2 == 0; k = i//2; s = (-1, 1, -1, 1)[k]
            cx = 180+(10*s if golpe else 0); y = (0, 0, -12, -4)[k] if golpe else 9      # la cadera va hacia el pie que pisa
            pies = [((146, 152), (112, 188)), ((206, 160), (206, 188))] if k == 0 else [((154, 160), (154, 188)), ((214, 152), (248, 188))] if k == 1 else [((140, 146), (128, 176)), ((220, 146), (232, 176))] if k == 2 else [((158, 160), (156, 188)), ((222, 142), (200, 164))]
            if not golpe: pies = [((150, 166), (158, 188)), ((210, 166), (202, 188))]
            pierna = lambda n: G('', miembro([(cx+(-11, 11)[n], 132+y), pies[n][0], pies[n][1]], SOLAPA, 19), P(f'M{pies[n][1][0]-(16 if n == 0 else 11)} {pies[n][1][1]+11} C{pies[n][1][0]-14} {pies[n][1][1]-6} {pies[n][1][0]+14} {pies[n][1][1]-6} {pies[n][1][0]+(11 if n == 0 else 16)} {pies[n][1][1]+11} Z', '#8A5A3C', K, 5))
            a = [((112, 84), (84, 46), 'abierta'), ((236, 112), (262, 86), 'abierta')] if k == 0 else [((124, 112), (98, 86), 'abierta'), ((248, 84), (276, 46), 'abierta')] if k == 1 else [((116, 74), (92, 32), 'abierta'), ((244, 74), (268, 32), 'abierta')] if k == 2 else [((118, 124), (100, 92), 'paz'), ((242, 124), (260, 92), 'paz')]
            if not golpe: m = 'paz' if i > 4 else 'abierta'; a = [((126, 118), (106, 98), m), ((234, 118), (254, 98), m)]
            def bz(n):
                (c, d), (e, f), m = a[n]; mano_ = G(f'translate({e} {f+y}) rotate({(-12, 12)[n]}) scale({(.62, -.62)[n]:g} .62)', MANOS[m]())
                return miembro([(cx+(-22, 22)[n], 92+y), (c, d+y), (e, f+y)], TRAJE, 15)+(f'<g class="{m}{n}">{mano_}</g>' if gatolib.SUELTO else mano_)
            torso = G(f'translate({cx-180} {y})', P('M150 140 C148 116 150 98 156 86 H204 C210 98 212 116 210 140 Z', TRAJE, K, 6), P('M166 86 L180 116 L194 86 Z', CAMISA, K, 4), P('M176 92 H184 L186 122 L180 128 L174 122 Z', CORBATA, K, 3))
            pisa = {0: (0,), 1: (3,), 2: (), 3: (1,)}[k] if golpe else (1, 2)
            losa = lambda n, c: P(f'M{84+n*50-(6 if n < 2 else 0)} 195 h{40} l{(-3, 0, 4, 8)[n]} 14 h-44 Z', c, K, 3)
            suelo = P('M74 190 H286 L306 214 H54 Z', '#3B3560', K, 7)+''.join(losa(n, '#6E669C') for n in range(4))+''.join(losa(n, FLECHAS[n]) for n in pisa)
            suben = ''
            for j in range(4):
                u = (i/8+(0, .5, .25, .75)[j]) % 1
                if .02 < u < .98: suben += flecha((30, 30, 330, 330)[j], 176-196*u, (-90, 0, 90, 180)[j], FLECHAS[j])
            cab = G(f'translate({cx+3*s*golpe} {34+y}) rotate({6*s if golpe else 0}) scale(.64) translate(-180 -112)', self.cabeza(ojo='apretado' if k == 2 and golpe else 'grande', boca='abierta' if golpe else 'onda', ceja=9, rubor=1, coleta=s if golpe else -s), chorros())
            return self.svg(suben, suelo, pierna(0), pierna(1), torso, cab, bz(0), bz(1))
        return [q(i) for i in range(8)]

if __name__ == '__main__': Kobeni.principal()
