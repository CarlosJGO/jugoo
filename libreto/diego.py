"""Dibuja los estados de Diego Brando y The World: python3 libreto/diego.py shell/assets/cat/keyboard/diego [estado…]

No hay original en SVG: salió de dos JPG (los dos juntos, y Diego de espaldas para la caricia), así que aquí se dibuja
todo, también idle/1 y teclear. Idea: para el tiempo y presume de ello. Son dos en la barra, como en ``kira.py``, de
donde salen los brazos y las manos: Diego a la izquierda y The World detrás; al teclear, cada uno lleva su mitad del teclado.
"""
import math, re
from gatolib import alza, capas_patas, BAJO, C, G, Gato, P, Pieza, TOP, aplasta, capas, corazon, dentro, entre, estrella, foto, grupo, manaza, mano, onda, suave, tramo
from kira import K, _brazo, _mano, go, golpe, humos

W1, W2, W3, W4 = '#F2BE2E', '#FFDF6B', '#FFF3B8', '#B97A17'                                  # The World: base, claro, brillo y sombra
PLACA, PLACA2 = '#CDBD9C', '#8F7F63'
PIEL, PIEL2, PELO, PELO2, PELO3 = '#F8D0A6', '#D18F66', '#F4A034', '#BD6A17', '#FFD27A'
CASCO, CASCO2, CASCO3, ORO, ORO2 = '#2B6474', '#4E93A3', '#194350', '#F5C945', '#A8741A'
JERSEY, JERSEY2, REJA = '#3FA9B8', '#26788A', '#E3BE5C'
GUANTE, GUANTE2, PANTALON, PANTALON2 = '#A9683A', '#74421F', '#C4AC72', '#8A7443'
TIEMPO = '#C58BFF'; RODILLO, RODILLO2 = '#F0852B', '#B4551A'

# ---- parar el tiempo: los mismos dibujos, con otros colores
def _tinta(d, f): return re.sub(r'#([0-9A-Fa-f]{6})', lambda m: '#%02X%02X%02X' % f(*bytes.fromhex(m[1])), d)
def negativo(d): return _tinta(d, lambda r, g, b: (255-r, 255-g, 255-b))
def gris(d): return _tinta(d, lambda r, g, b: (round(28+.8*(v := .3*r+.59*g+.11*b)), round(28+.8*v), round(40+.8*v)))
def onda_t(x, y, r, c=TIEMPO): return C(x, y, r, r, 'none', K, 15)+C(x, y, r, r, 'none', c, 7)
def cuchillo(x, y, giro=0, s=1):
    """La punta, hacia arriba; ``x`` e ``y``, su centro."""
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', P('M-7 10 V-18 L0 -34 L7 -18 V10 Z', '#DCE6F2', K, 6)+P('M1 -26 V8', s='#8FA3BC', w=4)+P('M-12 11 H12', s=K, w=11)+P('M-11 11 H11', s=ORO, w=5)+P('M0 17 V31', s=K, w=15)+P('M0 17 V30', s='#8C3B2E', w=7))

LETRAS = {'D': 'M-9 -14 V14 M-9 -14 C15 -16 15 16 -9 14', 'I': 'M0 -14 V14', 'O': 'M0 -14 C-16 -14 -16 14 0 14 C16 14 16 -14 0 -14 Z', 'W': 'M-14 -14 L-7 14 L0 -6 L7 14 L14 -14', 'R': 'M-9 14 V-14 C14 -16 14 4 -7 2 L10 14', 'Y': 'M-11 -14 L0 0 L11 -14 M0 0 V14'}
def letra(l, x, y, s=1, giro=0, c=ORO, w=7): return G(f'translate({x} {y}) rotate({giro}) scale({s})', capas(LETRAS[l], [(K, w+9), (c, w)]))

# ---- brazos
def brazo_d(c, m, giro=0, tipo='abierta', h=(66, 198)):
    """El de Diego: jersey de reja y guante de montar."""
    t = ''
    for (a, b), (x, y), ts in ((h, c, (.4, .8)), (c, m, (.32,))):          # la reja dorada, a lo largo de la manga
        l = math.hypot(x-a, y-b) or 1; u, v = (x-a)/l, (y-b)/l
        for k in ts: p, q = a+(x-a)*k, b+(y-b)*k; t += f'M{p-v*10-u*6:.0f} {q+u*10-v*6:.0f} L{p+v*10+u*6:.0f} {q-u*10+v*6:.0f} '
    return G('', _brazo(h, c, m, giro, tipo, h[0] > 122, 27, JERSEY, P('M-18 -2 L-20 17 H20 L18 -2 Z', GUANTE, K, 5)+P('M-17 11 H17', s=GUANTE2, w=4), GUANTE, GUANTE2, ''), P(t.strip(), s=REJA, w=3.5) if tipo != 'nudillos' else '')
