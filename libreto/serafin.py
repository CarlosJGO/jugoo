"""Dibuja los estados del gato serafin: python3 libreto/serafin.py shell/assets/cat/keyboard/serafin [estado…]

idle/1 y teclear/1-2 son los originales y no se tocan; de ellos salen las piezas.
Idea: es un serafín de verdad. Se tapa la cara con las alas hasta que le habla una
luz, llega y se va en un destello, reza, arde si lo tocan y vuela con sus seis alas.
"""
import math
from pathlib import Path
from gatolib import salto, vuelta, C, G, Gato, Original, P, capas, con_brazo, espejo, estrella, llamas as _llamas, mano, nota, silueta

A = Path(__file__).parents[1]/'shell/assets/cat/keyboard/serafin'
O, T = Original(A/'idle/1.svg'), Original(A/'teclear/1.svg')
K = '#2A1238'; ORO, FUEGO, LLAMA, CREMA, ROSA, AZUL, AMBAR = '#FFC23D', '#FF6A2E', '#FFE27A', '#FFF6E2', '#E0355F', '#3FA9FF', '#FFB01F'
LUZ = '''<radialGradient id="lz"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".35" stop-color="#FFF3C0" stop-opacity=".95"/><stop offset=".7" stop-color="#FFC23D" stop-opacity=".45"/><stop offset="1" stop-color="#FF9F5A" stop-opacity="0"/></radialGradient>
<linearGradient id="ry" gradientUnits="userSpaceOnUse" x1="0" y1="-69" x2="0" y2="190"><stop offset="0" stop-color="#FFF6D0" stop-opacity=".95"/><stop offset=".5" stop-color="#FFE27A" stop-opacity=".5"/><stop offset="1" stop-color="#FFC23D" stop-opacity="0"/></linearGradient></defs>'''

def luz(x, y, r, ry=None): return C(x, y, r, ry or r, 'url(#lz)')
def ojo(x, y, a, giro=0, color=ROSA, mira=(0, 0), w=5, abierto=True):
    """Ojo de almendra de medio largo ``a``; cerrado es solo el párpado."""
    if not abierto: return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f})', P(f'M{-a} 0 C{-a*.42:.1f} {a*.67:.1f} {a*.42:.1f} {a*.67:.1f} {a} 0', s=K, w=w))
    b = a*.85
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f})', P(f'M{-a} 0 C{-a*.44:.1f} {-b:.1f} {a*.44:.1f} {-b:.1f} {a} 0 C{a*.44:.1f} {b:.1f} {-a*.44:.1f} {b:.1f} {-a} 0 Z', '#fff', K, w),
        C(mira[0], mira[1], a*.46, a*.46, color), C(mira[0], mira[1], a*.22, a*.26, K))
def ala(x, y, giro, s, tinte='w1', color=ROSA, abierto=True, sx=1):
    """Un ala derecha con la raíz en (x, y); la izquierda, con ``espejo``."""
    return G(f'translate({x} {y}) rotate({giro:.0f}) scale({s*sx:.3f} {s})', O('0.0-1').replace('#w1', '#'+tinte), ojo(70, -16, 15, 0, color, abierto=abierto))
def par(*a, **k): d = ala(*a, **k); return espejo(d)+d
def llamas(l, w=9): return _llamas(l, K, w)
def aureola(fase=0, x=180, y=112, r=84, n=6, ojos=3, abiertos=True, viva=1):
    """El aro con sus llamas y ojos; de ``fase`` 0 a 1 avanza hasta el hueco siguiente."""
    g = ''
    for i in range(n*2):
        a = math.tau*(i+fase*2)/(n*2); s = viva*(1 if i % 2 else 1.25)
        g += G(f'translate({x+(r+3)*math.sin(a):.1f} {y-(r+3)*math.cos(a):.1f}) rotate({math.degrees(a):.0f}) scale({s:.2f})', O('4.0-1'))
    g += C(x, y, r, r, 'none', K, 23)+C(x, y, r, r, 'none', ORO, 12)
    for i in range(ojos*2):
        a = math.tau*(i+fase)/(ojos*2); g += ojo(x+r*math.sin(a), y-r*math.cos(a), 14, math.degrees(a), abierto=abiertos)
    return g
def destello(x, y, r, giro=0, n=8):
    p = ''
    for i in range(n*2):
        a = math.radians(giro)+math.pi*i/n; q = r*(.24 if i % 2 else (1 if i % 4 == 0 else .62)); p += f'{"L" if i else "M"}{x+q*math.sin(a):.1f} {y-q*math.cos(a):.1f} '
    return luz(x, y, r*1.05)+P(p+'Z', ORO, ORO, 6)+P(p+'Z', '#FFFDF2')+C(x, y, r*.36, r*.36, '#fff')
