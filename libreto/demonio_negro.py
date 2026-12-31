"""Dibuja los estados del gato demonio negro: python3 libreto/demonio_negro.py shell/assets/cat/keyboard/demonio_negro [estado…]

idle/1 y teclear/1-2 son los originales y no se tocan; de ellos salen las piezas.
Idea: un demonio con mala leche. Se hace el santo hasta que se le quema el halo,
sale del infierno y vuelve a él, trama algo con un pentagrama y muerde si lo tocan.
"""
import math
from pathlib import Path
from gatolib import salto, vuelta, capas_patas, BAJO, C, G, Gato, Original, P, aplasta, capas, dentro, espejo, estrella, llamas, mano, nota, silueta

A = Path(__file__).parents[1]/'shell/assets/cat/keyboard/demonio_negro'
O, T, U = Original(A/'idle/1.svg'), Original(A/'teclear/1.svg'), Original(A/'teclear/2.svg')
K = '#07030a'; AURA, ROJO, CORAL, HUESO, ORO, PELO = '#E3183A', '#FF2E4A', '#FF6A5A', '#FFF2CF', '#FFC23D', '#40364A'
GL = '''<radialGradient id="in"><stop offset="0" stop-color="#FF6A2E" stop-opacity=".9"/><stop offset=".5" stop-color="#E3183A" stop-opacity=".5"/><stop offset="1" stop-color="#E3183A" stop-opacity="0"/></radialGradient></defs>'''

def aura(d): return silueta(d, AURA, 7)+d            # el filo rojo que llevan los originales
def brasa(x, y, r, ry=None): return C(x, y, r, ry or r, 'url(#in)')
def fuego(l, w=9): return aura(llamas(l, K, w, ('#E3183A', '#FF7A2E', '#FFE27A')))
def hoguera(i, h, xs=(40, 86, 132, 181, 230, 276, 322), ancho=30, y=216):
    """Una fila de llamas; ``i`` alterna cuáles suben."""
    return fuego([(x, y, ancho, h*(1+.16*(-1)**(i+j)), 9*(-1)**(i+j)) for j, x in enumerate(xs)])
def pentagrama(x, y, r, giro, achata=1, s=ROJO):
    p = [(r*math.sin(math.radians(giro+144*i)), -r*math.cos(math.radians(giro+144*i))) for i in range(5)]
    d = ['M'+' L'.join(f'{a:.1f} {b:.1f}' for a, b in p)+' Z', f'M{-r} 0 A{r} {r} 0 1 0 {r} 0 A{r} {r} 0 1 0 {-r} 0 Z']
    return G(f'translate({x} {y}) scale(1 {achata})', capas(d, [(K, 17), (s, 9), ('#FFC9A8', 3.5)]))
def humo(x, y, s=1): return G(f'translate({x} {y}) scale({s})', capas('M0 18 C-14 8 12 0 0 -10 C-10 -20 10 -26 2 -36', [(K, 15), ('#8D8198', 8)]))

