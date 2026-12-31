"""Dibuja los estados de la botella CC: python3 libreto/cc.py shell/assets/cat/keyboard/CC [estado…]

De una foto del usuario, redibujada más rechoncha para que se lea la etiqueta. Sin boca, manos ni
brazos (lo pidió): solo dos ojos de mujer que flotan en el líquido negro y sonríen con el párpado de abajo.
Idea: todo lo hace el gas. El tapón saluda, la espuma empuja y, si se vacía, los ojos se van con el líquido.
Cada pieza son puntos que pasan por una ``pose``: así se dobla, se hincha y se arruga sin que cambie el trazo.
"""
import math
from gatolib import salto, vuelta, capas_patas, BAJO, C, G, Gato, P, SUELO, capas, corazon, estrella, mano, nota

K, NEGRO, VIDRIO, BRILLO = '#1A0D10', '#0B0608', '#BFD6E2', '#F2FAFF'
ROJO, GRANATE, ESPUMA, CREMA, ROSA, AMBAR, BURBUJA = '#E3202C', '#A8121D', '#FFF3E0', '#E9C9A2', '#FF86A6', '#C9782F', '#C99A78'

# ---- la forma: a cada altura, medio ancho
PERFIL = [(20, 21), (30, 21), (40, 23), (49, 37), (60, 59), (74, 69), (92, 72), (108, 72), (158, 72), (168, 65), (178, 63), (188, 67), (196, 65), (202, 59)]
def ancho(y):
    p = PERFIL; i = max(1, min(len(p)-3, next((j for j in range(len(p)-1) if p[j+1][0] >= y), len(p)-2))) if y < p[-2][0] else len(p)-2
    (a, b), (c, d) = p[i], p[i+1]; t = max(0, min(1, (y-a)/(c-a)))
    if i == 0 or y <= 30: return 21
    m0 = (d-p[i-1][1])/(c-p[i-1][0])*(c-a); q = p[min(i+2, len(p)-1)]; m1 = (q[1]-b)/(q[0]-a)*(c-a)
    return (2*t**3-3*t*t+1)*b+(t**3-2*t*t+t)*m0+(3*t*t-2*t**3)*d+(t**3-t*t)*m1
