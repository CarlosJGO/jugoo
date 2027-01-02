"""Dibuja los estados del cúter: python3 libreto/cuter.py shell/assets/cat/keyboard/cuter [estado…]

Un cúter amarillo y negro de hoja segmentada, chulo y afilado. Se dibuja todo, también idle/1 y teclear.
Idea: presume de hoja, que sale y entra a clics (``h``, lo que asoma); lo demás sale de cortar cosas.
La hoja va detrás del mango y solo se desliza: así entra y sale entera sin recortes.
"""
import math
import gatolib
from gatolib import aplasta, alza, capas_patas, foto, grupo, mano, onda, Pieza, BAJO, C, G, Gato, P, capas, corazon, espejo, estrella

K, AMARILLO, OCRE, CLARO, NEGRO, GRAFITO = '#14141C', '#FFC814', '#E39A00', '#FFE98A', '#2B2D38', '#5B6177'
ACERO, FILO, MARCA, BLANCO, GRIS, COLOR, CHISPA = '#B4C0CF', '#FFFFFF', '#6F7C90', '#FFFFFF', '#C9CFDA', '#FF7F50', '#FF9D2E'
REPOSO = 74                             # lo que asoma la hoja en idle/1

# ---- la herramienta
def hoja(largo=134, marcas=5):
    """La punta en (146, 0), con el filo a la izquierda."""
    return G('', P(f'M146 0 L214 34 V{largo} H146 Z', ACERO, K, 7), P(f'M150 7 L164 14 V{largo} H150 Z', FILO), P(' '.join(f'M150 {26*k+2} L210 {26*k+32}' for k in range(1, marcas) if 26*k+32 < largo), s=MARCA, w=5))
def trozo(): return G('translate(-180 -30)', P('M146 0 L214 34 V60 L146 26 Z', ACERO, K, 7), P('M150 7 L164 14 V31 L150 24 Z', FILO))
def mango(b=240):
    """Cuerpo, boquilla y franjas de peligro. ``b``: dónde acaba por abajo."""
    rayas = ''.join(P(f'M{x} {b-18} L{x+18} {b-46} H{x+38} L{x+20} {b-18} Z', NEGRO) for x in (112, 148, 184))+P(f'M220 {b-18} L238 {b-46} H248 V{b-28} L240 {b-18} Z', NEGRO)
    return G('', P('M130 104 L140 74 H220 L230 104 Z', GRAFITO, K, 7), P('M150 82 H210', s=GRIS, w=5), P(f'M108 {b-14} V124 C108 104 118 97 134 97 H226 C242 97 252 104 252 124 V{b-14} C252 {b-4} 246 {b} 238 {b} H122 C114 {b} 108 {b-4} 108 {b-14} Z', AMARILLO, K, 8),
        P(f'M242 122 V{b-52}', s=OCRE, w=10), P('M121 124 C121 114 126 110 136 110 H168', s=CLARO, w=7), rayas)
def boton(h): return G(f'translate(0 {(REPOSO-h)*.42:.1f})', P('M246 122 H266 C273 122 276 126 276 132 V156 C276 162 273 166 266 166 H246 Z', GRAFITO, K, 7), P('M258 134 H267 M258 144 H267 M258 154 H267', s=K, w=4))