class DemonioNegro(Gato):
    defs, marco, cx = O.defs.replace('</defs>', GL), O.marco, 160
    borde, color1, color2, alza = K, ORO, ROJO, 34

    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    # ---- piezas
    def cola(self, v): return G(f'rotate({v*7:.1f} 290 200)', O('13-15'))
    def cuerpo(self): return O('16')
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', O('18-21' if lado < 0 else '22-25'))
    def palma(self, lado, alza, giro):
        x = 52 if lado < 0 else 300
        brazo = P(f'M{x-25} {200-alza} V222 H{x+25} V{200-alza}', '#2A1019', K, 9) if alza > 6 else ''
        costura = P(f'M{x-21} {202-alza} H{x+21} V222 H{x-21} Z', '#2A1019') if alza > 6 else ''      # tapa la base de la palma original
        return G(f'rotate({giro} {x} 214)', brazo, G(f'translate({x-(44 if lado < 0 else 302)} {-alza})', (U if lado < 0 else T)('21')), costura)
    def ojos(self, tipo, mira=(0, 0)):
        mx, my = mira
        if tipo in ('feliz', 'cerrado'):
            d = 'M80 126 C86 94 116 96 136 124' if tipo == 'feliz' else 'M80 104 C88 128 122 134 136 118'
            d = capas(d, [(K, 18), (ROJO, 8)]); return d+espejo(d, 160)
        if tipo == 'grande': return ''.join(C(x, 112, 29, 30, K)+C(x, 112, 23, 24, CORAL)+C(x+mx, 112+my, 14, 16, K)+C(x+mx-5, 105+my, 6, 6, '#fff')+C(x+mx+6, 118+my, 3, 3, '#fff') for x in (110, 210))
        if tipo == 'calma': f, d, c, ry = 'M-30 -10 C-14 -10 10 -4 27 10 C24 26 4 30 -12 24 C-26 18 -34 4 -30 -10 Z', 'M-23 0 C-8 0 8 5 20 12 C12 21 -2 22 -11 18 C-19 14 -23 8 -23 0 Z', '#E8162F', 8
        else: f, d, c, ry = 'M-34 -24 C-16 -18 12 -10 29 4 C32 26 8 36 -12 30 C-32 24 -40 -2 -34 -24 Z', 'M-26 -11 C-10 -8 8 -2 21 8 C19 22 4 27 -9 23 C-22 18 -29 4 -26 -11 Z', CORAL if tipo == 'fuego' else '#FF2E3E', 11
        return ''.join(G(t, P(f, K, K, 6), P(d, c), C(-2+s*mx, 9+my, 4.2, ry, K)) for t, s in (('translate(108 110)', 1), ('translate(212 110) scale(-1 1)', -1)))
    def boca(self, t):
        sonrisa = 'M88 150 C116 160 204 160 232 150 C234 180 204 194 160 194 C116 194 86 180 88 150 Z'
        dientes = P(sonrisa, HUESO, K, 8)+P('M108 157 L114 182 M132 161 L135 190 M160 162 V193 M188 161 L185 190 M212 157 L206 182 M94 172 C130 182 190 182 226 172', s=K, w=5)
        if t == 'dientes': return dientes
        if t == 'trapo': return dientes+G('translate(112 178) rotate(12)', P('M-22 -8 L20 -6 L24 24 L12 18 L4 34 L-8 20 L-20 30 Z', '#7C8CFF', K, 7))
        if t == 'abierta': return T('20.13-18')
        if t == 'fuego': return U('20.13-17')
        if t == 'feliz': return P('M106 156 C122 176 198 176 214 156', s=K, w=8)+P('M116 166 L123 186 L134 171 Z M186 171 L197 186 L204 166 Z', HUESO, K, 5)
        if t == 'o': return C(160, 170, 12, 11, '#3A0320', K, 7)
        if t == 'fauces':
            return (P('M62 142 C96 126 224 126 258 142 C274 196 226 224 160 224 C94 224 46 196 62 142 Z', '#3A0320', K, 10)+C(160, 200, 48, 20, '#FF1F47')+C(160, 204, 28, 11, '#FF8C8C')+
                P('M74 143 L88 188 L108 138 Z M212 138 L232 188 L246 143 Z M116 136 L127 160 L140 134 Z M180 134 L193 160 L204 136 Z', HUESO, K, 6)+P('M86 206 L96 170 L114 214 Z M206 214 L224 170 L234 206 Z', HUESO, K, 6))
        return O('17.12-13')
    def cabeza(self, ojo, boca, mira, rubor):
        arde = ojo in ('abierto', 'fuego')
        return G(O.t('17'), O('17.0-5'), T('20.6-7') if arde else O('17.6'), self.ojos(ojo, mira), U('20.18-19') if ojo == 'fuego' else '', O('17.9-11') if boca != 'fauces' else O('17.9'), self.boca(boca))
    def figura(self, **p): return aura(super().figura(**p))
    def hablando(self):                 # le arde la boca al abrirla; al final escupe fuego
        q = lambda ojo, boca, **p: self.figura(ojo=ojo, boca=boca, izq=None, der=None, **p)
        return self.dichos(q('calma', 'w'), q('calma', 'o'), q('calma', 'abierta', giro=2), q('calma', 'feliz', giro=-2), q('calma', 'dientes'), q('fuego', 'fuego', y=-9))
    def caras(self): return self.figura(ojo='abierto', boca='abierta', izq=None, der=None), self.figura(ojo='fuego', boca='fuego', izq=None, der=None)
    def patas(self): return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), *self.caras(), lambda l: aura(self.apoyada(l)), lambda l: aura(self.arriba(l)))
    def garras(self, i):
        """Se frota las patas delante de la barbilla."""
        s = 1-2*salto(i); return aura(G(f'translate(104 {14+6*s})', O('18-21'))+G(f'translate(-74 {14-6*s})', O('22-25')))

    # ---- estados
    def idle(self):                     # mira que no haya nadie, se hace el santo y se le quema el halo
        def halo(x, y, g, c=ORO): return G(f'rotate({g} {x} {y})', C(x, y, 46, 13, 'none', K, 19)+C(x, y, 46, 13, 'none', c, 9))
        return {2: self.cuadro(mira=(-9, 0), cola=.5), 3: self.cuadro(mira=(9, 0), cola=-.5),
            4: self.cuadro(halo(159, -20, 0), estrella(84, -26, 12, ORO), estrella(236, -34, 14, HUESO), ojo='grande', boca='o', mira=(0, -5), cola=.3),
            5: self.cuadro(halo(159, -14, 0), estrella(74, -38, 14, HUESO), estrella(244, -24, 11, ORO), ojo='feliz', boca='feliz', giro=-3, cola=.8),
            6: self.cuadro(fuego([(128, -8, 13, 34, -5), (160, -14, 16, 50, 6), (194, -4, 13, 36, 5)], 7), halo(161, -6, 14, '#FF7A2E'), ojo='abierto', boca='dientes', giro=3, cola=-.5),
            7: self.cuadro(fuego([(140, 6, 12, 26, 6), (182, 8, 12, 30, -6)], 7), ojo='fuego', boca='fuego', y=4, cola=1), 8: self.cuadro(humo(160, 0, 1.1), ojo='calma', cola=.3)}
    def _infierno(self, baja, i, h, *delante, atras='', **p):
        """El gato a medio salir del suelo: ``baja`` es lo hundido que está."""
        return self.svg(brasa(181, 200, 190, 120), atras, hoguera(i, h), G(f'translate(0 {baja})', self.figura(**p)), hoguera(i+1, h*.36, (62, 122, 181, 240, 300), 20), *delante)
    def saludar(self):                  # ocho cuadros: sale del infierno una vez y saluda enseñando las garras (2,2 s)
        h = lambda g, **p: self.cuadro(izq=(self.alza, g), giro=(g-5)/4, cola=(g-5)/20, atras=brasa(181, 205, 185, 70), **p)
        return [self.svg(brasa(181, 176, 170, 90), pentagrama(181, 176, 128, 0, .24)), self.svg(brasa(181, 170, 185, 140), pentagrama(181, 184, 140, 36, .2), hoguera(0, 120, (90, 135, 181, 227, 272))),
            self._infierno(112, 1, 190, ojo='fuego'), self._infierno(40, 0, 150, ojo='fuego', boca='fuego', cola=1),
            h(-7, ojo='abierto', boca='abierta'), h(17, ojo='abierto', boca='dientes'), h(-7, ojo='abierto', boca='dientes'), h(17, ojo='feliz', boca='dientes')]
    def despedir(self):                 # se ríe, se hunde en las llamas y quedan sus ojos en la oscuridad
        ojos = lambda y, k, ry: ''.join(G(f'translate({x} {y}) scale({s*k} {k})', P('M-26 -11 C-10 -8 8 -2 21 8 C19 22 4 27 -9 23 C-22 18 -29 4 -26 -11 Z', '#FF2E3E', AURA, 6), C(-2, 9, 4.5, ry, K)) for x, s in ((126, 1), (236, -1)))
        return [self.cuadro(ojo='abierto', boca='dientes', izq=(self.alza, -7), giro=-2), self.cuadro(ojo='feliz', boca='fuego', izq=(self.alza, 17), giro=3, cola=1, atras=brasa(181, 205, 185, 90)),
            self._infierno(14, 0, 130, ojo='fuego', boca='fuego', izq=(self.alza, -7)), self._infierno(72, 1, 200, ojo='fuego', boca='dientes', izq=(self.alza, 14)),
            self._infierno(150, 0, 170, ojo='cerrado', izq=(self.alza+34, -4)), self.svg(brasa(181, 200, 185, 110), ojos(100, 1.25, 11), hoguera(1, 74, ancho=24)),
            self.svg(brasa(181, 204, 170, 60), ojos(110, 1.15, 11), pentagrama(181, 182, 126, 0, .2), fuego([(66, 200, 11, 28, 4), (296, 200, 11, 28, -4)], 7))]
    def pensar(self):                   # bucle: trama algo frotándose las garras mientras gira el pentagrama
        def q(i):                       # la estrella tiene cinco puntas: con 72° enlaza
            m = math.tau*i/8
            return self.svg(brasa(181, -18, 88, 50), self.figura(ojo='cerrado' if int(i) == 5 else 'calma', boca='feliz', mira=(9*math.cos(m), 0), giro=2.5*math.sin(m), y=-4, izq=None, der=None, cola=math.sin(m)), self.garras(i),
                pentagrama(181, -19, 41, i*9))
        return vuelta(q)
    def caricia(self):                  # seis cuadros, una sola vez: avisa, se lanza y se queda con un trozo de manga
        m = lambda x, y, g=-90, piel='#FFD0A6': mano(x, y, piel, borde=K, giro=g)
        chasquido = capas(['M30 96 L12 74 M60 84 L54 56 M16 128 L-6 122'], [(K, 15), (HUESO, 7)])
        colmillos = P('M62 146 L74 178 L90 150 Z M98 150 L106 172 L118 152 Z', HUESO, K, 6)
        return [self.cuadro(m(56, 112), mira=(-9, 2), cola=.3), self.cuadro(m(60, 116), ojo='abierto', mira=(-10, 2), giro=3, x=5, cola=-1),
            self.cuadro(m(26, 118), ojo='fuego', boca='fauces', mira=(-8, 4), giro=-7, x=6, y=-16, cola=1, atras=brasa(170, 110, 185, 150)),
            self.cuadro(capas('M-60 176 H92', [(K, 44), ('#7C8CFF', 32)]), colmillos, chasquido, ojo='cerrado', boca='dientes', giro=-9, x=-8, y=6, izq=None, cola=-1),
            self.cuadro(m(14, 74, -70, '#FF8A7A'), estrella(70, 14, 24, ORO, K, 6), estrella(26, -14, 18, HUESO, K, 6), ojo='abierto', boca='trapo', mira=(-9, -3), giro=4, x=6, cola=1),
            self.cuadro(ojo='feliz', boca='trapo', giro=-2, cola=.5)]
    def caminar(self):                  # de cuerpo entero, con alas de murciélago y dejando huellas de fuego
        def q(i):
            f = i/8*math.tau; v = math.sin(f); bota = -5*abs(v)
            def pierna(x, fase):
                a = f+fase; px = x+27*math.cos(a); y = 190-max(0, -math.sin(a))*17      # en el aire va hacia delante; apoyada, hacia atrás
                return f'M{x} {146+bota:.0f} Q{x+(px-x)*.3+7:.0f} {(146+y)/2:.0f} {px:.0f} {y:.0f} h9'
            lejos = [pierna(118, math.pi), pierna(210, math.pi*1.5)]; cerca = [pierna(100, 0), pierna(192, math.pi*.5)]
            lomo = f'M98 {132+bota:.0f} C130 {126+bota:.0f} 170 {126+bota:.0f} 204 {132+bota:.0f}'; cx, cy = 50+v*9, 62+bota
            cola = f'M92 {128+bota:.0f} C56 {126+bota:.0f} {42+v*7:.0f} {100+bota:.0f} {cx:.0f} {cy:.0f}'
            def ala(lejana): return G(f'translate({158 if lejana else 140} {112+bota:.0f}) rotate({-6*v:.0f}) scale({.8 if lejana else 1} {(.85+.45*v)*(.85 if lejana else 1):.2f})',
                P('M10 8 C14 -30 -6 -74 -52 -92 C-44 -72 -46 -58 -62 -40 C-44 -46 -32 -38 -30 -20 C-20 -28 -6 -18 10 8 Z', '#4A1670' if lejana else 'url(#w)', K, 8)+('' if lejana else P('M4 -2 C0 -36 -20 -66 -44 -84 M0 0 C-6 -20 -16 -32 -34 -38', s=K, w=4)))
            def cuero(ds, c): return ''.join(P(d, s=col, w=w+e) for col, e in ((K, 17), (c, 0)) for d, w in ds)
            punta = G(f'translate({cx:.0f} {cy-8:.0f}) rotate({v*16-10:.0f}) scale(.8)', O('15.0-1'))
            cab = G(f'translate(222 {84+bota*1.4:.1f}) rotate({3*v:.1f}) scale(.6) translate(-159 -112)', self.cabeza('abierto', 'dientes' if i % 4 < 2 else 'abierta', (6, 0), False))
            huellas = fuego([(x, 210, 6+x/14, 14+x*.42+5-10*salto(i+j), 5-10*salto(i+j)) for j, x in enumerate((k*54-i*13.5) % 216-30 for k in range(4)) if 6 < x < 104], 7)
            return self.svg(huellas, aura(ala(True)+cuero([(d, 13) for d in lejos], '#1E1524')+cuero([(cola, 8)]+[(d, 14) for d in cerca]+[(lomo, 44)], PELO)+punta+ala(False)+cab))
        return vuelta(q)
    def bailar(self):                   # concierto: cabezazos, cuernos con la pata y fuego en el escenario
        def cuernos(lado, y, g):        # la pata haciendo los cuernos
            x = 181+lado*137
            brazo = capas(f'M{x} {y} L{x-lado*6} 216', [(K, 40), ('#352C3B', 24)])
            dedos = capas([f'M{x-19} {y} L{x-24} {y-46}', f'M{x+19} {y} L{x+24} {y-46}'], [(K, 26), ('#584E62', 12)])
            return G(f'rotate({g} {x} 214)', brazo, dedos, *[P(f'M{x+s*24-7} {y-48} L{x+s*26} {y-68} L{x+s*24+7} {y-48} Z', HUESO, K, 5) for s in (-1, 1)], C(x, y, 30, 27, '#584E62', K, 9), C(x, y+6, 12, 9, ROJO), capas(f'M{x-9} {y-15} H{x+9}', [(K, 16), ('#584E62', 7)]))
        def q(i):
            golpe = i % 2 == 0; d = (1, 0, -1, 0)[i % 4]; fondo = brasa(181, 200, 190, 130) if golpe else ''
            pata = dict(izq=None if golpe and d < 0 else 0, der=None if golpe and d > 0 else 0)
            if not golpe: return self.svg(self.figura(ojo='cerrado', boca='dientes', y=20, giro=(-5, 5)[i//2 % 2], **pata), fuego([(x, 216, 13, 26, 4) for x in (12, 348)], 7))
            pyro = fuego([(x, 216, 24, h, v) for x, h, v in (((20, 235, 8), (58, 130, -8)) if d > 0 else ((342, 235, -8), (304, 130, 8)))])
            return self.svg(fondo, pyro, self.figura(ojo='fuego' if i < 4 else 'feliz', boca='fuego' if i < 4 else 'abierta', x=-d*4, y=-10, giro=d*8, cola=d, **pata), aura(cuernos(d, 92, d*3)), nota(150-d*50, -20, (ROJO, ORO)[i//4], K))
        return [q(i) for i in range(8)]

    def transformar(self):              # se envuelve en sus alas, como un murciélago, y las abre de golpe
        ala = lambda x, y, s, g, c='url(#w)': G(f'translate({x} {y}) rotate({g}) scale({s})', P('M10 8 C14 -30 -6 -74 -52 -92 C-44 -72 -46 -58 -62 -40 C-44 -46 -32 -38 -30 -20 C-20 -28 -6 -18 10 8 Z', c, K, 7), P('M4 -2 C0 -36 -20 -66 -44 -84 M0 0 C-6 -20 -16 -32 -34 -38', s=K, w=4))
        dos = lambda *a: ala(*a)+espejo(ala(*a), 172)
        # un ala cruzada sobre la otra, con el garfio de cada una asomando por el hombro
        media = P('M170 26 C142 20 116 34 104 62 L84 34 L88 82 C78 122 84 164 104 216 L124 192 L146 216 L166 190 L196 214 C214 160 214 70 170 26 Z', '#5A1F86', K, 9)+P('M104 62 C108 112 114 156 124 192 M104 62 C130 104 152 150 166 190', s='#8E46C4', w=5)
        cuernos = P('M132 40 L120 -22 L164 24 Z', '#40364A', K, 8); cuernos += espejo(cuernos, 172)
        ojos = P('M120 74 C138 74 156 84 164 98 C146 106 124 100 120 74 Z', ROJO, K, 7); ojos += espejo(ojos, 172)
        return [self.svg(aura(dos(96, 128, 1.34, -10)), self.figura(ojo='fuego', boca='dientes', y=4)),
            self.svg(brasa(172, 150, 180, 110), aura(cuernos+espejo(media, 172)+media+ojos)),
            self.svg(aura(ala(130, 120, 1.36, -30)+espejo(ala(130, 120, 1.36, -30), 164)), aplasta(1.04, .84, dentro(self.caminar()[0])))]
if __name__ == '__main__': DemonioNegro.principal()
