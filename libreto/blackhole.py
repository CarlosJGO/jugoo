"""Dibuja los estados del gato blackhole: python3 libreto/blackhole.py shell/assets/cat/keyboard/blackhole_svg [estado…]

idle/1 y teclear/1-2 son los originales y no se tocan; de ellos salen las piezas.
Idea: es un agujero negro. Nace de un punto de luz, se traga una estrella en
reposo, piensa con una galaxia girando entre las orejas y, al irse, cae dentro de sí mismo.
"""
import math
from pathlib import Path
from gatolib import salto, vuelta, C, G, Gato, Original, P, capas, corazon, espejo, estrella, nota

O = Original(Path(__file__).parents[1]/'shell/assets/cat/keyboard/blackhole_svg/idle/1.svg')
T = Original(Path(__file__).parents[1]/'shell/assets/cat/keyboard/blackhole_svg/teclear/2.svg')
F = Original(Path(__file__).parents[1]/'shell/assets/cat/keyboard/blackhole_svg/teclear/1.svg')
K = '#04020A'; INDIGO, VIOLETA, ROSA, NARANJA, ORO, CREMA = TONOS = ('#2E1470', '#7A22B8', '#E02E6A', '#FF7A1C', '#FFC23A', '#FFF6D0')
def neon(*anchos): return list(zip(TONOS, anchos))
PATA = neon(27, 22, 17, 12, 7, 3)
CX, CY = 172, 118                       # centro del disco

def brillo(x, y, r, ry=None): return C(x, y, r, ry or r, 'url(#gl)')
def disco(cara, giro=-9, fase=0, dy=0, s=1, hula=1):
    """Medio disco de acreción: cara 1 por delante, -1 por detrás. De ``fase`` 0 a 1 las vetas
    dan media vuelta y quedan igual que al empezar: un bucle de n cuadros usa i/n."""
    k = 1 if cara > 0 else .8; r = ''
    for a, t, c, w in zip((146, 141, 135, 128, 120, 110), (16, 12.5, 9.5, 6.5, 3.8, 1.7), TONOS, (3, 3, 3, 3, 1, 1)):
        f, d = (0, 1) if cara > 0 else (1, 0)
        r += P(f'M{-a} 0 A{a} {(19+t*k)*hula:.1f} 0 0 {f} {a} 0 A{a} {(19-t*k)*hula:.1f} 0 0 {d} {-a} 0 Z', c, c, w)
    for i in range(6):                  # las vetas de luz, que son las que se ven girar
        o = math.tau*(i/6+fase/2+.03*(i % 3)); y = math.sin(o)
        if y*cara > .12: r += P('M'+' L'.join(f'{134*math.cos(o+q):.1f} {25*hula*math.sin(o+q):.1f}' for q in (-.075, 0, .075)), s='#FFF6D0' if i % 3 == 0 else '#FFE3B0', w=5 if i % 3 == 0 else 3.4)
    return G(f'translate({CX} {CY+dy}) rotate({giro}) scale({s})', r)
def galaxia(x, y, r, giro, brazos=2):
    def brazo(a0):
        pts = [(r*(.12+.88*t/14)*math.cos(a0+t*.27), r*.62*(.12+.88*t/14)*math.sin(a0+t*.27)) for t in range(15)]
        return 'M'+' L'.join(f'{a:.1f} {b:.1f}' for a, b in pts)
    ds = [brazo(math.radians(giro)+i*math.tau/brazos) for i in range(brazos)]; k = r/40
    return G(f'translate({x} {y}) rotate(-12)', brillo(0, 0, r*1.25, r*.85), capas(ds, [(INDIGO, 21*k), (VIOLETA, 16*k), (ROSA, 11*k), (ORO, 5.5*k)]), C(0, 0, 9*k, 7*k, CREMA))
def chispas(*l): return ''.join(estrella(x, y, r, c) for x, y, r, c in l)

