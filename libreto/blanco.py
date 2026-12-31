"""Dibuja los estados del gato blanco: python3 libreto/blanco.py shell/assets/cat/keyboard/blanco [estado…]

idle/1 y teclear/1-2 son PNG (aunque se llamen .svg) y no se tocan: aquí el gato está
redibujado encima, en las mismas coordenadas (490 de ancho, el suelo en 203).
Idea: un mochi. Blando y dormilón: se aplasta, se estira, bota, se derrite… y toca los bongos.
"""
import math, re
from gatolib import salto, vuelta, C, G, Gato, P, capas, corazon, mano, nota

K, B, ROSA, GRANA, CARTON = '#0B0B0A', '#FFFFFF', '#EBA5AC', '#B0122E', '#D9A066'
CUERPO = 'M40 198 C48 172 66 146 88 122 C108 92 140 58 169 41 C176 28 180 16 188 5 C200 10 213 21 223 32 C258 32 296 39 322 43 C345 48 362 56 379 57 C392 50 404 36 419 31 C429 58 426 88 428 119 C450 138 472 172 484 198 Z'
PATA = 'M42 198 C28 170 24 142 31 127 C40 108 70 108 82 121 L97 138'

def mueve(d, f):                        # deforma los puntos y no el trazo: el contorno conserva su grosor
    return re.sub(r'(-?[\d.]+) (-?[\d.]+)', lambda m: '%.1f %.1f' % f(float(m[1]), float(m[2])), d)
def trazo(d, w=9): return P(d, 'none', K, w)

