"""Dibuja los estados de Batman: python3 libreto/batman.py shell/assets/cat/keyboard/batman [estado…]

Sin original en SVG: se dibuja todo, también idle/1 y teclear, a partir de una ilustración (en su gárgola,
con la capa en picos y la señal detrás). Serio siempre: hablan los ojos blancos, la capa y lo que hace.
Idea: la noche es suya. Lo llama la señal, y al irse vuelve a su gárgola frente a la luna.
"""
import math, re
import gatolib
from gatolib import alza, capas_patas, dentro, foto, grupo, manaza, mano, onda, vuelta, Pieza, BAJO, C, G, Gato, P, capas, espejo

K, FILO, CAPUCHA, CAPA, PLIEGUE, GUANTE, TRAJE = '#090A10', '#8E9AB6', '#1E212D', '#262A38', '#3C4358', '#39405A', '#6A7288'
PIEL, SOMBRA, OJO, AZUL, ORO, LUNA, CRATER = '#E2B08A', '#B07F60', '#FFFFFF', '#6FE3FF', '#F5C542', '#FFDC6B', '#E8BC4A'
ACERO, HUMO, HUMO2, PIEDRA, PIEDRA2 = '#CBD4E6', '#6C7389', '#8F97AE', '#8D877C', '#5E594F'
PELO, CARA, LABIO, MORADO, MORADO2, ROJO = '#3FB24F', '#F4F1EA', '#D8263C', '#7C3FAE', '#542580', '#E5383B'

# ---- cosas
ALA = 'M-10 -10 L-7 -21 L-2 -13 H2 L7 -21 L10 -10 C20 -10 26 -15 26 -25 C42 -21 53 -6 55 15 C45 6 35 6 28 15 C20 6 8 9 0 25 C-8 9 -20 6 -28 15 C-35 6 -45 6 -55 15 C-53 -6 -42 -21 -26 -25 C-26 -15 -20 -10 -10 -10 Z'
def murcielago(x, y, s=1, c=K, borde=None, w=5, giro=0, sx=1): return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.1f}) scale({s*sx:.3f} {s:.3f})', P(ALA, c, borde, w))
def batarang(x, y, giro=0, s=.72): return G('', murcielago(x, y, s, ACERO, K, 9, giro))
def rayo(x, y): return G(f'translate({x} {y})', P('M16 -60 L-26 24 L-4 24 L-30 92 L34 2 L8 2 L36 -60 Z', '#F2F7FF', '#6FA8FF', 7))
def nube(l, c=HUMO): return G('', capas([f'M{x-r} {y} a{r} {r} 0 1 0 {2*r} 0 a{r} {r} 0 1 0 {-2*r} 0 Z' for x, y, r in l], [(K, 14)], c))
def luna(x, y, r): return G('', C(x, y, r, r, LUNA, K, 7), C(x-r*.45, y-r*.3, r*.16, r*.14, CRATER), C(x+r*.5, y-r*.42, r*.1, r*.09, CRATER), C(x+r*.55, y+r*.3, r*.18, r*.15, CRATER))
def cuerda(x, y): return capas(f'M{x} {y} V-300', [(K, 10), (ACERO, 4)])
def senal(luz=1, bicho=True):
    """El foco sale de la barra y pinta el disco en el cielo."""
    return P('M154 216 L98 34 H262 L206 216 Z', LUNA, x=f' fill-opacity="{.45*luz:g}"')+C(180, 28, 88, 74, LUNA, K, 7)+(murcielago(180, 30, 1.32) if bicho else '')
