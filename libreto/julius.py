"""Dibuja a Julius y a Lucius: python3 libreto/julius.py shell/assets/cat/keyboard/julius [estado…]

Sin original en SVG: se dibuja todo a partir de dos ilustraciones. No son dos: son dos almas en un cuerpo, así que la
cara y la piel del cuello no cambian nunca; lo que cambia es lo de alrededor, y por mitades. Idea: el tiempo es suyo.
Detrás de Julius aparece un reloj que, al llegar Lucius, es el sol del atardecer, y cada palmada le mueve la aguja.
``idle`` es el cambio; ``otra``, ``otra_patas`` y ``otra_caricia``, Lucius; ``volver``, el regreso.
"""
import math
import gatolib
from gatolib import alza, capas_patas, curva, entre, estrella, foto, grupo, mano, onda, suave, tramo, Pieza, BAJO, C, G, Gato, P, capas, espejo

K, FILO = '#1A1014', '#D98F55'                                          # el filo de Lucius es la luz del atardecer
PIEL, SOMBRA, LENGUA, RUBOR = '#F8D0A6', '#D0906A', '#D9525E', '#F0907A'
PELO, PELO2, ROJO, ROJO2, BLANCO, GRIS = '#EDC362', '#FCE7A6', '#BC3142', '#7E1C2D', '#F7F2E8', '#C9BFB2'
ORO, ORO2, VERDE, MARINO, AZUL, IRIS, BOTA = '#EFC255', '#A6742A', '#3DA866', '#2C3360', '#2F74EA', '#6E64B8', '#A9793F'
NEGRO, NEGRO2, LANA, LANA2, MANTO, CREMA, CREMA2, IRIS2 = '#2B191C', '#5A3532', '#6A443A', '#472C2A', '#38211F', '#F4E6CE', '#C7AC88', '#E9A93A'
SOL, SOL2 = '#EF7B36', '#FFBE55'

# ---- cosas
def piel(puntos, paso=13, sale=7, picos=False, abierta=False):
    """El borde de algo peludo: la línea que pasa por ``puntos``, a mechones. Los mechones salen por la izquierda del recorrido."""
    q = []
    for (a, b), (c, d) in zip(puntos, puntos[1:]+([] if abierta else puntos[:1])):
        n = max(1, round(math.hypot(c-a, d-b)/paso)); q += [(a+(c-a)*i/n, b+(d-b)*i/n) for i in range(n)]
    q.append(puntos[-1] if abierta else q[0]); r = f'M{q[0][0]:.0f} {q[0][1]:.0f}'
    for (a, b), (c, d) in zip(q, q[1:]):
        n = math.hypot(c-a, d-b) or 1; x, y = (a+c)/2+(d-b)/n*sale*1.6, (b+d)/2-(c-a)/n*sale*1.6; r += f' L{x:.0f} {y:.0f} L{c:.0f} {d:.0f}' if picos else f' Q{x:.0f} {y:.0f} {c:.0f} {d:.0f}'
    return r+('' if abierta else ' Z')
def ovalo(x, y, rx, ry, giro=0, n=16):
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro)); l = [(rx*math.cos(math.tau*i/n), ry*math.sin(math.tau*i/n)) for i in range(n)]
    return [(x+a*c-b*s, y+a*s+b*c) for a, b in l]
def puno_piel(x, y, giro=0, c=BLANCO, borde=K, rx=25, ry=11): return P(piel(ovalo(x, y, rx, ry, giro), 12, 5), c, borde, 6)
def mitad(lado, d, fondo, borde, w=6, *encima):
    """Medio dibujo: ``d`` va de la línea del centro (x = 180) a la línea del centro, por la izquierda. Sin costura en medio."""
    y0, y1 = d.split()[1], d.split()[-1]; r = G('', P(d+f' L181.5 {y1} L181.5 {y0} Z', fondo), P(d, s=borde, w=w), *encima)
    return espejo(r) if lado > 0 else r
def aspa(x, y, r, c, w=6, n=3): return P(' '.join(f'M{x-r*math.sin(math.pi*i/n):.1f} {y-r*math.cos(math.pi*i/n):.1f} L{x+r*math.sin(math.pi*i/n):.1f} {y+r*math.cos(math.pi*i/n):.1f}' for i in range(n)), s=c, w=w)
def marca_sol(x, y): return G('', P(' '.join(f'M{x+7*math.cos(a):.1f} {y+7*math.sin(a):.1f} L{x+13*math.cos(a):.1f} {y+13*math.sin(a):.1f}' for a in (math.tau*i/8 for i in range(8))), s=K, w=4), C(x, y, 6, 6, 'none', K, 4))
RX, RY, RR = 180, 74, 104               # el reloj de detrás
def esfera(r=RR, fondo=None):
    marcas = ' '.join(f'M{RX+(r-7)*math.sin(a):.1f} {RY-(r-7)*math.cos(a):.1f} L{RX+(r-(20 if i % 3 else 27))*math.sin(a):.1f} {RY-(r-(20 if i % 3 else 27))*math.cos(a):.1f}' for i, a in enumerate(math.tau*i/12 for i in range(12)))
    return G('', C(RX, RY, r, r, fondo or 'none', K, 14), C(RX, RY, r, r, 'none', ORO, 7), P(marcas, s=K, w=11), P(marcas, s=ORO, w=5))
