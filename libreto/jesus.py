"""Dibuja los estados de Jesús: python3 libreto/jesus.py shell/assets/cat/keyboard/jesus [estado…]

Sin original en SVG: se dibuja todo. Idea: cuida de todos, y siempre vuelve. Lo acompaña la oveja perdida, que se
cuela donde nadie la espera. Sin sangre, y el humor nunca es a su costa.

Tiene armario, con una sola prenda: la corona de espinas (``CORONA``), que va con la cabeza en todos los estados. En
un reposo se la trae una paloma; en el siguiente florece y se va en pétalos.
"""
import math
from gatolib import BAJO, C, G, Gato, P, Pieza, aplasta, capas, capas_patas, curva, dentro, entre, espejo, foto, grupo, manaza, mano, onda, silueta, suave, tramo

K, PIEL, SOMBRA, LABIO, BOCA, MARCA = '#2B1B16', '#DDA676', '#B87E50', '#F2B49A', '#7A2A26', '#A8503C'
PELO, PELO2, BARBA = '#8A5530', '#B47A48', '#6B3F26'
TUNICA, TUNICA2, MANTO, MANTO2 = '#F6EBD2', '#D3BF9A', '#C23B3B', '#8E2530'
ORO, ORO2, LUZ, BLANCO = '#FFC93C', '#FFE9A0', '#FFF6CF', '#FFFFFF'
ESPINO, ESPINO2, PETALO, ROSA, HOJA = '#8C7350', '#D9C79C', '#FFFDF6', '#F6A9B4', '#6DB04A'
LANA, LANA2, CARA, PICO = '#FBF7EC', '#D9CFBE', '#54413B', '#F29A3C'
AGUA, AGUA2, AGUA3, VINO, VINO2 = '#3F97D6', '#A9DDF7', '#2A6FA8', '#A3224A', '#E0607F'
BARRO, BARRO2, ROCA, ROCA2, ROCA3, ARENA, ARENA2 = '#C97B4A', '#95522E', '#A79E92', '#7C746A', '#C9C1B4', '#EBD39A', '#94703C'
PAN, PAN2, MIGA = '#D08A42', '#9C5C26', '#FBE9C0'

ALTO = -12                              # la cabeza, sobre el cuerpo
def dos(d): return d+espejo(d)
def sube(*d): return G(f'translate(0 {ALTO})', *d)

# ---- el cuerpo
CUERPO = P('M70 217 C72 188 102 174 146 170 H214 C258 174 288 188 290 217 Z', TUNICA, K, 7)+P('M152 168 L180 204 L208 168 Z', PIEL, K, 6)+P('M96 196 L90 216 M122 186 L120 216', s=TUNICA2, w=7)+P('M212 168 C258 172 288 188 290 217 H188 C202 202 210 186 212 168 Z', MANTO, K, 7)+P('M238 184 C234 198 226 208 220 216 M264 194 C262 204 258 210 254 216', s=MANTO2, w=7)
# El halo con su cruz: en los iconos solo lo lleva él.
AUREOLA = sube(C(180, 84, 122, 122, ORO2, K, 8), P('M180 -14 V30 M82 84 H110 M278 84 H250', s='#EE9B2E', w=27), C(180, 84, 114, 114, 'none', ORO, 9))

# ---- la cabeza
MELENA = P('M180 -4 C120 -6 86 34 86 86 C86 120 74 138 80 164 C84 184 102 196 124 190 H236 C258 196 276 184 280 164 C286 138 274 120 274 86 C274 34 240 -6 180 -4 Z', PELO, K, 7)
ROSTRO = P('M122 84 C118 132 130 176 180 180 C230 176 242 132 238 84 C230 10 130 10 122 84 Z', PIEL, K, 5)
BARBAS = P('M121 108 C124 128 134 134 148 132 C160 124 200 124 212 132 C226 134 236 128 239 108 C244 152 228 188 198 196 C190 192 186 188 180 188 C174 188 170 192 162 196 C132 188 116 152 121 108 Z', BARBA, K, 5)
BIGOTE = P('M180 133 C168 126 148 132 140 147 C156 150 170 147 180 141 C190 147 204 150 220 147 C212 132 192 126 180 133 Z', PELO)+P('M180 110 C176 118 172 122 176 125 H184', s=SOMBRA, w=5)
CORTINA = dos(P('M180 8 C158 20 124 46 120 92 C118 116 112 134 104 150 C90 134 88 106 88 86 C88 36 122 -2 180 -2 Z', PELO, K, 5)+P('M90 84 C90 38 124 2 178 2 C140 14 104 44 104 92 C104 104 102 116 98 126 C92 114 90 98 90 84 Z', PELO)+P('M150 18 C128 30 112 54 110 84 M92 150 C90 164 96 174 106 180', s=PELO2, w=7))
OJO = C(150, 101, 18, 15, BLANCO, K, 4)
PUPILA = C(152, 102, 10.5, 11.5, '#4A2A16')+C(148, 97, 4, 4, BLANCO)
LID = P('M131 103 C135 87 158 84 169 95', s=K, w=7)
CEJA = P('M130 84 C138 75 152 72 164 76', s=BARBA, w=7)
OJOS = {n: dos(d+CEJA) for n, d in {'calma': OJO+PUPILA+LID, 'grande': C(150, 100, 20, 20, BLANCO, K, 5)+C(152, 101, 11, 12, '#4A2A16')+C(147, 95, 4.5, 4.5, BLANCO), 'arriba': OJO+G('translate(-1 -6)', PUPILA)+LID,
    'abajo': OJO+G('translate(-1 6)', PUPILA)+LID, 'nariz': OJO+G('translate(10 5)', PUPILA)+LID, 'feliz': P('M131 106 C137 88 163 88 169 106', s=K, w=8), 'cerrado': P('M131 99 C138 112 162 112 169 99', s=K, w=8)}.items()}
OJOS['lado'] = CEJA+espejo(CEJA)+''.join(G(f'translate({x} 0)', OJO, G('translate(6 2)', PUPILA)) for x in (0, 60))+dos(LID)
BOCAS = {'w': P('M161 152 C170 162 190 162 199 152', s=LABIO, w=7), 'o': C(180, 158, 11, 11, BOCA, LABIO, 5),
    'feliz': P('M154 150 C166 155 194 155 206 150 C204 168 192 174 180 174 C168 174 156 168 154 150 Z', BOCA, LABIO, 5)+P('M160 153 C170 157 190 157 200 153 L198 161 H162 Z', BLANCO),
    'abierta': P('M158 150 C168 154 192 154 202 150 C204 172 194 181 180 181 C166 181 156 172 158 150 Z', BOCA, LABIO, 5)+P('M163 153 C172 156 188 156 197 153 L196 160 H164 Z', BLANCO)}

