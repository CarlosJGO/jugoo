"""Dibuja a Goku: python3 libreto/goku.py shell/assets/cat/keyboard/goku [estado…]

Sin original en SVG: se dibuja todo a partir de una ilustración (el bastón a la espalda, la cuerda cruzada, el traje naranja).
Idea: vive para superarse y para comer, y las dos cosas las disfruta como un niño. ``caricia`` lo pasa a Super Saiyan fase 1
(``otra``, ``otra_patas``) y otra caricia lo devuelve (``volver``). No camina: se teletransporta, y de camino no se ve nada.
"""
import math
import gatolib
from gatolib import alza, capas_patas, curva, entre, estrella, foto, grupo, mano, onda, silueta, suave, tramo, Pieza, BAJO, C, G, Gato, P, capas, espejo
from julius import K, PIEL, SOMBRA, LENGUA, abierta, puno

RUBOR = '#F0907A'
NARANJA, NARANJA2, AZUL, AZUL2, VERDE, VERDE2 = '#F5851F', '#BF541B', '#20425F', '#142B42', '#23685B', '#143F3A'
PELO, PELO2, FILO = '#1D1B20', '#57504A', '#8E8272'                     # el filo gris de su pelo, como en la ilustración
RUBIO, RUBIO2, RUBIO3, VERDEMAR = '#FFE056', '#F0A92C', '#FFF7B8', '#22AFA0'
PALO, PALO2, CUERDA, CUERDA2 = '#F03A62', '#A81F42', '#D6B04A', '#8A6A22'
KI, KI2, KI3 = '#4FC3FF', '#BDEBFF', '#FFFFFF'
NUBE, NUBE2, NUBE3 = '#FFD45C', '#EFA238', '#7A4712'

# ---- cosas
def baston(): return G('', capas('M36 62 L92 156', [(K, 32), (PALO2, 21)]), P('M33 65 L88 157', s=PALO, w=13), C(36, 62, 10, 9, '#FF7E9A', PALO2, 3))
def nube():
    """La nube Kinton, con el centro en 0,0 y mirando a la derecha: unos 200 de ancho."""
    b = [(-46, 4, 34, 24), (-8, -8, 38, 29), (36, -2, 36, 26), (66, 10, 24, 18), (4, 14, 58, 20)]; cola = 'M-60 12 C-84 6 -104 16 -128 6 C-110 26 -84 30 -56 26 Z'
    return G('', P(cola, NUBE3, NUBE3, 12), *[C(x, y, a+6, c+6, NUBE3) for x, y, a, c in b], P(cola, NUBE2), *[C(x, y, a, c, NUBE2) for x, y, a, c in b], *[C(x-1, y-4, a-5, c-6, NUBE) for x, y, a, c in b], P('M-34 -10 C-26 -20 -10 -20 -4 -10 M24 -10 C32 -18 46 -16 50 -6', s='#FFF0B0', w=5))
def bola(x, y, r):                      # la de cuatro estrellas, la de su abuelo
    def est(a, b, s): return 'M'+' L'.join(f'{a+(s if i % 2 == 0 else s*.42)*math.sin(math.pi*i/5):.1f} {b-(s if i % 2 == 0 else s*.42)*math.cos(math.pi*i/5):.1f}' for i in range(10))+' Z'
    return G(f'translate({x} {y}) scale({r/50})', C(0, 0, 50, 50, '#FF9F1C', K, 8), C(4, 6, 38, 37, '#FFB93A'), P(' '.join(est(a, b, 12.5) for a, b in ((0, -20), (-19, 3), (19, 3), (0, 25))), '#D8232A'), P('M-34 -14 C-30 -28 -20 -36 -8 -39', s='#FFF1C4', w=8))
def cuenco(lleno=True): return G('', P('M-22 0 C-22 -30 22 -30 22 0 Z', '#FFFFFF', K, 6)+P('M-8 -14 h1 M6 -16 h1 M0 -8 h1 M12 -8 h1', s='#C9C2B4', w=4) if lleno else '', P('M-29 -2 H29 C27 20 16 27 9 28 H-9 C-16 27 -27 20 -29 -2 Z', '#3E7CC4', K, 6), P('M-20 8 Q0 15 20 8', s='#FFFFFF', w=4))
def tortuga():                          # la de Roshi, con los pies en 0,0
    return G('', C(-34, -5, 13, 8, '#6DBB5A', K, 6), C(30, -5, 13, 8, '#6DBB5A', K, 6), P('M38 -14 C44 -34 74 -38 76 -20 C76 -6 56 -2 38 -6 Z', '#6DBB5A', K, 6), C(63, -23, 4, 5, K), P('M60 -11 Q66 -10 71 -14', s=K, w=4),
        P('M-50 -8 C-48 -62 40 -64 46 -8 Z', '#A8672F', K, 7), P('M-22 -12 L-30 -30 L-14 -44 L10 -44 L24 -30 L18 -12 M-30 -30 L-42 -28 M24 -30 L38 -28 M-14 -44 L-16 -50 M10 -44 L12 -50', s='#6B3C18', w=5))
def gota(x, y, s=1, giro=0): return G(f'translate({x} {y}) rotate({giro}) scale({s})', P('M0 -13 C8 -2 9 3 6 8 C3 12 -3 12 -6 8 C-9 3 -8 -2 0 -13 Z', '#9FE0FF', K, 4))
def esfera_ki(r, c=KI):  return G('', C(0, 0, r, r, c), C(0, 0, r*.82, r*.82, KI2), C(-r*.1, -r*.1, r*.55, r*.55, KI3))
def puas(n, r1, r2, giro=0): return 'M'+' L'.join(f'{(r2 if i % 2 == 0 else r1)*math.sin(math.pi*i/n+giro):.1f} {-(r2 if i % 2 == 0 else r1)*math.cos(math.pi*i/n+giro):.1f}' for i in range(2*n))+' Z'
def aura(k, s=1):
    """Las llamas del Super Saiyan, de una de sus tres formas ``k``: lenguas que suben alrededor de él."""
    n = 11; ang = lambda i: math.radians(-116+232*(i+k*.33)/n); borde_ = lambda a, r: (180+(r+14)*math.sin(a), 122-r*math.cos(a))
    d = 'M6 262 L%.0f %.0f' % borde_(ang(-.4), 132)
    for i in range(n):
        (vx, vy), (tx, ty), (wx, wy) = borde_(ang(i-.4), 132), borde_(ang(i+.25), 150), borde_(ang(i+.6), 132); lado = math.sin(ang(i)); ty = max(-51, ty-(16+(i*5+k*7) % 4*9)*(1+.5*abs(lado)))
        fuera, dentro_ = lambda a, b: f'{a+lado*20:.0f} {b-8:.0f} {tx+lado*9:.0f} {ty+34:.0f}'.split(), lambda a, b: f'{a+6*(1 if lado > 0 else -1):.0f} {b-8:.0f} {tx-4*(1 if lado > 0 else -1):.0f} {ty+26:.0f}'.split()
        sube, baja = (dentro_(vx, vy), fuera(wx, wy)) if lado > 0 else (fuera(vx, vy), dentro_(wx, wy)); d += f' C{" ".join(sube)} {tx:.0f} {ty:.0f} C{" ".join(baja[2:]+baja[:2])} {wx:.0f} {wy:.0f}'
    d += ' L354 262 Z'
    return G('', P(d, '#FFC93A', '#FFB01F', 6), G('translate(180 200) scale(.9 .93) translate(-180 -200)', P(d, '#FFEE8C')))