# ---- manos: guantes, con la muñeca en 0,0 y los dedos hacia arriba
def _guante(dedos, palma): return G('', capas(dedos, [(K, 23)]), P(palma, BLANCO, K, 7), capas(dedos, [(BLANCO, 13)]))
def abierta(): return _guante('M-10 -20 L-20 -42 M1 -22 L1 -48 M12 -20 L21 -41 M14 -8 L30 -18', 'M-17 -2 C-22 -26 -12 -32 1 -32 C14 -32 22 -24 17 -2 C8 5 -8 5 -17 -2 Z')
def puno(): return G('', P('M-20 -2 C-26 -27 -16 -37 0 -37 C17 -37 26 -27 20 -2 C10 6 -10 6 -20 -2 Z', BLANCO, K, 7), P('M-8 -33 V-20 M3 -34 V-20 M13 -31 V-20', s=K, w=4))
def posada(): return G('', P('M-26 14 C-30 -8 -16 -18 0 -18 C16 -18 30 -8 26 14 C14 20 -14 20 -26 14 Z', BLANCO, K, 7), P('M-9 14 V2 M9 14 V2', s=K, w=5))
def indice(): return _guante('M-8 -24 L-10 -50', 'M-18 -2 C-24 -26 -14 -34 0 -34 C16 -34 24 -25 18 -2 C8 5 -8 5 -18 -2 Z')
MANOS = {'abierta': abierta, 'puno': puno, 'posada': posada, 'indice': indice}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(114, 178)):
    """Coordenadas del lado izquierdo; el derecho es su espejo."""
    d = 'M{} {} L{} {} L{} {}'.format(*hombro, *codo, *muneca); r = capas(d, [(K, 26), (GRAFITO, 14)])+G(f'translate({muneca[0]} {muneca[1]}) rotate({giro})', MANOS[m]())
    r = espejo(r) if lado > 0 else r; return f'<g class="brazo{lado}">{r}</g>' if gatolib.SUELTO else r       # con nombre, para que anima.py no tome uno por otro
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): cuatro hojas, con las puntas en ±40 y ±14."""
    def cuchilla(b, p, q):              # la de fuera, inclinada; el filo mira hacia fuera
        l = -1 if p < 0 else 1; return P(f'M{p} {q} L{p-l*19} {q+22} L{b-l*11} -30 H{b+l*10} Z', ACERO, K, 6)+P(f'M{p} {q+9} L{b+l*6} -34', s=FILO, w=5)+P(' '.join(f'M{p+(b-p)*t+l*3:.0f} {q+(-30-q)*t:.0f} L{p+(b-p)*t-l*12:.0f} {q+(-30-q)*t+14:.0f}' for t in (.4, .7)), s=MARCA, w=4)
    franjas = ''.join(P(f'M-36 {v+34} L36 {v} V{v+34} L-36 {v+68} Z', NEGRO) for v in range(70, 830, 110))
    return G(f'translate({x} {y})', cuchilla(-29, -40, -128), cuchilla(29, 40, -128), cuchilla(-11, -14, -148), cuchilla(11, 14, -148), P('M-44 2 L-38 -42 H38 L44 2 Z', GRAFITO, K, 8), P('M-26 -28 H26', s=GRIS, w=5), P('M-40 0 H40 V880 H-40 Z', AMARILLO, K, 8), franjas, P('M-27 12 V56', s=CLARO, w=7))

# ---- lo que corta
def destello(x, y, r=20): return estrella(x, y, r, BLANCO, K, 5)
def tajo(x, y, r, giro=0, sx=1):
    """La estela del filo: media luna."""
    return G(f'translate({x} {y}) rotate({giro}) scale({sx} 1)', P(f'M{-r} {r*.5:.0f} C{-r*.7:.0f} {-r*.6:.0f} {r*.5:.0f} {-r*.9:.0f} {r} {-r*.1:.0f} C{r*.4:.0f} {-r*.5:.0f} {-r*.4:.0f} {-r*.3:.0f} {-r} {r*.5:.0f} Z', BLANCO, K, 7))
def media_nota(c, parte):
    """Una nota gorda; ``parte``: 0 el palo con su bandera, 1 la cabeza, 2 entera."""
    palo, cabeza = capas('M14 -4 V-56 C20 -40 40 -42 36 -18', [(K, 21), (c, 10)]), capas('M14 22 V-2', [(K, 21), (c, 10)])+C(0, 24, 20, 16, c, K, 6)
    return G('', palo if parte == 0 else cabeza if parte == 1 else palo+cabeza)

class Cuter(Gato):
    defs, marco, cx, borde, color1, color2 = '', '', 180, K, '#4FC3F7', '#FF6FA5'
    inclina = 4
    movido = {'pensar': None, 'caminar': None}
    def reposo(self): return self.cuter()

    # ---- la cara
    def ojos(self, t, mira=(0, 0)):
        r = ''
        for s in (-1, 1):
            x, y = 180+s*30, 138; f = t[(s+1)//2] if isinstance(t, tuple) else t
            if f == 'feliz': r += P(f'M{x-18} {y+8} C{x-12} {y-14} {x+12} {y-14} {x+18} {y+8}', s=K, w=8); continue
            if f == 'cerrado': r += P(f'M{x-18} {y} C{x-10} {y+11} {x+10} {y+11} {x+18} {y}', s=K, w=8); continue
            rx, ry, p = {'grande': (23, 26, 9)}.get(f, (22, 22, 11)); ojo = C(x, y, rx, ry, BLANCO, K, 6)+C(x+mira[0], y+mira[1]+(3 if f == 'calma' else 0), p, p+1, K)+C(x+mira[0]+4, y+mira[1]-(2 if f == 'calma' else 5), 3.5, 3.5, BLANCO)
            if f == 'calma': a, b = (y-3, y-9) if s < 0 else (y-9, y-3); ojo += P(f'M{x-24} {a} C{x-20} {y-34} {x+20} {y-34} {x+24} {b} Z', OCRE, K, 6)      # el párpado a media asta, que es lo que le da la chulería
            r += G('', ojo)
        return r
    def boca(self, t):
        if t == 'w': return P('M160 172 C174 182 196 180 208 164 M203 161 L213 166', s=K, w=7)
        if t == 'timida': return P('M166 172 C171 178 176 178 180 172 C184 178 189 178 194 172', s=K, w=6)
        if t == 'o': return C(180, 174, 9, 10, K)
        if t == 'feliz': return P('M150 164 C166 172 196 172 212 160 C210 180 198 190 180 190 C164 190 152 180 150 164 Z', BLANCO, K, 6)+P('M168 170 V187 M182 171 V188 M197 168 V184', s=K, w=4)
        return P('M150 164 C166 170 196 170 212 160 C212 184 198 194 180 194 C162 194 150 184 150 164 Z', '#7A1F2B', K, 6)+P('M160 168 C172 172 190 172 203 167 L201 175 H162 Z', BLANCO)
    def cara(self, ojo='calma', boca='w', mira=(0, 0), rubor=False):
        return G('', G('', self.ojos(ojo, mira)), G('', self.boca(boca)), C(130, 166, 13, 8, COLOR)+C(230, 166, 13, 8, COLOR) if rubor else '')
    def cabeza(self, ojo, boca, mira, rubor): return self.cara(ojo, boca, mira, rubor)

    # ---- medio cuerpo tras la barra
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (74, 176), (54, 188), 0, 'posada'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*130} 214)', brazo(lado, (50, y+40), (50, y), 0, 'abierta', (50, 232)))
    def cuter(self, h=REPOSO, x=0, y=0, giro=0, izq=None, der=None, **p):
        """``h``: lo que asoma la hoja. ``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return G(f'translate({x} {y}) rotate({giro} 180 207)' if x or y or giro else '', G(f'translate(0 {80-h})', hoja()), boton(h), mango(), self.cara(**p))+b(-1, izq)+b(1, der)
    def q(self, *encima, atras='', top=55, **p): return self.svg(atras, self.cuter(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # esconde la hoja, la saca a clics, le brilla el filo y te guiña un ojo
        q = self.q; clic = lambda x, y: capas(f'M{x} {y} l14 -10 M{x+2} {y+14} l18 0 M{x} {y+28} l14 10', [(K, 13), (CLARO, 6)])
        return {1: q(top=0), 2: q(h=6, ojo='abierto', mira=(0, -8), y=3), 3: q(clic(292, 128), h=34, ojo='abierto', mira=(0, -8), boca='o'), 4: q(clic(292, 114), h=66, ojo='abierto', mira=(0, -8), boca='o'),
            5: q(destello(146, -20, 26), h=100, ojo='feliz', boca='feliz', giro=-4, y=-2), 6: q(h=REPOSO, ojo=('calma', 'cerrado'), giro=3)}
    def hablando(self):                 # la hoja sale con cada sílaba, un clic más o un clic menos
        q = lambda boca, h=0, **p: self.cuter(REPOSO+h, izq=(), der=(), boca=boca, **p)
        return self.dichos(q('w'), q('o', 9), q('abierta', 18), q('timida', 4), q('feliz', 13, giro=2), q('abierta', 48, ojo='grande', giro=-4))
    def patas(self):
        c = lambda **p: self.cuter(izq=(), der=(), **p)
        return capas_patas(lambda *d: self.svg(*d, top=0, bajo=BAJO), c(mira=(0, 6)), c(ojo='grande', boca='feliz', mira=(0, 8)), alza(brazo, ((74, 176), (54, 188), 0, 'posada'), ((50, 172), (48, 118), -4, 'abierta'), self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        alto, bajo = ((50, 172), (48, 118), -4, 'abierta'), ((58, 172), (54, 208), 180, 'abierta')
        q = lambda l, **p: self.svg(self.cuter(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, y=3, **p), top=0, bajo=BAJO)
        return [q(-1, mira=(-5, 6)), q(1, ojo='grande', boca='feliz', mira=(5, 8))]
    def raja(self, a, b): return P(f'M{a} 207 L{b-10} 197 L{b} 203 L{b} 212 H{a} Z', CLARO, K, 6)
    def saludar(self):                  # la hoja asoma como una aleta y va abriendo la barra; salta por la raja y saluda
        aleta = lambda x, y, g=0: G(f'translate({x} {y}) rotate({g} 0 110) scale(-1 1) translate(-180 0)', hoja()); ch = lambda x, *l: ''.join(estrella(x+a, 190-b, r, CHISPA, K, 4) for a, b, r in l)
        hola = lambda g, **p: self.q(der=((44, 160), (40, 104), g, 'abierta'), **p)
        return [self.svg(aleta(48, 146), ch(48, (44, 6, 9))), self.svg(self.raja(20, 128), aleta(138, 122, 8), ch(138, (-48, 14, 11), (-66, 38, 8))), self.svg(self.raja(20, 246), aleta(256, 128, 10), ch(256, (-50, 12, 11), (-72, 40, 9), (-44, 62, 7))),
            self.svg(self.raja(20, 340), aplasta(.9, 1.12, self.cuter(h=20, ojo='grande', boca='abierta', izq=((60, 140), (50, 92), -14, 'abierta'), der=((60, 140), (50, 92), -14, 'abierta')), y=-14)),
            hola(-12, h=96, ojo='feliz', boca='feliz', giro=-4, y=-2), hola(16, h=66, boca='feliz', giro=3), hola(-12, h=96, ojo='feliz', boca='feliz', giro=-4, y=-2), self.q(destello(146, 8, 24), h=REPOSO, ojo=('calma', 'cerrado'), der=((44, 160), (40, 112), 10, 'indice'), giro=3)]
    def despedir(self):                 # parte la última cuchilla, te la deja clavada en la barra y se mete dentro
        t = lambda x, y, g=0, s=1: G(f'translate({x} {y}) rotate({g}) scale({s})', trozo()); clava = lambda g: t(180, 160, 50+g, 1.3)+P('M136 214 L150 200 L172 207 L186 198 L204 207 L222 201 L232 214 Z', CLARO, K, 6); corta = dict(izq=((58, 156), (52, 100), 0, 'puno'))
        return [self.q(izq=((48, 160), (46, 104), -10, 'abierta'), ojo='calma', boca='feliz', giro=3), self.q(h=92, izq=((66, 110), (128, 34), 62, 'puno'), ojo='abierto', mira=(-4, -9), boca='w', giro=-2),
            self.q(t(92, -6, -24), destello(150, 12, 24), h=58, ojo='feliz', boca='abierta', giro=5, **corta), self.q(t(52, 38, 0, .9), h=58, ojo=('cerrado', 'calma'), boca='feliz', giro=-3, **corta),
            self.svg(G('translate(0 104)', self.cuter(h=40, izq=(), der=(), ojo='calma', mira=(0, -4))), t(96, 60, 120, 1.05)), self.svg(clava(-12), capas('M124 132 L108 124 M122 160 H104 M236 132 L252 124 M238 160 H256', [(K, 14), (CLARO, 7)])), self.svg(clava(0), destello(222, 104, 26))]
    def caricia(self):                  # guarda la hoja para no hacerte daño, se derrite, y en cuanto te vas la saca de golpe
        m = lambda x, y, g=0: G(f'translate({x} {y}) rotate({g})', mano(0, 0, '#FFD0A6', '#5B8DEF', K).replace('V-134', 'V-340')); cor = lambda *l: ''.join(corazon(*c, borde=K) for c in l)      # la manga siempre igual, o anima.py la toma por otra
        return [self.q(m(180, -46), ojo='grande', mira=(0, -8), boca='o'), self.q(m(180, -26), h=26, ojo='grande', mira=(0, -8), boca='timida', y=4), self.q(m(168, 66, 4), h=0, ojo='feliz', boca='timida', rubor=True, y=8, giro=-4),
            self.q(m(194, 66, -4), cor((58, 60, 1.3), (306, 34, 1)), h=0, ojo='feliz', boca='feliz', rubor=True, y=8, giro=4), self.q(m(186, -30), cor((46, 18, 1), (316, 0, 1.2)), h=0, ojo=('abierto', 'cerrado'), mira=(0, -8), boca='timida', rubor=True, y=3),
            self.q(destello(146, -22, 28), h=102, ojo='calma', boca='w', giro=-3, y=-3)]
    def papel(self):
        """Bucle: una tira de papel sin fin pasa por el filo y sale partida en dos."""
        PAPEL, TINTA = '#F4F1E6', '#8FA3C8'; y0 = 2; g = 9
        mitad = lambda s: P(f'M152 {y0} L152 {y0+s*25} C110 {y0+s*25} 50 {y0+s*30} -30 {y0+s*30-6*(s < 0)+18*(s > 0)} L-30 {y0+s*12} C50 {y0+s*7} 110 {y0+s*4} 152 {y0} Z', PAPEL, K, 6); T = 78
        def marca(k, s):                # los renglones: entran por la derecha y salen por la izquierda, borrándose en las puntas
            fase = k/5; x = lambda f: 205-5*T*((f+fase) % 1); sube = lambda f: s*max(0, (180-(205+190-5*T*((f+fase) % 1)))*.03)
            return Pieza(P(f'M182 {y0+s*13} h34', s=TINTA, w=6), eje=(199, y0), x=lambda f: x(f)-25, y=sube, ve=lambda f: min(1, 5*((f+fase) % 1), 5*(1-(f+fase) % 1)))
        ladea = lambda *h: grupo(*h, eje=(180, 207), giro=lambda f: 1.6*onda(f, 5), y=lambda f: 1.5*onda(f, 10))
        return [Pieza(P(f'M152 {y0-25} H392 V{y0+25} H152 Z', PAPEL, K, 6)), Pieza(mitad(-1), eje=(152, y0), giro=lambda f: 1.2*onda(f, 5, .2)), Pieza(mitad(1), eje=(152, y0), giro=lambda f: 1.2*onda(f, 5, .6)), Pieza(P(f'M140 {y0-21} L166 {y0-21} V{y0+21} H140 V{y0+7} L156 {y0} L140 {y0-7} Z', PAPEL)), *(marca(k, s) for k in range(5) for s in (-1, 1)),
            ladea(Pieza(G('translate(0 -14)', hoja())), Pieza(boton(94)), Pieza(mango()), Pieza(G('', self.boca('w'))), Pieza(self.ojos('abierto', (-2, -8)), eje=(180, 138), ve=lambda f: 0 if .48 <= f < .52 else 1, corta=True), Pieza(self.ojos('cerrado'), ve=lambda f: 1 if .48 <= f < .52 else 0, corta=True)), Pieza(self.apoyada(-1)), Pieza(self.apoyada(1))]
    def pensar(self): return [self.svg(foto(self.papel(), i/40)) for i in range(8)]      # los renglones son iguales: con avanzar un hueco ya cierra

    # ---- de cuerpo entero: a ras de barra, con la hoja por delante abriendo un tajo
    def surca(self):
        chispa = lambda fase, dx, alto, r, c: Pieza(estrella(296, 196, r, c, K, 4), eje=(296, 196), x=lambda f: -dx*((f*2+fase) % 1), y=lambda f: -alto*math.sin(math.pi*.8*((f*2+fase) % 1)), giro=lambda f: 90*((f*2+fase) % 1), ve=lambda f: min(1, 2.4*(1-(f*2+fase) % 1), 9*((f*2+fase) % 1)))
        tumba = lambda *d: G('translate(158 128) rotate(113) scale(.62 .9) translate(-180 -160)', *d)
        pie = lambda x, y, fase: Pieza(capas(f'M{x} {y} L{x-34} {y-6}', [(K, 25), (GRAFITO, 13)])+G(f'translate({x-38} {y-8}) rotate(-80)', P('M-14 8 C-16 -12 4 -20 20 -8 C24 -2 22 8 16 8 Z', BLANCO, K, 6)), eje=(x, y), giro=lambda f: 16*onda(f, 2, fase))
        cuerpo = grupo(pie(104, 122, 0), pie(112, 92, .5), Pieza(tumba(G('translate(0 -14)', hoja()), boton(94), mango(226))), Pieza(G('translate(166 128) rotate(16) scale(.8) translate(-180 -150)', self.cara('calma', 'feliz', (6, 0)))),
            Pieza(capas('M150 92 L126 62 L142 34', [(K, 25), (GRAFITO, 13)])+G('translate(142 34) rotate(12)', puno()), eje=(150, 92), giro=lambda f: 8*onda(f, 2, .2)), eje=(300, 198), giro=lambda f: 2.2*onda(f, 2), y=lambda f: 1.5*onda(f, 2, .3))
        return [Pieza(P('M-30 204 L286 193 L300 201 V214 H-30 Z', CLARO, K, 6)), chispa(0, 110, 130, 17, CHISPA), chispa(.4, 210, 84, 14, CLARO), chispa(.7, -34, 90, 13, CHISPA), cuerpo]
    def fluido(self): return super().fluido() | {'caminar': (self.surca(), 960, 48, 0, 0), 'pensar': (self.papel(), 6000, 120, 350, 0)}
    def caminar(self): return [self.svg(foto(self.surca(), i/8)) for i in range(8)]
    def transformar(self):              # se agazapa, un tajo cruza la escena y sale tumbado
        return [self.svg(aplasta(1.1, .82, self.cuter(h=4, ojo='calma', boca='feliz', mira=(6, 0)))), self.svg(tajo(180, 122, 172, -14), destello(306, 66, 26), destello(66, 176, 18)), self.svg(aplasta(1.06, .9, foto(self.surca(), 0)))]
    def bailar(self):                   # en cada golpe le tiran una nota y la parte en dos en el aire
        COLORES = ('#4FC3F7', '#FF6FA5', '#7BE08A', '#B78BFF')
        def nota(d, c, y, parte=2, g=0, dx=0): return G(f'translate({180+d*(124+dx)-14} {y}) rotate({d*g}) scale({1.15})', media_nota(c, parte))
        def q(i):
            c = COLORES[(i+1)//2 % 4]; d = 1 if ((i+1)//2) % 2 == 0 else -1
            if i % 2: return self.q(nota(d, c, 10, 2, 10), h=30, y=9, ojo='abierto', mira=(d*8, -7), boca='w', giro=-d*5, izq=((58, 176), (58, 146), 10, 'puno'), der=((58, 176), (58, 146), 10, 'puno'))
            alto, bajo = ((48, 146), (44, 96), -12, 'puno'), ((56, 180), (58, 152), 10, 'puno')
            return self.q(tajo(180+d*112, 24, 66, d*-24, d), nota(d, c, 0, 0, 16, 4), nota(d, c, 72, 1, 60, 12), h=96, x=d*8, y=-3, giro=d*13, ojo='feliz', boca='abierta', izq=alto if d > 0 else bajo, der=alto if d < 0 else bajo)
        return [q(i) for i in range(8)]

if __name__ == '__main__': Cuter.principal()
