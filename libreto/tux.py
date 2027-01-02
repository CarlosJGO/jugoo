"""Dibuja los estados de Tux: python3 libreto/tux.py shell/assets/cat/keyboard/tux [estado…]

El pingüino de Linux, el clásico: sentado, gordito y con los pies por delante. Sin original en SVG: se dibuja todo.
Idea: acaba de comerse un arenque y no le falta nada en el mundo. El arenque es suyo de dos maneras: de comida y
escrito, ``><>``; al irse lo deja escrito en la terminal, y es el que se come al volver.

Tiene armario: cada distro es una prenda (``ROPA``) colgada de una percha, y las perchas siguen al cuerpo en todos
los estados. En cada reposo se pone la siguiente. Una distro nueva es una entrada más en ``ROPA``: nada más.
Las perchas: ``cabeza`` (encima), ``boca`` (en la comisura), ``cuello`` y ``panza``; ``centro``, el de la prenda.
"""
import math
from gatolib import BAJO, C, G, Gato, P, Pieza, aplasta, capas, alza, capas_patas, corazon, curva, entre, espejo, foto, grupo, linea, mano, onda, tramo

K, NEGRO, GRIS, FILO = '#0C101C', '#1C2233', '#3B4661', '#93AAD4'      # el filo, del color del hielo: así se ve en la barra negra
BLANCO, SOMBRA, PICO, PICO2, PICO3, BOCA, LENGUA = '#F8FAFF', '#C8D4EA', '#FFC928', '#F29A1C', '#FFE88A', '#8E1F2B', '#F0736F'
HIELO, HIELO2, AGUA, VERDE = '#D6F0FF', '#9AD3F5', '#2E6FA8', '#4BE08A'

# ---- el cuerpo
CUERPO = P('M180 92 C118 92 82 136 74 184 C70 208 84 217 112 217 H248 C276 217 290 208 286 184 C278 136 242 92 180 92 Z', NEGRO, FILO, 7)
PANZA = P('M180 112 C134 112 112 152 112 190 C112 206 122 212 140 212 H220 C238 212 248 206 248 190 C248 152 226 112 180 112 Z', BLANCO)+P('M122 192 C122 176 130 160 142 146', s=SOMBRA, w=9)
PIE = P('M-46 9 C-58 -8 -44 -27 -29 -20 C-22 -38 2 -40 8 -23 C22 -33 42 -22 37 -5 C48 0 46 12 36 12 H-38 Z', PICO, K, 7)+P('M-27 -18 C-24 -8 -24 -4 -25 2 M7 -20 C8 -10 7 -4 5 2', s=PICO2, w=6)
ALETA = P('M-18 2 C-26 32 -25 64 -8 96 C-1 106 9 103 14 92 C25 62 25 30 18 2 C12 -14 -12 -14 -18 2 Z', NEGRO, FILO, 7)
DENTRO = P('M-9 16 C-14 40 -13 62 -2 86 C2 90 5 88 7 82 C14 58 14 36 9 16 C4 8 -4 8 -9 16 Z', SOMBRA)      # por dentro es clara
HOMBRO, CAIDA = (78, 134), 34           # a cada lado del centro, y cuánto se abre la aleta apoyada

# ---- la cabeza
CABEZA = P('M180 0 C126 0 90 38 90 84 C90 126 126 146 180 146 C234 146 270 126 270 84 C270 38 234 0 180 0 Z', NEGRO, FILO, 7)+P('M112 50 C120 32 134 22 150 17', s=GRIS, w=9)
def dos(d): return d+espejo(d)
OJO = C(155, 62, 25, 30, BLANCO, K, 4)
PUPILA = C(163, 68, 10.5, 13, K)+C(159, 62, 4, 4.5, '#FFFFFF')
OJOS = {'calma': dos(OJO), 'grande': dos(C(154, 60, 28, 34, BLANCO, K, 4)+C(162, 62, 5.5, 6.5, K)),
    'brillo': dos(C(154, 61, 27, 32, BLANCO, K, 4)+C(160, 64, 17, 21, K)+C(154, 55, 7, 8, '#FFFFFF')+C(166, 74, 4, 4, '#FFFFFF')),
    'feliz': dos(P('M132 70 C138 42 166 42 174 70', s=BLANCO, w=10)), 'cerrado': dos(P('M132 62 C140 78 166 78 174 62', s=BLANCO, w=9)),
    'serio': dos(OJO+C(163, 70, 9, 10, K)+P('M126 28 H184 V60 L126 46 Z', NEGRO)+P('M130 46 L179 59', s=GRIS, w=8))}
