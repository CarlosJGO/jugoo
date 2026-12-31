"""Dibuja los estados de Íride: python3 libreto/iride.py shell/assets/cat/keyboard/iride [estado…]

Una siamesa de antifaz ciruela y ojos enormes. Sin original: se dibuja todo, también idle/1 y teclear.
Idea: sus ojos son el diafragma de una cámara. Seis láminas que giran y una pupila hexagonal que se abre
y se cierra; de ahí salen el obturador, el fogonazo y la foto que deja al irse.
"""
import math
from gatolib import capas_patas, aplasta, dentro, vuelta, salto, BAJO, C, G, Gato, P, capas, corazon, espejo, estrella, mano, nota

K, CREMA, SOMBRA, LUZ = '#21102B', '#F7E6CF', '#DDBF9F', '#FFF7EA'
CIRUELA, CIRUELA2, ROSA = '#6B3F7A', '#8E5CA0', '#FF9DB0'
IRIS, LAMINA, BRILLO, BLANCO, ORO = '#22DCC6', '#0B8E93', '#D8FF6B', '#E9FFF8', '#FFD45C'

def hexagono(r, giro=0, x=0, y=0): return 'M'+' L'.join(f'{x+r*math.cos(math.radians(60*k+giro)):.1f} {y+r*math.sin(math.radians(60*k+giro)):.1f}' for k in range(6))+' Z'
def laminas(r, R):
    """Las juntas del diafragma: cada lado del hexágono de radio ``r``, alargado hasta el borde ``R``."""
    t = -r/2+math.sqrt(R*R-.75*r*r); d = ''
    for k in range(6):
        a = math.radians(60*k); b = a+math.radians(120); x, y = r*math.cos(a), r*math.sin(a); d += f'M{x:.1f} {y:.1f} L{x-t*math.cos(b+math.pi):.1f} {y-t*math.sin(b+math.pi):.1f} '
    return d.strip()