def pluma(x, y, giro, s=1, c='#FFE3D6'): return G(f'translate({x} {y}) rotate({giro}) scale({s})', P('M0 -24 C16 -12 14 12 0 22 C-14 12 -14 -10 0 -24 Z', c, K, 6)+P('M0 -8 V32', s=K, w=5))
def rayo(x=180, ancho=1, o=1): return P(f'M{x-26*ancho:.0f} -70 L{x-104*ancho:.0f} 200 H{x+104*ancho:.0f} L{x+26*ancho:.0f} -70 Z', 'url(#ry)', x=f' fill-opacity="{o}"')
def voz(y, *radios):
    """La voz que baja: arcos que se abren desde la luz."""
    d = [f'M{180-r*.82:.1f} {y+r*.57:.1f} A{r} {r} 0 0 0 {180+r*.82:.1f} {y+r*.57:.1f}' for r in radios]
    return capas(d, [(K, 15), (ORO, 9), ('#FFFDF2', 4)])

class Serafin(Gato):
    defs, marco, cx = O.defs.replace('</defs>', LUZ), O.marco, 180
    borde, color1, color2 = K, ORO, '#FF9FB4'
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.figura(tapa=1, alas=False)

    # ---- piezas
    def cuerpo(self): return O('13')
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', O('24-25' if lado < 0 else '26-27'))
    def palma(self, lado, alza, giro): return G(f'rotate({giro} {180+lado*130} 214) translate({180+lado*130-310} {-alza})', T('19'))
    def manos(self, y=0):
        """Las dos palmas juntas, rezando."""
        d = P('M181 220 V174 C181 152 153 148 151 172 C150 190 134 200 122 220 Z', 'url(#p)', K, 8)+P('M166 170 V182', s=K, w=5)
        return G(f'translate({180-180*1.22:.1f} {214-214*1.22+y:.1f}) scale(1.22)', espejo(d), d)
    def ojos(self, tipo, mira=(0, 0), tercero=(0, 0)):
        dx, dy = mira; t = tercero
        if tipo in ('feliz', 'cerrado'):
            d = 'M112 126 C120 100 152 100 160 126' if tipo == 'feliz' else 'M110 116 C120 138 152 140 162 120'; d = P(d, s=K, w=9); r = d+espejo(d)
        else:
            a = 31 if tipo == 'grande' else 28; r = ojo(137, 120, a, 8, AZUL, (dx, dy), 7)+ojo(223, 120, a, -8, AZUL, (dx, dy), 7)
        # el tercero está de pie: su «arriba» es el lado izquierdo de la almendra
        return ojo(180, 86, 26, 90, AMBAR, (t[1], -t[0]), 7, tercero is not None and tipo != 'dormido')+r if t is not None else ojo(180, 86, 22, 0, w=7, abierto=False)+r
    def boca(self, t):
        if t == 'abierta': return P('M146 154 C166 160 194 160 214 154 C218 182 200 194 180 194 C160 194 142 182 146 154 Z', '#5B1450', K, 8)+ojo(180, 175, 18, 0, AMBAR)+P('M152 156 L158 167 L166 158 Z M194 158 L202 167 L208 156 Z', '#fff')
        if t == 'o': return C(180, 170, 11, 10, '#5B1450', K, 7)
        return P('M154 160 C164 182 196 182 206 160' if t == 'feliz' else 'M156 158 C162 170 176 168 180 158 C184 168 198 170 204 158', s=K, w=7)
    def cabeza(self, ojo_, boca, mira, rubor, tercero=(0, 0)):
        r = ojo(118, 150, 12, 25)+ojo(242, 150, 12, -25) if ojo_ not in ('feliz', 'cerrado') else (C(114, 146, 14, 9, '#FF9FB4')+C(246, 146, 14, 9, '#FF9FB4') if rubor else '')
        return O('14-16')+self.ojos(ojo_, mira, tercero)+r+T('18.8')+self.boca(boca)
    def figura(self, ojo='abierto', boca='w', mira=(0, 0), giro=0, x=0, y=0, izq=0, der=0, cola=0, rubor=False,
               aleteo=0, tapa=0, alas=True, halo=0, viva=1, tercero=(0, 0), rezo=None, manos=True, brazos='', ala_s=1, **_):
        """``aleteo`` -1 a 1 sube las alas, ``tapa`` 0 a 1 cierra las de la cara, ``brazos`` van tras la cabeza, ``alas``: ojos de las alas abiertos,
        ``halo``: su vuelta (None, sin él), ``rezo``: altura de las manos juntas."""
        r = par(236, 112, -26-aleteo*20, .86*ala_s, abierto=alas)+par(246, 152, -2-aleteo*24, .76*ala_s, 'w2', AZUL, abierto=alas)
        if halo is not None: r += aureola(halo, abiertos=alas, viva=viva)
        r += self.cuerpo()+brazos+G(f'translate({x} {y}) rotate({giro} 180 200)' if x or y or giro else '', self.cabeza(ojo, boca, mira, rubor, tercero))
        if tapa:
            d = G(f'rotate({-(1-tapa)*88:.0f} 88 180)', O('20-22')); r += d+espejo(d)
        if rezo is not None: return r+self.manos(rezo)
        pata = lambda l, v: self.palma(l, *v) if isinstance(v, tuple) else self.apoyada(l, v)
        return r+(pata(-1, izq)+pata(1, der) if manos else '')

    # ---- teclear por capas: la palma original, con más brazo
    def hablando(self):                 # la voz sale de una boca que también mira, y las alas la acompañan
        q = lambda ojo, boca, aleteo=0, **p: self.figura(ojo=ojo, boca=boca, aleteo=aleteo, manos=False, **p)
        return self.dichos(q('abierto', 'w'), q('abierto', 'o', .3, halo=.05), q('abierto', 'abierta', .6, halo=.1), q('abierto', 'feliz', -.2), q('abierto', 'abierta', .2, halo=.05, giro=2), q('grande', 'abierta', 1, halo=.5, y=-8))
    def caras(self): return self.figura(ojo='abierto', boca='w', mira=(0, 6), manos=False), self.figura(ojo='grande', boca='abierta', manos=False, aleteo=.6, halo=.5)
    def arriba(self, lado): return con_brazo(G('translate(-310 -137)', T('19')), '#EDA9B4', K)

    # ---- estados
    def idle(self):                     # una luz le habla desde arriba: se destapa la cara y la escucha
        def q(fuerza, arcos, **p):
            return self.cuadro(rayo(ancho=.5+.5*fuerza, o=.45), luz(180, -66, 44+26*fuerza, 30+16*fuerza), voz(-62, *arcos) if arcos else '', atras=rayo(ancho=.5+.5*fuerza), **p)
        sube = dict(mira=(0, -9), tercero=(0, -9))
        return {2: q(.1, (), tapa=1, tercero=(0, -8), alas=False, halo=.1), 3: q(.5, (), tapa=.45, ojo='grande', boca='o', aleteo=.3, halo=.25, **sube),
            4: q(1, (34,), ojo='grande', boca='o', aleteo=.6, halo=.4, **sube), 5: q(1, (34, 58), ojo='grande', aleteo=.2, halo=.55, **sube), 6: q(1, (34, 58, 82), ojo='abierto', aleteo=.6, halo=.7, **sube),
            7: q(1, (58, 82), ojo='feliz', boca='feliz', rubor=True, aleteo=.2, halo=.85, tercero=(0, -9)), 8: q(.4, (82,), ojo='cerrado', boca='feliz', tapa=.45, halo=.95)}
    def saludar(self):                  # ocho cuadros: llega en un destello una vez y saluda rezando (2,2 s)
        reza = lambda y, a, h, **p: self.cuadro(atras=luz(180, 100, 190, 150), rezo=0, y=y, aleteo=a, halo=h, **p)
        return [self.svg(destello(180, 80, 60)), self.svg(destello(180, 76, 142, 11)),
            self.svg(luz(180, 90, 186, 150), silueta(self.figura(ojo='cerrado', aleteo=1))),
            self.cuadro(atras=luz(180, 90, 188, 150), ojo='grande', boca='feliz', aleteo=1, y=-6, halo=.3), reza(-10, .5, .5, ojo='abierto', boca='feliz'),
            reza(2, 0, .7, ojo='cerrado', giro=2, tercero=None), reza(6, -.3, .9, ojo='cerrado', giro=-2, tercero=None), reza(-10, .6, 1.1, ojo='feliz', boca='feliz', rubor=True)]
    def despedir(self):                 # junta las manos, se vuelve luz y quedan dos plumas
        return [self.cuadro(ojo='abierto', boca='feliz', izq=(0, -5), aleteo=.4), self.cuadro(atras=luz(180, 100, 150, 120), ojo='feliz', boca='feliz', rezo=0, y=-8, halo=.2),
            self.cuadro(atras=luz(180, 100, 190, 160), ojo='cerrado', rezo=0, y=5, giro=2, halo=.4, tercero=None, aleteo=-.3),
            self.svg(luz(180, 84, 188, 156), silueta(self.figura(ojo='cerrado', rezo=0, aleteo=.8))), self.svg(destello(180, 76, 144, 0)),
            self.svg(destello(180, 70, 74, 22), pluma(74, 40, -30, 1.1), pluma(284, 66, 40, 1.2, '#FFD98A')),
            self.svg(luz(180, 70, 70), estrella(180, 70, 40, '#FFFDF2', ORO, 6), pluma(92, 146, 50, 1.25), pluma(270, 170, -35, 1.35, '#FFD98A'), estrella(70, 30, 12, ORO), estrella(296, 40, 14, LLAMA))]
    def _ruedas(self, i, n):
        """La rueda dentro de la rueda de Ezequiel: el halo sube y gira como un giroscopio."""
        x, y, r = 180, -16, 42; f = i/n*math.pi; g = luz(x, y, 66, 54); aros = []
        for j, giro in ((0, -28), (1, 28)):
            k = max(.2, abs(math.cos(f+j*math.pi/2))); aros.append((giro, k))
        for j, (a, k) in enumerate(aros):       # cada aro con su contorno, para que se vean cruzarse
            g += G(f'translate({x} {y}) rotate({a})', *[C(0, 0, r*(1 if j else k), r*(k if j else 1), 'none', c, w) for c, w in ((K, 15), (ORO if j else LLAMA, 7))])
        m = math.tau*i/n
        return g+ojo(x, y, 21, 0, ROSA, (6*math.cos(m), 5*math.sin(m)), 6)
    def pensar(self):                   # bucle: medita con los ojos cerrados y los de las alas se abren por turnos, como quien busca
        def q(i):
            v = math.sin(i/8*math.tau); m = math.tau*i/8; r = ''
            L = [(236, 112, -26-v*8, .86, 'w1', ROSA), (246, 152, -2+v*8, .76, 'w2', AZUL)]
            for j, (lado, k) in enumerate(((-1, 0), (1, 0), (1, 1), (-1, 1))):      # en redondo: arriba izquierda, arriba derecha, abajo…
                d = ala(*L[k], abierto=i//2 == j); r += espejo(d) if lado < 0 else d
            return self.svg(r, self.cuerpo(), G(f'translate(0 {8+2*v:.1f})', self.cabeza('cerrado', 'w', (0, 0), False, (6*math.cos(m), 7*math.sin(m)))), self.manos(2), self._ruedas(i, 8))
        return vuelta(q)
    def _mano(self, x, y, estado):
        """La mano que se atreve a acariciar: 0 entera, 1 carbonizada, 2 ceniza."""
        if estado == 2: return ''.join(C(x+a, y+b, r, r*.8, c) for a, b, r, c in ((-22, 6, 6, '#6B5E72'), (-4, -8, 8, '#4A3F52'), (14, 8, 6, '#8A7D90'), (26, -10, 5, '#6B5E72'), (4, 20, 5, '#8A7D90')))
        piel, manga = (('#FFD0A6', '#7C8CFF'), ('#3A3040', '#4A3F52'))[estado]
        return mano(x, y, piel, manga, K)
    def caricia(self):                  # seis cuadros, una sola vez: tocarlo es arder
        def arde(i, h, *e, **p):
            t = [((-1)**(j+i)) for j in range(7)]; X = (58, 92, 134, 180, 226, 268, 302)
            detras = llamas([(x, 216, 40, h*(.74+.26*(1-abs(x-180)/122))*(1+.1*s), 12*s) for x, s in zip(X, t)], 12)
            delante = llamas([(x, 218, 21, h*.24*(1+.25*s), 8*s) for x, s in zip((40, 110, 180, 250, 320), t)], 9)
            return self.cuadro(delante, *e, atras=luz(180, 100, 189, 165)+detras, viva=1.15, halo=i*.3, ala_s=.8, **p)
        return [self.cuadro(self._mano(180, 34, 0), ojo='abierto', mira=(0, -8), tercero=(0, -8), boca='w', y=4), arde(1, 190, self._mano(180, 14, 0), ojo='grande', boca='o', aleteo=.2, mira=(0, -7), tercero=(0, -9)),
            arde(2, 250, self._mano(180, -4, 1), ojo='grande', boca='abierta', aleteo=-.2), arde(3, 248, self._mano(180, -4, 2), ojo='grande', boca='abierta', aleteo=.3),
            arde(4, 170, ojo='abierto', boca='w', aleteo=.2, mira=(7, 0), tercero=(6, 0)), self.cuadro(ojo='feliz', boca='feliz', rubor=True, halo=.5)]
    def caminar(self):                  # el serafín bíblico, volando
        def vuela(i):
            f = i/4*math.tau; v = math.sin(f); y = 88-7*math.cos(f)
            t = lambda *c: G(f'translate(0 {y-84:.1f})', *c); s = lambda j: 1-2*salto(i+j)
            viento = ''.join(P(f'M{(x-i*62) % 420-40:.0f} {yy} h{l}', s=c, w=7) for x, yy, l, c in ((40, -40, 40, LLAMA), (190, 190, 46, '#FFF6D0'), (330, 10, 34, '#FFF6D0'), (120, 160, 32, LLAMA)))
            fuego = ''.join(G(f'rotate({a+s(j)*4}) translate(0 -44) scale({2.9+.5*s(j):.1f} {4.4+.9*s(j):.1f})', O('4.0-1').replace('stroke-width="5"', 'stroke-width="2.2"')) for j, a in enumerate(range(0, 360, 30)))
            fuego = G('translate(180 84)', fuego)
            abajo = par(186, 112, 66+5*v, .74, 'w2', AZUL); medio = par(212, 92, -14-34*v, 1.12, 'w1', ROSA, sx=.92 if v > .5 else .84 if v > -.5 else .8); arriba = par(188, 58, -62-6*v, .72, 'w3', AMBAR)
            nucleo = C(180, 84, 45, 45, 'none', K, 21)+C(180, 84, 45, 45, CREMA, ORO, 11)+''.join(ojo(180+45*math.sin(a), 84-45*math.cos(a), 11, math.degrees(a)) for a in (math.tau*(j+i/4)/6 for j in range(6)))
            return self.svg(viento, luz(180, 84, 150, 130), t(fuego, medio, abajo, arriba, nucleo, ojo(180, 84, 31, 0, AZUL, (7, 0), 7)))
        return vuelta(vuela, 12)
    def transformar(self):              # cierra los ojos, se vuelve luz y estalla
        q = self.figura(ojo='cerrado', y=-10, aleteo=1.5, ala_s=1.08, manos=False, tercero=None, viva=1.2)
        return [self.cuadro(atras=luz(180, 90, 180, 150), ojo='cerrado', aleteo=1, manos=False, tercero=None, y=-4),
            self.svg(luz(180, 84, 190, 160), silueta(q, ORO, 9), silueta(q, '#FFF6D0'), P('M108 122 C120 146 142 148 162 128 M252 122 C240 146 218 148 198 128 M160 164 Q180 184 200 164', s=ORO, w=10), destello(180, 72, 70, 6)), self.svg(destello(180, 80, 140, 11))]
    def _brazo(self, lado, hombro, mano, giro):
        (x0, y0), (x, y) = hombro, mano; cx, cy = 180+lado*150, (y0+y)/2+22
        d = G(f'translate({x:.0f} {y:.0f}) rotate({giro:.0f}) scale(.8)', C(0, 0, 33, 32, '#FFF6EC', K, 10), ojo(0, 9, 17), *[C(a, b, 6.5, 7.5, '#FF9FB4') for a, b in ((-18, -9), (0, -18), (18, -9))])
        return capas(f'M{180+lado*x0} {y0} Q{cx} {cy:.0f} {x:.0f} {y:.0f}', [(K, 34), ('#FFE6CF', 18)])+d
    def bailar(self):                   # dos cuadros por golpe: cuatro brazos en ola, alas batiendo y todos los ojos abiertos
        def q(i):
            golpe = i % 2 == 0; d = (1, 0, -1, 0)[i % 4]; y = -4 if golpe else 9
            alto = lambda l: (180+l*(134+6*l*d), 54-28*l*d+(0 if golpe else 6)); bajo = lambda l: (180+l*(140-4*l*d), 160+16*l*d)
            brazos = [self._brazo(l, (66, 178), bajo(l), l*(62-28*l*d)) for l in (-1, 1)]+[self._brazo(l, (70, 160), alto(l), l*(6+16*l*d)) for l in (-1, 1)]
            return self.svg(self.figura(ojo='grande' if golpe else 'feliz', boca='abierta' if golpe else 'feliz', rubor=True, x=d*7, y=y, giro=d*7, aleteo=1.1 if golpe else -.8, halo=i/8*2, viva=1.35 if golpe else .9, manos=False, mira=(d*7, 0), tercero=(d*6, 0), brazos=''.join(brazos), ala_s=1.12 if golpe else .96),
                '' if not golpe else nota(170-d*62, -14, (ORO, '#FF9FB4')[i//4], K))
        return [q(i) for i in range(8)]

if __name__ == '__main__': Serafin.principal()
