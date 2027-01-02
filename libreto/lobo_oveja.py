"""Dibuja los estados del lobo con piel de oveja: python3 libreto/lobo_oveja.py shell/assets/cat/keyboard/lobo_oveja [estado…]

Sin original en SVG: se dibuja todo, también idle/1 y teclear, a partir de un grabado.
Idea: la oveja está muerta y nunca cambia de cara; todo lo que pasa, pasa debajo. Siniestro (lo eligió el usuario): nada se
le escapa sin querer, los colmillos los enseña a propósito. La careta tiene agujeros de verdad, así que al levantarse los
ojos se quedan con el lobo.
"""
import math
from gatolib import alza, capas_patas, aplasta, dentro, entre, foto, grupo, mano, onda, Pieza, BAJO, C, G, Gato, P, capas, espejo

K, HUECO = '#1D1722', '#0E0A12'
LANA, LANA2, CUERO, CUERO2, ROSA = '#F4EEE2', '#CDBFB0', '#DDC8AF', '#B79B82', '#BE8580'
LOBO, LOBO2, LOBO3 = '#5A6079', '#3F4459', '#8D93AB'
OJO, OJO2, MARFIL, BOCA, LENGUA = '#FFC81E', '#FF8A1E', '#FFF7E2', '#5A0F20', '#D8546C'
ORO, ORO2, LUNA, LUNA2 = '#E7A93C', '#A86F22', '#FFF0C2', '#DCC68F'

# ---- lana: bolas fundidas en una sola mancha, con sus rizos
def bolas(l): return ' '.join(f'M{x-r:.1f} {y:.1f} a{r} {r} 0 1 1 {2*r} 0 a{r} {r} 0 1 1 {-2*r} 0 Z' for x, y, r in l)
def lana(l, rizos=(), w=13, c=LANA, c2=LANA2):
    d = bolas(l); return G('', P(d, c, K, w), P(d, c), P(' '.join(f'M{x-6} {y} c0 -9 12 -9 12 0 c0 6 -7 6 -7 1' for x, y in rizos), s=c2, w=4.5) if rizos else '')
def mecha(x, y, s=1, giro=0):               # un mechón suelto
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', lana([(-9, 0, 9), (4, -6, 10), (10, 5, 8)], [(2, 0)], 11))
def cencerro(x, y, s=1, giro=0):
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', C(0, 23, 6, 6, ORO2, K, 5), P('M-10 -12 C-12 -24 12 -24 10 -12', s=K, w=6), P('M-11 -13 H11 C14 0 18 10 21 20 H-21 C-18 10 -14 0 -11 -13 Z', ORO, K, 6), P('M-12 11 H13', s=ORO2, w=6), P('M-6 -5 L-9 5', s='#FFE08A', w=5))
def luna(x, y, r, f=.5):
    """``f``: 0 nueva, .5 llena, 1 nueva otra vez."""
    a = math.cos(math.tau*f)*r; crece = f < .5; lado = 1 if crece else 0
    luz = P(f'M0 {-r} A{r} {r} 0 0 {lado} 0 {r} A{abs(a):.1f} {r} 0 0 {int((a < 0) == crece)} 0 {-r} Z', LUNA) if .02 < f < .98 else ''
    return G(f'translate({x:g} {y:g})', C(0, 0, r, r, '#4A4560', K, 7), luz, C(-r*.3, -r*.25, r*.2, r*.2, LUNA2)+C(r*.28, r*.3, r*.26, r*.24, LUNA2) if .4 < f < .6 else '')
def ojillos(x, y, s=1, mira=(0, 0), giro=0):
    """Otro par de ojos, dentro de la lana."""
    d = ' '.join(f'M{l*4} 4 C{l*10} -9 {l*22} -14 {l*30} -10 C{l*28} 6 {l*14} 12 {l*4} 4 Z' for l in (-1, 1))
    return G(f'translate({x} {y}) rotate({giro}) scale({s})', P(d, HUECO, HUECO, 9), P(d, OJO), ''.join(C(l*17+mira[0], -2+mira[1], 3.6, 4.6, HUECO) for l in (-1, 1)))

# ---- manos de lobo: la muñeca en 0,0 y los dedos hacia arriba
def dedo(x, y, giro, largo=13, una=24, a=8):
    return G(f'translate({x} {y}) rotate({giro})', P(f'M{-a+2} {-largo} C{-a+2} {-largo-una*.5:.0f} -2 {-largo-una*.8:.0f} 2 {-largo-una} C6 {-largo-una*.6:.0f} {a-1} {-largo-una*.4:.0f} {a-2} {-largo} Z', MARFIL, K, 5), capas(f'M0 4 V{-largo}', [(K, 2*a+9), (LOBO, 2*a)]))
