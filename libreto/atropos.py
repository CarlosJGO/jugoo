"""Dibuja los estados de Átropos: python3 libreto/atropos.py shell/assets/cat/keyboard/atropos [estado…]

Un vengador nocturno original: la polilla de la calavera, encapuchada y con las alas por capa. Se dibuja
todo, también idle/1 y teclear. Sin boca: hablan los ojos y las antenas.
Idea: donde está él se apaga la luz. De ahí el farol, y el rival del baile, con una bombilla por cabeza.
"""
import math
import gatolib
from gatolib import alza, capas_patas, foto, grupo, manaza, onda, vuelta, Pieza, BAJO, C, G, Gato, P, capas, espejo, mano

K, FILO, CAPA, BANDA, CAPUCHA, HUECO = '#0B0910', '#A8957E', '#2B2232', '#4D3B47', '#382C40', '#0F0B14'
HUESO, SOMBRA, OCRE, BRASA, NUCLEO, TENUE = '#E9DCC2', '#B5A288', '#D9822B', '#FF9326', '#FFF1BD', '#8A4A1C'
COBRE, VIDRIO, LUZ, ACERO, ROJO = '#B5652F', '#39404F', '#FFD85A', '#98A5B8', '#D93A4C'
DEFS = ('<defs><radialGradient id="lumbre" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#FFC14D" stop-opacity=".75"/><stop offset=".5" stop-color="#FF9326" stop-opacity=".28"/><stop offset="1" stop-color="#FF9326" stop-opacity="0"/></radialGradient></defs>')

# ---- cosas
def polilla(x, y, s=1, giro=0, abre=1):
    """Una de las suyas. ``abre``: de 0 (plegada) a 1."""
    ala = lambda l: G(f'scale({l*(.35+.65*abre):.2f} 1)', P('M0 2 C10 4 24 8 22 18 C12 24 2 16 0 8 Z', OCRE, K, 4), P('M0 -4 C10 -18 26 -24 34 -20 C34 -6 22 6 0 6 Z', SOMBRA, K, 4))
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.1f}) scale({s})', ala(-1), ala(1), C(0, 2, 4, 10, CAPA, HUESO, 3))
def farol(x, y, luz=True, giro=0, s=1, cuerda=False):
    """Colgado de la argolla, que está en 0,0; mide 78 de alto."""
    llama = P('M0 58 C-13 50 -7 38 0 28 C7 38 13 50 0 58 Z', '#FFFFFF' if luz else VIDRIO)
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.1f}) scale({s})', C(0, 44, 70, 62, 'url(#lumbre)') if luz else '', capas('M0 -8 V-300', [(K, 9), (SOMBRA, 4)]) if cuerda else '',
        C(0, 0, 9, 9, 'none', K, 11), C(0, 0, 9, 9, 'none', COBRE, 5), P('M-20 28 H20 L25 64 H-25 Z', LUZ if luz else VIDRIO, K, 6), llama, P('M-9 30 L-11 62 M9 30 L11 62', s=K, w=4), P('M-28 30 C-20 12 20 12 28 30 Z', COBRE, K, 6), P('M-30 64 H30 V76 H-30 Z', COBRE, K, 6))
def humo(x, y, s=1): return G(f'translate({x} {y}) scale({s})', capas('M0 0 C-14 -14 14 -26 0 -42 C-12 -56 10 -64 2 -78', [(K, 13), ('#8D8796', 6)]))
def calavera(x, y, s=1):
    """La mancha del lomo, que es la que da nombre a su especie."""
    return G(f'translate({x} {y}) scale({s})', P('M-17 -4 C-19 -26 19 -26 17 -4 C17 4 12 6 10 8 L8 18 H-8 L-10 8 C-12 6 -17 4 -17 -4 Z', HUESO, K, 4), C(-7, -3, 5, 6, K), C(7, -3, 5, 6, K), P('M-3 11 V17 M3 11 V17', s=K, w=2.5))
