"""Dibuja los estados de Yoruichi: python3 libreto/yoruichi.py shell/assets/cat/keyboard/yoruichi [estado…]

La diosa del destello en su forma de bestia del trueno. Sin original en SVG: se dibuja todo, también
idle/1 y teclear, a partir de unas ilustraciones.
Idea: en esa forma es una gata de verdad. Rápida como el rayo, caprichosa y muy digna; y cuando
quiere, un gato negro.
"""
import math
import gatolib
from gatolib import alza, capas_patas, aplasta, dentro, salto, silueta, vuelta, BAJO, C, G, Gato, P, capas, corazon, espejo, manaza, mano, nota

K, PIEL, SOMBRA, ROSA = '#150E22', '#A0623F', '#74432B', '#E2705F'
PELO, MECHA, NEGRO, TRAJE, COSTURA = '#40356B', '#7663B8', '#2B2345', '#373056', '#5A4E8C'
RAYO, LUZ, ORO, ROJO, BOCA, LENGUA = '#FFE04A', '#FFFFFF', '#FFB31A', '#E0433A', '#5E1626', '#F2838B'
VERDE, TALLO, HUMO = '#A6CF5B', '#3E6B2C', '#CFC8DC'

# ---- electricidad
def puas(cx, cy, rx, ry, n, h, larga=1.7):
    """Contorno de chispas: ``n`` puntas de alto ``h``, una de cada dos más larga."""
    r = []
    for k in range(2*n):
        a = math.pi*k/n; m = 0 if k % 2 else h*(larga if k % 4 else 1); b = a+(0 if k % 2 else .09); r.append(f'{cx+(rx+m)*math.sin(b):.1f} {cy-(ry+m)*math.cos(b):.1f}')
    return 'M'+' L'.join(r)+' Z'
def halo(h=24, gira=0, x=180, y=112, rx=118, ry=92): return G(f'rotate({gira} {x} {y})', P(puas(x, y, rx, ry, 15, h), RAYO, K, 7), P(puas(x, y, rx-7, ry-7, 15, h*.6), LUZ))
def rayo(*p, w=9): return capas('M'+' L'.join(f'{x:g} {y:g}' for x, y in p), [(K, w+9), (RAYO, w), (LUZ, w*.4)])
def chispas(*l, s=1): return ''.join(G(f'translate({x} {y}) scale({s*1.5:g})', P('M3 -17 L-10 3 H-2 L-5 18 L11 -5 H3 Z', RAYO, K, 3.5)) for x, y in l)

# ---- zarpas de rayo: la muñeca en 0,0 y los dedos hacia arriba
def pata():                                 # la palma, con sus almohadillas
    return P('M-20 6 L-28 -8 L-21 -12 C-28 -32 -20 -44 -12 -42 C-8 -54 6 -54 9 -43 C20 -46 27 -32 21 -12 L29 -6 L20 6 L8 0 L0 9 L-8 0 Z', RAYO, K, 6)+P('M-15 -8 C-20 -28 -16 -36 -11 -34 C-7 -46 4 -46 7 -35 C16 -37 19 -26 15 -8 Z', LUZ)+C(0, -14, 9, 7, PIEL)+C(-11, -28, 4, 5, PIEL)+C(0, -34, 4, 5, PIEL)+C(11, -28, 4, 5, PIEL)