def bokeh(x, y, r, c, giro=0): return P(hexagono(r, giro, x, y), c, K, 6)
def rayas(*l, c=ORO): return capas([' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l)], [(K, 15), (c, 8)])

# ---- los ojos: coordenadas del derecho, con el centro en 0,0; el izquierdo es su espejo
ARRIBA, ABAJO = (-45, 9, -32, -40, 20, -46, 46, -13), 'C40 28 -22 42 -45 9 Z'
FORMA = 'M{} {} C{} {} {} {} {} {} '.format(*ARRIBA)+ABAJO
# nombre: (cuánto se abre la pupila, cuánto baja el párpado)
OJOS = {'calma': (.42, .36), 'abierto': (.55, .1), 'grande': (1, 0), 'foco': (.02, .06), 'corazon': (1, 0)}
def ojo(lado, t='calma', mira=(0, 0), gir=0, ap=None, baja=None, color=IRIS):
    if t in ('feliz', 'cerrado'):
        d = 'M-38 12 C-24 -20 20 -24 38 4' if t == 'feliz' else 'M-40 4 C-22 24 20 22 40 -4'
        r = P(d, s=K, w=18)+P(d, s=BLANCO, w=7)+P('M38 4 L52 -6' if t == 'feliz' else 'M40 -4 L54 -8 M30 8 L42 14', s=K, w=7)
    else:
        a, b = OJOS[t]; a = a if ap is None else ap; b = b if baja is None else baja; m = (mira[0]*lado, mira[1])
        pupila = P('M0 21 C-34 -2 -20 -26 0 -11 C20 -26 34 -2 0 21 Z', K) if t == 'corazon' else G(f'rotate({gir*lado:g}) scale({(5+15*a)/20:.3f})', P(hexagono(20), K))
        iris = G(f'translate({m[0]:g} {m[1]-3:g})', C(0, 0, 29, 29, color, K, 5), G(f'rotate({gir*lado:g})', P(hexagono(12), BRILLO), P(laminas(12, 27), s=LAMINA, w=4.5)), pupila, C(-10*lado, -11, 7, 7, '#FFFFFF'), C(10*lado, 9, 3.5, 3.5, '#FFFFFF'))
        x0, y0, x1, y1, x2, y2, x3, y3 = ARRIBA; h = 62*b
        tapa = P(FORMA+' M-54 10 C-42 -56 30 -62 58 -18 C52 42 -28 56 -54 10 Z', CIRUELA, x=' fill-rule="evenodd"')      # lo que el iris se sale del ojo; Qt no recorta
        parpado = P(f'M{x0} {y0} C{x1} {y1} {x2} {y2} {x3} {y3} C{x2} {y2+h:.0f} {x1} {y1+h:.0f} {x0} {y0} Z', CIRUELA2) if b else ''
        raya = P(f'M{x0} {y0} C{x1} {y1+h:.0f} {x2} {y2+h:.0f} {x3} {y3}', s=K, w=10)
        r = P(FORMA, BLANCO)+iris+tapa+P(FORMA, s=K, w=6)+parpado+raya+P(f'M{x3} {y3} L60 -28 M41 -2 L58 -8', s=K, w=7)
    r = G(f'translate(54 0)', r)
    return G('translate(180 116)', r if lado > 0 else G('scale(-1 1)', r))
def ojos(t, mira=(0, 0)):
    """``t``: un nombre, un dict con lo que se quiera cambiar, o (izquierdo, derecho)."""
    return ''.join(G('', ojo(l, mira=mira, **(q if isinstance(q, dict) else {'t': q}))) for l, q in zip((-1, 1), t if isinstance(t, tuple) else (t, t)))
MEDIA = 'M180 74 C200 56 262 58 280 92 C288 124 268 160 236 162 C212 164 200 152 192 158 C188 164 184 166 180 166'
ANTIFAZ = MEDIA+' C176 166 172 164 168 158 C160 152 148 164 124 162 C92 160 72 124 80 92 C98 58 160 56 180 74 Z'

class Iride(Gato):
    cx, borde, color1, color2 = 180, K, IRIS, ORO
    alza = 92
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}

    # ---- piezas
    def cola(self, v): return G(f'rotate({v*5:g} 284 200)', capas('M270 198 C330 192 336 150 320 122 C310 102 318 84 332 86', [(K, 33), (CIRUELA, 22)]), P('M322 146 C324 134 318 122 314 112', s=CIRUELA2, w=6))
    def cuerpo(self): return G('', P('M92 212 C92 180 120 160 180 160 C240 160 268 180 268 212 Z', CREMA, K, 8), P('M150 200 L160 212 M180 198 V212 M210 200 L200 212', s=SOMBRA, w=6))
    def apoyada(self, lado, alza=0):
        d = P('M34 214 C28 178 42 164 64 164 C86 164 100 178 94 214 Z', CIRUELA, K, 8)+P('M53 206 V194 M74 206 V194', s=K, w=5)+P('M48 178 C54 173 62 172 70 174', s=CIRUELA2, w=6)
        return G(f'translate(0 {-alza})' if alza else '', d if lado < 0 else espejo(d))
    def palma(self, lado, alza, giro):
        x, y = 180+lado*117, 214-alza
        return G(f'rotate({giro} {x} 214)', P(f'M{x-21} 236 V{y+34} C{x-42} {y+16} {x-32} {y-20} {x} {y-20} C{x+32} {y-20} {x+42} {y+16} {x+21} {y+34} V236 Z', CIRUELA, K, 8), C(x, y+17, 13, 10, ROSA), *[C(x+a, y+b, 5.5, 6.5, ROSA) for a, b in ((-18, 2), (0, -6), (18, 2))])
    def boca(self, t):
        if t == 'abierta': return P('M158 168 C172 173 188 173 202 168 C202 194 158 194 158 168 Z', '#7A1F4A', K, 6)+C(180, 183, 10, 4.5, ROSA)
        if t == 'o': return C(180, 176, 9, 9, '#7A1F4A', K, 6)
        return P({'w': 'M160 170 C164 180 178 180 180 168 C182 180 196 179 202 166', 'feliz': 'M154 167 C160 184 178 183 180 168 C182 183 200 184 206 167'}[t], s=K, w=6)
    def orejas(self):
        o = P('M212 60 C228 34 262 16 292 14 C296 44 292 76 276 98 Z', CIRUELA, K, 8)+P('M236 60 C246 46 262 36 277 32 C278 50 276 66 268 80 Z', ROSA)+capas('M291 16 L302 4 M291 18 L308 16', [(K, 12), (CREMA, 4)])
        return G('', espejo(o), o)
    def antifaz(self, t, mira=(0, 0)): return P(ANTIFAZ, CIRUELA)+ojos(t, mira)
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False):
        cara = P('M72 124 C68 78 104 46 180 46 C256 46 292 78 288 124 C290 142 300 152 308 158 L286 164 L292 180 L266 178 C240 200 120 200 94 178 L68 180 L74 164 L52 158 C60 152 70 142 72 124 Z', CREMA, K, 8)
        frente = P('M180 50 V66 M160 52 L166 64 M200 52 L194 64', s=CIRUELA, w=8)
        r = C(98, 168, 13, 7, ROSA)+C(262, 168, 13, 7, ROSA) if rubor else ''
        return G('', self.orejas(), cara, frente, r, G('', self.antifaz(ojo, mira)), C(180, 170, 32, 17, LUZ), P('M169 150 C174 146 186 146 191 150 C190 158 184 162 180 163 C176 162 170 158 169 150 Z', ROSA, K, 5), G('', self.boca(boca)))
    def reposo(self): return self.figura()
    def obturador(self, r=104, hueco=8, giro=0, dentro_=''):
        """El diafragma de sus ojos, a lo grande."""
        return G(f'translate(180 {207-r-4}) rotate({giro:g})', C(0, 0, r, r, CIRUELA, K, 20), C(0, 0, r, r, CIRUELA, IRIS, 7), P(laminas(hueco, r-6), s=K, w=13), P(laminas(hueco, r-8), s=IRIS, w=5), P(hexagono(hueco), K, BRILLO, 5))
    def foto(self, giro=0, y=0, s=1, ojo='feliz'):
        return G(f'translate(180 {110+y}) rotate({giro}) scale({s})', P('M-84 -96 H84 V92 H-84 Z', '#FFFFFF', K, 8), P('M-68 -80 H68 V54 H-68 Z', IRIS, K, 5), G('translate(0 4) scale(.5) translate(-180 -122)', self.cabeza(ojo, 'feliz', rubor=True)), corazon(0, 73, .62, ROSA, K, 6))

    # ---- estados
    def hablando(self):                 # las pupilas son diafragmas: se abren y se cierran con la voz
        q = lambda ojo, boca, **p: self.figura(ojo, boca, izq=None, der=None, **p); d = lambda ap: dict(t='calma', ap=ap, baja=.12)
        return self.dichos(q('calma', 'w'), q(d(.2), 'o'), q(d(.95), 'abierta', giro=2), q(d(.5), 'feliz'), q(d(.75), 'abierta', giro=-2), q('corazon', 'abierta', rubor=True, y=-7))
    def caras(self): return self.figura('abierto', 'w', (0, 9), izq=None, der=None), self.figura('grande', 'abierta', (0, 6), izq=None, der=None)
    def teclear(self):                  # de respaldo
        q = lambda l, **p: self.svg(self.figura(giro=l*3, izq=0 if l < 0 else (92, 0), der=0 if l > 0 else (92, 0), **p), top=0, bajo=BAJO)
        return [q(-1, ojo='abierto', mira=(-6, 9)), q(1, ojo='grande', boca='abierta', mira=(6, 7))]
    def idle(self):                     # enfoca: parpadea, abre el diafragma del todo, lo cierra a un punto y se le pasa
        q = lambda o, **p: self.cuadro(ojo=o, top=0, **p)
        return {1: q('calma'), 2: q('cerrado', cola=.4), 3: q(dict(t='grande', gir=30), cola=.9), 4: q(dict(t='foco', gir=90), giro=-3, cola=.5), 5: q(('calma', 'cerrado'), boca='feliz', giro=3, cola=.2)}
    def saludar(self):                  # ocho cuadros: primero solo los ojos, que se abren en el aire; luego ella alrededor
        solo = lambda o, s: self.svg(G(f'translate(180 116) scale({s}) translate(-180 -116)', P(ANTIFAZ, CIRUELA, K, 16), self.antifaz(o)))
        h = lambda g, o, b='abierta': self.cuadro(ojo=o, boca=b, rubor=True, izq=(self.alza, g), giro=(g+1)/2, x=9, cola=g/9)
        return [solo('cerrado', .7), solo('foco', .95), solo(dict(t='grande', gir=30), 1.1), self.cuadro(rayas((40, 40, 22, 26), (320, 34, 336, 20), (180, 2, 180, -20), c=BRILLO), ojo='grande', boca='o', y=-8),
            h(-9, 'grande'), h(7, ('feliz', 'grande')), h(-9, 'grande'), h(7, ('feliz', 'grande'))]
    def despedir(self):                 # se hace una foto y deja la foto en su sitio
        h = lambda g, o: self.cuadro(ojo=o, boca='abierta', rubor=True, izq=(self.alza, g), giro=(g+1)/2, x=9, cola=g/9)
        rayos = capas([' '.join(f'M{180+118*math.cos(a):.0f} {100+100*math.sin(a):.0f} L{180+158*math.cos(a):.0f} {100+134*math.sin(a):.0f}' for a in (math.tau*k/12 for k in range(12)) if math.sin(a) < .6)], [(K, 17), (ORO, 9)])
        return [h(-9, 'abierto'), h(7, 'feliz'), self.cuadro(ojo='foco', boca='w', izq=(50, 4), der=(50, -4)), self.svg(rayos, P(hexagono(104, 0, 180, 100), '#FFFFFF', K, 9), P(hexagono(74, 0, 180, 100), BRILLO), P(hexagono(40, 0, 180, 100), '#FFFFFF')),
            self.svg(self.foto(-9, -22, .96, 'grande')), self.svg(self.foto(7, -6, 1, 'corazon')), self.svg(self.foto(-4, 0, 1, 'feliz'))]
    def pensar(self):                   # bucle: tres luces desenfocadas le dan vueltas; las sigue, y un ojo se abre cuando el otro se cierra
        def q(i):
            f = i/8; w = math.sin(math.tau*f); atras = luces = ''
            for j, c in enumerate((IRIS, ORO, ROSA)):
                a = math.tau*(f+j/3); s = math.sin(a); b = bokeh(180+140*math.cos(a), 4+24*s, (24, 17, 17)[j]*(1+.2*s), c, 60*f)
                if s < 0: atras += b
                else: luces += b
            o = tuple(dict(t='abierto', ap=.5+.48*l*w, gir=60*f, baja=.12) for l in (1, -1))
            return self.cuadro(luces, atras=atras, ojo=o, mira=(9*math.cos(math.tau*f), -4+4*w), giro=3*math.cos(math.tau*f), cola=w)
        return vuelta(q)
    def caricia(self):                  # el susto le cierra las pupilas; con el mimo se dilatan hasta ser corazones
        m = lambda x, y: mano(x, y, borde=K, manga='#F07A5A'); q = lambda *e, **p: self.cuadro(*e, **p); c = lambda *l: ''.join(corazon(*n, ROSA, K) for n in l)
        return [q(m(180, 6), ojo='foco', boca='o', y=4), q(m(160, 34), ojo='abierto', giro=-3, y=8, cola=.5), q(m(202, 34), ojo='feliz', boca='feliz', rubor=True, giro=4, y=10, cola=-.3),
            q(m(160, 34), ojo='cerrado', boca='feliz', rubor=True, giro=-4, y=10, cola=.6), q(m(186, -6), c((40, 34, 1)), ojo='corazon', boca='feliz', rubor=True, cola=1), q(c((36, 6, 1.4), (322, 24, 1.2), (180, -22, 1)), ojo='corazon', boca='abierta', rubor=True, giro=3, y=-4, cola=.4)]
    # ---- de cuerpo entero: anda el cuerpo, y la mirada no se mueve ni un pelo
    def andando(self, i, ojo='calma'):
        f = i/8; b = 4*math.sin(math.tau*2*f)
        def pata(x, u, c, atras):
            u %= 1; px, py = (x+34-68*u*2, 199) if u < .5 else (x-34+68*(u-.5)*2, 199-26*math.sin(math.pi*(u-.5)*2)); hy = 140+b; dx, dy = px-x, py-hy; n = math.hypot(dx, dy); L = 36; h = math.sqrt(max(0, L*L-(min(n, 2*L)/2)**2))*(1 if atras else -1)
            kx, ky = x+dx/2+dy/n*h*-1, hy+dy/2+dx/n*h
            return G('', capas(f'M{x} {hy:.1f} L{kx:.1f} {ky:.1f} L{px:.1f} {py-3:.1f}', [(K, 32), (c, 21)]), capas(f'M{(kx+px)/2:.1f} {(ky+py-3)/2:.1f} L{px:.1f} {py-3:.1f} l9 0', [(K, 30), (CIRUELA, 19)]), C(x, hy-6, 17, 17, c) if c == CREMA else '')
        cola = capas(f'M84 {118+b:.1f} C46 {114+b:.1f} {38+6*b:.1f} 78 {46+5*b:.1f} 48 C{50+4*b:.1f} 34 {38+4*b:.1f} 24 {28+4*b:.1f} 32', [(K, 29), (CIRUELA, 18)])
        cuerpo = P(f'M74 {126+b:.1f} C70 {92+b:.1f} 100 {86+b:.1f} 140 {94-b:.1f} C176 {100-b:.1f} 200 {84-b:.1f} 228 {92-b:.1f} C246 {110-b:.1f} 244 {150-b:.1f} 222 {158-b:.1f} C180 {166-b:.1f} 130 {158+b:.1f} 104 {160+b:.1f} C84 {158+b:.1f} 76 {146+b:.1f} 74 {126+b:.1f} Z', CREMA, K, 8)
        return self.svg(cola, pata(116, f+.5, SOMBRA, True), pata(222, f, SOMBRA, False), cuerpo, pata(98, f, CREMA, True), pata(206, f+.5, CREMA, False), G('translate(252 74) scale(.62) translate(-180 -118)', self.cabeza(ojo, 'w', (7, 0))))
    def caminar(self): return vuelta(lambda i: self.andando(i))
    def transformar(self):              # se cierra el obturador, y al abrirse ya está de pie
        return [self.cuadro(ojo='foco', boca='o', y=10), self.svg(self.obturador()), self.svg(aplasta(1.05, .88, dentro(self.andando(0, 'grande'))))]
    def bailar(self):                   # los ojos son altavoces: la pupila empuja en cada golpe y salen ondas hexagonales
        def q(i):
            golpe = i % 2 == 0; s = (1, 0, -1, 0)[i % 4]; alto = i in (2, 6)
            ondas = ''.join(G('', capas(f'M{180+l*r} {96-h} L{180+l*(r+15)} 96 L{180+l*r} {96+h}', [(K, 16), (c, 8)])) for l in (-1, 1) for r, h, c in ((128, 22, BRILLO), (150, 32, IRIS))) if golpe else ''
            a = (self.alza+12, 5*s); izq, der = (a, a) if alto else (a, 0) if s > 0 else (0, a) if s < 0 else (0, 0)
            n = nota((30, 312)[i//2 % 2], -6, ORO if i < 4 else ROSA, K) if golpe else ''
            return self.cuadro(n, atras=ondas, ojo=dict(t='grande', gir=30*(i//2 % 2)) if golpe else dict(t='foco', baja=.3), boca='abierta' if golpe else 'feliz', rubor=True, x=6*s, y=-4 if golpe else 10, giro=6*s, izq=izq, der=der, cola=-s)
        return [q(i) for i in range(8)]

if __name__ == '__main__': Iride.principal()
