"""Dibuja los estados de Bills: python3 libreto/bills.py shell/assets/cat/keyboard/bills [estado…]

El dios gato de la destrucción. Sin original en SVG: se dibuja todo, también idle/1 y teclear,
a partir de una ilustración.
Idea: es un dios vago, orgulloso y glotón. Todo le aburre menos comer, y lo cuentan sus orejas enormes.
"""
import math
import gatolib
from gatolib import alza, capas_patas, aplasta, dentro, vuelta, BAJO, C, G, Gato, P, capas, corazon, espejo, llamas, manaza, mano, nota

K, PIEL, SOMBRA, OREJA = '#1D1230', '#A187CB', '#7A60A6', '#6E4A86'
OJO, ORO, ORO2, AZUL, CINTA = '#FFD836', '#F2C230', '#FFE98A', '#1FA3E6', '#27408F'
NEGRO, BLANCO, NARANJA, BOTA = '#35313F', '#FFFFFF', '#FF8A24', '#86654F'
AURA, AURA2, AURA3, LENGUA, BOCA = '#8E3BE0', '#C063FF', '#F0B8FF', '#F2839B', '#4A1030'
FLAN, CARAMELO, HUMO = '#FFD978', '#A8541C', '#D9D3E4'

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba, con uñas oscuras
def abierta():
    d = 'M-11 -16 L-20 -38 M-1 -20 L-3 -47 M10 -17 L15 -41 M10 -7 L28 -17'
    return P(d, s=K, w=17)+C(0, -11, 16, 17, PIEL, K, 6)+P(d, s=PIEL, w=10)+P('M-21 -40 L-23 -46 M-3 -48 V-55 M16 -43 L18 -49 M30 -18 L36 -22', s=K, w=8)
