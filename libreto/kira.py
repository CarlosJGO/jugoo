"""Dibuja los estados de Kira y Killer Queen: python3 libreto/kira.py shell/assets/cat/keyboard/kira [estado…]

No hay original en SVG: salió de un JPG de los dos, así que aquí se dibuja todo, también idle/1 y teclear.
Idea: quiere una vida tranquila, y su stand hace volar por los aires lo que la estropee. Son dos en la barra:
Kira a la izquierda y Killer Queen detrás, a la derecha; al teclear, cada uno lleva su mitad del teclado.
"""
import math
import gatolib
from gatolib import alza, capas_patas, BAJO, C, G, Gato, P, Pieza, TOP, aplasta, capas, corazon, dentro, entre, estrella, foto, grupo, manaza, mano, onda, tramo

K = '#17101F'
Q1, Q2, Q3, Q4, HALO = '#5D4C82', '#8A75B4', '#D3C3F2', '#3B2E57', '#C79BFF'         # Killer Queen: base, plano claro, brillo, sombra y aura
ORO, ORO2, ROJO = '#F2BE3A', '#A8741A', '#FF4655'
PIEL, PIEL2, PELO, PELO2, PELO3 = '#F8D3AC', '#D99B72', '#F0CF78', '#C4923A', '#FFF0BE'
TRAJE, TRAJE2, CAMISA, CORBATA, VERDE = '#D5D8E6', '#9CA2BD', '#6A4FB0', '#1E1B26', '#4FBF6B'

# ---- adornos
def calavera(x, y, s=1, c='#F6F3EA', borde=None, w=5):
    return G(f'translate({x} {y}) scale({s})', P('M-11 3 C-14 -15 14 -15 11 3 L7 5 V11 H-7 V5 Z', c, borde, w), C(-4.6, -1, 3.2, 3.8, K), C(4.6, -1, 3.2, 3.8, K))
def medalla(x, y, r=17): return C(x, y, r, r, ORO, K, 6)+C(x, y, r-5, r-5, 'none', ORO2, 2.5)+calavera(x, y, r/19, '#FFF3C4')

def reloj(x, y, r, h, m, orejas=False):
    """``h`` y ``m``: la hora. ``orejas``: el que deja Bites the Dust, con las de Killer Queen y su calavera."""
    a = lambda t, l: f'M0 0 L{l*math.sin(math.radians(t)):.1f} {-l*math.cos(math.radians(t)):.1f}'; marcas = ' '.join(f'M{r*.68*math.sin(math.radians(t)):.1f} {-r*.68*math.cos(math.radians(t)):.1f} L{r*.78*math.sin(math.radians(t)):.1f} {-r*.78*math.cos(math.radians(t)):.1f}' for t in range(0, 360, 30))
    o = ''.join(P(f'M{-s*r*.9:.0f} {-r*.3:.0f} L{-s*r*.95:.0f} {-r*1.5:.0f} L{-s*r*.2:.0f} {-r*.9:.0f} Z', Q1, K, 8)+P(f'M{-s*r*.76:.0f} {-r*.7:.0f} L{-s*r*.8:.0f} {-r*1.2:.0f} L{-s*r*.45:.0f} {-r*.9:.0f} Z', Q4) for s in (1, -1)) if orejas else ''
    return G(f'translate({x} {y})', o, C(0, 0, r, r, ORO, K, 8), C(0, 0, r*.86, r*.86, '#FFF9E8', K, 5), P(marcas, s=K, w=6), calavera(0, r*.42, r/60, Q2) if orejas else '', P(a(h*30+m/2, r*.42), s=K, w=11), P(a(m*6, r*.64), s=ROJO, w=8), C(0, 0, 7, 7, K))
def vuelta_atras(x, y, r, giro=0):
    """Flecha en contra de las agujas."""
    d = f'M{r*.87:.0f} {r*.5:.0f} A{r} {r} 0 0 0 {-r*.5:.0f} {-r*.87:.0f}'; p = f'M{-r*.5+16:.0f} {-r*.87-16:.0f} L{-r*.5-6:.0f} {-r*.87+3:.0f} L{-r*.5+20:.0f} {-r*.87+16:.0f}'
    return G(f'translate({x} {y}) rotate({giro})', capas([d, p], [(K, 18), (HALO, 9)]))
def rayos(x, y, a, b, giro=0, n=8, c=HALO):
    t = [math.radians(giro+i*360/n) for i in range(n)]; return capas([f'M{x+a*math.cos(q):.0f} {y+a*math.sin(q):.0f} L{x+b*math.cos(q):.0f} {y+b*math.sin(q):.0f}' for q in t], [(K, 15), (c, 8)])