def gargola(): return G('', P('M-14 218 V196 C30 190 70 176 118 172 C176 166 230 172 276 160 C298 146 326 146 338 164 C350 176 350 194 342 208 C336 196 326 190 314 192 C300 196 290 204 286 218 Z', PIEDRA, K, 7), P('M296 162 L318 170 M304 174 h4', s=K, w=7), P('M40 206 C80 194 120 190 168 190 M60 214 C96 206 130 204 176 206 M196 190 C222 192 244 188 262 178 M206 208 C230 208 250 204 268 196', s=PIEDRA2, w=7))
LETRAS = {'P': (22, 'M0 34 V0 H12 C24 0 24 19 12 19 H0'), 'O': (24, 'M12 0 C-4 0 -4 34 12 34 C28 34 28 0 12 0 Z'), 'W': (32, 'M0 0 L8 34 L16 11 L24 34 L32 0'), 'B': (22, 'M0 0 V34 H12 C26 34 26 17 12 17 H0 M12 17 C23 17 23 0 12 0 H0'), 'A': (24, 'M0 34 L12 0 L24 34 M5 23 H19'),
    'M': (28, 'M0 34 V0 L14 20 L28 0 V34'), 'Z': (22, 'M0 0 H22 L0 34 H22'), 'S': (21, 'M21 5 C12 -5 -1 0 1 9 C4 18 21 15 20 26 C18 37 5 36 0 29'), 'U': (22, 'M0 0 V20 C0 39 22 39 22 20 V0'), '!': (4, 'M2 0 V21 M2 33 V34')}
def golpe(x, y, palabra, c=ROJO, giro=-6):
    """El estallido de cómic con su onomatopeya."""
    ancho = sum(LETRAS[l][0]+15 for l in palabra)-15; rx, ry = ancho*.62+34, 50; a = -ancho/2; letras = []
    for l in palabra: letras.append((a, LETRAS[l][1])); a += LETRAS[l][0]+15
    pico = 'M'+' L'.join(f'{(rx if k % 2 else rx*.74)*math.cos(math.tau*k/22):.0f} {(ry if k % 2 else ry*.7)*math.sin(math.tau*k/22):.0f}' for k in range(22))+' Z'
    return G(f'translate({x} {y}) rotate({giro})', P(pico, c, K, 7), ''.join(G(f'translate({b:g} -17)', P(d, s=K, w=17)) for b, d in letras), ''.join(G(f'translate({b:g} -17)', P(d, s='#FFF6C8', w=8)) for b, d in letras))

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba, enguantados
def abierta():
    d = 'M-13 -18 L-20 -38 M-4 -21 L-6 -46 M7 -21 L9 -45 M15 -16 L23 -34 M12 -7 L30 -14'
    return P(d, s=FILO, w=18)+C(1, -12, 18, 18, GUANTE, FILO, 6)+P(d, s=GUANTE, w=9)
