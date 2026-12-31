"""Dibuja los estados del gato ciborg: python3 libreto/ciborg.py shell/assets/cat/keyboard/ciborg_svg [estado…]

idle/1 y teclear/1-2 son los originales y no se tocan; de ellos salen las piezas.
Idea: medio gato, medio máquina, y cada mitad va a lo suyo. La naranja duerme y se
asusta; la de metal arranca, escanea, calcula… y se funde haciendo el pulgar.
"""
import math
from pathlib import Path
from gatolib import salto, vuelta, C, G, Gato, Original, P, capas, linea, mano, nota

A = Path(__file__).parents[1]/'shell/assets/cat/keyboard/ciborg_svg'
O, T, U = Original(A/'idle/1.svg'), Original(A/'teclear/1.svg'), Original(A/'teclear/2.svg')
K, CIAN, ROJO, METAL, NAR, MAG = '#120C1E', '#3DF2FF', '#FF4D6A', '#97A5C2', '#F79A3E', '#FF4FC8'
DEFS = O.defs.replace('</defs>', '''<radialGradient id="ro"><stop offset="0" stop-color="#FF6A7E" stop-opacity=".95"/><stop offset=".5" stop-color="#FF2E4A" stop-opacity=".45"/><stop offset="1" stop-color="#FF2E4A" stop-opacity="0"/></radialGradient>
<radialGradient id="lv"><stop offset="0" stop-color="#FFB03A" stop-opacity=".9"/><stop offset=".5" stop-color="#FF5A1E" stop-opacity=".45"/><stop offset="1" stop-color="#FF5A1E" stop-opacity="0"/></radialGradient>
<linearGradient id="la" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFD65A"/><stop offset=".3" stop-color="#FF8A22"/><stop offset="1" stop-color="#D8321A"/></linearGradient></defs>''')

def halo(x, y, r, c='gl'): return C(x, y, r, r, f'url(#{c})')
def engranaje(x, y, r, giro, c, n=6):
    d = []
    for i in range(n):
        for a, k in ((-15, .76), (-10, 1), (10, 1), (15, .76)): g = math.radians(i*360/n+a); d.append(f'{k*r*math.sin(g):.1f} {-k*r*math.cos(g):.1f}')
    return G(f'translate({x} {y}) rotate({giro})', P('M'+' L'.join(d)+' Z', c, K, 8), *[C(r*.44*math.sin(t), -r*.44*math.cos(t), r*.13, r*.13, K) for t in (0, math.tau/3, 2*math.tau/3)], C(0, 0, r*.2, r*.2, '#EAF1FF', K, 5))
def pixel(x, y, s, c=MAG):              # corazón de píxeles, como en una pantalla
    d = ''.join(f'M{x+(i-3.5)*s:.1f} {y+(j-3)*s:.1f} h{s} v{s} h{-s} Z ' for j, f in enumerate(('.XX.XX.', 'XXXXXXX', 'XXXXXXX', '.XXXXX.', '..XXX..', '...X...')) for i, q in enumerate(f) if q == 'X')
    return P(d, K, K, 11)+P(d, c, c, 1)
def humo(x, y, s=1): return G(f'translate({x} {y}) scale({s})', capas(['M-16 0 h.1', 'M6 -10 h.1', 'M20 6 h.1'], [(K, 40), ('#DCE3F0', 26)]))
def chispa(x, y, s=1, g=0): return G(f'translate({x} {y}) rotate({g}) scale({s})', P('M-6 -26 L14 -26 L4 -6 L20 -6 L-12 28 L-3 4 L-18 4 Z', '#FFE45A', K, 7))

