"""Dibuja los estados del mago: python3 libreto/mago.py shell/assets/cat/keyboard/mago [estado…]

Tampoco es un gato, y no hay original: se dibuja todo, también idle/1 y teclear.
Idea: dentro de la capucha solo hay oscuridad, y de ahí saca las cosas. No tiene cara (lo
pidió el usuario): los gestos los hacen la abertura, que se mueve y se abre, la punta y los guantes.
"""
import math
from gatolib import salto, vuelta, alza, capas_patas, BAJO, C, G, Gato, P, SUELO, aplasta, capas, corazon, dentro, espejo, estrella, mano, manaza, nota

K, TELA, SOMBRA, LUZ, NEGRO = '#170A29', '#7E3FCB', '#5A2A9E', '#A56BEE', '#050308'
GUANTE, PLIEGUE, ORO, MAGIA, ROSA, ROJO, AZUL = '#F6F0FF', '#B9A6DA', '#FFCB3D', '#7FF0FF', '#FF7AD9', '#D8345F', '#7C8CFF'

# ---- piezas
def abierta():                              # guante, con la muñeca en 0,0 y los dedos hacia arriba
    dedos = ['M-11 -20 L-17 -40', 'M-4 -22 L-6 -47', 'M5 -22 L6 -47', 'M12 -19 L17 -40', 'M8 -8 L28 -22']; palma = 'M-2 -8 L2 -16'
    return capas(dedos, [(K, 18)])+P(palma, s=K, w=38)+capas(dedos, [(GUANTE, 11)])+P(palma, s=GUANTE, w=31)+P('M-5 -26 V-36 M6 -26 V-36', s=PLIEGUE, w=3)
def puno(): return P('M-17 -2 C-22 -26 -14 -34 0 -34 C15 -34 22 -25 18 -2 C10 8 -10 8 -17 -2 Z', GUANTE, K, 6)+P('M-7 -31 V-18 M3 -32 V-18 M12 -29 V-18', s=PLIEGUE, w=3)
def varita(): return capas('M0 -8 V-66', [(K, 16), ('#E9B98A', 8)])+estrella(0, -74, 21, MAGIA, K, 6)+puno()      # un dedo levantado, en pequeño, parecía otra cosa
def posada(): return G('translate(-13 15)', P('M-24 -20 C-28 -4 -16 8 0 8 C16 8 28 -4 25 -20 Z', GUANTE, K, 6)+P('M-11 5 V-5 M1 6 V-4 M12 5 V-5', s=PLIEGUE, w=3.5))
MANOS = {'abierta': abierta, 'puno': puno, 'varita': varita, 'posada': posada, 'nada': lambda: ''}
def brazo(lado, m, giro=0, t='abierta', hombro=(118, 176), ancho=23):
    """Manga que se abre hacia el puño dorado. Coordenadas del lado izquierdo; el derecho es su espejo."""
    dx, dy = m[0]-hombro[0], m[1]-hombro[1]; n = math.hypot(dx, dy) or 1; ux, uy = dx/n, dy/n; nx, ny = -uy, ux
    if ny < 0: nx, ny = -nx, -ny            # n mira hacia abajo: por ahí cuelga la manga
    p = lambda o, k, a=0: f'{o[0]+nx*k+ux*a:.1f} {o[1]+ny*k+uy*a:.1f}'; med = ((m[0]+hombro[0])/2, (m[1]+hombro[1])/2)
    tela = P(f'M{p(hombro, -17)} Q{p(med, -17)} {p(m, -ancho+3)} L{p(m, ancho+6, -5)} Q{p(med, 24)} {p(hombro, 17)} Z', TELA, K, 7)+P(f'M{p(med, 10)} L{p(m, 12, -10)}', s=SOMBRA, w=5)
    s = G(f'translate({m[0]} {m[1]}) rotate({giro})', MANOS[t]())+tela+capas(f'M{p(m, -ancho+3)} L{p(m, ancho+6, -5)}', [(K, 16), (ORO, 8)])
    return espejo(s) if lado > 0 else G('', s)