def garra():                                # en pocos trazos, para que ``anima.py`` vea el mismo brazo cuando sale de la pezuña
    unas = dedos = ''
    for x, y, g, largo, u in ((-18, -16, -34, 13, 25), (-7, -24, -10, 15, 27), (7, -24, 10, 15, 27), (18, -16, 34, 13, 25)):
        c, n = math.cos(math.radians(g)), math.sin(math.radians(g)); q = lambda a, b: f'{x+a*c-b*n:.1f} {y+a*n+b*c:.1f}'
        unas += f'M{q(-7, -largo)} C{q(-7, -largo-u*.5)} {q(-2, -largo-u*.8)} {q(1, -largo-u)} C{q(6, -largo-u*.6)} {q(7, -largo-u*.4)} {q(7, -largo)} Z '; dedos += f'M{q(0, 4)} L{q(0, -largo)} '
    return G('', P(unas, MARFIL, K, 5), capas(dedos, [(K, 25)])+capas(dedos, [(LOBO, 16)]), P(bolas([(-7, -12, 15), (7, -12, 15), (0, -8, 15)]), LOBO), P('M-13 -4 C-13 -16 -5 -19 0 -19 C5 -19 13 -16 13 -4 C6 1 -6 1 -13 -4 Z', LOBO2), P('M-10 -28 L-6 -22 M0 -32 V-24 M10 -28 L6 -22', s=K, w=4))
def indice(): return G('scale(1.2)', dedo(2, -22, 0, 20, 30), C(0, -10, 20, 17, LOBO, K, 6), P('M-10 -24 V-10 M0 -24 V-10 M10 -24 V-10', s=LOBO2, w=5))
def pezuna(): return G('', P('M-14 4 C-18 -14 -16 -32 -3 -36 L0 -24 L3 -36 C16 -32 18 -14 14 4 Z', '#94705F', K, 6), P('M0 -22 V-6', s=K, w=5))
def posada():                               # apoyada: cada dedo con su uña, clavada en la barra
    xs = (-24, -8, 8, 24); u = ' '.join(f'M{x-6} 8 C{x-7} 18 {x-3} 25 {x} 32 C{x+4} 25 {x+7} 18 {x+6} 8 Z' for x in xs); d = bolas([(x, 4, 9) for x in xs]+[(-10, -8, 15), (10, -8, 15)])
    return G('', P(u, MARFIL, K, 9), P(u, MARFIL), P(d, LOBO, K, 12), P(d, LOBO), P('M-16 0 V9 M0 0 V9 M16 0 V9', s=K, w=5))
MANOS = {'garra': garra, 'indice': indice, 'pezuna': pezuna, 'posada': posada, 'nada': lambda: ''}
def brazo(lado, codo, muneca, giro=0, m='garra', hombro=(104, 200)):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Manga de lana hasta la muñeca, y de ahí sale la mano del lobo."""
    a, b, c = hombro, codo, muneca; l = []
    for (x, y), (u, v), r in ((a, b, (19, 17)), (b, c, (17, 16))):
        n = max(2, round(math.hypot(u-x, v-y)/13)); l += [(round(x+(u-x)*k/n, 1), round(y+(v-y)*k/n, 1), r[k % 2]) for k in range(n)]
    dx, dy = c[0]-b[0], c[1]-b[1]; n = math.hypot(dx, dy) or 1; ux, uy = dx/n, dy/n; p = (c[0]-ux*9, c[1]-uy*9)
    puno = [(round(p[0]-uy*t, 1), round(p[1]+ux*t, 1), 11) for t in (-15, 0, 15)]
    s = G('', G(f'translate({c[0]:g} {c[1]:g}) rotate({giro})', MANOS[m]()), lana(l+puno, [(round(b[0]), round(b[1]+4)), (round((a[0]+b[0])/2)+3, round((a[1]+b[1])/2)+3)]))
    return G('', espejo(s) if lado > 0 else s)
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): cuatro uñas, en ±40 y ±14."""
    d = lambda b, t, g: G(f'translate({b} -40) rotate({g})', P(f'M-9 {-t} C-9 {-t-26} -3 {-t-42} 3 {-t-54} C8 {-t-34} 10 {-t-20} 9 {-t} Z', MARFIL, K, 6), capas(f'M0 8 V{-t}', [(K, 35), (LOBO, 23)]))
    lados = [(s*(26+(k % 2)*4), 74+k*24, 22) for k in range(34) for s in (-1, 1)]+[(0, 74+k*24, 26) for k in range(34)]
    return G(f'translate({x} {y})', P('M-22 0 H22 V90 H-22 Z', LOBO, K, 8), d(-27, 26, -14), d(27, 26, 14), d(-10, 36, -3), d(10, 36, 3), P('M-38 -34 C-38 -56 38 -56 38 -34 C38 -10 28 4 22 14 H-22 C-28 4 -38 -10 -38 -34 Z', LOBO, K, 7), P('M-18 6 H18 V40 H-18 Z', LOBO), P('M-20 -14 C-20 -34 -8 -38 0 -38 C8 -38 20 -34 20 -14 C10 -6 -10 -6 -20 -14 Z', LOBO2), lana(lados, [(s*18, 92+k*54+s*13) for k in range(14) for s in (-1, 1)], 15))

