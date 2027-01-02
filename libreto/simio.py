"""Dibuja los estados del simio: python3 libreto/simio.py shell/assets/cat/keyboard/simio [estado…]

El único que no es un gato. No hay original en SVG: salió de dos capturas de un chimpancé
plano con trama de puntos, así que aquí se dibuja todo, también idle/1 y teclear.
Idea: un mono de feria. Va en liana, vive de plátanos y toca los platillos.
"""
import math
import gatolib
from gatolib import alza, capas_patas, BAJO, C, G, Gato, P, SUELO, capas, corazon, espejo, manaza, mano, nota

K, PELO, SOMBRA, PANZA = '#22110A', '#68412C', '#48291B', '#97694A'
PIEL, OJERA, HOCICO, PAPADA = '#DDA878', '#B9825A', '#F4D3A4', '#D9AE7F'
ORO, LIMA, HOJA, TALLO, ROJO = '#FFD02E', '#7CC651', '#4FA544', '#1F5A2B', '#D8382F'

# ---- piezas
def erizo(cx, cy, rx, ry, puas, h=10, medio=4.5):
    """Elipse con mechones: ``puas`` son ángulos (0 arriba, hacia la derecha), en orden."""
    p = lambda a, m=0: f'{cx+(rx+m)*math.sin(math.radians(a)):.1f} {cy-(ry+m)*math.cos(math.radians(a)):.1f}'
    d = f'M{p(puas[0]-medio)}'
    for a, b in zip(puas, puas[1:]+[puas[0]+360]):
        d += f' L{p(a+(2 if a > 0 else -2), h)} L{p(a+medio)} A{rx} {ry} 0 {int(b-a-2*medio > 180)} 1 {p(b-medio)}'
    return d+' Z'