def golpe(x, y): return G('', capas([f'M{x+a} {y+b} L{x+c} {y+d}' for a, b, c, d in ((-26, 0, -42, -8), (-14, -18, -22, -34), (6, -20, 8, -38))], [(K, 14), (ORO, 7)]))       # el clic
def mecha(x, y): return G('', capas(f'M{x-14} {y+6} C{x-4} {y-6} {x+2} {y+8} {x+10} {y-6}', [(K, 12), ('#FFFFFF', 5)]), estrella(x+13, y-10, 17, ORO, K, 5))
def humos(l): return ''.join(C(x, y, r+3, r+3, K) for x, y, r in l)+''.join(C(x, y, r-3, r-3, '#E9E4F2') for x, y, r in l)
def boom(x, y, s=1, cara=False):
    pico = lambda a, b, n=12, g=0: 'M'+' L'.join(f'{(a if i % 2 else b*(1+.13*(-1)**(i//2)))*math.sin(math.pi*i/n+g):.0f} {-(a if i % 2 else b*(1+.13*(-1)**(i//2)))*math.cos(math.pi*i/n+g):.0f}' for i in range(2*n))+' Z'
    return G(f'translate({x} {y}) scale({s})', P(pico(56, 84), '#FF6A2E', K, 8), P(pico(42, 62, g=.2), '#FFC23A'), P(pico(26, 40, g=.1), '#FFF6D8'), calavera(0, -2, 2.9, '#FFFFFF', K, 2.4) if cara else '')
def go(x, y, s=1, giro=0):
    """ゴ: el ruido de fondo de cuando un stand anda cerca."""
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', capas(['M-15 -13 H11 L9 15', 'M-17 15 H16', 'M15 -25 L19 -18', 'M23 -28 L27 -21'], [(K, 17), (HALO, 8)]))
def sha(s=1):
    """Sheer Heart Attack, mirando a la derecha (``s`` = 1) o a la izquierda."""
    d = P('M-34 12 C-34 4 34 4 34 12 V20 C34 28 -34 28 -34 20 Z', '#3A3450', K, 6)+C(-22, 17, 5, 5, '#A9B4D6')+C(0, 17, 5, 5, '#A9B4D6')+C(22, 17, 5, 5, '#A9B4D6')
    return G(f'scale({s} 1)', d, P('M-20 -20 L-18 -38 L-4 -26 Z M8 -27 L20 -38 L24 -18 Z', '#5E86D6', K, 6), P('M-30 8 C-32 -36 32 -36 30 8 Z', '#7FA8F0', K, 6), P('M-22 -8 C-20 -18 -12 -22 -4 -23', s='#D6E6FF', w=5), P('M-2 -13 L11 -7 L9 1 C2 2 -3 -4 -2 -13 Z M28 -11 L17 -7 L18 1 C24 1 28 -3 28 -11 Z', '#FFE14A', K, 4), P('M4 7 H26', s=K, w=5))
def marco():
    """Las dos manos en rombo alrededor del ojo derecho: el gesto de la foto."""
    a = ['M88 118 L134 54']; pa = 'M92 126 L134 160'; b = ['M202 96 L158 162']; pb = 'M200 88 L160 52'
    codo = lambda *d: capas(d, [(K, 36), (TRAJE, 27)]); puno = lambda *d: capas(d, [(K, 34), ('#FFFFFF', 24)])
    una = lambda l, p, m: capas([p, *l], [(K, 25), (PIEL, 16)])+P(m, s=K, w=36)+capas([p, *l], [(PIEL, 16)])+P(m, s=PIEL, w=27)
    return G('', codo('M66 182 L56 196 L78 146'), puno('M77 148 L80 140'), una(a, pa, 'M86 124 L88 126'))+G('', codo('M178 184 L216 178 L211 122'), puno('M210 122 L209 112'), una(b, pb, 'M205 92 L205 96'))
def visor(x, y): return capas([f'M{x+a*56} {y+b*36} V{y+b*52} H{x+a*38}' for a in (-1, 1) for b in (-1, 1)], [(K, 13), ('#FFFFFF', 6)])

# ---- manos, con la muñeca en 0,0 y los dedos hacia arriba
def _mano(tipo, c, c2, una):
    if tipo == 'nudillos': return P('M-23 21 C-27 4 -16 -9 0 -9 C16 -9 27 4 24 21 Z', c, K, 6)+P('M-11 19 V8 M0 19 V7 M12 19 V8', s=c2, w=3.5)
    if tipo == 'puno': return P('M-17 -2 C-22 -26 -14 -34 0 -34 C15 -34 22 -25 18 -2 C10 8 -10 8 -17 -2 Z', c, K, 6)+P('M-7 -31 V-18 M3 -32 V-18 M12 -29 V-18', s=c2, w=3)
    if tipo in ('pulgar', 'clic'):          # el detonador: el pulgar en alto, o ya apretado sobre el índice
        d = 'M-8 -24 L-13 -52' if tipo == 'pulgar' else 'M-10 -24 L10 -38'
        return capas(d, [(K, 23), (c, 13)])+P('M-19 0 C-24 -24 -14 -32 2 -32 C18 -32 24 -22 20 0 C12 9 -11 9 -19 0 Z', c, K, 6)+P('M0 -22 H17 M0 -12 H18 M1 -3 H15', s=c2, w=3)+capas(d, [(c, 13)])
    dedos = ['M-11 -20 L-17 -42', 'M-4 -22 L-6 -49', 'M5 -22 L6 -49', 'M12 -19 L17 -42', 'M8 -8 L28 -24']
    r = capas(dedos+['M-2 -8 L2 -16'], [(K, 18)])+P('M-2 -8 L2 -16', s=K, w=38)+capas(dedos, [(c, 12)])+P('M-2 -8 L2 -16', s=c, w=31)+P('M-5 -26 V-36 M6 -26 V-36 M-13 -24 L-15 -32', s=c2, w=2.5)
    return r+(P('M-17 -44 v2 M-6 -51 v2 M6 -51 v2 M17 -44 v2', s=una, w=6) if una else '')