# ---- la cabeza del lobo
def _curva(p, t): a, b, c, d = p; u = 1-t; return tuple(u**3*a[i]+3*u*u*t*b[i]+3*u*t*t*c[i]+t**3*d[i] for i in (0, 1))
MELENA = [(122, 58), (92, 80), (102, 92), (74, 110), (92, 118), (70, 144), (94, 146), (84, 172), (108, 168), (112, 190), (132, 182)]
ABRE = {'w': 17, 'mueca': 23, 'o': 25, 'lame': 17, 'abierta': 33, 'enorme': 44, 'aulla': 32}
ABIERTAS = ('aulla', 'o', 'abierta', 'enorme')
def quijada(t='w'):
    """La de abajo, que es la que se mueve. Los dientes de arriba asoman por debajo de la careta."""
    g = ABRE[t]; arriba = ((119, 116), (134, 146), (158, 153), (180, 153)); abajo = ((119, 116), (128, 146+g*.9), (152, 153+g), (180, 153+g)); q = lambda p: f'{p[0]:.1f} {p[1]:.1f}'
    r = lambda p: (360-p[0], p[1]); labio = lambda l, ida=True: f'C{q(l[1])} {q(l[2])} {q(l[3])} C{q(r(l[2]))} {q(r(l[1]))} {q(r(l[0]))}'
    vuelve = f'C{q(r(abajo[1]))} {q(r(abajo[2]))} {q(abajo[3])} C{q(abajo[2])} {q(abajo[1])} {q(abajo[0])}'
    barba = f'M110 112 C108 {150+g*.5:.0f} 132 {176+g*.8:.0f} 160 {178+g} L168 {188+g} L180 {180+g} L192 {188+g} L200 {178+g} C228 {176+g*.8:.0f} 252 {150+g*.5:.0f} 250 112'; barba = P(barba, LOBO)+P(barba, s=K, w=7)
    dientes = ''; fuera = ''
    for s in (0, 1):
        m = (lambda x: 360-x) if s else (lambda x: x)
        def diente(p, largo, a, arr): x, y = p; return f'M{m(x-a):.1f} {y-(2 if arr else -2):.1f} L{m(x+(1.5 if arr else 0)):.1f} {y+(largo if arr else -largo):.1f} L{m(x+a):.1f} {y-(0 if arr else -4):.1f} Z '
        dientes += ''.join(diente(_curva(abajo, k), min(9, g*.55), 5, 0) for k in (.34, .5, .84, .97))+diente(_curva(abajo, .67), min(17, g*.7), 6, 0)
        dientes += ''.join(diente(_curva(arriba, k), min(10, g*.6), 5.5, 1) for k in (.2, .33, .82, .95)); fuera += diente(_curva(arriba, .6), 25 if g > 15 else 23, 7.5, 1)
    lengua = C(180, 151+g*.74, 27, g*.24, LENGUA) if t in ABIERTAS else ''
    hueco = f'M{q(arriba[0])} {labio(arriba)} {vuelve} Z'
    pts = [_curva(arriba, k) for k in (.12, .24, .36, .48, .6, .72, .84, 1)]; pts = [(x, y+(g*.5+(4 if i % 2 else -4))*min(1, .3+i*.25)) for i, (x, y) in enumerate(pts)]; sierra = 'M'+' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts+[(360-x, y) for x, y in pts[-2::-1]])
    if t == 'aulla': return G('', barba, C(180, 176, 23, 26, BOCA, K, 7), C(180, 191, 14, 8, LENGUA), P('M162 160 L168 178 L175 156 Z M198 160 L192 178 L185 156 Z', MARFIL, K, 4))
    lame = capas('M176 166 C196 184 226 176 236 150', [(K, 25), (LENGUA, 15)])+P('M186 169 C200 176 216 170 226 156', s='#A83650', w=4) if t == 'lame' else ''
    return G('', barba, P(f'M152 {173+g} C164 {177+g} 196 {177+g} 208 {173+g}', s=LOBO3, w=6), P(hueco, BOCA if t in ABIERTAS else MARFIL), lengua, P(dientes, MARFIL, K, 2.5) if t in ABIERTAS else P(sierra, s=K, w=4), P(hueco, s=K, w=6), P(fuera, MARFIL, K, 4.5), lame)