def trama(cx, cy, rx, ry, c, paso=12, desde=.25, r=4.2, tope=999):
    """Puntos de cómic que engordan hacia abajo a la derecha, en un solo trazo."""
    d = ''
    for j in range(-int(ry//paso)-1, int(ry//paso)+2):
        for i in range(-int(rx//paso)-1, int(rx//paso)+2):
            x, y = (i+(j % 2)/2)*paso, j*paso*.87
            t = (x/rx*.85+y/ry*.5); q = min(1, (t-desde)*1.9)*r
            if q > .9 and (x/(rx-q-2))**2+(y/(ry-q-2))**2 < 1 and cy+y+q < tope: d += f'M{cx+x-q:.1f} {cy+y:.1f} a{q:.1f} {q:.1f} 0 1 0 {2*q:.1f} 0 a{q:.1f} {q:.1f} 0 1 0 {-2*q:.1f} 0 Z '
    return P(d.strip(), c)
def abierta():                              # la mano, con la muñeca en 0,0 y los dedos hacia arriba
    dedos = ['M-11 -20 L-17 -42', 'M-4 -22 L-6 -49', 'M5 -22 L6 -49', 'M12 -19 L17 -42', 'M8 -8 L28 -24']
    return capas(dedos+['M-2 -8 L2 -16'], [(K, 18)])+P('M-2 -8 L2 -16', s=K, w=38)+capas(dedos, [(PIEL, 12)])+P('M-2 -8 L2 -16', s=PIEL, w=31)+P('M-5 -26 V-38 M6 -26 V-38 M-13 -24 L-15 -34', s=OJERA, w=2.5)
def puno():                                 # cerrada: agarra lianas, plátanos y platillos
    return P('M-17 -2 C-22 -26 -14 -34 0 -34 C15 -34 22 -25 18 -2 C10 8 -10 8 -17 -2 Z', PIEL, K, 6)+P('M-7 -31 V-18 M3 -32 V-18 M12 -29 V-18', s=OJERA, w=3)
def nudillos():                             # apoyada en el suelo; la muñeca, arriba
    return P('M-24 21 C-28 4 -16 -8 0 -8 C16 -8 28 4 25 21 Z', PIEL, K, 6)+P('M-11 19 V9 M1 19 V8 M12 19 V9', s=OJERA, w=3.5)
MANOS = {'abierta': abierta, 'puno': puno, 'nudillos': nudillos}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(108, 172), w=33, mechon=True):
    """Coordenadas del lado izquierdo; el derecho es su espejo."""
    d = f'M{hombro[0]} {hombro[1]} L{codo[0]} {codo[1]} L{muneca[0]} {muneca[1]}'; dx, dy = codo[0]-(hombro[0]+muneca[0])/2, codo[1]-(hombro[1]+muneca[1])/2; n = math.hypot(dx, dy) or 1; dx /= n; dy /= n; r = w/2-3
    pua = P(''.join(f'M{codo[0]+dx*r-dy*q-dy*5:.1f} {codo[1]+dy*r+dx*q+dx*5:.1f} L{codo[0]+dx*(r+13)-dy*q:.1f} {codo[1]+dy*(r+13)+dx*q:.1f} L{codo[0]+dx*r-dy*q+dy*5:.1f} {codo[1]+dy*r+dx*q-dx*5:.1f} Z ' for q in (-7, 6)).strip(), PELO, K, 5) if mechon else ''
    s = pua+capas(d, [(K, w+6), (PELO, w)])+G(f'translate({muneca[0]} {muneca[1]}) rotate({giro})', MANOS[m]())
    return espejo(s) if lado > 0 else G('', s)
def pie(x, y, s=1, giro=0):
    dedos = ((-22, 1), (-11, 4), (0, 5), (11, 4), (23, 0))
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', P('M-27 2 C-24 -20 -12 -24 0 -24 C12 -24 24 -20 27 2 Z', PIEL, K, 6), *[C(a, b, 8, 7.5, HOCICO, K, 4) for a, b in dedos])
def platano(x, y, giro=0, s=1):
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', P('M-38 -16 C-30 22 22 28 42 -14 L34 -20 C18 0 -10 0 -28 -20 Z', ORO, K, 6), P('M-22 0 C-6 12 14 12 28 -4', s='#E09A12', w=4), P('M-38 -16 L-42 -26 L-32 -28 L-28 -20 Z', '#7A4A1E', K, 5))
def pelado(x, y, giro=0, s=1, queda=1):
    """De pie y a medio pelar; ``queda``: cuánta fruta."""
    a = 14+46*queda; punta = f'C-14 {-a-14:.0f} 14 {-a-14:.0f} 13 {-a:.0f}' if queda == 1 else f'L-6 {-a+7:.0f} L0 {-a-2:.0f} L6 {-a+7:.0f} L13 {-a:.0f}'
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', P(f'M-13 0 L-13 {-a:.0f} {punta} L13 0 Z', '#FFF3C4', K, 6),
        P('M-15 34 C-18 10 -18 0 -14 -14 C-26 -18 -38 -8 -40 14 C-32 4 -26 4 -20 10 M15 34 C18 10 18 0 14 -14 C26 -18 38 -8 40 14 C32 4 26 4 20 10', ORO, K, 6), P('M-15 36 C-20 12 -17 -4 -13 -14 C-6 -4 6 -4 13 -14 C17 -4 20 12 15 36 Z', ORO, K, 6))
def cascara(x, y, s=1, giro=0):
    q = lambda *d: ''.join(P(e, c, K, 6) for e, c in d)
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', q(('M-6 -50 C-34 -44 -52 -20 -86 -8 C-70 4 -40 0 -16 -22 Z', '#F2B81C'), ('M6 -50 C34 -44 52 -20 86 -8 C70 4 40 0 16 -22 Z', '#F2B81C'), ('M-14 -52 C-30 -30 -34 -14 -40 0 C-22 4 -6 -8 0 -30 C6 -8 22 4 40 0 C34 -14 30 -30 14 -52 Z', ORO)),
        P('M-15 -50 C-12 -62 -8 -66 -7 -78 L7 -78 C8 -66 12 -62 15 -50 C6 -44 -6 -44 -15 -50 Z', ORO, K, 6), P('M-7 -78 L-5 -88 H6 L7 -78 Z', '#7A4A1E', K, 5))
def hoja(x, y, giro, s=1): return G(f'translate({x:.0f} {y:.0f}) rotate({giro:.0f}) scale({s})', P('M0 0 C8 -18 26 -20 40 -8 C28 8 12 10 0 0 Z', LIMA, TALLO, 5), P('M6 -2 L28 -7', s=TALLO, w=3))
def liana(x0, y0, x1, y1, curva=0, hojas=(.35, .75)):
    cx, cy = (x0+x1)/2+curva, (y0+y1)/2; r = capas(f'M{x0:.0f} {y0:.0f} Q{cx:.0f} {cy:.0f} {x1:.0f} {y1:.0f}', [(TALLO, 15), (HOJA, 8)])
    for n, t in enumerate(hojas): r += hoja((1-t)**2*x0+2*t*(1-t)*cx+t*t*x1, (1-t)**2*y0+2*t*(1-t)*cy+t*t*y1, 25 if n % 2 == 0 else 155)
    return r
def rayas(*l, c=ORO): return capas([f'M{a} {b} L{x} {y}' for a, b, x, y in l], [(K, 15), (c, 8)])
def bicho(x, y, s=1): return G(f'translate({x} {y}) scale({s})', P('M-14 -6 L-24 -14 M-16 2 L-27 4 M14 -6 L24 -14 M16 2 L27 4 M-5 -12 L-9 -24 M5 -12 L9 -24', s=K, w=5), C(0, 0, 16, 13, '#8CE04A', K, 5), C(-5, -3, 3, 3.5, K), C(6, -3, 3, 3.5, K))

def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): peludo, y un dedo debajo de cada uña."""
    lado = lambda s: f'M{s*28} -14 '+' '.join(f'L{s*28} {v} L{s*(42 if v % 3 else 38)} {v+30} L{s*28} {v+24}' for v in range(0, 860, 62))+f' L{s*28} 880 L0 880 L0 -14 Z'
    vello = P(' '.join(f'M{a} {v} l5 13 l5 -13' for v in range(40, 860, 62) for a in ((-14, 4) if v % 4 else (-4,))), s=SOMBRA, w=5)
    puno = P('M-31 2 L-24 -14 L-15 -3 L-6 -16 L3 -3 L13 -16 L20 -4 L27 -13 L31 2 L28 20 H-28 Z', PELO, K, 7)
    return G(f'translate({x} {y})', P(lado(-1), PELO, K, 8), P(lado(1), PELO, K, 8), manaza(PIEL, OJERA, K), puno, P('M-24 6 H24 V880 H-24 Z', PELO), vello)

class Simio(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, ORO, LIMA
    def reposo(self): return self.cuerpo()+self.cabeza()+self.apoyada(-1)+self.apoyada(1)

    # ---- la cabeza
    def ojos(self, t, mira):
        r = ''
        for s in (-1, 1):
            x, y = 180+s*30, 88; mx, my = mira
            if t in ('feliz', 'cerrado'): r += P(f'M{x-17} {y+6} C{x-10} {y-16} {x+10} {y-16} {x+17} {y+6}' if t == 'feliz' else f'M{x-17} {y-2} C{x-9} {y+11} {x+9} {y+11} {x+17} {y-2}', s=K, w=8); continue
            if t == 'apretado': r += P(f'M{x+s*15} {y-12} L{x-s*13} {y} L{x+s*15} {y+12}', s=K, w=8); continue
            g = 23 if t == 'grande' else 19; i = 8 if t == 'grande' else 12
            r += C(x, y+2, g+5, g+5, OJERA)+C(x, y, g, g, '#FFFFFF')+C(x+mx, y+my, i, i, '#8A4A1C')+C(x+mx, y+my, i*.6, i*.6, K)+C(x+mx-i*.35, y+my-i*.4, i*.36, i*.36, '#FFFFFF')
            if t == 'medio': r += P(f'M{x-g-3} {y-1} A{g+3} {g+3} 0 0 1 {x+g+3} {y-1} Z', PIEL)+P(f'M{x-g} {y-1} H{x+g}', s=K, w=5)
        return r
    def boca(self, t):
        if t == 'w': return P('M143 153 C156 169 204 169 217 153', s=K, w=6)
        if t == 'feliz': return P('M138 148 C150 176 210 176 222 148', s=K, w=7)
        if t == 'o': return C(180, 163, 17, 16, PAPADA)+C(180, 163, 12, 12, '#4A1414', K, 5)
        if t == 'llena': return C(131, 150, 24, 21, HOCICO)+C(229, 150, 24, 21, HOCICO)+P('M113 164 C120 173 134 175 144 169 M247 164 C240 173 226 175 216 169', s=PAPADA, w=5)+P('M160 160 C168 154 174 166 182 160 C190 154 196 166 202 159', s=K, w=6)
        if t == 'dientes': return P('M134 148 C150 143 210 143 226 148 C226 180 134 180 134 148 Z', '#FFFFFF', K, 6)+P('M138 161 C156 164 204 164 222 161 M152 147 V172 M170 146 V175 M190 146 V175 M208 147 V172', s=K, w=3.5)
        return P('M134 148 C150 152 210 152 226 148 C226 198 134 198 134 148 Z', '#4A1414', K, 6)+P('M150 178 C160 166 200 166 210 178 C198 187 162 187 150 178 Z', '#F2736B')+P('M140 151 C156 154 204 154 220 151 L217 164 C200 167 160 167 143 164 Z', '#FFFFFF')+P('M156 154 V165 M172 155 V166 M188 155 V166 M204 154 V165', s='#B9A48E', w=2.5)
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False, lado=0, ceja=0):
        """``lado``: cuánto se corre la cara (tres cuartos). ``ceja``: cuánto suben."""
        if ojo == 'calma': ojo = 'abierto'; mira = (mira[0]+5, mira[1]-6)
        oreja = lambda s: C(180+s*(98-lado*s*.9), 96, 24, 30, PELO, K, 6)+C(180+s*(99-lado*s*.9), 97, 14, 20, PIEL)
        c = C(151, 88, 33, 38, PIEL)+C(209, 88, 33, 38, PIEL)+C(180, 122, 44, 24, PIEL)
        c += self.ojos(ojo, mira)+P(f'M119 {68-ceja} C126 {48-ceja} 152 {42-ceja} 172 {59-ceja} M188 {59-ceja} C208 {42-ceja} 234 {48-ceja} 241 {68-ceja}', s=SOMBRA, w=10)
        if rubor: c += C(122, 122, 13, 9, '#F08A6B')+C(238, 122, 13, 9, '#F08A6B')
        baja = 12 if boca == 'abierta' else 0
        c += (C(180, 164, 55, 34, PAPADA) if baja else '')+C(180, 151, 64, 35, PAPADA)+C(180, 146, 64, 34, HOCICO)+G('rotate(-24 142 130)', C(142, 130, 13, 6, '#FFE9C9'))
        c += G('rotate(18 170 129)', C(170, 129, 6.5, 5, K))+G('rotate(-18 190 129)', C(190, 129, 6.5, 5, K))+self.boca(boca)
        pelo = erizo(180, 98, 88, 86, [-98, -76, -54, -37, -23, -9, 6, 20, 35, 52, 73, 97], 12)
        return G('translate(180 192) scale(.96) translate(-180 -192)', oreja(-1)+oreja(1)+P(pelo, PELO, K, 6)+trama(180, 98, 86, 84, SOMBRA)+G('rotate(-30 140 34)', C(140, 34, 15, 6, '#A58474'))+G(f'translate({lado} 0)' if lado else '', c))

    # ---- sentado en la barra
    def cuerpo(self, pies=True):
        lados = P('M108 178 L92 176 L103 188 L88 192 L100 202 Z M252 178 L268 176 L257 188 L272 192 L260 202 Z', PELO, K, 5)
        return lados+P('M98 210 C96 180 108 156 134 150 H226 C252 156 264 180 262 210 Z', PELO, K, 6)+P('M138 210 C136 168 224 168 222 210 Z', PANZA)+(pie(134, 199)+pie(226, 199) if pies else '')
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (50, 146), (42, 184), 0, 'nudillos', (106, 170)))
    def palma(self, lado, alza, giro):      # brazo recto desde el suelo: el de la zarpa
        y = 214-alza; return G(f'rotate({giro} {180+lado*132} 214)', brazo(lado, (48, y+40), (48, y), 0, 'abierta', (48, 232), mechon=False))
    def mono(self, *encima, atras='', izq=None, der=None, medio='', pies=True, y=0, x=0, giro=0, top=55, **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return self.svg(atras, G(f'translate({x*.5:g} {max(0, y)})' if x or y > 0 else '', self.cuerpo(pies)), G(f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else '', self.cabeza(**p)), medio, b(-1, izq), b(1, der), *encima, top=top)

    # ---- de cuerpo entero, para la liana
    def entero(self, x, y, manos, pies, giro=0, lado=16, e=.6, **p):
        """``x, y``: centro de la cabeza. ``manos``/``pies``: [(codo, punta, tipo)…], el primero va detrás.
        La cabeza tapa los brazos: por delante le cruzaban la cara."""
        def miembro(o, c, m, w): return capas(f'M{o[0]:.0f} {o[1]:.0f} L{c[0]:.0f} {c[1]:.0f} L{m[0]:.0f} {m[1]:.0f}', [(K, w+6), (PELO, w)])
        def b(o, c, m, t='puno'):
            g = math.degrees(math.atan2(m[0]-c[0], c[1]-m[1])); return G('', miembro(o, c, m, 21), G(f'translate({m[0]:.0f} {m[1]:.0f}) rotate({g:.0f}) scale(.74)', MANOS[t]()))
        def f(o, c, m, g=0): return G('', miembro(o, c, m, 23), pie(round(m[0]), round(m[1]), .62, g))
        a = math.radians(giro); q = lambda dx, dy: (x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a))
        t = G(f'translate({x:.0f} {y:.0f}) rotate({giro})', P(erizo(-4, 70, 36, 42, [-130, -112, -92, 92, 112, 130], 8, 7), PELO, K, 6), C(3, 74, 23, 30, PANZA))
        cab = G(f'translate({x:.0f} {y:.0f}) rotate({giro*.4:g}) scale({e}) translate(-180 -98)', self.cabeza(lado=lado, **p))
        return b(q(22, 46), *manos[0])+f(q(12, 98), *pies[0])+f(q(-16, 98), *pies[1])+t+b(q(-26, 46), *manos[1])+cab

    # ---- estados
    def idle(self):                     # mira de reojo, se rasca la coronilla y se come un plátano
        q = self.mono; rasca = lambda a: ((326-a, 100), (276-a, 26), 62, 'abierta')
        esp = lambda v: ((360-v[0][0], v[0][1]), (360-v[1][0], v[1][1]), -v[2], v[3])
        come = ((46, 176), (92, 176), 20, 'puno')
        return {1: q(top=0), 2: q(mira=(-14, 4), giro=-4, ceja=5), 3: q(ojo='medio', der=esp((( 326, 96), (268, 22), -62, 'abierta')), giro=5, boca='o'),
            4: q(ojo='cerrado', der=esp(((330, 90), (282, 12), -48, 'abierta')), giro=8, boca='feliz'), 5: q(ojo='grande', mira=(-9, 8), boca='o', izq=come, medio=pelado(86, 134, -6, 1.15), giro=-3, ceja=6),
            6: q(ojo='feliz', boca='abierta', izq=((44, 168), (106, 178), 28, 'puno'), medio=pelado(110, 146, 24, 1.15, .75), giro=-5), 7: q(ojo='cerrado', boca='llena', rubor=True, y=3)}
    def teclear(self):                  # a manotazos; lo que baja de 207 queda bajo el borde de la barra
        def q(l, **p):
            alto = ((46, 148), (44, 88), -6, 'abierta'); bajo = ((44, 158), (54, 208), 180, 'abierta'); golpe = [(22, 232, 14, 220), (88, 232, 100, 220)]
            s = self.mono(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, medio='', top=0, **p)
            m = rayas(*golpe); return s.replace(f'height="{SUELO}"', 'height="299"').replace(f'0 0 360 {SUELO}', '0 0 360 299').replace('</g></svg>', (espejo(m) if l > 0 else m)+'</g></svg>')
        return [q(-1, boca='dientes', ojo='abierto', mira=(-6, 7)), q(1, boca='abierta', ojo='grande', mira=(6, 7))]
    def hablando(self):                 # uh, uh… ah, ah: el hocico y las cejas lo dicen todo
        q = lambda y=0, **p: self.cuerpo()+G(f'translate(0 {y})' if y else '', self.cabeza(**p))
        return self.dichos(q(), q(boca='o', ceja=5), q(boca='abierta', ceja=3), q(boca='o', ceja=9, lado=-5), q(boca='dientes', lado=4), q(-7, ojo='grande', boca='abierta', ceja=14, rubor=True))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda **p: self.cuerpo()+self.cabeza(**p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(boca='dientes', ojo='abierto', mira=(0, 7)), q(boca='abierta', ojo='grande', mira=(0, 7)),
            alza(brazo, ((50, 146), (42, 184), 0, 'nudillos'), ((46, 148), (44, 88), -6, 'abierta'), self.apoyada, hombro=(106, 170)))
    def saludar(self):                  # ocho cuadros: llega en liana, se suelta, aterriza y levanta los dos brazos
        fuera, arriba = ((46, 126), (38, 66), -8, 'abierta'), ((46, 118), (62, 36), 8, 'abierta')
        vuela = self.svg(liana(300, -62, 92, -4, -20, (.3, .62)), self.entero(96, 74, [((132, 44), (100, 10)), ((62, 36), (82, 22))], [((150, 150), (166, 184), -30), ((112, 172), (120, 194), -20)], -14, ojo='grande', boca='abierta'))
        baja = self.svg(liana(300, -62, 214, 6, -16, (.25,)), self.entero(196, 86, [((240, 60), (222, 20)), ((160, 50), (202, 34))], [((226, 178), (252, 176), -40), ((196, 186), (220, 194), -30)], -6, ojo='feliz', boca='abierta'))
        suelta = self.svg(liana(300, -62, 330, 24, 14, (.5,)), self.entero(180, 48, [((236, 66), (252, 14), 'abierta'), ((122, 66), (108, 14), 'abierta')], [((222, 150), (236, 180), -20), ((138, 150), (124, 180), 20)], 0, 0, ojo='grande', boca='abierta'))
        cae = self.mono(rayas((40, 144, 26, 128), (320, 144, 334, 128), (66, 134, 60, 114), (294, 134, 300, 114)), y=24, ojo='apretado', boca='dientes', izq=((44, 172), (46, 186), 0, 'nudillos'), der=((44, 172), (46, 186), 0, 'nudillos'))
        h = lambda a, b, **p: self.mono(izq=a, der=b, boca='abierta', rubor=True, ceja=6, **p)
        return [vuela, baja, suelta, cae, h(arriba, fuera, ojo='grande', giro=-4, y=-6), h(fuera, arriba, ojo='feliz', giro=4), h(arriba, fuera, ojo='feliz', giro=-4, y=-6), h(arriba, arriba, ojo='grande', y=-12, mira=(3, -6))]
    def despedir(self):                 # se come el último plátano, se va en liana y ahí queda la cáscara
        come = ((44, 168), (100, 178), 24, 'puno')
        adios = lambda x, g, **p: self.mono(der=((46, 120), (x, 100-x), g, 'abierta'), izq=come, medio=pelado(100, 144, 6, 1.15, p.pop('queda', 1)), **p)
        sube = self.svg(liana(250, -62, 214, 60, 10, (.3,)), cascara(74, 40, .55, -50), self.entero(188, 82, [((250, 52), (222, 16)), ((128, 70), (104, 30), 'abierta')], [((216, 176), (236, 192), -20), ((170, 180), (166, 194), 0)], 6, 0, ojo='feliz', boca='abierta'))
        lejos = self.svg(liana(240, -62, 318, 34, 16, ()), cascara(110, 110, .8, -20), self.entero(290, 58, [((336, 30), (312, 4)), ((232, 60), (214, 22), 'abierta')], [((282, 140), (258, 158), 40), ((262, 134), (236, 146), 50)], -28, -14, .5, ojo='feliz', boca='abierta'))
        sola = lambda x, c, *o: self.svg(liana(240, -62, x, 66, c, (.4, .85)), *o)
        return [adios(62, 8, ojo='abierto', mira=(6, -4), giro=3), adios(38, -8, ojo='feliz', boca='abierta', giro=-3, queda=.6), self.mono(ojo='cerrado', boca='llena', rubor=True, izq=come, medio=pelado(100, 144, 6, 1.15, 0)), sube, lejos,
            sola(190, -22, cascara(166, 190, 1.1, 8)), sola(246, 6, cascara(160, 200, 1.45))]
    def pensar(self):                   # bucle: el mono infinito. Algún día le sale el Quijote
        papel = lambda x, y, g, s=1: G(f'translate({x:.0f} {y:.0f}) rotate({g:.0f}) scale({s})', P('M-21 -27 H21 V27 H-21 Z', '#FFFDF4', K, 5), P('M-12 -14 H12 M-12 -3 H8 M-12 8 H12', s='#8D8579', w=4.5))
        def q(i):
            hojas = ''
            for j in range(4):              # salen de la máquina y caen por los dos lados
                u = (i/8+j/4) % 1; s = -1 if j % 2 else 1; hojas += papel(180+s*(50+86*math.sin(u*1.7)), 66-190*u+190*u*u*1.35, s*(20+250*u), .62+.4*min(1, u*2)) if u > .02 else ''
            carro = (i % 8)*7-24; golpe = i % 2; p = {0: dict(ojo='abierto', mira=(-6, 9)), 1: dict(ojo='abierto', mira=(6, 9)), 2: dict(ojo='abierto', mira=(-6, 9)), 3: dict(ojo='grande', mira=(0, -10), ceja=6, boca='o'), 4: dict(ojo='medio', mira=(-6, 6)), 5: dict(ojo='medio', mira=(6, 6)), 6: dict(ojo='cerrado', boca='dientes'), 7: dict(ojo='abierto', mira=(10, 6), boca='dientes')}[i]
            maq = G(f'translate({carro} 0)', P(f'M146 142 V{122-i*2} H214 V142 Z', '#FFFDF4', K, 6), P('M156 134 H204', s='#8D8579', w=4), P('M92 138 H268 V154 H92 Z', '#3A4656', K, 6), C(90, 146, 8, 12, '#C9D2DC', K, 5), C(270, 146, 8, 12, '#C9D2DC', K, 5))
            maq += P('M104 154 H256 L276 209 H84 Z', '#38A79B', K, 7)+P('M112 162 H248', s='#7FD8CB', w=5)+platano(180, 190, -8, .62)
            b = lambda s, arriba: brazo(s, (38, 128 if arriba else 146), (60, 78) if arriba else (74, 136), 14 if arriba else 150, 'abierta' if arriba else 'puno', (112, 134), 30)
            cab = G(f'translate(180 {60+3*golpe}) rotate({-3 if golpe else 3}) scale(.84) translate(-180 -112)', self.cabeza(**p))
            torso = P('M104 210 C100 150 112 118 140 112 H220 C248 118 260 150 256 210 Z', PELO, K, 6)
            return self.svg(hojas, torso, cab, b(-1, golpe), b(1, not golpe), maq)
        return [q(i) for i in range(8)]
    def caricia(self):                  # seis cuadros: el que acaricia es él; busca piojos en la mano y se los come
        def m(x, y, g, s=1.12): return G(f'translate({x} {y}) scale({s})', mano(0, 0, borde=K, manga='#5B8DEF', giro=g))
        coge = lambda x, y, g, t='puno': ((40, 150), (x, y), g, t)
        h = corazon(38, 40, 1.4, borde=K)+corazon(322, 14, 1.7, borde=K)+corazon(300, -30, .9, borde=K)
        return [self.mono(m(180, 14, 0), ojo='abierto', mira=(0, -9), ceja=5), self.mono(ojo='grande', mira=(9, 0), boca='o', giro=4, medio=m(292, 92, 52), der=coge(38, 140, 30), izq=coge(60, 150, 20)),
            self.mono(ojo='medio', mira=(10, 7), giro=8, boca='w', medio=m(286, 112, 58), der=coge(40, 158, 30), izq=((70, 196), (182, 196), 62, 'abierta')),
            self.mono(bicho(66, 0, 1.5), rayas((30, -14, 16, -24), (102, -14, 116, -24), (66, -36, 66, -50)), ojo='grande', mira=(-10, -7), boca='abierta', ceja=8, izq=((36, 130), (62, 62), 0, 'puno'), medio=m(296, 96, 62), der=coge(36, 150, 20)),
            self.mono(ojo='cerrado', boca='llena', rubor=True, izq=((40, 176), (112, 188), 30, 'puno'), giro=-4, medio=m(306, 96, 62)+G('translate(98 128)', rayas((0, 0, -14, -8), (0, 14, -16, 16), c='#8CE04A'))),
            self.mono(h, ojo='feliz', boca='abierta', rubor=True, giro=3)]
    def caminar(self):                  # no toca el suelo: de liana en liana, un brazo cada vez
        PASO, LARGO, ALTO = 168, 124, -30
        def q(i):
            f = i % 4; u = f/4; dx = PASO*(.5-u); gx = 180+dx; sy = ALTO+math.sqrt(LARGO**2-dx**2); y = sy-50      # la mano se queda en su liana y el cuerpo pasa por debajo
            giro = (10, 4, -8, -4)[f]; cola = math.sin(math.tau*u)
            vs = ''.join(liana(x, -62, x-(0 if abs(x-gx) < 2 else 10), 58, 8*cola, (.62,)) for k in range(-1, 3) for x in [gx+PASO*k] if 4 < x < 356)
            agarra = ((gx*.55+180*.45+(6 if dx > 0 else -8), sy-LARGO*.42), (gx, ALTO+22), 'puno')
            libre = [((130, y+6), (gx-PASO+2, ALTO+22), 'puno'), ((112, y+66), (92, y+24), 'abierta'), ((112, y+84), (102, y+122), 'puno'), ((236, y+58), (270, y+20), 'abierta')][f]
            manos = [agarra, libre] if i < 4 else [libre, agarra]
            pies = [[((214, y+122), (244, y+126), -30), ((186, y+130), (214, y+140), -20)], [((208, y+126), (232, y+138), -20), ((172, y+132), (190, y+150), -8)], [((186, y+128), (170, y+148), 14), ((158, y+124), (134, y+140), 24)], [((206, y+124), (214, y+146), 0), ((164, y+128), (152, y+148), 14)]][f]
            return self.svg(vs, self.entero(180, y, manos, pies if i < 4 else pies[::-1], giro, 18, .58, ojo='feliz' if f == 2 else 'abierto', mira=(7, -3), boca='abierta' if f in (2, 3) else 'feliz'))
        return [q(i) for i in range(8)]
    def transformar(self):              # se agacha mirando la liana, da una voltereta hecho bola y ya cuelga
        bola = P(erizo(0, 0, 74, 72, [-150, -120, -92, -64, -38, -12, 14, 40, 66, 92, 118, 150], 13, 6), PELO, K, 6)+trama(0, 0, 72, 70, SOMBRA)+C(-52, -44, 20, 20, PELO, K, 6)+C(-52, -44, 11, 11, PIEL)+P('M-6 60 C38 60 62 24 52 -10', s=K, w=28)+P('M-6 60 C38 60 62 24 52 -10', s=PELO, w=22)+pie(-16, 62, .8, 170)+pie(34, -34, .8, 60)
        return [self.mono(liana(300, -62, 292, 10, 12, (.8,)), y=26, ojo='grande', mira=(9, -11), boca='dientes', izq=((44, 174), (46, 186), 0, 'nudillos'), der=((44, 174), (46, 186), 0, 'nudillos')),
            self.svg(capas(['M66 150 C40 100 56 34 108 4', 'M298 24 C326 70 318 128 284 162'], [(K, 17), ('#FFF3D6', 9)]), liana(250, -62, 256, -14, 0, ()), G('translate(180 88) rotate(-35)', bola)),
            self.svg(liana(214, -62, 208, 72, -8, (.95,)), self.entero(180, 66, [((234, 44), (212, 2)), ((150, 26), (208, 18))], [((206, 176), (218, 192), -6), ((168, 176), (164, 194), 4)], 6, 18, .6, ojo='grande', mira=(6, 0), boca='abierta'))]
    def bailar(self):                   # el mono de los platillos, con su cuerda dando vueltas
        def disco(x, y, rx, g=0): return G(f'translate({x} {y}) rotate({g})', C(0, 0, rx, 36, ORO, K, 7), C(0, 0, rx*.62, 23, 'none', '#D9930F', 4), C(0, 0, max(5, rx*.26), 11, '#FFF0A8', K, 4))
        fez = G('rotate(10 180 20)', P('M150 24 L157 -12 H205 L212 24 C196 32 166 32 150 24 Z', ROJO, K, 6), P('M152 16 C168 23 194 23 210 16', s=ORO, w=6), P('M181 -12 C196 -26 216 -20 223 -4', s=K, w=5), C(223, 3, 6, 9, ORO, K, 4))
        def llave(i): a = abs(math.cos(math.pi*i/4)); w = 8+18*a; return P('M236 60 L292 4', s=K, w=17)+P('M236 60 L292 4', s='#B9C4CF', w=9)+G('translate(298 -4) rotate(-45)', C(0, -w*.62, 13, w*.62, '#B9C4CF', K, 6), C(0, w*.62, 13, w*.62, '#B9C4CF', K, 6))
        def q(i):
            golpe = i % 2 == 0; alto = i in (2, 6); s = (-1, 1)[i//4]
            if golpe and not alto:      # choca delante del pecho
                b = ((50, 186), (140, 192), 60, 'puno'); d = disco(163, 180, 12, -6)+disco(197, 180, 12, 6); x = rayas((112, 140, 92, 122), (248, 140, 268, 122), (104, 172, 80, 172), (256, 172, 280, 172)); p = dict(y=-32, giro=5*s, boca='feliz')
            elif golpe:                 # y por encima de la cabeza
                b = ((36, 92), (120, 4), 60, 'puno'); d = disco(162, -10, 13, -6)+disco(198, -10, 13, 6); x = rayas((116, -34, 98, -46), (244, -34, 262, -46)); p = dict(y=14, giro=-5*s, boca='abierta')
            else:                       # abre los brazos
                b = ((40, 160), (48, 112), -10, 'puno'); d = disco(46, 92, 38)+disco(314, 92, 38); x = ''; p = dict(y=12, boca='dientes')
            n = nota(34, (-2, 20)[i//2 % 2], ROJO if s > 0 else '#5B8DEF', K) if golpe else ''
            br = brazo(-1, *b)+brazo(1, *b); cab = G(f'translate(0 {p["y"]}) rotate({p.get("giro", 0)} 180 190)', self.cabeza(ojo='feliz' if alto else 'grande', boca=p['boca'], rubor=True, ceja=4), fez)
            chaleco = P('M112 210 C108 184 116 164 136 154 L160 210 Z M248 210 C252 184 244 164 224 154 L200 210 Z', ROJO, K, 6)
            return self.svg(llave(i), self.cuerpo(False), chaleco, pie(134, 199)+pie(226, 199), cab, br if golpe or gatolib.SUELTO else '', G('', d), '' if golpe or gatolib.SUELTO else br, x, n)
        return [q(i) for i in range(8)]

if __name__ == '__main__': Simio.principal()