def abre(h, w=42): return P(f'M{180-w} 108 C{180-w} {108+h} {180+w} {108+h} {180+w} 108 Z', PICO2, K, 7)+P(f'M{189-w} 108 C{190-w} {96+h} {170+w} {96+h} {171+w} 108 Z', BOCA)+P(f'M{180-w*.5:.0f} {102+h*.72:.0f} C{180-w*.2:.0f} {92+h*.6:.0f} {180+w*.2:.0f} {92+h*.6:.0f} {180+w*.5:.0f} {102+h*.72:.0f} Z', LENGUA)
BOCAS = {'w': P('M130 106 C140 150 220 150 230 106 Z', PICO2, K, 7)+P('M152 131 C168 138 192 138 208 131', s=PICO, w=5), 'o': abre(44, 30), 'abierta': abre(64), 'enorme': abre(100, 50)}
ALTO = P('M120 104 C130 84 160 78 180 78 C200 78 230 84 240 104 C228 117 206 122 180 122 C154 122 132 117 120 104 Z', PICO, K, 7)+P('M146 94 C158 87 170 86 180 86', s=PICO3, w=7)+C(169, 101, 3.5, 3, K)+C(191, 101, 3.5, 3, K)

# ---- cosas
def pez(c='#A9C4DE', c2='#4F7DB3'): return G('', P('M-36 0 L-68 -24 C-60 -7 -60 7 -68 24 Z', c2, K, 6), P('M-46 0 C-26 -31 24 -31 50 0 C24 31 -26 31 -46 0 Z', c, K, 6), P('M-36 -3 C-20 -23 20 -24 40 -4 C20 -10 -16 -10 -36 -3 Z', c2), P('M-26 11 C-10 20 12 20 26 12', s=BLANCO, w=6), P('M12 -10 C6 -2 6 6 12 13', s=c2, w=4), C(28, -5, 5.5, 5.5, '#FFFFFF', K, 3.5), C(29, -5, 2, 2, K))
COLA = G('', P('M30 0 L-2 -9 L-32 -26 C-24 -8 -24 8 -32 26 L-2 9 Z', '#4F7DB3', K, 6), P('M22 0 L4 -5 V5 Z', '#A9C4DE', '#A9C4DE', 5))      # lo que asoma del pico
def espina(): d = 'M-40 0 H26 M-20 -15 V15 M-4 -18 V18 M12 -15 V15 M-40 0 L-56 -16 M-40 0 L-56 16'; return G('', P(d, s=K, w=16), C(36, 0, 15, 14, BLANCO, K, 6), P(d, s=BLANCO, w=7), C(39, -3, 3, 3, K))
def disquete(): return G('', P('M-30 -30 H22 L30 -22 V30 H-30 Z', '#4F7BE8', K, 6), P('M-16 -28 H12 V-9 H-16 Z', SOMBRA, K, 4), P('M4 -24 V-14', s=K, w=5), P('M-19 28 V5 H19 V28 Z', BLANCO, K, 4), P('M-10 14 H10', s=SOMBRA, w=5))
def bota(): return G('', P('M-20 -34 H8 V-2 C26 0 34 10 32 28 H-20 Z', '#9A5B34', K, 6), P('M-24 28 H34', s=K, w=14), P('M-24 28 H34', s='#E3B27C', w=5), P('M-20 -24 H8', s='#E3B27C', w=7), P('M-2 -12 H8 M-2 -2 H8', s='#E3B27C', w=4))
LETRAS = 'M86 156 C80 142 56 144 54 158 C54 174 86 168 86 185 C86 202 60 202 52 188 M69 138 V208', 'M118 148 L144 173 L118 198 M196 144 L162 173 L196 202 M206 144 L240 173 L206 202'
def verde(d): return G('', P(d, s=K, w=23), P(d, s=VERDE, w=12))
CURSOR = P('M268 146 H290 V202 H268 Z', VERDE, K, 6)
def rayas(*l, c=PICO): return linea(' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l), c, K, 8, 7)
def carne(): return G('', P('M-36 -24 H36 V24 H-36 Z', '#FFE07A', K, 6), P('M-36 -24 H36 V-12 H-36 Z', '#E5484D'), P('M-9 -6 L-14 18 M9 -6 L4 18 M-19 1 H15 M-22 11 H12', s=K, w=5))      # el de root: #
def cria(): return G('', P('M-25 16 C-30 -12 -18 -32 2 -32 C22 -32 30 -14 27 16 Z', '#9AA8C2', K, 5), P('M-10 -10 C-10 -24 6 -24 9 -16 C14 -24 27 -20 24 -6 C22 6 -6 8 -10 -10 Z', BLANCO), C(2, -12, 3.5, 4, K), C(17, -12, 3.5, 4, K), P('M4 -5 H16 L10 3 Z', PICO, K, 3), P('M-18 -2 C-26 4 -30 8 -34 6', s=K, w=10), P('M-18 -2 C-26 4 -30 8 -34 6', s='#9AA8C2', w=4))

# ---- el armario
def copo(x, y, r, c): return P(' '.join(f'M{x} {y} L{x+r*math.cos(a):.1f} {y+r*math.sin(a):.1f} M{x+r*.55*math.cos(a):.1f} {y+r*.55*math.sin(a):.1f} L{x+r*.95*math.cos(a+.5):.1f} {y+r*.95*math.sin(a+.5):.1f}' for a in (math.pi/6+k*math.pi/3 for k in range(6))), s=c, w=4.5)
def remolino(x, y, r): return 'M'+' L'.join(f'{x+r*t*math.cos(t*11+.6):.1f} {y+r*t*math.sin(t*11+.6):.1f}' for t in (k/36 for k in range(2, 37)))
def hoja(g, s): return G(f'translate(180 2) rotate({g}) scale({s})', P('M0 0 C-30 -14 -30 -46 0 -70 C30 -46 30 -14 0 0 Z', '#87CF3E', K, 6), P('M0 -6 V-50 M0 -20 L-11 -30 M0 -20 L11 -30 M0 -34 L-8 -43 M0 -34 L8 -43', s='#4E9A2A', w=4.5))
ROPA = {
    'redhat': {'centro': (180, 0), 'cabeza': G('rotate(-7 180 20)', C(180, 24, 112, 22, '#EE1C25', K, 7), P('M112 28 C150 40 210 40 248 28', s='#A80F1A', w=8), P('M118 22 C112 -26 128 -58 156 -58 C170 -58 172 -46 184 -46 C196 -46 198 -58 212 -56 C238 -52 248 -22 242 22 C208 34 152 34 118 22 Z', '#EE1C25', K, 7),
        P('M116 0 C150 12 210 12 244 0 L243 21 C208 33 152 33 118 21 Z', '#15151C'), P('M136 -14 C136 -32 142 -42 152 -46', s='#FF7A78', w=8))},      # el sombrero de Shadowman
    'cachyos': {'centro': (180, 176), 'panza': G('translate(180 177) scale(1.22) translate(-180 -174)', P('M142 150 C158 145 202 145 218 150 C240 156 250 190 241 201 C230 210 217 194 207 188 H153 C143 194 130 210 119 201 C110 190 120 156 142 150 Z', '#0FD0AE', K, 6)
        +P('M142 157 C152 153 166 152 176 152', s='#9FF6E4', w=5)+P('M146 161 V181 M136 171 H156', s=K, w=7)+C(206, 171, 6.5, 6.5, '#FFD23F', K, 3)+C(223, 171, 6.5, 6.5, '#FF5C7A', K, 3)+C(180, 169, 6, 6, K))},      # el mando, apoyado en los pies
    'debian': {'centro': (292, 88), 'boca': P('M218 114 L276 94', s=K, w=14)+P('M218 114 L276 94', s=BLANCO, w=6)+C(298, 86, 33, 33, BLANCO, K, 7)+P(remolino(298, 86, 27), s='#D70A53', w=8)},      # su espiral es una piruleta
    'arch': {'centro': (180, -14), 'cabeza': P('M180 -70 C170 -36 140 12 104 42 C128 38 146 32 157 24 C162 4 198 4 203 24 C214 32 232 38 256 42 C220 12 190 -36 180 -70 Z', '#1793D1', K, 7)+P('M174 -36 C164 -12 150 8 136 22', s='#7FD0F7', w=7)},      # el logo entero, de gorro
    'ubuntu': {'centro': (190, 160), 'cuello': P('M212 150 L252 150 L268 206 L224 212 Z', '#C7401A', K, 7)+P('M88 118 C110 150 250 150 272 118 C288 134 288 158 274 168 C232 186 128 186 86 168 C72 158 72 134 88 118 Z', '#F0602A', K, 7)+P('M104 166 C134 174 164 176 190 175', s='#FFA67C', w=6)
        +C(240, 180, 14, 14, '#F0602A', BLANCO, 6)+C(240, 163, 5.5, 5.5, BLANCO)+C(225, 190, 5.5, 5.5, BLANCO)+C(255, 190, 5.5, 5.5, BLANCO)},      # bufanda, con los tres amigos en corro
    'mint': {'centro': (180, -20), 'cabeza': hoja(-52, .86)+hoja(50, .78)+hoja(-4, .98)},      # le ha brotado una menta
    'nixos': {'centro': (180, 40), 'cabeza': P('M92 74 C84 -34 276 -34 268 74', s=K, w=22)+P('M92 74 C84 -34 276 -34 268 74', s='#5277C3', w=11)+''.join(C(x, 80, 32, 34, '#7EBAE4', K, 7)+copo(x, 80, 23, BLANCO) for x in (86, 274))},      # orejeras, cada una con su copo
}

fijo = lambda v: v if callable(v) else lambda f: v
por = lambda f, *l: next((v for (a, b), v in l if a <= f < b), 0)
class Tux(Gato):
    marco = 'translate(180 207) scale(.9) translate(-180 -207)'
    borde, color1, color2 = K, PICO, HIELO2
    trajes = tuple(ROPA)
    def reposo(self): return foto(self.monta(), 0)
    def siguiente(self, n=1): l = ('',)+self.trajes; return l[(l.index(self.traje)+n) % len(l)]

    # ---- las piezas
    def percha(self, sitio, ropa=None, **mov):
        """Lo que cuelga de ahí. ``ropa``: {traje: cuándo se ve}; si no, lo que lleva puesto."""
        r = []
        for t, v in (ropa or {self.traje: 1}).items():
            if d := ROPA.get(t, {}).get(sitio): r.append(Pieza(d, **mov) if v == 1 else Pieza(d, corta=True, quieta=int(t == self.traje), ve=v, **mov))
        return r
    def cab(self, ojos='calma', boca='w', mira=(0, 0), ropa=None, extra=(), **mov):
        """``ojos`` y ``boca``: uno, o {cuál: cuándo se ve}. ``extra``: piezas que van con la cabeza, encima del pico."""
        def l(q, que, base): return [grupo(Pieza(que[n]), n == 'calma' and grupo(Pieza(PUPILA), Pieza(espejo(PUPILA)), x=mira[0], y=mira[1]), corta=True, quieta=int(n == base), ve=v) for n, v in ({q: 1} if isinstance(q, str) else q).items()]
        return grupo(Pieza(CABEZA), *l(ojos, OJOS, 'calma'), *l(boca, BOCAS, 'w'), Pieza(ALTO), *self.percha('boca', ropa), *extra, *self.percha('cabeza', ropa), **{'eje': (180, 146)} | mov)
    def ala(self, lado, giro=CAIDA, largo=1):
        """Una aleta desde el hombro: a 34 descansa, a 90 está en cruz y a 150, en alto enseñando lo de dentro."""
        g = fijo(giro); x, y = 180+lado*HOMBRO[0], HOMBRO[1]
        dentro = [] if not callable(giro) and giro < 80 else [Pieza(G(f'translate({x} {y})', DENTRO), corta=True, quieta=0, ve=lambda f: int(g(f) > 80))]
        return grupo(Pieza(G(f'translate({x} {y})', ALETA)), *dentro, eje=(x, y), giro=lambda f: -lado*g(f), sy=largo)
    def torso(self, ropa=None, pies=(0, 0), **mov):
        pie = lambda s, g: Pieza(G(f'translate({180+s*62} 199) scale({s} 1)', PIE), eje=(180+s*40, 207), giro=g)
        return grupo(Pieza(CUERPO+PANZA), pie(-1, pies[0]), pie(1, pies[1]), *self.percha('panza', ropa), *self.percha('cuello', ropa), **mov)
    def monta(self, cab=None, izq=CAIDA, der=CAIDA, ropa=None, medio=(), **torso): return [self.torso(ropa, **torso), cab or self.cab(ropa=ropa), *medio, self.ala(-1, izq), self.ala(1, der)]
    def fotos(self, l, n): return [self.svg(foto(l, k/n)) for k in range(n)]

    # ---- teclear y hablar
    def apoyada(self, lado, alza=0): return foto([self.ala(lado)], 0)
    def sin_alas(self, *encima, **p): return foto([self.torso(), self.cab(**p), *encima], 0)
    def patas(self): return capas_patas(lambda *c: self.svg(*c, bajo=BAJO), self.sin_alas(mira=(0, 9)), self.sin_alas(ojos='grande', boca='abierta', y=-4), lambda l, u: foto([self.ala(l, CAIDA+92*u)], 0))
    def teclear(self):                  # de respaldo
        return [self.svg(self.sin_alas(mira=(0, 9), giro=l*3), *(foto([self.ala(s, CAIDA if s == l else 142)], 0) for s in (-1, 1)), bajo=BAJO) for l in (-1, 1)]
    def hablando(self):                 # con la boca llena: la cola del arenque aletea en cada sílaba, y al final se le escapa
        cola = lambda g, s=1: Pieza(G(f'translate(112 118) rotate({g}) scale({s})', COLA))
        q = lambda g, boca, giro=0: self.sin_alas(boca=boca, giro=giro, extra=[cola(g)])
        return self.dichos(self.sin_alas(), q(28, 'o', -2), q(-24, 'abierta', 2), q(6, 'w', -1), q(-44, 'o', 2), self.sin_alas(Pieza(G('translate(62 20) rotate(-62)', pez())), Pieza(rayas((98, 78, 112, 92), (58, 86, 62, 102))), ojos='grande', boca='enorme', giro=5, y=-8))

    # ---- por piezas
    def fluido(self): return {'idle': (self.armario(), 3600, 108, 0), 'pensar': (self.pesca(), 5200, 130, 350), 'caminar': (self.tobogan(), 960, 32, 0), 'caricia': (self.sudo(), 3800, 114, 0), 'bailar': (self.saltos(), 2720, 96, 350, 4), 'saludar': (self.desayuno(), 3000, 120, 0, 0, 1)}
    def armario(self):                  # se zambulle tras la barra, rebusca, salen cosas volando y asoma con la siguiente
        ropa = {self.traje: entre((0, .46)), self.siguiente(): entre((.46, 2))}
        y = tramo((.03, 0), (.08, 12), (.13, -26), (.22, 290), (.56, 290), (.66, -13), (.72, 6), (.77, 0)); sy = tramo((.03, 1), (.08, .88), (.13, 1.06), (.22, 1), (.56, 1.02), (.66, 1.02), (.71, .92), (.77, 1))
        luce = tramo((.72, 0), (.78, 1), (.9, 1), (.96, 0)); a = lambda f: CAIDA+70*max(0, 1-abs(f-.16)/.07)
        todo = grupo(*self.monta(self.cab({'calma': entre((0, .1), (.94, 2)), 'grande': entre((.1, .5), (.5, .7)), 'feliz': entre((.7, .94))}, {'w': entre((0, .1), (.94, 2)), 'o': entre((.1, .5)), 'abierta': entre((.5, .94))}, ropa=ropa, giro=lambda f: 7*luce(f)*onda(f*6)),
            lambda f: a(f)+112*luce(f), lambda f: a(f)+112*luce(f), ropa), y=y, sy=sy)
        def vuela(d, t0, x0, x1, alto, giro, centro=(0, 0), dura=.24):
            u = lambda f: max(0, min(1, (f-t0)/dura)); return Pieza(d, eje=centro, quieta=0, corta=True, ve=entre((t0, t0+dura)), x=lambda f: x0+(x1-x0)*u(f)-centro[0], y=lambda f: 262-alto*4*u(f)*(1-u(f))-centro[1], giro=lambda f: giro*u(f), sx=.86, sy=.86)
        mia = ROPA.get(self.traje); suelta = vuela(''.join(mia.get(s, '') for s in ('panza', 'cuello', 'boca', 'cabeza')), .2, 170, 90, 200, -200, mia['centro']) if mia else vuela(espina(), .2, 170, 90, 200, -300)
        return [todo, suelta, vuela(bota(), .27, 200, 296, 220, 320), vuela(disquete(), .34, 150, 54, 170, -260), vuela(pez(), .41, 190, 246, 230, 400)]
    def pesca(self):                    # pesca en un agujero en el hielo: un disquete, una bota… y vuelve a echar la caña
        L = 138; X, Y = 322, 52         # el sedal y la punta de la caña
        sube = lambda f: tramo((.12, 0), (.2, 1), (.38, 1), (.46, 0))(f)+tramo((.62, 0), (.7, 1), (.88, 1), (.96, 0))(f); pica = lambda f: onda(f, 26)*(por(f, ((.06, .13), 1), ((.56, .63), 1)))
        g = lambda f: -6*sube(f)+3.5*pica(f); tx = lambda f: 74*math.sin(math.radians(g(f)))*1.2; largo = lambda f: 1-.6*sube(f)
        cosa = lambda d, a, b: Pieza(d, eje=(0, -34), quieta=0, corta=True, ve=entre((a, b)), x=lambda f: X+tx(f), y=lambda f: Y+L*largo(f)+30, giro=lambda f: 14*onda(f, 9)*sube(f), sx=.9, sy=.9)
        sedal = Pieza(P(f'M{X} {Y} V{Y+L}', s=K, w=7)+P(f'M{X} {Y} V{Y+L}', s=BLANCO, w=3.5), eje=(X, Y), quieta=0, x=tx, sy=largo)
        cana = Pieza(P(f'M252 196 L{X} {Y}', s=K, w=15)+P(f'M252 196 L{X} {Y}', s='#C98B4B', w=7)+C(268, 166, 9, 9, '#E5484D', K, 5), eje=(252, 196), quieta=0, giro=g)
        raro = lambda f: por(f, ((.22, .38), 1)); no = lambda f: por(f, ((.72, .88), 1))
        tux = grupo(*self.monta(self.cab({'calma': entre((0, .12), (.38, .62), (.9, 2)), 'grande': entre((.12, .38)), 'serio': entre((.62, .9))}, {'w': entre((0, .12), (.38, 2)), 'o': entre((.12, .38))}, (lambda f: 7+2*onda(f), lambda f: 6), giro=lambda f: 4+2*onda(f, 2)-5*sube(f)*raro(f), x=lambda f: 9*onda(f, 14)*no(f)), der=lambda f: 24-14*sube(f)), x=-34)
        hoyo = Pieza(C(X-2, 203, 48, 15, HIELO, K, 6)+C(X-2, 203, 30, 8, AGUA), quieta=0, eje=(X, 207)); borde = Pieza(P(f'M{X-50} 203 C{X-46} 220 {X+42} 220 {X+46} 203 L{X+28} 205 C{X+18} 213 {X-22} 213 {X-32} 205 Z', HIELO), quieta=0, eje=(X, 207))
        return [hoyo, sedal, cosa(disquete(), .13, .45), cosa(bota(), .63, .95), borde, tux, cana]
    def sudo(self):                     # sin permiso no se toca: la mano saca el carné de root y entonces se derrite
        alto = tramo((.12, 0), (.17, 1), (.3, 1), (.36, 0)); firme = tramo((.44, 0), (.48, 1), (.54, 1), (.59, 0)); gusto = tramo((.62, 0), (.67, 1), (.88, 1), (.94, 0))
        my = tramo((.02, -360), (.13, -58), (.28, -50), (.37, -360), (.45, -66), (.56, -66), (.65, -14), (.89, -14), (.98, -360)); mx = lambda f: 180+26*onda(f, 11)*gusto(f)+5*onda(f, 20)*por(f, ((.15, .28), 1))
        todo = self.monta(self.cab({'calma': entre((0, .1), (.94, 2)), 'serio': entre((.1, .4)), 'brillo': entre((.4, .62)), 'feliz': entre((.62, .94))}, {'w': entre((0, .42), (.56, .66), (.92, 2)), 'o': entre((.42, .56)), 'abierta': entre((.66, .92))}, (0, lambda f: -7*por(f, ((.03, .1), 1))),
            giro=lambda f: 6*onda(f, 11)*gusto(f), y=lambda f: 9*gusto(f)-4*alto(f)), lambda f: CAIDA+26*gusto(f)*abs(onda(f, 6)), lambda f: CAIDA+118*alto(f)+112*firme(f)+26*gusto(f)*abs(onda(f, 6)), sy=lambda f: 1-.06*gusto(f), pies=(lambda f: 9*gusto(f)*onda(f, 9), lambda f: -9*gusto(f)*onda(f, 9)))
        carnet = Pieza(carne(), eje=(0, 0), quieta=0, corta=True, ve=entre((.36, .6)), x=18, y=lambda f: 30+16*tramo((.56, 0), (.6, 1))(f), giro=lambda f: -8+5*onda(f, 8), sx=1.1, sy=1.1)
        pop = lambda x, y, q: Pieza(corazon(0, 0, 1.3, borde=K), eje=(0, 0), quieta=0, x=x, y=lambda f: y-40*max(0, (f-q)/.14), ve=tramo((q, 0), (q+.02, 1), (q+.09, 1), (q+.14, 0)))
        prohibe = Pieza(rayas((318, 26, 338, 10), (330, 54, 356, 48), (296, 4, 304, -18), c='#FF5C5C'), quieta=0, corta=True, ve=entre((.17, .28)))
        return [*todo, prohibe, pop(52, 70, .68), pop(318, 60, .74), pop(40, 40, .8), grupo(Pieza(mano(0, 0, manga='#4BA3F0', borde=K)), carnet, quieta=0, corta=True, ve=entre((.02, .98)), x=mx, y=my)]
    def saltos(self):                   # de distro en distro, literalmente: un salto por golpe, y cae con otra puesta
        t = lambda f: f*4 % 1; aire = lambda f: 4*t(f)*(1-t(f)); d = lambda f: math.cos(math.pi*4*f); cae = lambda f: max(0, 1-min(t(f), 1-t(f))/.14)
        ropa = {self.siguiente(n): entre(*(((n-.5)/4, (n+.5)/4),) if n else ((0, .125), (.875, 2))) for n in range(4)}
        sube = lambda f: 62+84*aire(f); pie = lambda s: lambda f: s*24*aire(f)
        cab = self.cab({'calma': entre((0, .125), (.875, 2)), 'feliz': entre((.125, .375), (.625, .875)), 'grande': entre((.375, .625))}, {'w': entre((0, .1), (.9, 2)), 'abierta': entre((.1, .9))}, ropa=ropa, giro=lambda f: 5*d(f), y=lambda f: -6*aire(f)+5*cae(f))
        return [grupo(*self.monta(cab, sube, sube, ropa, pies=(pie(1), pie(-1))), x=lambda f: 15*d(f), y=lambda f: -46*aire(f), giro=lambda f: 4*d(f), sx=lambda f: .84+.06*cae(f), sy=lambda f: .84-.08*cae(f))]
    def desayuno(self):                 # el pez escrito se vuelve de verdad, Tux sale de un salto y se lo traga
        cambia, traga = .24, .5; pop = lambda f: 1+.3*max(0, 1-abs(f-cambia-.03)/.04)
        texto = grupo(Pieza(verde(LETRAS[0]), quieta=0, corta=True, ve=entre((.02, cambia+.06))), Pieza(verde(LETRAS[1]), quieta=0, corta=True, ve=entre((0, cambia))), Pieza(CURSOR, quieta=0, corta=True, ve=entre((0, .07), (.12, .18), (.22, .28))))
        px = curva((cambia, 182), (.38, 200), (traga, 180), (1, 180)); py = curva((cambia, 173), (.3, 150), (.38, -46), (.44, -20), (traga, 104), (1, 104)); pg = tramo((cambia, 0), (.3, -30), (.42, 90), (1, 90))
        come = Pieza(pez(), eje=(0, 0), quieta=0, corta=True, ve=entre((cambia, traga)), x=px, y=py, giro=pg, sx=pop, sy=lambda f: pop(f)*(1-.7*max(0, (f-.47)/.03)))
        sale = tramo((.33, 290), (.43, -24), (.48, 4), (.52, 0)); lleno = tramo((.5, 0), (.56, 1), (.62, .5), (.68, .8), (.96, 0)); hola = tramo((.62, 0), (.68, 1), (.92, 1), (.98, 0))
        cab = self.cab({'calma': entre((0, .3), (.95, 2)), 'grande': entre((.3, .5)), 'cerrado': entre((.5, .62)), 'feliz': entre((.62, .95))}, {'enorme': entre((0, .5)), 'w': entre((.5, .64), (.94, 2)), 'abierta': entre((.64, .94))}, ropa={self.traje: 1}, giro=lambda f: 4*hola(f)*onda(f, 8), y=lambda f: 9*max(0, 1-abs(f-.55)/.05))
        tux = grupo(*self.monta(cab, der=lambda f: CAIDA+hola(f)*(112+18*onda(f, 9)), sx=lambda f: 1+.1*lleno(f)), quieta=0, y=sale)
        return [tux, texto, come]

    # ---- tumbado, a lo torpedo
    def panza_abajo(self, rema=lambda f: 62, patea=lambda f: 0, ojos='feliz', boca='abierta', **mov):
        pie = lambda y, s, g: Pieza(G(f'translate(92 {y}) rotate(-96) scale({s*.72:g} .72)', PIE), eje=(104, y), giro=g)
        cuerpo = P('M84 166 C84 122 132 102 196 106 C250 110 290 134 290 168 C288 200 240 210 190 210 C130 210 84 204 84 166 Z', NEGRO, FILO, 7)+P('M104 190 C140 200 230 204 282 184 C262 208 226 207 190 207 C146 207 118 204 104 190 Z', BLANCO)
        lleva = lambda s, x, y, e, g=0: [Pieza(G(f'translate({x} {y}) rotate({g}) scale({e})', G(f'translate({-ROPA[self.traje]["centro"][0]} {-ROPA[self.traje]["centro"][1]})', d.dibujo))) for d in self.percha(s)]
        cara = grupo(*[Pieza(G('translate(0 0)', d.dibujo)) for d in self.percha('cuello')], self.cab(ojos, boca), x=92, y=56, sx=.66, sy=.66, eje=(180, 76))
        ala = grupo(Pieza(G('translate(196 142)', ALETA)), eje=(196, 142), giro=rema, sy=.84)
        return grupo(pie(154, 1, patea), pie(184, -1, lambda f: -patea(f)), Pieza(cuerpo), *lleva('panza', 168, 98, .74, -6), cara, ala, **mov)
    def tobogan(self, hielo=True):      # de panza por el hielo, con sus procesos hijos detrás; el último va al revés
        raya = lambda fase, y, l: Pieza(P(f'M0 {y} H{l}', s='#FFFFFF', w=5), eje=(0, 207), quieta=0, x=lambda f: 400-600*((f+fase) % 1))
        suelo = [Pieza(P('M-30 200 H392 V216 H-30 Z', HIELO2, HIELO2, 4)), raya(0, 203, 46), raya(.33, 204, 30), raya(.66, 203, 60)] if hielo else []
        nieve = [Pieza(C(0, 0, r, r, '#FFFFFF', HIELO2, 4), eje=(0, 0), quieta=0, x=lambda f, s=s: 318+46*((f*2+s) % 1), y=lambda f, s=s: 198-88*((f*2+s) % 1)*(1-(f*2+s) % 1), sx=lambda f, s=s: .3+.7*math.sin(math.pi*((f*2+s) % 1)), sy=lambda f, s=s: .3+.7*math.sin(math.pi*((f*2+s) % 1))) for s, r in ((0, 8), (.35, 6), (.7, 7))] if hielo else []
        crias = [Pieza(G(f'translate({x} 186) scale({s} 1)', cria()), eje=(x, 204), y=lambda f, q=q: -7*abs(onda(f, 1, q)), giro=lambda f, q=q: 6*onda(f, 1, q)) for x, s, q in ((0, -1, .3), (50, 1, 0))] if hielo else []
        return [*suelo, *crias, self.panza_abajo(lambda f: 66+30*onda(f, 2), lambda f: 14*onda(f, 2), x=5, y=lambda f: -2+2*onda(f, 2), giro=lambda f: 1.5*onda(f, 1, .2)), *nieve]
    def caminar(self): return self.fotos(self.tobogan(), 8)
    def transformar(self):              # se deja caer de panza, rebota y la barra se hiela
        return [self.svg(aplasta(1.06, .86, foto(self.monta(self.cab('feliz', giro=8), 84, 84), 0))),
            self.svg(foto([self.panza_abajo(lambda f: 128, lambda f: 16, 'grande', 'abierta', eje=(190, 150), x=2, y=-58, giro=20)], 0), rayas((52, 66, 32, 44), (96, 34, 84, 8), (30, 112, 2, 104), c=HIELO)),
            self.svg(P('M-30 200 H392 V216 H-30 Z', HIELO2), aplasta(1.06, .86, foto([self.panza_abajo(lambda f: 104, ojos='cerrado', x=5)], 0)), *(C(x, y, r, r, '#FFFFFF', HIELO2, 4) for x, y, r in ((48, 176, 11), (28, 146, 7), (72, 138, 6), (344, 170, 10), (362, 138, 7))))]

    # ---- cuadros
    def idle(self): return {1: self.svg(self.reposo())} | {k+2: self.svg(foto(self.armario(), f)) for k, f in enumerate((.16, .3, .42, .5, .64, .84, 1))}
    def saludar(self): return [self.svg(foto(self.desayuno(), f)) for f in (.03, .2, .29, .4, .47, .56, .72, .8)]
    def pensar(self): return [self.svg(foto(self.pesca(), f)) for f in (0, .09, .2, .3, .5, .6, .72, .8)]
    def caricia(self): return [self.svg(foto(self.sudo(), f)) for f in (.14, .24, .47, .54, .72, .84)]
    def bailar(self): return self.fotos(self.saltos(), 8)
    def despedir(self):                 # se aguanta las ganas y deja el último arenque escrito para cuando vuelva
        q = lambda *encima, y=0, izq=CAIDA, der=CAIDA, **p: self.svg(foto([grupo(*self.monta(self.cab(**p), izq, der), y=y)], 0), *encima)
        en = lambda x, y, g, s=1: G(f'translate({x} {y}) rotate({g}) scale({s})', pez()); baba = P('M226 124 C234 137 233 149 226 152 C219 149 218 137 226 124 Z', '#7CCBFF', K, 4)
        final = G('', verde(LETRAS[0]), verde(LETRAS[1]), CURSOR)
        return [q(en(64, 42, -24), baba, izq=142, ojos='brillo', giro=-5), q(en(140, 34, 62), izq=158, ojos='feliz', boca='enorme', giro=-4), q(en(64, 58, -18), izq=136, ojos='cerrado', giro=9), q(en(182, 173, 0), mira=(0, 10), izq=50, der=50, y=6),
            q(en(182, 180, 0), ojos='feliz', boca='abierta', der=150), q(en(182, 180, 0), ojos='brillo', izq=10, der=10, y=96), self.svg(final)]

def zarpa(x, y):
    """Abre el workspace scratch de una patada (``zarpazo.py``): su pie, con la pata muy larga."""
    return G(f'translate({x} {y})', P('M-17 -20 V880 H17 V-20 Z', PICO, K, 8), P('M-22 -8 C-44 -40 -62 -66 -50 -84 C-42 -94 -32 -90 -27 -82 C-24 -104 -4 -106 0 -90 C4 -106 24 -104 27 -82 C32 -90 42 -94 50 -84 C62 -66 44 -40 22 -8 Z', PICO, K, 8), P('M-13 -12 H13 V20 H-13 Z', PICO), P('M-26 -76 L-9 -28 M0 -84 V-30 M26 -76 L9 -28', s=PICO2, w=6), P('M-9 40 H9 M-9 90 H9 M-9 140 H9 M-9 190 H9', s=PICO2, w=5))

if __name__ == '__main__': Tux.principal()