def puno(): return P('M-16 -2 C-21 -24 -14 -32 0 -32 C15 -32 21 -23 17 -2 C9 7 -9 7 -16 -2 Z', PIEL, K, 6)+P('M-6 -29 V-17 M4 -30 V-17', s=SOMBRA, w=3.5)
def plana(): return P('M-9 4 L-11 -30 C-9 -48 -2 -54 3 -54 C9 -50 12 -40 11 -28 L9 4 Z', PIEL, K, 6)+P('M9 -8 L20 -24', s=K, w=15)+P('M8 -7 L19 -23', s=PIEL, w=8)
def nudillos(): return P('M-23 20 C-27 4 -15 -8 0 -8 C15 -8 27 4 24 20 Z', PIEL, K, 6)+P('M-16 17 V23 M1 17 V23 M17 17 V23', s=K, w=8)
MANOS = {'abierta': abierta, 'puno': puno, 'plana': plana, 'nudillos': nudillos}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(118, 200), w=19):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Flaco, con un aro arriba y otro en la muñeca."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca
    def aro(p, q, t, r):
        x, y = p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t; n = math.hypot(q[0]-p[0], q[1]-p[1]) or 1; u, v = -(q[1]-p[1])/n*r, (q[0]-p[0])/n*r
        return f'M{x-u:.0f} {y-v:.0f} L{x+u:.0f} {y+v:.0f}'
    s = capas(f'M{a} {b} L{c} {d} L{e} {f}', [(K, w+10), (PIEL, w)])+capas(aro(hombro, codo, .55, 11)+' '+aro(codo, muneca, .72, 11), [(K, 17), (ORO, 9)])+G(f'translate({e} {f}) rotate({giro})', MANOS[m]())
    s = espejo(s) if lado > 0 else s; return f'<g class="brazo{lado}">{s}</g>' if gatolib.SUELTO else s      # con nombre, para que anima.py no tome uno por otro
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``), con sus dos aros."""
    aro = lambda v: P(f'M-32 {v} H32 V{v+34} H-32 Z', ORO, K, 8)+P(f'M-22 {v+10} H10', s=ORO2, w=6)
    return G(f'translate({x} {y})', P('M-24 -14 H24 V880 H-24 Z', PIEL, K, 8), manaza(PIEL, SOMBRA, K), P('M-20 -10 H20 V30 H-20 Z', PIEL), aro(34), aro(300))

# ---- cosas
def rayas(*l, c=ORO2): return capas([' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l)], [(K, 15), (c, 8)])
def rombo(x, y, r, c, w=4): return P(f'M{x} {y-r*1.3:.0f} L{x+r} {y} L{x} {y+r*1.3:.0f} L{x-r} {y} Z', c, K, w)
def planeta(x, y, j, giro=0):
    d = C(0, 0, 21, 21, '#5CC8A0', K, 6)+P('M-12 -8 C-4 -14 4 -4 -2 0 C-8 4 -14 0 -12 -8 Z M4 6 C12 2 14 12 6 13 Z', '#2F7F78') if j else C(0, 0, 19, 19, '#FF9A5A', K, 6)+P('M-13 -6 H9 M-9 5 H14', s='#FFD0A0', w=5)+capas('M-30 9 C-14 17 18 5 30 -10', [(K, 13), (ORO2, 6)])
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f})', d)
def polvo(x, y, s, c):
    d = ' '.join(f'M{r*math.cos(a)-q:.0f} {r*math.sin(a):.0f} l{q} {-q} l{q} {q} l{-q} {q} Z' for a, r, q in ((.3, 26, 10), (1.2, 32, 8), (2.2, 25, 11), (3.1, 33, 8), (4.0, 22, 10), (4.9, 31, 11), (5.7, 36, 7)))
    return G(f'translate({x:.1f} {y:.1f}) scale({s:.2f})', P(d, c, K, 3))
def bola(x, y, r): return G(f'translate({x} {y}) scale({r/40:.2f})', C(0, 0, 40, 40, '#E8451F', K, 7*40/max(r, 40)), C(0, 0, 31, 31, NARANJA), C(-3, -3, 21, 21, '#FFCB45'), C(-6, -6, 10, 10, '#FFF6CF'))
def flan(x, y, s=1, ancho=1): return G(f'translate({x:.1f} {y:.1f}) scale({s*ancho:.3f} {s/ancho:.3f})', C(0, 24, 46, 9, BLANCO, K, 6), P('M-34 22 C-32 2 -26 -16 -20 -24 H20 C26 -16 32 2 34 22 C18 28 -18 28 -34 22 Z', FLAN, K, 6), P('M-27 -6 C-25 -16 -23 -20 -20 -25 C-8 -30 8 -30 20 -25 C23 -20 25 -14 27 -4 C20 6 16 -8 9 -2 C2 8 -4 -8 -12 0 C-18 8 -22 2 -27 -6 Z', CARAMELO, K, 5), P('M-12 -20 H-2', s='#E8A060', w=5))
def nube(l, c=HUMO): return G('', capas([f'M{x-r} {y} a{r} {r} 0 1 0 {2*r} 0 a{r} {r} 0 1 0 {-2*r} 0 Z' for x, y, r in l], [(K, 14)], c))
def crater(): return G('', P('M40 214 C70 196 100 184 126 178 C150 190 210 190 234 178 C262 184 292 196 320 214 Z', '#5B4A6B', K, 7), C(180, 182, 56, 11, '#2B1D3A', K, 6), P('M84 202 L104 194 M250 194 L276 203 M150 204 H172', s='#8B769C', w=6))

class Bills(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, ORO, AURA2
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.busto()

    # ---- la cabeza
    def oreja(self, lado, giro=0, largo=1):
        """``giro``: cuánto se abre hacia fuera; ``largo``: menos de 1, agachada."""
        aro = P('M88 42 L112 32', s=K, w=17)+P('M89 41.5 L111 32.5', s=ORO, w=9) if lado > 0 else ''
        d = G(f'translate(142 96) rotate({-giro:g}) scale(1 {largo:g}) translate(-142 -96)', P('M116 112 C92 76 82 33 100 8 C132 19 162 52 170 92 Z', PIEL, K, 7), P('M124 94 C108 66 100 40 106 22 C128 36 146 62 152 88 Z', OREJA), aro)
        return espejo(d) if lado > 0 else G('', d)
    def ojos(self, t, mira):
        r = ''
        for s in (-1, 1):
            x, y = 180+s*36, 119; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
            if t in ('feliz', 'cerrado'): r += P(f'M{q(-19, 5)} C{q(-10, -15)} {q(10, -17)} {q(21, 1)}' if t == 'feliz' else f'M{q(-20, 0)} C{q(-8, 12)} {q(10, 12)} {q(23, -5)}', s=K, w=8); continue
            if t == 'apretado': r += P(f'M{q(20, -13)} L{q(-14, 0)} L{q(20, 11)}', s=K, w=8); continue
            forma = {'calma': f'M{q(-24, 0)} L{q(27, -9)} C{q(25, 9)} {q(6, 16)} {q(-9, 13)} C{q(-18, 11)} {q(-23, 6)} {q(-24, 0)} Z',
                'abierto': f'M{q(-24, 3)} C{q(-14, -15)} {q(10, -22)} {q(28, -13)} C{q(27, 8)} {q(8, 18)} {q(-8, 15)} C{q(-18, 13)} {q(-23, 9)} {q(-24, 3)} Z',
                'grande': f'M{q(-23, 1)} C{q(-20, -24)} {q(22, -30)} {q(28, -6)} C{q(28, 16)} {q(4, 23)} {q(-9, 19)} C{q(-19, 16)} {q(-23, 10)} {q(-23, 1)} Z'}[t]
            dy = {'calma': 3, 'abierto': 0, 'grande': -2}[t]
            r += G('', P(forma, OJO, K, 6), C(x+s*1+mira[0], y+dy+mira[1]*(.4 if t == 'calma' else 1), *((5, 6) if t == 'grande' else (6, 7 if t == 'calma' else 10)), K), P(f'M{q(-26, 0)} L{q(29, -10)}', s=K, w=9) if t == 'calma' else '')
        return r
    def boca(self, t):
        if t == 'w': return P('M150 150 C160 161 174 160 180 151 C186 160 200 161 210 147', s=K, w=6)
        if t == 'o': return C(180, 157, 11, 10, BOCA, K, 6)
        if t == 'dientes': return P('M148 148 C164 154 196 154 212 146 C212 170 148 172 148 148 Z', BLANCO, K, 6)+P('M150 159 C166 163 196 162 210 157 M165 152 V167 M180 153 V168 M195 152 V167', s=K, w=3.5)
        if t == 'feliz': return P('M146 146 C160 155 200 155 214 144 C212 164 198 171 180 171 C162 171 148 165 146 146 Z', BOCA, K, 6)+P('M155 151 L160 162 L167 153 Z M193 153 L200 162 L205 150 Z', BLANCO)
        if t == 'bostezo': return P('M150 146 C160 136 200 136 210 146 C222 170 210 198 180 198 C150 198 138 170 150 146 Z', BOCA, K, 7)+P('M158 184 C164 168 196 168 202 184 C194 193 166 193 158 184 Z', LENGUA)+P('M156 146 L162 162 L171 143 Z M189 143 L198 162 L204 146 Z', BLANCO)
        return P('M146 146 C160 153 200 153 214 144 C218 190 142 192 146 146 Z', BOCA, K, 6)+P('M160 176 C168 164 192 164 200 176 C192 183 168 183 160 176 Z', LENGUA)+P('M154 150 L160 164 L168 152 Z M192 152 L200 164 L206 149 Z', BLANCO)
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False, orejas=(0, 0), agacha=1, encima=''):
        """``orejas``: cuánto se abre cada una; ``agacha``: su largo."""
        testa = P('M109 106 C112 80 146 70 180 70 C214 70 248 80 251 106 C258 122 253 140 238 150 C224 166 204 178 180 178 C156 178 136 166 122 150 C107 140 102 122 109 106 Z', PIEL, K, 7)
        surcos = P('M168 82 L172 96 M192 82 L188 96 M126 143 C134 150 142 152 148 150 M234 143 C226 150 218 152 212 150', s=SOMBRA, w=5)
        cejas = P('M116 100 C130 94 148 98 162 110 M244 100 C230 94 212 98 198 110', s=SOMBRA, w=8)
        nariz = P('M170 134 C176 130 184 130 190 134 C190 141 184 144 180 144 C176 144 170 141 170 134 Z', K)
        r = C(130, 141, 13, 7, '#E57FA8')+C(230, 141, 13, 7, '#E57FA8') if rubor else ''
        return G('', self.oreja(-1, orejas[0], agacha), self.oreja(1, orejas[1], agacha), testa, surcos, r, cejas, G('', self.ojos(ojo, mira)), G('', self.boca(boca)), nariz, encima)

    # ---- medio cuerpo tras la barra
    def cola(self, v=0):
        d = f'M250 216 C300 214 {338+v*4:.0f} 186 {332+v*7:.0f} 142 C{328+v*9:.0f} 112 {318+v*14:.0f} 96 {322+v*20:.0f} 74'
        return G('', capas(d, [(K, 25), (PIEL, 15)]))
    def cuerpo(self): return G('', P('M92 216 C94 190 118 182 146 178 H214 C242 182 266 190 268 216 Z', PIEL, K, 7), P('M116 216 C116 190 144 178 180 178 C216 178 244 190 244 216 Z', NEGRO, K, 16), P('M116 216 C116 190 144 178 180 178 C216 178 244 190 244 216', s=BLANCO, w=7), P('M132 214 L142 194 M150 214 L156 192 M228 214 L218 194 M210 214 L204 192', s=AZUL, w=8), rombo(180, 201, 10, NARANJA), P('M150 178 C166 187 194 187 210 178', s=K, w=16), P('M151 178 C166 186 194 186 209 178', s=ORO, w=8))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (62, 168), (48, 184), 0, 'nudillos'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*132} 214)', brazo(lado, (48, y+40), (48, y), 0, 'abierta', (48, 232)))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, medio='', cola=0, **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return (('' if cola is None else self.cola(cola))+G(f'translate({x*.4:g} {max(0, y)})' if x or y > 0 else '', self.cuerpo())+G(f'translate({x} {y}) rotate({giro} 180 185)' if x or y or giro else '', self.cabeza(**p))+medio+b(-1, izq)+b(1, der))
    def bills(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)
    def asoma(self, x, baja, *encima, **p): return self.svg(G(f'translate({x} {baja})', self.busto(izq=(), der=(), cola=None, **p)), *encima)

    # ---- estados
    def idle(self):                     # se aburre, bosteza como un león y una oreja se sacude sola
        q = self.bills
        return {1: q(top=0), 2: q(ojo='cerrado', y=5, orejas=(5, 5), cola=.4), 3: q(ojo='apretado', boca='bostezo', giro=-5, y=-6, orejas=(20, 20), agacha=.92, cola=1),
            4: q(ojo='cerrado', y=6, giro=3, orejas=(8, 8), cola=.3), 5: q(orejas=(0, 26), mira=(8, 0), cola=-.6), 6: q(orejas=(0, -4), mira=(4, 0), cola=-.2)}
    def hablando(self):                 # las orejas hablan más que él; el final le puede y bosteza
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return self.dichos(q(), q(boca='o', orejas=(9, -5)), q(boca='dientes', orejas=(-6, 10), giro=2), q(boca='abierta', orejas=(12, 12)), q(boca='feliz', orejas=(3, -9), giro=-2), q(ojo='cerrado', boca='bostezo', orejas=(-12, -12), y=-4, cola=.8))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda *a, **p: ''.join(a)+self.busto(izq=(), der=(), **p); k = (AURA, AURA2, AURA3)
        aura = llamas([(70, 214, 24, 130, -16), (118, 214, 30, 176, -10), (180, 214, 36, 196, 0), (242, 214, 30, 176, 10), (290, 214, 24, 130, 16)], K, 9, k)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 5)), q(aura, ojo='abierto', boca='abierta', mira=(0, 4), orejas=(8, 8), agacha=.95),
            alza(brazo, ((62, 168), (48, 184), 0, 'nudillos'), ((48, 156), (48, 98), -4, 'abierta'), self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        alto, bajo = ((48, 156), (48, 98), -4, 'abierta'), ((50, 166), (56, 206), 180, 'abierta')
        q = lambda l, **p: self.svg(self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, y=5, **p), top=0, bajo=BAJO)
        return [q(-1, mira=(-5, 5)), q(1, ojo='abierto', boca='abierta', mira=(5, 4))]
    def saludar(self):                  # las orejas cruzan la barra como dos aletas de tiburón, y emerge
        estela = lambda x, s: rayas((x, 196, x-s*34, 196), (x-s*8, 176, x-s*28, 176), c=AURA3)
        hola = lambda x, y, g: ((42, 134), (x, y), g, 'abierta'); fuera = ((44, 128), (46, 80), -12, 'abierta')
        return [self.asoma(-68, 136, orejas=(4, 4)), self.asoma(10, 116, estela(80, 1)), self.asoma(76, 126, estela(146, 1), orejas=(-4, -4)), self.asoma(0, 62, mira=(-7, 0)),
            self.bills(rayas((30, 190, 10, 178), (330, 190, 350, 178)), y=-8, ojo='abierto', boca='feliz', izq=fuera, der=fuera, orejas=(10, 10), cola=1),
            self.bills(izq=hola(46, 86, -14), boca='feliz', giro=-3, orejas=(8, 0), cola=.6), self.bills(izq=hola(60, 80, 14), ojo='feliz', boca='feliz', giro=3, orejas=(0, 8), cola=-.6), self.bills(izq=hola(46, 86, -14), boca='feliz', giro=-3, orejas=(8, 0), cola=.6)]
    def despedir(self):                 # se despide a su manera: lo destruye todo, y queda un cráter con su aro
        alza = lambda y: ((44, 130), (60, y), 6, 'abierta')
        boom = lambda r, c: P('M'+' L'.join(f'{180+(r if k % 2 else r*.66)*1.15*math.cos(math.tau*k/22):.0f} {150+(r if k % 2 else r*.66)*math.sin(math.tau*k/22):.0f}' for k in range(22))+' Z', c, K, 7)
        return [self.bills(izq=((42, 134), (46, 86), -14, 'abierta'), giro=-3, cola=.5), self.bills(bola(62, 10, 20), izq=alza(84), mira=(-7, -4), boca='feliz', orejas=(4, 0), cola=-.4),
            self.bills(bola(92, -4, 46), izq=alza(98), y=10, giro=5, mira=(-6, -6), ojo='abierto', boca='feliz', orejas=(-14, 10), cola=.8), self.bills(bola(160, 58, 108), izq=(), y=20, giro=6, ojo='feliz', boca='abierta', orejas=(0, 16), cola=1),
            self.svg(boom(146, '#E8451F'), boom(112, '#FFB52E'), boom(74, '#FFF3C0')), self.svg(crater(), nube([(180, 160, 34), (142, 96, 38), (222, 92, 40), (180, 58, 46)]), P('M150 74 C160 56 184 52 198 62 M208 104 C222 100 234 108 236 118', s='#A79BBA', w=7)),
            self.svg(capas('M214 150 C200 134 226 120 214 102 C204 86 224 76 218 62', [(K, 17), (HUMO, 9)]), crater(), G('translate(156 158) rotate(-14)', C(0, 0, 25, 13, 'none', K, 19), C(0, 0, 25, 13, 'none', ORO, 9), P('M-15 8 C-8 12 0 13 8 12', s=ORO2, w=4)))]
    def pensar(self):                   # bucle: le van pasando planetas y los deshace con la mano, uno tras otro
        def q(i):
            f = i/8; cosas = ''; mx = 0
            for j in range(2):
                u = (f+j/2) % 1
                if u < .5: v = u/.5; x = 396-334*v; cosas += planeta(x, -24+32*max(0, v-.72)/.28, j, -200*v if j else 12*math.sin(math.tau*v)); mx = 9-18*v
                elif u < .84: v = (u-.5)/.34; cosas += polvo(62, 8+16*v*v, .45+.85*v, '#5CC8A0' if j else '#FF9A5A')
            toca = 1-min(1, min(abs(f*2 % 1-.02), 1-abs(f*2 % 1-.02))/.2)
            return self.svg(self.busto(izq=((44, 136), (60, 84-14*toca), 4, 'abierta'), mira=(mx, -5), ojo='calma', boca='w', giro=2*math.sin(math.tau*f), orejas=(6*toca, 3*math.sin(math.tau*f*2)), cola=math.sin(math.tau*f)), cosas)
        return vuelta(q)
    def caricia(self):                  # le rascan la oreja, se derrite, cae en la cuenta y disimula
        m = lambda x, y, g=0: mano(x, y, borde=K, manga='#E0563F', giro=g)
        ron = lambda s: rayas((34, 96-6*s, 20, 88-6*s), (30, 122, 14, 122), c=AURA3)
        return [self.bills(m(104, -12), mira=(-6, -8), orejas=(-6, 6), cola=-.6), self.bills(m(96, 22), ojo='grande', boca='o', orejas=(14, 0), cola=1),
            self.bills(m(70, 58), ron(0), ojo='feliz', boca='feliz', rubor=True, giro=-9, x=-6, y=8, orejas=(30, 24), agacha=.86, cola=-.5), self.bills(m(90, 62), ron(1), ojo='feliz', boca='abierta', rubor=True, giro=-4, x=-2, y=11, orejas=(20, 30), agacha=.8, cola=1),
            self.bills(rayas((58, 44, 42, 30), (302, 44, 318, 30), (180, 36, 180, 14)), ojo='grande', boca='dientes', rubor=True, y=-8, cola=0), self.bills(corazon(318, 34, 1.3, borde=K), mira=(-9, 1), rubor=True, giro=-7, orejas=(0, 0), cola=.2)]

    # ---- de cuerpo entero
    def andando(self, i, *encima, sigue=True, **p):
        f = i/8; bota = -4*abs(math.sin(math.tau*f)); v = math.sin(math.tau*f)
        def pierna(u, c):               # el pie va hacia atrás apoyado y hacia delante en el aire
            u %= 1; x, y, g = (160-68*u*2, 194, 0) if u < .5 else (92+68*(u-.5)*2, 194-24*math.sin(math.pi*(u-.5)*2), 26*math.sin(math.pi*(u-.5)*2)); hx, hy = 126, 116+bota
            dx, dy = x-hx, y-10-hy; n = min(math.hypot(dx, dy), 79); h = math.sqrt(40**2-(n/2)**2); r = math.hypot(dx, dy); kx, ky = hx+dx/2+dy/r*h, hy+dy/2-dx/r*h; tx, ty = kx+(x-kx)*.42, ky+(y-10-ky)*.42
            return G('', capas(f'M{kx:.1f} {ky:.1f} L{x:.1f} {y-8:.1f}', [(K, 23), (PIEL, 13)]), capas(f'M{hx} {hy:.1f} L{kx:.1f} {ky:.1f} L{tx:.1f} {ty:.1f}', [(K, 45), (c, 36)]), G(f'translate({x:.1f} {y:.1f}) rotate({g:.0f})', P('M-11 11 L-10 -14 H8 L10 -5 C18 -3 26 3 27 11 Z', BOTA, K, 6), P('M-11 -12 H9', s=ORO, w=6)))
        t = lambda *c: G(f'translate(0 {bota:.1f})', *c)
        cola = G('', capas(f'M104 {112+bota:.1f} C62 {128+bota:.1f} {34+v*5:.1f} {112+v*4:.1f} {34+v*9:.1f} {78+v*3:.1f} C{34+v*11:.1f} {58:.1f} {44+v*13:.1f} {50:.1f} {42+v*17:.1f} {32:.1f}', [(K, 21), (PIEL, 12)]))
        torso = t(P('M106 112 C104 88 98 68 104 52 H150 C156 68 150 90 148 112 Z', PIEL, K, 6), P('M96 70 C98 48 114 42 128 42 C144 42 158 50 158 70 C140 82 112 82 96 70 Z', NEGRO, K, 13), P('M96 70 C98 48 114 42 128 42 C144 42 158 50 158 70 C140 82 112 82 96 70 Z', NEGRO, BLANCO, 5), rombo(134, 66, 7, NARANJA, 3), P('M102 104 H152 V120 H102 Z', CINTA, K, 6))
        faldon = G(f'translate(0 {bota:.1f}) rotate({-6*v-6:.1f} 138 116)', P('M124 118 H154 L157 158 L140 172 L122 158 Z', NEGRO, K, 11), P('M124 118 H154 L157 158 L140 172 L122 158 Z', NEGRO, ORO, 4), rombo(140, 135, 6, BLANCO, 3), rombo(140, 153, 6, NARANJA, 3))
        espalda = t(G('', capas('M110 60 L86 84 L106 104', [(K, 23), (PIEL, 14)]), P('M92 66 L104 78', s=K, w=15), P('M93 67 L103 77', s=ORO, w=8)))
        cab = G(f'translate(134 {14+bota:.1f}) rotate({3*v:.1f}) scale(.52) translate(-180 -120)', self.cabeza(orejas=(4+5*v, 4-5*v), **p))
        dulce = flan(284+5*v, 84+9*math.cos(math.tau*f), 1.15, 1+.07*math.sin(math.tau*f*2))+rayas((230, 58, 218, 48), (336, 52, 348, 42), (284, 32, 284, 18)) if sigue else ''
        return self.svg(cola, pierna(f+.5, '#1577AE'), pierna(f, AZUL), torso, faldon, espalda, cab, dulce, *encima)
    def caminar(self): return vuelta(lambda i: self.andando(i, ojo='grande', boca='abierta' if int(i) % 8 < 4 else 'feliz', mira=(7, 2)))
    def transformar(self):              # la cola le da vueltas como las vendas a una momia, y sale de cuerpo entero
        venda = lambda *l: ''.join(capas(d, [(K, 35), (PIEL, 25)])+P(d, s=SOMBRA, w=3, x=' stroke-dasharray="14 22"') for d in l)
        lia = self.bills(venda('M330 214 C340 176 250 176 180 188 C120 196 60 192 50 168'), y=2, ojo='abierto', mira=(0, 8), boca='o', izq=(), der=(), cola=None, orejas=(-4, -4))
        momia = self.svg(self.oreja(-1, -6), self.oreja(1, -6), P('M96 214 C78 150 96 84 180 78 C264 84 282 150 264 214 Z', PIEL, K, 7), venda('M112 96 C150 112 214 110 250 94'), G('', self.ojos('calma', (0, 0))), venda('M90 146 C130 166 230 164 270 142', 'M88 182 C130 202 230 200 272 178'), venda('M268 196 C312 196 330 160 316 128'), rayas((48, 120, 24, 112), (44, 150, 20, 152), (318, 80, 338, 68), c=AURA3))
        return [lia, momia, self.svg(aplasta(1.08, .86, dentro(self.andando(1, sigue=False, ojo='abierto', boca='feliz', mira=(6, 0))), cx=130))]
    def bailar(self):                   # danza egipcia: brazos en escuadra y la cabeza de un lado a otro
        arriba, abajo = ((50, 150), (66, 92), -78, 'plana'), ((50, 158), (88, 188), 82, 'plana')
        def q(i):
            golpe = i % 2 == 0; s = 1 if i % 4 < 2 else -1; doble = i >= 6
            izq, der = (arriba, abajo) if s > 0 else (abajo, arriba)
            if doble: izq = der = arriba
            n = nota((34, 306)[i//2 % 2], -6, ORO if i < 4 else AURA2, K) if golpe else ''
            return self.bills(n, x=18*s if golpe else -12*s, y=-4 if golpe else 7, izq=izq, der=der, ojo='feliz' if doble else 'calma', boca='feliz' if golpe else 'w', mira=(8*s, 0), orejas=(10 if golpe else 0,)*2, cola=s if golpe else -s, rubor=doble)
        return [q(i) for i in range(8)]

if __name__ == '__main__': Bills.principal()
