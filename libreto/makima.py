"""Dibuja los estados de Makima: python3 libreto/makima.py shell/assets/cat/keyboard/makima [estado…]

El demonio del control. Sin original en SVG: se dibuja todo, también idle/1 y teclear, a partir de una ilustración.
Idea: no levanta la voz; te mira, y obedeces. Los anillos de sus ojos se le contagian a quien mira: la paloma, los
huskies, la mano. Sus ojos no llevan brillo a propósito: es lo que los hace inquietantes. Solo el cine la conmueve.
"""
import math
import gatolib
from gatolib import alza, capas_patas, aplasta, corazon, entre, espejo, foto, grupo, manaza, mano, onda, suave, tramo, Pieza, BAJO, C, G, Gato, P, capas

K, PIEL, PENUMBRA, SOMBRA, TINIEBLA = '#2A0E18', '#FFE3D3', '#F2BFAE', '#CF8878', '#C98078'      # PENUMBRA: la sombra del flequillo sobre los ojos
PELO, PELO2, PELO3 = '#CB3A49', '#EC6A70', '#94233A'
CAMISA, PLIEGUE, CORBATA, CORBATA2, PANTALON = '#F8F5EE', '#CFC8C4', '#2B2933', '#565264', '#454155'
AMBAR, ORO, CARMIN, ESCLERA, BOCA = '#F4761A', '#FFCB3D', '#DB1F2A', '#FFF6E2', '#8C2430'
ACERO, ACERO2, GRIS, GRIS2, NIEVE, CIELO = '#AEB5C6', '#E3E7F0', '#74819A', '#56617A', '#F7F8FC', '#58C0F5'
LONA, NOCHE, LAGRIMA = '#F6EBCB', '#31406E', '#8FD6FF'

# ---- sus ojos: una diana sin brillo
def iris(x, y, r, borde=4): return C(x, y, r, r, AMBAR, K, borde)+C(x, y, r*.74, r*.74, ORO)+C(x, y, r*.53, r*.53, AMBAR)+C(x, y, r*.29, r*.29, CARMIN)
def ondas(*radios, x=180, y=104):
    """Lo que sale de su mirada: anillos como los de sus ojos."""
    return G('', *[G('', C(x, y, r, r, 'none', K, 14), C(x, y, r, r, 'none', c, 7)) for r, c in zip(radios, (AMBAR, ORO, AMBAR))])
# nombre: (cuánto abre por arriba, cuánto por abajo, radio del iris)
OJOS = {'calma': (15, 14, 18), 'abierto': (19, 16, 18), 'grande': (24, 20, 16), 'control': (26, 22, 23)}
def ojo(s, t='calma', mira=(0, 0), fondo=PENUMBRA):
    x, y = 180+s*36, 114; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
    if t == 'feliz': return P(f'M{q(-23, 6)} C{q(-12, -16)} {q(12, -17)} {q(25, 3)} L{q(32, -2)}', s=K, w=8)
    if t == 'cerrado': return P(f'M{q(-24, 0)} C{q(-12, 16)} {q(12, 16)} {q(26, -2)} L{q(33, -5)} M{q(17, 8)} L{q(24, 13)}', s=K, w=8)
    h, b, r = OJOS[t]; h, b = h*1.33, b*1.33; m, n = mira
    forma = f'M{q(-26, 1)} C{q(-20, -h)} {q(14, -h-3)} {q(28, -1)} C{q(20, b)} {q(-14, b+2)} {q(-26, 1)} Z'
    marco = P(f'{forma} M{q(-28, 1)} L{q(-22, -29)} L{q(22, -31)} L{q(31, -1)} L{q(22, 27)} L{q(-18, 27)} Z', fondo, x=' fill-rule="evenodd"')      # lo que el iris se sale del ojo; Qt no recorta
    pestana = P(f'M{q(-27, 3)} C{q(-21, -h-3)} {q(14, -h-8)} {q(30, -6)} L{q(39, -9)} L{q(31, 3)} C{q(16, -h+3)} {q(-18, -h+3)} {q(-27, 3)} Z', K, K, 3)       # fina en el lagrimal: gruesa ahí, parece enfadada
    return P(forma, ESCLERA)+G('', iris(x+m, y+n-1, r))+marco+P(f'M{q(-14, b*.75+4)} C{q(-4, b*.78+6)} {q(10, b*.75+3)} {q(20, b*.4+2)}', s=SOMBRA, w=4)+pestana