def melena(crece=0):
    l = [(round(x-(crece*12 if i % 2 else 0)), y) for i, (x, y) in enumerate(MELENA)]; d = 'M'+' L'.join(f'{x} {y}' for x, y in l+[(360-x, y) for x, y in l[::-1]])+' Z'
    return P(d, LOBO2, K, 7)+P('M88 122 L102 124 M88 148 L104 146 M272 122 L258 124 M272 148 L256 146', s=LOBO, w=6)
def ojos(t, mira=(0, 0)):
    m, n = mira; r = P('M126 94 C126 68 170 70 173 94 C171 119 128 119 126 94 Z M234 94 C234 68 190 70 187 94 C189 119 232 119 234 94 Z', HUECO, HUECO, 9)
    for s in (-1, 1):
        x, y = 180+s*30, 95; q = lambda a, b: f'{x+s*a:.1f} {y+b:.1f}'
        if t == 'vacio': r += P(f'M{q(-9, 6)} C{q(-3, 8)} {q(6, 6)} {q(11, 2)}', s='#2C2433', w=4)
        elif t == 'feliz': r += P(f'M{q(-15, 6)} C{q(-4, 8)} {q(10, 1)} {q(17, -8)}', s=OJO, w=8)
        else:
            d, p = {'calma': (f'M{q(-20, 4)} L{q(21, -14)} C{q(23, 8)} {q(3, 21)} {q(-20, 4)} Z', 5), 'brasa': (f'M{q(-21, 3)} C{q(-13, -11)} {q(8, -22)} {q(21, -17)} C{q(24, 8)} {q(2, 23)} {q(-21, 3)} Z', 3.8)}[t]
            r += G('', P(d, OJO, OJO2 if t == 'brasa' else None, 4), C(x+s*2+m, y+n+1, p, p+1.5, HUECO))
    return G('', r)
def lobo(ojo='calma', boca='w', mira=(0, 0), crece=0):
    """Entero, también lo que tapa la careta: orejas, frente y hocico."""
    orejas = P('M120 84 L133 36 L164 58 Z M240 84 L227 36 L196 58 Z', LOBO2, K, 7); frente = P('M114 118 C108 76 138 52 180 52 C222 52 252 76 246 118 C236 150 124 150 114 118 Z', LOBO, K, 7)
    hocico = P('M170 84 C172 100 160 116 152 132 C152 146 166 152 180 152 C194 152 208 146 208 132 C200 116 188 100 190 84 Z', LOBO3)+P('M160 124 C164 114 196 114 200 124 C198 138 188 143 180 143 C172 143 162 138 160 124 Z', HUECO, K, 4)+P('M168 123 C172 119 180 119 184 121', s=LOBO3, w=4)
    return G('', G('', melena(crece)), orejas, frente, quijada(boca), hocico, P('M150 68 L166 80 M210 68 L194 80', s=LOBO2, w=7), ojos(ojo, mira))

# ---- la careta
CARETA = 'M114 74 C114 96 126 112 138 126 C148 140 160 148 180 148 C200 148 212 140 222 126 C234 112 246 96 246 74 C226 50 134 50 114 74 Z'
AGUJEROS = ' M126 95 C125 70 169 72 172 95 C170 117 129 117 126 95 Z M234 95 C235 70 191 72 188 95 C190 117 231 117 234 95 Z'
COPETE = [(120, 62, 17), (132, 46, 19), (154, 35, 21), (180, 31, 22), (206, 35, 21), (228, 46, 19), (240, 62, 17), (150, 56, 19), (180, 54, 22), (210, 56, 19)]
def oreja(v=0):
    return G(f'rotate({v} 122 84)', P('M126 72 C98 56 58 62 28 92 C48 116 96 118 126 96 Z', CUERO, K, 7), P('M108 84 C88 76 66 80 50 92 C68 102 92 100 108 92 Z', ROSA))