def puno(): return P('M-19 0 C-25 -26 -16 -37 0 -37 C17 -37 25 -26 20 0 C10 9 -10 9 -19 0 Z', GUANTE, FILO, 6)+P('M-8 -33 V-19 M3 -34 V-19 M13 -31 V-19', s=FILO, w=4)
def posada(): return P('M-29 24 C-32 2 -18 -11 0 -11 C18 -11 32 2 29 24 Z', GUANTE, FILO, 6)+P('M-13 22 V9 M1 22 V7 M15 22 V9', s=FILO, w=4)
MANOS = {'abierta': abierta, 'puno': puno, 'posada': posada}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(112, 202), s=1):
    """Coordenadas del lado izquierdo; el derecho es su espejo. El guante lleva tres cuchillas por fuera."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; n = math.hypot(e-c, f-d) or 1; ux, uy = (e-c)/n, (f-d)/n; px, py = (uy, -ux) if uy*-1-ux*0 > 0 or ux > 0 else (-uy, ux)
    if px > 0: px, py = -px, -py
    q = lambda t, h: f'{c+ux*n*t+px*h:.0f} {d+uy*n*t+py*h:.0f}'
    aletas = ' '.join(f'M{q(t+.3, 8)} L{q(t-.12, 28)} L{q(t, 8)} Z' for t in (.12, .4, .68)) if n > 26 else ''
    r = (P(aletas, GUANTE, FILO, 5) if aletas else '')+capas(f'M{a} {b} L{c} {d} L{e} {f}', [(FILO, 34), (TRAJE, 24)])+(capas(f'M{c+(e-c)*.12:.0f} {d+(f-d)*.12:.0f} L{e} {f}', [(FILO, 38), (GUANTE, 27)]) if n > 26 else '')+G(f'translate({e} {f}) rotate({giro}) scale({s})', MANOS[m]())
    r = espejo(r) if lado > 0 else r; return f'<g class="brazo{lado}">{r}</g>' if gatolib.SUELTO else r        # con nombre, para que anima.py no tome uno por otro
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): el guante, con sus cuchillas y puntas de acero."""
    unas = ''.join(P(f'M{a-10} {b+4} L{a+v} {b-46} L{a+10} {b+4} Z', ACERO, FILO, 4) for a, b, v in ((-30, -92, -10), (-10, -104, -4), (10, -104, 4), (30, -92, 10)))
    aletas = ' '.join(f'M{l*22} {v+62} L{l*50} {v-8} L{l*22} {v+22} Z' for v in (70, 140, 210) for l in (-1, 1))
    return G(f'translate({x} {y})', P(aletas, GUANTE, FILO, 6), unas, P('M-27 -14 H27 V330 H-27 Z', GUANTE, FILO, 8), P('M-22 330 H22 V880 H-22 Z', TRAJE, FILO, 8), P('M-31 318 H31 V342 H-31 Z', GUANTE, FILO, 7), manaza(GUANTE, FILO, FILO), P('M-23 -10 H23 V40 H-23 Z', GUANTE))

# ---- el rival
def joker(x, y, giro=0, dado=False, susto=False):
    """``x, y``: centro de la cara. Asoma de la barra por x = 292."""
    cuerpo = capas(f'M292 222 L{(292+x)/2:.0f} {(210+y)/2+24:.0f} L{x-math.sin(math.radians(giro))*40:.0f} {y+44}', [(K, 34), (CARA, 22)])+G('translate(-12 0)', P('M256 218 C256 186 276 176 304 176 C332 176 352 186 352 218 Z', MORADO, K, 7), P('M290 178 L304 214 L318 178 Z', '#F08A2C', K, 5), P('M276 184 L298 216 M332 184 L310 216', s=MORADO2, w=8))
    pelo = P('M-42 2 C-52 -18 -50 -36 -58 -48 C-44 -46 -40 -54 -36 -64 C-24 -54 -14 -60 -4 -70 C4 -58 16 -58 28 -64 C32 -52 42 -48 56 -50 C48 -36 50 -16 42 2 Z', PELO, K, 7)
    cara = P('M-38 -20 C-38 -46 38 -46 38 -20 C40 8 26 34 8 52 C2 57 -2 57 -8 52 C-26 34 -40 8 -38 -20 Z', CARA, K, 6)+P('M-30 -26 C-24 -48 -8 -44 0 -30 C8 -44 24 -48 30 -26 C18 -38 8 -34 0 -24 C-8 -34 -18 -38 -30 -26 Z', PELO)
    if dado: gesto = P('M-26 -18 L-10 -4 M-10 -18 L-26 -4 M10 -18 L26 -4 M26 -18 L10 -4', s=K, w=6)+P('M-20 22 C-10 10 10 10 20 22 C14 34 -14 34 -20 22 Z', LABIO, K, 5)
    elif susto: gesto = C(-16, -10, 12, 14, '#FFFFFF', K, 5)+C(16, -10, 12, 14, '#FFFFFF', K, 5)+C(-16, -10, 3.5, 3.5, K)+C(16, -10, 3.5, 3.5, K)+C(0, 27, 11, 15, LABIO, K, 5)
    else: gesto = P('M-28 -18 L-8 -8 M28 -18 L8 -8', s=K, w=6)+C(-17, -5, 5, 5, K)+C(17, -5, 5, 5, K)+P('M-32 6 C-14 18 14 18 32 6 C28 38 -28 38 -32 6 Z', LABIO, K, 5)+P('M-23 14 C-10 21 10 21 23 14 C18 28 -18 28 -23 14 Z', '#FFFFFF')
    return G('', G('', cuerpo), G(f'translate({x} {y}) rotate({giro})', pelo, cara, G('', gesto)))