def boca(t):
    if t == 'abierta': return P('M160 147 C174 152 190 151 204 144 C202 168 164 170 160 147 Z', BOCA, K, 5)+P('M171 160 C178 154 190 154 195 158 C190 164 178 165 171 160 Z', '#EF7C82')
    if t == 'o': return C(182, 152, 8, 8, BOCA, K, 5)
    if t == 'seria': return P('M166 151 C176 149 188 149 198 151', s=K, w=6)
    return P('M160 147 C170 157 194 156 206 143' if t == 'feliz' else 'M161 151 C172 154 192 154 206 144', s=K, w=6)+P('M177 163 H189', s=SOMBRA, w=4)

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba
def abierta():
    d = 'M-11 -20 L-16 -44 M-3 -23 L-5 -52 M6 -23 L8 -51 M13 -19 L19 -42 M11 -8 L28 -20'
    return P(d, s=K, w=16)+P('M-13 4 C-19 -26 18 -30 15 4 Z', PIEL, K, 6)+P(d, s=PIEL, w=8.5)+P('M-10 2 C-14 -22 14 -26 12 2 Z', PIEL)+P('M-7 -9 C-2 -14 5 -13 9 -7', s=SOMBRA, w=3)
def bandeja():                              # palma arriba, esperando la patita
    d = 'M-10 -8 L-44 -14 M-8 -2 L-48 -2 M-6 4 L-42 8'
    return P(d, s=K, w=17)+P('M-18 -14 C-4 -20 14 -16 14 0 C14 14 -4 16 -16 12 Z', PIEL, K, 6)+P(d, s=PIEL, w=9)+P('M-15 -10 C-2 -16 10 -12 10 0 C10 10 -4 12 -14 8 Z', PIEL)
def nudillos(): return P('M-23 21 C-27 4 -15 -8 0 -8 C15 -8 27 4 24 21 Z', PIEL, K, 6)+P('M-10 19 V8 M1 19 V7 M12 19 V8', s=SOMBRA, w=3.5)
MANOS = {'abierta': abierta, 'nudillos': nudillos, 'bandeja': bandeja}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(110, 204), w=29):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Manga de camisa con su puño."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; n = math.hypot(e-c, f-d) or 1; ux, uy = (e-c)/n, (f-d)/n; q = lambda t: f'{e-ux*t:.0f} {f-uy*t:.0f}'
    s = capas(f'M{a} {b} L{c} {d} L{q(12)}', [(K, w+9), (CAMISA, w)])+P(f'M{e-ux*24-uy*w*.42:.0f} {f-uy*24+ux*w*.42:.0f} L{e-ux*24+uy*w*.42:.0f} {f-uy*24-ux*w*.42:.0f}', s=PLIEGUE, w=5)+G(f'translate({e} {f}) rotate({giro})', MANOS[m]())
    s = espejo(s) if lado > 0 else s; return f'<g class="brazo{lado}">{s}</g>' if gatolib.SUELTO else s      # con nombre, para que anima.py no tome uno por otro