def chapa(v=0): return G(f'rotate({v} 122 84)', P('M52 92 h20 v24 h-20 Z', ORO, K, 6), P('M58 104 h8', s=K, w=4))      # la del ganado
def careta(viva=False, fondo=False, oreja_=0):
    """No cambia nunca de cara. ``viva``: con sus propios ojos de oveja, cuando finge; ``fondo``: con los agujeros a oscuras, si no hay nadie dentro."""
    suyos = ''.join(C(x, 95, 21, 20, '#FFFFFF', K, 5)+C(x+1, 97, 14, 14, K)+C(x+6, 91, 5.5, 5.5, '#FFFFFF') for x in (150, 210)) if viva else ''
    return G('', oreja(oreja_), chapa(oreja_), espejo(oreja(oreja_)), P(AGUJEROS, HUECO) if fondo else '', P(CARETA+AGUJEROS, CUERO, K, 7, ' fill-rule="evenodd"'), P('M140 120 C146 130 152 136 160 139 M220 120 C214 130 208 136 200 139', s=CUERO2, w=5),
        P('M166 117 C170 111 190 111 194 117 L183 128 H177 Z', ROSA, K, 4), P('M180 128 V133 M163 133 C168 139 176 138 180 133 C184 138 192 139 197 133', s=K, w=4), lana(COPETE, [(138, 50), (162, 40), (184, 52), (206, 38), (226, 54)]), suyos)

# ---- las otras ovejas
def ovejita(x, y, s=1):
    """De perfil, mirando a la derecha y tan tranquila; las pezuñas en (x, y)."""
    return G(f'translate({x} {y}) scale({s})', P('M-16 -18 V-2 M-5 -16 V-2 M8 -16 V-2 M17 -18 V-2', s=K, w=13)+P('M-16 -18 V-3 M-5 -16 V-3 M8 -16 V-3 M17 -18 V-3', s=CUERO2, w=5), lana([(-20, -32, 12), (-8, -42, 13), (8, -42, 13), (18, -32, 12), (6, -24, 13), (-10, -24, 13), (-32, -36, 6)], [(-12, -30), (4, -34)], 11), P('M18 -52 C10 -50 8 -42 12 -38 C18 -40 22 -46 22 -50 Z', CUERO2, K, 5), C(30, -48, 13, 12, CUERO, K, 6), lana([(20, -60, 7), (29, -62, 8)], w=10), C(33, -50, 3, 3.5, K), P('M34 -41 C37 -40 39 -41 41 -43', s=K, w=3.5), cencerro(20, -24, .42))
def cordera(x, y, s):
    """De frente, asomada a la barra: la misma cara del disfraz, pero con alguien dentro."""
    return G(f'translate({x} {y}) scale({s}) translate(-180 -207)', lana([(120, 200, 24), (150, 186, 24), (180, 180, 24), (210, 186, 24), (240, 200, 24)], [(130, 196), (230, 196)]), G('translate(0 22)', careta(viva=True)), cencerro(180, 186, 1.1))