class Batman(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, ORO, ACERO
    inclina = 3
    movido = {'pensar': dict(fino=4), 'caminar': None}
    def reposo(self): return self.busto()

    # ---- la cabeza
    CASCO = 'M109 108 C106 86 110 68 120 54 C118 36 118 20 121 5 C132 17 142 31 149 45 C168 38 192 38 211 45 C218 31 228 17 239 5 C242 20 242 36 240 54 C250 68 254 86 251 108 C251 134 246 154 236 174 H124 C114 154 109 134 109 108 Z'
    def ojos(self, t, mira=(0, 0)):
        r = ''
        for s in (-1, 1):
            x, y = 180+mira[0]*.8, 108+mira[1]*.6; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
            if t == 'cerrado': r += P(f'M{q(17, 10)} Q{q(34, 12)} {q(52, -2)}', s=FILO, w=6); continue
            forma = {'calma': f'M{q(13, 9)} L{q(55, -14)} C{q(56, 8)} {q(36, 20)} {q(13, 9)} Z', 'furia': f'M{q(12, 13)} L{q(58, -14)} C{q(54, 2)} {q(38, 15)} {q(12, 13)} Z',
                'grande': f'M{q(13, 6)} L{q(54, -22)} C{q(62, 8)} {q(38, 26)} {q(20, 19)} C{q(15, 17)} {q(12, 12)} {q(13, 6)} Z'}['furia' if t == 'detective' else t]
            r += P(forma, AZUL if t == 'detective' else OJO, '#1B6E93' if t == 'detective' else K, 5)
        return r
    def boca(self, t):
        if t == 'dientes': return P('M156 158 C170 153 190 153 204 158 L201 171 C190 168 170 168 159 171 Z', '#FFFFFF', K, 5)+P('M170 156 V168 M180 155 V167 M190 156 V168', s=K, w=3)
        if t == 'o': return C(180, 164, 9, 8, '#5A2418', K, 5)
        if t == 'media': return P('M160 160 C172 156 190 156 201 159 L199 168 C188 171 172 171 162 169 Z', '#5A2418', K, 5)
        return P('M158 167 C170 159 190 159 202 167' if t == 'w' else 'M158 162 C172 164 190 163 203 157', s=K, w=6)
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False):
        cara = P('M129 137 C144 130 160 131 169 136 L180 148 L191 136 C200 131 216 130 231 137 C232 156 226 174 210 184 C200 190 160 190 150 184 C134 174 128 156 129 137 Z', PIEL, K, 6)
        return G('', P(self.CASCO, CAPUCHA, FILO, 7), P('M127 26 C127 38 128 48 131 58 M122 72 C119 80 118 86 119 94', s=PLIEGUE, w=7), P('M120 88 L170 112 L180 130 L190 112 L240 88', s=PLIEGUE, w=8), cara, P('M172 178 H188', s=SOMBRA, w=5), G('', self.boca(boca)), G('', self.ojos(ojo, mira)))

    # ---- medio cuerpo, agazapado en el borde de la barra
    def capa(self, abre=0):
        a = abre; ala = P(f'M180 158 C140 158 100 162 64 {176-a*.6:.0f} C44 {184-a:.0f} 28 {184-a:.0f} 9 {172-a*1.5:.0f} C18 {188-a:.0f} 19 204 14 220 H180 Z', CAPA, FILO, 7)+P(f'M126 168 C96 176 66 {190-a*.5:.0f} 52 216 M146 172 C126 182 106 198 98 216', s=PLIEGUE, w=8)
        return G('', ala, espejo(ala), P('M136 218 C138 192 156 180 180 180 C204 180 222 192 224 218 Z', TRAJE, FILO, 5), murcielago(180, 201, .62))
    def ala(self, lado):
        d = P('M150 164 C118 128 68 84 12 58 C18 84 16 104 6 120 C24 118 36 130 40 154 C52 142 72 150 80 176 C96 162 116 172 124 200 L160 206 Z', CAPA, FILO, 7)+P('M136 164 C96 128 56 102 18 84 M140 174 C108 156 80 144 48 142', s=PLIEGUE, w=8)
        return espejo(d) if lado > 0 else G('', d)
    def torso(self): return G('', P('M112 218 C112 184 140 166 180 166 C220 166 248 184 248 218 Z', TRAJE, FILO, 7), murcielago(180, 199, .8))
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', brazo(lado, (78, 184), (66, 184), 0, 'posada'))
    def palma(self, lado, alza, giro): y = 214-alza; return G(f'rotate({giro} {180+lado*122} 214)', brazo(lado, (58, y+48), (58, y), 0, 'abierta', (58, 232)))
    def busto(self, x=0, y=0, giro=0, izq=None, der=None, alas=False, abre=0, oscuro=False, ojo='calma', mira=(0, 0), **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano[, opciones]) en coordenadas de la izquierda.
        ``alas``: la capa abierta del todo; ``abre``: solo la levanta. ``oscuro``: a contraluz; solo se le ven los ojos."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v[:4], **(v[4] if len(v) > 4 else {})) if v else ''
        t = f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else ''
        d = G(f'translate({x*.4:g} {max(0, y)})' if x or y > 0 else '', self.ala(-1)+self.ala(1)+self.torso() if alas else self.capa(abre))+G(t, self.cabeza(ojo=ojo, mira=mira, **p))+b(-1, izq)+b(1, der)
        return apaga(d)+G(t, self.ojos(ojo, mira)) if oscuro else d
    def bat(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)
    def espalda(self): return G('', P(self.CASCO, CAPUCHA, FILO, 7), P('M180 52 V120 M127 26 C127 38 128 48 131 58 M122 72 C119 80 118 86 119 94', s=PLIEGUE, w=7), P('M150 132 C110 140 66 160 40 218 H320 C294 160 250 140 210 132 C192 142 168 142 150 132 Z', CAPA, FILO, 7), P('M150 148 C124 164 104 188 98 216 M180 152 V216 M210 148 C236 164 256 188 262 216', s=PLIEGUE, w=8))
    def posado(self, s=.56, abre=0, **p):
        """De cuerpo entero sobre la gárgola, con la capa en picos por delante de las rodillas."""
        a = abre; capa = lambda: P(f'M150 164 C100 172 40 {196-a} 2 {236-a*2} C30 {230-a} 44 240 52 262 C70 246 92 248 106 274 C124 252 152 254 180 284 C208 254 236 252 254 274 C268 248 290 246 308 262 C316 240 330 {230-a} 358 {236-a*2} C320 {196-a} 260 172 210 164 Z', CAPA, FILO, 10)+P('M140 180 C112 196 84 220 74 246 M160 186 C148 208 140 232 138 254 M220 180 C248 196 276 220 286 246 M200 186 C212 208 220 232 222 254', s=PLIEGUE, w=10)
        return G(f'translate({180-180*s:.1f} {178-284*s:.1f}) scale({s})', capa(), self.cabeza(**p))
    def colgado(self, x, baja=0, **p):
        """Boca abajo, como un murciélago, envuelto en la capa."""
        cuerpo = P('M-20 -52 C-46 -20 -54 18 -42 52 C-20 60 20 60 42 52 C54 18 46 -20 20 -52 Z', CAPA, FILO, 7)+P('M2 -40 C-10 -4 -10 34 0 50 M-28 2 C-34 20 -32 36 -28 48 M28 2 C34 20 32 36 28 48', s=PLIEGUE, w=7)+P('M-22 -58 H-4 V-38 H-22 Z M4 -58 H22 V-38 H4 Z', GUANTE, FILO, 5)
        return G(f'translate({x} {baja})', G('', capas('M0 -50 V-300', [(K, 10), (ACERO, 4)])), G('translate(0 60) rotate(180) scale(.7) translate(-180 -176)', self.cabeza(**p)), G('', cuerpo))

    # ---- estados
    def idle(self):                     # vigila a los lados; cae un rayo y, a contraluz, solo quedan los ojos
        q = self.bat
        return {1: q(top=0), 2: q(mira=(-9, 0), giro=-4), 3: q(mira=(9, 0), giro=4, ojo='furia'), 4: self.svg(rayo(304, 14), self.busto(oscuro=True, ojo='grande', abre=10)), 5: q(ojo='furia', abre=8, y=2), 6: q(ojo='cerrado', y=3)}
    def hablando(self):                 # lo justo y entre dientes; al final alza la capa y se le escapan dos murciélagos
        q = lambda *e, **p: self.busto(izq=(), der=(), **p)+''.join(e)
        return self.dichos(q(), q(boca='o'), q(boca='dientes'), q(boca='media', giro=-2), q(murcielago(66, 26, .5, giro=-16, borde=FILO), murcielago(298, 14, .42, giro=14, borde=FILO), ojo='furia', boca='dientes', abre=14, y=-5))
    def patas(self):                    # brazos con hombro: del gesto apoyado al de en alto
        q = lambda **p: self.busto(izq=(), der=(), **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 6)), q(ojo='detective', boca='dientes', mira=(0, 5)), alza(brazo, ((78, 184), (66, 184), 0, 'posada'), ((50, 164), (56, 106), -6, 'abierta'), self.apoyada))
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        alto, bajo = ((50, 164), (56, 106), -6, 'abierta'), ((60, 170), (62, 208), 180, 'abierta')
        q = lambda l, **p: self.svg(self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*3, y=4, **p), top=0, bajo=BAJO)
        return [q(-1, mira=(-5, 6)), q(1, ojo='detective', boca='dientes', mira=(5, 5))]
    def saludar(self):                  # se enciende la señal, y el murciélago del emblema resulta ser él
        bichos = lambda *l: ''.join(murcielago(x, y, .34, CAPUCHA, FILO, 11, g, sx) for x, y, g, sx in l)
        return [self.svg(senal(.6, False)), self.svg(senal()), self.svg(senal(.8, False), murcielago(180, 82, 2.5, K, FILO, 3)), self.svg(senal(.5, False), G('translate(0 -8)', self.busto(oscuro=True, alas=True, ojo='grande', izq=(), der=()))),
            self.bat(alas=True, ojo='furia', y=8, izq=(), der=()), self.bat(bichos((46, 60, -20, 1), (318, 44, 18, .7)), ojo='furia', abre=16, y=4), self.bat(bichos((30, 4, -24, .7), (336, -10, 20, 1)), ojo='furia', boca='lado', giro=-4, mira=(-4, 0), abre=6), self.bat(boca='lado', y=2)]
    def despedir(self):                 # da la vuelta y se va; queda en su gárgola, frente a la luna
        cielo = lambda *c: self.svg(luna(180, 56, 104), *c); bichos = murcielago(118, 14, .36, K, None, 5, -14)+murcielago(248, 2, .3, K, None, 5, 16, .8)
        return [self.bat(ojo='furia', boca='lado', giro=3), self.svg(G('translate(0 4)', self.espalda())), self.svg(luna(180, 150, 104), G('translate(36 86) scale(.8)', self.espalda())), cielo(gargola()),
            cielo(gargola(), G('translate(72 -34) scale(.6)', self.busto(oscuro=True, alas=True, ojo='furia', izq=(), der=()))), cielo(gargola(), self.posado(abre=26, ojo='furia')), cielo(bichos, gargola(), self.posado())]
    def pensar(self):                   # bucle: el batarang da la vuelta por detrás y lo caza sin mirarlo
        def q(i):
            f = i/8; a = math.tau*f+math.pi; caza = max(0, math.cos(math.tau*f))**6
            return self.svg(batarang(180+126*math.cos(a), 42+(60 if math.sin(a) > 0 else 54)*math.sin(a), -720*f, .8), self.busto(ojo='cerrado' if 3 <= int(i) % 8 < 5 else 'calma', y=3+2*math.sin(math.tau*f), izq=((42, 152), (54-4*caza, 104-6*caza), -8-14*caza, 'abierta')))
        return vuelta(q)
    def caricia(self):                  # una bomba de humo: la mano acaricia el aire y él ya cuelga boca abajo
        m = lambda x, y, g=0: G(f'translate({x} {y}) rotate({g})', mano(0, 0, '#FFD0A6', '#3E6E8E', K).replace('V-134', 'V-340'))      # la manga siempre igual, o anima.py la toma por otra
        return [self.bat(m(180, -14), mira=(0, -8), ojo='furia', y=6), self.svg(m(172, 20), nube([(70, 176, 42), (126, 128, 48), (190, 104, 54), (250, 134, 46), (298, 178, 40), (180, 178, 62)])), self.svg(m(140, 112, 5), nube([(40, 184, 24), (310, 178, 28), (276, 196, 20)], HUMO2)),
            self.svg(self.colgado(262, -8, ojo='calma'), m(120, 96, -5)), self.svg(self.colgado(262, 0, ojo='furia'), m(92, 40, -8)), self.bat(nube([(30, 196, 16), (332, 194, 18)], HUMO2), ojo='furia', boca='lado', abre=8)]

    # ---- planea: la capa hecha un ala delta, y él colgado debajo
    def planeo(self):
        vela = P('M146 -60 C96 -120 -40 -130 -158 -74 C-146 -56 -144 -40 -152 -20 C-126 -34 -102 -28 -88 -2 C-72 -24 -44 -22 -30 6 C-12 -14 20 -14 40 4 C76 0 118 -26 146 -60 Z', CAPA, FILO, 7)+P('M120 -62 C50 -96 -60 -90 -136 -54 M70 -62 C30 -70 -36 -60 -78 -20 M60 -46 C40 -48 8 -38 -18 -12', s=PLIEGUE, w=8)
        pierna = lambda y: capas(f'M-50 {y} L-92 {y+8} L-128 {y+4}', [(FILO, 28), (TRAJE, 18)])+capas(f'M-108 {y+6} L-146 {y+2}', [(FILO, 31), (GUANTE, 20)])
        brazo_ = capas('M44 6 L112 0 L138 -50', [(FILO, 28), (TRAJE, 18)])+capas('M118 -10 L138 -50', [(FILO, 31), (GUANTE, 21)])+C(141, -56, 14, 13, GUANTE, FILO, 6)
        torso = P('M58 -8 C24 -20 -30 -14 -62 8 C-54 34 24 40 60 22 Z', TRAJE, FILO, 7)+P('M-52 2 L-40 30', s=K, w=17)+P('M-51 4 L-41 28', s=ORO, w=9)
        bicho = lambda x, y, s, fase: Pieza(murcielago(x, y, s, CAPUCHA, FILO, 10), eje=(x, y), sy=lambda f: .85+.3*onda(f, 3, fase), x=lambda f: 12*onda(f, 1, fase), y=lambda f: 8*onda(f, 1, fase+.3))
        return [bicho(52, 160, .42, 0), bicho(110, 188, .34, .4), bicho(44, 8, .36, .7),
            grupo(Pieza(pierna(8), eje=(-50, 8), giro=lambda f: 4*onda(f, 1, .55)), Pieza(vela, eje=(60, -20), sy=lambda f: 1+.07*onda(f, 2), giro=lambda f: 2.5*onda(f, 1, .1)), Pieza(pierna(20), eje=(-50, 20), giro=lambda f: 4*onda(f, 1, .3)), Pieza(brazo_, eje=(44, 6), giro=lambda f: 2.5*onda(f, 1, .1)), Pieza(torso),
                Pieza(G('translate(82 0) rotate(8) scale(.6) translate(-180 -112)', self.cabeza(ojo='furia', mira=(6, 0)))), eje=(0, 0), x=188, y=lambda f: 126+7*onda(f, 1, .5), giro=lambda f: 3*onda(f, 1, .25))]
    def fluido(self): return super().fluido() | {'caminar': (self.planeo(), 960, 48, 0, 0)}
    def caminar(self): return [self.svg(foto(self.planeo(), i/8)) for i in range(8)]
    def transformar(self):              # dispara el gancho, sale tirado hacia arriba y baja planeando
        gancho = lambda x, y: capas(f'M{x} {y} V-300', [(K, 10), (ACERO, 4)])
        sube = G('translate(180 -40)', capas('M-20 60 L-26 104 M20 60 L28 96', [(FILO, 34), (TRAJE, 24)])+capas('M-24 92 L-28 124 M26 86 L32 116', [(FILO, 37), (GUANTE, 26)]), P('M-34 -40 C-66 0 -84 44 -96 92 C-76 78 -58 82 -48 104 C-34 82 -14 84 0 110 C14 84 34 82 48 104 C58 82 76 78 96 92 C84 44 66 0 34 -40 Z', CAPA, FILO, 7), P('M-20 -20 C-40 20 -48 50 -48 76 M20 -20 C40 20 48 50 48 76 M0 -20 V80', s=PLIEGUE, w=8))
        return [self.svg(gancho(306, 60), self.busto(ojo='furia', mira=(5, -7), giro=4, y=6, der=((42, 140), (54, 82), 0, 'puno'))), self.svg(sube, nube([(120, 196, 18), (160, 200, 24), (212, 198, 22), (250, 202, 14)], HUMO2)), self.svg(G('translate(0 -16) rotate(8 180 100)', foto(self.planeo(), 0)))]
    def bailar(self):                   # un golpe por compás al Joker, con su onomatopeya; al cuarto le basta con abrir la capa
        guardia = ((60, 170), (104, 158), 14, 'puno'); el = lambda **p: G('translate(-4 45) scale(.78)', self.busto(ojo='furia', **p))
        def q(i):
            if i % 2: return self.svg(joker(292, 104, (-8, 8)[i//2 % 2]), el(izq=guardia, der=guardia, y=9, x=-6))
            if i == 6: return self.svg(joker(298, 146, 6, susto=True), G('translate(-6 40) scale(.8)', self.busto(ojo='grande', boca='dientes', alas=True, y=-10, izq=(), der=())), golpe(266, 2, 'BU!', MORADO))
            a, b, j, g = [(guardia, ((36, 156), (12, 122), -70, 'puno', dict(s=1.35)), (290, 106, 20), (246, 2, 'POW', ROJO)), (guardia, ((26, 166), (22, 100), 6, 'puno', dict(s=1.35)), (296, 40, -14), (172, 2, 'ZAS', '#2F7BE0')),
                (guardia, ((58, 150), (46, 104), 20, 'abierta'), (290, 116, 22), (244, 2, 'BAM', '#F08A2C'))][i//2]
            return self.svg(joker(*j, dado=True), el(x=8, giro=(6, -4, 6)[i//2], y=(0, -6, 0)[i//2], izq=a, der=b), batarang(276, 68, 20, .72) if i == 4 else '', golpe(*g))
        return [q(i) for i in range(8)]

def apaga(d):
    """El mismo dibujo a contraluz: una masa negra con el filo justo para que se vea en la barra oscura."""
    return re.sub(r'(fill|stroke)="(#[0-9A-Fa-f]{6})"', lambda m: f'{m[1]}="{FILO if m[2] == FILO else K}"', d)

if __name__ == '__main__': Batman.principal()