# ---- la corona: dos ramas trenzadas y sus espinas
ARCO = lambda x: 57-20*((x-180)/82)**2          # dónde pasa por la frente
def _rama(fase): return 'M'+' L'.join(f'{x} {ARCO(x)+5.5*math.sin((x-98)/13+fase):.1f}' for x in range(98, 263, 4))
def _espinas():                         # cada una, ancha en la rama y en pico
    r = ''
    for x, a, b in ((106, -24, -12), (122, -9, -27), (140, 6, 21), (154, -11, -27), (176, 9, -29), (184, -5, 21), (204, 11, -27), (222, -5, 21), (238, 10, -26), (254, 24, -12)):
        y = ARCO(x); n = math.hypot(a, b); u, v = -b/n*9, a/n*9; r += f'M{x-u:.1f} {y-v:.1f} L{x+a} {y+b:.1f} L{x+u:.1f} {y+v:.1f} Z '
    return P(r, '#F7EFD2', K, 5)
CORONA = sube(_espinas(), *(P(_rama(q), s=K, w=17) for q in (0, math.pi)), P(_rama(0), s=ESPINO, w=8.5), P(_rama(math.pi), s=ESPINO2, w=7))
def flor(s=1): return G(f'scale({s})', *(G(f'rotate({a})', C(0, -11, 8, 10, PETALO, K, 3.5)) for a in range(0, 360, 72)), C(0, 0, 6.5, 6.5, ORO, K, 3))

# ---- las manos: la muñeca en 0,0 y los dedos hacia arriba
def _dedos(d): return P(d, s=K, w=19)+C(0, -14, 20, 19, PIEL, K, 6)+P(d, s=PIEL, w=11)+C(0, -14, 17, 16, PIEL)
MANOS = {'nudillos': P('M-26 12 C-31 -12 -19 -27 0 -27 C19 -27 31 -12 27 12 Z', PIEL, K, 7)+P('M-11 8 V-10 M1 8 V-11 M13 8 V-10', s=SOMBRA, w=4.5),
    'palma': _dedos('M-14 -20 L-20 -44 M-5 -24 L-7 -53 M7 -24 L9 -52 M16 -19 L22 -42 M12 -8 L32 -20')+C(0, -15, 5.5, 6.5, MARCA),
    'cuenco': P('M-28 -22 C-26 2 -14 8 0 8 C14 8 26 2 28 -22 C14 -14 -14 -14 -28 -22 Z', PIEL, K, 7)+P('M-12 -6 L-15 -14 M0 -5 V-13 M12 -6 L15 -14', s=SOMBRA, w=4),
    'dedo': P('M0 -18 L4 -50', s=K, w=19)+P('M-20 4 C-26 -16 -16 -28 2 -28 C18 -28 24 -14 20 4 Z', PIEL, K, 7)+P('M1 -14 L4 -50', s=PIEL, w=11)+P('M-8 -2 V-14 M8 0 V-10', s=SOMBRA, w=4)}
HOMBRO, L1, L2, QUIETA = (94, 238), 66, 84, (50, 200)      # el izquierdo; lo que mide cada hueso, y dónde descansa la muñeca
fijo = lambda v: v if callable(v) else lambda f: v
def brazo(lado, x=None, y=None, giro=None, m='nudillos', hombro=None, color=(TUNICA, TUNICA2), **mov):
    """Un brazo entero con la muñeca en (x, y); el codo sale solo, hacia fuera. ``giro``: el de la mano, o el del brazo si falta. ``m``: una, o {cuál: cuándo}."""
    a, b = hombro or (180+lado*(180-HOMBRO[0]), HOMBRO[1]); x, y = fijo(180+lado*(180-QUIETA[0]) if x is None else x), fijo(QUIETA[1] if y is None else y); giro = giro if giro is None else fijo(giro)
    def huesos(f, quieto=None):
        u, v = quieto or (x(f), y(f)); dx, dy = u-a, v-b; d = max(abs(L1-L2)+3, min(L1+L2-.5, math.hypot(dx, dy))); base = math.degrees(math.atan2(dy, dx))
        if lado < 0 and base > 90: base -= 360
        g = base+lado*math.degrees(math.acos((L1*L1+d*d-L2*L2)/(2*L1*d))); c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); t = math.radians(base)
        return g+90, (math.degrees(math.atan2(d*math.sin(t)-L1*s, d*math.cos(t)-L1*c))-g+180) % 360-180
    en = huesos(0, (180+lado*(180-QUIETA[0]), QUIETA[1]))      # al volver al reposo, la barra lo lleva aquí
    g1 = lambda f: huesos(f)[0]; g2 = lambda f: huesos(f)[1]; codo, mu = (a, b-L1), (a, b-L1-L2)
    sube_ = f'M{a} {b} V{b-L1}'; manga = f'M{a-13} {codo[1]} L{a-22} {mu[1]+22} H{a+22} L{a+13} {codo[1]} Z'
    lleva = lambda de, *que: grupo(Pieza(de), grupo(*que, eje=codo, giro=g2, reposo={'giro': en[1]}), eje=(a, b), giro=g1, reposo={'giro': en[0]})
    l = [Pieza(G(f'translate({mu[0]} {mu[1]})', d if lado < 0 else espejo(d, 0)), corta=True, quieta=int(n == 'nudillos'), ve=v) for n, v, d in ((n, v, MANOS[n]) for n, v in ({'nudillos': 0} | ({m: 1} if isinstance(m, str) else m)).items())]
    hilo = P(f'M{a} {codo[1]-16} V{mu[1]+10}', s=K, w=27)+P(f'M{a} {codo[1]-16} V{mu[1]+6}', s=PIEL, w=15)
    return grupo(lleva(P(sube_, s=K, w=42), Pieza(hilo+P(manga, color[0], K, 13))), lleva(P(sube_, s=color[0], w=29), Pieza(P(manga, color[0])+P(f'M{a-15} {mu[1]+31} H{a+15}', s=color[1], w=6)), grupo(*l, eje=mu, giro=(lambda f: giro(f)-sum(huesos(f))) if giro else 0)), **mov)