def impacto(x, y, r, giro=0):
    pico = lambda r: 'M'+' L'.join(f'{(r if k % 2 else r*.52)*math.cos(math.tau*k/16):.0f} {(r if k % 2 else r*.52)*math.sin(math.tau*k/16):.0f}' for k in range(16))+' Z'
    return G(f'translate({x} {y}) rotate({giro})', P(pico(r), ROJO, K, 7), P(pico(r*.6), NUCLEO))

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba
def garfio(x, y, giro, largo=30): return G(f'translate({x} {y}) rotate({giro})', P(f'M-7 4 L-6 {-largo*.6:.0f} H6 L7 4 Z', BANDA, FILO, 5), P(f'M-7 {-largo*.55:.0f} C-6 {-largo*.9:.0f} -1 {-largo*1.1:.0f} 5 {-largo*1.3:.0f} C8 {-largo} 8 {-largo*.8:.0f} 7 {-largo*.55:.0f} Z', HUESO, K, 3))
def abierta(): return G('', garfio(15, -8, 58, 24), garfio(-13, -20, -26), garfio(-1, -24, -3, 33), garfio(11, -20, 18), C(0, -11, 18, 17, BANDA, FILO, 5))
def puno(): return G('', P('M-19 0 C-25 -26 -16 -36 0 -36 C17 -36 25 -26 20 0 C10 9 -10 9 -19 0 Z', BANDA, FILO, 6), P('M-8 -33 V-18 M3 -34 V-18 M13 -31 V-18', s=FILO, w=4))
def posada(): return G('', *(G(f'translate({x} 8) rotate({180+g})', P('M-7 4 L-6 -14 H6 L7 4 Z', BANDA, FILO, 5), P('M-6 -13 C-5 -22 -1 -27 2 -30 C6 -24 7 -18 6 -13 Z', HUESO, K, 3)) for x, g in ((-18, 8), (0, 0), (18, -8))), P('M-27 12 C-29 -8 -16 -17 0 -17 C16 -17 29 -8 27 12 C14 18 -14 18 -27 12 Z', BANDA, FILO, 6))
MANOS = {'abierta': abierta, 'puno': puno, 'posada': posada}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(112, 202), s=1):
    """Coordenadas del lado izquierdo; el derecho es su espejo."""
    d = 'M{} {} L{} {} L{} {}'.format(*hombro, *codo, *muneca); (c, e), (f, g) = codo, muneca
    r = capas(d, [(FILO, 33), (CAPA, 23)])+P(f'M{c+(f-c)*.45:.0f} {e+(g-e)*.45:.0f} L{c+(f-c)*.6:.0f} {e+(g-e)*.6:.0f}', s=OCRE, w=23)+G(f'translate({f} {g}) rotate({giro}) scale({s})', MANOS[m]())
    r = espejo(r) if lado > 0 else r; return f'<g class="brazo{lado}">{r}</g>' if gatolib.SUELTO else r        # con nombre, para que anima.py no tome uno por otro
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``)."""
    bandas = ' '.join(f'M-22 {v} L0 {v+18} L22 {v}' for v in range(60, 860, 120))
    return G(f'translate({x} {y})', P('M-25 -14 H25 V880 H-25 Z', CAPA, FILO, 8), P(bandas, s=OCRE, w=11), manaza(BANDA, FILO, FILO), P('M-21 -8 H21 V20 H-21 Z', CAPA))

# ---- el rival: un presentador de feria con una bombilla por cabeza y un muelle por cuerpo
def rival(x, y, giro=0, sx=1, sy=1, dado=False):
    """``x, y``: centro de la bombilla. ``dado``: acaba de recibir, y se le va la luz."""
    n = 6; bx, by = 302, 206; px, py = x-52*math.sin(math.radians(giro)), y+52*sy; z = f'M{bx} {by} '+' '.join(f'L{bx+(px-bx)*(k+.5)/n+(17 if k % 2 else -17):.0f} {by+(py-by)*(k+.5)/n:.0f}' for k in range(n))+f' L{px:.0f} {py:.0f}'
    cara = (P('M-26 -20 L-10 -6 M-10 -20 L-26 -6 M10 -20 L26 -6 M26 -20 L10 -6', s=K, w=6)+C(0, 16, 11, 13, K) if dado else
        C(-17, -12, 7, 10, K)+C(17, -12, 7, 10, K)+P('M-31 4 C-14 14 14 14 31 4 C27 30 -27 30 -31 4 Z', '#FFFFFF', K, 5)+P('M-14 10 V22 M0 12 V24 M14 10 V22', s=K, w=3.5))
    cabeza = G(f'translate({x} {y}) rotate({giro}) scale({sx} {sy})', '' if dado else C(0, 0, 76, 76, 'url(#lumbre)'), P('M-17 34 H17 V58 H-17 Z', ACERO, K, 6), P('M-17 43 L17 48', s=K, w=4), P('M-17 38 C-20 24 -46 18 -46 -10 C-46 -62 46 -62 46 -10 C46 18 20 24 17 38 Z', '#A9A48E' if dado else LUZ, K, 7),
        P('M22 -40 L12 -28 L24 -20' if dado else 'M-30 -22 C-28 -34 -20 -40 -12 -42', s=K if dado else '#FFFFFF', w=5), G('', cara), P('M0 58 L-24 46 V72 Z M0 58 L24 46 V72 Z', ROJO, K, 5))
    return G('', G('', capas(z, [(K, 15), (ACERO, 7)])), cabeza)

class Atropos(Gato):
    defs, marco, cx, borde, color1, color2 = DEFS, '', 180, K, OCRE, HUESO
    inclina = 3
    movido = {'pensar': dict(fino=4), 'caminar': None}
    def reposo(self): return self.busto()

    # ---- la cabeza
    def ojos(self, t, mira=(0, 0)):
        r = ''
        for s in (-1, 1):
            x, y = 180+s*33, 116; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
            if t == 'cerrado': r += P(f'M{q(-17, 9)} Q{q(4, 10)} {q(23, -2)}', s=TENUE, w=6); continue
            forma = {'calma': f'M{q(-19, 8)} C{q(-8, -3)} {q(10, -12)} {q(27, -14)} C{q(28, 8)} {q(8, 20)} {q(-19, 8)} Z', 'furia': f'M{q(-21, 11)} L{q(31, -16)} C{q(28, 4)} {q(8, 17)} {q(-21, 11)} Z',
                'grande': f'M{q(-20, 6)} C{q(-18, -20)} {q(14, -32)} {q(29, -20)} C{q(34, 8)} {q(10, 24)} {q(-6, 20)} C{q(-15, 18)} {q(-20, 14)} {q(-20, 6)} Z'}[t]
            a, b = {'calma': (7, 7), 'furia': (6, 5), 'grande': (10, 12)}[t]
            r += G('', P(forma, BRASA, TENUE, 5), C(x+s*6+mira[0], y+(1 if t != 'grande' else -1)+mira[1]*.5, a, b, NUCLEO))
        return r
    def antena(self, lado, v=0):
        """Una pluma. ``v``: grados, a más, más abierta."""
        barbas = 'M142 46 L132 28 M142 46 L122 48 M126 32 L120 14 M126 32 L104 36 M108 21 L104 7 M108 21 L88 24'
        d = G(f'rotate({-v:g} 152 60)', P('M156 62 C158 28 124 0 72 7 C78 36 112 62 156 62 Z', HUESO, K, 6), P('M154 60 C138 38 112 20 82 12', s=SOMBRA, w=6), P(barbas, s=SOMBRA, w=5))
        return espejo(d) if lado > 0 else G('', d)
    def cabeza(self, ojo='calma', boca='', mira=(0, 0), rubor=False, ant=0, antd=None):
        capucha = P('M180 38 C222 44 264 74 262 120 C260 152 222 176 180 176 C138 176 100 152 98 120 C96 74 138 44 180 38 Z', CAPUCHA, FILO, 7)
        hueco = P('M180 88 C196 70 238 72 244 108 C248 142 212 164 180 164 C148 164 112 142 116 108 C122 72 164 70 180 88 Z', HUECO, BANDA, 5)
        return G('', self.antena(-1, ant), self.antena(1, ant if antd is None else antd), capucha, P('M180 48 V74 M158 54 C160 62 164 68 168 73 M202 54 C200 62 196 68 192 73', s=BANDA, w=6), hueco, G('', self.ojos(ojo, mira)))

    # ---- medio cuerpo, agazapado en el borde de la barra
    def cuello(self):
        n = 30; p = [(180+(100 if k % 2 else 84)*math.cos(a), 152+(38 if k % 2 else 28)*math.sin(a)) for k in range(n) for a in (math.tau*k/n,)]
        return G('', P('M'+' L'.join(f'{x:.0f} {y:.0f}' for x, y in p)+' Z', HUESO, K, 6), P(' '.join(f'M{180+a} 172 L{180+a*1.12:.0f} 180' for a in (-56, -34, 34, 56)), s=SOMBRA, w=6))
    def capa(self):
        ala = P('M180 160 C126 128 72 136 44 160 C22 180 12 200 8 216 H180 Z', CAPA, FILO, 7)+P('M40 172 C62 176 74 190 78 214 M66 152 C98 162 116 184 120 214', s=BANDA, w=9)+P('M22 196 C34 196 42 204 44 214', s=OCRE, w=8)
        return G('', ala, espejo(ala), calavera(180, 198, .85))
    def ala(self, lado, v=0):
        """Abierta: por fuera es ceniza y por dentro, brasa."""
        d = G(f'rotate({v:g} 128 176)', P('M136 172 C96 148 44 146 10 170 C10 196 62 222 136 212 Z', OCRE, K, 7), P('M108 166 C74 164 46 170 30 184 M118 188 C92 186 72 190 58 200', s=K, w=9),
            P('M140 186 C104 172 52 160 16 138 C-6 106 -12 60 -4 16 C44 30 110 88 146 156 Z', CAPA, FILO, 7), P('M12 38 C16 78 28 112 48 140 M50 62 C56 96 68 124 88 152', s=BANDA, w=10), P('M4 100 L22 94 M12 124 L30 114', s=OCRE, w=8), C(74, 104, 11, 13, HUESO, K, 5), C(74, 104, 4, 6, K))
        return espejo(d) if lado > 0 else G('', d)
    def torso(self): return G('', P('M118 216 C116 180 140 160 180 160 C220 160 244 180 242 216 Z', CAPA, FILO, 7), calavera(180, 198, .85))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (74, 176), (62, 184), 0, 'posada'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*122} 214)', brazo(lado, (58, y+40), (58, y), 0, 'abierta', (58, 232)))
    def embozo(self):
        """El ala por delante de la cara: solo deja ver los ojos."""
        return G('', P('M12 218 C14 176 44 146 92 140 C120 146 132 140 150 134 C168 146 192 146 208 136 C226 144 246 142 262 130 C296 146 334 176 342 218 Z', CAPA, FILO, 7), P('M92 142 C84 170 84 194 88 214 M150 138 C148 166 150 192 156 214 M208 140 C214 166 220 192 222 214', s=BANDA, w=9), P('M40 172 C52 184 56 200 56 214 M300 160 C290 180 288 200 290 214', s=OCRE, w=8))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, alas=None, delante='', oscuro=False, ojo='calma', mira=(0, 0), **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano[, opciones]) en coordenadas de la izquierda.
        ``alas``: grados que se abren, o None = plegadas. ``oscuro``: sin luz; solo se le ven los ojos."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v[:4], **(v[4] if len(v) > 4 else {})) if v else ''
        cuerpo = self.capa() if alas is None else self.ala(-1, alas)+self.ala(1, alas)+self.torso(); t = f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else ''
        d = G(f'translate({x*.4:g} {max(0, y)})' if x or y > 0 else '', cuerpo)+G(f'translate({x*.7:g} {y*.8:g})' if x or y else '', self.cuello())+G(t, self.cabeza(ojo=ojo, mira=mira, **p))+delante+b(-1, izq)+b(1, der)
        return apaga(d)+G(t, self.ojos(ojo, mira)) if oscuro else d
    def atropos(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # ha oído algo: una antena, la otra, se emboza hasta los ojos, y nada
        q = self.atropos
        return {1: q(top=0), 2: q(mira=(-8, 0), giro=-4, ant=14, antd=-4), 3: q(mira=(8, 0), giro=4, ant=-4, antd=14, ojo='grande'), 4: q(delante=self.embozo(), ojo='furia', y=5, ant=6),
            5: q(delante=self.embozo(), ojo='furia', y=5, mira=(-8, 0), ant=-3), 6: q(ojo='cerrado', y=3)}
    def hablando(self):                 # sin boca: la voz es una brasa que tiembla en lo oscuro, y las antenas marcan
        q = lambda alto=0, *e, **p: self.busto(izq=(), der=(), delante=(P(f'M158 149 Q165.5 {149-alto} 173 149 T188 149 T203 149', s=BRASA, w=5) if alto else '')+''.join(e), **p)
        return self.dichos(q(), q(7, ant=9, antd=2), q(13, ant=-7, antd=5), q(18, ant=14), q(-10, ant=2, antd=12), q(18, polilla(70, 6, 1, -28), polilla(292, -6, .9, 24, .6), ojo='grande', ant=26))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 8)), q(ojo='furia', mira=(0, 6), ant=14), alza(brazo, ((74, 176), (62, 184), 0, 'posada'), ((50, 164), (58, 106), -6, 'abierta'), self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        alto, bajo = ((50, 164), (58, 106), -6, 'abierta'), ((60, 170), (62, 208), 180, 'abierta')
        q = lambda l, **p: self.svg(self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, y=4, **p), top=0, bajo=BAJO)
        return [q(-1, mira=(-5, 8)), q(1, ojo='furia', mira=(5, 6), ant=14)]
    def saludar(self):                  # un farol encendido, una polilla que lo ronda… y se apaga: ya estaba ahí
        f = lambda luz, g=0: farol(180, 4, luz, g, cuerda=True)
        return [self.svg(f(True, 4)), self.svg(f(True, -4), polilla(112, 30, .9, -20)), self.svg(G('translate(0 84)', self.busto(oscuro=True, ojo='cerrado', izq=(), der=())), f(True, 3), polilla(236, 70, .9, 30, .5)),
            self.svg(self.busto(oscuro=True, ojo='grande', izq=(), der=(), y=6), G('translate(180 -44) scale(.7)', f'<g transform="translate(-180 -4)">{f(False)}</g>')), self.atropos(ojo='furia', alas=6, y=-6, ant=16),
            self.atropos(polilla(92, -30, .8, -20), polilla(284, -24, .7, 24), ojo='furia', alas=0, y=-2, ant=10), self.atropos(polilla(60, 30, .7, -30, .4), polilla(312, 10, .7, 24), ojo='calma', y=5, ant=-4), self.atropos(polilla(284, 128, .7, 14, .3), mira=(6, 2))]
    def despedir(self):                 # te mira a la luz del farol, la tapa con el ala, y queda el farol con su polilla
        lleva = lambda y, luz, m='puno': (farol(306, y-6, luz), ((44, 158), (54, y), 0, m)); suelo = lambda luz: farol(180, 129, luz)
        def q(y, luz, m='puno', **p): d, b = lleva(y, luz, m); return self.svg(self.busto(der=b, **p), d)
        nube = lambda l: ''.join(polilla(*m) for m in l)
        return [q(90, True, ojo='calma', mira=(8, 2), giro=3), q(66, True, ojo='furia', giro=-2, ant=10),
            self.svg(self.busto(der=((44, 158), (54, 66), 0, 'puno'), ojo='furia', mira=(8, 2), giro=3), farol(306, 60, True), self.ala(1, 4)),
            self.svg(self.busto(oscuro=True, ojo='furia', der=((44, 158), (54, 66), 0, 'puno')), farol(306, 60, False), humo(306, 56, .8)),
            self.svg(G('translate(0 46)', self.busto(oscuro=True, ojo='calma', izq=(), der=())), nube([(56, 96, 1, -30), (300, 84, 1.1, 24), (98, 40, .8, -12, .5), (258, 26, .9, 30)])),
            self.svg(suelo(False), nube([(40, 20, .9, -30), (322, 6, 1, 28), (108, -20, .8, -10, .4), (250, -34, .7, 20), (112, 110, 1, -24), (252, 96, 1.1, 34, .5)]), humo(180, 118, .8)), self.svg(suelo(False), polilla(180, 142, 1.5, 0, .8), humo(192, 116, .9))]
    def pensar(self):                   # bucle: el farol se mece como un péndulo, con una polilla alrededor, y él no le quita ojo
        def q(i):
            f = i/8; o = onda(f); a = math.tau*2*f; fx, fy = 180-104*o, -34-12*o*o
            return self.svg(self.busto(y=8, giro=-3*o, mira=(-9*o, -8), ojo='calma', ant=22+8*o, antd=22-8*o), farol(fx, fy, True, 15*o, .95, True), polilla(fx+52*math.cos(a), fy+42+20*math.sin(a), .75, 20*math.cos(a), .75))
        return vuelta(q)
    def caricia(self):                  # la mano llega y él ya no está; lo tiene detrás
        m = lambda x, y, g=0: G(f'translate({x} {y}) rotate({g})', mano(0, 0, '#FFD0A6', '#3E6E8E', K).replace('V-134', 'V-340'));      # la manga siempre igual, o anima.py la toma por otra
        nube = lambda l: ''.join(polilla(*q) for q in l)
        cruzado = dict(izq=((78, 178), (188, 184), 82, 'puno', dict(hombro=(100, 200))), der=((78, 178), (176, 196), 82, 'puno', dict(hombro=(100, 200))))
        return [self.atropos(m(180, -4), mira=(0, -8), ojo='grande', y=6, ant=20), self.svg(nube([(120, 90, 1.2, -30), (236, 84, 1.2, 26), (84, 150, 1.1, -14, .5), (276, 146, 1.1, 20), (180, 160, 1.3, 0)]), m(180, 60)),
            self.svg(nube([(52, 40, 1, -30), (308, 30, 1, 26), (30, 130, .9, -14, .5), (330, 128, .9, 20)]), m(166, 128, 6)), self.svg(self.busto(oscuro=True, ojo='grande', y=-2, **cruzado), m(44, 104, -4)),
            self.svg(self.busto(ojo='furia', mira=(-8, 0), y=-2, ant=12, **cruzado), m(36, 34, -6)), self.atropos(ojo='furia', ant=6, **cruzado)]

    # ---- planea: de lado, con las alas abiertas y dejando polvo
    def planeo(self):
        ala = lambda c, d: P('M34 -6 C10 -52 -50 -108 -128 -122 C-134 -96 -122 -78 -128 -58 C-112 -48 -108 -34 -106 -18 C-84 -16 -70 -4 -58 6 C-30 10 10 10 34 -6 Z', c, FILO, 7)+P('M-102 -98 C-70 -78 -34 -44 -14 -8 M-104 -46 C-80 -38 -58 -22 -42 -4', s=BANDA, w=9)+d
        trasera = P('M10 0 C-30 -8 -84 -4 -122 26 C-110 34 -108 44 -110 56 C-70 60 -20 44 14 14 Z', OCRE, K, 7)+P('M-86 28 C-56 14 -28 10 -4 10 M-82 46 C-54 38 -28 28 -8 18', s=K, w=8)
        polvo = lambda x, y, r, fase: Pieza(C(x, y, r, r, OCRE if r > 6 else SOMBRA, K, 4), eje=(x, y), x=lambda f: -90*((f+fase) % 1), y=lambda f: 16*((f+fase) % 1), ve=lambda f: math.sin(math.pi*((f+fase) % 1)))
        pierna = lambda y: capas(f'M-52 {y} L-92 {y+12} L-138 {y+10}', [(FILO, 25), (CAPUCHA, 16)])
        cabeza = Pieza(G('translate(74 -10) rotate(8) scale(.56) translate(-180 -120)', P('M156 62 C120 60 70 40 40 2 C24 34 70 78 150 82 Z', HUESO, K, 8), P('M150 70 C112 66 76 48 50 22', s=SOMBRA, w=8), P('M180 38 C222 44 264 74 262 120 C260 152 222 176 180 176 C138 176 100 152 98 120 C96 74 138 44 180 38 Z', CAPUCHA, FILO, 11),
            P('M196 88 C212 70 246 74 252 108 C254 142 224 164 194 164 C162 164 136 142 140 108 C144 74 180 70 196 88 Z', HUECO, BANDA, 7), G('translate(17 0)', self.ojos('furia', (4, 2)))))
        cuello = Pieza(G('translate(46 0) rotate(100) scale(.42 .5) translate(-180 -152)', self.cuello()))
        cuerpo = [polvo(60, 150, 7, 0), polvo(34, 118, 5, .35), polvo(80, 176, 5, .6), polvo(48, 90, 7, .8)]
        vuelo = grupo(Pieza(G('translate(22 -4) scale(.86)', ala(CAPUCHA, '')), eje=(56, -10), giro=lambda f: 5*onda(f, 1, .1)+10, sy=lambda f: .92+.14*onda(f, 1, .05)),
            Pieza(pierna(8), eje=(-52, 8), giro=lambda f: 5*onda(f, 1, .3)), Pieza(trasera, eje=(10, 6), giro=lambda f: 5*onda(f, 1, .8), sy=lambda f: 1+.12*onda(f, 1, .8)), Pieza(pierna(18), eje=(-52, 18), giro=lambda f: 5*onda(f, 1, .55)),
            Pieza(P('M58 -14 C20 -32 -42 -18 -66 10 C-46 36 24 34 58 16 Z', CAPA, FILO, 7)), Pieza(ala(CAPA, C(-58, -54, 12, 14, HUESO, K, 5)+C(-58, -54, 4, 6, K)), eje=(30, -4), giro=lambda f: 6*onda(f), sy=lambda f: .9+.16*onda(f)), cuello, cabeza,
            eje=(0, 0), x=206, y=lambda f: 122+7*onda(f, 1, .5), giro=lambda f: 2.5*onda(f, 1, .25))
        return cuerpo+[vuelo]
    def fluido(self): return super().fluido() | {'caminar': (self.planeo(), 960, 48, 0, 0)}
    def caminar(self): return [self.svg(foto(self.planeo(), i/8)) for i in range(8)]
    def transformar(self):              # se deshace en polillas, y ellas se juntan en el que planea
        nube = lambda l: ''.join(polilla(*m) for m in l); a = [(180+92*math.cos(k*2.4)*(k/16)**.5, 112+66*math.sin(k*2.4)*(k/16)**.5, .85+.1*(k % 4), k*47 % 70-35, (1, .5, .8)[k % 3]) for k in range(1, 18)]
        return [self.atropos(nube([(34, 126, 1, -30), (326, 118, 1, 26), (66, 62, .9, -12, .5), (296, 50, .9, 30)]), ojo='furia', y=20, ant=-6, izq=(), der=()), self.svg(nube(a), G('translate(0 -6)', self.ojos('furia'))), self.svg(foto(self.planeo(), 0), nube([(60, 60, .9, -30), (92, 178, .8, 20, .5), (300, 176, .8, 14)]))]
    def bailar(self):                   # un golpe por compás al de la bombilla, que vuelve en su muelle, encendido y riéndose
        guardia = ((60, 168), (100, 150), 14, 'puno')
        def el(**p): return G('translate(-22 45) scale(.78)', self.busto(ojo='furia', **p))
        def q(i):
            if i % 2: return self.svg(rival(304, 74, (-6, 6)[i//2 % 2]), el(izq=guardia, der=guardia, y=9, x=-8, ant=6))
            x, y, g, sx, sy, (hx, hy), l, b = [(322, 66, 26, .86, 1.04, (282, 80), 1, ((-10, 150), (-34, 96), -70, 'puno', dict(s=1.5))), (306, 8, -14, .94, 1.1, (286, 74), -1, ((150, 150), (378, 92), 20, 'puno', dict(s=1.5))),
                (324, 78, 34, .86, 1.04, (282, 94), -1, ((190, 160), (376, 112), 84, 'puno', dict(s=1.5))), (304, 134, 0, 1.2, .62, (302, 94), 1, ((0, 96), (-56, 82), 200, 'puno', dict(s=1.6)))][i//2]
            brazos = dict(izq=b, der=guardia) if l < 0 else dict(izq=guardia, der=b)
            return self.svg(rival(x, y, g, sx, sy, True), impacto(hx, hy, 46, i*20), el(x=8, giro=(6, -4, 7, 5)[i//2], y=(0, -8, 0, 4)[i//2], ant=18, **brazos))
        return [q(i) for i in range(8)]

def apaga(d):
    """El mismo dibujo sin luz: una masa oscura con el filo justo para que se vea en la barra oscura."""
    return gatolib.re.sub(r'(fill|stroke)="(#[0-9A-Fa-f]{6})"', lambda m: f'{m[1]}="{"#5C5064" if m[2] == FILO else HUECO if m[2] in (K, HUECO, BRASA, NUCLEO, TENUE, BANDA) else "#1B1522"}"', d)

if __name__ == '__main__': Atropos.principal()
