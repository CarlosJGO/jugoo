"""Dibuja los estados del gato bauhaus: python3 libreto/bauhaus.py shell/assets/cat/keyboard/bauhaus [estado…]

idle/1 y teclear/1-2 son los originales y no se tocan; de ellos salen las piezas.
Idea: es un cuadro, no un gato. Todo son formas sueltas: se arma al llegar, se
desarma al irse, se descoloca si lo tocan y anda como un juguete de madera.
"""
import math
from pathlib import Path
from gatolib import salto, vuelta, C, G, Gato, Original, P

A = Path(__file__).parents[1]/'shell/assets/cat/keyboard/bauhaus'
O, T, U = Original(A/'idle/1.svg'), Original(A/'teclear/1.svg'), Original(A/'teclear/2.svg')
N, CREMA, ROJO, ROSA, AZUL, MAR, ORO, VERDE = '#14131F', '#F6EAD2', '#F2503B', '#FFA9C0', '#3D6BFF', '#2347C7', '#FFC02E', '#1FB89A'
BUTT = ' stroke-linecap="butt"'

def caja(x, y, w, h, c): return P(f'M{x:g} {y:g} h{w:g} v{h:g} h{-w:g} Z', c)
def sector(a, b, r, c):
    p = lambda g: f'{r*math.sin(math.radians(g)):.1f} {-r*math.cos(math.radians(g)):.1f}'
    return P(f'M0 0 L{p(a)} A{r} {r} 0 {int(b-a > 180)} 1 {p(b)} Z', c)
def disco(x, y, r, g=0): return G(f'translate({x:.1f} {y:.1f}) rotate({g:g})', C(0, 0, r, r, ROJO), sector(315, 360, r, ROSA), sector(0, 90, r, AZUL), sector(90, 180, r, MAR))
def forma(t, x, y, r, c, g=0):
    d = {'o': C(0, 0, r, r, c), 'c': caja(-r*.9, -r*.9, r*1.8, r*1.8, c), 't': P(f'M0 {-r*1.1:.1f} L{r*1.1:.1f} {r*.85:.1f} H{-r*1.1:.1f} Z', c), 'm': P(f'M{-r} 0 A{r} {r} 0 0 1 {r} 0 Z', c)}[t]
    return G(f'translate({x:.1f} {y:.1f}) rotate({g:g})', d)
def corazon(x, y, r, g=0, a=ROJO, b=ROSA, c=ROJO):      # dos medios círculos y un cuadrado
    return G(f'translate({x} {y}) rotate({45+g}) scale({r/40})', caja(-40, -40, 80, 80, a), P('M-40 -40 A40 40 0 0 1 40 -40 Z', b), P('M-40 -40 A40 40 0 0 0 -40 40 Z', c))
def ojo(t, x, y, der=False, mira=(0, 0)):
    a, b = (ORO, N) if der else (CREMA, N); mx, my = mira
    if t == 'medio': return P(f'M{x-32} {y} A32 32 0 0 0 {x+32} {y} Z', a)+P(f'M{x-16+mx*.6:g} {y} a16 16 0 0 0 32 0 Z', b)
    if t == 'feliz': return P(f'M{x-32} {y+14} A32 32 0 0 1 {x+32} {y+14} H{x+14} A14 14 0 0 0 {x-14} {y+14} Z', a)
    if t == 'cerrado': return caja(x-32, y-2, 64, 12, a)
    if t == 'cuadro': return G(f'rotate(12 {x} {y})', caja(x-31, y-31, 62, 62, a), caja(x-18+mx, y-18+my, 36, 36, b), caja(x-14+mx, y-14+my, 13, 13, ROJO if der else ORO))
    if t == 'diana': return C(x, y, 36, 36, a)+C(x, y, 26, 26, N)+C(x+mx*.5, y+my*.5, 18, 18, CREMA)+C(x+mx, y+my, 9, 9, ROJO)
    if t == 'tri': return forma('t', x, y, 34, a)+forma('t', x+mx*.5, y+3+my*.5, 15, b)
    return C(x, y, 35, 35, a)+C(x+mx*.6, y+my*.6, 23, 23, ROJO if der else AZUL)+C(x+mx, y+my, 12, 12, N)