def bola(x, y, r): return f'M{x-r:.1f} {y:.1f} a{r:.1f} {r:.1f} 0 1 0 {2*r:.1f} 0 a{r:.1f} {r:.1f} 0 1 0 {-2*r:.1f} 0 Z'
def humo(l, c=LUZ, claro='#D9BEFF'):
    """Nube de una sola mancha: [(x, y, radio)…]"""
    return capas([bola(*q) for q in l], [(K, 13)], c)+''.join(P(bola(x-r*.18, y-r*.22, r*.6), claro) for x, y, r in l)
def chispas(*l): return ''.join(estrella(x, y, r, c, K, 5) for x, y, r, c in l)
def conejo(x, y, s=1, giro=0, cuerpo=True, ojos='abierto'):
    o = C(-13, 0, 5, 7, K)+C(13, 0, 5, 7, K)+C(-14.5, -3, 1.8, 2, '#FFFFFF')+C(11.5, -3, 1.8, 2, '#FFFFFF') if ojos == 'abierto' else P('M-20 2 C-16 -6 -10 -6 -6 2 M6 2 C10 -6 16 -6 20 2', s=K, w=5)
    orejas = ''.join(P(f'M{a} -18 C{a-20} -52 {a-10} -78 {a+b} -76 C{a+14} -74 {a+16} -46 {a+10} -18 Z', '#FFFFFF', K, 6)+P(f'M{a+1} -28 C{a-6} -48 {a-2} -64 {a+b*.8:g} -64 C{a+7} -58 {a+7} -42 {a+4} -28 Z', '#FFA6C4') for a, b in ((-17, -3), (9, 5)))
    c = P('M-24 22 C-34 58 -26 78 0 78 C26 78 34 58 24 22 Z', '#FFFFFF', K, 6)+C(-13, 76, 13, 8, '#FFFFFF', K, 5)+C(13, 76, 13, 8, '#FFFFFF', K, 5)+C(-9, 42, 7, 9, '#FFFFFF', K, 4)+C(9, 42, 7, 9, '#FFFFFF', K, 4) if cuerpo else ''
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', c, orejas, C(0, 4, 32, 27, '#FFFFFF', K, 6), o, C(0, 9, 5, 3.5, ROSA), P('M-7 15 C-4 19 0 18 0 14 C0 18 4 19 7 15', s=K, w=3.5), C(-22, 11, 6, 4, '#FFC9DC'), C(22, 11, 6, 4, '#FFC9DC'))
def paloma(x, y, ala=1, s=1, giro=0):
    """La mano del que acaricia, ya paloma: en el cuello le queda el puño azul de la manga."""
    a = P('M-6 -2 C-20 -34 -48 -50 -66 -46 C-62 -20 -38 4 -8 12 Z', '#FFFFFF', K, 6)+P('M-20 -10 L-44 -32', s='#C9D4F2', w=4) if ala > 0 else P('M0 -6 C-24 2 -40 24 -40 40 C-18 40 4 28 12 8 Z', '#EEF2FF', K, 6)
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', P('M-28 8 L-62 4 L-56 16 L-64 26 L-26 22 Z', '#FFFFFF', K, 6), P('M-30 14 C-26 34 16 38 30 10 C36 -2 36 -14 34 -24 C28 -40 6 -38 6 -20 C4 -6 -20 -8 -30 14 Z', '#FFFFFF', K, 6), P('M7 -14 C16 -8 26 -8 35 -14', s=AZUL, w=9), P('M34 -28 L50 -22 L34 -18 Z', '#FF9A3D', K, 4), C(22, -27, 3.5, 4, K), a)
def alfombra(t, x0=34, x1=326, y=166, alto=9):
    """Una onda que la recorre hacia atrás; ``t`` de 0 a 1 es una vuelta."""
    n = 14; f = lambda x: y+alto*math.sin(math.tau*((x-x0)/210+t)); p = [(x0+(x1-x0)*i/n, f(x0+(x1-x0)*i/n)) for i in range(n+1)]; d = 'M'+' L'.join(f'{a:.1f} {b:.1f}' for a, b in p)
    fleco = ''.join(f'M{a:.0f} {b+k:.0f} l{s*13} {4+k*.4:.0f} ' for (a, b), s in ((p[0], -1), (p[-1], 1)) for k in (-8, 0, 8)).strip()
    return capas(fleco, [(K, 13), (ORO, 6)])+capas(d, [(K, 36), (ORO, 27), (ROJO, 15)])+''.join(P(f'M{a-8:.0f} {b:.0f} L{a:.0f} {b-6:.0f} L{a+8:.0f} {b:.0f} L{a:.0f} {b+6:.0f} Z', ORO) for a, b in p[1:-1:2]), f