def disco(): return G('', C(RX, RY, RR-2, RR-2, SOL), C(RX, RY, RR-22, RR-22, SOL2))
def aguja(largo, w=7): return G('', capas(f'M{RX} {RY} V{RY-largo+16}', [(K, w+7), (ORO, w)]), P(f'M{RX} {RY-largo-6} C{RX+4} {RY-largo+4} {RX+13} {RY-largo+8} {RX+9} {RY-largo+18} C{RX+6} {RY-largo+24} {RX-6} {RY-largo+24} {RX-9} {RY-largo+18} C{RX-13} {RY-largo+8} {RX-4} {RY-largo+4} {RX} {RY-largo-6} Z', ORO, K, 5))
def reloj(minuto=0, hora=0, sol=False): return (disco() if sol else '')+esfera()+G(f'rotate({hora} {RX} {RY})', aguja(84, 9))+G(f'rotate({minuto} {RX} {RY})', aguja(98))
def atras(x, y, s=1): return G(f'translate({x} {y}) scale({s})', P('M0 -17 L-26 0 L0 17 Z M30 -17 L4 0 L30 17 Z', ORO, K, 6))     # rebobinar
def hoja(encendida=False):
    c = ORO if encendida else CREMA; return G('', P('M-18 -25 L15 -22 L19 24 L-15 26 Z', '#FFF3B8' if encendida else CREMA, K, 5), P('M-9 -12 L8 -10 M-9 -1 L10 0 M-7 10 L4 11', s=ORO2 if encendida else CREMA2, w=4))

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba
def abierta():
    d = 'M-11 -20 L-16 -43 M-3 -23 L-5 -50 M7 -23 L8 -49 M14 -19 L19 -40 M12 -8 L29 -21'
    return P(d, s=K, w=17)+P('M-13 4 C-20 -26 18 -30 16 4 Z', PIEL, K, 6)+P(d, s=PIEL, w=9)+P('M-10 2 C-15 -22 14 -26 13 2 Z', PIEL)+P('M-7 -9 C-2 -14 5 -13 9 -7', s=SOMBRA, w=3)