# ---- la cabeza
OREJA = 'C-11 -16 -22 -12 -20 4 C-18 16 -8 22 2 18 Z'
def cara():
    return G('', *[espejo(o) if l else o for l, o in enumerate([P('M128 106 '+'C116 90 106 96 109 112 C111 126 120 132 130 128 Z', PIEL, K, 6)+P('M116 108 C120 108 122 114 121 120', s=SOMBRA, w=4)]*2)],
        P('M126 84 C124 112 128 130 142 146 C154 159 168 166 180 166 C192 166 206 159 218 146 C232 130 236 112 234 84 C230 52 130 52 126 84 Z', PIEL, K, 6), P('M182 128 L178 137 L185 138', s=SOMBRA, w=4), P('M217 141 C208 152 198 158 188 160', s=SOMBRA, w=5))
def ojo(s, t, mira=(0, 0), ssj=False):
    x, y = 180+s*28, 116; m, n = mira; q = lambda a, b: f'{x+s*a:.1f} {y+b:.1f}'; tinta = RUBIO2 if ssj else K
    alta = {'grande': (-20, -26, -23), 'feliz': (-16, -24, -17), 'pena': (-22, -23, -13)}.get(t, (-12, -23, -24))
    ceja = f'M{q(-13, alta[0])} Q{q(4, alta[1])} {q(20, alta[2])}'; ceja = capas(ceja, [(K, 10), (RUBIO2, 5)]) if ssj else P(ceja, s=K, w=7)
    if t == 'feliz': d = P(f'M{q(-14, 5)} Q{q(1, -14)} {q(16, 5)}', s=K, w=7)
    elif t == 'cerrado': d = P(f'M{q(-14, 1)} Q{q(1, 10)} {q(17, -2)}', s=K, w=7)
    elif t == 'grande': d = C(x, y, 15, 16, '#FFFFFF', K, 6)+C(x+m, y+n, 5.5, 7, K)+C(x+m+2, y+n-3, 2, 2, '#FFFFFF')
    else:
        f = 3*(t == 'grito'); X = x-s*3+m; Y = y+3+n*.5; iris = C(X, Y, 7.5, 9.5, VERDEMAR)+C(X, Y, 3.5, 5, K) if ssj else C(X, Y, 6.5, 9.5, K)
        d = P(f'M{q(-15, -3+f)} L{q(17, -12)} Q{q(21, 2)} {q(14, 14)} L{q(-9, 14)} Q{q(-15, 8)} {q(-15, -3)} Z', '#FFFFFF')+iris+C(X+2.5, Y-4, 2.5, 2.5, '#FFFFFF')+P(f'M{q(-17, -3+f)} L{q(19, -13)}', s=K, w=7)+P(f'M{q(-6, 15)} L{q(12, 15)}', s=K, w=3)
    return G('', d, ceja)
def boca(t):
    return {'w': lambda: P('M162 145 Q180 155 199 143', s=K, w=6), 'fina': lambda: P('M167 149 L194 148', s=K, w=6), 'o': lambda: C(181, 149, 7, 8, '#7A1E2A', K, 5), 'lado': lambda: P('M166 149 Q184 153 199 141', s=K, w=6),
        'abierta': lambda: P('M156 138 Q180 144 205 137 C204 162 160 164 156 138 Z', '#7A1E2A', K, 6)+P('M160 141 Q180 147 201 140 L199 146 Q180 151 162 147 Z', '#FFFFFF')+P('M168 155 Q181 148 193 154 Q181 161 168 155 Z', LENGUA),
        'grito': lambda: P('M158 139 Q180 133 203 138 C207 152 200 162 180 162 C160 162 154 152 158 139 Z', '#7A1E2A', K, 6)+P('M162 141 Q180 137 199 140 L198 146 H163 Z M166 158 Q180 161 194 158 L191 154 H169 Z', '#FFFFFF'),
        'llena': lambda: C(145, 141, 19, 15, PIEL, K, 5)+C(215, 141, 19, 15, PIEL, K, 5)+C(147, 139, 17, 14, PIEL)+C(213, 139, 17, 14, PIEL)+P('M172 149 Q180 144 188 149', s=K, w=6)+P('M201 151 h1', s='#FFFFFF', w=7)}[t]()
def pelo():                             # lo de detrás de la cara
    d = 'M122 122 Q102 130 82 126 Q102 118 107 106 C82 96 66 66 58 20 C70 42 90 54 111 55 C98 40 96 22 101 5 C112 20 130 28 150 29 C149 18 154 10 163 4 C178 14 202 40 224 44 C246 40 266 28 280 10 C270 30 258 46 254 61 C276 56 294 46 307 28 C304 62 286 90 257 101 Q274 107 292 103 Q274 116 251 114 Q258 124 274 130 Q254 131 238 122 Z'
    return G('', P(d, PELO, FILO, 6), P('M72 48 C80 70 92 84 106 92 M112 26 C118 38 128 44 140 46 M166 18 C178 30 190 42 204 50 M292 46 C286 66 272 82 254 90 M266 30 C254 44 246 52 240 60', s=PELO2, w=6))
PUNTAS = 'M240 112 C238 102 234 94 228 88 C228 96 225 102 219 108 C219 94 214 82 206 74 C206 88 200 100 190 110 C192 94 188 80 178 70 C172 86 160 98 146 104 C150 96 151 90 150 84 C142 92 136 98 132 108 C131 100 129 96 128 92 C124 98 121 104 120 112'
PUNTAS_SSJ = 'M239 110 C237 98 232 88 224 82 C222 90 218 96 211 102 C212 90 208 78 199 70 C196 82 188 94 176 104 C180 90 176 78 168 70 C162 82 152 92 141 97 C144 88 143 84 141 80 C133 86 126 96 121 110'
def flequillo():
    d = PUNTAS+' C110 78 130 44 180 42 C230 44 250 78 240 112 Z'
    return G('', P(d, PELO), P(PUNTAS, s=FILO, w=5), P('M180 58 C184 66 190 72 194 84 M160 62 C158 72 156 78 152 84', s=PELO2, w=5))