def _brazo(h, c, m, giro, tipo, vuelta, w, tela, puno, piel, piel2, una):
    d = f'M{h[0]} {h[1]} L{c[0]} {c[1]} L{m[0]} {m[1]}'; a = math.degrees(math.atan2(m[0]-c[0], c[1]-m[1]))
    return G('', capas(d, [(K, w+9), (tela, w)]), G(f'translate({m[0]} {m[1]}) rotate({giro})'+' scale(-1 1)'*(vuelta and tipo == 'abierta'), _mano(tipo, piel, piel2, una)), G(f'translate({m[0]} {m[1]}) rotate({a:.0f})', puno))
def brazo_k(c, m, giro=0, tipo='abierta', h=(66, 198)):
    """El de Kira: manga clara, puño de la camisa y las uñas rosas, que se cuida."""
    return _brazo(h, c, m, giro, tipo, h[0] > 122, 27, TRAJE, P('M-15 6 H15 V15 H-15 Z', '#FFFFFF', K, 5), PIEL, PIEL2, '#FF9DB4')
def brazo_q(c, m, giro=0, tipo='abierta', h=(306, 198)):
    """El de Killer Queen: oscuro, con su muñequera de tachas. El hombro, bajo: así ``anima`` sabe que el brazo sube desde el suelo."""
    return _brazo(h, c, m, giro, tipo, h[0] > 252, 25, Q1, P('M-17 3 H17 V17 H-17 Z', Q4, K, 5)+C(-8, 10, 3.4, 3.4, ORO)+C(3, 10, 3.4, 3.4, ORO)+C(13, 10, 3.4, 3.4, ORO), Q2, Q4, Q3)