def boca(t, x=172, y=165):
    if t == 'w': return G(f'translate({x-172} {y-165})', O('10'))
    if t == 'dientes': return caja(x-52, y-6, 104, 32, N)+''.join(caja(x-48+25.5*i, y+(2 if i % 2 == 0 else -6), 20, 24, CREMA) for i in range(4))
    if t == 'grito': return G(f'translate({x-170} {y-160})', U('10-14'))
    if t == 'risa': return P(f'M{x-46} {y-10} A46 46 0 0 0 {x+46} {y-10} Z', N)+caja(x-38, y-10, 76, 11, CREMA)
    return C(x, y+4, 15, 15, N)
nariz = lambda: O('9')
def cola(t='o', v=0):                       # cambia de forma, como en los originales
    if t == 't': return T('0-1')
    if t == 'c': return U('0-1')
    return G(f'rotate({(v-1)*3.5:g} 282 196)' if v else '', O('0-1'))

class Bauhaus(Gato):
    defs, marco, cx, borde, color1, color2 = O.defs, O.marco, 172, N, ORO, ROJO
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return cola()+self.cuerpo()+self.cara()+self.apoyada(-1)+self.apoyada(1)
    def cuerpo(self): return O('2-6')
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', O('11-13' if lado < 0 else '14-16'))
    def palma(self, lado, alza, giro):
        x = 44 if lado < 0 else 302; giro = max(giro, -4)
        return G(f'translate({-4*lado} 0) rotate({giro} {x} 213)', caja(x-21, 140-alza, 42, 80+alza, CREMA), *[caja(x-21, y, 42, 9, N) for y in range(184, 176-int(alza), -22)], G(f'translate(0 {-alza})', (U('17-21') if lado < 0 else T('18-22'))))
    def cara(self, ojos=('medio', 'medio'), b='w', mira=(0, 0), izq=(0, 0), der=(0, 0), color=None, giro=0, x=0, y=0):
        """``izq``/``der``: cuánto se corre cada mitad de la cabeza. ``color``: el disco girado (las mitades, juntas)."""
        oi, od = ojo(ojos[0], 130, 106, False, mira), ojo(ojos[1], 214, 106, True, mira)
        if color is None: c = G(f'translate({izq[0]} {izq[1]})', O('7.0-3'), oi, O('7.6-8'))+G(f'translate({der[0]} {der[1]})', O('8.0-3'), od, O('8.6-8'))
        else: c = O('7.0-1')+O('8.0-1')+disco(172, 112, 92, color)+O('7.6-8')+O('8.6-8')+oi+od
        return G(f'translate({x} {y}) rotate({giro} 172 200)', c, nariz(), boca(b))
    def todo(self, *encima, atras='', cola_=('o', 0), pi=0, pd=0, top=55, **p):
        pata = lambda l, v: '' if v is None else self.palma(l, *v) if isinstance(v, tuple) else self.apoyada(l, v)
        return self.svg(atras, cola(*cola_), self.cuerpo(), self.cara(**p), pata(-1, pi), pata(1, pd), *encima, top=top)
    def suelto(self, k, *encima, caraya=False):
        """El gato por piezas; ``k`` = 0 montado, 1 todas en el aire."""
        m = lambda dx, dy, g, cx, cy, *d: G(f'translate({dx*k:.0f} {dy*k:.0f}) rotate({g*k:.0f} {cx} {cy})', *d)
        return self.svg(m(26, -60, 80, 328, 120, O('0')), m(4, -112, 0, 0, 0, O('1')), m(0, 70, 0, 0, 0, O('2-6')), m(-68, -34, -150, 122, 50, O('7.0-1')), m(52, -40, 130, 225, 50, O('8.0-1')),
            m(-54, 12, -75, 130, 112, O('7.2-3')), m(56, -8, 100, 215, 112, O('8.2-3')), m(-90, 86, 0, 0, 0, O('7.6-8')), m(60, 74, 0, 0, 0, O('8.6-8')),
            m(-20, -110, 180, 130, 116, ojo('medio', 130, 106)), m(24, -132, -140, 214, 116, ojo('medio', 214, 106, True)), m(0, -128, 180, 172, 136, nariz()), m(0, 26, 90, 172, 160, boca('w')),
            m(0, 60, 0, 0, 0, O('11-16')), *encima)

    # ---- teclear por capas
    def hablando(self):                 # cada sílaba es una forma, y las dos mitades no se ponen de acuerdo
        q = lambda b, *m, o=('medio', 'medio'), c='', **p: cola(*c)+self.cuerpo()+self.cara(o, b, (0, 0), *m, **p)
        return self.dichos(q('w'), q('o', (0, -4), (0, 4)), q('risa', (0, 5), (0, -5)), q('dientes', (-3, -3), (3, 3)), q('grito', (-3, 4), (3, -4)), q('grito', (-5, -9), (5, 5), o=('cuadro', 'diana'), c='c'))
    def caras(self):
        return cola('t')+self.cuerpo()+self.cara(('circulo', 'medio'), 'dientes', (4, 4), (-2, 8), (2, -5)), cola('c')+self.cuerpo()+self.cara(('cuadro', 'diana'), 'grito', (0, 0), (-2, -5), (2, 8))

    # ---- estados
    def idle(self):                     # se le descuadra la cara, la recoloca y da una vuelta entera a sus colores
        q = lambda **p: self.todo(**p)
        return {2: q(ojos=('circulo', 'medio'), mira=(-9, 0), izq=(-4, 14), der=(4, -4), cola_=('t',)), 3: q(ojos=('cuadro', 'diana'), mira=(6, 0), izq=(-6, -4), der=(6, 14), b='o', cola_=('c',)),
            4: q(ojos=('circulo', 'circulo'), b='o', color=90, mira=(8, 4), cola_=('o', 1)), 5: q(ojos=('cerrado', 'cerrado'), color=180, cola_=('o', -1)), 6: q(color=270, cola_=('o', .5))}
    def saludar(self):                  # ocho cuadros: llueven las piezas, encajan y saluda
        h = lambda g, *o, **p: self.todo(pi=(20, g), ojos=o, giro=(g-5)/4, cola_=('o', (g-5)/8), **p)
        return [self.suelto(1), self.suelto(.6), self.suelto(.25), self.todo(ojos=('cerrado', 'cerrado'), y=6, izq=(-3, 0), der=(3, 0)),
            h(-7, 'circulo', 'medio', b='risa'), h(17, 'feliz', 'circulo', b='risa'), h(-7, 'circulo', 'feliz', b='risa'), h(17, 'feliz', 'feliz', b='risa')]
    def despedir(self):                 # se desarma y queda la firma: triángulo, círculo y cuadrado, dormidos
        def firma(y, g=0, ojos=''): return forma('t', 66, 156+y[0], 54, ORO, g)+forma('o', 180, 153+y[1], 54, ROJO)+forma('c', 296, 158+y[2], 54, AZUL, -g)+ojos
        parpado = lambda f: ''.join(f(x+d, 160) for x in (66, 180, 296) for d in (-18, 18))
        return [self.todo(pi=(20, -7), ojos=('circulo', 'circulo'), giro=-3), self.todo(pi=(20, 17), ojos=('feliz', 'medio'), b='risa', giro=3), self.suelto(.35), self.suelto(1),
            self.svg(firma((-96, -140, -80), 18)), self.svg(firma((0, -26, 0), 0, parpado(lambda x, y: C(x, y-(26 if 150 < x < 210 else 0), 8, 9, N)))), self.svg(firma((0, 0, 0), 0, parpado(lambda x, y: caja(x-11, y, 22, 7, N))))]
    def pensar(self):                   # bucle: hace malabares con las tres formas mientras le gira la rueda de color
        def q(i):
            r = ''
            for j, (t, c) in enumerate((('t', ORO), ('o', ROJO), ('c', VERDE))):
                u = (i/8+j/3) % 1
                r += forma(t, 172+146*math.cos(math.pi*u), 128-160*math.sin(math.pi*u), 21, c, 360*u if t != 'o' else 0)
            m = math.tau*i/8
            return self.todo(r, ojos=('medio', 'circulo') if i % 4 < 2 else ('circulo', 'medio'), b='o' if int(i) % 4 == 0 else 'w', mira=(10*math.cos(m), -8), color=45*i, pi=10*salto(i), pd=10-10*salto(i), cola_=('o', math.sin(m)))
        return vuelta(q)
    def caricia(self):                  # seis cuadros: la mano le revuelve la cara, que acaba siendo un corazón
        def mano(x, y): return caja(x-17, y-190, 34, 150, VERDE)+caja(x-26, y-60, 52, 14, N)+caja(x-34, y-46, 68, 40, CREMA)+''.join(caja(x-34+18*i, y-6, 14, (20, 28, 28, 20)[i], CREMA) for i in range(4))+P(f'M{x+34} {y-46} h18 v32 h-18 Z', CREMA)
        base = lambda *c, v=0: self.svg(cola('o', v), self.cuerpo(), *c)
        patas = self.apoyada(-1)+self.apoyada(1)
        lio = lambda g, *c: O('7.0-1')+O('8.0-1')+disco(172, 112, 92, g)+''.join(c)
        cor = G('translate(172 118)', corazon(0, 0, 58, 0, ROJO, AZUL, ROSA))
        return [self.todo(mano(120, -6), ojos=('circulo', 'medio'), mira=(0, -12)), self.todo(mano(118, 26), ojos=('cerrado', 'circulo'), b='o', izq=(-5, 26), der=(5, -8), mira=(-10, -6), cola_=('t',)),
            base(lio(-70, ojo('circulo', 122, 164, False, (0, -9)), ojo('medio', 222, 84, True), G('rotate(100 134 90)', boca('w', 134, 90)), G('rotate(60 180 130) translate(8 6)', nariz())), patas, mano(212, 16), v=1),
            base(lio(120, ojo('cuadro', 214, 158), ojo('diana', 124, 80, True, (8, -6)), G('rotate(-70 190 90)', boca('dientes', 190, 84)), G('rotate(180 160 136)', nariz())), patas, mano(120, 6), v=-1),
            base(cor, ojo('feliz', 134, 92), ojo('feliz', 210, 92, True), nariz(), boca('w', 172, 160), patas, v=1), 
            self.todo(corazon(38, 34, 17), corazon(318, 8, 21, 0, AZUL, ORO, VERDE), corazon(172, -30, 14, 0, ORO, ROSA, ROJO), ojos=('feliz', 'feliz'), b='risa')]
    def caminar(self):                  # un juguete de madera con ruedas del que alguien tira
        def q(i):
            r, y = 31, 176; v = math.sin(math.tau*i/8); b = 5*v
            suelo = ''.join(forma('oct'[k % 3], x, 200, 6, (ROJO, ORO, VERDE)[k % 3]) for k in range(8) for x in [k*64.9-i*24.35-20] if -10 < x < 370)
            tail = P(f'M66 {116+b:.0f} H38 V{84+b:.0f} H{22+4*v:.0f} V{54+b:.0f}', 'none', VERDE, 15, BUTT)+C(22+4*v, 44+b, 15, 15, ROJO)
            cuerpo = P(f'M54 {170+b:.0f} V{132+b:.0f} A44 44 0 0 1 98 {88+b:.0f} H250 V{170+b:.0f} Z', ORO)+''.join(caja(x, 88+b, 11, 82, N) for x in (104, 128, 152))
            hilo = P(f'M250 {152+b:.0f} H300 L372 {112-3*v:.0f}', 'none', N, 13)+P(f'M250 {152+b:.0f} H300 L372 {112-3*v:.0f}', 'none', CREMA, 6)+C(300, 152+b, 10, 10, ROJO)
            rueda = lambda x: C(x, y, r+3, r+3, N)+disco(x, y, r, i*45)+C(x, y, 8, 8, CREMA)
            cab = G(f'translate(232 {72+b*1.5:.1f}) rotate({4*v:.1f}) scale(.7) translate(-172 -112)', self.cara(('circulo', 'medio') if i < 4 else ('medio', 'circulo'), 'risa', (9, 0)))
            return self.svg(suelo, tail, hilo, cuerpo, rueda(98), rueda(212), cab)
        return vuelta(q)
    def bailar(self):                   # ecualizador de bloques, y la cara parte el ritmo en dos
        alt = ((9, 6, 8, 10, 5, 8), (3, 2, 4, 3, 2, 3), (6, 9, 10, 7, 9, 5), (2, 3, 3, 4, 3, 2))
        def q(i):
            golpe = i % 2 == 0; lado = 1 if i % 4 == 0 else -1; col = (ROJO, ORO, AZUL, VERDE, ROSA, AZUL)
            barras = ''.join(G('', *[caja(4+60*j, 190-25*k, 50, 20, col[(j+(k > 5)*(2+i//4)) % 6]) for k in range(alt[i % 4][j]-(golpe and i > 3 and j % 2))]) for j in range(6))
            if not golpe: return self.todo(atras=barras, ojos=('cerrado', 'cerrado'), b='dientes', y=17, color=(45, 225)[i//4], cola_=('t',))
            return self.todo(atras=barras, ojos=(('circulo', 'diana'), ('cuadro', 'circulo'), ('tri', 'feliz'), ('feliz', 'cuadro'))[i//2], b='grito' if i < 4 else 'risa', izq=(-5, -16*lado), der=(5, 16*lado), y=-6, giro=lado*3,
                pi=(26, 0) if lado > 0 else 0, pd=(26, 0) if lado < 0 else 0, cola_=('c',))
        return [q(i) for i in range(8)]

    def transformar(self):              # las patas se vuelven ruedas y el cuerpo sale como un catalejo
        rueda = lambda x, g, r=31: C(x, 176, r+3, r+3, N)+disco(x, 176, r, g)+C(x, 176, 8, 8, CREMA)
        def tramo(x, w, h, c): return caja(x, 170-h, w, h, c)
        cab = lambda x, y, s, g, o: G(f'translate({x} {y}) rotate({g}) scale({s}) translate(-172 -112)', self.cara(o, 'risa', (9, 0)))
        cola_ = lambda x, y, a: P(f'M{x} {y} H{x-22} V{y-a}', 'none', VERDE, 15, BUTT)+C(x-22, y-a-10, 15, 15, ROJO)
        return [self.svg(cola(), G('translate(0 -22)', self.cuerpo()), self.cara(('circulo', 'circulo'), 'o', y=-26), rueda(74, 0, 38), rueda(270, 0, 38)),
            self.svg(cola_(96, 120, 20), tramo(84, 60, 56, ROJO), tramo(118, 60, 70, CREMA), tramo(150, 104, 84, ORO), rueda(118, 90, 34), rueda(230, 90, 34), cab(210, 74, .86, -6, ('cuadro', 'circulo'))),
            self.svg(cola_(44, 128, 8), tramo(34, 70, 60, ROJO), tramo(86, 74, 72, CREMA), tramo(140, 118, 84, ORO), *[caja(x, 86, 11, 84, N) for x in (150, 172)], rueda(78, 180), rueda(222, 180), cab(246, 84, .74, 8, ('circulo', 'circulo')))]
if __name__ == '__main__': Bauhaus.principal()