def puno(): return P('M-18 2 C-24 -22 -15 -32 0 -32 C16 -32 24 -22 19 2 Z', PIEL, K, 6)+P('M-7 -28 V-17 M3 -29 V-17 M12 -26 V-17', s=SOMBRA, w=4)
def vacia(): return ''
MANOS = {'abierta': abierta, 'puno': puno, 'vacia': vacia}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(98, 208)):
    """Coordenadas del lado izquierdo; el derecho es su espejo."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; g = math.degrees(math.atan2(f-d, e-c))+90
    r = capas(f'M{a} {b} L{c} {d} L{e} {f}', [(K, 45), (ROJO, 34)])+G(f'translate({e} {f}) rotate({giro}) scale(1.1)', MANOS[m]())+puno_piel(e-(e-c)*.06, f-(f-d)*.06, g)
    r = espejo(r) if lado > 0 else r; return f'<g class="brazo{lado}">{r}</g>' if gatolib.SUELTO else r
def apoyado(lado):
    r = P('M22 244 C20 200 36 170 68 168 C98 168 108 196 106 244 Z', ROJO, K, 6)+P('M34 196 C40 184 48 178 58 176', s=ROJO2, w=6)+P('M36 222 C32 200 44 192 63 192 C82 192 94 200 90 222 Z', PIEL, K, 6)+P('M50 219 V208 M63 221 V206 M76 219 V208', s=SOMBRA, w=4)+puno_piel(63, 187, 0, rx=31, ry=9)
    r = espejo(r) if lado > 0 else r; return f'<g class="brazo{lado}">{r}</g>' if gatolib.SUELTO else r
def antebrazo():
    """El de Lucius, de pie sobre su codo (0,0): la manga de lana, el puño peludo y la mano."""
    return G('', capas('M0 120 V-58', [(FILO, 48), (LANA, 38)]), P('M-9 14 V-46 M4 14 V-46', s=LANA2, w=5), G('translate(0 -72) scale(1.12)', abierta()), puno_piel(0, -64, 0, LANA2, FILO, 27, 13))
def zarpa(x, y):
    """La mano de Astaroth, el demonio del tiempo (``zarpazo.py``). Nunca se le ha visto: es una interpretación. Las garras son agujas de reloj."""
    CARNE, LUZ, HUESO = '#2A1836', '#B77BFF', '#4A2C62'
    dedos = [((-16, -34), (-31, -66), (-32, -92), -6), ((-6, -38), (-12, -78), (-11, -108), -2), ((6, -38), (12, -78), (11, -108), 2), ((16, -34), (31, -66), (32, -92), 6)]; pulgar = ((-14, -10), (-40, -22), (-47, -46), -10)
    linea = [f'M{a} {b} L{c} {d} L{e} {f}' for (a, b), (c, d), (e, f), _ in dedos+[pulgar]]; palma = 'M-9 -26 H9 M0 -26 V-4'
    nudos = [(c, d) for _, (c, d), _, _ in dedos+[pulgar]]; nudo = lambda r, c: ''.join(C(x, y, r, r*.85, c) for x, y in nudos)
    garra = lambda x, y, g, s: G(f'translate({x} {y}) rotate({g}) scale({s})', P('M-9 9 C-13 -8 -9 -30 1 -66 C9 -34 12 -8 9 9 C4 3 -4 3 -9 9 Z', ORO, LUZ, 5), P('M-1 -2 C-3 -18 -2 -34 0 -50', s='#FFF3B8', w=4))
    puas = ' '.join(f'M{l*18} {v+44} L{l*50} {v-22} L{l*18} {v+8} Z' for v in range(60, 860, 84) for l in (-1, 1))
    marcas = ' '.join(f'M{17*math.sin(a):.1f} {-18-17*math.cos(a):.1f} L{12*math.sin(a):.1f} {-18-12*math.cos(a):.1f}' for a in (math.tau*i/12 for i in range(12)))
    grieta = ' '.join(f'M{-6} {v} L6 {v+44} L-9 {v+88} L3 {v+130} M6 {v+44} L17 {v+68} M-9 {v+88} L-18 {v+112}' for v in range(34, 860, 170))
    return G(f'translate({x} {y})', P(puas, CARNE, LUZ, 6), P('M-19 0 C-15 80 -24 160 -24 300 V880 H24 V300 C24 160 15 80 19 0 Z', CARNE, LUZ, 7), P(grieta, s=ORO, w=4),
        nudo(14, LUZ), capas(linea, [(LUZ, 21)]), P(palma, s=LUZ, w=52), P(palma, s=CARNE, w=43), capas(linea, [(CARNE, 12)]), nudo(9, CARNE), nudo(4.5, HUESO), *[garra(e, f, g, 1) for _, _, (e, f), g in dedos], garra(*pulgar[2], pulgar[3], .72),
        C(0, -18, 20, 20, '#120818', ORO, 5), P(marcas, s=ORO, w=2.5), P('M0 -18 V-31 M0 -18 L8 -13', s='#FFF3B8', w=4))

# ---- la cabeza: la cara es la misma en los dos
def cara(): return G('', C(119, 110, 10, 14, PIEL, K, 6), C(241, 110, 10, 14, PIEL, K, 6), P('M121 84 C119 114 128 138 150 152 C164 161 196 161 210 152 C232 138 241 114 239 84 C238 50 122 50 121 84 Z', PIEL, K, 6), P('M182 116 L177 126 L184 128', s=SOMBRA, w=5))
def ojo(s, t, mira=(0, 0)):
    """Un ojo con su ceja. ``entorna`` y ``sereno`` son de Lucius."""
    x, y = 180+s*31, 106; m, n = mira; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'; suyo = t in ('entorna', 'sereno')
    ceja = P(f'M{q(-13, -17)} Q{q(4, -26)} {q(19, -13)}', s=NEGRO, w=6) if suyo else P(f'M{q(-14, -17)} Q{q(4, -24)} {q(19, -15)}' if t not in ('grande', 'estrella') else f'M{q(-14, -22)} Q{q(4, -31)} {q(19, -21)}', s='#9A6C28', w=6)
    if t == 'feliz': d = P(f'M{q(-15, 5)} Q{q(1, -15)} {q(17, 5)}', s=K, w=7)
    elif t in ('cerrado', 'sereno'): d = P(f'M{q(-15, -2)} Q{q(1, 11)} {q(17, -3)}', s=K, w=7)
    elif t == 'estrella': d = C(x, y, 17, 17, '#FFFFFF', K, 6)+estrella(x, y, 15, ORO, ORO2, 3)
    elif t == 'grande': d = C(x, y, 16, 17, '#FFFFFF', K, 6)+C(x+m, y+n, 7, 8, IRIS)+C(x+m, y+n, 3.5, 4, K)
    elif t == 'entorna': d = P(f'M{q(-15, 0)} Q{q(1, -9)} {q(17, 2)} Q{q(2, 15)} {q(-15, 0)} Z', '#FFFFFF')+C(x+m, y+2, 7, 5.5, IRIS2)+C(x+m, y+2, 3, 4, K)+P(f'M{q(-17, 1)} Q{q(1, -11)} {q(19, 3)}', s=K, w=7)
    else: d = C(x, y+1, 14, 12, '#FFFFFF')+C(x+m, y+1+n*.6, 8.5, 9.5, IRIS)+C(x+m, y+1+n*.6, 4, 5, K)+C(x+m+3, y-3+n*.6, 2.5, 2.5, '#FFFFFF')+P(f'M{q(-17, 0)} Q{q(0, -18)} {q(18, -2)}', PIEL, K, 7)
    return G('', d, ceja)
def boca(t):
    return {'w': lambda: P('M162 138 Q183 147 200 134', s=K, w=6), 'abierta': lambda: P('M160 133 Q180 138 201 131 C200 155 163 156 160 133 Z', '#7A1E2A', K, 6)+P('M169 148 Q181 142 192 147 Q181 155 169 148 Z', LENGUA), 'o': lambda: C(181, 140, 8, 9, '#7A1E2A', K, 5),
        'fina': lambda: P('M164 138 Q181 141 197 137', s=K, w=6), 'lucius': lambda: P('M160 134 Q180 143 201 133 Q194 148 180 148 Q167 147 160 134 Z', '#FFFFFF', K, 5)}[t]()
FLEQUILLO = 'M180 10 L170 17 L160 7 L151 19 L138 11 L135 26 L120 23 L122 39 L108 43 L116 56 L105 67 L115 78 L110 93 L121 106 L126 86 L133 66 L142 72 L150 55 L160 67 L169 52 L180 64'
FLEQUILLO2 = 'M180 3 L169 14 L157 -1 L149 14 L132 3 L131 20 L113 15 L117 33 L100 36 L111 51 L97 63 L110 75 L103 94 L119 109 L124 88 L132 64 L141 74 L149 51 L160 69 L168 48 L180 65'
def pelo(lado): return mitad(lado, FLEQUILLO, PELO, K, 6, P('M172 28 L166 42 M150 30 L144 46 M130 40 L128 56', s=PELO2, w=6))
def pelo2(lado): return mitad(lado, FLEQUILLO2, NEGRO, FILO, 5, P('M172 22 L165 40 M149 28 L141 46 M126 38 L123 58', s=NEGRO2, w=6))
def cabeza(o='calma', b='w', mira=(0, 0), rubor=False, marca=True):
    return G('', cara(), G('', C(134, 128, 11, 6, RUBOR), C(226, 128, 11, 6, RUBOR)) if rubor else '', G('', boca(b)), G('', ojo(-1, o, mira)+ojo(1, o, mira)), pelo(-1), pelo(1), aspa(208, 73, 10, AZUL) if marca else '')

# ---- medio cuerpo
CUELLO = [(180, 152), (146, 150), (108, 156), (82, 170), (80, 188), (106, 198), (140, 203), (180, 205)]
def cuerpo(lado):                       # Julius: la capa roja, la piel blanca y la cadena
    piel_ = piel(CUELLO[::-1], 14, 6, abierta=True)
    r = mitad(-1, 'M180 150 L112 158 C62 170 30 200 26 246 L180 246', ROJO, K, 6, P('M112 200 C100 214 94 230 92 246 M146 206 C140 220 138 234 138 246', s=ROJO2, w=7))+mitad(-1, piel_, BLANCO, K, 6, P('M104 176 L112 184 M124 188 L130 178 M150 192 L158 186', s=GRIS, w=5))
    return espejo(r) if lado > 0 else r
def joyas(*lados):                      # de cada lado, lo suyo: el escudo y la cruz
    lados = lados or (-1, 1); r = ''
    for l in lados:
        r += mitad(l, 'M180 162 C160 162 145 158 142 144 L180 144', MARINO, K, 6, P('M152 157 h1 M166 160 h1', s=ORO, w=6))+capas('M124 158 C132 176 156 181 181 181' if l < 0 else 'M236 158 C228 176 204 181 179 181', [(K, 9), (ORO, 5)])
        if l < 0: e = 'M128 170 L142 166 L156 171 C156 184 150 190 142 194 C134 190 128 184 128 170 Z'; r += P(e, ROJO, K, 9)+P(e, ROJO, ORO, 4)
        else: r += aspa(219, 180, 17, K, 19, 2)+aspa(219, 180, 16, ORO, 12, 2)+aspa(219, 180, 15, VERDE, 7, 2)+C(219, 180, 6, 6, VERDE, ORO, 4)+capas('M181 182 V194 M175 188 H187', [(K, 10), (ORO, 5)])
    return G('', r)
def cuerpo2(lado):                      # Lucius: el manto de pelo, el jersey y las cuentas cruzadas
    manto = piel([(16, 250), (28, 206), (62, 174), (120, 160), (180, 156)], 13, 5, True, True).split('M', 1)[1]
    r = mitad(-1, 'M180 156 L122 160 C62 170 30 200 12 250 L180 250', MANTO, FILO, 5)+P('M'+manto, s=FILO, w=5)+P('M181.5 140 L148 142 L142 168 C132 196 128 220 126 250 H181.5 Z', LANA)+P('M168 178 V250 M154 182 L150 250 M140 200 L137 250', s=LANA2, w=5)
    r += P('M148 142 L143 166 C154 172 168 174 181.5 174 V142 Z', LANA2)+P('M158 146 V168 M170 146 V171', s=LANA, w=4)
    r += P(piel([(150, 158), (122, 150), (82, 152), (48, 168), (34, 194), (52, 214), (94, 216), (128, 206), (146, 186)], 13, 7, True), CREMA, K, 5)+P('M66 178 L56 190 M88 170 L82 186 M110 176 L106 194 M76 200 L70 208 M128 176 L126 188', s=CREMA2, w=5)
    return espejo(r) if lado > 0 else r
def cuentas(): return G('', P('M138 184 L222 246 M222 184 L138 246', s=K, w=8, x=' stroke-dasharray="1 10"'), P('M146 178 Q180 190 214 178', s=K, w=6), C(180, 184, 8, 8, LANA, K, 5))

# ---- de cuerpo entero, para pasear: el cuello en 0,0
def persona(nino, x, suelo, s, pasos, fase=0):
    cab = .64 if nino else .52; largo = 100; paso = lambda f, d: onda(f, pasos, fase+d)
    bota = lambda l: Pieza(P(f'M{l*15-8} 80 H{l*15+9} V98 L{l*15+22} 106 V113 H{l*15-9} Z', BOTA, K, 6), eje=(l*15, 74), giro=lambda f: 24*paso(f, 0 if l < 0 else .5), y=lambda f: -5*max(0, paso(f, .25 if l < 0 else .75)))
    bajo = [(48, largo-8), (46, largo+4), (-46-24*nino, largo+4+2*nino), (-48-24*nino, largo-8+4*nino)]
    tunica = P(f'M-18 -4 C-34 22 -44 60 {-50-20*nino} {largo} H50 C44 60 34 22 18 -4 Z', ROJO, K, 8)+P('M-14 26 C-20 50 -26 72 -30 90 M8 26 C10 50 8 72 4 90', s=ROJO2, w=7)+P('M27 18 C36 42 41 70 43 94', s=K, w=20)+P('M27 18 C36 42 41 70 43 94', s=BLANCO, w=11)+P(piel(bajo, 13, 4), BLANCO, K, 6)
    cuello_ = P(piel(ovalo(0, 8, 37, 17), 12, 5), BLANCO, K, 6)+capas('M-24 4 C-14 20 14 20 24 4', [(K, 8), (ORO, 4)])
    manga = capas('M0 0 L-6 40', [(K, 32), (ROJO, 22)])+(C(-7, 60, 9, 10, PIEL, K, 6) if not nino else '')+puno_piel(-7, 46, 0, rx=16, ry=7)
    lejos, cerca = (-24, 26) if nino else (26, -24)     # el brazo que se mueve y el que va de la mano del otro
    return grupo(bota(-1), bota(1), Pieza(manga, eje=(0, 0), x=lejos, y=16, giro=lambda f: 34*paso(f, 0)), Pieza(tunica, eje=(0, 0), giro=lambda f: 3*paso(f, .2), sx=lambda f: 1+.05*onda(f, 2*pasos, fase)), Pieza(cuello_),
        Pieza(manga, eje=(0, 0), x=cerca, y=18, giro=lambda f: (-96 if nino else 56)+4*onda(f, 2)),
        Pieza(G(f'translate(0 {2 if nino else -2}) scale({cab}) translate(-180 -156)', cabeza('estrella' if nino else 'calma', 'abierta' if nino else 'w', (5, 0))), eje=(0, 0), giro=lambda f: (-8 if nino else 0)+3*paso(f, .1)),
        eje=(0, 0), x=x, sx=s, sy=s, y=lambda f: suelo-113*s-(7 if nino else 5)*abs(onda(f, pasos, fase)))

PALMADAS = (.09, .22, .35, .48)         # del aplauso; después se queda con las manos abiertas, como en su imagen
def junta(f, cuando, antes=.06, luego=.075):
    """De 0 (manos abiertas) a 1 (la palmada)."""
    return max([suave(1-(c-f)/antes)**2 if c-antes < f <= c else suave(1-(f-c)/luego) if c < f < c+luego else 0 for c in cuando])
def golpe(f, cuando, dura=.06):
    """Lo que ha pasado desde la última palmada, de 0 a 1; 1 si ya no se nota."""
    return min([(f-c)/dura for c in cuando if 0 <= f-c < dura], default=1)

class Julius(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, ORO, AZUL
    inclina = 3
    espera = 2
    def reposo(self): return self.busto()
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, s=1, baja=0, metido=False, **p):
        """``izq``/``der``: None = apoyado, () = sin brazo, o (codo, muñeca, giro, mano). ``s``: el tamaño de la cabeza (de niño, 0,6)."""
        b = lambda l, v: apoyado(l) if v is None else brazo(l, *v) if v else ''
        c = G(f'translate({x} {y+baja}) rotate({giro} 180 190)'+(f' translate(180 170) scale({s}) translate(-180 -156)' if s != 1 else ''), cabeza(**p))
        t = G(f'translate({x*.4:g} {max(0, y)})', cuerpo(-1), cuerpo(1), joyas())
        return (c+t if metido else t+c)+b(-1, izq)+b(1, der)
    def j(self, *encima, atras='', **p): return self.svg(atras, self.busto(**p), *encima)

    # ---- las dos formas, por piezas
    ALTO, ALTO2 = -24, -9               # lo que se estira al ser Lucius: la cabeza y el cuerpo
    def relevo_(self, va, relevo, izq, der, sol, estrella_, ojos, bocas, sube, baja_j, sube_l, agujas, luz, cabeceo):
        """Un cuerpo que pasa de uno a otro por mitades. ``izq``/``der``: cuándo cambia cada mitad (de, a); ``va``: 1 a Lucius, -1 de vuelta. El que llega se funde encima del que se va, que solo entonces desaparece."""
        def ve(l, quien):
            a, b = izq if l < 0 else der; llega = (quien == 2) == (va > 0)
            return dict(ve=tramo((a, 0), (b, 1)), quieta=1 if quien == 1 else 0) if llega else dict(ve=lambda f: 1 if f < b else 0, corta=True, quieta=1 if quien == 1 else 0)
        def dos(uno, otro, l): r = [Pieza(uno(l), **ve(l, 1)), Pieza(otro(l), **ve(l, 2))]; return r if va > 0 else r[::-1]
        a, b = izq; c, d = der; jo = Pieza(cuentas(), ve=tramo((d, 0), (d+.08, 1)) if va > 0 else tramo((0, 1), (.1, 0)), quieta=0)
        mira = [Pieza(G('', ojo(l, t)), ve=entre(*r), corta=True, quieta=int(t == 'calma')) for l, t, *r in ojos]
        labios = [Pieza(G('', boca(t)), ve=entre(*r), corta=True, quieta=int(t == 'w')) for t, *r in bocas]
        gira = lambda k: dict(eje=(RX, RY), quieta=0, giro=lambda f: k*agujas(f))
        return [grupo(Pieza(disco(), eje=(RX, RY), quieta=0, sx=sol, sy=sol, ve=lambda f: min(1, sol(f)*3)), Pieza(esfera()), Pieza(aguja(84, 9), **gira(.2)), Pieza(aguja(98), **gira(1)), eje=(RX, RY), quieta=0, ve=relevo, sx=lambda f: .7+.3*relevo(f), sy=lambda f: .7+.3*relevo(f)),
            grupo(*dos(lambda l: cuerpo(l)+joyas(l), cuerpo2, -1), *dos(lambda l: cuerpo(l)+joyas(l), cuerpo2, 1), jo, y=lambda f: self.ALTO2*sube(f)),
            grupo(Pieza(cara()), *labios, *mira, *dos(pelo, pelo2, -1), *dos(pelo, pelo2, 1),
                Pieza(aspa(0, 0, 10, AZUL), eje=(0, 0), y=73, x=lambda f: 208-56*estrella_(f), giro=lambda f: -240*estrella_(f), ve=lambda f: 1-suave((estrella_(f)-.72)/.28), sx=lambda f: 1+.5*math.sin(math.pi*estrella_(f)), sy=lambda f: 1+.5*math.sin(math.pi*estrella_(f))),
                Pieza(marca_sol(152, 73), eje=(152, 73), quieta=0, giro=lambda f: 180*estrella_(f), ve=lambda f: suave((estrella_(f)-.72)/.28)), eje=(180, 190), y=lambda f: self.ALTO*sube(f), giro=cabeceo),
            *[Pieza(apoyado(l), y=lambda f: 84*baja_j(f)) for l in (-1, 1)], *self.brazos2(lambda f: 0, sube_l),
            Pieza(P('M0 -138 C7 -50 7 60 0 150 C-7 60 -7 -50 0 -138 Z', '#FFF6CF', ORO, 5), eje=(0, 0), quieta=0, y=94, **luz)]
    def brazos2(self, cierra, sube=lambda f: 1):
        """Los de Lucius. ``cierra``: de 0, como en su imagen (una palma arriba y la otra al lado), a 1, la palmada."""
        baja = lambda f: 190*(1-sube(f))
        return [Pieza(antebrazo(), eje=(0, 0), quieta=0, x=lambda f: 52+40*cierra(f), y=lambda f: 238+baja(f), giro=lambda f: 34+22*cierra(f)), Pieza(espejo(antebrazo(), 0), eje=(0, 0), quieta=0, x=lambda f: 304-36*cierra(f), y=lambda f: 226+baja(f), giro=lambda f: -12-46*cierra(f))]
    def lucius(self, cierra, minuto, ojos, bocas, cabeceo, cuando, *encima):
        gira = lambda k: dict(eje=(RX, RY), quieta=0, giro=lambda f: k*minuto(f))
        return [grupo(Pieza(disco()), Pieza(esfera()), Pieza(aguja(84, 9), **gira(0)), Pieza(aguja(98), **gira(1))),
            grupo(Pieza(cuerpo2(-1)+cuerpo2(1)+cuentas(), eje=(180, 250), sy=lambda f: 1-.03*cierra(f)), y=self.ALTO2), self.onda_(cuando),
            grupo(Pieza(cara()), *[Pieza(G('', boca(t)), ve=entre(*r), corta=True) for t, *r in bocas], *[Pieza(G('', ojo(-1, t, (m, 0))+ojo(1, t, (m, 0))), ve=entre(*r), corta=True) for t, m, *r in ojos], Pieza(pelo2(-1)+pelo2(1)+marca_sol(152, 73)), eje=(180, 190), y=lambda f: self.ALTO+4*cierra(f), giro=cabeceo), *self.brazos2(cierra), *encima]
    def onda_(self, cuando):            # la palmada, vista: un anillo con sus horas
        g = lambda f: golpe(f, cuando); marcas = ' '.join(f'M{34*math.sin(a):.1f} {-34*math.cos(a):.1f} L{48*math.sin(a):.1f} {-48*math.cos(a):.1f}' for a in (math.tau*(i+.5)/8 for i in range(8)))
        return Pieza(P(marcas, s='#FFF3B8', w=8), eje=(0, 0), quieta=0, x=180, y=164, ve=lambda f: (1-g(f))**.6, sx=lambda f: .9+1.1*g(f), sy=lambda f: .9+1.1*g(f))

    def al_otro(self):                  # cierra los ojos, el reloj corre hacia atrás y se parte en dos: medio Julius, medio Lucius
        return self.relevo_(1, tramo((.03, 0), (.12, 1)), (.2, .34), (.6, .74), tramo((.42, 0), (.84, 1)), tramo((.26, 0), (.5, 1)),
            [(-1, 'calma', (0, .07)), (1, 'calma', (0, .07)), (-1, 'cerrado', (.07, .4)), (1, 'cerrado', (.07, .8)), (-1, 'entorna', (.4, 2)), (1, 'entorna', (.8, 2))], [('w', (0, .36)), ('fina', (.36, .84)), ('lucius', (.84, 2))],
            tramo((.62, 0), (.86, 1)), tramo((.44, 0), (.62, 1)), tramo((.76, 0), (.96, 1)), lambda f: -1800*suave((f-.08)/.8),
            dict(x=tramo((.14, 40), (.36, 180), (.58, 180), (.78, 322)), ve=tramo((.14, 0), (.2, .95), (.7, .95), (.78, 0)), sx=lambda f: 1+.35*onda(f, 9)), tramo((0, 0), (.12, 4), (.38, -5), (.56, 0), (.68, 5), (.9, 0), (1, 0))), 5200, 104, 0, 0, 1
    def de_vuelta(self):                # la misma línea, al revés y deprisa: primero vuelve el lado de la estrella
        return self.relevo_(-1, tramo((.55, 1), (.95, 0)), (.38, .62), (.08, .32), tramo((.1, 1), (.6, 0)), tramo((.12, 1), (.5, 0)),
            [(-1, 'entorna', (-1, .5)), (1, 'entorna', (-1, .2)), (1, 'grande', (.2, .86)), (-1, 'grande', (.5, .86)), (-1, 'calma', (.86, 2)), (1, 'calma', (.86, 2))], [('lucius', (-1, .24)), ('o', (.24, .84)), ('w', (.84, 2))],
            curva((0, 1), (.2, 1.12), (.62, 0), (.76, .22), (1, 0)), tramo((.5, 1), (.88, 0)), tramo((0, 1), (.36, 0)), lambda f: 1080*suave(f/.9),
            dict(x=tramo((0, 322), (.32, 180), (.66, 40)), ve=tramo((0, 0), (.08, .95), (.56, .95), (.66, 0))), tramo((0, 0), (.24, 6), (.52, -5), (.8, 0), (1, 0))), 900, 36, 0, 0, 1
    def aplauso(self):                  # cuatro palmadas sin prisa, un cuarto de vuelta de la aguja con cada una; luego, con las manos abiertas, mira a un lado y a otro
        cierra = lambda f: junta(f, PALMADAS); aguja_ = lambda f: 90*sum(suave((f-c)/.025) for c in PALMADAS)
        return self.lucius(cierra, aguja_, [('entorna', 0, (0, .07), (.55, .62), (.88, 2)), ('sereno', 0, (.07, .55), (.735, .76)), ('entorna', -6, (.62, .735)), ('entorna', 6, (.76, .88))], [('lucius', (0, 2))], lambda f: 3*onda(f), PALMADAS), 6000, 200, 0
    def intocable(self):                # la mano baja a acariciarlo y, con una palmada, vuelve por donde vino; dos veces
        c = (.26, .62); cierra = lambda f: junta(f, c, .07, .09); viene = tramo((0, 1), (.17, .1), (.25, 0), (.265, 0), (.35, 1), (.42, 1), (.55, .1), (.61, 0), (.625, 0), (.71, 1), (1, 1))
        return self.lucius(cierra, lambda f: -360*(suave((f-.26)/.1)+suave((f-.62)/.1)), [('entorna', 0, (0, .24), (.42, .6), (.92, 2)), ('sereno', 0, (.24, .42), (.6, .92))], [('lucius', (0, 2))], tramo((0, 0), (.2, -4), (.3, 3), (.5, -4), (.66, 3), (.9, 0), (1, 0)), c,
            Pieza(mano(262, 6, '#FFD0A6', '#3E6E8E', K, 28), eje=(262, 6), quieta=0, x=lambda f: 190*viene(f), y=lambda f: -330*viene(f)), Pieza(atras(322, 92), eje=(322, 92), quieta=0, ve=entre((.27, .3), (.33, .36), (.39, .42), (.63, .66), (.69, .72), (.75, .78)), corta=True)), 3200, 96, 0
    def grimorio(self):                 # su grimorio no tiene tapas: las hojas le dan vueltas y se enciende la que pasa por delante
        def pagina(k):
            v = lambda f: (f+k/6) % 1; sitio = dict(eje=(0, 0), quieta=0, x=lambda f: 180+132*math.sin(math.tau*v(f)), y=lambda f: 8+34*math.cos(math.tau*v(f))-8*math.sin(math.tau*v(f)), giro=lambda f: 14*onda(v(f), 2), sx=lambda f: (.35+.65*abs(math.cos(math.tau*v(f))))*(1+.2*math.cos(math.tau*v(f))), sy=lambda f: 1+.2*math.cos(math.tau*v(f)))
            d = lambda f: math.cos(math.tau*v(f)); return [Pieza(hoja(), **sitio, ve=lambda f: d(f) <= 0, corta=True), Pieza(hoja(), **sitio, ve=lambda f: 0 < d(f) <= .86, corta=True), Pieza(hoja(True), **sitio, ve=lambda f: d(f) > .86, corta=True)]
        h = [pagina(k) for k in range(6)]; gesto = lambda f: onda(f, 2)
        return [*[p[0] for p in h], Pieza(cuerpo(-1)+cuerpo(1)+joyas()), grupo(Pieza(G('', cara(), G('', boca('fina')))), Pieza(G('', ojo(-1, 'calma', (0, -5))+ojo(1, 'calma', (0, -5))), ve=entre((0, .47), (.5, 2)), corta=True), Pieza(G('', ojo(-1, 'cerrado')+ojo(1, 'cerrado')), ve=entre((.47, .5)), corta=True, quieta=0), Pieza(pelo(-1)+pelo(1)+aspa(208, 73, 10, AZUL)), eje=(180, 190), giro=lambda f: 3*onda(f), y=lambda f: 4+2*gesto(f)),
            *[p for l in h for p in l[1:]], Pieza(apoyado(1)), Pieza(brazo(-1, (54, 200), (132, 182), 38, 'puno'), quieta=0, eje=(98, 230), giro=lambda f: 2*gesto(f))], 4800, 96, 350
    def paseo(self):                    # lleva de la mano al niño que fue, que lo sigue al trote con la capa a rastras
        return [persona(False, 246, 207, 1.24, 2), persona(True, 86, 207, .84, 4, .1)], 1920, 64, 0
    def fluido(self): return super().fluido() | {'idle': self.al_otro(), 'volver': self.de_vuelta(), 'otra': self.aplauso(), 'otra_caricia': self.intocable(), 'pensar': self.grimorio(), 'caminar': self.paseo()}
    movido = {e: None for e in ('idle', 'volver', 'otra', 'otra_caricia', 'pensar', 'caminar')}
    def fotos(self, escena, momentos): return [self.svg(foto(escena[0], f)) for f in momentos]

    # ---- los cuadros
    def idle(self): return {1: self.svg(self.busto(), top=0)} | dict(enumerate(self.fotos(self.al_otro(), (.12, .24, .32, .4, .5, .56, .66, .76, .88, 1)), 2))
    def otra(self): return self.fotos(self.aplauso(), (0, .05, .09, .15, .22, .28, .35, .41, .48, .55, .7, .85))
    def otra_caricia(self): return self.fotos(self.intocable(), (0, .1, .2, .26, .32, .45, .56, .62, .68, .85))
    def volver(self): return self.fotos(self.de_vuelta(), (0, .2, .4, .6, .85))
    def pensar(self): return self.fotos(self.grimorio(), [i/8 for i in range(8)])
    def caminar(self): return self.fotos(self.paseo(), [i/8 for i in range(8)])
    ALTA = (46, 158), (50, 104), -8, 'abierta'
    def hablando(self):                 # tranquilo, como si tuviera todo el tiempo; al final le brillan los ojos
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return self.dichos(q(), q(b='o', giro=-2), q(b='abierta', giro=2), q(b='fina'), q(b='abierta', giro=-3), q(o='estrella', b='abierta', rubor=True, y=-8, giro=4))
    def patas(self):
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 6)), q(o='estrella', b='abierta'), alza(brazo, ((60, 206), (63, 206), 0, 'puno'), self.ALTA, apoyado, entera=True))
    def otra_patas(self):               # Lucius teclea aplaudiendo: la mano de la tecla cruza hasta la otra, que la espera quieta
        q = lambda *c: self.svg(*c, bajo=BAJO); quieto = lambda f: 0
        figura = lambda o, b: q(foto(self.lucius(quieto, quieto, [(o, 0, (0, 2))], [(b, (0, 2))], quieto, (9,))[:-2], 0)); l = {'cuerpo': figura('entorna', 'lucius'), 'frenesi': figura('sereno', 'abierta')}
        for p, n in zip(self.brazos2(quieto), ('izquierda', 'derecha')): l[n] = q(foto([p], 0))
        rayos = ' '.join(f'M{60+30*math.sin(a):.1f} {60-30*math.cos(a):.1f} L{60+48*math.sin(a):.1f} {60-48*math.cos(a):.1f}' for a in (math.tau*(i+.5)/8 for i in range(8)))
        l['chispa'] = f'<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 120 120"><g stroke-linecap="round">{P(rayos, s="#FFF3B8", w=9)}</g></svg>\n'
        return l, {'palmas': [{'eje': [52, 238], 'va': [122, -14, 12], 'chispa': [264, 140]}, {'eje': [304, 226], 'va': [-95, -13, -32], 'chispa': [124, 142]}]}
    def teclear(self):
        baja = (54, 176), (58, 212), 180, 'abierta'
        return [self.svg(self.busto(izq=baja if l < 0 else self.ALTA, der=baja if l > 0 else self.ALTA, giro=l*3, y=4, **p), top=0, bajo=BAJO) for l, p in ((-1, dict(mira=(-5, 6))), (1, dict(o='estrella', b='abierta')))]
    def saludar(self):                  # sale de la capa, que le queda enorme, siendo niño; el reloj corre y crece hasta saludar
        manga = lambda y: ((44, 176), (30, y), 0, 'vacia'); hola = lambda g: ((56, 158), (52+g*.4, 102), g, 'abierta')
        return [self.j(s=.62, baja=46, metido=True, o='cerrado', b='o', izq=manga(208), der=manga(208)), self.j(s=.62, baja=8, o='grande', b='o', izq=manga(204), der=manga(204)), self.j(s=.62, o='estrella', b='abierta', izq=manga(204), der=manga(138), giro=-5), self.j(atras=reloj(60, 20), s=.66, o='grande', b='o', izq=manga(204), der=manga(204), mira=(0, -5)),
            self.j(atras=reloj(210, 60), s=.8, o='cerrado', b='w', izq=manga(204), y=-4), self.j(atras=reloj(360, 90), s=1, o='feliz', b='abierta', y=-8, der=hola(-14)), self.j(o='feliz', b='abierta', der=hola(16), giro=4), self.j(o='feliz', b='w', der=hola(-10), giro=-2)]
    def caricia(self):                  # atrapa la mano en una esfera de tiempo parado y se acaricia él solo con ella
        m = lambda y, s=0: G('', mano(180, y, '#FFD0A6', '#3E6E8E', K))+(burbuja(180, y-12) if s else '')
        return [self.j(m(-26), o='grande', mira=(0, -7)), self.j(m(20), o='feliz', y=6, rubor=True), self.j(m(14, 1), o='estrella', b='abierta', y=4, der=((44, 164), (62, 92), 14, 'abierta')), self.j(m(14, 1), o='feliz', b='abierta', x=-13, y=8, giro=-9, rubor=True), self.j(m(14, 1), o='feliz', b='abierta', x=13, y=8, giro=9, rubor=True), self.j(m(-34), o='calma', b='w', rubor=True, mira=(0, -5))]
    def transformar(self):              # la esfera del reloj se cierra delante de él y gira sobre su canto como una puerta
        puerta = lambda sx, d: G(f'translate(180 0) scale({sx} 1) translate(-180 {92-RY})', esfera(108, CREMA), d)
        return [self.j(atras=reloj(40, 10), o='cerrado', y=8), self.svg(puerta(1, G(f'rotate(150 {RX} {RY})', aguja(60, 11))+G(f'rotate(30 {RX} {RY})', aguja(86, 9)))), self.svg(puerta(.42, G(f'rotate(20 {RX} {RY})', aguja(86, 11))), foto(self.paseo()[0], 0))]
    def bailar(self):                   # sus brazos son las agujas: en cada golpe marcan una hora
        arriba, lado, alto = ((52, 154), (46, 94), -12, 'abierta'), ((74, 194), (64, 152), -40, 'abierta'), ((50, 142), (62, 72), 2, 'abierta'); recoge = ((56, 176), (60, 126), 2, 'abierta')
        horas = [(arriba, lado, 90), (lado, arriba, 180), (alto, alto, 270), (lado, lado, 360)]
        def q(i):
            a, b, h = horas[i//2]; d = 1 if i//2 % 2 else -1
            if i % 2: return self.j(atras=reloj(h+45, h/12), izq=recoge, der=recoge, y=9, o='cerrado', b='w')
            return self.j(atras=reloj(h, h/12), izq=a, der=b, x=d*7, giro=d*6, y=-4, o='feliz' if i != 4 else 'estrella', b='abierta')
        return [q(i) for i in range(8)]
    def despedir(self):                 # el atardecer se le echa encima, lo rebobina para decir adiós otra vez y se va con él
        sol = lambda y: G(f'translate(0 {y})', disco(), esfera()); adios = lambda g: ((56, 158), (52+g*.4, 102), g, 'abierta')
        return [self.j(atras=sol(0), o='feliz', b='abierta', der=adios(-14)), self.j(atras=sol(44), o='feliz', b='w', der=adios(16), giro=3), self.svg(sol(96), G('translate(0 70)', self.busto(o='calma', b='fina', mira=(0, -5)))), self.j(atras(48, -22, 1.1), atras=sol(-4), o='estrella', b='abierta', der=adios(-14), izq=adios(-14), y=-6),
            self.svg(sol(74), G('translate(0 74)', self.busto(o='feliz', b='w', der=adios(14)))), self.svg(sol(112), G('translate(10 66)', brazo(1, (74, 214), (70, 104), -12, 'abierta', (74, 240))))]
def burbuja(x, y):
    marcas = ' '.join(f'M{x+43*math.sin(a):.1f} {y-43*math.cos(a):.1f} L{x+35*math.sin(a):.1f} {y-35*math.cos(a):.1f}' for a in (math.tau*i/12 for i in range(12)))
    return G('', C(x, y, 50, 50, '#9FE3FF', x_=' fill-opacity="0.35"'), C(x, y, 50, 50, 'none', K, 11), C(x, y, 50, 50, 'none', '#9FE3FF', 6), P(marcas, s='#FFFFFF', w=5))

if __name__ == '__main__': Julius.principal()