def cadena(x, y, x2, y2, paso=17, s=1):
    """Eslabones de un punto a otro: uno de cara y otro de canto."""
    n = max(1, round(math.hypot(x2-x, y2-y)/paso/s)); g = math.degrees(math.atan2(y2-y, x2-x)); p = [(x+(x2-x)*(i+.5)/n, y+(y2-y)*(i+.5)/n) for i in range(n)]
    cara = lambda x, y: G(f'translate({x:.1f} {y:.1f}) rotate({g:.1f}) scale({s:g})', C(0, 0, 11, 7, 'none', K, 11), C(0, 0, 11, 7, 'none', ACERO, 5)); canto = lambda x, y: G(f'translate({x:.1f} {y:.1f}) rotate({g:.1f}) scale({s:g})', P('M-9 0 H9', s=K, w=11), P('M-9 0 H9', s=ACERO2, w=5))
    return G('', *[cara(*q) for q in p[::2]], *[canto(*q) for q in p[1::2]])
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): su mano, con las cadenas enroscadas en la manga."""
    vueltas = ''.join(cadena(-42, v+26, 42, v-10, s=1.15) for v in range(110, 860, 92))
    return G(f'translate({x} {y})', P('M-33 40 H33 V880 H-33 Z', CAMISA, K, 8), P('M20 80 V860', s=PLIEGUE, w=8), P('M-20 -14 H20 V30 H-20 Z', PIEL, K, 8), G('scale(1.1)', manaza(PIEL, SOMBRA, K)), P('M-16 -12 H16 V24 H-16 Z', PIEL), P('M-35 14 H35 V50 H-35 Z', CAMISA, K, 8), C(20, 32, 4, 4, PLIEGUE), vueltas)

# ---- sus huskies: la cabeza en 0,0
def ojo_perro(x, y, t):
    if t == 'anillo': return iris(x, y, 12)
    if t == 'azul': return C(x, y, 9, 10, CIELO, K, 5)+C(x, y, 3.5, 4.5, K)
    return P(f'M{x-10} {y+3} Q{x} {y-11} {x+10} {y+3}' if t == 'feliz' else f'M{x-10} {y-1} Q{x} {y+9} {x+10} {y-1}', s=K, w=6)
def cara_perro(ojos='azul', lengua=False, collar=False):
    oreja = P('M10 -34 L36 -64 L44 -12 Z', GRIS, K, 7)+P('M24 -34 L33 -48 L37 -24 Z', '#F2A9AE')
    return G('', espejo(oreja, 0), oreja, P('M-44 2 C-46 -30 -24 -42 0 -42 C24 -42 46 -30 44 2 C47 12 52 19 58 24 L42 28 C30 46 -30 46 -42 28 L-58 24 C-52 19 -47 12 -44 2 Z', GRIS, K, 7),
        P('M0 -12 C6 -28 32 -28 34 -4 C35 10 39 18 46 22 L36 25 C26 40 -26 40 -36 25 L-46 22 C-39 18 -35 10 -34 -4 C-32 -28 -6 -28 0 -12 Z', NIEVE), G('', ojo_perro(-19, -4, ojos), ojo_perro(19, -4, ojos)),
        P('M-9 21 C-9 38 9 38 9 21 Z', '#F27C88', K, 4) if lengua else '', P('M-13 19 Q-6 26 0 18 Q6 26 13 19', s=K, w=5), P('M-8 7 H8 C8 14 3 16 0 16 C-3 16 -8 14 -8 7 Z', K, K, 3))
def perro(x, y, s=1, giro=0, pata=0, **p):
    """Asomado a la barra. ``pata``: -1 o 1, la que levanta."""
    alza = G('', capas(f'M{pata*24} 74 L{pata*50} 50 L{pata*54} 26', [(K, 33), (GRIS, 23)]), P(f'M{pata*54} 30 V22', s=NIEVE, w=22), P(f'M{pata*54-5} 14 V21 M{pata*54+5} 14 V21', s=K, w=3)) if pata else ''
    r = G(f'translate({x} {y}) scale({s})', P('M-34 24 C-46 50 -50 90 -50 150 H50 C50 90 46 50 34 24 Z', GRIS, K, 7), P('M-20 30 C-28 60 -26 100 -24 150 H24 C26 100 28 60 20 30 Z', NIEVE), G(f'rotate({giro} 0 30)' if giro else '', cara_perro(**p)), alza)
    return f'<g class="perro{int(x > 180)}">{r}</g>' if gatolib.SUELTO else r

# ---- otras cosas
def paloma(ala='plegada', control=False):
    """Posada: las patas en 0,0; mira a la derecha, y cuando es suya, de frente."""
    r = P('M-6 -4 V3 M6 -4 V3', s='#E8727C', w=5)+P('M-26 -18 L-56 -8 L-50 -26 Z', GRIS2, K, 6)+P('M-34 -22 C-32 -46 0 -46 6 -54 C10 -74 40 -74 40 -52 C40 -36 34 -4 0 -4 C-18 -4 -34 -8 -34 -22 Z', '#A9B4CC', K, 6)+P('M8 -46 C16 -38 30 -38 37 -44 C36 -36 34 -30 31 -26 C22 -24 10 -30 8 -46 Z', '#58B79A')
    r += P('M-32 -22 C-20 -40 6 -38 12 -28 C4 -12 -20 -10 -32 -22 Z', GRIS, K, 5) if ala == 'plegada' else P('M-22 -30 C-46 -52 -52 -80 -46 -102 C-28 -92 -4 -72 4 -36 Z' if ala == 'arriba' else 'M-22 -28 C-54 -28 -74 -14 -84 6 C-58 12 -20 6 4 -22 Z', GRIS, K, 6)
    return G('', r, P('M36 -60 L60 -50 L36 -42 Z', '#F2A33C', K, 5), G('', iris(24, -56, 12) if control else C(24, -56, 6, 6, '#FFFFFF', K, 4)+C(25, -56, 2.5, 2.5, K)))
def collar(x, y): return G('', P(f'M{x-19} {y} H{x+19}', s=K, w=23), P(f'M{x-19} {y} H{x+19}', s=CARMIN, w=13), C(x, y+13, 9, 9, ORO, K, 5))
def gran_ojo():                             # su ojo, llenándolo todo: lo que tapa la transformación
    f = 'M4 84 C60 -30 262 -58 352 56 C300 196 100 220 4 84 Z'
    return G('', P(f, ESCLERA, K, 9), C(180, 76, 99, 99, AMBAR, K, 8), C(180, 76, 76, 76, ORO), C(180, 76, 54, 54, AMBAR), C(180, 76, 28, 28, CARMIN), P('M4 84 C60 -30 262 -58 352 56', s=K, w=20), P('M300 6 L330 -20 M326 26 L356 4 M262 -16 L284 -42', s=K, w=11))

class Makima(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, ORO, AMBAR
    inclina = 2.5
    def reposo(self): return self.busto()

    # ---- la cabeza
    def trenza(self, v=0):
        n = [(272, 136, 17), (291, 149, 15), (307, 165, 12)]
        return G(f'rotate({v*8:.1f} 250 130)', capas('M244 126 L266 136', [(K, 34), (PELO3, 24)]), *[P(f'M{x-r} {y-6} C{x-r+4} {y-r-6} {x+r} {y-r-2} {x+r} {y} C{x+r-2} {y+r} {x-r+6} {y+r} {x-r} {y-6} Z', PELO, K, 6) for x, y, r in n], P('M307 178 L320 169 L338 192 L314 194 Z', PELO, K, 6), capas('M306 179 L320 169', [(K, 12), (CORBATA2, 5)]))
    def cabeza(self, ojo_='calma', boca_='w', mira=(0, 0), rubor=0, trenza=0, sombrio=False):
        """``sombrio``: la cara en tinieblas, y los ojos ardiendo."""
        s = TINIEBLA if sombrio else PENUMBRA
        nuca = P('M106 150 C82 96 96 10 182 9 C266 10 280 92 256 146 Z', PELO3, K, 7); oreja = C(254, 124, 10, 15, PIEL, K, 6)
        cara = P('M110 84 C107 118 116 142 140 157 C154 167 168 173 181 173 C194 173 207 167 221 157 C245 142 253 118 250 84 C240 34 120 34 110 84 Z', PIEL, K, 6)
        velo = P('M113 84 C111 104 113 120 119 134 L128 140 L134 135 L146 143 L156 136 L168 143 L180 134 L192 143 L204 136 L215 143 L226 135 L233 140 L242 133 C248 118 249 102 247 84 C236 50 124 50 113 84 Z', s)
        flequillo = P('M108 204 C92 178 84 140 88 104 C94 38 132 9 182 9 C234 9 268 38 272 104 C275 142 270 180 254 206 C249 178 252 140 250 112 C249 98 246 88 241 80 C240 88 237 94 231 99 C231 90 229 84 225 78 C223 88 218 96 209 101 C211 90 209 82 204 74 C202 94 196 112 181 124 C184 108 181 92 173 78 C171 88 166 96 157 102 C158 92 156 84 151 77 C148 87 143 94 134 99 C135 92 134 87 131 82 C122 92 114 104 113 122 C111 148 114 178 108 204 Z', PELO, K, 6)
        flequillo += P('M122 60 C130 41 146 29 166 24 M198 24 C218 28 234 41 243 60', s=PELO2, w=8)+P('M186 28 C196 44 202 58 204 72 M170 36 C166 52 160 64 152 76 M220 44 C226 56 228 66 226 78 M140 54 C134 62 132 70 131 80 M101 112 C98 138 101 160 106 178 M260 112 C262 138 261 160 257 180', s=PELO3, w=4.5)
        ojos = ojo(-1, ojo_, mira, s)+ojo(1, ojo_, mira, s); ojos = f'<g class="{ojo_}">{ojos}</g>' if gatolib.SUELTO else ojos      # con nombre: anima.py los cambia de golpe en vez de dejar el párpado a medias
        r = G('', C(136, 146, 11, 6, '#F58F8F'), C(226, 146, 11, 6, '#F58F8F')) if rubor else ''
        return G('', self.trenza(trenza) if trenza is not None else '', nuca, oreja, cara, velo, r, P('M183 131 L179 139 L185 140', s=SOMBRA, w=4), G('', boca(boca_)), ojos, flequillo)

    # ---- medio cuerpo tras la barra
    def cuerpo(self):
        return G('', P('M82 218 C84 192 112 182 148 174 H214 C250 182 276 192 278 218 Z', CAMISA, K, 7), P('M162 160 H200 V186 H162 Z', PENUMBRA, K, 5), P('M173 188 L190 188 L195 200 L200 222 H163 L168 200 Z', CORBATA, K, 5), P('M181 194 V214', s=CORBATA2, w=5),
            P('M150 172 L162 166 L181 190 L160 206 Z M212 172 L200 166 L181 190 L202 206 Z', CAMISA, K, 5), P('M112 196 L118 214 M248 196 L242 214', s=PLIEGUE, w=6))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (66, 178), (50, 184), 0, 'nudillos'))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, medio='', **p):
        """``izq``/``der``: None = apoyada, () = a la espalda, como en su imagen, o (codo, muñeca, giro, mano) en coordenadas de la izquierda."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return G(f'translate({x*.5:g} {max(0, y*.7):g})' if x or y > 0 else '', self.cuerpo())+G(f'translate({x} {y}) rotate({giro} 180 185)' if x or y or giro else '', self.cabeza(**p))+medio+b(-1, izq)+b(1, der)
    def m(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)
    def fotos(self, escena, momentos): return [self.svg(foto(escena[0], f)) for f in momentos]

    # ---- estados
    def idle(self):                     # se le posa una paloma; la mira, y desde entonces la paloma mira por ella
        p = lambda *a, x=176, y=14, s=.84: G(f'translate({x} {y}) scale({s})', paloma(*a))
        return {1: self.m(top=0), 2: self.m(p('abajo', x=82, y=34), ojo_='abierto', mira=(-8, -3), trenza=.4), 3: self.m(p(y=18), ojo_='abierto', mira=(0, -8), y=4), 4: self.m(p('plegada', True), ojo_='control', sombrio=True, atras=ondas(124, 146)),
            5: self.m(p('plegada', True, x=171, y=15), boca_='feliz', giro=-4, trenza=-.4), 6: self.m(p('arriba', True, x=304, y=36), ojo_='abierto', mira=(7, -4), giro=2, trenza=.4)}
    ALTA = (52, 162), (48, 104), -4, 'abierta'
    def hablando(self):                 # apenas mueve los labios y no deja de mirarte; al final manda
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return self.dichos(q(), q(boca_='o'), q(boca_='abierta'), q(boca_='seria', trenza=2), q(boca_='abierta', giro=2, trenza=-2), q(ojo_='control', boca_='abierta', sombrio=True))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto. Con ritmo, los ojos se le encienden
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(ojo_='abierto', mira=(0, 4)), q(ojo_='control', boca_='feliz', sombrio=True), alza(brazo, ((66, 178), (50, 184), 0, 'nudillos'), self.ALTA, self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        baja = (54, 172), (56, 206), 180, 'abierta'; q = lambda l, **p: self.svg(self.busto(izq=baja if l < 0 else self.ALTA, der=baja if l > 0 else self.ALTA, giro=l*3, **p), top=0, bajo=BAJO)
        return [q(-1, ojo_='abierto', mira=(-4, 4)), q(1, ojo_='control', boca_='feliz', sombrio=True)]
    def saludar(self):                  # asoman sus huskies, ella se levanta entre los dos, los mira, y saludan los tres a la vez
        d = lambda y, pata=0, g=0, x=60, **p: perro(x, y, .74, g, -pata, **p)+perro(360-x, y, .74, -g, pata, **p)
        ella = lambda y=0, **p: self.busto(izq=(), y=y, der=(), **p)
        return [self.svg(perro(60, 150, .74, -8)), self.svg(d(134, g=8)), self.svg(G('translate(0 96)', ella(ojo_='cerrado')), d(128, g=14, lengua=True)), self.svg(G('translate(0 20)', ella(ojo_='cerrado', trenza=.6)), d(132, g=6)),
            self.svg(ondas(122, 146), ella(-4, ojo_='control', sombrio=True, trenza=-.6), d(132, ojos='anillo')), self.svg(ella(ojo_='calma', boca_='feliz', giro=-4, trenza=.5), d(132, 1, ojos='anillo')),
            self.svg(ella(ojo_='feliz', boca_='feliz', giro=4, trenza=-.5), d(130, 1, -8, ojos='anillo')), self.svg(ella(ojo_='calma', boca_='feliz', giro=-3, trenza=.3), d(132, 1, 6, ojos='anillo'))]
    def caricia(self):                  # a ella no se la acaricia: mira la mano, le pone collar y le pide la patita
        m = lambda x, y, g=0, c=1: G(f'translate({x} {y}) rotate({g})', G('translate(0 -200)', mano(0, 200, borde=K, manga='#5B8DEF')), G(f'translate(0 -44) scale({c})', collar(0, 0)))      # el collar va siempre, encogido, para que mano y collar sean una sola pieza
        da = (58, 190), (66, 128), 0, 'bandeja'
        return [self.m(m(180, -20, c=.01), ojo_='abierto', mira=(0, -8)), self.m(m(180, -6, c=.01), ojo_='control', sombrio=True, atras=ondas(120, 142), y=4), self.m(m(196, 10), boca_='feliz', giro=-3, trenza=.4),
            self.m(m(306, 100, 6), ojo_='abierto', mira=(7, 0), boca_='feliz', giro=3, der=da), self.m(m(306, 94, -5), corazon(236, -22, 1.2, borde=K), ojo_='feliz', boca_='abierta', rubor=1, giro=5, y=3, der=da, trenza=-.5), self.m(m(300, -10, 10), boca_='feliz', mira=(5, -4), trenza=.3)]
    def despedir(self):                 # se deja abrazar por sus perros y, como siempre, vuelve: de niña, y esta vez se queda dormida en el abrazo
        d = lambda x, y, g=0, s=.78, **p: perro(x, y, s, g, **p)+perro(360-x, y, s, -g, **p); hola = lambda g: ((52, 162), (50, 106), g, 'abierta')
        return [self.m(ojo_='calma', boca_='feliz', der=hola(-10), giro=3), self.svg(self.busto(ojo_='grande', boca_='o', izq=(), der=(), y=-4), d(48, 126, 10, lengua=True)), self.svg(d(80, 122, 20, ojos='feliz'), self.busto(ojo_='cerrado', boca_='feliz', rubor=1, izq=(), der=(), y=22)),
            self.svg(d(84, 158, 20, ojos='cerrado'), G('translate(0 78)', self.busto(ojo_='cerrado', boca_='feliz', izq=(), der=()))), self.svg(d(84, 128, 8), nina('calma', 8)), self.svg(d(98, 144, 22, ojos='cerrado'), nina('cerrado', 20, 5))]
    def transformar(self):              # su ojo lo llena todo, y al abrirse la escena ya va de paseo
        return [self.m(ojo_='control', sombrio=True, atras=ondas(118, 138), y=-4, izq=(), der=()), self.svg(gran_ojo()), self.svg(aplasta(1.04, .88, foto(self.paseo()[0], 0)))]

    # ---- a mano, por piezas
    def cine(self):                     # la cuenta atrás de una película, que tiene los mismos anillos que ella; y con el abrazo se le escapa una lágrima
        n = {3: 'M160 -16 C166 -28 196 -28 196 -10 C196 2 182 4 176 4 C184 4 200 8 198 22 C196 38 166 38 160 24', 2: 'M160 -12 C162 -30 198 -30 198 -10 C198 8 170 16 160 32 H200', 1: 'M164 -14 L182 -26 V34'}
        pantalla = P('M66 -46 H294 V58 H66 Z', LONA, K, 9)+C(180, 4, 46, 46, 'none', '#C9B88C', 5)+C(180, 4, 36, 36, 'none', '#C9B88C', 4)+P('M72 4 H288 M180 -40 V52', s='#C9B88C', w=4)
        amor = P('M66 -46 H294 V58 H66 Z', NOCHE, K, 9)+C(228, -14, 20, 20, '#FFE9B8')
        amor += P('M126 52 C126 24 144 14 158 14 C172 14 186 24 188 52 Z', '#F29A5C')+C(160, -4, 16, 17, '#F6D9A8')+P('M158 52 C158 30 172 20 186 20 C204 20 212 36 212 52 Z', '#C94B63')+C(186, 2, 15, 16, '#6B3A34')+P('M204 34 C190 42 172 42 152 36', s='#C94B63', w=12)+P('M144 30 C158 24 178 26 196 34', s='#F29A5C', w=9)
        fin = .72; cuenta = [Pieza(P(d, s=K, w=11), ve=entre((i*.24, (i+1)*.24)), corta=True) for i, d in enumerate((n[3], n[2], n[1]))]
        barre = Pieza(P('M180 4 V-40', s=CARMIN, w=6), eje=(180, 4), giro=lambda f: 360*min(3, f/.24))
        gota = Pieza(P('M0 -13 C8 -3 10 1 10 5 C10 16 -10 16 -10 5 C-10 1 -8 -3 0 -13 Z', LAGRIMA, K, 4), eje=(0, 0), quieta=0, x=lambda f: 218+4*suave((f-.84)/.12), y=lambda f: 138+30*suave((f-.84)/.12), ve=tramo((.8, 0), (.83, 1), (.95, 1), (.98, 0)), sx=tramo((.8, .3), (.85, 1)), sy=tramo((.8, .3), (.85, 1)))
        cara = lambda t, r, **p: Pieza(self.cabeza(t, **p), ve=entre(*r), corta=True, quieta=int(t == 'abierto'))
        return [Pieza(pantalla), barre, *cuenta, Pieza(amor, ve=lambda f: suave((f-fin)/.03)*(1-suave((f-.97)/.03)), quieta=0),
            grupo(Pieza(self.cuerpo()), grupo(cara('abierto', ((0, .46), (.49, fin)), boca_='seria', mira=(0, -6)), cara('cerrado', ((.46, .49),), boca_='seria'), cara('grande', ((fin, 2),), boca_='o', mira=(0, -7)), gota, eje=(180, 190), giro=lambda f: 1.6*onda(f)+3*suave((f-fin)/.08)*(1-suave((f-.94)/.06))), y=44), Pieza(self.apoyada(-1)), Pieza(self.apoyada(1))], 6400, 128, 350
    def marionetas(self):               # baila sin mover un dedo: a quien mira, salta. Dos marionetas en sus cadenas, el perro y Denji, que para ella son lo mismo
        izq = lambda f: max(0, math.cos(math.tau*f))**2 if f < .25 or f > .75 else 0           # el golpe 1, el de la izquierda; el 3, el de la derecha; el 2 y el 4, los dos
        dos = lambda f: math.sin(math.tau*f)**2; der = lambda f: max(0, -math.cos(math.tau*f))**2
        def marioneta(x, cab, ropa, piel, salta, s):
            m = lambda dx, y, c, pie, g, largo: Pieza(capas(f'M{dx} {y} V{y+largo}', [(K, 19), (c, 11)])+C(dx, y+largo+3, 7, 7, pie, K, 4), eje=(dx, y), giro=g)
            return grupo(Pieza(cadena(-13, -330, -13, -4, s=.8)+cadena(13, -330, 13, -4, s=.8)), m(-9, 62, PANTALON if ropa == CAMISA else piel, K if ropa == CAMISA else NIEVE, lambda f: 8+34*salta(f), 16), m(9, 62, PANTALON if ropa == CAMISA else piel, K if ropa == CAMISA else NIEVE, lambda f: -8-34*salta(f), 16),
                Pieza(P('M-18 22 H18 L20 64 H-20 Z', ropa, K, 6)+(P('M-4 26 H4 L6 50 L0 56 L-6 50 Z', CORBATA) if ropa == CAMISA else P('M-9 26 H9 V60 H-9 Z', NIEVE))), m(-17, 28, ropa, piel, lambda f: 20+110*salta(f), 20), m(17, 28, ropa, piel, lambda f: -20-110*salta(f), 20), Pieza(cab, eje=(0, 22), giro=lambda f: s*9*onda(f, 2)),
                eje=(0, 0), quieta=0, sx=.9, sy=.9, x=x, y=lambda f: 118-46*salta(f), giro=lambda f: s*5*onda(f))
        a = lambda f: min(1, izq(f)+dos(f)*.75); b = lambda f: min(1, der(f)+dos(f)*.75); late = lambda f: abs(math.cos(math.tau*2*f))
        caras = [((0, .125), 'abierto', (-8, 0)), ((.125, .375), 'control', (0, 0)), ((.375, .625), 'abierto', (8, 0)), ((.625, .875), 'control', (0, 0)), ((.875, 2), 'abierto', (-8, 0))]
        vistas = [Pieza(self.cabeza(t, 'feliz', mi, sombrio=t == 'control'), ve=entre(*[r for r, u, n in caras if (u, n) == (t, mi)]), corta=True, quieta=int(t == 'abierto' and mi[0] < 0)) for t, mi in dict.fromkeys((t, n) for _, t, n in caras)]
        return [Pieza(ondas(122, 144), eje=(180, 104), quieta=0, sx=lambda f: .3+.72*dos(f), sy=lambda f: .3+.72*dos(f)), Pieza(self.cuerpo()), grupo(*vistas, eje=(180, 190), giro=lambda f: -8*math.cos(math.tau*f), x=lambda f: -7*math.cos(math.tau*f), y=lambda f: 7*(1-late(f))),
            marioneta(50, G('translate(0 2) scale(.62)', cara_perro('anillo')), GRIS, GRIS, a, 1), marioneta(310, denji(), CAMISA, PIEL, b, -1)], 2720, 96, 350, 4
    def paseo(self):                    # las manos a la espalda, como en su imagen, y dos huskies al mismo paso exacto que ella; sin correa: no hace falta
        paso = lambda f, d=0: onda(f, 2, d)
        pierna = lambda d: Pieza(capas('M0 0 V44', [(K, 29), (PANTALON, 19)])+P('M-11 58 V50 C-4 42 10 44 22 58 Z', CORBATA, K, 5), eje=(0, 0), y=147, giro=lambda f: 24*paso(f, d))
        torso = G('', capas('M-14 82 L-34 108 L-12 130', [(K, 27), (CAMISA, 18)]), P('M-24 150 C-28 118 -26 92 -14 80 H16 C27 92 28 118 24 150 Z', CAMISA, K, 7), P('M-24 138 H24 V152 H-24 Z', PANTALON, K, 6), P('M4 84 H14 L18 122 L11 130 L4 122 Z', CORBATA, K, 4), P('M-12 94 L-2 120', s=PLIEGUE, w=5))
        cab = lambda: grupo(Pieza(G('translate(0 82) scale(.62) translate(-180 -178)', self.trenza()), eje=(40, 50), giro=lambda f: 7*paso(f, .3)), Pieza(G('translate(0 82) scale(.62) translate(-180 -178)', self.cabeza('calma', 'w', (4, 0), trenza=None))), eje=(0, 82), giro=lambda f: 1.5*paso(f, .1))
        def husky(x, fase):
            pata = lambda dx, d: Pieza(capas('M0 0 L-2 30', [(K, 24), (GRIS, 14)])+P('M-2 22 V32', s=NIEVE, w=14), eje=(0, 0), x=dx, y=-36, giro=lambda f: 26*paso(f, d))
            return grupo(pata(-30, .5), pata(26, 0), Pieza(capas('M-42 -58 C-74 -62 -78 -98 -54 -100', [(K, 28), (GRIS, 18)])+P('M-62 -96 L-56 -99', s=NIEVE, w=14), eje=(-42, -58), giro=lambda f: 6*paso(f, .2)), Pieza(P('M-46 -66 C-20 -72 20 -72 42 -66 C54 -50 48 -32 34 -26 C10 -20 -24 -22 -42 -28 C-58 -36 -58 -58 -46 -66 Z', GRIS, K, 7)+P('M-28 -28 C-8 -36 16 -36 34 -34', s=NIEVE, w=8)), pata(-38, 0), pata(34, .5),
                Pieza(G('translate(46 -84) scale(.86)', cara_perro('anillo')), eje=(40, -60), giro=lambda f: 2*paso(f, .1)), eje=(0, 0), x=x, sx=.68, sy=.68, y=lambda f: 204-3*abs(paso(f)))
        return [husky(64, 0), grupo(pierna(.5), pierna(0), Pieza(torso), cab(), eje=(0, 0), x=172, y=lambda f: 1-4*abs(paso(f))), husky(282, 0)], 1920, 64, 0
    def fluido(self): return super().fluido() | {'pensar': self.cine(), 'bailar': self.marionetas(), 'caminar': self.paseo()}
    movido = dict.fromkeys(('pensar', 'bailar', 'caminar'))
    def pensar(self): return self.fotos(self.cine(), (0, .16, .3, .42, .52, .66, .8, .9))
    def bailar(self): return self.fotos(self.marionetas(), [i/8 for i in range(8)])
    def caminar(self): return self.fotos(self.paseo(), [i/8 for i in range(8)])
def denji():
    """El Hombre Motosierra, de marioneta: la hoja le sale de la frente."""
    dientes = 'M-6 -26 L-9 -62 L-15 -66 L-8 -72 L-10 -80 L0 -88 L10 -80 L8 -72 L15 -66 L9 -62 L6 -26 Z'
    return G('translate(0 2)', P(dientes, ACERO2, K, 5), P('M0 -34 V-74', s=ACERO, w=4), P('M-27 0 C-30 -24 -16 -32 0 -32 C16 -32 30 -24 27 0 L20 20 H-20 Z', '#EE6A2C', K, 6), P('M-20 -8 L-5 -3 M20 -8 L5 -3', s='#FFE9A8', w=5), P('M-17 6 H17 L13 16 H-13 Z', '#FFFFFF', K, 4), P('M-8 7 V15 M0 7 V15 M8 7 V15', s=K, w=3))
def nina(t, y=0, giro=0):
    """Como vuelve: una niña de pelo negro con los mismos ojos."""
    T, T2 = '#3B3346', '#6A5E7C'
    return G(f'translate(0 {y}) translate(180 190) rotate({giro}) scale(.74) translate(-180 -190)', P('M120 216 C122 186 146 176 180 176 C214 176 238 186 240 216 V260 H120 Z', '#7C8CB8', K, 7), C(104, 52, 25, 24, T, K, 7), C(256, 52, 25, 24, T, K, 7), P('M104 146 C84 96 100 22 180 20 C260 22 276 96 256 146 Z', T, K, 7),
        P('M112 90 C110 122 122 146 146 160 C166 170 194 170 214 160 C238 146 250 122 248 90 C238 46 122 46 112 90 Z', PIEL, K, 6), P('M115 92 C115 112 119 128 124 137 H236 C241 128 245 112 245 92 C234 54 126 54 115 92 Z', PENUMBRA), C(130, 146, 11, 7, '#F58F8F'), C(230, 146, 11, 7, '#F58F8F'), G('', ojo(-1, t)+ojo(1, t)), P('M172 151 C177 155 184 155 189 151', s=K, w=6),
        P('M104 140 C92 96 106 24 180 22 C254 24 268 96 256 140 C250 120 248 100 240 84 C224 92 204 94 194 80 C190 92 170 94 160 80 C150 94 132 94 120 84 C112 100 110 120 104 140 Z', T, K, 6), P('M128 60 C138 44 152 38 168 36', s=T2, w=8))

if __name__ == '__main__': Makima.principal()