class Ciborg(Gato):
    cae = True                          # el saludo empieza con algo entero, que puede caer con la barra
    defs, marco, cx, borde, color1, color2, alza = DEFS, O.marco, 172, K, '#FFC24D', CIAN, 30
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.gato()
    def cola(self, v): return G(f'rotate({v*7:g} 296 196)', (T if abs(v) > .4 else O)('0-9'))
    def cuerpo(self): return O('10')
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', O('12-13' if lado < 0 else '14-17'))
    def palma(self, lado, alza, giro):
        x = 46 if lado < 0 else 306
        return G(f'rotate({giro} {x} 214)', P(f'M{x-24} {206-alza} V222 H{x+24} V{206-alza}', '#CE6828' if lado < 0 else '#55608A', K, 9) if alza > 4 else '', G(f'translate(0 {-alza})', U('12') if lado < 0 else T('12')))
    # ---- las dos mitades de la cara, cada una con su ojo
    def carne(self, t, mira=(0, 0)):
        if t == 'calma': return O('11.17-20')
        if t in ('dormido', 'feliz'): return capas('M80 108 C88 128 128 128 136 108' if t == 'dormido' else 'M80 122 C88 88 128 88 136 122', [(K, 11)])
        r = 27 if t != 'loco' else 31; e = C(108, 112, r, r, '#FFFBE0', K, 9)+C(108+mira[0], 112+mira[1], *((13, 14) if t != 'loco' else (8, 9)), '#5DBB3A')+C(108+mira[0], 112+mira[1], *((5, 11) if t != 'loco' else (4, 5)), K)
        return e+(P('M76 80 L136 102', s=K, w=11) if t == 'malo' else P('M80 74 C92 62 116 62 130 72', s=K, w=9) if t == 'loco' else '')
    def chapa(self, t, mira=(0, 0), giro=0):
        cuenca = O('11.21-22'); x, y = 212+mira[0], 112+mira[1]
        if t == 'calma': return O('11.21-26')
        if t == 'off': return cuenca+P('M194 112 H230', s='#55608A', w=6)
        if t == 'carga': return cuenca+G(f'rotate({giro} 212 112)', P('M212 91 A21 21 0 0 1 233 112', s=CIAN, w=9), P('M212 133 A21 21 0 0 1 191 112', s=CIAN, w=9))
        if t == 'alerta': return cuenca+halo(212, 112, 52, 'ro')+C(x, y, 19, 19, ROJO, K, 6)+C(x, y, 7, 7, '#fff')
        if t == 'corazon': return cuenca+halo(212, 112, 50)+pixel(212, 114, 5.2)
        if t == 'error': return cuenca+capas('M200 100 L224 124 M224 100 L200 124', [(ROJO, 9)])
        if t == 'destello': return U('11.23-28')
        return cuenca+halo(x, y, 46)+C(x, y, 19, 19, 'url(#ir)', K, 6)+C(x, y, 5, 5, '#0A5B78')
    def testa(self, carne='calma', chapa='calma', boca='w', mira=(0, 0), mirab=None, luz=ROJO, spin=0):
        b = {'w': O('11.30-33'), 'dientes': T('11.32-35'), 'abierta': U('11.30-34'), 'plana': P('M112 168 H158', s=K, w=8)+O('11.32-33'), 'o': C(140, 170, 13, 14, '#3A0E2C', K, 8)+O('11.32-33')}[boca]
        return O('11.0-4')+(halo(256, 19, 26, 'gl' if luz == CIAN else 'ro') if luz != ROJO else '')+C(256, 19, 8, 8, luz if luz != 'ro' else ROJO, K, 6)+O('11.6-16')+self.carne(carne, mira)+self.chapa(chapa, mira if mirab is None else mirab, spin)+O('11.27-29')+b+O('11.34')
    def gato(self, x=0, y=0, giro=0, pi=0, pd=0, cola=0, detras='', **p):
        pata = lambda l, v: '' if v is None else self.palma(l, *v) if isinstance(v, tuple) else self.apoyada(l, v)
        return ('' if cola is None else self.cola(cola))+G(f'translate({x*.5:g} {max(y, 0):g})', self.cuerpo())+detras+G(f'translate({10+x:g} {y:g}) rotate({giro:g} 162 200)', self.testa(**p))+pata(-1, pi)+pata(1, pd)

    # ---- teclear por capas
    def hablando(self):                 # la carne habla y la antena parpadea con cada sílaba; al final se le cruza un cable
        q = lambda boca, luz=CIAN, **p: self.gato(pi=None, pd=None, boca=boca, luz=luz, **p)
        return self.dichos(q('w', ROJO), q('o', chapa='mira'), q('abierta', chapa='mira', giro=2), q('plana', ROJO, giro=-1), q('dientes', chapa='mira', giro=-2), q('abierta', carne='loco', chapa='destello', y=-8, cola=1))
    def caras(self):
        q = lambda **p: self.gato(pi=None, pd=None, luz=CIAN, **p)
        return q(carne='malo', chapa='mira', boca='dientes', mira=(4, 4), mirab=(0, 0)), q(carne='loco', chapa='destello', boca='abierta', cola=.5)

    # ---- estados
    def idle(self):                     # la mitad de carne se duerme; la de metal escanea y la despierta de un chispazo
        def haz(a, b, c=CIAN): return P(f'M222 112 L{a[0]} {a[1]} L{b[0]} {b[1]} Z', c, x=' opacity=".45"')+P(f'M222 112 L{b[0]} {b[1]}', s='#E9FEFF', w=5)
        z = lambda x, y, s: capas(f'M{x} {y} h{16*s:g} l{-16*s:g} {18*s:g} h{16*s:g}', [(K, 15), ('#FFE2B8', 6)])
        q = lambda *c, **p: self.svg(self.gato(**p), *c)
        return {2: q(carne='dormido', chapa='mira', mirab=(-6, 0), luz=CIAN), 3: q(haz((372, -40), (372, 40)), z(64, 6, 1.2), carne='dormido', chapa='mira', mirab=(6, -4), luz=CIAN, cola=.6),
            4: q(haz((372, 110), (372, 190)), z(58, -2, 1.2), z(26, -40, 1.8), carne='dormido', chapa='mira', mirab=(6, 5), luz=CIAN, cola=-.6), 5: q(chispa(166, 20, 1.1), chispa(134, -28, .8, 20), carne='loco', chapa='alerta', boca='abierta', luz='ro', y=-8, cola=1),
            6: q(carne='malo', chapa='mira', mira=(9, 2), mirab=(-7, 2), boca='dientes', luz=CIAN), 7: q(carne='calma', chapa='mira', mirab=(-4, 0), luz=ROJO)}
    def saludar(self):                  # ocho cuadros: está apagado, carga y saluda como una máquina
        def barra(v): return P('M96 -48 H264 V-18 H96 Z', '#2B3152', K, 8)+''.join(P(f'M{105+31*i} -40 h24 v14 h-24 Z', CIAN if v < 5 else '#7DF08A') for i in range(v))
        def ondas(n): return ''.join(linea(f'M{266-r*.72:.0f} {19-r*.7:.0f} A{r} {r} 0 0 1 {266+r*.72:.0f} {19-r*.7:.0f}', CIAN, K, 6, 8) for r in (26, 46)[:n])
        h = lambda g, n, **p: self.svg(self.gato(pd=(24, g), luz=CIAN, **p), ondas(n))
        return [self.svg(self.gato(carne='dormido', chapa='off', boca='plana', y=14, giro=-5)), self.svg(self.gato(carne='dormido', chapa='carga', boca='plana', y=10, giro=-3), barra(2)),
            self.svg(self.gato(carne='dormido', chapa='carga', spin=90, boca='plana', y=5, luz=CIAN), barra(4)), self.svg(self.gato(carne='loco', chapa='destello', boca='o', y=-4, luz=CIAN, cola=1), barra(5)),
            h(-14, 1, carne='abierto', chapa='mira', boca='w'), h(9, 2, carne='feliz', chapa='mira', boca='abierta', cola=.5), h(-14, 1, carne='feliz', chapa='mira', boca='abierta'), h(9, 2, carne='feliz', chapa='corazon', boca='abierta', cola=.5)]
    def pulgar(self, x, y, s=1, g=0):
        return G(f'translate({x} {y}) rotate({g}) scale({s})', P('M-22 30 H22 L25 190 H-25 Z', '#55608A', K, 9), P('M-24 52 H24 M-24 70 H24', s='#C9D5EA', w=6), P('M-34 0 L-46 -34 L-40 -58 L-18 -62 L-7 -38 L4 0 Z', 'url(#a)', K, 9), P('M-43 -32 L-9 -36', s=K, w=5),
            P('M-38 -8 L-30 -18 H30 L42 -8 V30 L32 42 H-30 L-38 32 Z', 'url(#a)', K, 9), P('M6 2 H40 M6 16 H41 M6 29 H38', s=K, w=6), halo(-15, 12, 24), C(-15, 12, 9, 9, CIAN, K, 6))
    def despedir(self):                 # se hunde en metal fundido con el pulgar en alto
        def lava(i, nivel=170):
            d = 10*(-1)**i; m = f'M-20 {nivel} C20 {nivel-d} 50 {nivel+d} 90 {nivel} C130 {nivel-d} 160 {nivel+d} 200 {nivel} C240 {nivel-d} 270 {nivel+d} 310 {nivel} C340 {nivel-d} 370 {nivel+d} 400 {nivel} V230 H-20 Z'
            burb = ''.join(C(x, nivel+y, r, r*.8, '#FFE27A', '#E8451E', 5) for x, y, r in (((60, 20, 9), (220, 26, 7), (330, 18, 10)) if i % 2 else ((28, 24, 7), (130, 22, 10), (268, 24, 8))))
            return P(m, 'url(#la)', K, 9)+P(m.split(' V')[0].replace(f'M-20 {nivel}', f'M-20 {nivel+9}').replace(f'{nivel}', f'{nivel+8}'), s='#FFE99A', w=5)+burb
        def anillo(x, y): return C(x, y, 58, 11, 'none', '#FFF3B0', 6)
        q = lambda i, baja, px, py, *c, g=0, s=1.05, n=170, fin='', **p: self.svg(halo(180, 190, 200, 'lv'), G(f'translate(0 {baja})', self.gato(pd=None, cola=None if baja > 60 else 0, **p)) if baja < 190 else '', self.pulgar(px, py, s, g), lava(i, n), *c)
        return [q(0, 0, 296, 104, n=192, carne='abierto', chapa='mira', luz=CIAN, g=6), q(1, 30, 292, 84, humo(40, 150, .8), n=178, carne='abierto', chapa='mira', boca='w', luz=CIAN, g=-2), q(2, 70, 286, 70, humo(66, 142), carne='calma', chapa='mira', luz=CIAN, pi=None, g=3),
            q(3, 118, 274, 62, humo(46, 146, .8), carne='dormido', chapa='alerta', luz='ro', pi=None, g=-3), q(4, 168, 256, 62, humo(120, 150, .9), carne='dormido', chapa='off', pi=None), q(5, 200, 230, 80, anillo(230, 180), s=1.15),
            q(6, 200, 214, 112, anillo(214, 180), s=1.2, g=-2), q(7, 200, 206, 146, anillo(206, 180), humo(292, 150, .7), s=1.25)]
    def pensar(self):                   # bucle: se le asoman los engranajes; dos vueltas distintas, ninguna conclusión
        def q(i):
            m = math.tau*i/8; g = i*15                                        # seis dientes y tres agujeros: con 120° enlaza
            vapor = [humo(46+3*(i % 4), 34-(i % 4)*20, .5+.13*(i % 4))] if i % 4 else []
            return self.svg(engranaje(150, -8, 52, g, '#FFC24D'), engranaje(224, -22, 40, -g+30, METAL), self.gato(carne='abierto' if int(i) != 5 else 'dormido', chapa='carga', spin=i*45, boca='plana' if i % 4 < 2 else 'w', mira=(9*math.cos(m), -7), luz=CIAN if int(i) % 2 else ROJO, y=5, giro=2*math.sin(m), pd=8*salto(i), cola=.3*math.sin(m)), *vapor)
        return vuelta(q)
    def caricia(self):                  # seis cuadros: alarma, cortocircuito y acaba ronroneando como un motor
        m = lambda x, y: mano(x, y, borde=K, manga='#6FCF97')
        mira = lambda x, y, r: ''.join(G(f'rotate({a} {x} {y})', linea(f'M{x-r} {y-r+20} V{y-r} H{x-r+20}', ROJO, K, 6, 7)) for a in (0, 90, 180, 270))
        tubo = lambda s: ''.join(humo(x, y, k*s) for x, y, k in ((34, 150, 1), (20, 108, .7), (328, 128, .8)))
        temblor = lambda d: capas([f'M{14+d} 60 l-10 14 l12 12 l-10 14', f'M{344-d} 40 l10 14 l-12 12 l10 14'], [(K, 15), (CIAN, 6)])
        return [self.svg(self.gato(carne='abierto', chapa='alerta', boca='plana', mira=(8, -8), luz='ro'), m(214, -14), mira(214, -8, 44)), self.svg(self.gato(carne='loco', chapa='error', boca='dientes', y=6, luz='ro', cola=1), m(206, 34), chispa(268, 22, 1, 25), chispa(142, 14, .9, -20), chispa(320, 66, .8, 40)),
            self.svg(self.gato(carne='dormido', chapa='carga', boca='w', y=5, giro=-2, luz=CIAN), m(182, 30)), self.svg(temblor(0), self.gato(carne='feliz', chapa='corazon', boca='w', x=-7, y=4, giro=-3, luz=CIAN, cola=1), m(166, 30), tubo(1)),
            self.svg(temblor(6), self.gato(carne='feliz', chapa='corazon', boca='abierta', x=7, y=4, giro=3, luz=CIAN, cola=-1), m(200, 30), tubo(1.25)), self.svg(self.gato(carne='feliz', chapa='corazon', boca='abierta', luz=CIAN, cola=.5), pixel(48, 20, 7), pixel(180, -36, 6, CIAN), pixel(316, -6, 8))]
    def caminar(self):                  # le salen patas de araña mecánica; las de gato le cuelgan
        def q(i):
            f = math.tau*i/8; b = 4*math.sin(2*f); y0 = 118+b
            def pata(x, abre, fase, lejos):
                a = f+fase; px = x+abre+24*math.cos(a); py = 198-max(0, -math.sin(a))*26; rx, ry = x+abre*.72+8*math.cos(a), 58+b+(0 if lejos else 12)-max(0, -math.sin(a))*14
                c, w = ('#5D688C', 9) if lejos else ('#AEBBD2', 13)
                return capas(f'M{x} {y0} L{rx:.0f} {ry:.0f} L{px:.0f} {py:.0f}', [(K, w+11), (c, w)])+C(rx, ry, 9, 9, CIAN, K, 6)+P(f'M{px-9:.0f} {py-8:.0f} L{px+1:.0f} {py+9:.0f} L{px+9:.0f} {py-8:.0f} Z', K, K, 5)
            lejos = pata(130, -56, math.pi, True)+pata(214, 70, 0, True); cerca = pata(140, -100, 0, False)+pata(204, 124, math.pi, False)
            cuerpo = P(f'M112 {112+b} H232 C248 {112+b} 248 {160+b} 226 {160+b} H118 C96 {160+b} 96 {112+b} 112 {112+b} Z', 'url(#b)', K, 9)
            cuelga = ''.join(G(f'translate({x} {146+b:g}) rotate({12*math.sin(f+k):.0f}) scale(.5)', P('M-24 0 V52 C-24 82 24 82 24 52 V0', c, K, 18)) for x, c, k in ((142, NAR, 0), (166, NAR, 1), (196, METAL, 2)))
            cab = G(f'translate(178 {66+b*1.6:.1f}) rotate({2*math.sin(f):.1f}) scale(.62) translate(-160 -112)', self.testa('abierto' if i % 4 < 2 else 'loco', 'mira', 'w' if i % 4 < 2 else 'o', (8, 0), luz=CIAN if int(i) % 2 else ROJO))
            suelo = capas([f'M{x:.0f} 205 h22' for k in range(5) for x in [k*96-i*12-20]], [(K, 12), ('#8D9BBC', 5)])
            return self.svg(suelo, lejos, cuelga, cuerpo, cerca, cab)
        return vuelta(q)
    def bailar(self):                   # el robot: todo en ángulo recto, con láseres por los ojos
        def brazo(l, arriba):
            x = 180+l*150; c = NAR if l < 0 else METAL; punta = (U if l < 0 else T); y = 88 if arriba else 196
            b = capas(f'M{180+l*96} 152 H{x} V{y}', [(K, 38), (c, 22)])
            return G('', b, G(f'translate({x} {y-18}) scale(.74)', punta('12.0-4' if l < 0 else '12.0-3 12.6-7')) if arriba else P(f'M{x-22} 184 h44 v30 h-44 Z', c, K, 9))
        def rayo(x, y, c): return P(f'M222 112 L{x-20} {y} L{x+20} {y} Z' if abs(y+80) < 5 else f'M222 112 L{x} {y-20} L{x} {y+20} Z', c, x=' opacity=".6"')
        def q(i):
            golpe = i % 2 == 0; k = i//2; d = (1, -1, 1, -1)[k]; cs = (CIAN, MAG, '#FFE45A', '#7DF08A')
            if not golpe: return self.svg(self.gato(pi=None, pd=None, carne='dormido', chapa='carga', spin=45*k, boca='plana', y=16, luz=ROJO), brazo(-1, False), brazo(1, False))
            fondo = ''.join(P(f'M180 230 L{x-26} -80 L{x+26} -80 Z', cs[(j+k) % 4], x=' opacity=".5"') for j, x in enumerate((10, 124, 238, 350)))
            return self.svg(fondo, self.gato(pi=None, pd=None, carne=('feliz', 'abierto', 'feliz', 'loco')[k], chapa='destello' if k % 2 else 'mira', boca='abierta' if k % 2 else 'dientes', x=d*13, y=-10, mira=(8*d, 0), luz=CIAN, cola=d), rayo(*((372, 20), (372, 90), (372, -20), (372, 60))[k], cs[k]), brazo(-1, d > 0), brazo(1, d < 0))
        return [q(i) for i in range(8)]

    def transformar(self):              # se le abre la espalda, salen las patas de araña y lo levantan en vilo
        def pata(l, x0, y0, rx, ry, px, py, lejos=False):
            c, w = ('#5D688C', 11) if lejos else ('#AEBBD2', 15); X = lambda a: 172+l*a
            return capas(f'M{X(x0)} {y0} L{X(rx)} {ry} L{X(px)} {py}', [(K, w+11), (c, w)])+C(X(rx), ry, 10, 10, CIAN, K, 6)+P(f'M{X(px)-10} {py-8} L{X(px)} {py+10} L{X(px)+10} {py-8} Z', K, K, 5)
        dos = lambda *a, **k: pata(-1, *a, **k)+pata(1, *a, **k)
        todo = lambda s, y, **p: G(f'translate(172 {y}) scale({s}) translate(-172 -120)', self.gato(cola=None, **p))
        return [self.svg(dos(80, 150, 150, 22, 168, 96), humo(30, 150, .8), humo(312, 146, .8), self.gato(y=-4, carne='loco', chapa='alerta', boca='o', cola=None)),
            self.svg(dos(60, 120, 120, 4, 134, 198, lejos=True), dos(70, 130, 152, 30, 168, 198), todo(.8, 88, carne='loco', chapa='alerta', boca='o', pi=-6, pd=-6)),
            self.svg(dos(40, 110, 96, 10, 92, 198, lejos=True), dos(50, 120, 134, 26, 140, 198), todo(.68, 74, carne='abierto', chapa='mira', boca='dientes', mira=(8, 0), luz=CIAN, pi=-10, pd=-10))]
if __name__ == '__main__': Ciborg.principal()