# ---- cosas
def oveja(ojos='abierto'):
    """La perdida, de perfil y mirando a la derecha; los pies en y = 0."""
    b = [(-26, -34, 19), (-6, -46, 22), (16, -38, 19), (-12, -26, 20), (10, -24, 19)]
    ojo = {'abierto': C(37, -48, 5.5, 6, BLANCO)+C(38.5, -47, 3, 3.5, K), 'cerrado': P('M31 -46 C34 -41 40 -41 43 -46', s=LANA2, w=4)}[ojos]
    return G('', P('M-22 -14 V-3 M-6 -12 V-3 M8 -12 V-3 M20 -14 V-3', s=K, w=12)*(ojos != 'cerrado'), *(C(x, y, r+3.5, r+3.5, K) for x, y, r in b), *(C(x, y, r-2, r-2, LANA) for x, y, r in b), P('M-30 -28 C-24 -22 -18 -22 -12 -28 M-10 -42 C-4 -36 4 -36 8 -42', s=LANA2, w=5),
        P('M22 -50 C10 -52 8 -42 14 -38 Z', CARA, K, 5), C(36, -44, 15, 17, CARA, K, 6), C(28, -60, 11, 9, LANA, K, 4), ojo)
PALOMA = P('M-34 2 C-26 -18 6 -18 24 -4 L56 -14 L52 8 L24 14 C4 26 -28 22 -34 2 Z', BLANCO, K, 6)+C(-32, -10, 14, 13, BLANCO, K, 6)+P('M-28 -4 C-24 8 -16 10 -8 10', s=BLANCO, w=9)+P('M-45 -10 L-58 -5 L-44 -2 Z', PICO, K, 4)+C(-35, -12, 3, 3.5, K)
ALA = P('M-10 0 C-10 -34 14 -58 44 -58 C42 -32 30 -8 14 4 Z', '#E8EEF8', K, 6)+P('M14 -30 C20 -38 26 -42 32 -44', s='#B9C6DC', w=5)
def paloma(aletea, **mov): return grupo(Pieza(PALOMA), Pieza(ALA, eje=(2, 0), sy=aletea), sx=1.25, sy=1.25, quieta=0, corta=True, **{'eje': (0, 0)} | mov)
def petalo(c=PETALO): return P('M0 -11 C10 -6 9 8 0 11 C-9 8 -10 -6 0 -11 Z', c, K, 3.5)
def destello(r=14, c=ORO2): return P(f'M0 {-r} L{r*.26:.1f} {-r*.26:.1f} L{r} 0 L{r*.26:.1f} {r*.26:.1f} L0 {r} L{-r*.26:.1f} {r*.26:.1f} L{-r} 0 L{-r*.26:.1f} {-r*.26:.1f} Z', c, K, 4)
def brote(h, giro, hojas=1):            # una semilla ya crecida; h, lo que sube
    return G(f'rotate({giro})', P(f'M0 6 V{-h}', s=K, w=14), *(G(f'translate(0 {-h*q:.0f}) scale({s*hojas} {hojas})', P('M0 0 C4 -20 22 -26 34 -22 C32 -6 18 4 0 0 Z', HOJA, K, 5)) for q, s in ((.98, 1), (.9, -1))), P(f'M0 6 V{-h}', s=HOJA, w=6))
def lirio(h, giro): return G(f'rotate({giro})', P(f'M0 6 V{-h}', s=K, w=14), P(f'M0 6 V{-h}', s=HOJA, w=6), P(f'M0 {-h*.3:.0f} C10 {-h*.3-22:.0f} 24 {-h*.3-24:.0f} 32 {-h*.3-18:.0f} C28 {-h*.3-2:.0f} 14 {-h*.3+4:.0f} 0 {-h*.3:.0f} Z', HOJA, K, 5), G(f'translate(0 {-h})', P('M0 6 C-20 0 -32 -18 -34 -40 C-22 -36 -16 -30 -12 -22 C-10 -36 -6 -44 0 -52 C6 -44 10 -36 12 -22 C16 -30 22 -36 34 -40 C32 -18 20 0 0 6 Z', PETALO, K, 6), P('M-5 -14 V-28 M5 -14 V-28', s=ORO, w=5)))
CANTARO = P('M-22 -58 C-16 -48 -34 -40 -34 -20 C-34 0 -20 8 0 8 C20 8 34 0 34 -20 C34 -40 16 -48 22 -58 Z', BARRO, K, 7)+P('M-30 -22 C-16 -14 16 -14 30 -22', s=BARRO2, w=7)+P('M-20 -34 C-22 -28 -23 -24 -23 -18', s='#E9A878', w=6)+C(0, -60, 29, 12, BARRO2, K, 6)
def charco(c, c2): return C(0, -61, 23, 8, c)+P('M-12 -63 H2', s=c2, w=4)
def chorro(c): return P('M0 -66 C-12 -84 -24 -92 -34 -90 C-30 -82 -22 -74 -14 -64 Z M0 -66 C12 -84 24 -92 34 -90 C30 -82 22 -74 14 -64 Z M-9 -64 C-8 -88 -4 -102 0 -110 C4 -102 8 -88 9 -64 Z', c, K, 5)
COPA = P('M-18 -40 C-18 -14 -10 -8 0 -8 C10 -8 18 -14 18 -40 Z M0 -8 V6', ORO, K, 6)+P('M-13 8 H13', s=K, w=14)+P('M-13 8 H13', s=ORO, w=6)+C(0, -40, 18, 6, VINO, K, 5)
def hogaza(parte=0):                    # entera, o una mitad (-1, 1) con su miga
    if not parte: return P('M-50 12 C-54 -18 -28 -30 0 -30 C28 -30 54 -18 50 12 C30 20 -30 20 -50 12 Z', PAN, K, 7)+P('M-24 -18 L-16 -4 M-2 -22 L6 -6 M20 -18 L28 -4', s=PAN2, w=6)
    return G(f'scale({parte} 1)', P('M2 16 L8 4 L0 -6 L8 -18 L2 -30 C30 -28 54 -18 50 12 C38 17 20 18 2 16 Z', PAN, K, 7), P('M2 14 L8 4 L0 -6 L8 -18 L3 -28 C14 -24 18 -10 16 14 Z', MIGA), P('M28 -18 L36 -4', s=PAN2, w=6))