def rayas(*l, c=ORO): return capas([f'M{a} {b} L{x} {y}' for a, b, x, y in l], [(K, 15), (c, 8)])
def luna(x, y, s=1, c=ORO): return G(f'translate({x} {y}) scale({s})', P('M5 -14 A14 14 0 1 0 12 8 A11 11 0 0 1 5 -14 Z', c))

class Mago(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, ORO, MAGIA
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.mago()

    def capucha(self, mira=(0, 0), ab=(1, 1), punta=(238, 2), lado=1, hueco=''):
        """``mira`` corre la abertura, ``ab`` la abre o la cierra y ``punta`` es dónde acaba el pico.
        ``lado=-1``: el pico cae a la izquierda. ``hueco``: lo que asoma de la oscuridad."""
        x, y = punta; tela = P(f'M90 168 C72 122 86 64 130 38 C156 22 {x-40} {y-8} {x} {y} C{x-6} {y+16} 238 40 252 62 C280 100 287 140 270 168 C240 199 120 199 90 168 Z', TELA, K, 8)
        tela += P(f'M108 152 C98 118 106 82 132 58', s=LUZ, w=7)+P(f'M{x-14} {y+7} C{x-34} {y+10} 196 30 184 40 M262 156 C270 128 262 98 250 82', s=SOMBRA, w=6)
        if lado < 0: tela = espejo(tela)
        d = 'M180 50 C222 50 243 92 238 132 C234 162 210 176 180 176 C150 176 126 162 122 132 C117 92 138 50 180 50 Z'; w = 1/max(.5, min(ab))
        borde = P(d, NEGRO, K, 22*w**.5)+P(d, NEGRO, ORO, 9*w**.5)+P(d, NEGRO)
        return G('translate(180 196) scale(.95) translate(-180 -196)', tela, G(f'translate({180+mira[0]} {116+mira[1]}) scale({ab[0]} {ab[1]}) translate(-180 -116)', borde), hueco)
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False): return self.capucha(mira)
    def cuerpo(self, broche=True):
        return P('M80 210 C84 180 108 156 138 152 H222 C252 156 276 180 280 210 Z', TELA, K, 7)+P('M122 210 C124 200 128 192 134 186 M238 210 C236 200 232 192 226 186', s=SOMBRA, w=6)+(P('M150 190 L180 209 L210 190', s=ORO, w=7)+C(180, 196, 11, 10, MAGIA, K, 6) if broche else '')
    def apoyada(self, lado, alza=0): return brazo(lado, (64, 178-alza), 0, 'posada')
    def palma(self, lado, alza, giro): return G(f'rotate({giro} {180+lado*120} 214)', brazo(lado, (46, 214-alza), 0))
    def mago(self, x=0, y=0, giro=0, izq=None, der=None, medio='', broche=True, **p):
        """El mago sentado. ``izq``/``der``: None = apoyada, () = sin brazo, o (muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return G(f'translate({x*.5:g} {max(0, y)})' if x or y > 0 else '', self.cuerpo(broche))+G(f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else '', self.capucha(**p))+medio+b(-1, izq)+b(1, der)
    def q(self, *encima, atras='', top=55, **p): return self.svg(atras, self.mago(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # mete la mano en la capucha, saca un conejo y se le vuelve a meter
        patas = C(156, 172, 12, 9, '#FFFFFF', K, 5)+C(204, 172, 12, 9, '#FFFFFF', K, 5)
        cola = C(180, 128, 38, 34, '#FFFFFF', K, 6)+C(180, 112, 15, 14, '#FFE3EE', K, 5)+C(154, 160, 13, 18, '#FFFFFF', K, 5)+C(206, 160, 13, 18, '#FFFFFF', K, 5)+C(154, 164, 6, 9, '#FFA6C4')+C(206, 164, 6, 9, '#FFA6C4')
        return {1: self.q(top=0), 2: self.q(mira=(-9, 3), giro=-4, punta=(230, 6)), 3: self.q(giro=7, mira=(-3, 4), punta=(252, 24), izq=((156, 128), 60, 'nada')),
            4: self.q(chispas((58, 40, 16, ORO), (304, 26, 13, MAGIA)), ab=(1.08, 1.08), punta=(248, -8), hueco=conejo(180, 122, 1.25, 0, False)+patas),
            5: self.q(conejo(50, 28, .95, -6), brazo(-1, (52, 130), -4), giro=5, mira=(-8, -4), punta=(250, 22), izq=()),
            6: self.q(rayas((106, 72, 90, 58), (254, 72, 270, 58)), ab=(1.08, 1.08), giro=-3, punta=(228, 2), hueco=cola), 7: self.q(y=4, ab=(1, .84), mira=(0, 10), punta=(250, 34))}
    def teclear(self):                  # a golpe de chispa; lo que baja de 207 queda bajo el borde de la barra
        def q(l, c, **p):
            alto = ((48, 98), -6, 'abierta'); bajo = ((56, 206), 180, 'abierta'); luz = chispas((24, 30, 17, c), (76, 22, 11, '#FFFFFF')); golpe = chispas((20, 240, 16, c), (56, 268, 14, '#FFFFFF'), (94, 240, 16, c))
            m = (espejo(luz)+golpe) if l < 0 else (luz+espejo(golpe))
            return self.svg(self.mago(giro=l*4, izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, **p), m, top=0).replace(f'height="{SUELO}"', 'height="299"').replace(f'0 0 360 {SUELO}', '0 0 360 299')
        return [q(-1, MAGIA, mira=(-8, 6), punta=(232, 14)), q(1, ROSA, mira=(8, 6), punta=(250, 18))]
    def hablando(self):                 # sin cara: la voz son luces en lo oscuro, y la capucha se abre como una boca
        voz = lambda *h: ''.join(estrella(180+(i-(len(h)-1)/2)*28, 120-(i % 2)*10, r, (MAGIA, '#FFFFFF', ROSA)[i % 3]) for i, r in enumerate(h))
        q = lambda ab, *h, **p: self.mago(izq=(), der=(), ab=ab, hueco=voz(*h), **p)
        return self.dichos(q((1, 1)), q((.92, 1.04), 22), q((1.07, .92), 17, 27, 17), q((.98, 1), 17, 17), q((1.04, 1.04), 25, 17, 25), q((1.14, 1.1), 20, 28, 34, 26, punta=(252, -18)))
    def patas(self):                    # brazos con hombro; la mano en alto lleva sus chispas
        luz = chispas((24, 30, 17, MAGIA), (76, 22, 11, '#FFFFFF')); brazo_ = alza(brazo, ((64, 178), 0, 'posada'), ((48, 98), -6, 'abierta'), self.apoyada)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), self.mago(izq=(), der=(), mira=(0, 6), punta=(240, 12)), self.mago(izq=(), der=(), mira=(0, -2), ab=(1.08, 1.08), punta=(250, -12)),
            lambda l, u: brazo_(l, u)+('' if u < .7 else espejo(luz) if l > 0 else luz))
    def saludar(self):                  # ocho cuadros: una nube de humo, dentro estaba él, y saluda dejando estrellas
        lados = humo([(56, 172, 32), (34, 182, 23), (84, 188, 24)])+humo([(304, 172, 32), (326, 182, 23), (276, 188, 24)])
        grande = [(180, 60, 74), (106, 96, 58), (254, 96, 58), (74, 156, 50), (286, 156, 50), (180, 140, 80), (132, 26, 40), (232, 22, 42)]
        def h(g, x, l, **p): return self.q(chispas(*l), izq=((x, 92), g, 'abierta'), **p)
        A, B = [(20, 8, 17, ORO), (74, 0, 11, MAGIA)], [(92, -8, 17, ORO), (40, -14, 11, ROSA)]
        return [self.svg(humo([(180, 178, 30), (146, 190, 22), (216, 190, 22)]), chispas((180, 116, 24, ORO), (128, 134, 12, MAGIA), (236, 130, 13, ROSA))), self.svg(humo(grande), chispas((60, 24, 20, ORO), (312, 40, 17, MAGIA), (180, -28, 14, ROSA))),
            self.svg(humo(grande[:3], TELA), G('translate(0 26)', self.capucha(ab=(.9, .9), punta=(244, -4))), humo([(70, 164, 48), (290, 164, 48), (130, 184, 42), (230, 184, 42), (180, 190, 38)])), self.q(lados, y=8, ab=(1.06, 1.08), punta=(248, -2), izq=(), der=()),
            h(-16, 40, A, giro=-4, mira=(-4, 0), punta=(230, 8)), h(14, 58, B, giro=4, mira=(4, 0), punta=(252, 20)), h(-16, 40, A, giro=-4, mira=(-4, 0), punta=(230, 8)), h(14, 58, B, giro=4, mira=(4, 0), punta=(252, 20))]
    def monton(self, alto=1, punta=(300, 96), *c):  # la túnica en el suelo, sin nadie dentro
        x, y = punta; t = P(f'M26 209 C28 178 60 162 98 164 C116 130 164 116 206 126 C238 128 262 112 {x} {y} C{x+4} {y+26} 282 140 290 162 C322 164 338 184 340 209 Z', TELA, K, 8)
        t += P('M60 196 C74 184 90 182 108 186 M270 182 C290 178 306 184 316 196 M224 140 C240 140 258 134 272 124', s=SOMBRA, w=6)+P('M120 150 C138 136 158 132 176 132', s=LUZ, w=7)+C(182, 170, 52, 22, NEGRO, K, 20)+C(182, 170, 52, 22, NEGRO, ORO, 8)
        return aplasta(1, alto, t)
    def despedir(self):                 # se desvanece: primero las manos, luego él, y la túnica cae vacía… o casi
        ad = lambda x, g, c, **p: self.q(chispas(*c), der=((x, 92), g, 'abierta'), **p)
        sube = lambda k: chispas(*[(x, y-k*n, r, c) for x, y, r, c, n in ((70, 70, 15, MAGIA, 1), (290, 60, 17, ORO, 1.2), (128, 20, 12, ROSA, .8), (232, 12, 13, MAGIA, .9), (180, 44, 19, ORO, 1))])
        return [ad(40, -16, [(340, 8, 17, ORO)], giro=4, mira=(5, 0), punta=(250, 18)), ad(58, 14, [(268, -8, 17, ORO), (316, -16, 11, ROSA)], giro=-4, mira=(-4, 0), punta=(230, 8)),
            self.q(chispas((34, 40, 20, MAGIA), (66, 14, 12, ORO), (24, 74, 11, ROSA), (326, 40, 20, MAGIA), (294, 14, 12, ORO), (336, 74, 11, ROSA)), y=-4, ab=(1.05, 1.08), punta=(248, -8), izq=((50, 104), 0, 'nada'), der=((50, 104), 0, 'nada')),
            self.svg(sube(0), aplasta(1.06, .7, self.mago(izq=((52, 186), 0, 'nada'), der=((52, 186), 0, 'nada'), punta=(262, 48), ab=(1, .9)))), self.svg(sube(34), self.monton(1.12, (304, 78))), self.svg(sube(66), self.monton(.94)),
            self.svg(self.monton(.94), conejo(182, 132, 1.12, 0, False), C(154, 180, 12, 9, '#FFFFFF', K, 5), C(210, 180, 12, 9, '#FFFFFF', K, 5))]
    def pensar(self):                   # bucle: el libro pasa hojas solo y las runas le dan vueltas
        runas = (('M-10 16 V-16 L11 -4 L-10 6', ORO, 1.25), ('M0 17 V-17 M0 -4 L13 -16 M0 -4 L-13 -16', MAGIA, 1), ('M-11 -15 L11 15 M11 -15 L-11 15 M-11 -15 H11', ROSA, 1))
        def q(i):
            det = del_ = ''
            for j, (d, c, e) in enumerate(runas):   # tres, para que no parezca que giran al revés
                a = math.tau*(i/8+j/3); s = math.sin(a); r = G(f'translate({180+146*math.cos(a):.0f} {10+32*s:.0f}) scale({e*(1+.22*s):.2f})', capas(d, [(K, 17), (c, 8)]))
                if s < 0: det += r
                else: del_ += r
            u = (i % 4)/4+.12; a = math.pi*u; X, Y = 78*math.cos(a), 62*math.sin(a)     # la hoja que pasa
            libro = P('M88 160 L180 174 L272 160 L280 204 L180 214 L80 204 Z', ROJO, K, 7)+P('M94 152 C124 142 160 146 180 162 C200 146 236 142 266 152 L272 194 C238 186 202 190 180 204 C158 190 122 186 88 194 Z', '#FFF8E6', K, 6)+P('M180 162 V202', s=K, w=5)
            libro += P('M108 162 C128 157 148 160 164 168 M106 176 C128 171 148 174 164 182 M252 162 C232 157 212 160 196 168 M254 176 C232 171 212 174 196 182', s='#B79BD8', w=5)
            libro += P(f'M180 162 Q{180+X*.35:.0f} {162-Y*1.05:.0f} {180+X:.0f} {156-Y:.0f} L{180+X*1.03:.0f} {194-Y:.0f} Q{180+X*.35:.0f} {204-Y*.95:.0f} 180 202 Z', '#FFFFFF', K, 6)
            f = 6*math.sin(math.tau*i/8); lee = (-9, -3, 3, 9)[int(i) % 4]; m = lambda s, y: brazo(s, (52, y), 24, 'abierta', (112, 150))
            cab = G(f'translate(180 {76+f*.4:.1f}) rotate({lee*.4:.1f}) scale(.82) translate(-180 -116)', self.capucha(mira=(lee, 9), ab=(1, .94), punta=(240+lee, 16-f)))
            return self.svg(det, P('M92 210 C90 150 110 118 142 112 H218 C250 118 270 150 268 210 Z', TELA, K, 7), cab, m(-1, 146+f), m(1, 146-f), G(f'translate(0 {f*.6-6:.1f})', libro), del_)
        return vuelta(q)
    def caricia(self):                  # seis cuadros: convierte en paloma la mano que lo acaricia
        def m(x, y, g=0, s=1.15): return G(f'translate({x} {y}) scale({s})', mano(0, 0, borde=K, manga=AZUL, giro=g))
        apunta = lambda x, y, g: ((x, y), g, 'varita')
        c = corazon(140, -28, 1.1, borde=K)+corazon(324, 26, 1.6, borde=K)+corazon(300, -26, .9, borde=K)
        return [self.q(m(176, 26), y=6, ab=(1, .9), punta=(256, 30)), self.q(m(182, 16), chispas((112, -14, 14, ORO), (30, 0, 11, ROSA)), mira=(-3, -8), giro=-3, punta=(256, 26), izq=apunta(54, 104, 24)),
            self.q(humo([(182, -4, 36), (142, 8, 27), (224, 8, 28), (160, -30, 22), (206, -30, 22)], ROSA, '#FFD3F1'), rayas((104, -8, 86, -18), (262, -8, 280, -18)), ab=(1.05, 1.08), y=6, punta=(256, 28), izq=apunta(54, 104, 24)),
            self.q(paloma(184, -8, 1, 1.05), chispas((96, -26, 14, ORO), (278, -24, 13, MAGIA)), mira=(0, -9), punta=(254, 24)), self.q(paloma(184, 8, -1, 1.05), y=5, mira=(0, -7), ab=(1, .95), punta=(256, 28)),
            self.q(paloma(76, 40, 1, .95), brazo(-1, (66, 112), 0, 'puno'), c, giro=5, mira=(-8, -3), punta=(252, 20), izq=())]
    def caminar(self):                  # sentado en una alfombra que ondea hacia atrás
        def q(i):
            t = i/8; y = 5*math.sin(math.tau*t); al, f = alfombra(t); suelo = f(180)
            viento = capas([f'M{x:.0f} {b} h{l}' for b, l, o in ((-20, 46, 0), (44, 34, 210), (112, 40, 90)) for x in [(o-420*t) % 420-50] if 4 < x < 356-l], [(K, 14), ('#D9BEFF', 6)])
            estela = chispas(*[(66-62*u, 128-34*k-20*math.sin(math.pi*u), 13*(1-u*.6), c) for k, c in ((0, ORO), (1, MAGIA)) for u in [(t*2+k/2) % 1] if u < .8])
            m = self.mago(mira=(15, 1), lado=-1, punta=(244+6*math.sin(math.tau*t), 26+9*math.cos(math.tau*t)), giro=3, izq=((62, 182), 0, 'posada'), der=((50, 140+6*math.sin(math.tau*t+1)), -34, 'varita'))
            return self.svg(C(180, 201, 104-y*2, 5, '#5B4A78'), viento, estela, al, G(f'translate(184 {suelo-10:.1f}) rotate({3*math.cos(math.tau*t):.1f}) scale(.72) translate(-180 -208)', m))
        return vuelta(q)
    def transformar(self):              # se envuelve en la túnica, gira como una peonza y ya está en la alfombra
        giro = P('M206 -46 C186 -18 122 -2 94 34 C80 62 108 98 130 126 C146 148 158 182 176 207 C200 184 214 152 232 126 C256 98 284 62 266 34 C246 2 222 -14 206 -46 Z', TELA, K, 8)+P('M118 26 C150 44 214 42 244 14 M106 78 C150 104 226 94 262 58 M140 134 C164 148 204 140 224 118', s=SOMBRA, w=8)
        giro += capas(['M74 32 C120 74 226 66 288 14', 'M98 98 C146 128 226 112 270 72', 'M134 158 C160 172 204 162 236 128'], [(K, 21), (ORO, 10)])
        al, f = alfombra(.1, 70, 262, 172); rollo = G('translate(268 168)', C(0, 0, 25, 25, ROJO, K, 20), C(0, 0, 25, 25, ROJO, ORO, 8), P('M12 2 A12 12 0 1 1 0 -10 A7 7 0 0 1 6 2', s=K, w=5))
        return [self.q(y=8, ab=(.62, .9), punta=(226, 30), izq=((196, 176), 60, 'nada'), der=((190, 192), 60, 'nada'), broche=False), self.svg(capas(['M52 58 C20 88 22 128 56 152', 'M306 50 C342 82 340 128 302 156'], [(K, 17), ('#D9BEFF', 9)]), giro, chispas((44, 16, 17, ORO), (318, 12, 15, MAGIA), (322, 184, 12, ROSA), (36, 186, 12, MAGIA))),
            self.svg(al, rollo, G('translate(170 164) scale(.66 .8) translate(-180 -208)', self.mago(mira=(12, -3), ab=(1.05, 1.08), lado=-1, punta=(246, -8), izq=((48, 104), -10, 'abierta'), der=((48, 104), -10, 'abierta'))), chispas((40, 60, 14, ORO), (308, 60, 15, MAGIA)))]
    def bailar(self):                   # dirige con la varita: la trompeta y el tambor tocan solos
        def trompeta(x, y, g, suena): return G(f'translate({x} {y}) rotate({g})', capas('M34 0 H-26', [(K, 19), (ORO, 10)]), P('M10 4 C10 24 -18 24 -18 4', s=K, w=15), P('M10 4 C10 24 -18 24 -18 4', s=ORO, w=7), P('M-22 -7 C-34 -9 -40 -16 -46 -24 V24 C-40 16 -34 9 -22 7 Z', ORO, K, 6), rayas((-60, 0, -74, 0), (-58, -20, -70, -30), c=ROSA) if suena else '')
        def tambor(x, y, golpe):
            b = lambda s: capas(f'M{s*46} {-46 if not golpe else -34} L{s*12} {-34 if not golpe else -14}', [(K, 14), ('#E9B98A', 7)])+C(s*12, -34 if not golpe else -14, 7, 7, '#FFFFFF', K, 5)
            return G(f'translate({x} {y})', P('M-34 -8 V26 C-20 38 20 38 34 26 V-8 Z', ROJO, K, 6), P('M-30 2 L-14 30 L2 6 L16 30 L31 2', s=ORO, w=5), C(0, -8, 34, 11, '#FFF8E6', K, 6), b(-1), b(1))
        s_ = lambda i: i in (0, 4)
        def q(i):
            golpe = i % 2 == 0; tr = i in (2, 6); ta = i in (0, 4, 6); s = 1 if i in (0, 4) else -1 if i == 2 else 0
            bate = ((40, 100), 8 if s_(i) else -8, 'varita') if golpe else ((38, 142), -36, 'varita')
            n = nota(152, -2, ROSA, K) if tr and not ta else nota(192, -2, MAGIA, K) if ta and not tr else nota(140, 0, ROSA, K)+nota(202, 0, MAGIA, K) if golpe else ''
            return self.svg(trompeta(82, (6 if tr else 4), 14 if tr else -6, tr), tambor(290, 2+(4 if ta else 0), ta), G('translate(180 208) scale(.84) translate(-180 -208)', self.mago(y=0 if golpe else 8, giro=5*s, mira=(8*s, -4 if golpe else 6), ab=(1, 1.04 if golpe else .88), punta=(240+14*s, 14 if golpe else 36), izq=((44, 92), -8, 'abierta') if golpe else ((44, 140), -40, 'abierta'), der=bate)), n if golpe else '')
        return [q(i) for i in range(8)]

def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): la manga, larguísima y con estrellas."""
    astros = ''.join(estrella(-8 if k % 2 else 8, 96+k*92, 15, ORO, None) if k % 3 else luna(0, 96+k*92, 1.2) for k in range(9))
    manga = P('M-42 8 L-31 120 V880 H31 V120 L42 8 Z', TELA, K, 9)+P('M-26 40 L-18 124 V880', s=LUZ, w=5)+P('M28 40 L20 124 V880', s=SOMBRA, w=6)
    return G(f'translate({x} {y})', manaza(GUANTE, PLIEGUE, K), manga, capas('M-42 8 C-16 18 16 18 42 8', [(K, 21), (ORO, 11)]), astros)

if __name__ == '__main__': Mago.principal()
