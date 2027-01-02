"""Dibuja los estados de Luffy: python3 libreto/luffy.py shell/assets/cat/keyboard/luffy [estado…]

Sin original en SVG: se dibuja todo, también idle/1 y teclear, a partir de una ilustración.
Idea: es de goma y es libre; nada lo para y todo lo hace riéndose. El sombrero es su tesoro: es lo único que lo pone serio.
Con la música le sale el Gear 5, y sus puños contra la barra son los tambores de la liberación.
"""
import math
import gatolib
from gatolib import alza, capas_patas, aplasta, dentro, entre, foto, grupo, manaza, mano, onda, tramo, Pieza, BAJO, C, G, Gato, P, capas, espejo

K, PIEL, SOMBRA, ROSA = '#21141A', '#FBD3AC', '#DE9A72', '#F7A08C'
PELO, PELO2, PELO3 = '#201C26', '#453E50', '#6E6580'
PAJA, PAJA2, PAJA3, CINTA = '#F0C460', '#CF9640', '#A87028', '#D8262E'
ROJO, ROJO2, BOTON, FAJA = '#D92A30', '#9E1A26', '#FFD03A', '#F4BE2A'
BOCA, LENGUA, CICATRIZ, HUESO, CARNE, CARNE2, AGUA, HUMO = '#8E1F2B', '#EE6F6B', '#E88C86', '#FFF6E2', '#A8552F', '#D07F4A', '#7CCBFF', '#E9E6EE'
K5, NIEVE, NIEVE2, NUBE, IRIS5 = '#4A3470', '#FFFFFF', '#D5C9F0', '#E9DEFF', '#D8323C'      # Gear 5
MADERA, MADERA2, MELENA, LEON, VELA, MAR, MAR2 = '#B9763E', '#8A5029', '#F2803A', '#FFD45E', '#FBF4E4', '#3D9BE0', '#BFE8FF'

# ---- cosas
def carne(x, y, s=1, giro=0, mordida=False):
    """La carne del manga; mordida, solo el hueso."""
    palo = 'M-50 0 H50'; b = [(-52, -7), (-52, 7), (52, -7), (52, 7)]
    h = P(palo, s=K, w=20)+''.join(C(a, c, 8.5, 8.5, HUESO, K, 5) for a, c in b)+P(palo, s=HUESO, w=10)+''.join(C(a, c, 6.5, 6.5, HUESO) for a, c in b)
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro}) scale({s:g})', h, '' if mordida else P('M-34 0 C-34 -34 34 -34 34 0 C34 34 -34 34 -34 0 Z', CARNE, K, 7)+P('M-20 -10 C-10 -20 8 -20 18 -12', s=CARNE2, w=8)+P('M-18 12 C-6 18 10 18 20 10', s='#7E3A20', w=5))
def rayas(*l, c=BOTON, w=8): d = ' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l); return G('', P(d, s=K, w=w+8), P(d, s=c, w=w))
def bocanada(s=1): return G(f'scale({s:g})', capas(['M-14 8 a12 12 0 1 1 6 -20 a14 14 0 0 1 22 6 a10 10 0 0 1 -4 18 Z'], [(K, 11)], HUMO), P('M-8 -2 C-6 -8 2 -10 6 -6', s='#C6C0D0', w=4))
def paja_suelta(x=180, y=207, s=1, giro=0):
    """El sombrero de frente y apoyado; la base en (x, y)."""
    return G(f'translate({x} {y}) rotate({giro}) scale({s:g})', P('M-122 -20 C-122 -40 -70 -46 0 -46 C70 -46 122 -40 122 -20 C122 -4 60 4 0 4 C-60 4 -122 -4 -122 -20 Z', PAJA, K, 7), P('M-104 -16 C-60 -4 60 -4 104 -16', s=PAJA2, w=7),
        P('M-66 -34 C-70 -84 -48 -112 0 -112 C48 -112 70 -84 66 -34 C40 -22 -40 -22 -66 -34 Z', PAJA, K, 7), P('M-67 -56 C-40 -44 40 -44 67 -56 L66 -33 C40 -22 -40 -22 -66 -33 Z', CINTA, K, 5), P('M-40 -84 C-32 -98 -16 -102 -2 -102', s='#FFE59A', w=7), P('M20 -90 l10 5 M34 -74 l10 5 M10 -72 l10 3 M-34 -70 l10 -3 M-88 -26 l12 4 M76 -22 l12 -4', s=PAJA3, w=4))

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba
def abierta():
    d = 'M-13 -18 L-21 -38 M-4 -22 L-7 -47 M7 -22 L9 -46 M15 -17 L23 -36 M12 -8 L29 -16'
    return G('', P(d, s=K, w=18), C(0, -12, 18, 18, PIEL, K, 6), P(d, s=PIEL, w=10.5), C(0, -12, 15, 15, PIEL), P('M-8 -10 C-3 -16 6 -16 10 -10', s=SOMBRA, w=3.5))