def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): el de Killer Queen, con placas y tachas de oro."""
    placas = ''.join(P(f'M-21 {v} L0 {v+16} L21 {v} V{v+44} L0 {v+60} L-21 {v+44} Z', Q2, K, 5)+P(f'M-12 {v+14} L-2 {v+22}', s=Q3, w=5) for v in range(64, 860, 96))
    return G(f'translate({x} {y})', P('M-30 -6 H30 V880 H-30 Z', Q1, K, 8), placas, manaza(Q2, Q4, K), P('M-36 4 H36 V38 H-36 Z', Q4, K, 7), *[C(a, 21, 7, 7, ORO, K, 3) for a in (-22, 0, 22)])

# ---- cabezas, con el centro en 0,0
def ojos_q(t):
    if t == 'cerrado': return P('M-33 10 L-9 17 M33 10 L9 17', s=K, w=6)
    if t == 'feliz': return P('M-34 16 L-21 3 L-8 17 M34 16 L21 3 L8 17', s=ROJO, w=7)
    a = {'calma': 0, 'grande': -7, 'fino': 4}[t]
    f = lambda s: P(f'M{-39*s} {-4+a} L{-5*s} {10+a*.4:g} L{-7*s} 25 C{-20*s} 33 {-37*s} 25 {-39*s} {-4+a} Z', ROJO, K, 5)+P(f'M{-20*s} {10+a*.6:g} V23', s=K, w=5.5)+C(-29*s, 9+a*.6, 3.4, 3.4, '#FFFFFF')
    return f(1)+f(-1)
def cabeza_q(ojo='calma', boca='raya'):
    casco = 'M-43 -18 C-48 12 -42 34 -24 50 L-9 58 H9 L24 50 C42 34 48 12 43 -18 C30 -44 -30 -44 -43 -18 Z'; oreja = lambda s: f'M{-44*s} -4 L{-50*s} -82 L{-6*s} -34 Z'
    s = capas([oreja(1), oreja(-1), casco], [(HALO, 21), (K, 12)], Q1)
    s += P('M-41 -22 L-44 -63 L-19 -37 Z M41 -22 L44 -63 L19 -37 Z', Q4)+P('M-30 -26 C-18 -36 18 -36 30 -26 L10 -6 L0 8 L-10 -6 Z', Q2)+P('M-14 -29 C-6 -32 2 -32 8 -30 L2 -14 Z', Q3)
    s += P('M-40 -12 L-7 2 L0 14 L7 2 L40 -12', s=K, w=6)+P('M-36 32 C-32 40 -26 45 -19 49 L-14 36 Z M36 32 C32 40 26 45 19 49 L14 36 Z', Q4)
    b = {'raya': P('M-10 42 H10', s=K, w=5), 'w': P('M-13 38 C-11 46 -3 46 0 39 C3 46 11 46 13 38', s=K, w=5), 'abierta': P('M-13 37 H13 C12 52 -12 52 -13 37 Z', '#7A1838', K, 5)}[boca]
    return s+G('', ojos_q(ojo), b)
def ojo_k(s, t, mira=(0, 0)):
    x = s*22; y = 6; a, b = mira
    if t == 'cerrado': return P(f'M{x-13} {y+1} C{x-6} {y+8} {x+6} {y+8} {x+13} {y+1}', s=K, w=6)
    if t == 'feliz': return P(f'M{x-13} {y+6} C{x-7} {y-9} {x+7} {y-9} {x+13} {y+6}', s=K, w=7)
    if t == 'fuera': return P(f'M{x-s*12} {y} L{x+s*12} {y-9} M{x-s*12} {y} L{x+s*12} {y+9}', s=K, w=6)
    h = {'calma': 1, 'abierto': -5, 'grande': -9}[t]; r = 6.5 if t == 'grande' else 8.5         # h: por dónde corta el párpado
    ojo = C(x, y+1, 14, 13 if t != 'calma' else 11, '#FFFFFF')+C(x+a, y+3+b, r, r+1, '#5476D8')+C(x+a, y+3+b, r*.5, r*.6, K)+C(x+a-3, y+b, 2.6, 2.6, '#FFFFFF')
    return ojo+(P(f'M{x-16} {y+h-1} V{y-14} H{x+16} V{y+h-1} Z', PIEL) if t == 'calma' else '')+P(f'M{x-s*14} {y+h+1} C{x-s*4} {y+h-4} {x+s*8} {y+h-4} {x+s*17} {y+h-1}', s=K, w=6.5)
BOCA_K = {'w': P('M-11 34 C-3 38 7 37 14 31', s=K, w=5), 'raya': P('M-10 35 H10', s=K, w=5), 'feliz': P('M-15 30 C-9 41 9 41 15 30', s=K, w=5.5),
    'abierta': P('M-15 29 C-8 32 8 32 15 29 C14 48 -14 48 -15 29 Z', '#7A1E2C', K, 5)+P('M-10 33 C-4 35 4 35 10 33', s='#FFFFFF', w=4), 'o': C(0, 37, 7, 8, '#7A1E2C', K, 5)}
def gesto_k(ojo='calma', boca='w', mira=(0, 0), rubor=False, ceja=0):
    l, r = ojo if isinstance(ojo, tuple) else (ojo, ojo)
    g = ojo_k(-1, l, mira)+ojo_k(1, r, mira)+P(f'M-39 {-9-ceja} L-11 {-6-ceja*.6:g} M39 {-9-ceja} L11 {-6-ceja*.6:g}', s=PELO2, w=6)+P('M1 14 L-4 23 H2', s=PIEL2, w=4)+BOCA_K[boca]
    return g+(C(-34, 25, 9, 5, '#FF8F86')+C(34, 25, 9, 5, '#FF8F86') if rubor else '')
def cabeza_k(lado=0, gesto=True, **p):
    cara = 'M-49 -12 C-53 24 -36 44 -10 53 C-4 55 4 55 10 53 C36 44 53 24 49 -12 C40 -44 -40 -44 -49 -12 Z'
    s = C(-50, 10, 9, 13, PIEL, K, 6)+C(50, 10, 9, 13, PIEL, K, 6)+P(cara, PIEL, K, 7)
    g = gesto_k(**p) if gesto else ''
    pelo = 'M-54 10 C-70 -26 -58 -62 -22 -69 C-8 -80 34 -80 50 -56 C64 -40 62 -10 54 10 C50 2 48 -8 44 -16 C32 -20 14 -22 -8 -40 C-16 -28 -34 -22 -44 -16 C-48 -8 -50 2 -54 10 Z'
    return s+G(f'translate({lado} 0)' if lado else '', g)+P(pelo, PELO, K, 7)+P('M-8 -40 C-14 -52 -10 -62 0 -70 M14 -31 C10 -46 18 -60 30 -66 M34 -22 C34 -38 40 -48 50 -50 M-28 -26 C-38 -40 -36 -52 -26 -62', s=PELO2, w=5)+P('M-50 -26 C-52 -40 -46 -50 -40 -54 M2 -46 C2 -54 6 -60 12 -64', s=PELO3, w=6)

KX, KY, QX, QY = 122, 98, 252, 47            # el centro de cada cabeza en reposo
def cuerpo_k(suelto=False):
    traje = 'M58 214 C54 182 64 160 92 151 H152 C180 160 190 182 186 214 Z'
    s = P(traje, TRAJE, K, 7)+P('M98 150 L122 214 L146 150 Z', CAMISA)+P('M107 152 L118 184 M137 152 L128 178', s='#9C86DC', w=3)
    s += P('M112 152 H132 L137 214 H107 Z', CORBATA, K, 4)+P('M110 172 l12 9 l12 -9 M108 206 l14 7 l14 -7', s=VERDE, w=4)+calavera(122, 194, .92)
    s += P('M96 149 L88 172 L98 178 L93 184 L112 214 L99 152 Z M148 149 L156 172 L146 178 L151 184 L132 214 L145 152 Z', TRAJE2, K, 5)
    return s+P('M70 186 V212 M174 186 V212', s=TRAJE2, w=5)
def cuerpo_q():
    t = 'M196 214 C186 168 194 134 224 122 L236 104 H268 L280 122 C312 130 328 152 324 214 Z'
    s = capas(t, [(HALO, 21), (K, 12)], Q1)+P('M238 104 H266 L270 118 C260 126 244 126 234 118 Z', Q4)+P('M214 138 C228 128 242 132 250 142 V172 C234 180 214 172 208 160 Z M290 138 C276 128 262 132 256 142 V172 C270 180 290 172 296 160 Z', Q2, K, 5)
    return s+P('M222 142 C228 138 234 138 240 142 M266 142 C272 138 278 138 284 142', s=Q3, w=5)+P('M206 190 H316 V214 H206 Z', Q4)+medalla(254, 198, 15)

class Kira(Gato):
    cae = True                          # el saludo empieza con algo entero, que puede caer con la barra
    marco, cx, borde, color1, color2 = '', 180, K, ORO, HALO
    def kira(self, x=0, y=0, giro=0, **p): return G('', G(f'translate({x*.5:g} {max(0, y)})', cuerpo_k()), G(f'translate({KX+x} {KY+y}) rotate({giro})', cabeza_k(**p)))
    def reina(self, x=0, y=0, giro=0, **p): return G('', G(f'translate({x*.5:g} {max(0, y)})', cuerpo_q(), medalla(296, 134, 14)), G(f'translate({QX+x} {QY+y}) rotate({giro})', cabeza_q(**p)))
    def apoyada(self, lado, alza=0):
        return G(f'translate(0 {-alza})' if alza else '', brazo_k((38, 176), (36, 188), 0, 'nudillos') if lado < 0 else brazo_q((328, 172), (326, 188), 0, 'nudillos'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*140} 214)', brazo_k((40, y+40), (40, y), 0, 'abierta', (40, 232)) if lado < 0 else brazo_q((322, y+40), (322, y), 0, 'abierta', (322, 232)))
    def duo(self, *encima, k={}, q={}, izq=None, der=None, izq2='', der2='', atras='', medio='', top=TOP):
        """Los dos. ``izq`` (Kira) y ``der`` (Killer Queen): None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano).
        ``izq2`` y ``der2``: el otro brazo de cada uno, que en reposo no se ve."""
        b = lambda f, l, v: self.apoyada(l) if v is None else f(*v) if v else ''
        return self.svg(atras, self.reina(**q), der2, b(brazo_q, 1, der), medio, self.kira(**k), izq2, b(brazo_k, -1, izq), *encima, top=top)
    def reposo(self): return self.reina()+self.apoyada(1)+self.kira()+self.apoyada(-1)

    # ---- estados
    def idle(self):                     # se mira las uñas, que es su manía, y Killer Queen le copia
        una = ((28, 160), (44, 112), 10, 'abierta'); q = self.duo
        return [q(), q(k=dict(ojo='abierto', mira=(-5, 4), giro=-5), izq=una), q(estrella(24, 52, 17, '#FFFFFF', K, 5), k=dict(ojo='feliz', boca='feliz', rubor=True, giro=-7), izq=una, q=dict(giro=-4)),
            q(k=dict(ojo='abierto', mira=(5, 0), giro=4), q=dict(ojo='grande', boca='w', giro=5), der=((334, 150), (322, 100), 4, 'abierta')), q(k=dict(ojo='cerrado', giro=2), q=dict(ojo='cerrado'))]
    def teclear(self):                  # de respaldo: con las animaciones apagadas, una mano cada vez
        q = lambda l, **p: self.svg(self.reina(), self.kira(**p), brazo_k((38, 146), (40, 92), -6) if l > 0 else self.apoyada(-1), brazo_q((332, 146), (324, 92), 4) if l < 0 else self.apoyada(1), bajo=BAJO)
        return [q(-1, ojo='abierto', mira=(-4, 5), giro=-2), q(1, ojo='abierto', mira=(4, 5), boca='feliz', giro=2)]
    def saludar(self):                  # invoca al stand y hace el marco con las manos, como en la foto
        alza = lambda baja, **p: G(f'translate(0 {baja})', self.reina(**p), self.apoyada(1))
        solo = lambda detras, *o, **p: self.svg(detras, self.kira(**p), self.apoyada(-1), *o)
        palmas = dict(der=((334, 152), (326, 102), 6, 'abierta'), der2='')
        hola = lambda g, **p: self.duo(izq=((30, 146), (36, 76), g, 'abierta'), **p)
        return [solo('', ojo='cerrado'), solo(alza(120), go(214, 20, .9), ojo='abierto', mira=(5, -2)), solo(alza(-4, ojo='grande'), go(184, 2, .9), go(322, 34, .85, 8), ojo='abierto', ceja=3),
            self.duo(marco(), k=dict(ojo=('cerrado', 'abierto')), q=dict(ojo='grande'), izq=(), **palmas), self.duo(marco(), visor(144, 104), k=dict(ojo=('cerrado', 'grande'), boca='feliz', giro=-3), q=dict(ojo='grande', y=-4), izq=(), **palmas),
            self.duo(marco(), estrella(144, 104, 40, '#FFFFFF', K, 6), k=dict(ojo=('cerrado', 'grande'), boca='abierta', giro=-3), q=dict(ojo='feliz', boca='w', y=-4), izq=(), **palmas),
            hola(-12, k=dict(ojo='feliz', boca='feliz', giro=-4), q=dict(boca='w')), hola(16, k=dict(ojo='feliz', boca='feliz', giro=3), q=dict(ojo='feliz', boca='w'))]
    def despedir(self):                 # Bites the Dust: el tiempo va hacia atrás, se los traga y queda el reloj
        def gira(r, a, e, h, m):        # las dos cabezas cayendo en espiral hacia el reloj
            p = lambda t: (180+r*math.cos(math.radians(t)), 90+r*.7*math.sin(math.radians(t)))
            c = lambda d, t: G(f'translate({p(t)[0]:.0f} {p(t)[1]:.0f}) rotate({a}) scale({e})', d)
            return self.svg(rayos(180, 90, 108, 134, a+22), reloj(180, 90, 78, h, m), vuelta_atras(180, 90, 100, a), c(cabeza_q(ojo='grande', boca='abierta'), a-20), c(cabeza_k(ojo='grande', boca='o'), a+160))
        humo = humos(((172, 40, 15), (194, 22, 19), (172, -2, 13), (190, -24, 9)))
        return [self.duo(k=dict(ojo='abierto', mira=(-5, 6), giro=-5), izq=((30, 170), (70, 150), 60, 'puno'), medio='', q=dict(ojo='calma')),
            self.duo(k=dict(ojo='calma', boca='feliz'), q=dict(ojo='grande', giro=4), der=((334, 146), (324, 90), 4, 'pulgar')),
            self.duo(golpe(322, 44), atras=reloj(180, 60, 104, 12, 0), k=dict(ojo='cerrado', boca='feliz'), q=dict(ojo='feliz', boca='w', giro=6), der=((334, 146), (324, 90), 4, 'clic')),
            gira(104, -30, .72, 10, 40), gira(70, -150, .46, 8, 20), self.svg(boom(180, 100, 1.25), reloj(180, 104, 56, 6, 5)), self.svg(humo, reloj(180, 134, 66, 3, 50, True))]
    def caricia(self):                  # le chiflan las manos. A Killer Queen no: convierte esa en una bomba
        m = lambda x, y, g=0, piel='#FFD0A6': G(f'translate({x} {y}) scale(1.05)', mano(0, 0, piel, '#5B8DEF', K, g))
        coge = ((26, 164), (34, 118), 24, 'abierta'); h = lambda *l: ''.join(corazon(*c, borde=K) for c in l)
        return [self.duo(m(118, 8), k=dict(ojo='abierto', mira=(0, -7), ceja=5, y=4)), self.duo(m(52, 60), h((104, -14, 1.2), (160, -30, .9)), k=dict(ojo='feliz', boca='feliz', rubor=True, giro=-9, x=4), izq=coge, q=dict(ojo='fino', giro=-5)),
            self.duo(G('', m(52, 48, 0, '#FF7B6E'), mecha(84, 40)), k=dict(ojo='grande', boca='o', mira=(-6, -3), giro=4, x=6), q=dict(ojo='grande', giro=4), der=((334, 146), (324, 90), 4, 'pulgar')),
            self.duo(G('', m(52, 38, 0, '#FF4A3D'), mecha(76, 40)), golpe(322, 44), k=dict(ojo='cerrado', giro=6, x=8), q=dict(ojo='feliz', boca='w', giro=6), der=((334, 146), (324, 90), 4, 'clic')),
            self.duo(boom(66, 20, .92), k=dict(ojo='fuera', boca='abierta', giro=9, x=12), q=dict(ojo='feliz', boca='abierta', giro=6)), self.duo(h((58, 14, 1.7), (24, -26, .9)), k=dict(ojo='feliz', boca='feliz', rubor=True), q=dict(ojo='feliz', boca='w'))]
    def bailar(self):                   # cada golpe de música, una pose de JoJo distinta, con su ゴ; entre medias se recogen
        k2 = lambda *a: brazo_k(*a, h=(178, 198)); q2 = lambda *a: brazo_q(*a, h=(214, 198))
        poses = {0: dict(k=dict(ojo='abierto', boca='feliz', giro=-10, x=-4), q=dict(ojo='grande', giro=7, y=4), izq=((24, 140), (38, 68), -6, 'abierta'), izq2=k2((206, 192), (176, 204), 280, 'puno'), der=((334, 136), (322, 78), 4, 'puno'), der2=q2((196, 176), (206, 196), 160, 'puno')),
            2: dict(k=dict(ojo=('cerrado', 'grande'), boca='w', giro=9, x=4), q=dict(ojo='feliz', boca='w', giro=-9), izq=((40, 196), (92, 150), 8, 'abierta'), izq2=k2((206, 186), (192, 146), 14, 'puno'), der=((336, 176), (300, 196), -70, 'puno'), der2=q2((200, 176), (212, 184), 20, 'puno')),
            4: dict(k=dict(ojo='feliz', boca='abierta', giro=-10, x=-4), q=dict(ojo='grande', boca='abierta', giro=8, y=4), izq=((26, 196), (52, 204), 160, 'puno'), izq2=k2((200, 146), (188, 82), 0, 'abierta'), der=((334, 146), (324, 92), 6, 'abierta'), der2=q2((196, 176), (206, 196), 160, 'puno')),
            6: dict(k=dict(ojo='cerrado', boca='feliz', giro=9, x=4), q=dict(ojo='feliz', boca='abierta', giro=-8), izq=((26, 148), (38, 92), 4, 'abierta'), izq2=k2((206, 186), (186, 160), -20, 'abierta'), der=((334, 140), (322, 82), 0, 'clic'), der2=q2((196, 176), (206, 196), 160, 'puno'))}
        def q(i):
            if i % 2: return self.duo(k=dict(ojo='calma', y=9), q=dict(y=9), izq=((34, 184), (62, 176), 30, 'puno'), izq2=k2((200, 194), (178, 186), -30, 'puno'), der=((336, 178), (300, 176), -30, 'puno'), der2=q2((200, 176), (212, 184), 20, 'puno'))
            x, y = ((150, -18), (36, 30), (110, -18), (34, 22))[i//2]; return self.duo(go(x, y, 1.1, -8 if i % 4 else 8), golpe(320, 36) if i == 6 else '', **poses[i])
        return [q(i) for i in range(8)]
    def transformar(self):              # Killer Queen aprieta el botón, estallan y del humo salen andando
        sale = aplasta(1.06, .9, dentro(self.caminar()[0]))
        return [self.duo(golpe(322, 44), k=dict(ojo='cerrado', y=6), q=dict(ojo='grande', giro=6), der=((334, 146), (324, 90), 4, 'clic')), self.svg(boom(180, 92, 1.5, True)), self.svg(humos(((60, 190, 26), (110, 200, 20), (262, 200, 22), (312, 190, 28))), sale)]

    # ---- a mano, por piezas; los cuadros son fotos de ellas
    def rodeo(self):                    # pensar: Sheer Heart Attack les da vueltas y Kira lo sigue con la mirada
        ang = lambda f: math.tau*f; hondo = lambda f: math.sin(ang(f))           # 1: delante del todo; -1: detrás
        x, y, e = (lambda f: -138*math.cos(ang(f))), (lambda f: (46 if hondo(f) > 0 else 118)*hondo(f)), (lambda f: .92+.14*hondo(f))
        tanque = lambda s, ve: Pieza(G('translate(180 136)', sha(s)), eje=(180, 136), quieta=0, corta=True, ve=ve, x=x, y=lambda f: y(f)-5*abs(onda(f, 4)), sx=e, sy=e)
        cara = lambda ve, **p: Pieza(G(f'translate({KX} {KY})', gesto_k(**p)), corta=True, ve=ve)
        ojos = [cara(entre((0, .12), (.88, 1.01)), ojo='abierto', mira=(-6, 3)), cara(entre((.12, .38)), ojo='abierto', mira=(0, 7), boca='raya'), cara(entre((.38, .62)), ojo='abierto', mira=(6, 2)), cara(entre((.62, .7)), ojo='cerrado', boca='raya'), cara(entre((.7, .88)), ojo='abierto', mira=(0, -7), ceja=5)]
        # el pelo va encima de la cara y no la toca: vale pintarla después
        return [tanque(-1, lambda f: hondo(f) < -.001), grupo(Pieza(cuerpo_q()+medalla(296, 134, 14)), Pieza(G(f'translate({QX} {QY})', cabeza_q()), eje=(QX, QY+50), giro=lambda f: -7*math.cos(ang(f)))), Pieza(self.apoyada(1)),
            Pieza(cuerpo_k()), grupo(Pieza(G(f'translate({KX} {KY})', cabeza_k(gesto=False))), *ojos, eje=(KX, KY+50), giro=lambda f: -5*math.cos(ang(f))),
            Pieza(brazo_k((200, 206), (158, 172), -14, 'puno', (182, 214)), eje=(190, 207), quieta=0), Pieza(self.apoyada(-1), eje=(36, 207), sy=lambda f: 1-.09*max(0, onda(f, 6))), tanque(1, lambda f: hondo(f) >= -.001)]
    def pensar(self): return [self.svg(foto(self.rodeo(), i/8)) for i in range(8)]
    def paseo(self):                    # caminar: Kira, tan tranquilo con su bocadillo, y Killer Queen flotando a su espalda
        def pierna(fase, c, luz):
            paso = lambda f: onda(f, 1, fase); x, y = 228, 134
            return grupo(Pieza(capas(f'M{x} {y} V{y+30}', [(K, 33), (c, 24)])), grupo(Pieza(capas(f'M{x} {y+30} V{y+58}', [(K, 31), (c, 22)])+P(f'M{x-13} {y+72} V{y+58} H{x+11} C{x+26} {y+60} {x+30} {y+66} {x+29} {y+72} Z', '#6B4430', K, 6)), eje=(x, y+30), giro=lambda f: 8+34*max(0, onda(f, 1, fase+.25))), eje=(x, y), giro=lambda f: -27*paso(f), y=lambda f: -3*max(0, onda(f, 1, fase+.25)))
        brazo = lambda c: capas('M0 0 L-3 26 L4 50', [(K, 29), (c, 20)])
        bolsa = P('M-19 0 H19 L22 44 H-22 Z', '#E8B878', K, 6)+P('M-12 0 C-12 -20 12 -20 12 0', s=K, w=6)+C(0, 23, 9, 8, '#FFF3D6')
        torso = P('M200 138 C196 104 200 78 214 68 H244 C258 78 262 104 258 138 Z', TRAJE, K, 7)+P('M226 66 L240 112 L252 72 Z', CAMISA)+P('M236 70 H247 L247 104 L241 112 L235 104 Z', CORBATA, K, 3)+P('M224 66 L222 88 L240 118 M252 72 L252 88 L243 116', s=TRAJE2, w=5)
        kira = grupo(grupo(Pieza(G('translate(244 84)', brazo(TRAJE2))), Pieza(G('translate(250 140)', bolsa), eje=(250, 136), giro=lambda f: 8*onda(f, 1, .1)), eje=(244, 84), giro=lambda f: -10+9*onda(f)), pierna(.5, TRAJE2, ''), pierna(0, TRAJE, ''), Pieza(torso),
            Pieza(G('translate(230 28) scale(.76)', cabeza_k(lado=9, ojo='calma', boca='w', mira=(4, 0))), eje=(230, 66), giro=lambda f: 2.5*onda(f, 2)),
            Pieza(G('translate(212 84)', brazo(TRAJE), G('translate(4 52) rotate(180) scale(.62)', _mano('puno', PIEL, PIEL2, ''))), eje=(212, 84), giro=lambda f: 26*onda(f)), y=lambda f: -4*abs(onda(f)))
        cola = lambda d, g: Pieza(capas(d, [(HALO, 35), (K, 27), (Q1, 17)]), eje=(92, 128), giro=lambda f: g+7*onda(f, 1, .2+g/40))
        cuerpo = capas('M64 134 C58 104 62 82 80 74 H112 C130 82 132 104 122 134 Z', [(HALO, 21), (K, 12)], Q1)+P('M70 92 C80 86 90 88 94 94 V112 C82 116 72 112 70 104 Z M122 92 C112 86 102 88 98 94 V112 C110 116 120 112 122 104 Z', Q2, K, 4)+medalla(94, 130, 12)
        reina = grupo(cola('M88 130 C80 152 62 164 40 166', 4), cola('M100 132 C100 158 86 178 62 188', -4), Pieza(cuerpo), Pieza(G('translate(96 28) scale(.74)', cabeza_q()), eje=(96, 70), giro=lambda f: 3*onda(f, 1, .3)),
            Pieza(G('scale(.8)', brazo_q((178, 150), (196, 112), 8, 'pulgar', (148, 118))), eje=(118, 94), giro=lambda f: 5*onda(f, 1, .5)), y=lambda f: 7*onda(f, 1, .25))
        return [reina, kira]
    def caminar(self): return [self.svg(foto(self.paseo(), i/8)) for i in range(8)]
    movido = {'pensar': None, 'caminar': None}
    def fluido(self): return super().fluido() | {'pensar': (self.rodeo(), 5000, 100, 350, 0), 'caminar': (self.paseo(), 960, 48, 0, 0)}
    def hablando(self):                 # habla él, muy correcto; en la última palabra le hace eco Killer Queen
        q = lambda k, r={}: self.reina(**r)+self.kira(**k)
        return self.dichos(q({}), q(dict(boca='o')), q(dict(boca='abierta', giro=2)), q(dict(boca='feliz')), q(dict(boca='abierta', giro=-2)), q(dict(ojo='cerrado', boca='abierta', ceja=5, giro=-4, y=-5), dict(ojo='grande', boca='abierta', y=-3)))
    def patas(self):
        brazos = {-1: alza(lambda l, *a: brazo_k(*a), ((38, 176), (36, 188), 0, 'nudillos'), ((38, 146), (40, 92), -6, 'abierta'), self.apoyada, entera=True), 1: alza(lambda l, *a: brazo_q(*a), ((328, 172), (326, 188), 0, 'nudillos'), ((332, 146), (324, 92), 4, 'abierta'), self.apoyada, entera=True)}
        q = lambda k, r: self.reina(**r)+self.kira(**k)
        return capas_patas(lambda *c: self.svg(*c, bajo=BAJO), q(dict(ojo='abierto', mira=(0, 4)), {}), q(dict(ojo='grande', mira=(0, 4), boca='abierta', ceja=5), dict(ojo='grande', boca='abierta')),
            lambda l, u: brazos[l](l, u))

if __name__ == '__main__': Kira.principal()