def brazo_w(c, m, giro=0, tipo='abierta', h=(306, 198)):
    return _brazo(h, c, m, giro, tipo, h[0] > 252, 27, W1, P('M-18 1 H18 V19 H-18 Z', PLACA, K, 5)+P('M-6 3 V17 M6 3 V17', s=PLACA2, w=3), W1, W4, '')
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): el de The World, con sus placas."""
    placas = ''.join(P(f'M-27 {v} H27 L22 {v+42} H-22 Z', PLACA, K, 6)+P(f'M-16 {v+14} H16 M-14 {v+27} H14', s=PLACA2, w=4) for v in range(80, 860, 104))
    return G(f'translate({x} {y})', P('M-29 -6 H29 V880 H-29 Z', W1, K, 8), P('M-15 40 V880', s=W2, w=8), placas, manaza(W1, W4, K), P('M-36 4 H36 V40 H-36 Z', PLACA, K, 7)+P('M-18 8 V36 M0 8 V36 M18 8 V36', s=PLACA2, w=4))

# ---- cabezas, con el centro en 0,0
def ojos_w(t):
    if t == 'cerrado': return P('M-32 8 L-9 14 M32 8 L9 14', s=K, w=6)
    if t == 'feliz': return P('M-33 14 L-21 2 L-8 14 M33 14 L21 2 L8 14', s=K, w=7)
    a = {'calma': 0, 'grande': -7}[t]
    return ''.join(P(f'M{-37*s} {-3+a} L{-6*s} {9+a*.4:g} C{-8*s} 23 {-32*s} 23 {-37*s} {-3+a} Z', '#FFFFFF', K, 5)+C(-20*s, 11+a*.4, 5.5, 6.5, '#D2401F')+P(f'M{-40*s} {-6+a} L{-5*s} {8+a*.4:g}', s=K, w=7) for s in (1, -1))
BOCA_W = {'raya': P('M-12 38 C-4 35 4 35 12 38', s=K, w=5)+P('M-6 44 H6', s=W4, w=4), 'w': P('M-15 35 C-6 43 8 42 17 31', s=K, w=5.5), 'abierta': P('M-17 31 H17 C17 52 -17 52 -17 31 Z', '#7A1838', K, 5)+P('M-11 35 H11', s='#FFFFFF', w=5)}
def cabeza_w(ojo='calma', boca='raya', gesto=True):
    s = P('M-46 -6 L-54 -72 L6 -92 L56 -66 L46 -6 C46 30 32 46 16 56 H-16 C-32 46 -46 30 -46 -6 Z', W1, K, 8)
    s += P('M-41 -14 L-48 -67 L-10 -80 L-5 -8 Z', W2)+P('M-36 -30 L-40 -60 L-26 -65 L-24 -34 Z', W3)+P('M10 -84 L49 -63 L41 -14 L6 -8 Z', W1)+P('M36 -20 L42 -56 L50 -61 L42 -14 Z', W4)
    s += P('M4 -88 L0 2', s=W4, w=5)+P('M-45 -14 L-8 0 L0 12 L8 0 L45 -14', s=K, w=6)+P('M-37 28 C-34 38 -28 44 -20 49 L-20 36 Z M37 28 C34 38 28 44 20 49 L20 36 Z', W4)
    return s+(G('', ojos_w(ojo), BOCA_W[boca]) if gesto else '')
def ojo_d(s, t, mira=(0, 0)):
    x = s*22; y = 6; a, b = mira
    if t == 'cerrado': return P(f'M{x-13} {y+1} C{x-6} {y+8} {x+6} {y+8} {x+13} {y+1}', s=K, w=6)
    if t == 'feliz': return P(f'M{x-13} {y+6} C{x-7} {y-9} {x+7} {y-9} {x+13} {y+6}', s=K, w=7)
    if t == 'loco': return C(x, y, 15, 15, '#FFFFFF', K, 5)+C(x+a, y+b, 4.5, 4.5, '#C8322B')+P(f'M{x-s*13} {y-9} L{x+s*17} {y-19}', s=K, w=7)
    h = {'calma': 0, 'abierto': -4, 'grande': -9}[t]                       # siempre caído hacia la nariz: mira por encima del hombro
    return C(x, y+2, 14, 11 if t == 'calma' else 13, '#FFFFFF')+C(x+a, y+4+b, 8, 8.5, '#2FA7A0')+C(x+a, y+4+b, 4, 5, K)+C(x+a-3, y+1+b, 2.6, 2.6, '#FFFFFF')+(P(f'M{x-16} {y-1} V{y-14} H{x+16} V{y-1} Z', PIEL) if t == 'calma' else '')+P(f'M{x-s*15} {y+h+4} L{x+s*17} {y+h-4} L{x+s*21} {y+h-9}', s=K, w=6.5)
BOCA_D = {'w': P('M-10 36 C0 40 10 37 17 28', s=K, w=5.5)+P('M13 26 L20 27', s=K, w=4), 'raya': P('M-10 36 C-3 33 5 33 11 36', s=K, w=5), 'feliz': P('M-14 31 C-4 34 8 33 18 25 C18 44 -6 46 -14 31 Z', '#FFFFFF', K, 5), 'o': C(0, 37, 7, 8, '#7A1E2C', K, 5),
    'abierta': P('M-17 27 C-8 31 10 31 19 24 C20 50 -14 52 -17 27 Z', '#7A1E2C', K, 5)+P('M-11 32 L-7 38 L-3 33 H7 L11 38 L14 30', '#FFFFFF', '#FFFFFF', 2),
    'wryyy': P('M-21 24 C-10 28 10 28 21 24 C27 62 -27 62 -21 24 Z', '#7A1E2C', K, 6)+P('M-15 29 H15 L11 39 L7 31 H-7 L-11 39 Z', '#FFFFFF')+C(0, 47, 10, 5, '#E4566A')}
def gesto_d(ojo='calma', boca='w', mira=(0, 0), rubor=False, ceja=0):
    l, r = ojo if isinstance(ojo, tuple) else (ojo, ojo)
    return ojo_d(-1, l, mira)+ojo_d(1, r, mira)+P(f'M-39 {-13-ceja} L-11 {-6-ceja*.6:g} M39 {-13-ceja} L11 {-6-ceja*.6:g}', s=PELO2, w=6)+P('M2 13 L-4 23 H2', s=PIEL2, w=4)+BOCA_D[boca]+(C(-35, 25, 9, 5, '#FF8F86')+C(35, 25, 9, 5, '#FF8F86') if rubor else '')
def casco(letras=True):
    s = P('M-54 -16 C-60 -78 60 -78 54 -16 C30 -26 -30 -26 -54 -16 Z', CASCO, K, 7)+P('M-42 -30 C-40 -50 -28 -58 -14 -61', s=CASCO2, w=8)+P('M48 -24 C48 -40 42 -50 34 -55', s=CASCO3, w=7)
    s += P('M-66 -10 C-48 -34 48 -34 66 -10 C44 -18 -44 -18 -66 -10 Z', CASCO3, K, 7)
    return s+''.join(letra(l, x, y, .82, g, w=8) for l, x, y, g in (('D', -29, -43, -10), ('I', -3, -48, 0), ('O', 23, -44, 9)))*letras
def melena(): return P('M-46 -14 C-62 6 -66 34 -56 58 L-46 44 L-40 62 L-26 40 H28 L40 62 L47 46 L66 54 C62 44 60 38 60 30 L76 26 C64 18 58 0 46 -14 Z', PELO, K, 7)+P('M-55 20 C-56 32 -54 40 -52 46 M54 12 C56 26 56 34 58 42', s=PELO2, w=5)
def flequillo(): return P('M-52 -18 C-60 6 -58 26 -50 40 C-46 24 -42 8 -28 -14 Z M52 -18 C60 6 58 26 50 40 C46 24 42 8 28 -14 Z M-16 -18 C-14 -4 -8 6 2 12 C0 0 4 -10 14 -18 Z', PELO, K, 6)+P('M-48 -10 C-52 4 -52 14 -50 22', s=PELO3, w=5)
def puntas(): return P('M-52 -12 C-66 -30 -62 -46 -70 -58 C-56 -56 -50 -60 -44 -70 C-40 -62 -34 -66 -28 -84 C-22 -72 -10 -76 -2 -92 C2 -76 12 -76 24 -86 C24 -74 32 -68 46 -72 C44 -60 50 -52 68 -52 C58 -40 62 -26 52 -12 C30 -22 -30 -22 -52 -12 Z', PELO, K, 7)+P('M-40 -28 C-42 -44 -36 -54 -30 -62 M-8 -30 C-12 -48 -8 -62 -2 -72 M24 -30 C24 -46 28 -56 36 -62', s=PELO2, w=5)+P('M-50 -30 C-52 -42 -50 -48 -48 -52', s=PELO3, w=6)
CARA = P('M-47 -14 C-52 20 -36 40 -12 54 C-5 58 5 58 12 54 C36 40 52 20 47 -14 C38 -40 -38 -40 -47 -14 Z', PIEL, K, 7)
def cabeza_d(lado=0, con=True, **p): return melena()+CARA+G(f'translate({lado} 0)' if lado else '', gesto_d(**p))+flequillo()+(G('', casco()) if con else puntas())

DX, DY, WX, WY = 122, 98, 252, 47            # el centro de cada cabeza en reposo
def cuerpo_d():
    s = P('M58 214 C54 182 64 160 92 151 H152 C180 160 190 182 186 214 Z', JERSEY, K, 7)
    s += P('M66 178 L104 214 M78 160 L134 214 M104 156 L164 214 M136 154 L184 198 M178 178 L142 214 M166 160 L112 214 M140 156 L82 214 M108 154 L62 198', s=REJA, w=4)
    return s+P('M94 158 C92 146 98 138 104 138 H140 C146 138 152 146 150 158 C136 166 108 166 94 158 Z', JERSEY2, K, 6)
def cuerpo_w():
    s = P('M196 214 C186 168 194 134 224 122 L236 100 H268 L280 122 C312 130 328 152 324 214 Z', W1, K, 8)+P('M236 104 H268 V116 C260 124 244 124 236 116 Z', PLACA2)
    s += P('M214 138 C228 128 242 132 250 142 V172 C234 180 214 172 208 160 Z M290 138 C276 128 262 132 256 142 V172 C270 180 290 172 296 160 Z', W2, K, 5)+P('M222 143 C228 139 234 139 240 143 M266 143 C272 139 278 139 284 143', s=W3, w=5)
    return s+P('M232 184 H274 M234 198 H272', s=W4, w=5)+P('M284 122 C304 112 330 126 330 152 C330 166 312 172 300 162 C290 152 282 136 284 122 Z', PLACA, K, 6)+P('M296 124 C304 134 308 146 306 160 M310 124 C318 134 321 146 320 158', s=PLACA2, w=4)

def espalda(x, y):
    """La pose de la caricia, con el suelo en ``y``: de espaldas, sin casco, un brazo que rodea la cintura hasta la otra cadera
    y la otra mano junto a la cara, que se vuelve por encima del hombro. Devuelve (cuerpo, cabeza), que se mueven aparte."""
    b = capas('M58 -100 L92 -62 L40 -50', [(K, 38), (JERSEY, 29)])+P('M62 -84 L84 -90 M76 -66 L98 -78 M80 -48 L72 -68 M60 -44 L54 -62', s=REJA, w=4)          # el brazo que da la vuelta por delante
    m = G('translate(72 -138) rotate(18) scale(1.02)', capas(['M-9 -10 L-18 -30', 'M-2 -13 L-4 -40', 'M6 -12 L13 -37', 'M12 -6 L29 -24'], [(K, 19), (PIEL, 11)])+P('M-14 -4 C-14 -18 14 -18 15 -2 L10 20 H-10 Z', PIEL, K, 6)+capas(['M-9 -10 L-18 -30', 'M-2 -13 L-4 -40', 'M6 -12 L13 -37', 'M12 -6 L29 -24'], [(PIEL, 11)]))
    p = P('M-46 6 C-54 -20 -48 -38 -38 -52 H40 C54 -38 60 -20 58 6 Z', PANTALON, K, 7)+P('M4 -20 C2 -10 4 -2 2 6 M-34 -28 C-26 -22 -20 -20 -12 -20 M42 -30 C34 -22 26 -18 18 -18', s=PANTALON2, w=5)
    t = P('M-42 -34 C-46 -62 -68 -80 -66 -110 C-62 -132 -34 -138 0 -138 C36 -138 64 -132 68 -108 C72 -82 50 -64 46 -34 C38 -46 30 -58 4 -60 C-20 -60 -34 -48 -42 -34 Z', JERSEY, K, 7)
    t += P('M-34 -42 C-24 -62 26 -66 38 -42 C20 -34 -14 -34 -34 -42 Z', '#0E2B33', K, 5)+P('M-57 -99 L-8 -62 M-48 -126 L38 -56 M-14 -134 L56 -78 M24 -134 L62 -103 M61 -111 L6 -64 M44 -129 L-36 -60 M12 -134 L-50 -82 M-22 -133 L-58 -104', s=REJA, w=4.5)+P('M2 -124 C-2 -104 -2 -86 4 -68', s=JERSEY2, w=6)
    d = G('translate(-42 -40) rotate(74)', capas(['M-9 -2 V-14', 'M0 -2 V-17', 'M9 -2 V-14'], [(K, 17), (PIEL, 9)]))          # los dedos que asoman por la otra cadera
    cara = P('M4 -40 C30 -42 46 -26 47 -8 L58 8 L48 13 C50 20 50 24 47 28 C44 42 26 46 8 42 Z', PIEL, K, 7)+P('M27 -2 C32 -7 38 -7 44 -3', s=K, w=7)+C(37, 2, 4, 4.5, '#2FA7A0')+P('M22 -17 L46 -12', s=PELO2, w=6)+P('M26 23 C32 30 42 28 48 20 C46 34 32 38 26 23 Z', '#FFFFFF', K, 5)+C(24, 14, 8, 5, '#FF8F86')
    pelo = P('M30 -40 C36 -30 28 -18 22 -8 C20 8 14 20 18 40 C10 52 6 62 10 78 C-4 70 -8 62 -10 54 C-14 70 -24 84 -40 92 C-38 80 -38 72 -36 64 C-48 74 -62 76 -78 70 C-64 62 -58 52 -56 42 C-66 44 -76 40 -84 32 C-66 28 -60 14 -58 0 C-62 -14 -66 -24 -76 -30 C-62 -32 -58 -38 -58 -52 C-50 -46 -44 -50 -40 -66 C-32 -56 -22 -60 -14 -74 C-10 -60 2 -60 14 -70 C14 -58 24 -54 40 -58 C36 -50 42 -44 54 -40 C46 -36 40 -34 30 -40 Z', PELO, K, 7)
    pelo += P('M-40 -34 C-46 -10 -44 16 -58 32 M-18 -46 C-28 -14 -22 20 -40 60 M4 -46 C-8 -16 -2 20 -14 46 M22 -42 C10 -20 12 0 6 24', s=PELO2, w=5)+P('M-30 -44 C-36 -20 -34 0 -38 14 M-6 -52 C-14 -34 -14 -16 -14 0', s=PELO3, w=6)
    q = lambda *c: G(f'translate({x} {y})', *c)
    return q(m, b, p, t, d, P('M-20 -134 C-18 -148 24 -150 30 -134 C16 -124 -8 -124 -20 -134 Z', JERSEY2, K, 6)), q(G('translate(8 -172) scale(.92)', cara, pelo))

# ---- ¡ROAD ROLLER DA!, mirando a la derecha y con el suelo en 207
EJES, ALTO, R = (134, 272), 166, 41
def cilindro(x):
    """Lo ancho del rodillo, que asoma por detrás de su tapa: no gira a la vista."""
    return capas(f'M{x} {ALTO} L{x+26} {ALTO-7}', [(K, 2*R+8), ('#D5DCE8', 2*R-8)])+P(f'M{x+8} {ALTO-R+2} h24 M{x+38} {ALTO-24} l8 10', s='#FFFFFF', w=5)
def tapa(x):
    a = lambda t, d: f'{x+d*math.cos(math.radians(t)):.0f} {ALTO+d*math.sin(math.radians(t)):.0f}'
    return C(x, ALTO, R-4, R-4, '#98A3B8', K, 7)+C(x, ALTO, R-13, R-13, 'none', '#6C7690', 5)+P(f'M{a(-30, 11)} L{a(-30, 27)} M{a(90, 11)} L{a(90, 27)} M{a(210, 11)} L{a(210, 27)}', s='#4B5470', w=9)+C(x, ALTO, 9, 9, ORO, K, 5)
def chasis():
    s = P('M100 142 V112 C100 104 104 100 112 100 H270 C290 100 304 112 306 128 V142 Z', RODILLO, K, 8)+P('M112 110 H198', s='#FFB97A', w=7)+P('M226 110 V122 M240 110 V122 M254 110 V122', s=RODILLO2, w=6)
    s += P('M100 128 H306 V144 H100 Z', ORO, K, 6)+P(' '.join(f'M{x} 141 L{x+10} 131' for x in range(110, 300, 24)), s=K, w=9)
    return s+C(301, 114, 7, 8, '#FFF6C8', K, 5)+capas('M240 100 V76', [(K, 19), ('#6C7690', 10)])
def rodillo(): return G('', *(cilindro(x)+tapa(x) for x in EJES), chasis())

class Diego(Gato):
    cae = True                          # el saludo empieza con algo entero, que puede caer con la barra
    marco, cx, borde, color1, color2 = '', 180, K, ORO, TIEMPO
    def diego(self, x=0, y=0, giro=0, **p): return G('', G(f'translate({x*.5:g} {max(0, y)})', cuerpo_d()), G(f'translate({DX+x} {DY+y}) rotate({giro})', cabeza_d(**p)))
    def mundo(self, x=0, y=0, giro=0, **p): return G('', G(f'translate({x*.5:g} {max(0, y)})', cuerpo_w()), G(f'translate({WX+x} {WY+y}) rotate({giro})', cabeza_w(**p)))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo_d((38, 176), (36, 188), 0, 'nudillos') if lado < 0 else brazo_w((328, 172), (326, 188), 0, 'nudillos'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*140} 214)', brazo_d((40, y+40), (40, y), 0, 'abierta', (40, 232)) if lado < 0 else brazo_w((322, y+40), (322, y), 0, 'abierta', (322, 232)))
    def duo(self, *encima, d={}, w={}, izq=None, der=None, izq2='', der2='', atras='', medio='', top=TOP):
        """Los dos. ``izq`` (Diego) y ``der`` (The World): None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano)."""
        b = lambda f, l, v: self.apoyada(l) if v is None else f(*v) if v else ''
        return self.svg(atras, self.mundo(**w), der2, b(brazo_w, 1, der), medio, self.diego(**d), izq2, b(brazo_d, -1, izq), *encima, top=top)
    def reposo(self): return self.mundo()+self.apoyada(1)+self.diego()+self.apoyada(-1)

    # ---- estados
    def idle(self):                     # se recoloca el casco, le brilla el DIO y The World sonríe con él
        q = self.duo; ala = ((20, 150), (58, 112), 24, 'puno')
        return [q(), q(d=dict(ojo='cerrado', giro=5, y=3), izq=ala), q(estrella(92, 30, 21, '#FFFFFF', K, 5), d=dict(ojo=('cerrado', 'abierto'), boca='feliz', giro=-6), izq=ala, w=dict(ojo='grande', boca='w', giro=-4)),
            q(d=dict(ojo='abierto', mira=(5, -3), giro=4), w=dict(ojo='grande', boca='w', giro=5), der=((334, 150), (322, 100), 4, 'puno')), q(d=dict(ojo='cerrado', giro=2), w=dict(ojo='cerrado'))]
    def teclear(self):                  # de respaldo: con las animaciones apagadas, una mano cada vez
        q = lambda l, **p: self.svg(self.mundo(), self.diego(**p), brazo_d((38, 146), (40, 92), -6) if l > 0 else self.apoyada(-1), brazo_w((332, 146), (324, 92), 4, 'puno') if l < 0 else self.apoyada(1), bajo=BAJO)
        return [q(-1, ojo='abierto', mira=(-4, 4), giro=-2), q(1, ojo='abierto', mira=(4, 4), boca='feliz', giro=2)]
    def saludar(self):                  # un casco solo; el tiempo da un salto y ya lo lleva puesto. D… I… O.
        solo = lambda f=lambda d: d, *o: self.svg(*o, f(G('translate(150 206) scale(1.15)', casco())))
        dio = lambda n: ''.join(letra(l, x, y, 1.5, g, w=8) for l, x, y, g in (('D', 36, -12, -12), ('I', 84, -22, -4), ('O', 134, -20, 6))[:n]); senala = ((24, 152), (36, 106), -8, 'puno')
        hola = lambda g, **p: self.duo(izq=((28, 146), (34, 84), g, 'abierta'), **p)
        return [solo(), solo(negativo, onda_t(150, 150, 92), onda_t(150, 150, 128, W2)), self.duo(d=dict(ojo='cerrado')), self.duo(dio(1), d=dict(ojo='calma', giro=-4), izq=senala), self.duo(dio(2), d=dict(ojo='abierto', giro=3), izq=senala, w=dict(ojo='grande')),
            self.duo(dio(3), d=dict(ojo='grande', boca='abierta', giro=-6, ceja=4), izq=senala, w=dict(ojo='grande', boca='abierta', giro=5), der=((334, 146), (324, 92), 4, 'puno')),
            hola(-12, d=dict(ojo=('cerrado', 'calma'), boca='feliz', giro=-4), w=dict(boca='w')), hola(16, d=dict(ojo=('cerrado', 'calma'), boca='feliz', giro=3), w=dict(ojo='feliz', boca='w'))]
    def despedir(self):                 # ZA WARUDO: se para el tiempo, se va sin que nadie lo vea y queda el casco entre sus cuchillos
        aire = ((30, 20, 118), (92, -22, 152), (270, -20, 208), (334, 30, 244), (22, 112, 88), (340, 122, 272)); clavados = ((52, 164, 196), (88, 172, 172), (264, 172, 190), (300, 164, 166), (334, 172, 194))
        hoja = lambda l, s=1.4: ''.join(cuchillo(x, y, g, s) for x, y, g in l); el = lambda y, g=0, s=1.15: G(f'translate(176 {y}) rotate({g}) scale({s})', casco())
        manda = dict(der=((334, 146), (324, 88), 4, 'abierta')); todo = dentro(self.duo(d=dict(ojo='grande', boca='abierta', ceja=4), w=dict(ojo='grande', boca='abierta'), izq=((26, 150), (34, 92), -8, 'abierta'), **manda))
        quieto = lambda *c: self.svg(gris(onda_t(180, 92, 140)+hoja(aire)), *c)
        return [self.duo(d=dict(ojo='cerrado', boca='w', giro=-4), izq=((26, 150), (34, 92), -8, 'abierta')), self.svg(onda_t(180, 92, 134, '#FFFFFF'), negativo(todo)), quieto(gris(self.mundo(ojo='grande', boca='w')+self.apoyada(1)), self.diego(ojo='calma', boca='feliz'), self.apoyada(-1)),
            quieto(G('translate(0 62)', self.diego(ojo=('cerrado', 'calma'), boca='feliz', giro=8, con=False)), brazo_d((30, 168), (36, 108), 12), gris(el(8))), quieto(gris(el(92))), self.svg(P('M70 30 V84 M176 -10 V50 M282 30 V84', s=TIEMPO, w=8), hoja([(x, y-34, g+(8 if i % 2 else -8)) for i, (x, y, g) in enumerate(clavados)]), el(158, -9)), self.svg(hoja(clavados), el(198))]
    def bailar(self):                   # WRYYYY: una letra más en cada golpe y la cabeza cada vez más atrás, con los puñetazos de The World
        L = (('W', 22, 44, -30), ('R', 38, 8, -20), ('Y', 68, -15, -12), ('Y', 103, -25, -4), ('Y', 138, -25, 4), ('Y', 171, -14, 12)); d2 = lambda *a: brazo_d(*a, h=(178, 198)); w2 = lambda *a: brazo_w(*a, h=(214, 198))
        def q(i):
            n = (2, 2, 4, 4, 5, 5, 6, 6)[i]; g = i//2; grito = ''.join(letra(l, x, y, 1.12, a, W2 if k < 2 else ORO if k < 4 else '#FF8A3C', 8) for k, (l, x, y, a) in enumerate(L[:n]))
            if i % 2: return self.duo(grito, d=dict(ojo='calma', boca='w', y=11), w=dict(y=9, boca='w'), izq=((34, 184), (62, 178), 30, 'puno'), izq2=d2((200, 194), (178, 186), -30, 'puno'), der=((336, 178), (304, 172), -30, 'puno'), der2=w2((200, 176), (212, 184), 20, 'puno'))
            s = (-1, 1)[g % 2]; muda = lambda x, y: G(f'translate({x} {y}) scale(1.75)', _mano('puno', W1, W4, ''))+P(f'M{x-46} {y-52} l-12 -10 M{x+46} {y-52} l12 -10', s=K, w=12)+P(f'M{x-46} {y-52} l-12 -10 M{x+46} {y-52} l12 -10', s='#FFFFFF', w=6)
            return self.duo(grito, G('', muda(*((294, 198), (222, 200))[g % 2])), d=dict(ojo='loco', boca='wryyy', giro=s*(9+4*g), x=s*3, y=14, ceja=6), w=dict(ojo='grande', boca='abierta', giro=-s*7),
                izq=((22, 172), (32, 126), -14, 'abierta'), izq2=d2((208, 176), (206, 140), 20, 'abierta') if g % 2 == 0 else d2((206, 186), (186, 180), -30, 'puno'), der=((336, 178), (318, 186), -40, 'puno') if g % 2 == 0 else ((334, 140), (324, 88), 4, 'puno'), der2=w2((200, 176), (212, 184), 20, 'puno'))
        return [q(i) for i in range(8)]
    def transformar(self):              # miran arriba, cae la apisonadora y del polvo salen montados en ella
        polvo = humos(((30, 192, 24), (70, 200, 18), (300, 200, 20), (338, 190, 24)))
        grieta = P('M10 204 L46 196 L74 205 M350 204 L318 196 L290 205', s=K, w=9)+''.join(capas(d, [(K, 15), (ORO, 7)]) for d in ('M40 60 L24 38', 'M96 40 L88 14', 'M262 30 L272 4', 'M330 66 L350 46'))
        return [self.duo(P('M96 -52 V-22 M150 -52 V-10 M206 -52 V-26', s=TIEMPO, w=8), d=dict(ojo='grande', boca='feliz', mira=(2, -7), y=9, ceja=6), w=dict(ojo='grande', boca='w', y=6), izq=((34, 184), (58, 176), 30, 'puno')),
            self.svg(grieta, G('translate(-14 -2) rotate(-9 200 207)', rodillo()), polvo), self.svg(aplasta(1.05, .9, dentro(self.caminar()[0])), polvo)]

    # ---- a mano, por piezas; los cuadros son fotos de ellas
    def arena(self):                    # pensar: The World para la arena a media caída, y al acabarse le da la vuelta al reloj
        # una vuelta son dos: el reloj gira 180° cada vez y la arena vuelve por donde vino
        cae = tramo((0, 0), (.13, .42), (.24, .42), (.40, 1)); para = lambda f: suave((f % .5-.12)/.02)*(1-suave((f % .5-.24)/.02)); X, Y = 42, 88
        n = lambda f, k: cae(f-k/2) if k/2 <= f < k/2+.5 else 0                                     # cuánto ha caído en la mitad ``k``
        toca = lambda k: entre((k/2, k/2+.5), *[(1, 2)]*(k == 0)); giro = lambda f: 180*(suave((f-.42)/.07)+suave((f-.92)/.07))
        cono = lambda s: P(f'M0 {-s*3} L-19 {-s*31} C-12 {-s*36} 12 {-s*36} 19 {-s*31} Z', W2)
        def camaras(k):
            s = 1 if k == 0 else -1; r = lambda f: max(.02, math.sqrt(max(0, 1-n(f, k)))); e = lambda f: max(.02, math.sqrt(n(f, k)))
            return grupo(Pieza(cono(s), eje=(0, 0), sx=r, sy=r), Pieza(cono(-s), eje=(0, s*34), sx=lambda f: min(1, .35+e(f)*.65), sy=e), Pieza(P(f'M0 0 V{s*31}', s=W2, w=5), corta=True, ve=lambda f: int(.01 < n(f, k) < .97)), corta=True, ve=toca(k), quieta=1-k)
        vidrio = P('M-23 -38 C-23 -16 -5 -8 -5 0 C-5 8 -23 16 -23 38 H23 C23 16 5 8 5 0 C5 -8 23 -16 23 -38 Z', '#DDF3FF', K, 7); marco = capas(['M-27 -41 H27', 'M-27 41 H27'], [(K, 18), (ORO, 9)])+P('M-14 -30 C-13 -22 -9 -16 -6 -12', s='#FFFFFF', w=4)
        reloj = grupo(Pieza(vidrio), camaras(0), camaras(1), Pieza(marco), eje=(0, 0), giro=giro)
        halo = Pieza(onda_t(X, Y, 48), eje=(X, Y), quieta=0, corta=True, ve=lambda f: int(para(f) > .05), sx=(z := lambda f: .8+.22*para(f)), sy=z)
        cara = lambda ve, **p: Pieza(G(f'translate({DX} {DY})', gesto_d(**p)), corta=True, ve=ve); dos = lambda *l: [(a+k, b+k) for k in (0, .5) for a, b in l]
        caras = [cara(entre(*dos((0, .12), (.26, .42)), (1, 2)), ojo='abierto', mira=(-6, 3)), cara(entre(*dos((.12, .26))), ojo='calma', boca='feliz', mira=(4, 0)), cara(entre(*dos((.42, .5))), ojo='abierto', mira=(-6, -5), boca='raya', ceja=4)]
        gw = [Pieza(ojos_w('calma')+BOCA_W['raya'], corta=True, ve=lambda f: int(para(f) <= .05)), Pieza(ojos_w('grande')+BOCA_W['w'], corta=True, quieta=0, ve=lambda f: int(para(f) > .05))]
        gw = [grupo(p, x=WX, y=WY, eje=(0, 0)) for p in gw]
        alto = grupo(Pieza(brazo_w((334, 156), (324, 104), 4)), eje=(322, 207), quieta=0, y=lambda f: 150*(1-para(f)))
        return [grupo(Pieza(cuerpo_w()), grupo(Pieza(G(f'translate({WX} {WY})', cabeza_w(gesto=False))), *gw, eje=(WX, WY+50), giro=lambda f: 5*para(f)-3)), Pieza(self.apoyada(1), y=lambda f: 60*para(f)), alto,
            Pieza(cuerpo_d()), grupo(Pieza(G(f'translate({DX} {DY})', melena()+CARA)), *caras, Pieza(G(f'translate({DX} {DY})', flequillo()+casco())), eje=(DX, DY+50), giro=lambda f: -4+6*para(f)),
            halo, Pieza(brazo_d((30, 184), (40, 168), 0, 'puno')), grupo(reloj, eje=(0, 0), quieta=0, x=X, y=lambda f: Y+3*onda(f, 2)*(1-para(f)), sx=.84, sy=.84)]
    def pensar(self): return [self.svg(foto(self.arena(), f)) for f in (.03, .18, .32, .455, .53, .68, .82, .955)]
    def pose(self):                     # caricia: le quitan el casco, se le suelta el pelo, para el tiempo y posa de espaldas; la mano, congelada
        A, B = .27, .80; X = 126
        de_frente = lambda f: 1-suave((f-A+.035)/.035) if f < .5 else suave((f-B)/.035); vuelto = lambda f: suave((f-A)/.04)*(1-suave((f-B+.035)/.035)); hay = lambda f: int(A <= f < B); rebote = tramo((A+.03, 0), (A+.07, 1), (A+.11, -.35), (A+.15, 0), (.53, 0), (.56, 1.3), (.60, -.3), (.64, 0))
        cara = lambda r, si=1, **p: Pieza(G(f'translate({DX} {DY})', gesto_d(**p)), corta=True, ve=entre(*r), quieta=si)
        caras = [cara(((0, .05), (.97, 2))), cara(((.05, .16),), 0, ojo='abierto', mira=(0, -7), boca='raya', ceja=3), cara(((.16, A),), 0, ojo='grande', mira=(-4, -6), boca='o', ceja=5), cara(((B, .97),), 0, ojo='feliz', boca='feliz', rubor=True)]
        sube = tramo((.15, 0), (.21, 1), (B+.03, 1), (B+.09, 0)); hx, hy = (lambda f: -92*sube(f)), (lambda f: -58*sube(f)+tramo((B+.09, 0), (B+.11, 5), (B+.15, 0))(f))        # por dónde anda el casco
        baja = tramo((0, -330), (.12, 0), (B+.1, 0), (.99, -330)); m = mano(0, 0, '#FFD0A6', '#5B8DEF', K); quieta = lambda f: suave((f-A-.03)/.03)*(1-suave((f-B+.05)/.03))
        G_ = lambda d: G(f'translate({DX} {DY})', d); c, k = espalda(X, 207)
        ambos = lambda color, frio: [Pieza(color, ve=lambda f: 1-frio(f)), Pieza(gris(color), ve=frio, quieta=0)]
        pelo = grupo(Pieza(G_(puntas()), eje=(DX, DY-14), quieta=0, sx=(z := tramo((.15, .7), (.2, 1.06), (.23, 1), (B+.05, 1), (B+.09, .7))), sy=tramo((.15, .1), (.2, 1.22), (.23, 1), (B+.05, 1), (B+.09, .1))), ve=lambda f: int(.15 < f < B+.09), corta=True, quieta=0)
        frente = grupo(Pieza(cuerpo_d()), grupo(Pieza(G_(melena()+CARA)), *caras, Pieza(G_(flequillo())), pelo, eje=(DX, DY+50), giro=tramo((.05, 0), (.12, -3), (.2, 4), (A, 0))), Pieza(self.apoyada(-1)), eje=(DX, 207), sx=lambda f: max(.02, de_frente(f)), corta=True, ve=lambda f: int(not A <= f < B))
        atras = grupo(Pieza(c), Pieza(k, eje=(X+6, 60), giro=lambda f: 2.5*onda(f, 5)*vuelto(f)+4*rebote(f)), eje=(X, 207), corta=True, quieta=0, ve=hay, sx=lambda f: max(.02, vuelto(f)*(1+.07*rebote(f))), sy=lambda f: 1-.06*rebote(f))
        sale = lambda t, x, y, d, e=B-.05: Pieza(d, eje=(x, y), quieta=0, sx=(z := tramo((t, .02), (t+.03, 1.25), (t+.06, 1), (e, 1), (e+.03, .02))), sy=z, ve=lambda f: int(t < f < e+.03), corta=True, y=lambda f: 3*onda(f, 6, x/90))
        aro = Pieza(onda_t(X, 110, 60), eje=(X, 110), quieta=0, sx=(z := lambda f: .3+2.6*suave((f-A)/.12)), sy=z, ve=lambda f: suave((f-A)/.02)*(1-suave((f-A-.06)/.07)))
        w = dict(eje=(WX, WY+50), giro=tramo((.05, 0), (.14, -5), (A, 0), (A+.06, 11), (B, 11), (B+.08, 0)))
        rie = entre((A, B)); base = cabeza_w(gesto=False); gw = lambda o, b, ve, si: grupo(Pieza(ojos_w(o)+BOCA_W[b], corta=True, ve=ve, quieta=si), x=WX, y=WY, eje=(0, 0))
        return [Pieza(cuerpo_w()), grupo(Pieza(G(f'translate({WX} {WY})', base)), gw('calma', 'raya', lambda f: 1-rie(f), 1), gw('grande', 'w', rie, 0), **w), Pieza(self.apoyada(1)), aro, atras, frente,
            grupo(*ambos(G_(casco()), quieta), x=hx, y=hy, eje=(DX, DY-40), giro=lambda f: -14*sube(f), sx=(e := lambda f: 1-.28*sube(f)), sy=e), grupo(*ambos(G(f'translate({DX} 26) scale(1.05)', m), quieta), quieta=0, eje=(DX, DY-40), x=hx, y=lambda f: baja(f)+(hy(f) if f < B+.09 else 0), sx=e, sy=e),
            sale(A+.08, 214, -18, go(214, -18, 1.05, 8)), sale(A+.13, 330, 92, go(330, 92, .95, -8)), sale(A+.18, 226, 84, estrella(226, 84, 20, '#FFFFFF', K, 5)), sale(B+.06, 186, 30, corazon(186, 26, 1.3, borde=K), .95)]
    def caricia(self): return [self.svg(foto(self.pose(), f)) for f in (.11, .22, .35, .48, .56, .93)]
    def paseo(self):                    # caminar: de pie en la apisonadora, de brazos cruzados, y The World empujando
        gira = lambda x: grupo(Pieza(cilindro(x)), Pieza(tapa(x), eje=(x, ALTO), giro=lambda f: 720*f)); tiembla = lambda f: -2.2*abs(onda(f, 2)); X, Y = 176, 104
        nube = lambda k: Pieza(C(240, 64, 14, 14, K)+C(240, 64, 9, 9, '#E9E4F2'), eje=(240, 64), quieta=0, x=lambda f: -46*((f+k) % 1), y=lambda f: -58*((f+k) % 1), sx=(z := lambda f: .4+1.1*((f+k) % 1)), sy=z, ve=lambda f: min(1, 6*((f+k) % 1))*(1-suave(((f+k) % 1-.5)/.5)))
        piernas = capas(['M156 76 L148 112', 'M174 76 L182 112'], [(K, 27), (PANTALON, 18)])+P('M138 114 H160 M174 114 H196', s=K, w=15)+P('M140 113 H158 M176 113 H194', s=GUANTE2, w=7)
        torso = P('M142 84 C136 58 142 42 154 38 H178 C190 42 196 58 190 84 Z', JERSEY, K, 7)+P('M144 60 L166 82 M156 42 L188 74 M188 58 L164 82 M176 42 L144 74', s=REJA, w=4)
        cruza = capas(['M146 50 L140 68 L180 66', 'M186 50 L194 68 L158 72'], [(K, 26), (JERSEY, 17)])+P('M178 56 l14 -1 l3 16 l-16 3 Z M154 64 l-15 2 l3 15 l15 -1 Z', GUANTE, K, 5)
        diego = grupo(grupo(Pieza(piernas+torso), Pieza(G('translate(168 9) scale(.71)', cabeza_d(lado=8, ojo='calma', boca='feliz', mira=(4, 0))), eje=(166, 38), giro=lambda f: -7+3*onda(f, 1, .2)), Pieza(cruza), x=X-166, y=-8), y=lambda f: 1.6*tiembla(f-.06), eje=(X, Y), giro=lambda f: 1.5*onda(f))
        cola = capas('M44 140 C38 164 24 176 6 180', [(K, 30), (W1, 20)])+capas('M58 142 C56 172 40 190 18 196', [(K, 30), (W1, 20)]); cuerpo = P('M24 142 C18 112 24 92 40 84 H66 C82 92 88 112 78 142 Z', W1, K, 7)+P('M34 100 C44 94 52 98 54 106 V122 C44 126 34 120 32 112 Z M74 100 C66 94 60 98 58 106 V122 C66 124 74 120 76 112 Z', W2, K, 4)+P('M34 134 H70', s=W4, w=5)
        empuja = lambda y: capas(f'M66 {y} L104 {y+8}', [(K, 27), (W1, 18)])+P(f'M100 {y-9} h13 v28 h-13 Z', PLACA, K, 5)
        mundo = grupo(Pieza(cola, eje=(52, 138), giro=lambda f: 6*onda(f, 1, .3)), Pieza(empuja(96)), Pieza(cuerpo), Pieza(G('translate(54 42) scale(.68)', cabeza_w('grande', 'abierta')), eje=(54, 80), giro=lambda f: 6+3*onda(f, 2)), Pieza(empuja(112)), x=lambda f: -8+4*onda(f, 2), y=lambda f: 4*onda(f, 1, .25))
        return [mundo, nube(0), nube(.5), *map(gira, EJES), diego, Pieza(chasis(), y=tiembla)]
    def caminar(self): return [self.svg(foto(self.paseo(), i/8)) for i in range(8)]
    movido = dict.fromkeys(('pensar', 'caricia', 'caminar'))
    def fluido(self): return super().fluido() | {'pensar': (self.arena(), 6000, 150, 350, 0), 'caricia': (self.pose(), 4200, 140, 0, 0), 'caminar': (self.paseo(), 960, 48, 0, 0)}
    def hablando(self):                 # presume él; The World solo abre la boca para el WRYYY
        q = lambda d, w={}: self.mundo(**w)+self.diego(**d)
        return self.dichos(q({}), q(dict(boca='o', giro=-2)), q(dict(boca='abierta', giro=2)), q(dict(boca='feliz')), q(dict(boca='abierta', ceja=4, giro=-3)), q(dict(ojo='loco', boca='wryyy', ceja=7, y=-7, giro=5), dict(ojo='grande', boca='abierta')))
    def patas(self):
        brazos = {-1: alza(lambda l, *a: brazo_d(*a), ((38, 176), (36, 188), 0, 'nudillos'), ((38, 146), (40, 92), -6, 'abierta'), self.apoyada, entera=True), 1: alza(lambda l, *a: brazo_w(*a), ((328, 172), (326, 188), 0, 'nudillos'), ((332, 146), (324, 92), 4, 'puno'), self.apoyada, entera=True)}
        q = lambda d, w: self.mundo(**w)+self.diego(**d)
        return capas_patas(lambda *c: self.svg(*c, bajo=BAJO), q(dict(ojo='abierto', mira=(0, 4)), {}), q(dict(ojo='loco', boca='wryyy', ceja=6), dict(ojo='grande', boca='abierta')),
            lambda l, u: brazos[l](l, u))

if __name__ == '__main__': Diego.principal()