def puno(): return G('', P('M-24 0 C-30 -24 -24 -42 0 -42 C24 -42 30 -24 24 0 C14 9 -14 9 -24 0 Z', PIEL, K, 7), P('M-13 -40 V-24 M0 -41 V-24 M13 -40 V-24', s=K, w=4), P('M-20 -12 C-8 -22 10 -20 14 -10 C10 -2 0 -4 -4 -6', s=SOMBRA, w=5))
def nudillos(): return G('', P('M-25 22 C-30 2 -18 -10 0 -10 C18 -10 30 2 26 22 Z', PIEL, K, 7), P('M-11 20 V6 M1 20 V5 M13 20 V6', s=SOMBRA, w=4))
MANOS = {'abierta': abierta, 'puno': puno, 'nudillos': nudillos}
def equis(): d = 'M-6 -8 L6 8 M6 -8 L-6 8'; return P(d, s=K, w=5)      # la señal de los suyos
def brazo(lado, codo, muneca, giro=0, m='nudillos', hombro=(112, 206), marca=False):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Manga remangada en el codo y antebrazo de goma."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; x, y = a+(c-a)*.8, b+(d-b)*.8; dd = f'M{x:.0f} {y:.0f} Q{c} {d} {e} {f}'
    s = P(dd, s=K, w=28)+P(dd, s=PIEL, w=16)+(G(f'translate({(c+e)/2:.0f} {(d+f)/2:.0f})', equis()) if marca else '')+capas(f'M{a} {b} L{x:.0f} {y:.0f}', [(K, 40), (ROJO, 28)])+G(f'translate({e} {f}) rotate({giro})', MANOS[m]())
    s = espejo(s) if lado > 0 else s; return f'<g class="brazo{lado}">{s}</g>' if gatolib.SUELTO else s
