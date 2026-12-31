"""Dibuja los estados del gato mutante: python3 libreto/mutante.py shell/assets/cat/keyboard/mutante [estado…]

idle/1 y teclear/1-2 son los originales y no se tocan; de ellos salen las piezas.
Idea: un accidente de laboratorio con muy buen humor. Cada parte va por libre: la cola
tiene cabeza y opina, el ojo se cae, el tentáculo decide y el cerebro contagia.
"""
import math
from pathlib import Path
from gatolib import salto, vuelta, C, G, Gato, Original, P, capas, corazon, linea, mano, nota

A = Path(__file__).parents[1]/'shell/assets/cat/keyboard/mutante'
O, T, U = Original(A/'idle/1.svg'), Original(A/'teclear/1.svg'), Original(A/'teclear/2.svg')
K, PIEL, TENT, VERDE, LIMA, IRIS = '#1c0a1e', '#FFA3A8', '#7C5CF0', '#5CE6A8', '#B7F06A', '#D946EF'

def ventosas(l): return ''.join(C(x, y, 7, 7, '#F5B8FF', K, 5) for x, y in l)
def globo(x, y, r=36, mira=(0, 0), g=0):        # el ojo grande, suelto
    return C(x, y, r, r, '#FFF6C9', K, 9)+P(f'M{x-r*.8:.0f} {y+r*.4:.0f} l{r*.3:.0f} {-r*.15:.0f} M{x+r*.5:.0f} {y-r*.6:.0f} l{r*.12:.0f} {-r*.2:.0f}', s='#FF3D5E', w=4)+C(x+mira[0], y+mira[1], r*.58, r*.58, IRIS)+G(f'rotate({g} {x+mira[0]} {y+mira[1]})', C(x+mira[0], y+mira[1], r*.4, r*.17, K))+C(x+mira[0]-r*.22, y+mira[1]-r*.3, 5, 5, '#fff')
def baba(i, *l): return ''.join(C(x, y-(i*k) % 60, r, r, LIMA, K, 5) for x, y, r, k in l)
def charco(w, x=180): return P(f'M{x-w} 210 C{x-w-14} 186 {x-w*.6:.0f} 186 {x-w*.45:.0f} 192 C{x-w*.2:.0f} 178 {x+w*.2:.0f} 180 {x+w*.4:.0f} 190 C{x+w*.6:.0f} 184 {x+w+16} 188 {x+w} 210 Z', LIMA, K, 8)
def rayo(x, y, s, g): return G(f'translate({x} {y}) rotate({g}) scale({s})', capas('M0 0 L9 -16 L-7 -24 L4 -44', [(K, 17), ('#F4FF8A', 7)]))