def pose(sx=1, sy=1, x=0, y=0, giro=0, dobla=0, curva=0, infla=0, arruga=0, pivote=(180, 207)):
    """``dobla`` ladea la parte de arriba, ``curva`` la dobla en S, ``infla`` la barriga, ``arruga`` la pliega."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro)); a, b = pivote
    def f(px, py):
        u = (207-py)/200; X = 180+(px-180)*sx*(1+infla*math.sin(math.pi*max(0, min(1, u*1.12)))); Y = 207-(207-py)*sy
        X += dobla*max(0, u)**1.4+curva*math.sin(math.tau*max(0, u)*.8)+arruga*math.sin(py*.21); X, Y = X-a, Y-b
        return a+X*c-Y*s+x, b+X*s+Y*c+y
    return f
def puntos(f, l, cierra=True): return 'M'+' L'.join('%.1f %.1f' % f(*q) for q in l)+(' Z' if cierra else '')
def curva(f, *tramos, n=7):                 # béziers (p0, p1, p2, p3) hechas puntos, para que también se doblen
    r = []
    for a, b, c, d in tramos:
        for i in range(n+1):
            t = i/n; w = ((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3); r.append(tuple(sum(k*p[j] for k, p in zip(w, (a, b, c, d))) for j in (0, 1)))
    return puntos(f, r, False)
def contorno(y0, y1, mete=0, paso=6):
    ys = [y0+(y1-y0)*i/max(1, round((y1-y0)/paso)) for i in range(max(1, round((y1-y0)/paso))+1)]
    d = [(180+ancho(y)-mete, y) for y in ys]; base = []
    if y1 > 198: h = ancho(y1)-mete; base = [(180+h-2*h*i/18, y1+(5-mete*.3)*abs(math.sin(math.pi*i/6))) for i in range(1, 18)]     # las patas del culo
    return d+base+[(360-x, y) for x, y in reversed(d)]

# ---- lo que lleva
def ojo(x, y, s, t, mira=(0, 0), e=1, g=0, fondo=NEGRO):
    """``s``: hacia dónde caen las pestañas. La sonrisa es el párpado de abajo, que sube en arco; con el
    lagrimal más bajo que el rabillo parecía enfadada."""
    L = lambda *l, w=4.5: P(' '.join(f'M{a} {b} L{c} {d}' for a, b, c, d in l), s=ROSA, w=w); mx, my = mira[0]*s, mira[1]
    if t == 'feliz' or t == 'guino' and s > 0: d = P('M-20 0 C-14 -23 13 -24 21 -2', s=ROSA, w=8)+P('M-18 1 C-12 -17 11 -18 19 0', s='#FFFFFF', w=3.5)+L((20, -4, 30, -9), (15, -14, 24, -23), (5, -19, 9, -29))
    elif t == 'cerrado': d = P('M-20 -12 C-12 3 12 3 21 -13', s=ROSA, w=7)+L((20, -11, 30, -11), (14, -4, 24, 2), (4, -1, 8, 9))
    else:
        abre = t == 'abierto'; alto, bajo = (-36, 10) if abre else (-33, -9); cy = -12 if abre else -15
        d = P(f'M-21 -2 C-16 {alto} 14 {alto-1} 22 -5 C14 {bajo} -12 {bajo} -21 -2 Z', '#FFFFFF')+C(1+mx, cy+my, 10.5, 11, AMBAR)+C(1+mx, cy+my, 5.5, 6, K)+C(-2.5+mx, cy-4+my, 3.4, 3.4, '#FFFFFF')
        if not abre: d += P(f'M-21 -2 C-12 {bajo} 14 {bajo} 22 -5 C16 9 -14 9 -21 -2 Z', fondo)
        d += P(f'M-21 -2 C-16 {alto} 14 {alto-1} 22 -5', s=ROSA, w=6.5)+L((21, -7, 31, -13), (16, -18, 25, -27), (6, -26, 10, -35))
    return G(f'translate({x:.1f} {y:.1f}) rotate({g:.1f}) scale({s*e:.3f} {e:.3f})', d)
def ojos(x, y, t='sonrie', mira=(0, 0), e=.94, g=0, sep=29, rubor=False, fondo=NEGRO):
    a = math.radians(g); r = ''.join(ojo(x+k*sep*math.cos(a), y+k*sep*math.sin(a), k, t, mira, e, g, fondo) for k in (-1, 1))
    rubor = rubor or t == 'sonrie'
    return (''.join(C(x+k*sep*1.45, y+8*e, 8.5*e, 4.5*e, '#D2476A') for k in (-1, 1)) if rubor else '')+r
def nube(l, borde=9): b = lambda x, y, r: f'M{x-r:.1f} {y:.1f} a{r:.1f} {r:.1f} 0 1 0 {2*r:.1f} 0 a{r:.1f} {r:.1f} 0 1 0 {-2*r:.1f} 0 Z'; return capas([b(*q) for q in l], [(K, borde)], CREMA)+''.join(P(b(x-r*.12, y-r*.16, r*.74), ESPUMA) for x, y, r in l)
def gotas(*l): return ''.join(G(f'translate({x} {y}) rotate({g}) scale({s})', P('M0 -15 C9 -3 11 3 9 8 C6 15 -6 15 -9 8 C-11 3 -9 -3 0 -15 Z', NEGRO, CREMA, 5), P('M-3 4 C-4 7 -2 9 0 9', s='#FFFFFF', w=2.5)) for x, y, g, s in l)
def pompas(*l): return ''.join(C(x, y, r, r, 'none', BRILLO, 4)+C(x-r*.35, y-r*.35, r*.25, r*.25, BRILLO) for x, y, r in l)
def tapon(x=180, y=14, g=0, s=1):
    return G(f'translate({x:.1f} {y:.1f}) rotate({g:.1f}) scale({s})', P('M-24 9 L-23 -8 C-22 -12 22 -12 23 -8 L24 9 C14 12 -14 12 -24 9 Z', ROJO, K, 6), P('M-14 -5 V5 M-5 -5 V6 M5 -5 V6 M14 -5 V5', s=GRANATE, w=3.5), P('M-17 -8 C-8 -9.5 0 -9.5 7 -9', s='#FF8D8D', w=3))
def rayas(*l, c=ESPUMA): return capas([f'M{a} {b} L{x} {y}' for a, b, x, y in l], [(K, 15), (c, 8)])
def charco(rx, x=180, y=192, ry=13): return C(x, y, rx, ry, NEGRO, CREMA, 6)+P(f'M{x-rx*.7:.0f} {y-ry*.35:.0f} C{x-rx*.5:.0f} {y-ry*.75:.0f} {x-rx*.3:.0f} {y-ry*.8:.0f} {x-rx*.1:.0f} {y-ry*.85:.0f}', s='#6E5560', w=4)

class CC(Gato):
    marco, cx, borde, color1, color2, inclina = '', 180, K, ROJO, ESPUMA, 10
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.botella()
    def cabeza(self, *a): return ''

    def botella(self, f=None, nivel=46, ola=0, ojo_='sonrie', mira=(0, 0), rubor=False, tapa=(0, 0, 0), gas=0, corona=0, etiqueta=(112, 158), ojos_en=None, letras=True):
        """``nivel``: hasta dónde llega el líquido. ``tapa``: (dx, dy, giro) del tapón, o None. ``gas``: fase de las
        burbujas. ``corona``: espuma bajo el cuello. ``ojos_en``: (x, y, giro, tamaño) si no van en su sitio."""
        f = f or pose(); r = P(puntos(f, contorno(22, 202)), VIDRIO, K, 9)
        if nivel < 200:
            l = contorno(max(24, nivel), 200, 9); l = [(x, y+(ola*(x-180)/60 if i in (0, len(l)-1) else 0)) for i, (x, y) in enumerate(l)]; r += P(puntos(f, l), NEGRO)
            if corona:
                l = contorno(nivel, nivel+corona, 9, 5); r += P(puntos(f, l), ESPUMA)+''.join(C(*f(180+k*ancho(nivel+corona)*.3, nivel+corona), 9, 6, ESPUMA) for k in (-2, -1, 0, 1, 2))
            else: r += P(puntos(f, [(180-ancho(nivel)+11, nivel-ola*.8+1), (180+ancho(nivel)-11, nivel+ola*.8+1)], False), s=CREMA, w=4)
        for k in range(7):                  # suben hasta el nivel y vuelven a empezar por abajo
            u = (gas+k*.37) % 1; y = 196-u*(196-nivel); w = ancho(y)-20; x = 180+w*math.sin(k*2.4+u*2)
            if y > nivel+8+corona and not etiqueta[0]-46 < y < etiqueta[1]+6: r += C(*f(x, y), 2.5+2.2*u, 2.5+2.2*u, BURBUJA)
        a, b = etiqueta; m = 1.5
        lado = lambda s: [(180+s*(ancho(y)+m), y) for y in range(a, b+1, 6)]
        borde = lambda y, s: [(180+s*(ancho(y)+m)*(1-i/5), y+4*(1-(1-i/5)**2)) for i in range(1, 10)]
        r += P(puntos(f, lado(1)+borde(b, 1)+lado(-1)[::-1]+borde(a, -1)), ROJO, K, 6)
        r += P(puntos(f, [(180+ancho(y)-7, y+3) for y in range(a+4, b-3, 6)], False), s=GRANATE, w=9)
        if letras:
            q = (a+b)/2+2; e = min(1, (b-a)/46)
            def ce(x): return curva(f, *[tuple((x+(u-.28*v)*e, q+v*e) for u, v in t) for t in (((19, -3), (24, -15), (14, -23), (2, -19)), ((2, -19), (-14, -14), (-24, 3), (-15, 13)), ((-15, 13), (-8, 21), (10, 18), (25, 5)))])
            r += P(ce(154), s='#FFFFFF', w=8)+P(ce(204), s='#FFFFFF', w=8)
        r += P(puntos(f, [(180-ancho(y)+17, y) for y in range(58, 101, 6)], False), s=BRILLO, w=6, x=' stroke-opacity="0.75"')+P(puntos(f, [(180-ancho(y)+17, y) for y in range(164, 193, 6)], False), s=BRILLO, w=6, x=' stroke-opacity="0.75"')
        if ojo_:
            if ojos_en: x, y, g, e = ojos_en
            else: (x, y), (x2, y2) = f(180, 98), f(190, 98); g, e = math.degrees(math.atan2(y2-y, x2-x)), .94
            r += ojos(x, y, ojo_, mira, e, g, 29*e/.94, rubor)
        if tapa is not None:
            (x, y), (x2, y2) = f(180, 15), f(190, 15); r += tapon(x+tapa[0], y+tapa[1], math.degrees(math.atan2(y2-y, x2-x))+tapa[2])
        return r
    def q(self, *encima, atras='', top=55, **p): return self.svg(atras, self.botella(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # le suben burbujas, se hincha… y un eructito: salta el tapón y se sonroja
        return {1: self.q(top=0), 2: self.q(gas=.2, ojo_='sonrie', mira=(-7, 1), f=pose(dobla=-7), ola=2), 3: self.q(gas=.4, ojo_='cerrado', corona=8, f=pose(1.04, .98)), 4: self.q(gas=.6, ojo_='abierto', mira=(0, -4), corona=20, f=pose(1.02, .97, infla=.14), tapa=(0, -3, 6)),
            5: self.q(nube([(180, -4, 17), (158, 4, 12), (203, 3, 13)]), rayas((126, 4, 106, -6), (234, 4, 254, -6)), pompas((132, -30, 8), (236, -34, 10)), gas=.8, ojo_='feliz', corona=8, f=pose(.98, 1.02), tapa=(4, -52, 16)),
            6: self.q(pompas((112, -8, 9), (250, -22, 7), (262, 14, 11)), gas=.1, ojo_='guino', rubor=True, f=pose(dobla=8), tapa=(0, -4, -10)), 7: self.q(gas=.3, ojo_='sonrie', rubor=True, mira=(5, -2), f=pose(1.02, .97))}
    def teclear(self):                  # no tiene manos: cae sobre un lado y salpica; lo de debajo de 207 no se ve
        def q(l, t):
            f = pose(giro=l*10, y=2, pivote=(180+l*56, 207), sy=.87); s = lambda x: 180+l*x
            enc = gotas((s(112), 176, l*40, 1.1), (s(136), 146, l*30, .8), (s(94), 226, l*20, 1), (s(126), 240, l*60, .9))+rayas((s(60), 224, s(58), 240), (s(30), 224, s(24), 238))+pompas((s(-100), 60, 9), (s(-118), 100, 6))
            return self.svg(self.botella(f, ojo_=t, ola=-l*7, gas=.5+l*.2, mira=(l*4, 4), tapa=(l*2, -5, l*10)), enc, top=0).replace(f'height="{SUELO}"', 'height="299"').replace(f'0 0 360 {SUELO}', '0 0 360 299')
        return [q(-1, 'sonrie'), q(1, 'feliz')]
    def hablando(self):                 # sin boca: habla el tapón, y el gas es la voz
        q = lambda *g, **p: ''.join(g)+self.botella(**p)
        return self.dichos(q(), q(tapa=(0, -9, -5), gas=.2), q(pompas((158, -2, 5), (206, -10, 6)), tapa=(2, -19, 9), gas=.4, corona=5), q(tapa=(-3, -13, -12), gas=.6), q(pompas((152, -14, 6)), tapa=(0, -24, 4), gas=.8, corona=7),
            q(pompas((138, -6, 7), (222, -14, 8), (150, -32, 5), (212, -36, 5)), P('M166 16 C162 -4 170 -14 180 -18 C190 -14 198 -4 194 16 Z', ESPUMA, K, 5), ojo_='feliz', rubor=True, tapa=(6, -44, 24), gas=.9, corona=14))
    def patas(self):                    # sin manos: se balancea ella; abajo salpica y arriba suelta pompas
        def abajo(l): s = lambda x: 180+l*x; return gotas((s(112), 176, l*40, 1.1), (s(136), 146, l*30, .8))
        def alto(l): s = lambda x: 180+l*x; return pompas((s(112), 74, 9), (s(130), 112, 6), (s(104), 140, 5))
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), self.botella(ojo_='sonrie', mira=(0, 4), gas=.5), self.botella(ojo_='feliz', rubor=True, gas=.8, corona=10, tapa=(0, -5, 0)), abajo, alto, suelta=False)
    def saludar(self):                  # ocho cuadros: llega dando tumbos, se pone en pie y saluda con el tapón
        tumbo = lambda g, x, y, t, *o: self.svg(*o, G(f'translate({x} {y}) scale(.74) translate(-180 -110)', self.botella(pose(giro=g, pivote=(180, 110)), ojo_=t, gas=g/360 % 1)))
        def h(dx, dy, g, d, t, **p): return self.q(atras=nube([(180+dx*.25, 2, 12), (180+dx*.6, -8+dy*.2, 9)], 8), f=pose(dobla=d), tapa=(dx, dy, g), ojo_=t, ola=d*.4, **p)
        return [tumbo(-230, 70, 118, 'abierto', rayas((14, 60, 14, 82))), tumbo(-112, 128, 128, 'cerrado', rayas((26, 70, 8, 84), (18, 120, 4, 130))), self.q(rayas((92, 190, 72, 180), (278, 196, 298, 190)), f=pose(giro=13, pivote=(236, 207)), ojo_='abierto', ola=-9), self.q(f=pose(1.1, .86), ojo_='cerrado', ola=4),
            h(-30, -40, -24, -10, 'feliz', gas=.1), h(30, -40, 24, 10, 'sonrie', gas=.35), h(-30, -40, -24, -10, 'feliz', gas=.6, rubor=True), h(30, -40, 24, 10, 'guino', gas=.85, rubor=True)]
    def despedir(self):                 # se quita el tapón, se vacía y se arruga; los ojos se quedan en el charco
        vacia = lambda f, **p: self.botella(f, nivel=210, ojo_=None, tapa=None, gas=0, **p)
        return [self.q(atras=nube([(173, 2, 12)], 8), f=pose(dobla=-9), tapa=(-30, -38, -24), ojo_='sonrie', gas=.2), self.q(atras=nube([(187, 2, 12)], 8), f=pose(dobla=9), tapa=(30, -38, 24), ojo_='guino', rubor=True, gas=.5),
            self.svg(charco(118), self.botella(pose(1, .97, y=-8), nivel=64, ola=3, ojo_='cerrado', tapa=None, gas=.7, ojos_en=(180, 101, 0, .82)), tapon(300, 60, 60)),
            self.svg(charco(160, y=182, ry=23), vacia(pose(.9, .8, x=-62, y=-14, arruga=4)), ojos(238, 199, 'abierto', (-3, -3), .74, 0, 24), tapon(318, 110, 130)), self.svg(charco(170, y=182, ry=23), vacia(pose(.96, .52, x=-74, y=-20, arruga=9)), ojos(238, 199, 'sonrie', (0, 0), .84, 0, 27), tapon(322, 152, 178)),
            self.svg(charco(172, y=182, ry=23), vacia(pose(1, .36, x=-78, y=-22, arruga=11)), ojos(238, 198, 'feliz', (0, 0), .88, 0, 28), tapon(318, 157, 196)), self.svg(charco(172, y=182, ry=23), vacia(pose(1.02, .33, x=-78, y=-22, arruga=12)), ojos(238, 193, 'cerrado', (0, 0), .92, 0, 29, True), tapon(318, 158, 184))]
    def pensar(self):                   # bucle: una pajita en forma de corazón que sale de ella y vuelve a ella
        B = [((171, 62), (171, 44), (168, 30), (150, 18)), ((150, 18), (116, -4), (112, -48), (146, -46)), ((146, -46), (166, -45), (178, -32), (180, -18)), ((180, -18), (182, -32), (194, -45), (214, -46)), ((214, -46), (248, -48), (244, -4), (210, 18)), ((210, 18), (192, 30), (189, 44), (189, 62))]
        l = []
        for a, b, c, d in B:
            for i in range(14): t = i/14; w = ((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3); l.append(tuple(sum(k*p[j] for k, p in zip(w, (a, b, c, d))) for j in (0, 1)))
        l = [(x, 5+y*.92) for x, y in l]+[(189, 62)]; n = len(l); I = lambda x, y: (x, y)
        def q(i):
            t = i/8; sorbos = []; m = ''
            for k in range(3):              # el líquido va por la pajita, en tres sorbos
                a = ((t*2+k)/3 % 1)*n; tramo = [l[j % n] for j in range(int(a), int(a)+int(n*.17)) if j < n]
                if len(tramo) > 1: sorbos.append(puntos(I, tramo, False))
            paja = P(puntos(I, l, False), s=K, w=20)+P(puntos(I, l, False), s=BRILLO, w=13)+''.join(P(d, s='#4A1A14', w=8) for d in sorbos)
            a = math.tau*t; f0 = pose(.86, .78, dobla=3*math.sin(a))
            return self.svg(paja, self.botella(f0, nivel=54, ola=4*math.sin(a), gas=t, ojo_='cerrado' if int(i) == 6 else 'sonrie', mira=(8*math.cos(a), -4+4*math.sin(a)), tapa=None, ojos_en=(*f0(180, 99), 0, .76)), tapon(300, 197))
        return vuelta(q)
    def caricia(self):                  # seis cuadros: la agitan, se hincha y ¡pop!
        m = lambda x, y, g=0: G(f'translate({x} {y}) scale(1.1)', mano(0, 0, borde=K, manga='#5B8DEF', giro=g))
        chorro = P('M166 34 C160 0 158 -30 146 -70 H214 C202 -30 200 0 194 34 Z', CREMA, K, 9)+P('M173 34 C169 0 168 -30 162 -70 H196 C192 -30 190 0 187 34 Z', ESPUMA)
        return [self.q(m(180, -8), ojo_='feliz', f=pose(1.02, .95), gas=.1), self.q(m(166, 4, 34), rayas((74, 60, 56, 50), (70, 96, 48, 96)), ojo_='sonrie', mira=(5, -4), f=pose(giro=-13), ola=9, corona=10, gas=.4), self.q(m(232, 10, 34), rayas((290, 90, 312, 86), (286, 126, 308, 132)), ojo_='abierto', f=pose(giro=13), ola=-9, corona=18, gas=.7),
            self.q(rayas((76, 70, 54, 58), (284, 70, 306, 58), (70, 118, 46, 118), (290, 118, 314, 118)), ojo_='abierto', mira=(0, -5), f=pose(1.06, .95, infla=.3), corona=26, gas=.9, tapa=(0, -5, -8)),
            self.svg(chorro, self.botella(pose(1.04, .93), ojo_='feliz', rubor=True, corona=16, tapa=None, gas=.2), nube([(180, 26, 18), (156, 34, 13), (205, 34, 14), (134, -34, 17), (226, -38, 18)]), gotas((92, 0, -50, 1.1), (268, 6, 50, 1.2), (66, 48, -30, .9), (300, 52, 30, .9)), tapon(290, -34, 40)),
            self.q(nube([(180, 20, 16), (157, 30, 14), (204, 30, 14), (138, 52, 12), (222, 54, 12)]), corazon(74, 36, 1.4, borde=K), corazon(288, 14, 1.7, borde=K), corazon(262, -30, .9, borde=K), ojo_='guino', rubor=True, corona=8, gas=.5, tapa=(6, -16, 18))]
    def tumbada(self, x, y, e=1, giro=0, sx=1, **p):
        """Acostada, con el cuello a la izquierda: los ojos, que flotan, se ponen derechos y miran adelante."""
        f0 = pose(e, e*sx, giro=-90+giro, x=x-180, y=y-207); cx, cy = f0(180, 157)
        return self.botella(f0, etiqueta=(76, 112), tapa=None, ojos_en=(cx, cy+8, giro, .76), **p), f0
    def caminar(self):                  # a propulsión: la espuma sale por el cuello y la empuja
        def q(i):
            t = i/8; y = 132+5*math.sin(math.tau*t); g = 2.5*math.cos(math.tau*t); b, f = self.tumbada(344, y, .9, g, gas=t*2 % 1, ola=3*math.sin(math.tau*t), mira=(6, -1), ojo_='feliz' if 3 <= i < 5 else 'sonrie', rubor=3 <= i < 5); bx, by = f(180, 20); l = []
            for k in range(6):              # las nubes nacen en el cuello, crecen y se quedan atrás
                u = (t*2+k/6) % 1; x = bx-8-u*(bx-34); r = (11+13*math.sin(math.pi*min(1, u*1.25)))*(1 if u < .8 else (1-u)*5)
                if r > 4: l.append((max(x, r+6), by+(10 if k % 2 else -8)*u*1.6, r))
            viento = capas([f'M{a:.0f} {b} h{w}' for b, w, o in ((16, 46, 60), (40, 30, 260), (196, 40, 160)) for a in [(o-420*t) % 420-50] if 5 < a < 355-w], [(K, 14), (BRILLO, 6)])
            return self.svg(viento, P(f'M{bx+6:.0f} {by-13:.0f} L{bx-40:.0f} {by-20:.0f} V{by+20:.0f} L{bx+6:.0f} {by+13:.0f} Z', CREMA, K, 8), nube(l), gotas(*[(round(20+(bx-60)*(1-u)), round(by+34+28*u), 100, .7) for u in [(t+.3) % 1]]), b)
        return vuelta(q)
    def transformar(self):              # se traga un caramelo de menta, estalla en espuma y ya va tumbada
        menta = G('translate(180 -20)', C(0, 0, 21, 21, '#FFFFFF', K, 6), *[P('M0 0 C2 -8 8 -14 14 -14 C17 -9 18 -5 17 0 C12 -3 6 -3 0 0 Z', '#4CC3A5', x=f' transform="rotate({a})"') for a in (0, 90, 180, 270)])
        b2 = self.botella(pose(1.05, .86, giro=-42, x=36, y=-6, infla=.25), ojo_='abierto', corona=26, tapa=None, gas=.5); b3, f = self.tumbada(330, 138, .92, 3, .93, gas=.6, mira=(6, -2), ojo_='abierto'); bx, by = f(180, 20)
        return [self.q(menta, rayas((150, -46, 150, -30), (210, -46, 210, -30)), tapon(306, 197, 0), ojo_='abierto', mira=(0, -6), tapa=None, f=pose(1.04, .94), gas=.3), self.svg(b2, nube([(66, 62, 34), (112, 28, 30), (36, 104, 26), (92, 96, 30), (150, 58, 22), (62, 148, 24), (24, 60, 17)]), gotas((160, -12, 20, 1.1), (34, 8, -40, 1), (108, 156, 200, .9))),
            self.svg(nube([(bx-14, by, 24), (bx-46, by-16, 27), (bx-50, by+20, 26), (bx-88, by, 26), (bx-112, by+26, 17), (bx-110, by-24, 16)]), b3, rayas((340, 40, 326, 54), (300, 30, 296, 46)))]
    def bailar(self):                   # la lata bailarina de juguete: gafas de sol, auriculares y mucha cintura
        def q(i):
            golpe = i % 2 == 0; s = (-1, 1)[i//2 % 2]; f = pose(.94, .9, curva=20*s, dobla=8*s) if golpe else pose(1.06, .78); sube = i >= 6
            (x, y), (x2, y2) = f(180, 86), f(190, 86); g = math.degrees(math.atan2(y2-y, x2-x))
            lente = 'M-25 -9 C-10 -15 14 -16 29 -19 C32 0 22 17 2 17 C-16 17 -24 6 -25 -9 Z'; gafas = ''.join(G(f'translate({k*30} 0) scale({k} 1)', P(lente, '#3B1626', K, 11), P(lente, '#3B1626', ROJO, 6), P('M-12 -5 L-4 8 M-2 -7 L5 5', s='#FFB3C6', w=4)) for k in (-1, 1))+P('M-8 -7 C-3 -10 3 -10 8 -7', s=ROJO, w=7)
            gafas = G(f'translate({x:.1f} {y-(36 if sube else 0):.1f}) rotate({g:.1f}) scale({.8 if sube else .95})', gafas)
            (a, b), (c, d), (t, u) = f(116, 74), f(244, 74), f(180, -34); arco = f'M{a:.0f} {b:.0f} C{a-6:.0f} {u:.0f} {c+6:.0f} {u:.0f} {c:.0f} {d:.0f}'
            casco = lambda x, y, k: G(f'translate({x:.0f} {y:.0f}) rotate({g:.0f})', C(0, 0, 13, 21, '#FF86A6', K, 7), C(k*4, 0, 5, 12, '#FFFFFF'))
            n = nota(44 if s > 0 else 296, 6, ROJO if i < 4 else '#FF86A6', K)+(nota(300 if s > 0 else 40, 46, ESPUMA, K) if i in (2, 6) else '') if golpe else ''
            return self.svg(capas(arco, [(K, 17), ('#FF86A6', 9)]), self.botella(f, ojo_='guino' if i == 6 else 'feliz', rubor=True, gas=i/8, ola=6*s if golpe else 0, corona=0 if golpe else 6), gafas, casco(a, b, -1), casco(c, d, 1), n)
        return [q(i) for i in range(8)]

def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): un chorro de su líquido que se abre en cuatro puntas."""
    n = [(30+5*math.sin(v/46), v) for v in range(30, 900, 14)]; I = lambda a, b: (a, b)
    izq, der = [(-w+3*math.sin(v/30), v) for w, v in n], [(w+3*math.sin(v/38), v) for w, v in n]
    puntas = 'C-36 -4 -41 -30 -41 -54 C-41 -78 -41 -100 -40 -126 C-32 -110 -27 -92 -24 -70 C-22 -94 -19 -118 -14 -142 C-7 -122 -3 -100 0 -76 C3 -100 7 -122 14 -142 C19 -118 22 -94 24 -70 C27 -92 32 -110 40 -126 C41 -100 41 -78 41 -54 C41 -30 36 -4 33 28'
    d = 'M'+' L'.join(f'{a:.1f} {b}' for a, b in reversed(izq))+' '+puntas+' L'+' L'.join(f'{a:.1f} {b}' for a, b in der)+' Z'
    luz = P('M-31 -58 C-31 -20 -22 0 -20 40 C-18 120 -24 200 -19 300 C-15 420 -23 520 -19 640', s='#FFFFFF', w=6, x=' stroke-opacity="0.8"')+P('M-13 -106 C-12 -94 -11 -84 -11 -72 M15 -106 C16 -94 16 -84 15 -74', s='#FFFFFF', w=5, x=' stroke-opacity="0.8"')+P('M16 20 C20 120 12 220 17 330 C21 430 14 540 18 660', s='#5A2F24', w=8)
    b = ''.join(C(8*math.sin(k*2.3), -18+k*47, 3+k % 3*1.6, 3+k % 3*1.6, BURBUJA) for k in range(16))
    return G(f'translate({x} {y})', capas(d, [(K, 18), (CREMA, 9)], NEGRO), luz, b)

if __name__ == '__main__': CC.principal()