def goma(lado, d, manga, punta, giro=0, m='abierta', encima=''):
    """Un brazo estirado: ``d``, por donde va; ``manga``, el trozo con camisa; ``punta``, dónde está la mano. Coordenadas de la izquierda."""
    s = P(d, s=K, w=27)+P(d, s=PIEL, w=15)+capas(manga, [(K, 40), (ROJO, 28)])+encima+G(f'translate({punta[0]} {punta[1]}) rotate({giro})', MANOS[m]())
    s = espejo(s) if lado > 0 else s; return f'<g class="brazo{lado}">{s}</g>' if gatolib.SUELTO else s
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): su mano, con mucha goma detrás."""
    return G(f'translate({x} {y})', P('M-24 -10 H24 V880 H-24 Z', PIEL, K, 8), G('scale(1.1)', manaza(PIEL, SOMBRA, K)), P('M-20 -16 H20 V40 H-20 Z', PIEL), P('M-14 40 V240', s=SOMBRA, w=5), P('M-38 880 V300 H38 V880 Z', ROJO, K, 8), P('M-44 286 H44 V318 H-44 Z', ROJO, K, 8), P('M24 340 V860', s=ROJO2, w=8))

class Luffy(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, BOTON, CINTA
    def reposo(self): return self.busto()

    # ---- la cabeza
    def ojos(self, t, mira=(0, 0), k=K, iris=K):
        r = ''; m, n = mira
        for s in (-1, 1):
            x, y = 180+s*29, 118; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
            if t == 'feliz': r += P(f'M{q(-17, 6)} C{q(-10, -14)} {q(10, -14)} {q(17, 6)}', s=k, w=8); continue
            if t == 'apretado': r += P(f'M{q(17, -13)} L{q(-12, 0)} L{q(17, 12)}', s=k, w=8); continue
            if t == 'espiral': r += G('', C(x, y, 20, 20, '#FFFFFF', k, 5), P('M'+' L'.join(f'{x+s*a*math.cos(a*.95):.1f} {y+a*math.sin(a*.95):.1f}' for a in range(0, 16)), s=k, w=4.5)); continue
            if t == 'brillo': r += G('', C(x, y, 20, 21, '#FFFFFF', k, 5), C(x+m, y+n, 14, 15, k), C(x+m-5, y+n-6, 6, 6, '#FFFFFF'), C(x+m+5, y+n+6, 3.5, 3.5, '#FFFFFF')); continue
            if t == 'serio': r += G('', P(f'M{q(-17, -6)} L{q(18, -8)} C{q(19, 18)} {q(-15, 18)} {q(-17, -6)} Z', '#FFFFFF', k, 5), C(x+m, y+2+n, 4.5, 4.5, k), P(f'M{q(-19, -4)} L{q(20, -10)}', s=k, w=8)); continue
            a = {'calma': 17, 'abierto': 18, 'grande': 22}[t]; r += G('', C(x, y, a, a, '#FFFFFF', k, 5), C(x+m, y+n, *((4.5, 4.5) if t != 'grande' else (3.5, 3.5)), iris))
        return r
    def boca(self, t, k=K):
        abre = lambda x, y, w, h, dy=0: P(f'M{x-w} {y} C{x-w*.5:.0f} {y+8} {x+w*.5:.0f} {y+8} {x+w} {y} C{x+w+3} {y+h*.8:.0f} {x+w*.5:.0f} {y+h} {x} {y+h} C{x-w*.5:.0f} {y+h} {x-w-3} {y+h*.8:.0f} {x-w} {y} Z', BOCA, k, 6)+P(f'M{x-w*.5:.0f} {y+h-5} C{x-w*.3:.0f} {y+h*.62:.0f} {x+w*.3:.0f} {y+h*.62:.0f} {x+w*.5:.0f} {y+h-5} C{x+w*.2:.0f} {y+h-1} {x-w*.2:.0f} {y+h-1} {x-w*.5:.0f} {y+h-5} Z', LENGUA)+P(f'M{x-w+4} {y+4} C{x-w*.5:.0f} {y+10} {x+w*.5:.0f} {y+10} {x+w-4} {y+4} L{x+w-6} {y+12} C{x+w*.4:.0f} {y+19} {x-w*.4:.0f} {y+19} {x-w+6} {y+12} Z', '#FFFFFF')
        if t == 'w': return abre(180, 144, 41, 29)
        if t == 'ancha': return abre(180, 142, 76, 32)
        if t == 'alta': return abre(180, 142, 34, 62)
        if t == 'enorme': return C(180, 162, 46, 34, BOCA, k, 6)+P('M146 144 C160 134 200 134 214 144 C200 150 160 150 146 144 Z', '#FFFFFF')
        if t == 'dientes': return P('M130 142 C156 152 204 152 230 142 C232 172 204 178 180 178 C156 178 128 172 130 142 Z', '#FFFFFF', k, 6)+P('M133 160 C160 168 200 168 227 160 M156 150 V174 M180 152 V177 M204 150 V174', s=k, w=3)
        if t == 'o': return C(180, 156, 10, 11, BOCA, k, 5)
        if t == 'recta': return P('M160 158 C170 155 190 155 200 158', s=k, w=6)
        if t == 'lado': return P('M156 156 C168 162 184 158 196 150', s=k, w=6)
        if t == 'onda': return P('M154 157 C160 148 167 148 172 155 C177 162 184 162 189 155 C194 148 201 149 206 156', s=k, w=6)
        return P('M170 158 C176 154 184 154 190 158', s=k, w=6)
    @staticmethod
    def cara(puff=0, baja=0):
        """``puff``: carrillos hinchados; ``baja``: cuánto se le estira la quijada."""
        d = lambda s: (180-s*62, 180-s*(64+puff), 180-s*(56+puff), 180-s*(36+puff*.6))
        (a, b, c, e), (f, g, h, i) = d(1), d(-1); return f'M{a} 88 C{a} 112 {b:.0f} 126 {b:.0f} 140 C{b:.0f} {158+baja*.4:.0f} {c:.0f} {168+baja*.8:.0f} {e:.0f} {174+baja} C164 {182+baja} 196 {182+baja} {i:.0f} {174+baja} C{h:.0f} {168+baja*.8:.0f} {g:.0f} {158+baja*.4:.0f} {g:.0f} 140 C{g:.0f} 126 {f} 112 {f} 88 Z'
    def rasgos(self, ojo, boca, mira=(0, 0), rubor=1, cejas=0, k=K, iris=K, ceja=PELO):
        c = lambda s: P(f'M{180+s*18} {94+cejas} Q{180+s*32} {82+cejas} {180+s*46} {92-cejas*.3:.0f}', s=ceja, w=7) if k != K else ''
        return (G('', C(136, 144, 11, 7, ROSA), C(224, 144, 11, 7, ROSA)) if rubor else '')+P('M203 143 C210 147 220 147 227 142 M210 140 V149 M219 139 V148', s='#B4524A', w=3.5)+(G('', self.ojos(ojo, mira, k, iris)) if ojo != 'nada' else '')+P('M180 128 L176 135 H182', s=SOMBRA, w=4)+G('', self.boca(boca, k))+c(-1)+c(1)
    def flequillo(self): return P('M119 124 C108 106 108 78 128 68 C160 56 200 56 232 68 C252 78 252 106 241 124 L236 108 L232 98 L226 110 L214 88 L206 108 L190 84 L176 106 L164 86 L150 110 L140 92 L130 110 L125 104 Z', PELO, K, 5)+P('M130 84 C140 74 156 70 170 70', s=PELO2, w=6)
    def melena(self): return P('M106 138 L112 118 L96 112 L108 94 L98 76 L118 70 L118 48 L140 52 L152 32 L172 44 L194 28 L206 46 L230 40 L232 60 L256 64 L250 84 L266 100 L252 114 L258 136 L242 130 L180 150 L118 130 Z', PELO, PELO3, 6)+P('M136 72 L150 58 M168 62 L186 50 M212 66 L224 58', s=PELO2, w=7)
    def ala(self): return P('M112 66 C108 24 132 6 180 6 C228 6 252 24 248 66 C230 78 130 78 112 66 Z', PAJA, K, 7)+P('M110 52 C130 40 230 40 250 52 L249 74 H111 Z', CINTA, K, 5)+P('M134 28 C142 18 156 14 170 14', s='#FFE59A', w=7)+P('M196 20 l10 4 M214 30 l10 5 M192 34 l10 2', s=PAJA3, w=4)+C(180, 104, 134, 46, PAJA, K, 7)+C(180, 108, 118, 36, PAJA2)+P('M66 104 l14 4 M74 122 l14 -2 M92 134 l12 -6 M72 90 l14 6 M294 104 l-14 4 M286 122 l-14 -2 M268 134 l-12 -6 M288 90 l-14 6', s=PAJA3, w=4.5)
    def orejas(self): return ''.join(C(180+s*67, 130, 13, 16, PIEL, K, 6)+P(f'M{180+s*70} 124 V135', s=SOMBRA, w=4) for s in (-1, 1))
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=1, cejas=0, puff=0, baja=0, sombrero=True, calado=0, salta=(0, 0), encima=''):
        """``sombrero``: puesto (atrás, como en su imagen); ``calado``: bajado hasta los ojos, en serio; ``salta``: (cuánto se le levanta, giro)."""
        atras = G(f'translate(0 {-salta[0]}) rotate({salta[1]} 180 100)', self.ala()) if sombrero and not calado else ''
        nuca = G('', self.melena()) if not sombrero or salta[0] > 20 else ''
        cara = G('', P(self.cara(puff, baja), PIEL, K, 6)); f = G('', self.flequillo())
        if calado: return G('', self.orejas(), cara, self.rasgos('nada', boca, mira, 0), P('M119 88 H241 C243 112 244 122 243 134 C204 142 156 142 117 134 C116 122 117 112 119 88 Z', '#6A3B45'), G('', self.ojos('serio', (mira[0], mira[1]+1))), P('M118 104 L112 130 L128 116 Z M242 104 L248 130 L232 116 Z', PELO, K, 4), paja_suelta(180, 106, 1.02, calado))
        return G('', atras, nuca, self.orejas(), cara, self.rasgos(ojo, boca, mira, rubor, cejas), f, encima)

    # ---- medio cuerpo tras la barra
    def cuerpo(self): return G('', P('M84 216 C84 198 108 188 146 182 H214 C252 188 276 198 276 216 Z', ROJO, K, 7), P('M150 178 H210 L218 216 H142 Z', PIEL, K, 5), P('M158 170 H202 V186 C190 194 170 194 158 186 Z', PIEL), P('M156 204 L176 196 L184 204 L206 194 L204 216 H156 Z', CICATRIZ), P('M160 182 C168 190 176 192 180 192 C184 192 192 190 200 182', s=SOMBRA, w=5), P('M146 182 L136 216 M214 182 L224 216', s=ROJO2, w=8), C(141, 202, 7, 7, BOTON, K, 4))
    def apoyada(self, lado, alza=0): return brazo(lado, (70, 192), (50, 185-alza))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, sx=1, sy=1, atras='', medio='', **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, un dibujo ya hecho o (codo, muñeca, giro, mano). ``sx``, ``sy``: la goma."""
        b = lambda l, v: self.apoyada(l) if v is None else v if isinstance(v, str) else brazo(l, *v) if v else ''
        t = f'translate(180 207) scale({sx:g} {sy:g}) translate(-180 -207)'
        return atras+G('', G(t, G(f'translate({x*.5:g} {max(0, y*.7):g})', self.cuerpo()), G(f'translate({x} {y}) rotate({giro} 180 185)', self.cabeza(**p))))+medio+b(-1, izq)+b(1, der)
    def cuadro_(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # le ruge la barriga, estira el brazo y vuelve con carne
        q = self.cuadro_; baba = P('M230 166 C237 178 237 190 230 193 C223 190 223 178 230 166 Z', AGUA, K, 3)
        rug = G('', *[P(d, s=c, w=w) for c, w in ((K, 14), (BOTON, 7)) for d in ('M66 140 l12 -8 l4 12 l12 -8 M294 140 l-12 -8 l-4 12 l-12 -8',)])
        lejos = goma(1, 'M84 196 C44 176 40 110 48 -90', 'M112 206 L82 192', (48, -90)); trae = lambda x, y, g=0: goma(1, f'M84 196 Q50 180 {x} {y}', 'M112 206 L82 192', (x, y), g, 'puno')
        return {1: q(top=0), 2: q(rug, ojo='abierto', mira=(0, 7), boca='o', y=5, cejas=-4), 3: q(ojo='abierto', mira=(6, -7), giro=-3, der=lejos), 4: q(carne(298, 74, .95, -20), ojo='brillo', mira=(4, -2), boca='enorme', giro=3, der=trae(62, 118), encima=baba),
            5: q(carne(214, 158, .8, -8), ojo='apretado', boca='enorme', y=4, puff=8, der=trae(100, 176, 40)), 6: q(carne(302, 108, .8, -30, True), ojo='feliz', boca='llena', puff=30, sx=1.04, sy=.96, der=trae(58, 142)), 7: q(ojo='feliz', boca='dientes', y=-4)}
    def hablando(self):                 # la boca se le estira más que la cara; al final, su risa
        q = lambda *a, **p: self.busto(izq=(), der=(), **p)+''.join(a)
        return self.dichos(q(), q(boca='ancha', puff=26), q(boca='alta', baja=30, y=-14), q(boca='o', puff=-6, y=-3), q(boca='enorme', puff=6, baja=12, y=-5), q(rayas((62, 40, 46, 26), (50, 70, 30, 64), (298, 40, 314, 26), (310, 70, 330, 64)), ojo='feliz', boca='dientes', puff=8, y=-8, salta=(16, 5)))
    def patas(self):                    # con ritmo, el Gatling: los puños se le multiplican
        q = lambda *a, **p: self.busto(izq=(), der=(), **p)+''.join(a)
        rafaga = ''.join(G(f'translate({x} {y}) rotate({g}) scale({s})', P('M0 0 V44', s=K, w=30), P('M0 0 V44', s=PIEL, w=17), puno()) for x, y, g, s in ((28, 96, -24, .62), (334, 90, 24, .62), (84, 66, -10, .56), (280, 62, 10, .56), (18, 150, -34, .56), (344, 146, 34, .56)))
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(ojo='abierto', mira=(0, 5)), q(atras=rafaga, ojo='serio', mira=(0, 3), boca='dientes', rubor=0), alza(brazo, ((70, 192), (50, 185), 0, 'nudillos'), ((52, 178), (44, 116), -6, 'puno'), self.apoyada))
    def teclear(self):                  # de respaldo
        alto, bajo = ((52, 178), (44, 116), -6, 'puno'), ((66, 190), (50, 205))
        q = lambda l, **p: self.svg(self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, **p), top=0, bajo=BAJO)
        return [q(-1, ojo='abierto', mira=(-3, 5)), q(1, ojo='serio', boca='dientes', rubor=0)]
    def saludar(self):                  # llega antes su mano, se agarra a la barra y él sale disparado detrás
        def tira(v=0): d = f'M52 184 Q{190+v} {70-v} 380 -70'; return G('', P(d, s=K, w=33), P(d, s=PIEL, w=20), G('translate(56 180) scale(1.35)', nudillos()))
        vuela = G('translate(236 34) rotate(-34) scale(.62) translate(-180 -120)', self.busto(ojo='grande', boca='ancha', puff=20, izq=(), der=(), salta=(26, 12)))
        golpe = rayas((60, 140, 36, 122), (300, 140, 324, 122), (100, 108, 86, 86), (260, 108, 274, 86)); pose = goma(1, 'M84 176 Q28 118 74 66', 'M112 204 L68 160', (74, 66), 50, 'puno')
        suelto = lambda y, g, s=1: G('', paja_suelta(180, y, s, g))
        return [self.svg(tira(), rayas((20, 128, 4, 112), (62, 116, 60, 94), (118, 176, 140, 170))), self.svg(tira(26)), self.svg(tira(-10), vuela, rayas((300, 40, 338, 16), (268, 88, 312, 62), (262, -10, 292, -32))), self.svg(golpe, self.busto(ojo='apretado', boca='ancha', puff=24, sx=1.14, sy=.62, sombrero=False), suelto(34, -8, .8)),
            self.svg(self.busto(ojo='grande', mira=(0, -8), boca='o', sx=.88, sy=1.1, sombrero=False), suelto(-2, 10, .7)), self.cuadro_(ojo='abierto', mira=(0, -5), salta=(18, -6), sx=1.03, sy=.96), self.cuadro_(ojo='feliz', boca='dientes', y=-4, giro=-2, der=pose), self.cuadro_(ojo='calma', der=pose)]
    def despedir(self):                 # se quita su tesoro, lo deja en la barra y, de espaldas, alza el brazo con la señal
        def espaldas(baja, alto=True):
            brazo_ = brazo(-1, (58, 132), (52, 48), -4, 'puno', (108, 200), marca=True) if alto else ''
            nuca = G('translate(180 176) scale(.86) translate(-180 -176)', self.orejas(), self.melena(), P('M108 122 C108 152 118 170 134 166 L144 182 L158 168 L170 186 L182 170 L196 186 L206 168 L220 180 L228 164 C244 168 252 150 252 122 C210 100 150 100 108 122 Z', PELO, PELO3, 6), P('M112 88 H248 V136 C210 146 150 146 112 136 Z', PELO), P('M138 120 C134 134 136 146 142 156 M166 112 C162 132 164 148 170 164 M196 112 C200 132 198 148 194 164 M224 120 C228 134 224 146 218 156 M150 84 C158 76 168 72 176 72', s=PELO3, w=6))
            return G(f'translate(0 {baja})', brazo_, P('M80 216 C80 190 106 176 146 170 H214 C254 176 280 190 280 216 V330 H80 Z', ROJO, K, 7), P('M180 186 V216 M108 196 L102 216 M252 196 L258 216', s=ROJO2, w=8), nuca)
        def alza(y, g=0): d = f'M74 230 V{y+10}'; return G(f'rotate({g} 74 207)', P(d, s=K, w=31), P(d, s=PIEL, w=19), G(f'translate(74 {y+34}) scale(1.15)', equis()), P('M74 240 V192', s=K, w=44), P('M74 240 V194', s=ROJO, w=31), G(f'translate(74 {y}) scale(1.12)', puno()))
        dos = lambda x, y: dict(izq=((78, 206), (x, y), 40), der=((78, 206), (x, y), 40))
        return [self.cuadro_(der=((38, 140), (76, 74), 40, 'puno', (112, 204))), self.svg(self.busto(ojo='serio', mira=(0, 5), boca='recta', rubor=0, sombrero=False, y=-22, izq=(), der=()), paja_suelta(180, 212, .5)), self.svg(self.busto(ojo='feliz', boca='dientes', sombrero=False, y=-26, izq=(), der=()), paja_suelta(190, 212, .5)),
            self.svg(espaldas(0, False), paja_suelta(276, 207, .6)), self.svg(espaldas(0), paja_suelta(276, 207, .6)), self.svg(espaldas(80, False), alza(70), paja_suelta(250, 207, .78)), self.svg(alza(62), paja_suelta(226, 207, 1))]
    def caricia(self):                  # le estiran el carrillo como un chicle; el sombrero, en cambio, no se toca
        m = lambda x, y, g=0: mano(x, y, borde=K, manga='#3F6F8F', giro=g)
        def chicle(x, o): d = f'M{127+o} 151 C{100+o} 138 {x+34} 140 {x} 148'; return G('', P(d, s=K, w=34), P(d, s=PIEL, w=22), P(f'M{122+o} 138 C{136+o} 131 {150+o} 138 {149+o} 151 C{149+o} 164 {138+o} 171 {124+o} 164 Z', PIEL))
        sujeta = goma(1, 'M84 180 Q30 130 70 82', 'M112 204 L70 166', (70, 82), 56, 'puno')
        return [self.cuadro_(m(74, 118, -50), ojo='abierto', mira=(-6, 3)), self.cuadro_(chicle(70, 2), m(54, 146, -66), ojo='abierto', mira=(-7, 4), boca='lado', x=4), self.cuadro_(chicle(22, 20), m(14, 146, -66), ojo='grande', mira=(-8, 3), boca='onda', x=22, giro=6),
            self.cuadro_(rayas((66, 110, 48, 98), (58, 140, 34, 140)), ojo='apretado', boca='dientes', x=-10, giro=-6, puff=22), self.cuadro_(m(130, -34), calado=3, boca='recta', y=4, der=sujeta), self.cuadro_(calado=2, boca='recta', mira=(0, 1), y=4, der=sujeta)]

    # ---- pensar: da cuerda al cuello como a un avión de goma, y se suelta echando humo
    def cavila(self):
        vuelta_ = tramo((0, 0), (.1, 0), (.24, 180), (.3, 180), (.44, 360), (.5, 360), (.62, 720), (.68, 720), (.9, 0), (1, 0)); rad = lambda f: math.radians(vuelta_(f)); alto = tramo((0, 0), (.1, 0), (.62, 1), (.7, 1), (.9, 0), (1, 0)); y = lambda f: -4-22*alto(f)
        cuello = [Pieza(P('M160 146 V200 H200 V146 Z', PIEL)+P('M160 146 V200 M200 146 V200', s=K, w=6)+''.join(P(f'M161 {158+j*(36/max(1, n)):.0f} C172 {168+j*(36/max(1, n)):.0f} 188 {160+j*(36/max(1, n)):.0f} 199 {170+j*(36/max(1, n)):.0f}', s=SOMBRA, w=5) for j in range(n)), corta=True, eje=(180, 200), sx=1-.12*n, ve=lambda f, n=n: 1 if min(3, int(abs(vuelta_(f))/180+.02)) == n else 0) for n in range(4)]
        # la cara se corre hasta el borde de la cabeza y desaparece por detrás
        c = lambda f: math.cos(rad(f)); lado = lambda f: 62*(1-abs(c(f)))*(1 if math.sin(rad(f)) >= 0 else -1)
        ojo = lambda t, r: Pieza(self.rasgos(t, 'onda', (0, -6) if t == 'abierto' else (0, 0), 1, 4), corta=True, ve=entre(*r))
        cara = Pieza('', Pieza(P(self.cara(), PIEL, K, 6)), Pieza(P(self.cara(), '#EE5A4A'), ve=lambda f: .55*alto(f)), ojo('abierto', ((0, .27), (.96, 1.1))), ojo('apretado', ((.27, .6),)), ojo('espiral', ((.6, .96),)), Pieza(self.flequillo()), eje=(180, 120), corta=True, x=lado, sx=lambda f: max(.02, abs(c(f))), ve=lambda f: 1 if c(f) > .02 else 0)
        nuca = Pieza(P('M116 88 C110 120 114 146 124 158 L134 146 L144 172 L158 156 L170 180 L182 160 L194 180 L204 156 L217 172 L226 146 L236 158 C246 146 250 120 244 88 Z', PELO, K, 6)+P('M140 104 C136 124 138 138 144 150 M168 100 C166 124 168 142 172 158 M198 100 C200 124 198 142 194 158 M222 104 C226 124 222 138 217 150', s=PELO2, w=7))
        def humo(s, fase):
            u = lambda f: (f*4+fase) % 1
            return Pieza(G(f'translate({180+s*76} 124)', bocanada(1.25)), eje=(180+s*76, 124), quieta=0, x=lambda f: s*54*u(f), y=lambda f: -96*u(f), sx=lambda f: .4+.9*u(f), sy=lambda f: .4+.9*u(f), ve=lambda f: min(1, 5*u(f))*max(0, 1-u(f)**3)*min(1, alto(f)*2.2))
        cab = Pieza('', Pieza(self.ala()), Pieza(self.orejas()), nuca, cara, y=y, giro=lambda f: 2*onda(f, 6)*alto(f), eje=(180, 180))
        return [Pieza(self.cuerpo()), *cuello, Pieza(P('M152 188 C166 196 194 196 208 188 L210 216 H150 Z', PIEL)+P('M156 204 L176 198 L184 206 L206 197 L204 216 H156 Z', CICATRIZ)), cab, *[humo(s, k) for s in (-1, 1) for k in (0, .5)], Pieza(self.apoyada(-1)), Pieza(self.apoyada(1))]
    def pensar(self): p = self.cavila(); return [self.svg(foto(p, i/8)) for i in range(8)]

    # ---- Gear 5: los tambores de la liberación
    def tambores(self):
        sube = lambda f: abs(math.sin(math.tau*2*f)); IZQ, DER = (0, .5), (.25, .75)
        def alto(golpes):               # 1 arriba, 0 en el golpe; cae de golpe y sube con calma
            def v(f): t = min((f-g) % 1 for g in golpes)*2; return math.sin(math.pi*t**1.6) if t < 1 else 0
            return v
        def brazo_(s, golpes):
            a = alto(golpes); hx, hy = 180+s*94, 204; px = lambda f: 180+s*(122+12*a(f)); py = lambda f: 186-150*a(f); L = 100
            largo = lambda f: math.hypot(px(f)-hx, py(f)-hy)/L; ang = lambda f: math.degrees(math.atan2(px(f)-hx, hy-py(f))); gr = lambda f: 1.5-.62*min(1, a(f)*1.5)
            tubo = Pieza(P(f'M{hx} {hy} V{hy-L}', s=K5, w=29)+P(f'M{hx} {hy} V{hy-L}', s=PIEL, w=16), eje=(hx, hy), giro=ang, sy=largo)
            mano_ = Pieza(G('translate(180 207)', puno().replace(K, K5)), eje=(180, 207), x=lambda f: px(f)-180, y=lambda f: py(f)-207+20, giro=lambda f: s*8*a(f), sx=gr, sy=lambda f: gr(f)*(1-.22*max(0, 1-a(f)*6)))
            u = lambda f: min((f-g) % 1 for g in golpes)/.13
            onda_ = Pieza(''.join(P(f'M{180+s*122+dx} 176 l{dx*.5:.0f} {dy}', s=c, w=w) for c, w in ((K5, 16), (BOTON, 8)) for dx, dy in ((-44, -16), (-26, -34), (26, -34), (44, -16))), eje=(180+s*122, 200), quieta=0, sx=lambda f: .7+.7*min(1, u(f)), sy=lambda f: .7+.7*min(1, u(f)), ve=lambda f: max(0, 1-u(f)))
            return onda_, tubo, mano_
        llama = 'M108 140 C88 128 84 106 98 96 C76 84 82 58 104 60 C92 34 116 14 136 32 C132 0 166 -22 184 6 C200 -22 236 -8 226 26 C250 10 272 32 256 58 C280 58 284 86 262 96 C276 108 270 130 252 140 Z'
        pelo = Pieza(P(llama, NIEVE, K5, 7)+P('M118 84 C112 66 122 54 134 56 M160 44 C156 26 168 14 178 22 M206 42 C214 28 228 30 228 42 M240 82 C250 74 256 80 252 90', s=NIEVE2, w=8), eje=(180, 130), sx=lambda f: 1.05-.1*sube(f), sy=lambda f: .92+.2*sube(f), giro=lambda f: 4*onda(f, 2, .1))
        bola = lambda x, y, q: f'M{x-q} {y} a{q} {q} 0 1 0 {2*q} 0 a{q} {q} 0 1 0 {-2*q} 0 Z'; arco = [(82, 196, 28), (56, 178, 24), (36, 154, 27), (30, 124, 22), (22, 100, 24), (32, 74, 19), (30, 52, 18), (48, 36, 14), (62, 20, 12), (78, 16, 7)]
        bufanda = Pieza(capas([bola(180+s*(x-180), y, q) for s in (-1, 1) for x, y, q in arco], [(K5, 13)], NUBE)+''.join(P(f'M{180+s*(x-180)-q*.45:.0f} {y+2} a{q*.5:.0f} {q*.5:.0f} 0 0 1 {q*.9:.0f} -4', s=NIEVE, w=6) for s in (-1, 1) for x, y, q in arco[2:9:2]), eje=(180, 190), giro=lambda f: 4*onda(f, 2, .3), sy=lambda f: .92+.14*sube(f))
        dientes_ = 'M112 126 L122 106 L136 114 L150 92 L166 110 L182 88 L198 110 L212 92 L226 114 L238 106 L248 126'
        fle = P(dientes_+' C260 100 250 70 226 62 H134 C110 70 100 100 112 126 Z', NIEVE)+P(dientes_, s=K5, w=6)+P('M150 78 C158 72 168 70 176 72 M206 74 C214 76 220 80 224 86', s=NIEVE2, w=7)
        rostro = lambda ojo, boca: self.rasgos(ojo, boca, (0, 0), 1, -9, K5, IRIS5, K5)
        caras = [Pieza(rostro('feliz', 'dientes'), corta=True, ve=entre((0, .47), (.78, 1.1)))]
        saltones = Pieza(rostro('grande', 'ancha'), corta=True, eje=(180, 128), sx=lambda f: 1+.18*math.sin(math.pi*max(0, min(1, (f-.47)/.31))), sy=lambda f: 1+.3*math.sin(math.pi*max(0, min(1, (f-.47)/.31))), ve=entre((.47, .78)))
        cab = Pieza('', pelo, Pieza(self.orejas().replace(K, K5)), Pieza(P(self.cara(8), PIEL, K5, 6)), *caras, Pieza(fle), saltones, eje=(180, 185), y=lambda f: 8-22*sube(f), giro=lambda f: 7*math.cos(math.tau*2*f))
        ropa = self.cuerpo().replace(K, K5).replace(ROJO, NIEVE).replace(ROJO2, NIEVE2).replace(BOTON, NIEVE2)
        torso = Pieza(ropa, eje=(180, 216), sx=lambda f: 1.06-.1*sube(f), sy=lambda f: .92+.2*sube(f))
        i, d = brazo_(-1, IZQ), brazo_(1, DER)
        return [bufanda, torso, cab, i[0], d[0], *i[1:], *d[1:]]
    def bailar(self): p = self.tambores(); return [self.svg(foto(p, i/8)) for i in range(8)]

    # ---- el Sunny
    def barco(self):
        cab = lambda f: 3*onda(f, 1); bota = lambda f: -4*onda(f, 1, .2)
        calavera = C(0, 4, 21, 19, '#FFFFFF', K, 5)+P('M-13 18 H13 V30 H-13 Z', '#FFFFFF', K, 4)+C(-8, 5, 5, 6, K)+C(8, 5, 5, 6, K)+C(0, -10, 32, 7, PAJA, K, 4)+P('M-17 -12 C-18 -32 18 -32 17 -12 Z', PAJA, K, 4)+P('M-17 -14 H17', s=CINTA, w=6)
        mastil = P('M92 -40 V150', s=K, w=17)+P('M92 -38 V150', s=MADERA2, w=9)
        vela = Pieza(P('M32 -28 C60 -20 124 -20 152 -28 C168 8 168 56 156 92 C120 82 66 82 30 92 C38 56 40 8 32 -28 Z', VELA, K, 7)+P('M46 -14 C52 14 52 50 44 76', s='#DDD0B4', w=7)+P('M26 -30 H158', s=K, w=15)+P('M26 -30 H158', s=MADERA2, w=7)+G('translate(100 34) scale(1.05)', calavera), eje=(92, 30), sx=lambda f: 1+.05*onda(f, 2))
        casco = P('M6 118 H70 L84 142 H250 C246 180 226 206 210 222 H44 C22 196 8 160 6 118 Z', MADERA, K, 7)+P('M20 152 C80 168 170 170 238 160 M32 182 C90 196 160 196 220 188', s=MADERA2, w=6)+P('M4 116 H72 M84 140 H236', s=K, w=17)+P('M4 116 H72 M84 140 H236', s='#FFFFFF', w=8)+C(120, 178, 8, 8, '#3A2A3A', K, 4)+C(160, 178, 8, 8, '#3A2A3A', K, 4)
        petalos = ''.join(G(f'rotate({a*30})', P('M-15 -36 C-20 -62 20 -62 15 -36 Z', MELENA, K, 5)) for a in range(12))
        leon = G('translate(264 128)', petalos, C(0, 0, 40, 39, LEON, K, 6), C(-14, -8, 5.5, 7, K), C(16, -8, 5.5, 7, K), C(2, 4, 8, 6, K), P('M2 10 V18 M-18 16 C-10 28 14 28 22 16', s=K, w=5), P('M-28 2 h.1 M31 2 h.1', s=MELENA, w=11))
        # él, sentado en la cabeza del león y señalando adelante
        cuerpo = P('M246 82 C242 62 250 48 262 46 H276 C288 48 294 62 290 82 Z', ROJO, K, 5)+P('M264 48 L269 74 L275 48 Z', PIEL, K, 3)+P('M246 78 H290', s=K, w=13)+P('M247 78 H289', s=FAJA, w=7)+capas('M256 86 L246 104 M280 86 L290 104', [(K, 20), ('#6C7FC0', 12)])+P('M246 106 V114 M290 106 V114', s=K, w=15)+P('M246 104 V114 M290 104 V114', s=PIEL, w=8)
        apunta = Pieza(P('M284 58 L326 34', s=K, w=19)+P('M298 50 L326 34', s=PIEL, w=10)+P('M284 58 L302 48', s=ROJO, w=12)+C(328, 33, 9, 9, PIEL, K, 5)+P('M330 32 L342 25', s=K, w=11)+P('M330 32 L341 26', s=PIEL, w=5), eje=(284, 58), giro=lambda f: -5+6*onda(f, 2))
        testa = Pieza(G('translate(268 50) scale(.46) translate(-180 -182)', self.cabeza(boca='w', mira=(6, 0))), eje=(268, 50), giro=lambda f: 4*onda(f, 2, .2))
        nave = Pieza('', Pieza(mastil), vela, Pieza(casco), Pieza(cuerpo), Pieza(leon), testa, apunta, eje=(180, 200), giro=cab, y=bota)
        ola = P('M-46 40 C-44 4 -20 -18 10 -18 C26 -18 34 -8 32 2 C24 -4 14 -2 14 8 C16 22 32 32 50 40 Z', MAR, K, 6)+P('M-24 14 C-18 -2 -4 -8 10 -8', s=MAR2, w=7)
        def olas(y, n, fase, s):
            r = []
            for k in range(n):
                w = lambda f, k=k: ((f+fase) % 1+k)/n
                r.append(Pieza(G(f'translate(180 {y}) scale({s:g})', ola), eje=(180, 214), x=lambda f, w=w: 196-392*w(f), sx=lambda f, w=w: max(.02, min(1, w(f)/.14, (1-w(f))/.14)), sy=lambda f, w=w: max(.02, min(1, w(f)/.14, (1-w(f))/.14)), corta=True, ve=lambda f, w=w: 1 if .02 < w(f) < .98 else 0))
            return r
        return [*olas(178, 5, .5, .8), nave, *olas(190, 5, 0, .95)]
    def caminar(self): p = self.barco(); return [self.svg(foto(p, i/8)) for i in range(8)]
    def fluido(self): return super().fluido() | {'pensar': (self.cavila(), 5600, 140, 350), 'caminar': (self.barco(), 960, 48, 0), 'bailar': (self.tambores(), 2720, 96, 350, 4)}
    def transformar(self):              # coge aire, se infla como un globo y a la mar
        globo = C(180, 116, 104, 92, PIEL, K, 8)+P('M80 92 C70 150 104 200 150 206 C124 160 122 80 150 30 C112 38 88 60 80 92 Z M280 92 C290 150 256 200 210 206 C236 160 238 80 210 30 C248 38 272 60 280 92 Z', ROJO, K, 6)+P('M100 104 C98 134 108 162 122 182', s=ROJO2, w=8)+C(116, 84, 7, 7, BOTON, K, 4)+C(110, 116, 7, 7, BOTON, K, 4)+C(116, 148, 7, 7, BOTON, K, 4)+P('M150 88 L176 72 L186 82 L210 70 L208 118 L184 126 L174 116 L152 128 Z', CICATRIZ)+P('M180 150 v6', s=SOMBRA, w=6)+P('M96 176 C130 194 230 194 264 176 L256 192 C224 210 136 210 104 192 Z', FAJA, K, 5)
        mano_ = lambda s: G(f'translate({180+s*108} 112) rotate({s*70}) scale(.8)', abierta())
        return [self.cuadro_(ojo='grande', boca='o', puff=34, sx=1.08, sy=1.04, y=-4), self.svg(mano_(-1), mano_(1), globo, G('translate(180 48) scale(.52) translate(-180 -182)', self.cabeza(ojo='apretado', boca='llena', puff=34))), self.svg(aplasta(1.02, .86, dentro(self.caminar()[0])))]

if __name__ == '__main__': Luffy.principal()