LLAMA = P('M0 0 C-13 -8 -9 -22 2 -36 C12 -22 14 -8 0 0 Z', '#FF9A3C', K, 5)+P('M0 -3 C-5 -8 -3 -14 1 -20 C6 -14 6 -7 0 -3 Z', ORO2)
LAMPARA = P('M-38 -22 C-58 -28 -60 -6 -36 -8', s=K, w=15)+P('M-38 -22 C-58 -28 -60 -6 -36 -8', s=BARRO, w=6)+P('M-36 -26 C-18 -32 8 -32 20 -26 L42 -32 C46 -22 32 0 8 3 H-18 C-36 0 -42 -16 -36 -26 Z', BARRO, K, 7)+P('M-24 -16 C-12 -12 6 -12 16 -16', s=BARRO2, w=6)
def ola(y, c, alto=9, x0=-60, n=9, paso=60): return P(f'M{x0} 222 V{y} '+' '.join(f'q{paso/4:g} {-alto} {paso/2:g} 0 t{paso/2:g} 0' for _ in range(n))+' V222 Z', c, K, 6)
PEZ = P('M-20 0 L-38 -14 V14 Z', '#F28C4B', K, 5)+P('M-24 0 C-12 -18 14 -18 28 0 C14 18 -12 18 -24 0 Z', '#F7A85F', K, 5)+C(14, -3, 3.5, 3.5, K)+P('M-4 -8 C0 -3 0 3 -4 8', s='#C9622B', w=4)

def _a_hombros():
    b = [(84, 110, 23), (110, 102, 24), (142, 108, 22), (180, 110, 22), (218, 108, 22), (248, 102, 23), (262, 114, 18)]
    return G('', P('M100 124 L120 156 M260 124 L240 156', s=K, w=20)+P('M100 124 L120 156 M260 124 L240 156', s=CARA, w=10), *(C(x, y, r+3.5, r+3.5, K) for x, y, r in b), *(C(x, y, r-2, r-2, LANA) for x, y, r in b), P('M76 112 C82 120 92 120 98 112 M238 100 C244 108 254 108 260 100', s=LANA2, w=5),
        P('M272 92 C258 84 252 96 260 102 Z', CARA, K, 5), C(292, 100, 19, 22, CARA, K, 6), C(284, 79, 14, 11, LANA, K, 4), C(295, 95, 7, 7.5, BLANCO), C(297, 96, 3.8, 4.2, K))
A_HOMBROS = _a_hombros()

def zarpa(x, y):
    """Su mano, abierta, con el brazo muy largo (``zarpazo.py``)."""
    return G(f'translate({x} {y})', P('M-22 -10 H22 V880 H-22 Z', PIEL, K, 8), G('scale(1.1)', manaza(PIEL, SOMBRA, K)), P('M-18 -16 H18 V40 H-18 Z', PIEL), C(0, -40, 8, 9, MARCA), P('M-50 880 L-38 150 H38 L50 880 Z', TUNICA, K, 8), P('M-34 176 H34', s=TUNICA2, w=9))