class Blackhole(Gato):
    defs, marco, cx = O.defs, O.marco, CX
    borde, color1, color2, alza = INDIGO, ORO, CREMA, 62

    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    # ---- piezas
    def cola(self, v, punta='estrella'):
        x, y = 331+v*13, 78-abs(v)*3; d = f'M280 200 C{330+v*6:.0f} 194 {340+v*3:.0f} 166 {322+v*4:.0f} 144 C{304+v*4:.0f} 122 {x-13:.0f} {y+24:.0f} {x-1:.0f} {y+12:.0f}'
        t = capas(d, neon(30, 25, 19, 13, 8)+[(K, 3.5)])
        return t+brillo(x, y-2, 24)+(corazon(x, y, 1.15, '#FF6FA8', INDIGO, 5) if punta == 'corazon' else estrella(x, y-2, 17+abs(v)*3, CREMA, giro=v*20))
    def cuerpo(self): return O('8-12')
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', O('16-23' if lado < 0 else '24-31'))
    def palma(self, lado, alza, giro, largo=74):
        x, y = (47 if lado < 0 else 304), 190-alza; b = max(largo, 214-y)
        return G(f'rotate({giro} {x} {y+b}) translate({x} {y})', capas(f'M-20 {b} C-18 {b*.62:.0f} -34 34 -31 8 C-29 -14 -12 -23 2 -23 C20 -23 33 -8 31 10 C28 34 18 {b*.62:.0f} 20 {b} Z', PATA, K),
            brillo(0, 14, 24, 20), C(0, 15, 12, 9.5, ORO), *[C(a, c, 5.5, 6.5, ORO) for a, c in ((-16, -2), (0, -10), (16, -2))])
    def ojos(self, tipo, mira=(0, 0)):
        dx, dy = mira
        if tipo == 'calma': return O('14.7')
        if tipo == 'espiral': return T('14.7')
        if tipo == 'furia': return F('14.7')
        if tipo in ('feliz', 'cerrado'):
            d = 'M110 112 C114 84 148 82 156 110' if tipo == 'feliz' else 'M110 100 C116 122 148 124 157 104'
            o = brillo(133, 98, 34, 28)+capas(d, [(ROSA, 15), (NARANJA, 11), (CREMA, 6)]); return o+espejo(o, CX)
        r = 1.14 if tipo == 'grande' else 1; o = ''
        for x in (132, 212):
            o += brillo(x, 92, 42*r)+C(x, 92, 25*r, 26*r, '#FF8A1F')+C(x, 92, 21*r, 22*r, '#FFFBE6')
            o += C(x+dx, 92+dy, *((11, 13) if tipo == 'grande' else (6.5, 14)), K)+C(x+dx-3, 86+dy, 3.4, 3.4, '#fff')
        return o
    def boca(self, tipo):
        if tipo == 'w': return O('14.8')
        if tipo == 'furia': return F('14.8')
        if tipo == 'grito': return T('14.8')
        if tipo == 'feliz': return capas('M146 167 C152 185 169 184 172 171 C175 184 192 185 198 167', [(NARANJA, 10), ('#FFF0B8', 5)])
        if tipo == 'o': return brillo(172, 176, 26)+C(172, 176, 13, 11, ROSA)+C(172, 176, 9.5, 8, ORO)+C(172, 176, 6.5, 5.5, K)
        d = 'M138 163 C156 170 188 170 206 163 C207 186 192 197 172 197 C152 197 137 186 138 163 Z'
        return brillo(172, 178, 44, 30)+capas(d, [(ROSA, 13), (ORO, 7)], K)+P('M153 191 C159 178 185 178 191 191 C183 197 161 197 153 191 Z', ROSA)+P('M147 166 L154 179 L161 168 Z M183 168 L190 179 L197 166 Z', '#FFFBE6')
    def cabeza(self, ojo, boca, mira, rubor):
        r = C(107, 128, 15, 8, ROSA, x_=' fill-opacity=".85"')+C(237, 128, 15, 8, ROSA, x_=' fill-opacity=".85"') if rubor else ''
        return O('14.0-6')+self.ojos(ojo, mira)+r+self.boca(boca)
    # el disco va sujeto a la cabeza, pero con su propio giro
    def _disco(self, cara, x=0, y=0, giro=0, inclina=-9, fase=0, disco_y=0, hula=1, **_): return G(f'translate({x} {y})' if x or y else '', disco(cara, inclina+giro*.6, fase, disco_y, hula=hula))
    def detras(self, **p): return self._disco(-1, **p)
    def delante(self, **p): return self._disco(1, **p)

    # ---- teclear por capas
    def hablando(self):                 # la voz es luz; al final se le escapa entera
        q = lambda ojo, boca, **p: self.figura(ojo=ojo, boca=boca, izq=None, der=None, **p)
        return self.dichos(q('calma', 'w'), q('calma', 'o', giro=-2), q('calma', 'abierta', giro=2), q('calma', 'feliz'), q('grande', 'grito', y=-10, giro=4))
    def caras(self): return self.figura(ojo='furia', boca='furia', izq=None, der=None), self.figura(ojo='espiral', boca='grito', izq=None, der=None)
    def arriba(self, lado): return self.palma(-1, 0, 0, 150)

    # ---- estados
    def idle(self):                     # pasa una estrella, cae en el disco y se la traga
        q = lambda f, *e, **p: self.cuadro(*e, top=0, fase=f, **p)
        cae = lambda x, y, r, a, l: G(f'translate({x} {y}) rotate({a})', capas(f'M{-l} 0 L0 0', [(VIOLETA, 9), (ROSA, 5)]), estrella(0, 0, r, CREMA))
        return {2: q(1/7, cae(22, 22, 14, 55, 22), ojo='abierto', mira=(-8, -5), cola=.4), 3: q(2/7, cae(42, 72, 16, 62, 36), ojo='abierto', mira=(-9, 0), cola=.8),
            4: q(3/7, G(f'translate(44 128)', brillo(0, 0, 34), estrella(0, 0, 22, CREMA)), ojo='abierto', mira=(-8, 6), boca='o', cola=.4),
            5: q(4/7, ojo='cerrado', boca='feliz', cola=-.4), 6: q(5/7, ojo='cerrado', cola=-.8), 7: q(6/7, cola=-.4)}
    def _nudo(self, s, giro, fase=0, estira=1, ojo='calma', boca='w'):
        """Solo la cabeza, el disco y la cola, encogidos hacia el centro (nacer y desaparecer)."""
        return G(f'translate({CX} 112) rotate({giro}) scale({s*estira:.3f} {s/estira:.3f}) translate({-CX} -112)',
            capas('M262 158 C300 172 322 150 310 122 C304 108 312 98 322 90', neon(26, 21, 16, 11, 6)+[(K, 3)]), estrella(324, 82, 17, CREMA), self.detras(fase=fase), self.cabeza(ojo, boca, (0, 0), False), self.delante(fase=fase))
    def _punto(self, s, giro, r, fase=0, hula=1.5):
        """Solo queda el disco, con la luz en medio."""
        d = lambda c: G(f'translate({CX} 112) scale({s}) translate({-CX} {-CY})', disco(c, giro, fase, hula=hula))
        return d(-1)+brillo(CX, 112, r*2.6)+d(1)+estrella(CX, 112, r*1.5, CREMA)
    def saludar(self):                  # ocho cuadros: nace una vez y saluda el resto (2,2 s)
        h = lambda g, f, **p: self.cuadro(izq=(self.alza, g), giro=(g-5)/5, fase=f, cola=(g-5)/12, **p)
        return [self.svg(self._punto(.45, -30, 16), chispas((90, 60, 9, ORO), (262, 150, 9, ROSA))),
            self.svg(self._punto(.85, 10, 26, .3), chispas((60, 30, 12, CREMA), (296, 40, 10, ORO), (70, 180, 9, ROSA), (290, 184, 11, CREMA))),
            self.svg(self._nudo(.6, 14, .6, ojo='cerrado'), chispas((36, 40, 12, ORO), (316, 170, 10, ROSA))),
            self.cuadro(ojo='grande', boca='o', y=-14, fase=.8, cola=1, inclina=4), h(-7, 1, ojo='feliz', boca='abierta', rubor=True), h(17, 1.2, ojo='feliz', boca='abierta', rubor=True),
            h(-7, 1.4, ojo='feliz', boca='abierta', rubor=True), h(17, 1.6, ojo='feliz', boca='abierta', rubor=True)]
    def despedir(self):                 # cae dentro de sí mismo y queda una estrella con su disco
        h = lambda g, f, **p: self.cuadro(izq=(self.alza, g), giro=(g-5)/5, fase=f, cola=(g-5)/12, **p)
        return [h(-7, 0, ojo='abierto'), h(17, .3, ojo='feliz', boca='abierta'), h(-7, .6, ojo='feliz', boca='abierta'),
            self.svg(self._nudo(.84, -12, .9, estira=.86, ojo='espiral', boca='o')), self.svg(self._nudo(.5, -48, 1.2, estira=.8, ojo='espiral', boca='o'), chispas((60, 40, 11, ORO), (290, 180, 11, ROSA))),
            self.svg(self._punto(.95, -20, 30, .4), chispas((40, 50, 9, ORO), (306, 30, 9, CREMA))), self.svg(self._punto(.55, -9, 17, .7), chispas((62, 34, 8, VIOLETA), (284, 40, 10, ORO), (300, 170, 7, CREMA), (70, 176, 9, ROSA)))]
    def pensar(self):                   # bucle: una galaxia da vueltas entre las orejas y la sigue con la mirada
        def q(i):
            m = i/8*math.tau                # la galaxia tiene dos brazos: con media vuelta enlaza
            return self.cuadro(galaxia(CX, -24, 47+3*math.sin(m), i*22.5), fase=i/8, cola=math.sin(m), y=10, giro=3*math.sin(m), der=9*salto(i), ojo='cerrado' if int(i) == 6 else 'abierto', mira=(8*math.cos(m), -6+4*math.sin(m)))
        return vuelta(q)
    def caricia(self):                  # ronronea: el disco se mece y la estrella de la cola es un corazón
        def q(i, *h):
            g = (-3, 3)[i % 2]
            return self.svg(self.cola(g/3, 'corazon'), self.figura(ojo='feliz', boca='feliz', rubor=True, giro=g*1.6, x=g*1.5, y=3, inclina=-9-g*2, fase=i/4, cola=None), *[corazon(*c, '#FF6FA8', INDIGO, 6) for c in h])
        return [q(0, (30, 96, 1)), q(1, (24, 56, 1.35), (308, 30, .8)), q(2, (32, 8, 1.55), (316, -4, 1.1)), q(3, (44, -34, 1.2), (306, -38, 1.3))]
    def caminar(self):                  # de cuerpo entero, detrás de un planetita que su gravedad no suelta
        def q(i):
            f = i/8*math.tau; bota = -5*abs(math.sin(f)); v = math.sin(f)
            def pierna(x, fase, y0):
                a = f+fase; px = x+27*math.cos(a); sube = max(0, -math.sin(a))*17      # en el aire va hacia delante; apoyada, hacia atrás
                y = 192-sube
                return f'M{x} {y0+bota:.0f} Q{x+(px-x)*.3+7:.0f} {(y0+y)/2:.0f} {px:.0f} {y:.0f} h9'
            lejos = [pierna(118, math.pi, 146), pierna(210, math.pi*1.5, 146)]; cerca = [pierna(100, 0, 146), pierna(192, math.pi*.5, 146)]
            cola = f'M92 {128+bota:.0f} C58 {126+bota:.0f} {48+v*7:.0f} {100+bota:.0f} {58+v*9:.0f} {66+bota:.0f}'
            lomo = f'M98 {134+bota:.0f} C130 {126+bota:.0f} 170 {126+bota:.0f} 204 {134+bota:.0f}'
            tubo = lambda ds, e, c: ''.join(P(d, s=col, w=w+e) for col, w in zip(TONOS, (24, 19.5, 15, 10.5, 6, 2.5)) for d in ds)+''.join(P(d, s=c, w=e) for d in ds)
            # todo junto capa a capa: una sola silueta; el lomo es más gordo que las patas
            silueta = ''.join(P(d, s=c, w=w+g) for c, w in zip(TONOS, (24, 19.5, 15, 10.5, 6, 2.5)) for d, g in [(d, 13) for d in cerca]+[(lomo, 44), (cola, 5)])
            silueta += ''.join(P(d, s=K, w=g) for d, g in [(d, 13) for d in cerca]+[(lomo, 44), (cola, 5)])
            px, py = 330-8*v, 92+10*math.cos(f)
            planeta = brillo(px, py, 34)+C(px, py, 15, 15, '#5CC8FF', INDIGO, 6)+C(px-5, py-5, 4.5, 3.5, '#E8FBFF')+P(f'M{px-23:.1f} {py+6:.1f} Q{px+2:.1f} {py+15:.1f} {px+23:.1f} {py-7:.1f}', s=ORO, w=5)
            suelo = ''.join(estrella((x-i*11.25) % 360-4, 204, 6, ROSA) for x in (30, 120, 210, 300))   # al paso de las patas
            cab = G(f'translate(222 {86+bota*1.4:.1f}) rotate({3*v:.1f}) scale(.6) translate({-CX} -112)', disco(-1, -9+4*v, i/8), self.cabeza('abierto', 'abierta' if i % 4 < 2 else 'feliz', (8, 0), False), disco(1, -9+4*v, i/8))
            return self.svg(suelo, tubo(lejos, 11, '#160A33'), silueta, brillo(58+v*9, 56+bota, 22), estrella(58+v*9, 56+bota, 15, CREMA, giro=v*15), cab, planeta)
        return vuelta(q)
    def bailar(self):                   # el disco es un hula-hoop; cuatro golpes: izquierda, derecha y dos con todo arriba
        def q(i):
            f = i/8
            if i % 2: return self.cuadro(ojo='abierto' if i < 4 else 'cerrado', boca='feliz', rubor=True, y=10, inclina=(6, -6)[i//2 % 2], fase=f, hula=1.25, cola=0)
            if i < 4:
                d = (-1, 1)[i//2]; a = (self.alza+20, d*4)
                return self.cuadro(nota(*((20, 0) if d > 0 else (304, 2)), ORO if d > 0 else '#FF6FA8', INDIGO), ojo='feliz', boca='abierta', rubor=True, x=d*9, giro=d*7, inclina=-d*17, fase=f, cola=-d, izq=a if d < 0 else 0, der=a if d > 0 else 0)
            d = (-1, 1)[i//2 % 2]
            return self.cuadro(chispas((30, 8, 13, CREMA), (318, 8, 13, ORO)) if d > 0 else nota(20, 2, '#FF6FA8', INDIGO)+nota(304, 2, ORO, INDIGO), ojo='feliz', boca='abierta', rubor=True, y=-12, inclina=d*13, fase=f, cola=d, izq=(self.alza+10, -4), der=(self.alza+10, 4))
        return [q(i) for i in range(8)]

    def transformar(self):              # el planetita pasa cerca y su gravedad lo estira como un espagueti
        def planeta(x, y, s=1): return G(f'translate({x} {y}) scale({s})', brillo(0, 0, 34), C(0, 0, 15, 15, '#5CC8FF', INDIGO, 6), C(-5, -5, 4.5, 3.5, '#E8FBFF'), P('M-23 6 Q2 15 23 -7', s=ORO, w=5))
        anchos = (24, 19.5, 15, 10.5, 6, 2.5)
        fideo = lambda ds: ''.join(P(d, s=c, w=w+g) for c, w in zip(TONOS, anchos) for d, g in ds)+''.join(P(d, s=K, w=g) for d, g in ds)
        cab = lambda x, y, g, sx, sy, o, b: G(f'translate({x} {y}) rotate({g}) scale({sx} {sy}) translate({-CX} -112)', disco(-1, -9), self.cabeza(o, b, (8, -4), False), disco(1, -9))
        largo = fideo([('M18 190 C40 150 70 214 104 176 C130 146 150 150 190 118', 34), ('M18 190 C6 176 4 160 14 146', 5)])
        return [self.svg(self.figura(ojo='grande', boca='o', mira=(8, -5), giro=6, x=8, y=-4, der=14), planeta(334, -18, 1.25)),
            self.svg(largo, estrella(14, 136, 14, CREMA), cab(236, 88, -32, .98, .6, 'grande', 'o'), planeta(338, 8, 1.15)),
            self.svg(fideo([('M52 192 L84 140', 13), ('M92 196 L112 140', 13), ('M196 140 L238 188', 13), ('M176 140 L206 196', 13), ('M84 136 C120 118 160 122 206 126', 40), ('M76 130 C40 130 30 112 26 84', 5)]), estrella(26, 74, 15, CREMA), cab(238, 84, -10, .74, .56, 'abierto', 'abierta'), planeta(338, 62))]
if __name__ == '__main__': Blackhole.principal()