class LoboOveja(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, OJO, LUNA
    inclina = 3
    movido = {'caricia': dict(tolera=(2, 3, 5))}      # más exigente, o la boca no cierra justo como en reposo
    def reposo(self): return self.busto()

    # ---- medio cuerpo tras la barra
    def cuerpo(self): return G('', lana([(92, 206, 20), (108, 188, 20), (130, 174, 20), (156, 168, 20), (204, 168, 20), (230, 174, 20), (252, 188, 20), (268, 206, 20), (130, 204, 26), (180, 190, 30), (230, 204, 26)], [(112, 192), (134, 204), (226, 204), (250, 192), (244, 212)]))
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), crece=0, tapa=(0, 0, 0, 1), finge=False, oreja=0):
        """``tapa``: (x, y, giro, alto) de la careta; con ``alto`` menor de 1 está levantada como una visera. ``finge``: solo se ve la oveja."""
        x, y, g, h = tapa; c = careta(finge, h < 1, oreja); m = f'translate({x} {y}) rotate({g} 180 90)'+(f' translate(0 30) scale(1 {h}) translate(0 -30)' if h != 1 else '')
        papada = lana([(136, 138, 18), (150, 156, 18), (180, 164, 20), (210, 156, 18), (224, 138, 18)], [(150, 158), (182, 168), (212, 156)]) if finge else ''
        return G('', papada if finge else lobo(ojo, boca, mira, crece), G(m if tapa != (0, 0, 0, 1) else '', c))
    def apoyada(self, lado, alza=0, garras=True):
        """La mano, por delante de la manga, y encima el puño de lana: las garras siempre a la vista."""
        d = lana([(104, 200, 20), (92, 188, 19), (78, 178, 18), (66, 170, 16)], [(94, 192)])+(G('translate(50 177)', posada()) if garras else lana([(34, 184, 15), (50, 186, 16), (66, 184, 15), (40, 200, 15), (60, 200, 15)], [(40, 190), (62, 192)]))+lana([(26, 163, 10), (41, 156, 13), (58, 157, 13), (74, 165, 11)], [(50, 157)])
        d = G('', d); return G(f'translate(0 {-alza})' if alza else '', espejo(d) if lado > 0 else d)
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, **p):
        """``izq``/``der``: None = apoyada, 'lana' = con las garras escondidas, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l, garras=v is None) if v in (None, 'lana') else brazo(l, *v) if v else ''
        return G(f'translate({x*.4:g} {max(0, y*.6):g})' if x or y else '', self.cuerpo())+G(f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else '', self.cabeza(**p))+b(-1, izq)+b(1, der)
    def cuadro_(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # cierra los ojos y solo queda una oveja muerta; cuando los abre, se relame
        q = self.cuadro_
        return {1: q(top=0), 2: q(ojo='vacio', y=3), 3: q(ojo='vacio', y=6, giro=7, oreja=-10), 4: q(ojo='brasa', giro=7, y=4, oreja=-6), 5: q(ojo='brasa', boca='lame', giro=-3, oreja=5), 6: q(ojo='feliz', boca='mueca', giro=-2), 7: q(y=2)}
    def hablando(self):                 # habla el lobo y la oveja ni se entera; en el énfasis, la careta se abre como una visera
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return self.dichos(q(), q(boca='o'), q(boca='abierta', giro=2), q(boca='mueca', giro=-1), q(boca='abierta', giro=-2), q(ojo='brasa', boca='enorme', tapa=(0, -24, -7, .5), y=-2))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 4)), q(ojo='brasa', boca='abierta', mira=(0, 4)), alza(brazo, ((66, 170), (50, 177), 0, 'posada'), ((60, 164), (50, 112), -4, 'garra'), self.apoyada, entera=True))
    def teclear(self):                  # de respaldo
        q = lambda l, **p: self.svg(self.busto(**{'izq' if l > 0 else 'der': ((60, 164), (50, 112), -4, 'garra')}, giro=l*2, **p), top=0, bajo=BAJO)
        return [q(-1, mira=(-4, 4)), q(1, ojo='brasa', boca='abierta', mira=(4, 4))]
    def saludar(self):                  # llega una oveja de lo más tierna; se le apagan los ojos, salen las garras de la pezuña y te pide que te calles
        hola = lambda g, m='pezuna': ((60, 160), (50, 104), g, m); chis = ((78, 196), (176, 194), 4, 'indice'); q = self.cuadro_
        return [self.svg(G('translate(0 120)', self.cabeza(finge=True))), q(finge=True, y=-6, izq=hola(-12), der='lana', oreja=8), q(finge=True, izq=hola(12), der='lana', giro=4, oreja=-8), q(finge=True, izq=hola(-12), der='lana', giro=-4, oreja=8),
            q(ojo='vacio', izq=hola(-6), der='lana', y=5), q(ojo='brasa', boca='mueca', izq=hola(-6, 'garra'), y=2), q(ojo='brasa', boca='w', izq=chis, giro=3), q(ojo='feliz', boca='mueca', izq=chis, giro=-3, oreja=5)]
    def despedir(self):                 # una cordera confiada se le arrima; suena el cencerro, y luego ya no. Se quita el disfraz: no le hace falta
        q = self.cuadro_; din = lambda x, y: P(f'M{x-34} {y-8} q-8 12 0 24 M{x+34} {y-8} q8 12 0 24', s=ORO, w=7)
        detras = brazo(1, (30, 158), (62, 104), 0, 'nada'); zarpa_ = espejo(G('translate(72 98) rotate(178)', garra()))
        vacia = lambda d, y=0: G(f'translate(0 {y})', lana([(64, 204, 18), (92, 192, 20), (124, 186, 22), (236, 186, 22), (266, 192, 20), (294, 204, 18), (180, 196, 30)], [(88, 194), (268, 194), (292, 204)]), G('translate(-4 62) rotate(-5 180 130)', careta(fondo=True, oreja_=-16)))
        return [q(ojo='feliz', izq=((60, 160), (50, 104), -8, 'garra')), self.svg(self.busto(x=-16, ojo='calma', mira=(7, 5), der=()), cordera(280, 212, .5)), self.svg(self.busto(x=-16, ojo='brasa', boca='lame', mira=(7, 5), giro=3, der=()), detras, cordera(278, 214, .5), zarpa_),
            self.svg(self.busto(ojo='vacio', giro=3, y=4, der=()), lana([(212, 200, 26), (240, 184, 28), (272, 180, 28), (300, 198, 24), (256, 206, 30)], [(238, 186), (272, 180), (256, 206), (296, 200)]), cencerro(300, 112, 1.05, 22), din(298, 118)),
            q(mecha(214, 180, 1.1, 20), mecha(312, 60, 1), mecha(290, 18, .7, 30), ojo='feliz', boca='lame', giro=-3), q(cencerro(304, 120, 1.1, 8), ojo='calma', boca='mueca', mira=(6, 2), der=((56, 150), (56, 96), 180, 'garra')),
            self.svg(vacia('')+cencerro(300, 184, 1.15, 76)+mecha(40, 200, .9))]
    def lunas(self):
        """Las fases le dan la vuelta por detrás: con la nueva está muerta la oveja, y con la llena manda el lobo."""
        def pone(k): a = lambda f: math.tau*(k/8-f); return Pieza(luna(0, 0, 24, k/8), eje=(0, 0), x=lambda f: 180-148*math.sin(a(f)), y=lambda f: 118-136*math.cos(a(f)), sx=lambda f: 1+.15*max(0, math.cos(a(f)))**6, sy=lambda f: 1+.15*max(0, math.cos(a(f)))**6)
        llena = (.36, .66); nueva = ((0, .1), (.9, 1.01)); medio = ((.1, .36), (.66, .9)); ve = lambda *r: dict(ve=entre(*r), corta=True); crece = lambda f: 1+.13*max(0, -math.cos(math.tau*f))**3
        cara = [Pieza(melena(1), eje=(180, 120), sx=crece, sy=crece), Pieza(quijada('abierta'), **ve(llena)), Pieza(quijada('w'), **ve(*nueva, *medio)), Pieza(ojos('vacio'), **ve(*nueva)), Pieza(ojos('calma', (0, -7)), **ve(*medio)), Pieza(ojos('brasa'), **ve(llena)), Pieza(careta())]
        return [pone(k) for k in range(8)]+[Pieza(self.cuerpo()), grupo(*cara, eje=(180, 200), y=lambda f: 8-4*max(0, -math.cos(math.tau*f)), giro=lambda f: 2*onda(f)), Pieza(self.apoyada(-1)), Pieza(self.apoyada(1))]
    def pensar(self): return [self.svg(foto(self.lunas(), i/8)) for i in range(8)]
    def caricia(self):                  # la mano se hunde en la lana, y en la lana se abren más ojos: no es un lobo, es la manada
        q = self.cuadro_; flequillo = lana([(146, 56, 17), (168, 54, 18), (192, 54, 18), (214, 56, 17)], [])+G('', P(bolas(COPETE[7:]+[(132, 56, 15), (228, 56, 15)]), LANA))
        otros = lambda m, n=3: ''.join(ojillos(x, y, s, m, g) for x, y, s, g in ((180, 60, 1, 0), (112, 196, .78, -8), (248, 196, .78, 8))[:n])
        def caso(hy, hx=180, ojos_='', f=True, **p): h = mano(hx, hy, '#FFD0A6', '#5B7FA6', K); return self.cuadro_(h, flequillo if f else '', ojos_, **p)
        return [caso(-26, f=False, ojo='calma', mira=(0, -8)), caso(22, ojo='vacio', y=3), caso(30, ojos_=otros((0, -3)), ojo='vacio', y=6), caso(30, 184, otros((0, -3)), ojo='brasa', boca='mueca', mira=(0, -7), y=6),
            caso(-44, 196, otros((0, -4)), f=False, ojo='brasa', boca='abierta', mira=(0, -7)), q(otros((0, 1)), ojo='brasa', boca='lame')]

    # ---- de cuerpo entero, como en el grabado: a cuatro patas detrás de una que no se ha dado cuenta
    def acecho(self):
        def pata(x, y, fase, lejos=False):
            c = LOBO2 if lejos else LOBO; h = 207-y
            d = G('', capas(f'M{x} {y} L{x-5} {y+h*.5:.0f} L{x} {207-12}', [(K, 27), (c, 16)]), P(f'M{x-10} 205 C{x-12} 190 {x+2} 186 {x+12} 190 C{x+20} 193 {x+23} 200 {x+20} 205 Z', c, K, 6), P(f'M{x+5} 198 L{x+10} 209 L{x+14} 198 Z M{x+15} 196 L{x+25} 208 L{x+23} 194 Z', MARFIL, K, 3.5), lana([(x-9, y-2, 16), (x+9, y-2, 16), (x-7, y+12, 10), (x+6, y+13, 9), (x-3, y+21, 6)], [(x, y+4)], c=LANA2 if lejos else LANA, c2='#A99A8C' if lejos else LANA2))
            paso = lambda f: 15*math.cos(math.tau*(f+fase)); alto = lambda f: 1-.16*max(0, math.sin(math.tau*(f+fase)))      # apoyada va hacia atrás; en el aire se encoge y vuelve delante
            return Pieza(d, eje=(x, y), giro=paso, sy=lambda f: alto(f+.5))
        cola = Pieza(G('', P('M34 104 C10 104 -4 128 2 158 C4 172 10 182 18 190 C22 180 28 176 32 162 C40 144 42 126 46 114 Z', LOBO2, K, 7), P('M14 128 C10 144 14 158 18 168 M26 124 C22 138 24 148 25 156', s=LOBO, w=5)), eje=(38, 106), giro=lambda f: 7*onda(f, 1, .1))
        lomo = Pieza(lana([(48, 104, 24), (66, 84, 24), (92, 72, 25), (120, 70, 25), (148, 78, 25), (170, 96, 24), (60, 124, 24), (90, 128, 24), (122, 128, 24), (152, 124, 24), (104, 100, 36), (34, 110, 13)], [(62, 92), (88, 82), (116, 78), (142, 88), (78, 112), (106, 106), (134, 112), (60, 126), (96, 132), (124, 132)]), y=lambda f: 2.5*onda(f, 2))
        cabeza = lambda b, o, **v: Pieza(G('translate(196 124) rotate(5) scale(.5) translate(-180 -110)', lobo(o, b, (9, 2)), careta()), **v)
        cara = grupo(cabeza('mueca', 'brasa', ve=entre((0, .5)), corta=True), cabeza('abierta', 'brasa', ve=entre((.5, 1.01)), corta=True), eje=(196, 124), y=lambda f: 3*onda(f, 2, .2), giro=lambda f: 2*onda(f, 1))
        brinco = lambda f: -11*abs(math.sin(math.tau*f))
        presa = grupo(Pieza(ovejita(0, 0, 1.12)), eje=(0, 0), x=322, y=lambda f: 207+brinco(f), giro=lambda f: 5*onda(f, 2, .25))
        return [grupo(cola, pata(78, 140, .25, True), pata(162, 140, .75, True), lomo, pata(56, 140, .75), pata(140, 140, .25), cara, presa, eje=(0, 207), x=8, sx=.92, sy=.92)]
    def caminar(self): return [self.svg(foto(self.acecho(), i/8)) for i in range(8)]
    def transformar(self):              # la cremallera se abre, y dentro de la lana no hay oveja
        bola = lana([(180+84*math.cos(a), 124+70*math.sin(a), 24) for a in (k*math.tau/16 for k in range(16))]+[(180, 124, 74)], [(118, 100), (110, 140), (130, 176), (246, 96), (252, 138), (232, 174), (140, 70), (216, 66)])
        dientes = ' '.join(f'M{180+s*(w+3)} {y} h{s*9}' for y, w in ((70, 14), (88, 27), (106, 35), (124, 38), (142, 35), (160, 26), (178, 12)) for s in (-1, 1))
        raja = P('M180 50 C232 92 232 158 180 198 C128 158 128 92 180 50 Z', HUECO, ORO2, 9)+P(dientes, s=ORO, w=7)+G('translate(180 200)', P('M-9 -8 H9 V8 H-9 Z M-5 8 H5 V22 H-5 Z', ORO, K, 5))
        return [self.cuadro_(ojo='vacio', y=16, oreja=-14), self.svg(bola, raja, G('translate(180 118) scale(1.15)', ojillos(0, 0, 1))), self.svg(aplasta(1.08, .84, dentro(self.caminar()[0])))]
    def bailar(self):                   # las mandíbulas son castañuelas y la careta le salta; en el cuarto golpe se la levanta y le aúlla a la luna
        q = self.cuadro_; alto = lambda g=-4, y=100: ((58, 158), (48, y), g, 'garra'); bajo = ((62, 176), (62, 138), 14, 'garra')
        return [q(x=9, giro=7, y=-4, ojo='brasa', boca='abierta', tapa=(2, -15, 6, 1), der=alto(), izq=bajo, oreja=12), q(y=10, ojo='calma', boca='w', izq=bajo, der=bajo, oreja=-10),
            q(x=-9, giro=-7, y=-4, ojo='brasa', boca='abierta', tapa=(-2, -15, -6, 1), izq=alto(), der=bajo, oreja=12), q(y=10, ojo='calma', boca='w', izq=bajo, der=bajo, oreja=-10),
            q(x=9, giro=7, y=-4, ojo='brasa', boca='abierta', tapa=(2, -15, 6, 1), der=alto(), izq=alto(), oreja=12), q(y=14, ojo='vacio', boca='w', izq=bajo, der=bajo, oreja=-14),
            q(atras=luna(180, 52, 98), x=-4, y=-2, giro=-3, ojo='feliz', boca='aulla', tapa=(0, -24, -5, .5), izq=alto(-10, 96), der=alto(-10, 96)), q(y=12, ojo='brasa', boca='mueca', izq=bajo, der=bajo, tapa=(3, 0, 8, 1), oreja=-6)]
    def fluido(self): return super().fluido() | {'pensar': (self.lunas(), 5600, 64, 350), 'caminar': (self.acecho(), 960, 48, 0, 0)}

if __name__ == '__main__': LoboOveja.principal()