class Jesus(Gato):
    marco = 'translate(180 207) scale(.88) translate(-180 -207)'
    borde, color1, color2 = K, ORO, ESPINO2
    trajes = ('corona',)
    def reposo(self): return foto(self.persona(), 0)
    def palma(self, lado, alza, giro): return zarpa(180, 274-alza)      # solo la pide ``zarpazo.py``; el scratch lo abre con ondas en el agua (``ABRE``)

    # ---- las piezas
    def persona(self, izq=(), der=(), ojos='calma', boca='w', ropa=None, encima=(), medio=(), halo=None, **mov):
        """``izq``/``der``: lo que lleva ``brazo`` tras el lado, o None si no sale. ``ojos``, ``boca``: uno, o {cuál: cuándo}. ``ropa``: cuándo lleva la
        corona, si no es siempre igual. ``encima``: va con la cabeza; ``medio``, delante del cuerpo y detrás de los brazos. ``mov``: el de la cabeza."""
        l = lambda q, que, base: [Pieza(sube(que[n]), corta=True, quieta=int(n == base), ve=v) for n, v in ({base: 0} | ({q: 1} if isinstance(q, str) else q)).items()]      # la de reposo, siempre: a ella vuelve
        corona = Pieza(CORONA, corta=True, quieta=int(bool(self.traje)), ve=ropa) if ropa else self.traje and Pieza(CORONA); mov = {'eje': (180, 184)} | mov
        b = lambda s, v: None if v is None else brazo(s, **v) if isinstance(v, dict) else brazo(s, *v)
        return [grupo(Pieza(AUREOLA, **{'eje': (180, 84+ALTO)} | (halo or {})), **mov), Pieza(CUERPO), grupo(Pieza(sube(MELENA, ROSTRO, BARBAS, BIGOTE)), *l(ojos, OJOS, 'calma'), *l(boca, BOCAS, 'w'), Pieza(sube(CORTINA)), corona, *encima, **mov), *medio, b(-1, izq), b(1, der)]
    def fotos(self, l, *cuando): return [self.svg(foto(l, f)) for f in cuando]

    # ---- teclear y hablar
    def patas(self):                    # al levantarla se le ve la palma
        def pata(l, u):
            v = max(.05, 1-.35*max(0, 1-abs(u-.45)/.35)) if u else 1; x, y = 50-7*u, 200-74*u
            return foto([brazo(l, x if l < 0 else 360-x, y, l*8*u, 'palma' if u > .45 else 'nudillos')], 0) if v else ''
        rayos = P(' '.join(f'M{180+a*math.cos(t):.0f} {70+a*math.sin(t):.0f} L{180+b*math.cos(t):.0f} {70+b*math.sin(t):.0f}' for a, b, t in ((126, 142, math.radians(q)) for q in (-150, -125, -55, -30))), s=ORO, w=9)
        return capas_patas(lambda *c: self.svg(*c, bajo=BAJO), self.callado(ojos='abajo'), self.callado(Pieza(rayos), ojos='grande', boca='feliz'), pata)
    def callado(self, *mas, **p): return foto([*mas, *self.persona(None, None, **p)], 0)
    def teclear(self):                  # de respaldo
        alto = lambda l: (180+l*137, 126, l*8, 'palma')
        return [self.svg(foto(self.persona(() if l < 0 else alto(-1), () if l > 0 else alto(1), ojos='abajo', giro=l*3), 0), bajo=BAJO) for l in (-1, 1)]
    def hablando(self):                 # cada sílaba cae como una semilla y brota; en la más fuerte, un lirio
        a = lambda d: Pieza(G('translate(12 207)', d)); b = lambda d: Pieza(G('translate(348 207)', d))
        q = lambda i, d, *e, **p: self.callado(a(i), b(d), **p)
        return self.dichos(self.callado(), q(brote(26, -8, .7), brote(58, 6), boca='o', giro=-2), q(brote(62, -4), brote(30, 10, .7), boca='abierta', giro=2), q(brote(44, -12, .9), brote(44, 12, .9), boca='feliz', giro=-1),
            q(lirio(88, -5), lirio(88, 5), ojos='feliz', boca='abierta', giro=4, y=-7))

    # ---- por piezas
    def fluido(self): return {'idle': (self.florece() if self.traje else self.llega(), 4400, 132, 0), 'pensar': (self.arena(), 6400, 160, 350), 'caminar': (self.sobre_el_agua(), 960, 48, 0), 'caricia': (self.cura(), 4000, 120, 0), 'bailar': (self.cana(), 2720, 96, 350, 4), 'saludar': (self.vuelve(), 3400, 136, 0, 0, 1)}
    def llega(self):                    # una paloma le trae la corona, que es más grande que ella, y se queda un rato encima
        puesta = .36; x = curva((.02, 430), (.2, 226), (puesta, 196), (.68, 196), (.9, -140)); y = curva((.02, -190), (.13, -70), (.22, -66), (puesta, -12), (.68, -12), (.76, -70), (.9, -190))
        x0, y0 = 196, -12; vuela = lambda f: f < puesta or f > .67; ala = lambda f: .2+.9*onda(f, 30) if vuela(f) else .28
        pesa = lambda f: 7*max(0, 1-abs(f-puesta-.03)/.05); gusto = tramo((.4, 0), (.48, 1), (.64, 1), (.7, 0))
        carga = Pieza(CORONA, eje=(180, 42), quieta=0, corta=True, ve=entre((.02, puesta)), x=lambda f: x(f)-x0, y=lambda f: y(f)-y0, giro=lambda f: 9*onda(f, 7)*(1-suave((f-.22)/.12)))
        return [*self.persona(ojos={'calma': entre((0, .1), (.92, 2)), 'arriba': entre((.1, .36), (.36, .42), (.7, .92)), 'feliz': entre((.42, .7))}, boca={'w': entre((0, .14), (.34, .42), (.7, 2)), 'o': entre((.14, .34)), 'feliz': entre((.42, .7))}, ropa=entre((puesta, 2)),
            y=pesa, giro=lambda f: 3*gusto(f)*onda(f, 7)), carga, paloma(ala, ve=entre((.02, .92)), x=x, y=y, giro=lambda f: 7*gusto(f)*onda(f, 7)+(0 if f < .67 else 10))]
    def florece(self):                  # a la corona le salen flores y se va en pétalos; uno se le queda en la nariz y lo sopla
        cae = .44; sitios = (116, 148, 180, 212, 244)
        nace = lambda i: tramo((.08+.045*i, .01), (.13+.045*i, 1.25), (.16+.045*i, 1))
        flores = [Pieza(flor(1.1), eje=(0, 0), quieta=0, corta=True, ve=entre((.08+.045*i, cae)), x=x, y=ARCO(x)+ALTO, sx=nace(i), sy=nace(i), giro=lambda f, i=i: 50*(1-nace(i)(f))) for i, x in enumerate(sitios)]
        def suelto(i, x, lado):
            t = lambda f: max(0, min(1, (f-cae)/(.34+.02*(i % 3)))); return Pieza(petalo(ROSA if i % 3 == 1 else PETALO), eje=(0, 0), quieta=0, x=lambda f: x+lado*(30+70*t(f))*t(f)+12*math.sin(7*t(f)+i), y=lambda f: ARCO(x)+ALTO-46*4*t(f)*(1-t(f))*.6+190*t(f)**2, giro=lambda f: 300*lado*t(f)+40*i, ve=lambda f: 0 if t(f) <= 0 else min(1, (1-t(f))*5), sx=1.25, sy=1.25)
        petalos = [suelto(i, x, l) for i, (x, l) in enumerate(((100, -1), (116, -1), (134, -1), (152, -.6), (208, .6), (226, 1), (244, 1), (260, 1), (172, -1.4), (190, 1.4)))]
        nx = curva((cae, 180), (.5, 196), (.56, 168), (.62, 181), (.8, 181), (.86, 230), (.94, 330)); ny = curva((cae, 30), (.5, 0), (.56, 50), (.62, 112), (.8, 112), (.86, 70), (.94, -40))
        nariz = Pieza(petalo(ROSA), eje=(0, 0), quieta=0, x=nx, y=ny, giro=lambda f: 90+(60*onda(f, 6) if not .6 < f < .8 else 6*onda(f, 16)), ve=lambda f: int(f > cae)*min(1, (.94-f)*14), sx=1.3, sy=1.3)
        return [*self.persona(ojos={'calma': entre((0, .07), (.9, 2)), 'arriba': entre((.07, .28)), 'feliz': entre((.28, .62)), 'nariz': entre((.62, .8)), 'cerrado': entre((.8, .86)), 'lado': entre((.86, .9))}, boca={'w': entre((0, .28), (.62, .78), (.86, 2)), 'feliz': entre((.28, .62)), 'o': entre((.78, .86))}, ropa=entre((0, cae)),
            giro=lambda f: 2.5*onda(f, 5)*por(f, .28, .6), y=lambda f: -5*max(0, 1-abs(f-.82)/.04)), *flores, *petalos, nariz]
    def arena(self):                    # dibuja un pez en la arena; el viento se lo borra, y de paso se lleva a la oveja. Y vuelve a empezar
        N = 18; pinta0, pinta1, borra0, borra1 = .08, .52, .66, .8; cx, cy = 268, 166
        def pez(t): s = 1 if t < .5 else -1; u = abs(1-2*t); return cx-46+98*u, cy+s*28*math.sin(math.pi*u/.8)
        d = lambda a, b: 'M'+' L'.join('{:.1f} {:.1f}'.format(*pez(a+(b-a)*k/6)) for k in range(7))
        trazos = [Pieza(P(d(i/N, (i+1)/N), s=ARENA2, w=12), quieta=0, corta=True, ve=entre((pinta0+(pinta1-pinta0)*(i+.5)/N, borra0+(borra1-borra0)*(pez((i+.5)/N)[0]-cx+46)/98*.6))) for i in range(N)]
        t = lambda f: max(0, min(1, (f-pinta0)/(pinta1-pinta0))); para = lambda f: por(f, .6, .88, .05)      # con el viento, alza la mano
        q = lambda f: t(f)*(1-suave((f-.86)/.12)); mx = lambda f: pez(q(f))[0]-24+44*para(f); my = lambda f: pez(q(f))[1]+46-96*para(f)
        duna = Pieza(P('M196 222 C200 168 226 128 290 124 C340 122 372 130 400 150 V222 Z', ARENA, K, 7)+P('M330 142 C344 142 356 146 366 152 M222 196 C226 184 230 176 236 170', s='#D2B471', w=6), quieta=0, eje=(300, 222))
        v = lambda f: (f-.62)/.24; rafaga = [Pieza(P(f'M0 {y} c{l*.3:.0f} -10 {l*.6:.0f} 10 {l} 0 c14 -8 12 -24 0 -22', s=BLANCO, w=8), eje=(0, 0), quieta=0, ve=lambda f, q=q: .95*por(f, .6+q, .86+q, .03), x=lambda f, q=q: -120+560*max(0, min(1, v(f-q)))) for y, l, q in ((-34, 70, 0), (22, 90, .03), (186, 60, .01))]
        bx = lambda f: -90+560*suave((f-.64)/.24); bola = Pieza(G('translate(0 24)', oveja()), eje=(0, -14), quieta=0, corta=True, ve=entre((.63, .89)), x=bx, y=lambda f: 40-84*math.sin(math.pi*max(0, min(1, (f-.64)/.24))), giro=lambda f: 420*suave((f-.64)/.24))
        yo = self.persona(der=dict(x=lambda f: mx(f)+58, y=my, giro=lambda f: -32+44*para(f), m={'dedo': entre((0, .62), (.86, 2)), 'palma': entre((.62, .86))}), ojos={'abajo': entre((0, .6), (.95, 2)), 'grande': entre((.6, .84)), 'cerrado': entre((.84, .95))}, boca={'w': entre((0, .6), (.84, 2)), 'o': entre((.6, .84))},
            giro=lambda f: 4-7*para(f), x=4)
        *resto, mano_ = yo; return [grupo(*resto, x=-58), duna, *trazos, grupo(mano_, x=-58), *rafaga, bola]
    def cura(self):                     # la mano que lo acaricia viene con una tirita: la toma entre las suyas, y se va curada
        toma = tramo((.16, 0), (.24, 1), (.52, 1), (.6, 0)); mima = tramo((.62, 0), (.68, 1), (.86, 1), (.92, 0)); sana = .42
        x = tramo((.03, 420), (.16, 246), (.54, 246), (.66, 180), (.87, 180), (.97, 200)); y = tramo((.03, -60), (.16, 148), (.54, 148), (.6, 20), (.66, -22), (.87, -22), (.98, -420)); g = tramo((.03, 46), (.54, 46), (.66, 0))
        brazo_ = capas('M0 -34 V-460', [(K, 44), ('#4BA3F0', 32)]); tirita = G('translate(0 -24) rotate(28)', P('M-22 0 H22', s=K, w=24), P('M-22 0 H22', s='#F58F7C', w=15), P('M-7 0 H7', s='#FFE3D6', w=15))
        visita = grupo(Pieza(brazo_+mano(0, 0, manga='#4BA3F0', borde=K)+P('M0 -80 V-200', s='#4BA3F0', w=32)), Pieza(tirita, eje=(0, -24), corta=True, ve=entre((0, sana))), eje=(0, 0), quieta=0, corta=True, ve=entre((.02, .985)), x=lambda f: x(f)+22*onda(f, 12)*mima(f), y=y, giro=g)
        suelta = Pieza(tirita, eje=(0, -24), quieta=0, corta=True, ve=entre((sana, .6)), x=lambda f: 246-150*(f-sana)/.18, y=lambda f: 150-190*math.sin(math.pi*min(1, (f-sana)/.2))+70*(f-sana)/.18, giro=lambda f: 46-900*(f-sana))
        luz = lambda f: por(f, .26, .5, .06); brilla = Pieza(C(0, 0, 66, 66, ORO2, x_=' fill-opacity=".45"')+C(0, 0, 44, 44, LUZ, x_=' fill-opacity=".8"'), eje=(0, 0), quieta=0, x=246, y=150, ve=luz, sx=lambda f: .7+.3*luz(f)+.06*onda(f, 14), sy=lambda f: .7+.3*luz(f)+.06*onda(f, 14))
        chispa = lambda a, b, q: Pieza(destello(17), eje=(0, 0), quieta=0, x=a, y=lambda f: b-26*max(0, f-q)/.14, ve=lambda f: por(f, q, q+.15, .03), giro=lambda f: 90*(f-q), sx=1, sy=1)
        m = {'nudillos': entre((0, .18), (.57, 2)), 'cuenco': entre((.18, .57))}; s = lambda a, b: lambda f: a+(b-a)*toma(f)
        *resto, i, d = self.persona(dict(x=s(50, 236), y=s(200, 188), giro=s(0, 24), m=m), dict(x=s(310, 314), y=s(200, 178), giro=s(0, -24), m=m), ojos={'calma': entre((0, .05), (.94, 2)), 'lado': entre((.05, .28)), 'cerrado': entre((.28, .42)), 'feliz': entre((.42, .94))}, boca={'w': entre((0, .42), (.92, 2)), 'feliz': entre((.42, .92))},
            giro=lambda f: 4*toma(f)+5*onda(f, 12, .25)*mima(f), y=lambda f: 7*mima(f), x=lambda f: -6*toma(f)); corre = dict(x=lambda f: -34*toma(f))
        return [grupo(*resto, **corre), brilla, grupo(i, d, **corre), visita, suelta, chispa(206, 92, .42), chispa(330, 100, .45), chispa(276, 60, .48)]
    def cana(self):                     # las bodas de Caná: en cada golpe, un cántaro pasa de agua a vino; al cuarto, brindis, y la oveja ya estaba dentro
        t = lambda f: f*4 % 1; d = lambda f: math.cos(4*math.pi*f); bota = lambda f: abs(math.cos(4*math.pi*f)); fin = .95
        def cantaro(i, x):
            q = i/4+.02; salta = lambda f: max(0, math.sin(math.pi*min(1, max(0, (f-q)/.17)))); s = lambda f: 1+.1*salta(f)
            return grupo(Pieza(chorro(VINO), eje=(0, -62), quieta=0, corta=True, ve=entre((q, q+.17)), sy=lambda f: .3+.9*salta(f)), Pieza(CANTARO), Pieza(charco(AGUA, AGUA2), corta=True, quieta=0, ve=entre((0, q), (fin, 2))), Pieza(charco(VINO, VINO2), corta=True, quieta=0, ve=entre((q, fin))), eje=(0, 0), quieta=0, x=x, y=200, sx=lambda f: 2-s(f), sy=s)
        brinda = tramo((.68, 0), (.77, 1), (.91, 1), (.98, 0)); sale = tramo((.74, 0), (.79, 1.15), (.82, 1), (.92, 1), (.96, 0))
        alto = lambda s: lambda f: 128+16*s*d(f)*(1-brinda(f))-14*brinda(f)
        baila = self.persona((56, alto(1), lambda f: -10+8*d(f), 'palma'), dict(x=304, y=alto(-1), giro=lambda f: 10+8*d(f), m={'palma': entre((0, .68), (.96, 2)), 'cuenco': entre((.68, .96))}), ojos='feliz', boca={'feliz': entre((0, .7), (.95, 2)), 'abierta': entre((.7, .95))}, giro=lambda f: 5*d(f))
        copa = Pieza(COPA, eje=(0, 0), quieta=0, corta=True, ve=entre((.68, .96)), x=304, y=lambda f: alto(-1)(f)-12)
        *resto, der = baila; beoda = Pieza(G('translate(-22 0)', oveja()), eje=(0, 0), quieta=0, corta=True, ve=entre((.74, .96)), x=338, y=lambda f: 214-66*sale(f), giro=lambda f: 9*onda(f, 9))
        return [grupo(*resto, copa, der, x=lambda f: 9*d(f), y=lambda f: -26-9*bota(f), sx=.9, sy=.9), beoda, *(cantaro(i, x) for i, x in enumerate((28, 102, 258, 332)))]
    def vuelve(self):                   # la piedra rueda, sale luz, y es él
        rueda = tramo((.1, 0), (.36, 1)); tiembla = lambda f: 3*onda(f, 40)*por(f, .02, .12, .02); nace = tramo((.3, .3), (.47, 1.06), (.52, .98), (.56, 1)); hunde = lambda f: 300*suave((f-.4)/.14)
        saluda = tramo((.56, 0), (.63, 1), (.9, 1), (.97, 0)); hx = lambda f: 310+6*saluda(f)+10*onda(f, 9)*saluda(f)
        monte = Pieza(P('M-30 222 C-24 130 40 60 96 24 C140 -8 224 -8 268 26 C322 64 384 132 390 222 Z', ROCA, K, 8)+P('M44 128 C58 104 74 88 90 78 M300 92 C314 106 324 118 332 132 M30 180 L52 176 M322 172 L340 180', s=ROCA2, w=8)+C(180, 130, 82, 84, K)+C(180, 132, 73, 76, '#F8C95A')+C(180, 134, 58, 62, ORO2)+C(180, 136, 40, 44, LUZ), corta=True, quieta=0, ve=entre((0, .56)), y=hunde)
        brillo = Pieza(C(0, 0, 90, 90, ORO2, x_=' fill-opacity=".5"')+C(0, 0, 66, 66, LUZ, x_=' fill-opacity=".85"'), eje=(0, 0), quieta=0, x=180, y=120, ve=lambda f: por(f, .2, .56, .1), sx=lambda f: .6+1.1*suave((f-.2)/.3), sy=lambda f: .6+1.1*suave((f-.2)/.3))
        piedra = Pieza(C(0, 0, 84, 84, ROCA3, K, 8)+P('M-52 -18 C-44 -40 -28 -52 -8 -56 M20 30 L42 22 M-30 34 L-12 44 M22 -26 L40 -16', s=ROCA2, w=8), eje=(0, 0), quieta=0, corta=True, ve=entre((0, .56)), x=lambda f: 180+230*rueda(f)+tiembla(f), y=lambda f: 128+14*rueda(f)+hunde(f), giro=lambda f: 170*rueda(f))
        *resto, d = self.persona(der=dict(x=hx, y=lambda f: 200-76*saluda(f), giro=lambda f: 8*saluda(f)+12*onda(f, 9)*saluda(f), m={'nudillos': entre((0, .59), (.94, 2)), 'palma': entre((.59, .94))}), ojos={'cerrado': entre((0, .5)), 'calma': entre((.5, .6), (.95, 2)), 'feliz': entre((.6, .95))}, boca={'w': entre((0, .58), (.93, 2)), 'feliz': entre((.58, .93))}, giro=lambda f: 3*saluda(f)*onda(f, 4.5))
        yo = grupo(*resto, d, eje=(180, 190), quieta=0, corta=True, ve=entre((.3, 2)), sx=nace, sy=nace)
        asoma = tramo((.64, 0), (.7, 1.1), (.74, 1), (.88, 1), (.93, 0)); perdida = Pieza(oveja(), eje=(0, 0), quieta=0, corta=True, ve=entre((.63, .94)), x=14, y=lambda f: 276-74*asoma(f), giro=lambda f: 5*onda(f, 6), sx=1.15, sy=1.15)
        return [monte, brillo, yo, piedra, perdida]

    # ---- de cuerpo entero
    def entero(self, paso=lambda f: 0, bota=lambda f: 0, ojos='calma', boca='feliz', **mov):
        """De pie, con la oveja a hombros. ``paso``: de -1 a 1, qué pie va delante."""
        pie = lambda s: Pieza(P('M0 -24 V-4', s=K, w=20)+P('M0 -24 V-4', s=PIEL, w=9)+P('M-10 0 C-10 -12 6 -12 22 -4 L24 3 H-10 Z', PIEL, K, 5)+P('M-11 4 H25', s=K, w=9)+P('M-4 -7 L6 2 M6 -8 L-2 1', s=BARRO2, w=4), eje=(0, -30), x=lambda f: 180+s*26*paso(f), y=lambda f: 196-9*max(0, s*paso2(f)), giro=lambda f: -12*s*paso(f))
        paso2 = mov.pop('alza', lambda f: 0); vuelo = Pieza(P('M150 96 C136 130 124 164 116 190 C136 200 222 200 244 190 C236 164 224 130 212 96 Z', TUNICA, K, 7)+P('M150 132 C144 156 140 172 138 188 M182 150 V190', s=TUNICA2, w=7)+P('M206 96 C226 128 238 164 244 190 C230 196 212 198 198 197 C204 160 184 126 160 100 Z', MANTO, K, 7)+P('M214 130 C222 154 224 172 224 188', s=MANTO2, w=6), eje=(180, 100), sx=lambda f: 1+.05*abs(paso(f)), giro=lambda f: 2.5*paso(f))
        lleva = Pieza(A_HOMBROS, eje=(180, 100), giro=lambda f: 2.5*paso2(f))
        halo, _, cab = self.persona(None, None, ojos, boca)[:3]; cabeza = lambda q: grupo(q, eje=(180, 184), x=0, y=-76, sx=.62, sy=.62, giro=lambda f: 2*paso2(f))
        man = lambda x, y, g: Pieza(G(f'translate({x} {y}) rotate({g}) scale(.62)', MANOS['nudillos'])); manga = lambda d: P(d, s=K, w=30)+P(d, s=TUNICA, w=18)
        return grupo(cabeza(halo), pie(-1), pie(1), vuelo, lleva, cabeza(cab), Pieza(manga('M148 126 L130 152')+manga('M212 126 L230 152')), man(124, 158, -24), man(236, 158, 24), **{'y': bota} | mov)
    def mar(self, v=1):                 # avanza dos olas por vuelta
        return [Pieza(ola(190, AGUA3, 8), quieta=0, x=lambda f: -60*((f*v+.5) % 1)), Pieza(ola(200, AGUA, 9), quieta=0, x=lambda f: -60*(f*v % 1))]
    def sobre_el_agua(self):
        atras, delante = self.mar(2); onda_ = lambda q: Pieza(C(0, 0, 34, 7, 'none', AGUA2, 5), eje=(0, 0), quieta=0, x=lambda f: 184-34*((f+q) % .5)*2, y=198, sx=lambda f: .4+1.1*((f+q) % .5)*2, sy=lambda f: .4+.9*((f+q) % .5)*2, ve=lambda f: 1-((f+q) % .5)*2)
        u = lambda f: (f+.1) % 1; pez = Pieza(G('scale(1.35)', PEZ), eje=(0, 0), quieta=0, corta=True, ve=lambda f: int(u(f) < .8), x=lambda f: 4+52*u(f)/.8, y=lambda f: 214-92*math.sin(math.pi*min(1, u(f)/.8)), giro=lambda f: -52+104*min(1, u(f)/.8))
        return [atras, pez, self.entero(lambda f: math.cos(math.tau*f), lambda f: -4+3*math.cos(2*math.tau*f), 'lado', alza=lambda f: -math.sin(math.tau*f)), onda_(0), onda_(.25), delante]
    def caminar(self): return self.fotos(self.sobre_el_agua(), *(k/8 for k in range(8)))
    def transformar(self):              # la barra se vuelve agua, se hunde hasta los ojos y sube hasta quedar de pie encima
        gota = lambda *l: ''.join(G(f'translate({x} {y}) rotate({g}) scale({s})', P('M0 -12 C10 2 9 11 0 11 C-9 11 -10 2 0 -12 Z', AGUA2, K, 5)) for x, y, g, s in l)
        hundido = foto([grupo(*self.persona(None, None, 'arriba', 'w'), y=64)], 0); pompa = ''.join(C(x, y, r, r, AGUA2, K, 4) for x, y, r in ((116, 190, 8), (244, 186, 10), (262, 170, 6)))
        return [self.svg(foto(self.persona(ojos='abajo', boca='o', giro=3, y=6), 0), ola(192, AGUA, 9)), self.svg(ola(166, AGUA3, 10, -90), hundido, ola(176, AGUA, 11), pompa),
            self.svg(ola(190, AGUA3, 8), aplasta(1.06, .9, foto([self.entero(boca='feliz')], 0)), ola(200, AGUA, 9), gota((70, 150, -30, 1.3), (44, 112, -40, 1), (290, 150, 30, 1.3), (322, 108, 40, 1), (100, 84, -14, .9), (268, 80, 14, .9)))]

    # ---- cuadros
    def idle(self): return {1: self.svg(self.reposo())} | dict(enumerate(self.fotos(*((self.florece(), .14, .3, .47, .6, .7, .84, 1) if self.traje else (self.llega(), .12, .22, .33, .4, .55, .74, 1))), 2))
    def saludar(self): return self.fotos(self.vuelve(), .02, .17, .27, .35, .43, .62, .72, .8)
    def pensar(self): return self.fotos(self.arena(), .02, .15, .28, .4, .52, .68, .74, .88)
    def caricia(self): return self.fotos(self.cura(), .11, .25, .36, .47, .7, .78)
    def bailar(self): return self.fotos(self.cana(), *((k+.45)/8 for k in range(8)))
    def despedir(self):                 # como en Emaús: parte el pan y ya no está. Queda tu mitad, una luz encendida y la oveja dormida
        pon = lambda x, y, d, s=1, g=0: G(f'translate({x} {y}) rotate({g}) scale({s})', d)
        q = lambda *encima, izq=(138, 196, 20, 'cuenco'), der=(222, 196, -20, 'cuenco'), **p: foto(self.persona(izq, der, medio=[Pieza(d) for d in encima], **p), 0)
        rayo = P(' '.join(f'M{180+46*math.cos(a):.0f} {166+40*math.sin(a):.0f} L{180+70*math.cos(a):.0f} {166+62*math.sin(a):.0f}' for a in (math.radians(g) for g in (-160, -20, 180, 0))), s=ORO, w=9)
        parte = q(rayo, pon(138, 166, hogaza(-1), .85, -12), pon(222, 166, hogaza(1), .85, 12), izq=(108, 190, -6, 'cuenco'), der=(252, 190, 6, 'cuenco'), ojos='feliz')
        ofrece = q(izq=(62, 150, -10, 'cuenco'), der=(298, 150, 10, 'cuenco'), boca='feliz', giro=-3)
        luz = foto(self.persona((62, 150, -10, 'cuenco'), (298, 150, 10, 'cuenco'), giro=-3)[1:], 0)+C(180, 72, 114, 114, 'none', ORO, 9)
        mitades = lambda y, g: pon(62, y, hogaza(-1), .85, -g)+pon(298, y, hogaza(1), .85, g)
        brillos = lambda *l: ''.join(pon(x, y, destello(r)) for x, y, r in l)
        mesa = lambda ojos: pon(92, 206, oveja(ojos), 1.5)+pon(218, 186, hogaza(-1), 1.3, 0)+pon(292, 202, LAMPARA, 1.15)
        aura = C(338, 148, 50, 50, ORO2, x_=' fill-opacity=".28"')
        return [self.svg(q(pon(180, 168, hogaza(), 1.05), ojos='abajo')), self.svg(parte), self.svg(ofrece, mitades(126, 8)), self.svg(silueta(luz, ORO2, 16), silueta(luz, LUZ), C(180, 72, 106, 106, LUZ), G('rotate(-3 180 184)', silueta(sube(OJOS['feliz'], BOCAS['w']), '#EFAE2E', 2)), mitades(130, 20), brillos((40, 60, 18), (322, 50, 20), (180, -50, 16))),
            self.svg(C(180, 90, 46, 60, ORO2, x_=' fill-opacity=".5"'), C(180, 90, 22, 34, LUZ), brillos((110, 40, 20), (250, 30, 22), (180, -20, 18), (140, 120, 14), (232, 110, 16)), mesa('abierto')), self.svg(aura, mesa('cerrado'), pon(341, 164, LLAMA, 1.25))]

def por(f, a, b, borde=.05): return max(0, min(1, (f-a)/borde, (b-f)/borde))      # sube en ``a``, se queda y baja en ``b``

if __name__ == '__main__': Jesus.principal()