def pelo_ssj():
    d = 'M122 122 Q100 122 80 106 Q98 106 106 98 C82 88 66 68 58 38 C74 54 88 58 100 56 C86 36 82 10 88 -14 C98 6 112 18 128 20 C126 0 136 -24 160 -42 C160 -22 168 -6 182 2 C192 -12 206 -26 226 -34 C220 -16 222 0 230 14 C246 8 262 -4 272 -18 C276 10 270 38 256 58 C274 58 290 50 302 36 C298 68 280 90 254 98 Q264 106 282 104 Q262 122 238 122 Z'
    return G('', P(d, RUBIO, K, 6), P('M72 58 C82 74 94 82 106 86 M94 12 C100 30 110 40 122 44 M154 -20 C152 0 158 16 168 26 M214 -14 C208 0 208 16 212 28 M264 8 C260 28 250 42 238 50 M290 54 C282 70 268 80 252 84', s=RUBIO2, w=7), P('M140 8 C140 20 146 30 154 38 M194 12 C190 20 190 28 192 38', s=RUBIO3, w=6))
def flequillo_ssj():
    d = PUNTAS_SSJ+' C112 78 132 46 180 44 C228 46 248 78 239 110 Z'
    return G('', P(d, RUBIO), P(PUNTAS_SSJ, s=K, w=5), P('M174 58 C180 66 184 74 184 84 M206 60 C212 68 216 76 216 84 M154 60 C152 70 150 76 148 82', s=RUBIO2, w=5))
def sonroja(): return G('', C(140, 136, 11, 6, RUBOR), C(220, 136, 11, 6, RUBOR))
def cabeza(o='calma', b='w', mira=(0, 0), rubor=False, ssj=False):
    return G('', pelo_ssj() if ssj else pelo(), cara(), sonroja() if rubor else '', G('', boca(b)), G('', ojo(-1, o, mira, ssj)+ojo(1, o, mira, ssj)), flequillo_ssj() if ssj else flequillo())

# ---- el cuerpo y los brazos
def cuerpo():
    manga = P('M124 168 C70 170 32 190 20 250 H124 Z', AZUL, K, 6)+P('M48 200 C40 214 36 230 34 246', s=AZUL2, w=6); chaleco = 'M138 162 C104 164 72 172 58 190 C62 210 66 230 66 250 H294 C294 230 298 210 302 190 C288 172 256 164 222 162 Z'
    return G('', manga, espejo(manga), P(chaleco, NARANJA, K, 6), P('M78 194 C84 212 86 230 86 248 M262 212 C266 224 268 236 268 248 M108 206 C112 222 114 236 114 248', s=NARANJA2, w=7), P('M136 162 C146 192 164 210 180 214 C196 210 214 192 224 162 Z', AZUL, K, 6), P('M160 196 Q180 208 202 194', s=AZUL2, w=6),
        P('M148 154 C152 176 168 188 180 188 C192 188 208 176 212 154 Z', PIEL, K, 5), P('M160 172 L176 180 M200 172 L186 180', s=SOMBRA, w=4),
        capas('M108 166 C128 194 176 212 268 216', [(K, 13), (CUERDA, 7)]), P('M122 180 l4 -5 M140 193 l3 -6 M160 203 l2 -6 M184 209 l1 -6 M208 213 l1 -6 M232 215 l0 -6', s=CUERDA2, w=3),
        C(244, 191, 17, 17, AZUL2, K, 5), P('M237 183 H250 M244 179 V200 M236 189 H252 M237 195 H251 M244 200 Q246 204 253 201', s='#FFFFFF', w=3))
def apoyado(lado):
    r = P('M30 250 C28 214 30 178 64 176 C98 176 102 214 100 250 Z', PIEL, K, 6)+P('M36 190 C38 176 92 176 94 190 L92 181 C88 164 42 164 38 181 Z', VERDE, K, 6)+P('M33 214 C32 196 42 188 64 188 C88 188 98 196 97 214', PIEL, K, 6)+P('M50 193 V206 M65 192 V206 M80 193 V206', s=SOMBRA, w=4)
    return espejo(r) if lado > 0 else r
def dedos():                            # los dos dedos en la frente: así se teletransporta
    d = 'M-5 -22 L-6 -52 M6 -22 L6 -52'; return P(d, s=K, w=18)+P('M-17 4 C-23 -16 -16 -28 0 -28 C16 -28 22 -16 18 4 Z', PIEL, K, 6)+P(d, s=PIEL, w=9)+P('M12 -22 V-10', s=SOMBRA, w=4)