def dorso(): return P('M-26 21 C-30 8 -22 -4 -14 -8 L-20 -20 L-7 -12 L0 -24 L8 -12 L21 -20 L15 -7 C24 -3 30 8 27 21 Z', RAYO, K, 6)+P('M-18 18 C-21 6 -10 -2 0 -2 C11 -2 21 6 19 18 Z', LUZ)+P('M-10 19 V10 M1 19 V9 M12 19 V10', s=K, w=4)
MANOS = {'pata': pata, 'dorso': dorso}
def brazo(lado, codo, muneca, giro=0, m='pata', hombro=(114, 200), w=22):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Del codo a la mano, pelaje eléctrico con púas hacia atrás."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; n = math.hypot(e-c, f-d) or 1; u, v = (e-c)/n, (f-d)/n
    q = lambda t, l: f'{c+u*n*t-v*l:.0f} {d+v*n*t+u*l:.0f}'
    funda = f'M{q(1.05, 13)} L{q(.7, 13)} L{q(.3, 24)} L{q(.38, 14)} L{q(-.35, 20)} L{q(-.1, 5)} L{q(-.45, 0)} L{q(-.1, -7)} L{q(-.3, -21)} L{q(.36, -14)} L{q(.32, -24)} L{q(.72, -13)} L{q(1.05, -13)} Z'
    s = capas(f'M{a} {b} L{c} {d}', [(K, w+9), (PIEL, w)])+P(funda, RAYO, K, 6)+P(f'M{q(1, 0)} L{q(.1, 0)}', s=LUZ, w=11)+G(f'translate({e} {f}) rotate({giro})', MANOS[m]())
    s = espejo(s) if lado > 0 else s; return f'<g class="brazo{lado}">{s}</g>' if gatolib.SUELTO else s      # con nombre, para que anima.py no tome uno por otro
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): la mano morena sale del pelaje de rayo."""
    lado = lambda s: ' '.join(f'L{s*24} {v} L{s*(50 if v % 4 else 42)} {v+34} L{s*24} {v+26}' for v in range(50, 860, 58))
    der = lado(1); izq = ' '.join('L'+p.strip() for p in reversed(lado(-1).split('L')[1:]))
    return G(f'translate({x} {y})', P('M-22 -14 H22 V60 H-22 Z', PIEL, K, 8), manaza(PIEL, SOMBRA, K), P('M-18 -10 H18 V50 H-18 Z', PIEL), P(f'M-24 40 L-16 10 L-7 32 L1 4 L9 32 L18 10 L24 40 {der} L24 880 L-24 880 {izq} Z', RAYO, K, 8), P('M0 40 V880', s=LUZ, w=20))

# ---- el gato negro
def cara_gato(ojo='abierto', s=1):
    o = {'abierto': C(-17, 0, 11, 12, RAYO)+C(17, 0, 11, 12, RAYO)+C(-15, 0, 3, 9, K)+C(19, 0, 3, 9, K), 'cerrado': P('M-27 2 C-20 9 -12 9 -7 2 M7 2 C12 9 20 9 27 2', s=RAYO, w=6), 'luz': C(-17, 0, 12, 13, LUZ, RAYO, 5)+C(17, 0, 12, 13, LUZ, RAYO, 5)}[ojo]
    d = 'M-42 4 C-46 -8 -46 -40 -42 -52 C-32 -48 -22 -40 -16 -32 C-6 -35 6 -35 16 -32 C22 -40 32 -48 42 -52 C46 -40 46 -8 42 4 C42 24 22 34 0 34 C-22 34 -42 24 -42 4 Z'
    return G(f'scale({s})' if s != 1 else '', capas(d, [(RAYO, 13), (K, 6)], NEGRO), P('M-35 -38 L-32 -20 L-23 -28 Z M35 -38 L32 -20 L23 -28 Z', COSTURA), o, P('M-4 13 H4 L0 18 Z', ROSA), P('M-8 23 C-4 26 -1 25 0 20 C1 25 4 26 8 23', s=COSTURA, w=4))
def gato_sentado(x, y, s=1, ojo='abierto', v=0):
    d = ['M-34 60 C-40 26 -24 0 0 0 C24 0 40 26 34 60 Z', f'M30 54 C62 56 {74+v*4} 34 {62+v*8} 8']
    return G(f'translate({x} {y}) scale({s})', capas(d[1], [(RAYO, 27), (NEGRO, 14)]), capas(d[0], [(RAYO, 13), (K, 6)], NEGRO), P('M-10 58 V40 M10 58 V40', s=COSTURA, w=4), G('translate(0 -14)', cara_gato(ojo)))
def huella(x, y, s=1, giro=0): return G(f'translate({x} {y}) rotate({giro}) scale({s} {s*.7:.2f})', P('M-13 8 C-14 -4 -6 -8 0 -8 C6 -8 14 -4 13 8 C8 16 -8 16 -13 8 Z', ORO, K, 6), C(-17, -13, 6, 8, ORO, K, 5), C(0, -21, 6, 8, ORO, K, 5), C(17, -13, 6, 8, ORO, K, 5))
def humo(x, y, s=1, v=0): return G(f'translate({x} {y}) scale({s})', capas(f'M0 0 C{-14+v} -10 {14-v} -20 0 -34 C{-12+v} -46 {10-v} -52 {4} -64', [(K, 15), (HUMO, 8)]))
def espiga(x, y, giro): return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.1f})', capas('M0 -20 C4 -60 -4 -90 0 -170', [(K, 13), (TALLO, 6)]), P(puas(0, 4, 13, 29, 11, 7, 1.3), VERDE, K, 6), P('M-3 -14 V20', s='#D7EE9A', w=6))

class Yoruichi(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, RAYO, MECHA
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.busto()

    # ---- la cabeza
    def oreja(self, lado, giro=0, s=1):
        d = G(f'translate(134 58) rotate({-giro:g}) scale({s:g}) translate(-134 -58)', P('M108 76 L97 40 L105 44 L102 6 L117 24 L121 11 L133 30 L141 24 L158 54 Z', RAYO, K, 6), P('M115 66 L109 28 L120 38 L132 42 L146 56 Z', LUZ))
        return espejo(d) if lado > 0 else G('', d)
    def ojos(self, t, mira):
        r = ''; t = t if isinstance(t, tuple) else (t, t)
        for s, t in zip((-1, 1), t):
            x, y = 180+s*34, 112; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
            if t in ('feliz', 'cerrado'): r += P(f'M{q(-18, 6)} C{q(-9, -14)} {q(9, -17)} {q(23, -1)}' if t == 'feliz' else f'M{q(-18, 2)} C{q(-6, 12)} {q(10, 11)} {q(24, -7)}', s=K, w=8); continue
            if t == 'apretado': r += P(f'M{q(18, -14)} L{q(-14, 0)} L{q(18, 11)}', s=K, w=8); continue
            forma = {'calma': f'M{q(-20, 0)} L{q(25, -10)} C{q(24, 9)} {q(8, 16)} {q(-7, 14)} C{q(-16, 12)} {q(-20, 6)} {q(-20, 0)} Z',
                'abierto': f'M{q(-20, 2)} C{q(-10, -13)} {q(10, -21)} {q(26, -14)} C{q(26, 9)} {q(8, 19)} {q(-7, 17)} C{q(-16, 14)} {q(-20, 8)} {q(-20, 2)} Z'}.get(t, f'M{q(-21, 0)} C{q(-17, -24)} {q(20, -29)} {q(26, -8)} C{q(26, 15)} {q(6, 22)} {q(-7, 20)} C{q(-17, 17)} {q(-21, 9)} {q(-21, 0)} Z')
            if t == 'furia': r += G('', P(forma, RAYO, K, 7), C(x+s, y-2, 13, 11, LUZ)); continue
            i, pu = {'calma': (9, (2.8, 7)), 'abierto': (11, (3, 9)), 'grande': (15, (9, 12)), 'susto': (6, (2.2, 4))}[t]; dy = 3 if t == 'calma' else -1
            r += G('', P(forma, LUZ, K, 5), G('', C(x+mira[0], y+dy+mira[1]*(.4 if t == 'calma' else 1), i, i if t != 'calma' else 8, ORO, SOMBRA, 3), C(x+mira[0], y+dy+mira[1]*(.4 if t == 'calma' else 1), *pu, K)), P(f'M{q(-22, 1)} L{q(26, -11)} L{q(32, -18)}', s=K, w=8) if t in ('calma', 'abierto') else '')
        return r
    def boca(self, t):
        if t == 'w': return P('M160 150 C170 157 188 157 204 144', s=K, w=6)+P('M188 154 L195 163 L199 149 Z', LUZ, K, 3)
        if t == 'o': return C(180, 152, 9, 9, BOCA, K, 5)
        if t == 'feliz': return P('M155 144 C164 150 196 150 205 142 C204 160 194 166 180 166 C166 166 157 160 155 144 Z', BOCA, K, 5)+P('M161 148 L166 158 L172 150 Z M188 150 L194 158 L199 146 Z', LUZ)
        if t == 'lengua': return P('M158 146 C168 152 192 152 202 146', s=K, w=6)+P('M170 150 C168 176 194 176 192 150 Z', LENGUA, K, 5)
        if t == 'onda': return P('M156 152 L165 145 L174 154 L184 145 L194 154 L203 146', s=K, w=6)
        if t == 'bufa': return P('M150 144 C164 138 196 138 210 144 C214 166 200 174 180 174 C160 174 146 166 150 144 Z', BOCA, K, 6)+P('M155 144 L163 162 L171 142 Z M189 142 L197 162 L205 144 Z M168 172 L174 162 L180 173 L186 162 L192 172 Z', LUZ)
        return P('M154 143 C166 137 194 137 206 143 C212 174 148 174 154 143 Z', BOCA, K, 5)+P('M165 161 C172 154 188 154 195 161 C188 168 172 168 165 161 Z', LENGUA)+P('M159 144 L165 156 L172 142 Z M188 142 L195 156 L201 144 Z', LUZ)
    def coleta(self, v=0): return G(f'rotate({v*7:.1f} 236 56)', P('M222 48 C262 24 306 44 318 86 L326 134 L310 122 L314 160 L294 136 L286 158 C284 128 272 104 246 92 Z', PELO, K, 7), P('M256 52 C284 56 300 78 304 104 M258 70 C276 78 286 92 290 112', s=MECHA, w=6))
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False, orejas=(0, 0), agacha=1, coleta=0, ceja=0, encima=''):
        """``orejas``: cuánto se abre cada una; ``agacha``: su tamaño. ``ceja``: cuánto suben."""
        nuca = P('M110 158 L92 166 L98 140 L86 138 C84 60 110 28 180 26 C250 28 276 60 274 138 L262 140 L268 166 L250 158 Z', PELO, K, 7)
        lazo = P('M226 44 L250 30 L256 46 L268 60 L246 70 Z', ROJO, K, 5)+P('M236 46 L252 56', s=LUZ, w=5)
        cara = P('M114 86 C112 118 120 144 142 158 C156 168 168 174 180 174 C192 174 204 168 218 158 C240 144 248 118 246 86 C238 42 122 42 114 86 Z', PIEL, K, 6)
        r = G('', C(134, 140, 13, 7, ROSA), C(226, 140, 13, 7, ROSA)) if rubor else ''
        cejas = P(f'M124 {88-ceja} L160 {98-ceja*.3:.0f} M236 {88-ceja} L200 {98-ceja*.3:.0f}', s=K, w=7)
        flequillo = P('M116 176 L104 160 L100 176 C86 140 84 100 96 76 C108 42 142 26 180 26 C218 26 252 42 264 76 C276 100 274 140 260 176 L256 160 L244 176 C246 146 246 124 238 100 C232 92 224 84 216 76 L212 98 L200 74 L186 122 L180 78 L168 104 L160 74 L146 96 L144 80 C134 86 126 94 122 102 C114 124 114 146 116 176 Z', PELO, K, 6)+P('M110 82 C120 60 138 48 158 44 M202 44 C224 50 242 64 250 84 M100 108 C98 124 98 138 102 150 M260 108 C262 124 262 138 258 150', s=MECHA, w=6)
        return G('', G('', self.coleta(coleta)), lazo, nuca, cara, r, G('', self.ojos(ojo, mira)), cejas, P('M180 134 L176 139 H182', s=SOMBRA, w=4), G('', self.boca(boca)), flequillo, self.oreja(-1, orejas[0], agacha), self.oreja(1, orejas[1], agacha), encima)

    # ---- medio cuerpo tras la barra
    def cola(self, v=0): return G('', capas(f'M112 216 C64 216 {30-v*4:.0f} 190 {32-v*6:.0f} 150 C{34-v*8:.0f} 122 {48-v*12:.0f} 112 {40-v*18:.0f} 82', [(K, 29), (RAYO, 21), (NEGRO, 10)]))
    def cuerpo(self): return G('', P('M92 216 C94 194 114 182 146 176 H214 C246 182 266 194 268 216 Z', TRAJE, K, 7), P('M150 216 L156 196 M210 216 L204 196', s=COSTURA, w=5),
        P('M112 194 L122 180 L108 174 L130 170 L136 158 H224 L230 170 L252 174 L238 180 L248 194 L228 190 L222 204 L208 192 L196 208 L180 194 L164 208 L152 192 L138 204 L132 190 Z', RAYO, K, 6), P('M136 180 L146 170 H214 L224 180 L206 184 L194 194 L180 186 L166 194 L154 184 Z', LUZ))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (74, 178), (50, 184), 0, 'dorso'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*132} 214)', brazo(lado, (48, y+50), (48, y), 0, 'pata', (48, 232)))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, medio='', cola=0, **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return (('' if cola is None else self.cola(cola))+G(f'translate({x*.5:g} {max(0, y)})' if x or y > 0 else '', self.cuerpo())+G(f'translate({x} {y}) rotate({giro} 180 185)' if x or y or giro else '', self.cabeza(**p))+medio+b(-1, izq)+b(1, der))
    def yoru(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # se lame la zarpa como una gata, le da un calambre y hace como si nada
        q = self.yoru; lame = lambda x, y, g: ((66, 206), (x, y), g, 'pata')
        return {1: q(top=0), 2: q(ojo='cerrado', boca='lengua', izq=lame(132, 190, 22), giro=-4, cola=.6, orejas=(4, 0)), 3: q(ojo='cerrado', boca='lengua', izq=lame(136, 176, 26), giro=-8, y=3, cola=1, orejas=(8, 0), coleta=.5),
            4: q(chispas((96, 118), (74, 84), (292, 84)), atras=halo(22), ojo='susto', boca='onda', izq=lame(112, 184, 10), y=-6, cola=-1, ceja=10, orejas=(-4, -4), coleta=-1), 5: q(ojo='calma', mira=(8, 0), boca='onda', rubor=True, giro=3, cola=-.4, orejas=(0, 16)), 6: q(ojo='cerrado', cola=.2, coleta=.4)}
    def hablando(self):                 # mueve las orejas al hablar, como un gato; al final, un guiño
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return self.dichos(q(), q(boca='o', orejas=(8, -4)), q(boca='abierta', orejas=(-5, 9), giro=2), q(boca='feliz', orejas=(3, 3)), q(boca='abierta', orejas=(10, -6), giro=-2), q(ojo=('abierto', 'cerrado'), boca='abierta', orejas=(-10, 12), giro=6, y=-6, cola=.8, coleta=8))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda *a, **p: ''.join(a)+self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 5)), q(halo(18, 4, y=124, ry=80), ojo='furia', boca='abierta', orejas=(6, 6), cola=.5),
            alza(brazo, ((74, 178), (50, 184), 0, 'dorso'), ((58, 156), (48, 106), -4, 'pata'), self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        alto, bajo = ((58, 156), (48, 106), -4, 'pata'), ((62, 168), (56, 206), 180, 'pata')
        q = lambda l, a='', **p: self.svg(a, self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, y=3, **p), top=0, bajo=BAJO)
        return [q(-1, mira=(-5, 5)), q(1, halo(18, 4, y=124, ry=80), ojo='furia', boca='abierta')]
    def saludar(self):                  # cae un rayo, donde pega hay un gato negro, y del gato sale ella
        cae = rayo((214, -62), (176, 4), (206, 26), (158, 96), (196, 112), (172, 204), w=20); golpe = P(puas(176, 200, 62, 16, 9, 20), RAYO, K, 7)+P(puas(176, 202, 44, 8, 9, 12), LUZ)
        hola = lambda x, y, g: ((58, 150), (x, y), g, 'pata')
        return [self.svg(cae, golpe), self.svg(gato_sentado(180, 137, 1.15, 'cerrado'), chispas((96, 176), (270, 168), (120, 120))), self.svg(gato_sentado(180, 137, 1.15, 'abierto', 1), chispas((92, 150), (278, 140))),
            self.svg(G('translate(180 108) scale(1.05) translate(-180 -112)', halo(30, 8)), gato_sentado(180, 132, 1.15, 'luz')),
            self.yoru(chispas((30, 60), (330, 60), (70, 0), (300, 4)), atras=halo(24), y=-8, ojo='abierto', boca='feliz', izq=hola(48, 104, -12), der=hola(48, 104, -12), cola=1, coleta=-1, orejas=(4, 4)),
            self.yoru(izq=hola(52, 92, 4), boca='feliz', giro=-3, cola=-.4, coleta=.6), self.yoru(izq=((60, 156), (62, 118), 40, 'pata'), ojo=('calma', 'cerrado'), boca='feliz', giro=3, cola=.5, coleta=-.6), self.yoru(izq=hola(52, 92, 4), ojo='feliz', boca='feliz', giro=-3, cola=-.4, coleta=.6)]
    def despedir(self):                 # un guiño, un relámpago, y ya no está: quedan sus huellas humeando
        hola = lambda x, y, g: ((58, 150), (x, y), g, 'pata')
        raya = rayo((-6, 150), (70, 118), (96, 142), (180, 84), (214, 112), (300, 40), (322, 62), (366, 16), w=20)
        return [self.yoru(izq=hola(50, 94, -4), boca='feliz', giro=-3, cola=.4), self.yoru(chispas((314, 60)), izq=hola(60, 104, 26), ojo=('calma', 'cerrado'), boca='lengua', giro=5, cola=-.6, orejas=(0, 10)),
            self.svg(halo(30, 4, rx=116, ry=100), silueta(self.busto(izq=(), der=(), cola=None), NEGRO), P('M126 106 L162 118 C156 130 132 128 126 106 Z M234 106 L198 118 C204 130 228 128 234 106 Z', RAYO), chispas((40, 40), (322, 150), (318, 12), (36, 160))), self.svg(gato_sentado(180, 137, 1.15, 'abierto', -1), chispas((84, 172), (282, 160))),
            self.svg(raya, G('translate(300 62) rotate(-32) scale(.8)', capas('M-96 26 C-70 0 -30 -6 0 0 M-60 14 L-96 40 M-20 6 L14 34', [(RAYO, 34), (NEGRO, 21)]), G('translate(22 -10)', cara_gato('abierto', .8)))),
            self.svg(huella(84, 188, 1.1, 14), humo(84, 160, .8), huella(176, 184, 1.1, 14), humo(176, 156, .95, 4), huella(268, 178, 1.1, 14), humo(268, 150, 1.1, 8), chispas((226, 150), (128, 156), s=.8))]
    def pensar(self):                   # bucle: el juguete de Urahara; no puede no mirarlo
        def q(i):
            f = i/8; v = math.sin(math.tau*f); w = math.cos(math.tau*f); zas = lambda s: max(0, s*math.sin(math.tau*(f+.05)))**1.5
            b = lambda s: ((62-2*zas(s), 186-30*zas(s)), (56+6*zas(s), 156-66*zas(s)), 8*zas(s), 'pata')
            return self.svg(self.busto(izq=b(-1), der=b(1), ojo='grande', mira=(9*v, -7+3*abs(v)), boca='feliz' if int(i) % 4 in (1, 2) else 'o', giro=6*v, x=5*v, orejas=(6*max(0, -v), 6*max(0, v)), cola=w, coleta=-w), espiga(180+112*v, -10+26*v*v, -24*v))
        return vuelta(q)
    def caricia(self):                  # en esta forma cambia de humor sin parar: un chispazo, otro humor
        m = lambda x, y: mano(x, y, borde=K, manga='#4F8F6A'); garra = ((58, 156), (54, 108), -6, 'pata')
        return [self.yoru(m(180, -16), mira=(0, -7), orejas=(-4, -4), cola=.4), self.yoru(m(176, 26), ojo='feliz', boca='feliz', rubor=True, y=9, giro=-5, orejas=(24, 24), agacha=.86, cola=1, coleta=1),
            self.yoru(chispas((24, 24), (336, 24)), atras=halo(28, 6), ojo='abierto', boca='bufa', y=-5, izq=garra, der=garra, orejas=(18, 18), cola=-1, ceja=-3, coleta=-1), self.yoru(m(184, 28), ojo='feliz', boca='abierta', rubor=True, y=12, giro=7, orejas=(26, 26), agacha=.84, cola=1, coleta=.6),
            self.yoru(chispas((40, 60), (318, 60)), ojo='cerrado', boca='onda', giro=-9, x=-5, orejas=(0, 0), cola=-.6, ceja=4), self.yoru(corazon(316, 30, 1.3, borde=K), ojo=('calma', 'cerrado'), boca='feliz', rubor=True, giro=3, orejas=(0, 8), cola=.5)]

    # ---- gato negro al galope
    def galope(self, i, *encima, estela=True, ojo='abierto'):
        f = i/8; a = math.tau*f*2; e = math.cos(a); y = -9*math.sin(a); L = []
        for x0, y0, fase, s in ((132, 138, .35, -1), (120, 140, 0, -1), (222, 138, .35, 1), (212, 140, 0, 1)):      # atrás y delante se abren y se juntan a la vez
            c = math.cos(a+fase); sube = max(0, math.sin(a+fase))*20; px = x0+s*(6+44*c); py = 192-sube
            L.append((f'M{x0} {y0+y:.1f} Q{x0+s*(20*c)-10:.1f} {(y0+y+py)/2:.1f} {px:.1f} {py:.1f} l8 1', 15))
        lomo = (f'M{122-6*e:.1f} {134+y:.1f} C150 {120+y-10*(1-e):.1f} 188 {120+y-10*(1-e):.1f} {216+6*e:.1f} {130+y:.1f}', 42)
        cola = (f'M{106-6*e:.1f} {126+y:.1f} C{74-6*e:.1f} {120+y:.1f} {62-4*e:.1f} {100+y+8*e:.1f} {34-6*e:.1f} {104+y+14*e:.1f}', 13)
        todo = [cola, *L, lomo]; cuerpo = ''.join(P(d, s=RAYO, w=w+14) for d, w in todo)+''.join(P(d, s=NEGRO, w=w) for d, w in todo)
        cab = G(f'translate({250+7*e:.1f} {98+y:.1f}) rotate({5*math.sin(a):.1f})', cara_gato(ojo, 1.12), P('M-34 -70 L-44 -52 L-36 -54 M34 -70 L46 -50 L38 -52', s=RAYO, w=6))
        tras = ''
        for j in range(3) if estela else ():
            u = (f*2+j/3) % 1
            if .05 < u < .9: tras += G(f'translate({70-74*u:.1f} {(150, 178, 118)[j]}) scale({1-.35*u:.2f})', rayo((-26, 6), (-6, -8), (2, 6), (26, -8), w=8))
        return self.svg(G('translate(12 0)', tras, cuerpo, cab), *encima)
    def caminar(self): return vuelta(self.galope)
    def transformar(self):              # se carga, le cae el rayo encima y sale el gato
        rayazo = rayo((236, -62), (176, -6), (222, 18), (150, 84), (206, 104), (160, 206), w=38)
        gato = lambda s: G(f'translate(180 150) scale({s})', capas('M-34 60 C-40 26 -24 0 0 0 C24 0 40 26 34 60 Z', [(LUZ, 12)], K))
        return [self.yoru(chispas((34, 70), (328, 66), (60, 10), (304, 6)), atras=halo(20, 6), y=16, ojo='furia', boca='w', cola=1, coleta=-1, orejas=(6, 6)),
            self.svg(G('translate(180 120) scale(1.05 1.1) translate(-180 -120)', halo(28, 8, y=122)), rayazo, chispas((30, 30), (334, 36), (30, 190), (332, 186))),
            self.svg(aplasta(1.08, .84, dentro(self.galope(2, estela=False, ojo='luz'))), chispas((60, 90), (110, 60), (318, 170), (40, 180)))]
    def bailar(self):                   # a cada golpe ya está en otro sitio, y donde estaba queda su imagen
        zarpa_, baja = ((56, 146), (54, 92), -4, 'pata'), ((66, 176), (58, 146), -8, 'pata')
        imagen = P('M92 214 C94 190 130 176 180 176 C230 176 266 190 268 214 Z', RAYO, K, 9)+P('M110 158 L92 166 L98 140 L86 138 C84 96 92 66 112 48 L104 6 L134 30 C150 25 210 25 226 30 L256 6 L248 48 C268 66 276 96 274 138 L262 140 L268 166 L250 158 C236 172 210 180 180 180 C150 180 124 172 110 158 Z', RAYO, K, 9)+P('M124 106 L160 118 C156 132 130 128 124 106 Z M236 106 L200 118 C204 132 230 128 236 106 Z', LUZ, ORO, 6)+P('M154 146 C166 158 194 158 206 146', s=ORO, w=8)
        def q(i):
            golpe = i % 2 == 0; k = i//2; s = (-1, 1, -1, 0)[k]
            sombra = lambda x, e=.62: G(f'translate({180+x} 207) scale({e}) translate(-180 -207)', imagen)
            atras = (sombra(-112, .54)+sombra(112, .54) if s == 0 else sombra(-s*104)) if golpe else ''
            n = nota((34, 306)[k % 2], -6, RAYO if k < 2 else MECHA, K) if golpe else ''
            izq, der = (zarpa_, zarpa_) if s == 0 and golpe else (zarpa_, baja) if golpe and s < 0 else (baja, zarpa_) if golpe else (baja, baja)
            ella = self.busto(y=-6 if golpe else 9, giro=6*s if golpe else 0, izq=izq, der=der, ojo='feliz' if golpe and s == 0 else 'abierto' if golpe else 'calma', boca='feliz' if golpe else 'w', cola=(s or 1) if golpe else 0, coleta=-s if golpe else .3, orejas=(8, 8) if golpe else (0, 0))
            return self.svg(atras, G(f'translate({180+(50*s if golpe else 0)} 207) scale(.76) translate(-180 -207)', ella), n)
        return [q(i) for i in range(8)]

if __name__ == '__main__': Yoruichi.principal()