class Blanco(Gato):
    cae = True                          # el saludo empieza con algo entero, que puede caer con la barra
    movido = {'pensar': dict(fino=4)}
    def reposo(self): return self.gato()
    inclina, recorre = 1.2, .6          # tan ancho que, si se ladea más, se despega; y las patas le salen del cuerpo
    marco, cx, borde, color1, color2 = 'translate(0 207) scale(.7347) translate(0 -203)', 256, K, '#FF6F8E', '#5AA9FF'

    def f(self, sx=1, sy=1, x=0, y=0, inclina=0):
        """Aplastar y estirar desde el suelo. ``inclina`` ladea la parte de arriba."""
        return lambda a, b: (256+(a-256)*sx+x+(203-b)*inclina, 200-(200-b)*sy+y)
    def cara(self, f, ojos='punto', boca='w', mira=(0, 0), rubor=False, s=1):
        (ax, ay), (bx, by), (mx, my) = f(161, 137), f(301, 148), f(216, 145); ax += mira[0]; bx += mira[0]; ay += mira[1]; by += mira[1]; r = ''
        for x, y in ((ax, ay), (bx, by)):
            d = {'cerrado': f'M{x-15} {y-3} C{x-9} {y+9} {x+9} {y+9} {x+15} {y-3}', 'feliz': f'M{x-16} {y+7} C{x-9} {y-13} {x+9} {y-13} {x+16} {y+7}', 'medio': f'M{x-15} {y} H{x+15}'}.get(ojos)
            if ojos == 'apretado': s_ = 1 if x == ax else -1; d = f'M{x-12*s_} {y-12} L{x+10*s_} {y} L{x-12*s_} {y+12}'
            r += trazo(d) if d else C(x, y, 17, 19, K)+C(x-5, y-7, 6, 6, B) if ojos == 'grande' else C(x, y, 10, 11.5, K)
        if rubor: r = C(ax-34, ay+20, 17, 10, ROSA)+C(bx+30, by+18, 15, 10, ROSA)+r
        mx += mira[0]; my += mira[1]
        if boca == 'o': return r+C(mx, my+6, 13, 15, '#7A1F33', K, 8)
        if boca == 'abierta': return r+P(f'M{mx-27} {my-4} C{mx-10} {my+4} {mx+10} {my+4} {mx+27} {my-4} C{mx+26} {my+44} {mx-26} {my+44} {mx-27} {my-4} Z', '#7A1F33', K, 8)+C(mx, my+22, 13, 8, ROSA)
        return r+trazo(f'M{mx-25} {my-4} C{mx-22} {my+8} {mx-8} {my+6} {mx-1} {my-6} C{mx+4} {my+10} {mx+20} {my+7} {mx+25} {my+1}', 9)
    def cojin(self, x, y): return C(x+5, y+33, 11, 13, ROSA)+''.join(C(x+a, y+b, 7, 7, ROSA) for a, b in ((-15, 24), (-9, 5), (11, 6)))
    def pata(self, x, f=None, alza=0, giro=0):      # como la del original: abierta, enseñando las almohadillas
        if alza or giro: return G(f'rotate({giro} {x+60} 200)', P(f'M{x+40} 204 V{150-alza} C{x+20} {100-alza} {x+100} {100-alza} {x+94} {146-alza} L{x+92} 204', B, K, 10), self.cojin(x+62, 128-alza))
        a = f or (lambda a, b: (a, b)); d = mueve(PATA, lambda p, q: a(p+x, q)); X, Y = a(55+x, 128)
        return G('', P(d, B, K, 10)+self.cojin(X, Y))
    def gato(self, f=None, pi=0, pd=0, **p):
        """``pi``/``pd``: 0 = como en reposo, (alza, giro) = levantada, None = sin pata."""
        f = f or self.f(); q = lambda x, v: '' if v is None else self.pata(x, f) if v == 0 else self.pata(x, None, *v)
        return P(mueve(CUERPO, f), B, K, 11)+self.cara(f, **p)+q(0, pi)+q(290, pd)
    def zeta(self, x, y, s): return capas(f'M{x} {y} h{22*s:g} l{-22*s:g} {24*s:g} h{22*s:g}', [(B, 17), (K, 8)])

    # ---- teclear por capas
    def apoyada(self, lado, alza=0): return self.pata(0 if lado < 0 else 290)
    def arriba(self, lado):             # la misma pata, con el hombro hundido en el cuerpo: sin él parecía un poste
        return P('M38 300 C40 240 40 206 34 176 C27 156 25 140 31 127 C40 108 70 108 82 121 C92 132 100 146 106 172', B, K, 10)+self.cojin(55, 128)
    def hablando(self):                 # de masa: cada sílaba lo estira o lo aplasta
        q = lambda *f, **p: self.gato(self.f(*f), pi=None, pd=None, **p)
        return self.dichos(q(), q(.98, 1.05, boca='o'), q(1.02, .95, boca='abierta'), q(1, 1.03, 0, 0, .05, boca='o'), q(1, 1, 0, 0, -.05, boca='abierta'), q(.95, 1.16, ojos='apretado', boca='abierta', rubor=True))
    def caras(self): return self.gato(pi=None, pd=None), self.gato(pi=None, pd=None, ojos='apretado', boca='abierta', rubor=True)

    # ---- estados
    def idle(self):                     # se duerme, le crece una burbuja y lo despierta al reventar
        def moco(r): return C(238+r*.8, 128-r*.8, r, r, '#BFE6FF', '#3E7FB8', 7)+C(238+r*.5, 128-r*1.15, r*.22, r*.22, B)
        q = lambda f, *c, **p: self.svg(self.gato(f, **p), *c)
        pum = capas([f'M{246+a*52:.0f} {42+b*52:.0f} L{246+a*84:.0f} {42+b*84:.0f}' for a, b in ((-1, 0), (-.7, -.7), (0, -1), (.7, -.7), (1, 0))], [('#BFE6FF', 18), ('#3E7FB8', 9)])
        return {2: q(self.f(1, .97), ojos='medio'), 3: q(self.f(1.01, .93), moco(15), self.zeta(330, -6, 1), ojos='cerrado'), 4: q(self.f(1, .98), moco(32), self.zeta(330, -14, 1), self.zeta(376, -62, 1.5), ojos='cerrado'),
            5: q(self.f(1.01, .92), moco(52), self.zeta(372, -58, 1.5), self.zeta(316, -134, 2), ojos='cerrado'), 6: q(self.f(.95, 1.16, 0, -8), pum, ojos='grande', boca='o'), 7: q(self.f(1.02, .95), ojos='punto', mira=(10, 0))}
    def saludar(self):                  # ocho cuadros: una caja que se mueve sola, y dentro estaba él
        def caja(abre=0, x=0, g=0):
            tapa = P('M104 96 H408 V72 H104 Z', '#C68A4E', K, 10) if not abre else P(f'M104 92 L{40-abre*6} {128+abre*6} L{52-abre*6} {150+abre*4} L112 118 Z', '#C68A4E', K, 10)+P(f'M408 92 L{472+abre*6} {128+abre*6} L{460+abre*6} {150+abre*4} L400 118 Z', '#C68A4E', K, 10)
            return G(f'rotate({g} 256 203) translate({x} 0)', P('M108 92 H404 V199 H108 Z', CARTON, K, 11), P('M232 94 H280 V136 H232 Z', '#F0C48C'), corazon(330, 158, 1.1, '#FF6F8E', K, 7), tapa)
        dentro = lambda y, sy=1.25, **p: G(f'translate(256 {y}) scale(.74) translate(-256 0)', self.gato(self.f(.92, sy), pi=None, pd=None, **p))
        ondas = lambda s: capas([f'M{256+s*176} 60 L{256+s*196} 38', f'M{256+s*184} 88 L{256+s*212} 84'], [(B, 18), (K, 8)])
        def h(g, **p): return self.svg(dentro(-60, **p), G(f'translate(66 -92) rotate({g} 60 200)', self.pata(0, None, 26, .1)), caja(2), *(confeti(g)))
        def confeti(g): return [G(f'rotate({a+g*3} {x} {y})', P(f'M{x-8} {y-6} h16 v12 h-16 Z', c, K, 5)) for x, y, c, a in ((200, -120, '#FFD23F', 20), (390, -70, '#5AA9FF', 60), (440, 20, '#FF6F8E', 10), (300, -134, '#6FD08C', 45))]
        return [self.svg(caja(0, -8, -4), ondas(-1)), self.svg(caja(0, 8, 4), ondas(1)), self.svg(dentro(-34, ojos='grande'), caja(1)), self.svg(dentro(-60, ojos='feliz', boca='abierta', sy=1.6), caja(3), *confeti(0)),
            h(-14, ojos='punto', boca='abierta', rubor=True), h(16, ojos='feliz', boca='abierta', rubor=True), h(-14, ojos='feliz', boca='abierta', rubor=True), h(16, ojos='feliz', rubor=True)]
    def charco(self, sy, *c, ojos='cerrado'):
        f = lambda a, b: (a, 200-(200-b)*sy)
        d = mueve('M14 198 C-6 160 40 118 92 116 C110 114 116 100 122 60 C140 70 156 90 168 104 C220 96 280 98 318 106 C332 92 350 74 366 66 C372 90 376 106 392 116 C450 122 496 160 476 198 Z', f)
        return self.svg(P(d, B, K, 11), self.cara(lambda a, b: (a+14, 200-(200-b)*sy*1.02+4), ojos), *c)
    def despedir(self):                 # se despide, bosteza y se derrite: los gatos son líquidos
        return [self.svg(self.gato(pi=(40, -10))), self.svg(self.gato(pi=(40, 12), ojos='feliz', boca='abierta')), self.svg(self.gato(self.f(1, 1.08), ojos='cerrado', boca='o')), self.svg(self.gato(self.f(1.04, .74), ojos='medio')),
            self.charco(1.0, ojos='medio'), self.charco(.86), self.charco(.72, self.zeta(330, 26, 1.1), self.zeta(382, -30, 1.7))]
    def pensar(self):                   # bucle: solo piensa en el pez que da vueltas en la pecera que lleva encima
        def q(i):
            a = math.tau*i/8; x, y = 285+34*math.cos(a), -42+15*math.sin(a); s = -1 if math.sin(a) > 0 or i == 0 else 1; e = 1+.18*math.sin(a)
            pez = G(f'translate({x:.0f} {y:.0f}) scale({-s*e:.2f} {e:.2f})', P('M-22 0 L-44 -17 V17 Z', '#FF8A3A', K, 7), C(0, 0, 27, 18, '#FF8A3A', K, 7), C(12, -4, 4, 4, K))
            burb = ''.join(C(285+dx, 12-((i*12+o) % 96), 6, 6, B, '#3E7FB8', 4) for dx, o in ((-52, 0), (56, 48)))
            pecera = P('M232 -112 C176 -84 180 22 246 34 H324 C390 22 394 -84 338 -112 Z', '#A9DDFB', K, 10)+burb+pez+P('M222 -114 H348', 'none', K, 12)+P('M214 -62 C210 -40 212 -20 222 -4', 'none', B, 8)
            t = 1 if i % 4 < 2 else -1; baba = P(f'M226 158 C{220} {170+i % 4*4} {234} {170+i % 4*4} 228 158 Z', '#9ED8FF', '#3E7FB8', 5)
            return self.svg(G(f'rotate({2*t} 256 203)', self.gato(ojos='cerrado' if int(i) == 5 else 'punto', mira=(11*math.cos(a), -10)), pecera, baba if i % 4 else ''))
        return vuelta(q)
    def caricia(self):                  # seis cuadros: se aplasta como un mochi, se queda pegado a la mano y tiembla
        m = lambda y, x=262: G(f'translate({x} {y}) scale(1.36)', capas('M0 -34 V-220', [(K, 44), ('#7C8CFF', 32)]), mano(0, 0, borde=K, manga='#7C8CFF'), P('M0 -100 V-170', 'none', '#7C8CFF', 32))
        largo = lambda a, b: (256+(a-256)*(1-.42*max(0, min(1, (190-b)/150))), 200-(200-b)*1.5)
        h = lambda *l: ''.join(corazon(x, y, s, '#FF6F8E', K, 7) for x, y, s in l)
        return [self.svg(self.gato(mira=(0, -8)), m(-34)), self.svg(self.gato(self.f(1.02, .66), ojos='cerrado'), m(50)), self.svg(self.gato(self.f(1.02, .42), ojos='apretado', pi=None, pd=None), m(92)),
            self.svg(self.gato(largo, ojos='grande', boca='o'), m(-104, 228)), self.svg(self.gato(self.f(1.02, .74), ojos='feliz', rubor=True), h((90, 20, 1.4), (420, -10, 1.2))),
            self.svg(self.gato(self.f(.97, 1.1), ojos='feliz', rubor=True), h((70, -40, 1.7), (440, -60, 1.5), (330, -96, 1.2)))]
    def caminar(self):                  # no anda: va botando
        pasos = ((1.16, .74, 0, 0, 0), (.86, 1.3, -10, 8, .1), (.92, 1.16, -74, 32, .1), (1, 1, -112, 60, 0), (.95, 1.1, -84, 88, -.08), (.88, 1.24, -16, 114, -.08), (1.26, .6, 0, 124, 0), (.97, 1.04, 0, 124, 0))
        def q(i):
            sx, sy, y, av, inc = pasos[i]; g = self.f(sx*.66, sy*.95, 0, y, inc); aire = y < -20
            d = 'M92 198 C70 150 84 92 128 66 C132 44 138 24 148 8 C168 16 184 32 196 46 C236 40 276 40 314 46 C326 32 342 16 362 8 C372 24 378 44 382 66 C428 92 442 150 420 198 Z'
            suelo = ''.join(trazo(f'M{x:.0f} 199 h30', 8) for k in range(6) for x in [k*124-av] if -40 < x < 490); suelo = capas(re.findall(r'd="([^"]+)"', suelo), [(B, 16), (K, 8)])
            sombra = C(256, 197, 96+y*.4, 6, '#8A8A94') if aire else ''
            bx, by = g(96, 176); cola = capas(f'M{bx+18:.0f} {by:.0f} C{bx-40:.0f} {by+(20 if aire else 0):.0f} {bx-56:.0f} {by-20+(50 if aire else 0):.0f} {bx-46:.0f} {by-50+(90 if aire else 0):.0f}', [(K, 34), (B, 14)])
            pies = ''.join(P('M{:.0f} {:.0f} c-2 {:.0f} 44 {:.0f} 42 0'.format(*g(x, 198), 28, 28), B, K, 10) for x in (150, 290)) if aire else ''
            cara = G(f'translate(26 {-6 if sy > .8 else 0})', self.cara(g, 'apretado' if sy < .7 else 'feliz' if 1 < i < 5 else 'punto', 'abierta' if 1 < i < 5 else 'w', rubor=True))
            return self.svg(suelo, sombra, cola, pies, P(mueve(d, g), B, K, 11), cara)
        return [q(i) for i in range(8)]
    def transformar(self):              # se amasa, se hace bola y las orejas le salen de golpe
        bola = 'M150 199 C96 196 82 160 90 122 C100 72 170 44 256 44 C342 44 412 72 422 122 C430 160 416 196 362 199 Z'; m = self.f(.86, 1); g = self.f(.62, 1.14)
        d = 'M92 198 C70 150 84 92 128 66 C130 44 134 22 142 4 C164 14 182 30 196 46 C236 40 276 40 314 46 C328 30 346 14 368 4 C376 22 380 44 382 66 C428 92 442 150 420 198 Z'
        pop = capas(['M130 -26 L108 -46', 'M408 -26 L430 -46', 'M268 -36 V-60'], [(K, 22), ('#FFD23F', 11)])
        return [self.svg(self.gato(self.f(.96, .66), ojos='apretado', rubor=True)), self.svg(P(mueve(bola, m), B, K, 11), G('translate(26 -8)', self.cara(self.f(.8, .9), 'cerrado', rubor=True))),
            self.svg(pop, P(mueve(d, g), B, K, 11), G('translate(26 0)', self.cara(g, 'grande', 'o', rubor=True)))]
    def bailar(self):                   # los bongos, claro
        def bongo(x, c, hit): y = 126+6*hit; return P(f'M{x-64} {y} L{x-50} 199 H{x+50} L{x+64} {y} Z', c, K, 10)+P(f'M{x-57} {y+38} H{x+57}', 'none', '#FFD23F', 9)+C(x, y, 64, 17, '#FFF1D6', K, 10)
        def golpes(x): s = -1 if x < 256 else 1; return capas([f'M{x-74} 92 l-20 -14', f'M{x+74} 92 l20 -14'][:1 if x < 256 else 2][0 if x < 256 else 1:]+[f'M{x+s*40} 76 l{s*10} -24'], [(B, 20), (GRANA, 11)])
        def brazo(s, y, toca):
            x0 = 256+s*196; x1 = 256+s*(98 if toca else 200); d = f'M{x0} 226 Q{x0+s*4} {(y+226)/2:.0f} {x1} {y}'
            return G('', capas(d, [(K, 58), (B, 38)]), '' if toca else self.cojin(x1-3, y-22))
        def q(i):
            golpe = i % 2 == 0; doble = i == 6; iz = golpe and (i in (0, 4) or doble); de = golpe and (i == 2 or doble); d = 0 if doble or not golpe else -1 if iz else 1
            f = self.f(.8, 1.62 if golpe else 1.42, 0, -6 if golpe else 0, d*.07)
            cuerpo = P(mueve(CUERPO, f), B, K, 11)+self.cara(f, 'feliz' if golpe else 'punto', 'abierta' if doble or i == 2 else 'w', (0, -46), rubor=True)
            n = nota(60 if d > 0 else 400, -60, ('#FF6F8E', '#5AA9FF')[i//4], K) if d else nota(50, -70, '#FF6F8E', K)+nota(420, -70, '#5AA9FF', K) if doble else ''
            return self.svg(cuerpo, bongo(154, '#D2433B', iz), bongo(358, '#2F8FC4', de), golpes(154) if iz else '', golpes(358) if de else '', brazo(-1, 112 if iz else 26 if not golpe else 40, iz), brazo(1, 112 if de else 26 if not golpe else 40, de), n)
        return [q(i) for i in range(8)]

if __name__ == '__main__': Blanco.principal()