def garra(): return G('', *[P(d, s=K, w=16)+P(d, s=PIEL, w=7) for d in ('M-14 -10 L-26 -26', )], P('M-17 4 C-23 -18 -15 -30 0 -30 C16 -30 22 -18 18 4 Z', PIEL, K, 6))
MANOS = {'puno': puno, 'abierta': abierta, 'dedos': dedos, 'garra': garra}
def punera(x, y, g): return G(f'translate({x:.1f} {y:.1f}) rotate({g:.1f})', P('M-20 -9 H20 L21 13 H-21 Z', VERDE, K, 6), P('M-13 6 H13', s=VERDE2, w=4))
def brazo(lado, codo, muneca, giro=0, m='puno', hombro=(92, 214), brillo=False):
    """Coordenadas del lado izquierdo; el derecho es su espejo."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; g = math.degrees(math.atan2(f-d, e-c))+90; n = math.hypot(e-c, f-d) or 1; u, v = (e-c)/n, (f-d)/n
    r = capas(f'M{a} {b} L{c} {d} L{e} {f}', [(K, 43), (PIEL, 32)])+P(f'M{c-v*8+u*8:.0f} {d+u*8+v*8:.0f} L{c-v*8+u*n*.55:.0f} {d+u*8+v*n*.55:.0f}', s=SOMBRA, w=5)+capas(f'M{a} {b} L{a+(c-a)*.45:.0f} {b+(d-b)*.45:.0f}', [(K, 52), (AZUL, 41)])
    if brillo: r += C(e, f-15, 36, 36, RUBIO, x_=' fill-opacity="0.75"')
    r += G(f'translate({e} {f}) rotate({giro}) scale(1.15)', MANOS[m]())+punera(e-u*11, f-v*11, g)
    return espejo(r) if lado > 0 else r
def zarpa(x, y):
    """Las dos manos del kamehameha (``zarpazo.py``), con las muñecas juntas y abiertas como una flor; la bola y el rayo los pone ``Beam.qml``."""
    def lado(l):
        d = [f'M{l*a} {b} Q{l*c} {e} {l*g} {h}' for a, b, c, e, g, h in ((22, -30, 42, -44, 45, -74), (24, -22, 54, -30, 58, -56), (22, -14, 52, -14, 60, -32), (14, -34, 26, -54, 25, -82))]
        return capas(f'M{l*17} 10 C{l*19} 120 {l*26} 200 {l*28} 860', [(K, 41), (PIEL, 31)])+P(f'M{l*27} 90 C{l*30} 140 {l*34} 200 {l*36} 300', s=SOMBRA, w=5)+capas(d, [(K, 21)])+P(f'M{l*2} 10 C{l*2} -20 {l*14} -40 {l*24} -36 C{l*38} -26 {l*38} 0 {l*32} 12 Z', PIEL, K, 6)+capas(d, [(PIEL, 11)])+P(f'M{l*10} 6 C{l*10} -12 {l*16} -26 {l*24} -30 C{l*34} -22 {l*32} -4 {l*27} 8 Z', PIEL)+P(f'M{l*13} -4 C{l*14} -12 {l*19} -18 {l*24} -20', s=SOMBRA, w=4)+G(f'translate({l*18} 28) rotate({-l*2})', P('M-19 -13 H19 L20 17 H-20 Z', VERDE, K, 6), P('M-12 8 H12', s=VERDE2, w=4))
    return G(f'translate({x} {y})', G('scale(.86 1)', lado(-1), lado(1)))

# ---- encima de la nube: de cuerpo entero, con los pies en 0,0
def jinete(o='calma', b='w', alza=True, espalda=False):
    pierna = P('M-20 -34 L-24 -4 H-4 L-1 -26 L4 -4 H24 L20 -34 Z', NARANJA, K, 6)+P('M-26 -10 H-3 V2 H-28 Z M3 -10 H26 L28 2 H3 Z', AZUL2, K, 5)
    tronco = P('M-24 -84 C-30 -66 -22 -50 -22 -34 H22 C22 -50 30 -66 24 -84 Z', NARANJA, K, 6)+P('M-12 -86 L0 -66 L12 -86 Z', AZUL)+P('M-23 -38 H23', s=K, w=14)+P('M-22 -38 H22', s=AZUL, w=8)
    b1 = capas('M-22 -78 L-44 -58 L-36 -38', [(K, 19), (PIEL, 11)])+C(-36, -36, 8, 8, PIEL, K, 5)
    b2 = capas('M22 -78 L56 -72 L74 -98', [(K, 19), (PIEL, 11)])+C(79, -106, 11, 11, PIEL, K, 5)+P('M64 -96 L76 -88', s=VERDE, w=9) if alza else espejo(b1, 0)
    return G('', pierna, tronco, b1, b2, G('translate(0 -84) scale(.5) translate(-180 -160)', silueta(cabeza(), PELO, 0)+pelo() if espalda else cabeza(o, b)))

class Goku(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, NARANJA, KI
    inclina = 5
    cambia = 'caricia'                  # la caricia es el paso a su otra forma
    transicion, prisa = 6, 5            # seis cuadros para desvanecerse, y cruza la barra cinco veces más deprisa que andando
    def reposo(self): return self.busto()
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, baja=0, ssj=False, atras='', **p):
        """``izq``/``der``: None = puño apoyado, () = sin brazo, o (codo, muñeca, giro, mano)."""
        b = lambda l, v: apoyado(l) if v is None else brazo(l, *v) if v else ''
        return atras+G(f'translate({x*.4:g} {max(0, y)*.6+baja:g})', baston(), cuerpo())+G(f'translate({x} {y+baja}) rotate({giro} 180 190)', cabeza(ssj=ssj, **p))+b(-1, izq)+b(1, der)
    def j(self, *encima, **p): return self.svg(self.busto(**p), *encima)

    # ---- por piezas
    def cara_(self, ojos, bocas, rubio=None, crece=None, rubor=None):
        """La cabeza suelta. ``ojos``: (cuál, dorado, mira, *ratos); ``rubio``: cuándo es Super Saiyan (función de 0 o 1); ``crece``: lo que se le levanta el pelo."""
        rubio = rubio or (lambda f: 0); negro = lambda f: 1-rubio(f); alto = dict(eje=(180, 110), sy=crece) if crece else {}
        siempre = {rubio(k/40) for k in range(41)}; dos = lambda n, r, **q: [Pieza(n, ve=negro, corta=True, **q) if 0 in siempre else None, Pieza(r, ve=rubio, corta=True, quieta=int(0 not in siempre), **q) if 1 in siempre else None]
        return [*dos(pelo(), pelo_ssj(), **alto), Pieza(cara()), Pieza(sonroja(), ve=rubor, quieta=0) if rubor else None, *[Pieza(G('', boca(t)), ve=entre(*r), corta=True, quieta=int(r[0][0] <= 0)) for t, *r in bocas],
            *[Pieza(G('', ojo(-1, t, m, s)+ojo(1, t, m, s)), ve=entre(*r), corta=True, quieta=int(r[0][0] <= 0)) for t, s, m, *r in ojos], *dos(flequillo(), flequillo_ssj())]
    def llamas_(self, fuerza, parpadeos=24, quieta=1):
        """El aura: tres formas que se turnan. ``fuerza``: de 0 (nada) a 1; en cada extremo, la primera."""
        cual = lambda f: int(f*parpadeos*3+1e-6) % 3
        return grupo(*[Pieza(aura(k), ve=lambda f, k=k: cual(f) == k, corta=True, quieta=int(k == 0)*quieta) for k in range(3)], eje=(180, 207), quieta=quieta, sy=lambda f: max(.01, fuerza(f)), sx=lambda f: .55+.45*min(1.1, fuerza(f)), ve=lambda f: min(1, fuerza(f)*2.5))
    def piedras(self, f0, f1, n=5):     # con su ki, las piedras del suelo flotan
        def una(k):
            x = (14, 344, 44, 318, 92)[k]; t = lambda f: max(0, min(1, (f-f0-k*.03)/(f1-f0-.15)))
            return Pieza(P('M-9 5 L-6 -7 L5 -9 L10 1 L3 9 Z', '#8A7F78', K, 5), eje=(0, 0), quieta=0, x=x, y=lambda f: 214-(120+k*14)*t(f), giro=lambda f: (-1)**k*200*t(f), ve=lambda f: min(1, t(f)*8, (1-t(f))*5))
        return [una(k) for k in range(n)]
    def alza_brazo(self, l, ruta, *v, **q):   # el puño baja y sube el brazo ``v``; ``ruta``: de 0 (apoyado) a 1
        return [Pieza(apoyado(l), y=lambda f: 90*min(1, ruta(f)*2)), Pieza(brazo(l, *v), quieta=0, eje=(180+l*88, 240), y=lambda f: 230*(1-suave(ruta(f)*2-1)), **q)]

    def hambre(self):                   # le rugen las tripas y devora cuencos de arroz: la torre crece hasta que se queda a gusto
        come = lambda f: .24 < f < .74; mastica = lambda f: onda(f, 34) if come(f) else 0; ruta = tramo((.13, 0), (.22, 1), (.76, 1), (.86, 0)); tiempos = (.36, .48, .60, .72)
        apila = [Pieza(cuenco(False), eje=(0, 0), quieta=0, x=lambda f, t=t: 234+(328-234)*suave((f-t)/.05), y=lambda f, t=t, k=k: 150+(182-20*k-150)*suave((f-t)/.05)-50*math.sin(math.pi*max(0, min(1, (f-t)/.05)))+130*suave((f-.84)/.08), giro=lambda f, t=t: 360*suave((f-t)/.05), ve=lambda f, t=t: t <= f < .93, corta=True) for k, t in enumerate(tiempos)]
        ruge = [Pieza(P(f'M{x} {y} q9 -10 18 0 t18 0 t18 0', s='#FFFFFF', w=7), eje=(x+27, y), quieta=0, x=lambda f: 5*onda(f, 40), ve=entre((.03, .13)), corta=True) for x, y in ((4, 150), (302, 150))]
        lleno = lambda f: come(f) and any(t-.12 <= f < t for t in tiempos)
        return [Pieza(baston()+cuerpo(), x=lambda f: 3*onda(f, 40) if .03 < f < .13 else 0), *ruge, grupo(*self.cara_([('calma', 0, (0, 0), (0, .03), (.93, 2)), ('pena', 0, (0, 6), (.03, .16)), ('grande', 0, (3, 4), (.16, .24)), ('cerrado', 0, (0, 0), (.24, .74)), ('feliz', 0, (0, 0), (.74, .93))], [('w', (0, .03), (.93, 2)), ('o', (.03, .16)), ('abierta', (.16, .24), (.83, .93)), ('llena', (.24, .83))], rubor=tramo((.74, 0), (.78, 1), (.9, 1), (.94, 0))), eje=(180, 190), y=lambda f: 4*max(0, mastica(f))+tramo((.03, 0), (.07, 7), (.13, 7), (.18, 0))(f), giro=tramo((.74, 0), (.8, -4), (.88, 3), (.94, 0))),
            *apila, *self.alza_brazo(1, ruta, (62, 216), (112, 184), 40, 'garra'), Pieza(cuenco(), eje=(234, 150), quieta=0, x=234, y=lambda f: 150+3*mastica(f)+170*(1-suave(ruta(f)*2-1)), ve=lambda f: lleno(f) or .13 < f <= .24, corta=True),
            Pieza(apoyado(-1), y=lambda f: 90*min(1, ruta(f)*2)), Pieza(P('M116 152 L196 146 M116 162 L196 150', s=K, w=9)+P('M116 152 L196 146 M116 162 L196 150', s='#E0A766', w=4)+brazo(-1, (48, 214), (112, 172), 62, 'puno'), quieta=0, eje=(48, 214), y=lambda f: 230*(1-suave(ruta(f)*2-1)), giro=lambda f: 7*mastica(f))], 5600, 224, 0
    def despierta(self):                # la caricia: le gusta, aprieta los puños, el pelo le parpadea en dorado… y fase 1
        B = .6; tiembla = lambda f: onda(f, 60)*tramo((.26, 0), (.34, 2), (B-.01, 6), (B, 0))(f); rubio = lambda f: 1 if .4 <= f < .43 or .48 <= f < .53 or f >= B-.02 else 0; mima = lambda f: onda(f, 9)*tramo((.06, 0), (.1, 1), (.22, 1), (.26, 0))(f)
        fuerza = tramo((.3, 0), (.4, .3), (.45, .2), (.52, .5), (B-.03, .35), (B+.05, 1.16), (.8, 1.05), (.94, 1), (1, 1)); boom = lambda f: max(0, min(1, (f-B+.02)/.13))
        crece = lambda f: 1+.16*math.exp(-max(0, f-B)*22)*math.cos(max(0, f-B)*70) if f >= B-.02 else 1+.05*max(0, onda(f, 14))*(f > .34)
        return [self.llamas_(fuerza, 24, 0), Pieza(P(puas(14, 96, 215), '#FFF9D6'), eje=(0, 0), quieta=0, x=180, y=100, sx=lambda f: .1+boom(f), sy=lambda f: .1+boom(f), giro=lambda f: 40*boom(f), ve=lambda f: 1 if 0 < boom(f) < .8 else 0, corta=True), *self.piedras(.32, .74),
            Pieza(baston()+cuerpo(), x=tiembla), grupo(*self.cara_([('calma', 0, (0, 0), (0, .05)), ('feliz', 0, (0, 0), (.05, .25)), ('cerrado', 0, (0, 0), (.25, .36)), ('grito', 0, (0, 0), (.36, .4), (.43, .48), (.53, B-.02)), ('grito', 1, (0, 0), (.4, .43), (.48, .53), (B-.02, .84)), ('ssj', 1, (0, 0), (.84, 2))], [('w', (0, .05)), ('abierta', (.05, .25)), ('fina', (.25, .36)), ('grito', (.36, .84)), ('lado', (.84, 2))], rubio, crece, tramo((.05, 0), (.08, 1), (.24, 1), (.28, 0))),
                eje=(180, 190), x=tiembla, giro=lambda f: 5*mima(f), y=lambda f: tramo((.04, 0), (.08, 6), (.24, 5), (.34, 12), (B-.02, 14), (B+.04, -8), (.72, 0), (1, 0))(f)), *[Pieza(apoyado(l), x=lambda f, l=l: tiembla(f)-l*tramo((.26, 0), (.34, 8), (.9, 8), (1, 0))(f)) for l in (-1, 1)],
            Pieza(mano(180, 8, '#FFD0A6', '#7C8CFF', K), eje=(180, 0), quieta=0, x=lambda f: 14*mima(f)+tiembla(f)*.7+260*suave((f-B)/.1), y=lambda f: curva((0, -340), (.05, 0), (.25, 6), (B-.02, -6), (B+.1, -400), (1, -400))(f), giro=lambda f: 75*suave((f-B)/.1), ve=lambda f: 1 if f < B+.12 else 0, corta=True)], 4200, 210, 0, 0, 1
    def poder(self):                    # el reposo del Super Saiyan: levanta el puño, lo aprieta y le gusta lo que siente
        ruta = tramo((.2, 0), (.34, 1), (.7, 1), (.86, 0)); aprieta = lambda f: math.exp(-max(0, f-.46)*30)*onda(f, 40) if f > .46 else 0
        return [self.llamas_(lambda f: 1+.05*onda(f, 6)**2*math.sin(math.pi*f)+tramo((.44, 0), (.48, .1), (.62, 0))(f), 20), *self.piedras(.02, .9), Pieza(baston()+cuerpo()), grupo(*self.cara_([('ssj', 1, (0, 0), (0, .3), (.76, 2)), ('ssj', 1, (-5, 5), (.3, .47), (.6, .76)), ('grito', 1, (-5, 5), (.47, .6))], [('lado', (0, .47), (.76, 2)), ('abierta', (.47, .76))], lambda f: 1, lambda f: 1+.03*onda(f, 6)*math.sin(math.pi*f)), eje=(180, 190), giro=tramo((.2, 0), (.34, -4), (.7, -4), (.86, 0)), x=aprieta),
            *self.alza_brazo(-1, ruta, (48, 214), (48, 134), -4, 'puno', (92, 214), True, x=lambda f: 4*aprieta(f)), Pieza(apoyado(1))], 5200, 208, 0
    def suelta(self):                   # de vuelta: el aura se apaga, el pelo cae y suelta el aire
        rubio = lambda f: 1 if f < .34 or .42 <= f < .5 else 0
        return [self.llamas_(tramo((0, 1), (.12, 1.1), (.55, 0)), 6), Pieza(baston()+cuerpo()), grupo(*self.cara_([('ssj', 1, (0, 0), (-1, .1)), ('cerrado', 1, (0, 0), (.1, .34), (.42, .5)), ('cerrado', 0, (0, 0), (.34, .42), (.5, .6)), ('feliz', 0, (0, 0), (.6, .88)), ('calma', 0, (0, 0), (.88, 2))], [('lado', (-1, .1)), ('fina', (.1, .4)), ('o', (.4, .62)), ('abierta', (.62, .88)), ('w', (.88, 2))], rubio, tramo((0, 1), (.2, 1.06), (.5, .84), (.68, 1.05), (.85, 1), (1, 1))), eje=(180, 190), y=tramo((0, 0), (.2, -6), (.5, 9), (.75, -2), (1, 0))), *[Pieza(apoyado(l)) for l in (-1, 1)],
            *[Pieza(C(0, 0, 13, 10, '#FFFFFF', '#C9D3DC', 4), eje=(0, 0), quieta=0, x=lambda f, d=d: 181+d*suave((f-.42)/.4), y=lambda f, d=d: 162+20*suave((f-.42)/.4)-abs(d)*.1, sx=lambda f: .3+suave((f-.42)/.4), sy=lambda f: .3+suave((f-.42)/.4), ve=tramo((.41, 0), (.46, 1), (.7, .8), (.84, 0))) for d in (-44, 0, 40)]], 960, 40, 0, 0, 1
    def genkidama(self):                # todos levantan la mano y le mandan su energía; la bola se va llenando
        N = 12; llega = lambda f, k: (f+k/N) % 1; pop = lambda f: math.exp(-((f*N) % 1)*4)
        R = lambda f: tramo((0, .3), (.86, 1), (.93, 1.04), (1, .3))(f)*(1+.07*pop(f)*min(1, f*12)*(f < .9)); sitios = [(-6, 214), (366, 206), (40, 224), (318, 224), (-10, 90), (370, 80), (20, 218), (344, 214), (-8, 10), (368, -6), (56, 222), (302, 222)]
        def mota(k):
            x, y = sitios[k]; t = lambda f: llega(f, k); e = lambda f: suave(min(1, t(f)/.42)); lado = -1 if x < 180 else 1
            return Pieza(esfera_ki(13), eje=(0, 0), quieta=0, x=lambda f: x+(180-x)*e(f)**1.3+lado*34*math.sin(math.pi*e(f)), y=lambda f: y+(8-y)*e(f), sx=lambda f: 1.1-.5*e(f), sy=lambda f: 1.1-.5*e(f), ve=lambda f: 1 if 0 < t(f) < .42 else 0, corta=True)
        gente = [(14, '#F2C49A', '#D8574A'), (52, '#7CC06A', '#6A4FA0'), (308, '#8A5A3A', '#F0C23A'), (346, '#F4A6C4', '#3E6E8E')]; manita = lambda p, m: G('', capas('M0 60 V-6', [(K, 24), (m, 14)]), G('translate(0 -10) scale(.62)', silueta(abierta(), K, 4), abierta().replace(PIEL, p).replace(SOMBRA, p)))
        A = (60, 128), (92, 38), 8, 'abierta', (92, 196); chico = lambda *h, **q: grupo(*h, eje=(180, 207), sx=.58, sy=.58, **q)
        bola_ = dict(eje=(0, 0), quieta=0, x=180, y=8, sx=R, sy=R)
        return [Pieza(P(puas(11, 58, 68), KI, x=' fill-opacity="0.45"'), giro=lambda f: 720/11*3*f, **(bola_ | dict(sx=lambda f: R(f)*.86, sy=lambda f: R(f)*.86))), Pieza(esfera_ki(56), **bola_),
            *[mota(k) for k in range(N)], *[Pieza(manita(p, m), eje=(x, 230), quieta=0, x=x, y=lambda f, k=k: 196-9*abs(onda(f, 3, k*.17)), giro=0) for k, (x, p, m) in enumerate(gente)],
            chico(Pieza(baston()+cuerpo()), grupo(*self.cara_([('calma', 0, (0, -7), (0, .44), (.47, .84), (.97, 2)), ('cerrado', 0, (0, 0), (.44, .47)), ('grande', 0, (0, -7), (.84, .97))], [('w', (0, .5), (.97, 2)), ('abierta', (.5, .97))]), eje=(180, 190), giro=lambda f: 3*onda(f, 2)), *[Pieza(brazo(l, *A), eje=(180+l*88, 196), giro=lambda f, l=l: 2.5*onda(f, 3, l*.2)-l*4*(R(f)-.65)) for l in (-1, 1)], y=lambda f: 1.5*pop(f))], 6000, 240, 350
    def flexiones(self):                # entrena: una a dos manos, dos a una, y la cuarta con palmada; con la tortuga de Roshi encima
        abajo = lambda f: .5-.5*math.cos(math.tau*4*f); salto_ = lambda f: max(0, math.sin(math.pi*(f-.66)/.18)) if .66 < f < .84 else 0; Y = lambda f: 40*abajo(f)-20*salto_(f)
        hombro = lambda l, f: (180+l*86, 142+Y(f)); fuera = lambda f, a, b: suave((f-a)/.05)*(1-suave((f-b)/.05)); L1, L2 = 48, 46
        def mano_(l, f):
            arriba = fuera(f, .12, .34) if l < 0 else fuera(f, .37, .59); clap = fuera(f, .675, .775); x, y = 180+l*122, 206; x += (180+l*150-x)*arriba; y += (92+Y(f)*.5-y)*arriba; return x+(180+l*13-x)*clap, y+(196+Y(f)*.3-y)*clap
        def codo(l, f):
            (a, b), (c, d) = hombro(l, f), mano_(l, f); n = max(1, math.hypot(c-a, d-b)); n2 = min(n, L1+L2-1); h = math.sqrt(max(0, L1**2-(n2/2+(L1**2-L2**2)/(2*n2))**2)); u, v = (c-a)/n, (d-b)/n; m = n2/2; return a+u*m+l*abs(v)*h+(l*h*.3 if abs(v) < .3 else 0), b+v*m-(l*u)*h*.4
        gr = lambda p, q: math.degrees(math.atan2(q[1]-p[1], q[0]-p[0]))-90
        largo = lambda p, q, L: math.hypot(q[0]-p[0], q[1]-p[1])/L
        def br(l):
            alto = lambda f: fuera(f, *((.12, .34) if l < 0 else (.37, .59)))
            sup = P('M0 0 V48', s=K, w=43)+P('M0 0 V48', s=PIEL, w=32)+capas('M0 0 V16', [(K, 50), (AZUL, 39)]); inf = P('M0 0 V46', s=K, w=41)+P('M0 -2 V46', s=PIEL, w=30); m = G('scale(1.1)', puno())
            return [Pieza(sup, eje=(0, 0), x=lambda f: hombro(l, f)[0], y=lambda f: hombro(l, f)[1], giro=lambda f: gr(hombro(l, f), codo(l, f)), sy=lambda f: largo(hombro(l, f), codo(l, f), 48)),
                Pieza(inf, eje=(0, 0), x=lambda f: codo(l, f)[0], y=lambda f: codo(l, f)[1], giro=lambda f: gr(codo(l, f), mano_(l, f)), sy=lambda f: largo(codo(l, f), mano_(l, f), 46)), *[Pieza(d, eje=(0, 0), quieta=0, x=lambda f: mano_(l, f)[0], y=lambda f: mano_(l, f)[1]-4, ve=lambda f, a=a: (alto(f) > .5) == a, corta=True) for d, a in ((punera(0, -6, 0)+G('translate(0 26)', m), False), (punera(0, 12, 0)+m, True))]]
        cab = grupo(*self.cara_([('calma', 0, (0, 0), (0, .06), (.2, .31), (.44, .56), (.94, 2)), ('cerrado', 0, (0, 0), (.06, .2), (.31, .44), (.56, .68), (.82, .94)), ('feliz', 0, (0, 0), (.68, .82))], [('abierta', (0, .06), (.2, .31), (.44, .56), (.68, .82), (.94, 2)), ('fina', (.06, .2), (.31, .44), (.56, .68), (.82, .94))]), eje=(180, 190), y=lambda f: 26+Y(f)*.92, giro=lambda f: 5*fuera(f, .16, .3)-5*fuera(f, .41, .55))
        sudor = [Pieza(gota(0, 0, 1.1, l*40), eje=(0, 0), quieta=0, x=lambda f, l=l: 180+l*(112+50*((f*4) % 1)), y=lambda f: 84-34*((f*4) % 1)+60*((f*4) % 1)**2, ve=lambda f: 0 < (f*4) % 1 < .6, corta=True) for l in (-1, 1)]
        return [Pieza(tortuga(), eje=(0, 0), x=lambda f: 176+5*onda(f, 2), y=lambda f: 38+Y(f-.02)*.95-20*salto_(f-.03)-5*(1-abajo(f)), giro=lambda f: 7*onda(f, 2)), Pieza(cuerpo(), y=lambda f: -26+Y(f)), *br(-1), *br(1), cab, *sudor], 2720, 128, 350, 4
    def kinton(self):                   # llega en la nube Kinton, salta y saluda; ella sigue su camino
        S = .42; vuela = curva((0, -120), (.2, 90), (.34, 178), (.44, 230), (.62, 640), (1, 900)); alto = curva((0, 20), (.2, 104), (.34, 120), (.44, 96), (.62, -50), (1, -120)); cae = lambda f: suave((f-.34)/.12); hola = lambda f: onda((f-.6)/.4, 3) if f > .6 else 0
        ruta = tramo((.48, 0), (.6, 1))
        return [grupo(Pieza(jinete('feliz', 'abierta')), eje=(0, 0), quieta=0, x=lambda f: vuela(min(f, .34)), y=lambda f: alto(min(f, .34))+2-110*math.sin(math.pi*min(1, max(0, (f-.34)/.1)))*.6, ve=lambda f: f < .39, corta=True, giro=lambda f: tramo((0, 12), (.3, -4))(f), sx=1.05, sy=1.05),
            Pieza(nube(), eje=(0, 0), quieta=0, x=vuela, y=alto, giro=tramo((0, 14), (.3, -4), (.6, -18)), sx=1.05, sy=1.05, ve=lambda f: f < .75, corta=True),
            grupo(Pieza(baston()+cuerpo()), grupo(*self.cara_([('grande', 0, (0, 4), (0, .5)), ('feliz', 0, (0, 0), (.5, .9)), ('calma', 0, (0, 0), (.9, 2))], [('o', (0, .5)), ('abierta', (.5, 2))]), eje=(180, 190), giro=lambda f: 3*hola(f)), Pieza(apoyado(-1)), *self.alza_brazo(1, ruta, (42, 208), (40, 112), 0, 'abierta', giro=lambda f: 7*hola(f), ve=lambda f: f > .47, corta=True), eje=(180, 207), quieta=0, y=lambda f: tramo((.38, -300), (.46, 0))(f) if f < .46 else 0, sy=lambda f: 1-.2*math.exp(-max(0, f-.46)*26)*math.cos(max(0, f-.46)*50) if f >= .46 else 1.08, sx=lambda f: 1+.1*math.exp(-max(0, f-.46)*26)*math.cos(max(0, f-.46)*50) if f >= .46 else .95, ve=lambda f: f > .385, corta=True)], 2800, 140, 0, 0, 1
    def invisible(self): return [Pieza(C(180, 190, 4, 4, KI), ve=0, quieta=0)], 480, 4, 0       # de camino no se ve nada: se está teletransportando
    def fluido(self): return {'idle': self.hambre(), 'caricia': self.despierta(), 'otra': self.poder(), 'volver': self.suelta(), 'pensar': self.genkidama(), 'bailar': self.flexiones(), 'saludar': self.kinton(), 'caminar': self.invisible()}
    def fotos(self, escena, momentos): return [self.svg(foto(escena[0], f)) for f in momentos]

    # ---- los cuadros
    def idle(self): return {1: self.svg(self.busto(), top=0)} | dict(enumerate(self.fotos(self.hambre(), (.08, .2, .3, .42, .54, .66, .8, .95)), 2))
    def caricia(self): return self.fotos(self.despierta(), (0, .1, .2, .3, .38, .41, .46, .5, .57, .62, .7, .8, .99))
    def otra(self): return self.fotos(self.poder(), (0, .1, .25, .4, .5, .6, .72, .9))
    def volver(self): return self.fotos(self.suelta(), (0, .2, .36, .5, .7, .95))
    def pensar(self): return self.fotos(self.genkidama(), [i/8 for i in range(8)])
    def bailar(self): return self.fotos(self.flexiones(), [i/8 for i in range(8)])
    def saludar(self): return self.fotos(self.kinton(), (.1, .22, .33, .42, .5, .64, .78, .94))
    def caminar(self): return [self.svg() for _ in range(4)]
    ALTA = (44, 178), (47, 114), -4, 'puno'
    def hablando(self):                 # contento con lo que sea, y más si es de pelear o de comer
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return self.dichos(q(), q(b='o', giro=-2), q(b='abierta', giro=2), q(b='lado'), q(b='grito', giro=-2), q(o='feliz', b='abierta', rubor=True, y=-8, giro=6))
    def patas(self):
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 5)), q(o='grito', b='grito'), alza(brazo, ((54, 206), (63, 200), 0, 'puno'), self.ALTA, apoyado, entera=True, hombro=(100, 202)))
    def otra_patas(self):               # de Super Saiyan también teclea a puñetazos, con el ki en los puños
        q = lambda **p: self.busto(izq=(), der=(), ssj=True, atras=aura(0), **p)
        return capas_patas(lambda *c: self.svg(*c, bajo=BAJO), q(o='ssj', b='lado'), q(o='grito', b='grito').replace(aura(0), aura(2)), alza(brazo, ((54, 206), (63, 200), 0, 'puno'), self.ALTA, apoyado, entera=True, hombro=(100, 202), brillo=True)), {}
    def teclear(self):
        baja = (54, 186), (62, 214), 180, 'puno'
        return [self.svg(self.busto(izq=baja if l < 0 else self.ALTA, der=baja if l > 0 else self.ALTA, giro=l*3, y=4, **p), top=0, bajo=BAJO) for l, p in ((-1, dict(mira=(-4, 5))), (1, dict(o='grito', b='grito')))]
    def transformar(self):              # dos dedos a la frente, se concentra y se deshace en líneas
        frente = lambda **p: self.busto(izq=((44, 214), (108, 152), 32, 'dedos'), o='cerrado', b='fina', **p); ondas = lambda r: C(140, 88, r, r, 'none', KI2, 6)
        def lineas(l): return P(' '.join(f'M{x} {y} H{x+w}' for x, y, w in l), s=KI2, w=9)+P(' '.join(f'M{x+8} {y} H{x+w-8}' for x, y, w in l), s=KI3, w=4)
        fantasma = lambda dx, o: f'<g opacity="{o}">'+G(f'translate({dx} 0)', silueta(frente(), KI2))+'</g>'
        tiras = [(70, 20, 210), (40, 52, 250), (96, 84, 200), (60, 114, 230), (110, 142, 160), (30, 170, 290), (64, 198, 240)]
        return [self.j(izq=((40, 214), (72, 176), 24, 'dedos')), self.svg(frente()), self.svg(frente(), ondas(17), ondas(32)),
            self.svg(fantasma(-26, .5), fantasma(26, .5), f'<g opacity="0.6">{frente()}</g>', lineas([(4, 60, 90), (250, 96, 110), (0, 150, 80), (270, 172, 90)])),
            self.svg(f'<g opacity="0.45">{G("translate(180 0) scale(.55 1) translate(-180 0)", silueta(frente(), KI2))}</g>', lineas(tiras)), self.svg(lineas([(130, 40, 100), (150, 92, 64), (110, 140, 140), (160, 184, 44)]), estrella(180, 104, 30, KI3, KI, 5))]
    def despedir(self):                 # sube a la nube y se va; queda la bola de cuatro estrellas de su abuelo
        hola = lambda g: ((42, 208), (40+g*.4, 112), g, 'abierta'); lejos = lambda x, y, s, **p: G(f'translate({x} {y}) scale({s})', G('translate(0 4)', jinete(**p)), nube()); estela = lambda d: P(d, s=NUBE, w=11, x=' stroke-opacity="0.6"')
        clavado = G('translate(0 0)', capas('M284 236 L262 40', [(K, 32), (PALO2, 21)]), P('M281 236 L259 42', s=PALO, w=13), C(262, 40, 10, 9, '#FF7E9A', PALO2, 3))
        return [self.j(o='feliz', b='abierta', der=hola(-12), giro=-3), self.j(o='feliz', b='abierta', der=hola(12), giro=3), self.svg(lejos(180, 178, 1.15, o='feliz', b='abierta')), self.svg(estela('M20 196 C80 200 150 170 216 104'), lejos(248, 84, .72, o='feliz', b='abierta'), G('translate(0 0)', bola(120, 60, 24))),
            self.svg(clavado, estela('M96 196 C190 180 270 90 318 -4'), lejos(326, -18, .3), bola(150, 150, 44)), self.svg(clavado, G('translate(330 -28) scale(.16)', nube()), bola(150, 160, 47)), self.svg(clavado, C(150, 160, 74, 74, RUBIO, x_=' fill-opacity="0.3"'), C(150, 160, 61, 61, RUBIO, x_=' fill-opacity="0.5"'), bola(150, 160, 47), estrella(196, 108, 20, '#FFFFFF', RUBIO2, 4))]

if __name__ == '__main__': Goku.principal()