class Mutante(Gato):
    defs, marco, cx, borde, color1, color2 = O.defs, O.marco, 160, K, LIMA, '#F5B8FF'
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.gato(chicos=(0, 1, 0), mirac=(-3, 8))
    def cuerpo(self): return O('3')
    # ---- la cola, que es otro gato
    def cabecita(self, t='duerme', mira=(0, 0)):       # la cara, en su grupo: así la cabeza es la misma con todas
        ojos = lambda rx, ry: T('2.1-2')+C(-11+mira[0], -3+mira[1], rx, ry, K)+C(11+mira[0], -3+mira[1], rx, ry, K)
        return T('2.0')+G('', O('2.1-2') if t == 'duerme' else ojos(3.5, 4)+C(0, 14, 9, 10, '#8E0F3C', K, 5) if t == 'grita' else
            P('M-17 0 C-14 -8 -8 -8 -5 0 M5 0 C8 -8 14 -8 17 0', s=K, w=5)+P('M-9 9 C-6 20 7 20 10 9 Z', '#8E0F3C', K, 4) if t == 'feliz' else ojos(4, 4.5)+P('M-5 14 H6', s=K, w=5))
    def cola(self, t='duerme', v=0, mira=(0, 0), hasta=None, g=None, s=1):
        x, y = hasta or (314+v*6, 70); d = f'M280 200 C{336+v*3:.0f} 190 {330+v*4:.0f} 140 {(312+x)/2+v*3:.0f} 118 C{x-16:.0f} 102 {x-6:.0f} {y+18:.0f} {x:.0f} {y:.0f}'
        return capas(d, [(K, 31), ('#E0709A', 15)])+G(f'translate({x+1:.0f} {y-14:.0f}) rotate({14+v*12 if g is None else g:.0f}) scale({s})', self.cabecita(t, mira))
    def apoyada(self, lado, alza=0):
        if lado > 0: return O('31-35') if not alza else G(f'translate(0 {-alza})', O('31-35'))
        return G(f'translate(0 {-alza})' if alza else '', O('29-30'))
    def tentaculo(self, v=0, alza=0):          # levantado, saludando
        x, y = 304+v*8, 108-alza; d = f'M270 214 C{322} 208 {334-v*16:.0f} {168-alza*.4:.0f} {316} {140-alza*.7:.0f} C{304+v*8:.0f} {122-alza*.8:.0f} {x-6:.0f} {y+4:.0f} {x+v*16:.0f} {y-14:.0f}'
        return linea(d, TENT, K, 27, 17)+ventosas([(300, 202), (318, 176-alza*.35), (312+v*3, 142-alza*.7)])
    def palma(self, lado, alza, giro):
        return G(f'translate(8 0) rotate({max(giro, -4)} 44 214)', P(f'M19 {205-alza} V222 H69 V{205-alza}', '#C74C8C', K, 9) if alza > 4 else '', G(f'translate(0 {-alza})', U('5')))
    def testa(self, ojo='calma', boca='w', mira=(0, 0), ceb=(1, 1), chicos=(0, 0, 0), mirac=None):
        """``chicos``: 1 = ese ojo pequeño está cerrado. ``ceb``: escala del cerebro."""
        r = G(f'translate(148 78) scale({ceb[0]:.2f} {ceb[1]:.2f}) translate(-148 -78)' if ceb != (1, 1) else '', O('4'))+O('5-11')
        if ojo == 'calma': r += O('12-17')
        elif ojo in ('feliz', 'cerrado'): r += capas('M72 124 C82 88 130 88 140 124' if ojo == 'feliz' else 'M72 110 C82 136 130 136 140 110', [(K, 12)])
        elif ojo == 'hueco': r += C(106, 116, 33, 33, '#5B0B36', K, 9)+C(106, 120, 20, 20, '#2A0620')
        else: r += globo(106, 116, 36, mira, -14)
        mc = mirac or mira
        for (x, y, q), c in zip(((180, 104, 17), (214, 98, 14), (204, 126, 14)), chicos):
            r += C(x, y, q, q, '#F08AA0', K, 7)+P(f'M{x-q+4} {y} H{x+q-4}', s=K, w=5) if c else C(x, y, q, q, '#fff', K, 7)+C(x+mc[0]*.5, y+mc[1]*.5, 5.5, 5.5, K)
        r += O('24-25')
        return r+{'w': O('26-28'), 'dientes': T('4.23-25'), 'abierta': U('4.23-27'), 'o': C(158, 172, 15, 15, '#5B0B36', K, 8), 'cierra': O('26-27')}[boca]
    def gato(self, x=0, y=0, giro=0, pi=0, tent=None, cola=None, medio='', **p):
        izq = '' if pi is None else self.palma(-1, *pi) if isinstance(pi, tuple) else self.apoyada(-1, pi)
        der = self.apoyada(1) if tent is None else '' if tent is False else self.tentaculo(*tent)
        return ('' if cola is False else self.cola(**(cola or {})))+G(f'translate({x*.5:g} {max(y, 0):g})', self.cuerpo())+medio+G(f'translate({x:g} {y:g}) rotate({giro:g} 160 200)', self.testa(**p))+izq+der

    # ---- teclear por capas: a la derecha, el tentáculo
    def hablando(self):                 # hablan los dos: cuando él calla, sigue la cabecita de la cola; al final, a la vez
        q = lambda boca, t='mira', v=0, **p: self.gato(pi=None, tent=False, boca=boca, cola=dict(t=t, v=v), chicos=p.pop('chicos', (0, 1, 0)), mirac=(-3, 8), **p)
        return self.dichos(q('w', 'duerme'), q('o', giro=-2), q('cierra', 'grita', .6), q('abierta', giro=2, v=-.3), q('dientes', 'feliz', .3), q('cierra', 'grita', -.5, chicos=(1, 0, 0)), q('abierta', 'grita', .9, ojo='abierto', chicos=(0, 0, 0), ceb=(.95, 1.2), y=-8))
    def caras(self):
        q = lambda t, **p: self.gato(pi=None, tent=False, cola=dict(t=t, v=.3, mira=(-3, 3)), **p)
        return q('mira', ojo='abierto', boca='dientes', mira=(6, 5)), q('grita', ojo='abierto', boca='abierta', mira=(-6, 5))
    def arriba(self, lado): return self.palma(-1, 100, 0)+P('M31 106 H73 V218 H31 Z', '#C74C8C') if lado < 0 else linea('M296 330 V196 C296 158 334 164 334 132 C334 104 298 104 300 130', TENT, K, 25, 17)+ventosas([(296, 236), (297, 204), (307, 174), (328, 152), (332, 126), (314, 112)])

    # ---- estados
    def idle(self):                     # se le cae el ojo, la cola lo ve y se escandaliza
        def cuelga(x, y, mira, g): return linea(f'M106 120 C104 150 {x+6} {y-60} {x} {y-20}', '#FF6A86', K, 7, 9)+globo(x, y, 31, mira, g)
        c = lambda t, v=0, m=(0, 0): dict(t=t, v=v, mira=m)
        return {2: self.svg(self.gato(ojo='abierto', boca='cierra', mira=(8, 5), cola=c('duerme', .3))), 3: self.svg(self.gato(ojo='hueco', boca='o', cola=c('mira', -.4, (-3, 2)), mirac=(-9, 9)), cuelga(98, 172, (0, 9), 0)),
            4: self.svg(self.gato(ojo='hueco', boca='o', cola=c('grita', -1.4, (-3, 2)), mirac=(-9, 9)), cuelga(70, 160, (9, -6), 30)), 5: self.svg(self.gato(ojo='hueco', boca='dientes', cola=c('grita', .8, (-3, 2)), mirac=(-3, 9), giro=2), cuelga(128, 166, (-9, -6), -20)),
            6: self.svg(self.gato(ojo='abierto', boca='cierra', pi=None, cola=c('mira', 0, (-3, 0)), giro=3, chicos=(1, 1, 1)), G('translate(42 -58)', P('M13 206 V290 H75 V206', '#D4588A', K, 9), O('29'), P('M18 208 H70', s='#C74C8C', w=9), O('30'))), 7: self.svg(self.gato(ojo='feliz', boca='w', cola=c('duerme', .4)))}
    def saludar(self):                  # ocho cuadros: la cola se asoma primero, mira y lo llama a gritos
        def peri(y, t, m, g, *c): return self.svg(capas(f'M190 220 C{176} {y+110} {204} {y+70} 190 {y+22}', [(K, 45), ('#E0709A', 25)]), G(f'translate(190 {y}) rotate({g}) scale(1.75)', self.cabecita(t, m)), *c)
        gritos = lambda s: ''.join(capas(f'M{190+s*a} {b} l{s*c} {d}', [(K, 17), ('#fff', 8)]) for a, b, c, d in ((66, 34, 24, -8), (66, 58, 26, 6), (60, 10, 20, -18)))
        h = lambda i, **p: self.svg(self.gato(pi=(16, (-7, 17)[i % 2]), tent=((-1, 1)[i % 2], 20), giro=(-3, 3)[i % 2], cola=dict(t='feliz', v=(1, -1)[i % 2]), **p), baba(i, (20, 40, 7, 14), (250, -10, 6, 9)))
        return [peri(140, 'mira', (-5, 0), -8), peri(66, 'mira', (5, 0), 10), peri(56, 'grita', (3, 3), 0, gritos(1), gritos(-1)),
            self.svg(self.cola('feliz', .5), G('translate(0 74)', self.gato(cola=False, pi=None, tent=False, ojo='abierto', boca='abierta', giro=-5, mira=(0, -8))), self.tentaculo(-1, 30)),
            h(0, ojo='abierto', boca='dientes'), h(1, ojo='abierto', boca='abierta', mira=(-6, 0)), h(2, ojo='feliz', boca='abierta'), h(3, ojo='feliz', boca='abierta')]
    def despedir(self):                 # su propio tentáculo se lo lleva a rastras… y se olvidan el ojo
        def abrazo(y): d = f'M330 230 C356 {y+70} 330 {y+6} 250 {y+2} C170 {y-2} 90 {y+6} 28 {y+40}'; return linea(d, TENT, K, 34, 18)+ventosas([(300, y+22), (246, y+3), (186, y+2), (126, y+9), (74, y+22)])
        grita = lambda y, v=0: self.cola('grita', v, (0, 2), (300+v*8, y), 0, 1.2)
        return [self.svg(self.gato(pi=(16, -7), ojo='abierto', cola=dict(t='feliz', v=-1))), self.svg(self.gato(pi=(16, 17), ojo='feliz', boca='abierta', cola=dict(t='feliz', v=1), tent=(-1, 20))),
            self.svg(self.gato(ojo='abierto', boca='o', mira=(8, 6), tent=False, pi=16, cola=dict(t='grita')), abrazo(126)), self.svg(self.cola('grita', -1), G('translate(0 78)', self.gato(ojo='abierto', boca='o', mira=(0, -12), giro=-9, tent=False, pi=None, cola=False)), abrazo(168), charco(170)),
            self.svg(grita(96, -1), globo(120, 30, 36, (6, 8), 20), linea('M108 66 C100 84 112 96 104 114', '#FF6A86', K, 7, 9), charco(160)), self.svg(G('translate(0 70)', self.cola('grita', 0, (-4, 0), (300, 110), -14, 1.1)), globo(140, 120, 38, (12, 4), 0), charco(150)),
            self.svg(charco(120), globo(180, 150, 46, (0, 0), 0), C(252, 200, 9, 7, '#E9FFC0', K, 5), C(108, 198, 7, 6, '#E9FFC0', K, 5))]
    def pensar(self):                   # bucle: el cerebro late, suelta chispas y los ojos parpadean en ola
        def q(i):
            m = math.tau*i/8; k = 1.1+.17*math.sin(m*2); ch = [0, 0, 0]
            if int(i) % 2 == 0: ch[int(i)//2 % 3] = 1 if i < 6 else 0
            r = ((rayo(94, 12, 1, -30), rayo(206, 10, 1, 34)), (rayo(148, -8, .8, 0),), (rayo(70, 34, .9, -58), rayo(180, 0, .95, 16)), (rayo(118, 0, .95, -14), rayo(228, 30, .9, 60)))[int(i) % 4]
            burb = ''.join(C(x, 150-((i*22.5+o) % 180), s, s, LIMA, K, 5) for x, o, s in ((22, 0, 9), (12, 90, 6), (276, 45, 7)))
            return self.svg(burb, *r, self.gato(ojo='cerrado' if int(i) == 6 else 'abierto', boca='cierra' if i % 4 < 2 else 'w', ceb=(k*.98, k*1.05), mira=(9*math.cos(m), -9+3*math.sin(m)), mirac=(-9*math.cos(m), 7*math.sin(m)), chicos=ch, y=8, cola=dict(t='duerme' if i < 2 else 'mira', v=.6*math.sin(m), mira=(-3, -3*math.sin(m)))))
        return vuelta(q)
    def caricia(self):                  # seis cuadros: acariciarle el cerebro se pega
        m = lambda x, y, p='#FFD0A6': mano(x, y, p, '#F2F4FA', K)
        def rara(x, y, *c): return G('', linea(f'M{x+34} {y-18} C{x+62} {y-24} {x+60} {y+14} {x+84} {y+2}', TENT, K, 13, 10)+m(x, y, VERDE)+globo(x, y-24, 15, (0, 3), 0)+''.join(c))
        moco = lambda x, y0, y1: ''.join(linea(f'M{x+a} {y0} Q{x+a*1.2:.0f} {(y0+y1)/2:.0f} {x+a*1.6:.0f} {y1}', LIMA, K, 7, 8) for a in (-20, 0, 20))
        salpica = ''.join(C(x, y, r, r, LIMA, K, 6) for x, y, r in ((48, 20, 9), (74, -8, 7), (226, -6, 8), (250, 20, 10)))
        return [self.svg(self.gato(ojo='abierto', boca='cierra', mira=(4, -12)), m(148, -26)), self.svg(self.gato(ojo='cerrado', boca='w', ceb=(1.2, .55), y=4, chicos=(1, 1, 1), cola=dict(t='mira', v=-.5, mira=(-4, 0))), m(148, 34), salpica),
            self.svg(moco(148, 4, 44), self.gato(ojo='abierto', boca='o', mira=(4, -12), ceb=(.95, 1.12), cola=dict(t='mira', mira=(-4, -2))), m(150, -14, '#A9E08A')), self.svg(self.gato(ojo='abierto', boca='o', mira=(6, -12), cola=dict(t='grita', v=1, mira=(-4, -2))), rara(150, -4)),
            self.svg(self.gato(ojo='feliz', boca='abierta', ceb=(1.12, .75), y=4, giro=-3, cola=dict(t='mira', v=-.4, mira=(-4, 0))), rara(146, 28)), self.svg(self.gato(ojo='feliz', boca='abierta', cola=dict(t='feliz', v=.6)), *[corazon(x, y, s, LIMA, K, 7) for x, y, s in ((40, 6, 1.3), (150, -34, 1.1), (262, -10, 1.3))])]
    def caminar(self):                  # sobre tentáculos, como un pulpo, dejando un rastro de baba
        def q(i):
            f = math.tau*i/8; b = 5*math.sin(2*f)
            def pie(x, k, lejos):
                a = f+k; px = x+(x-170)*.34+20*math.cos(a); py = 196-max(0, -math.sin(a))*20; w = 14 if lejos else 20
                d = f'M{x} {128+b:.0f} C{x+(x-170)*.5-10*math.cos(a):.0f} {150+b:.0f} {px-16+10*math.sin(a):.0f} {168+b*.5:.0f} {px:.0f} {py:.0f} q9 5 16 -5'
                return linea(d, '#5638B8' if lejos else TENT, K, w, 14)+('' if lejos else ventosas([((x+px)/2+(x-170)*.16, (128+py)/2+8)]))
            rastro = ''.join(C(x, 204, 15 if k % 2 else 9, 5, LIMA, K, 4) for k in range(8) for x in [k*45-i*11.25-20] if x < 110)
            cola = linea(f'M108 {116+b:.0f} C66 {120+b:.0f} {48+6*math.sin(f):.0f} {90+b:.0f} {56+8*math.sin(f):.0f} {52+b:.0f}', '#E0709A', K, 13, 13)+G(f'translate({57+8*math.sin(f):.0f} {38+b:.0f}) rotate({-10+8*math.sin(f):.0f}) scale(.95)', self.cabecita('mira' if i < 5 else 'grita', (-4, 0)))
            cuerpo = P(f'M96 {138+b:.0f} C92 {92+b:.0f} 236 {88+b:.0f} 244 {138+b:.0f} C226 {152+b:.0f} 112 {152+b:.0f} 96 {138+b:.0f} Z', 'url(#b)', K, 9)
            cab = G(f'translate(212 {72+b*1.4:.1f}) rotate({3*math.sin(f):.1f}) scale(.62) translate(-158 -112)', self.testa('abierto', 'w' if i % 4 < 2 else 'dientes', (10, 0), (1, 1+.12*math.sin(2*f))))
            return self.svg(rastro, cola, pie(138, 1, True), pie(206, 4, True), cuerpo, pie(116, 0, False), pie(170, 2.1, False), pie(226, 4.2, False), cab)
        return vuelta(q)
    def bailar(self):                   # dúo: la cola canta, él contesta, y cada ojo a lo suyo
        def micro(x, y, g): return G(f'translate({x} {y}) rotate({g})', P('M-7 8 L-5 44 H5 L7 8 Z', '#8D8198', K, 7), C(0, 0, 15, 16, '#EDEDF5', K, 7), P('M-9 -4 H9 M-9 5 H9', s=K, w=3))
        def q(i):
            golpe = i % 2 == 0; k = i//2; d = (1, -1, 1, -1)[k]; a = i*math.pi/4; o = (9*math.cos(a), 9*math.sin(a))
            if not golpe: return self.svg(self.gato(ojo='cerrado', boca='cierra', y=15, ceb=(1.16, .72), chicos=(1, 1, 1), giro=d*2, cola=dict(t='mira', hasta=(322, 104), mira=(-3, 0))))
            solo = k in (0, 2)              # en 0 y 2 canta la cola; en 1 y 3, él
            return self.svg(self.gato(ojo='abierto' if solo else 'feliz', boca='cierra' if solo else 'abierta', x=d*4-2, y=-8, giro=d*6, ceb=(.95, 1.25), mira=o, mirac=(-o[0], -o[1]), chicos=((0, 1, 0), (0, 0, 0), (1, 0, 0), (0, 0, 1))[k], pi=(18, -4) if solo else 0, tent=False,
                cola=dict(t='grita' if solo else 'feliz', hasta=(306, 26) if solo else (312, 66), g=-16 if solo else 20, s=1.35 if solo else 1.1)), 
                (linea('M276 212 C330 206 346 160 300 128', TENT, K, 24, 17)+ventosas([(312, 194), (326, 162)])+micro(286, 66, 12)+linea('M306 134 C292 126 286 112 292 100', TENT, K, 16, 14)) if solo else linea('M276 212 C340 214 330 176 262 184', TENT, K, 24, 17)+micro(216, 158, -52)+linea('M270 184 C256 192 240 190 236 178', TENT, K, 16, 14),
                nota(200 if solo else 26, -14, (LIMA, '#F5B8FF', '#5CE6A8', '#FFD23F')[k], K))
        return [q(i) for i in range(8)]

    def transformar(self):              # hierve, se queda en una masa llena de ojos y le brotan los tentáculos
        def masa(d, *c): return P(d, 'url(#b)', K, 10)+''.join(c)
        ojito = lambda x, y, r, a, b: C(x, y, r, r, '#fff', K, 7)+C(x+a, y+b, 5.5, 5.5, K)
        burbujas = lambda *l: ''.join(C(x, y, r, r, LIMA, K, 5) for x, y, r in l)
        sesos = lambda x, y, s, g: G(f'translate({x} {y}) rotate({g}) scale({s}) translate(-148 -60)', O('4'))
        boca = lambda x, y: P(f'M{x-34} {y} Q{x} {y+12} {x+34} {y} Q{x+28} {y+30} {x} {y+30} Q{x-28} {y+30} {x-34} {y} Z', '#8E0F3C', K, 7)+P(f'M{x-20} {y+5} l7 13 l8 -10 Z M{x+8} {y+8} l8 11 l6 -13 Z', '#fff')
        brote = lambda x, a, h: linea(f'M{x} 176 C{x+a*.4:.0f} {186} {x+a:.0f} {200-h} {x+a} {206-h} q{9 if a > 0 else -9} 6 {16 if a > 0 else -16} -5', TENT, K, 20, 14)
        uno = self.gato(ojo='abierto', boca='dientes', mira=(6, 4), ceb=(1.12, 1.3), y=4, cola=dict(t='grita', v=-.6))
        dos = masa('M34 210 C2 170 44 146 48 112 C54 66 104 78 130 50 C160 20 210 34 222 66 C262 58 304 84 292 124 C330 140 340 186 318 210 Z', sesos(166, 42, .8, 8), globo(104, 124, 33, (6, -4), 20), ojito(188, 92, 18, 4, -3), ojito(246, 122, 15, -3, 4), ojito(286, 172, 14, 3, 3), boca(184, 146))
        tres = brote(110, -52, 0)+brote(150, -20, 0)+brote(200, 22, 0)+brote(244, 54, 0)+masa('M70 150 C56 104 96 78 134 74 C160 44 232 40 262 78 C296 104 292 164 248 176 C200 190 92 192 70 150 Z', sesos(204, 52, .7, 4), globo(188, 104, 27, (7, 0), 0), ojito(236, 98, 14, 4, 0), ojito(262, 128, 12, 3, 0), ojito(112, 128, 12, 3, 0), boca(204, 136))
        cola = linea('M84 140 C50 136 38 110 48 78', '#E0709A', K, 13, 13)+G('translate(48 62) rotate(-10) scale(.95)', self.cabecita('grita'))
        return [self.svg(uno, burbujas((26, 96, 12), (52, 40, 9), (262, 10, 10))), self.svg(self.cola('grita', 1, s=.9), dos, burbujas((30, 86, 11), (70, 40, 8), (300, 40, 10))), self.svg(cola, tres, burbujas((318, 120, 9)))]
if __name__ == '__main__': Mutante.principal()
