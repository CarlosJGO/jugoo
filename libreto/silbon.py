"""Dibuja los estados del Silbón: python3 libreto/silbon.py shell/assets/cat/keyboard/silbon [estado…]

El espanto de los llanos: un penitente altísimo que carga los huesos de su padre. Sin original en SVG: se dibuja todo,
también idle/1 y teclear, a partir de una ilustración.
Idea: si lo oyes cerca, está lejos; si lo oyes lejos, ya lo tienes encima. El tamaño de sus notas va siempre al revés que
la distancia. No sonríe nunca, y solo le cambia la cara el ladrido de un perro.
El filo es la luz de su imagen: noche morada a la izquierda y atardecer a la derecha.
"""
import math
from gatolib import alza, capas_patas, aplasta, dentro, entre, foto, grupo, mano, onda, tramo, vuelta, Pieza, BAJO, C, G, Gato, P, capas, espejo

K, FILO, NOCHE, OCASO = '#150E18', 'url(#filo)', '#8C74B8', '#FF9A52'
FIELTRO, FIELTRO2, CINTA, MARCA = '#4B3A3E', '#64504F', '#1B1218', '#D9CFC6'
PIEL, SOMBRA, LUZ, HUECO = '#918B97', '#6B6573', '#ABA5B0', '#0D090F'
PELO, CAMISA, CAMISA2, PANTALON, CUERO = '#2C2129', '#CBC4CC', '#9A929E', '#A89C96', '#7A4A33'
SACO, SACO2, HUESO, HUESO2, BRILLO = '#A17C4F', '#775735', '#EFE6CF', '#BFB093', '#FFFDF4'
CIELO = ('#30255C', '#6B3476', '#B8475F', '#EF7B3F', '#FFC965')
PERRO, PERRO2 = '#C68A50', '#8E5C33'

# ---- cosas
def silbo(x, y, s=1, c=BRILLO, giro=0):
    """Una nota de su silbido. Grande: está lejos. Chica: está encima."""
    d = 'M0 0 V-34 C10 -30 18 -26 16 -12'
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f}) scale({s:.2f})', capas(d, [(K, 15)]), C(-8, 2, 11, 9, c, K, 5), P(d, s=c, w=6))
def hueso(x, y, giro=0, s=1, largo=44):
    h = largo/2; d = f'M0 {-h} V{h}'; b = [(-5, -h-3), (5, -h-3), (-5, h+3), (5, h+3)]
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.1f}) scale({s:g})', P(d, s=K, w=18), ''.join(C(a, c, 7, 7, HUESO, K, 5) for a, c in b), P(d, s=HUESO, w=9), ''.join(C(a, c, 5.5, 5.5, HUESO) for a, c in b), P(f'M3 {-h+6} V{h-8}', s=HUESO2, w=3))
def quijada(): return G('', P('M-21 12 C-22 34 -12 40 0 40 C12 40 22 34 21 12 Z', HUESO2, K, 5), P('M-11 14 V24 M0 14 V25 M11 14 V24', s=K, w=3.5))
def craneo(): return G('', P('M-24 18 C-40 8 -42 -40 0 -42 C42 -40 40 8 24 18 L22 26 H-22 Z', HUESO, K, 6), P('M-30 -20 C-26 -32 -14 -36 -4 -36', s='#FFFBEF', w=5), P('M-27 -14 C-20 -20 -8 -14 -5 -5 C-6 6 -24 8 -27 -2 Z M27 -14 C20 -20 8 -14 5 -5 C6 6 24 8 27 -2 Z', HUECO, HUECO, 2), P('M0 4 L-5 13 H5 Z', HUECO), P('M-11 18 V25 M0 18 V25 M11 18 V25', s=K, w=3.5), P('M10 -40 L4 -28 L12 -22', s=HUESO2, w=3.5))
def padre(x, y, s=1, abre=0, giro=0, muerde=False):
    """La calavera de su padre; ``abre``: cuánto baja la quijada."""
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.1f}) scale({s:g})', G(f'translate(0 {abre:.1f})', quijada()), craneo(), hueso(-2, 25, 84, .95, 50) if muerde else '')
def costal(v=0):
    """El saco a la espalda, con los huesos asomando."""
    return G(f'rotate({v} 60 207)', hueso(34, 126, -24, .9), hueso(62, 118, 6, .9), hueso(84, 128, 30, .8),
        P('M8 216 C-2 178 8 152 32 138 C48 130 74 130 90 140 C112 156 114 186 108 216 Z', SACO, K, 7), P('M26 146 C44 154 74 154 94 146', s=SACO2, w=7), P('M24 172 C22 184 24 196 28 206 M50 166 L62 178 M62 166 L50 178', s=SACO2, w=5))
def tajo(x, y, c=MARCA, h=13, w=5): return P(f'M{x} {y} l1 {h}', s=c, w=w)

# ---- manos: la muñeca en 0,0 y los dedos hacia arriba, larguísimos
CARA = 'M126 88 C122 114 124 136 134 150 C142 164 152 182 164 188 C174 192 186 192 196 188 C208 182 218 164 226 150 C236 136 238 114 234 88 Z'
DEDOS = 'M-10 -14 L-20 -34 L-24 -58 M-4 -18 L-8 -42 L-8 -70 M5 -18 L9 -42 L10 -68 M12 -14 L22 -32 L28 -54 M10 -4 L26 -12 L36 -26'
def abierta(): return G('', P(DEDOS, s=K, w=15), P('M-9 4 L-14 -14 C-8 -24 10 -24 15 -12 L9 4 Z', PIEL, K, 7), P(DEDOS, s=PIEL, w=7.5), P('M-8 0 L-11 -13 C-6 -20 8 -20 12 -11 L8 0 Z', PIEL), P('M-5 -14 L-3 -4 M3 -15 L3 -5', s=SOMBRA, w=3))
ARANA = 'M-6 4 L-18 -13 L-29 21 M-2 0 L-7 -20 L-11 22 M4 0 L8 -20 L9 22 M8 4 L20 -13 L28 21'
def arana():                                # apoyada: las falanges en alto, como patas de araña
    return G('', P(ARANA, s=K, w=15), C(1, 4, 13, 10, PIEL, K, 6), P(ARANA, s=PIEL, w=7.5), C(1, 3, 10, 7, PIEL), P('M-18 -13 h.1 M-7 -20 h.1 M8 -20 h.1 M20 -13 h.1', s=LUZ, w=8))
def dedo():                                 # uno solo, con la uña fuera y los demás recogidos
    return G('', P('M-1 -12 L2 -40 L0 -66', s=K, w=16), P('M-14 4 C-20 -14 -14 -24 0 -24 C14 -24 20 -14 14 4 Z', PIEL, K, 6), P('M-1 -12 L2 -40 L0 -62', s=PIEL, w=8), P('M-3 -60 L0 -78 L5 -60 Z', HUESO, K, 4), P('M-8 -20 V-8 M7 -20 V-8', s=SOMBRA, w=3.5))
MANOS = {'abierta': abierta, 'arana': arana, 'dedo': dedo}
def brazo(lado, codo, muneca, giro=0, m='abierta', hombro=(108, 204)):
    """Coordenadas del lado izquierdo; el derecho es su espejo. Manga rota hasta el codo y antebrazo de hueso y piel."""
    (a, b), (c, d), (e, f) = hombro, codo, muneca; x, y = a+(c-a)*.86, b+(d-b)*.86
    s = P(f'M{x:.0f} {y:.0f} L{c} {d} L{e} {f}', s=K, w=20)+P(f'M{x:.0f} {y:.0f} L{c} {d} L{e} {f}', s=PIEL, w=11)+capas(f'M{a} {b} L{x:.0f} {y:.0f}', [(K, 34), (CAMISA, 24)])+G(f'translate({e} {f}) rotate({giro})', MANOS[m]())
    return G('', espejo(s) if lado > 0 else s)
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``): la mano larga con sus propias uñas."""
    d = 'M-15 -26 L-28 -62 L-38 -100 M-6 -34 L-11 -78 L-14 -122 M7 -34 L12 -78 L14 -122 M16 -26 L30 -60 L39 -98 M17 -6 L36 -20 L48 -42'
    una = lambda a, b, g: G(f'translate({a} {b}) rotate({g})', P('M-7 4 C-7 -10 -3 -20 2 -30 C7 -18 8 -8 7 4 Z', HUESO, K, 5))
    unas = una(-39, -104, -12)+una(-14, -126, -2)+una(14, -126, 2)+una(40, -102, 12)
    return G(f'translate({x} {y})', P('M0 0 V300', s=K, w=48), P('M0 0 V300', s=PIEL, w=34), P('M-6 30 V240 M8 20 V240', s=SOMBRA, w=4), P(d, s=K, w=25), P('M-18 14 L-24 -24 C-14 -44 16 -44 25 -22 L18 14 Z', PIEL, K, 8), P(d, s=PIEL, w=14), P('M-15 24 L-19 -22 C-10 -36 12 -36 20 -20 L15 24 Z', PIEL),
        P('M-9 -28 L-5 -6 M7 -28 L5 -6 M-34 -62 L-22 -64 M-17 -78 H-6 M6 -78 H18 M24 -58 L36 -62', s=SOMBRA, w=4), unas, P('M-34 880 V196 L-22 212 L-12 188 L0 210 L12 190 L22 212 L34 194 V880 Z', CAMISA, K, 8), P('M18 240 V860', s=CAMISA2, w=8))

# ---- el llano al atardecer
def cardo(x, h, giro=0):                    # las plantas de detrás en su imagen
    r = ''.join(f'M0 {-h} L{h*.34*math.sin(a):.1f} {-h-h*.34*math.cos(a):.1f} ' for a in (-1.5, -.9, -.3, .3, .9, 1.5)); b = ''.join(C(h*.36*math.sin(a), -h-h*.36*math.cos(a), h*.07, h*.05, K) for a in (-1.5, -.9, -.3, .3, .9, 1.5))
    return G(f'translate({x} 207) rotate({giro})', P(f'M0 0 V{-h} '+r, s=K, w=4), b)
def cielo(baja=0, s=1):
    d = lambda r: f'M{180-r} 210 A{r} {r} 0 0 1 {180+r} 210 Z'
    return G(f'translate(180 {210+baja:.0f}) scale({s:g}) translate(-180 -210)', ''.join(P(d(r), c) for r, c in zip((166, 138, 108, 78, 46), CIELO)), cardo(66, 62, -8), cardo(92, 40, 4), cardo(296, 70, 7), cardo(268, 38, -5))
def bulto(x, y, s, ojos=0):
    """Él a contraluz, con los pies en (x, y)."""
    return G(f'translate({x} {y}) scale({s:g})', P('M-7 0 L-6 -46 L-10 -88 C-8 -98 8 -98 10 -88 L6 -46 L7 0 H2 L0 -44 L-2 0 Z', K, K, 3), P('M-8 -84 C-30 -86 -34 -52 -20 -46 C-12 -44 -8 -60 -8 -84 Z', K, K, 3), P('M-9 -110 L-7 -92 H7 L9 -110 Z', K, K, 3), P('M-32 -110 C-16 -118 16 -118 32 -111 C16 -102 -16 -102 -32 -110 Z M-14 -112 C-15 -132 -8 -134 0 -132 C8 -134 15 -132 14 -112 Z', K, K, 3), C(-4, -101, 1.8, 1.8, BRILLO)+C(4, -101, 1.8, 1.8, BRILLO) if ojos else '')

class Silbon(Gato):
    defs = f'<defs><linearGradient id="filo" gradientUnits="userSpaceOnUse" x1="60" y1="0" x2="290" y2="0"><stop offset="0" stop-color="{NOCHE}"/><stop offset="1" stop-color="{OCASO}"/></linearGradient></defs>'
    marco, cx, borde, color1, color2 = '', 180, K, BRILLO, OCASO
    movido = {'pensar': dict(fino=4)}
    def reposo(self): return self.busto()

    # ---- la cabeza
    def ojos(self, t, mira):
        r = ''; m, n = mira
        for s in (-1, 1):
            x, y = 180+s*28, 124; q = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'
            r += P(f'M{q(-22, 3)} C{q(-14, -17)} {q(12, -18)} {q(25, 1)} C{q(14, 18)} {q(-12, 18)} {q(-22, 3)} Z', HUECO, HUECO, 4)
            if t == 'cerrado': r += P(f'M{q(-14, 3)} C{q(-6, 9)} {q(8, 9)} {q(16, 3)}', s=SOMBRA, w=5)
            elif t == 'calma': r += G('', P(f'M{x-10+m} {y-1+n} H{x+10+m} C{x+9+m} {y+11+n} {x-9+m} {y+11+n} {x-10+m} {y-1+n} Z', BRILLO), C(x+m, y+1+n, 4, 4, HUECO))
            elif t == 'abierto': r += G('', C(x+m, y+n, 10, 10, BRILLO), C(x+m*1.3, y+n*1.3, 4, 4, HUECO))
            elif t == 'brasa': r += G('', C(x+m, y+n, 11, 10, BRILLO, OCASO, 4))
            else: r += G('', C(x+m, y+n, 16, 16, BRILLO, HUECO, 4), C(x+m, y+n, 3.5, 3.5, HUECO))
        return r
    def boca(self, t):
        if t == 'w': return P('M150 165 C158 154 202 154 210 165', s=K, w=6)+P('M166 171 C174 168 186 168 194 171', s=SOMBRA, w=5)
        if t in ('silba', 'silba2'): r = 7 if t == 'silba' else 9; return P('M147 150 C153 156 155 164 152 172 M213 150 C207 156 205 164 208 172 M165 153 L170 157 M195 153 L190 157 M165 171 L170 167 M195 171 L190 167', s=SOMBRA, w=5)+C(180, 162, r+4, r+3, SOMBRA)+C(180, 162, r, r, HUECO)
        if t == 'abierta': return P('M160 175 C158 150 202 150 200 175 C190 170 170 170 160 175 Z', HUECO, K, 5)
        return P('M154 158 C164 151 196 151 206 158 L202 178 C194 184 166 184 158 178 Z', HUECO, K, 5)+P('M164 157 V163 M174 155 V162 M186 155 V162 M196 157 V163', s=HUESO, w=6)
    def pelo(self, v=0):
        mecha = lambda x, h, w, g: G(f'rotate({v*g:.1f} {x} 92)', capas(f'M{x} 92 L{x-1} {92+h}', [(FILO, w+7), (K, w+2), (PELO, w-2)]))
        return mecha(116, 92, 12, 4)+mecha(244, 92, 12, 4)+mecha(127, 106, 12, 3)+mecha(233, 106, 12, 3)
    def sombrero(self, marca=0):
        """``marca``: la raya nueva, de 0 a 1."""
        ala = 'M26 72 C62 62 118 58 180 58 C242 58 298 58 334 70 C308 93 246 101 180 101 C114 101 52 95 26 72 Z'; copa = 'M112 70 C108 38 114 15 148 11 C162 9 170 15 182 15 C194 15 202 9 214 12 C246 17 252 40 248 70 C222 80 138 80 112 70 Z'
        return G('', P(ala, s=FILO, w=11), P(ala, FIELTRO, K, 3), P('M48 76 C90 89 140 93 180 93 C220 93 270 88 312 75', s='#372A2F', w=7), P(copa, s=FILO, w=11), P(copa, FIELTRO, K, 3), P('M124 38 C126 27 134 21 148 20', s=FIELTRO2, w=8), P('M160 17 C170 25 192 25 202 17', s='#372A2F', w=5),
            P('M113 58 C150 68 210 68 247 58 L248 70 C222 80 138 80 112 70 Z', CINTA), ''.join(tajo(186+i*11, y) for y in (23, 42) for i in range(5)), G(f'translate(172 30) scale({max(marca, .01):g})', P('M-2 -9 L3 17', s=K, w=14), P('M-2 -9 L3 17', s=OCASO, w=8)) if marca else '')
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), pelo=0, ala=(0, 0), marca=0):
        """``ala``: cuánto se levanta y se ladea el sombrero."""
        orejas = P('M122 96 C122 56 238 56 238 96 Z', PELO, K, 6)+C(121, 126, 9, 14, SOMBRA, K, 5)+C(239, 126, 9, 14, SOMBRA, K, 5)
        cara = P(CARA, PIEL, K, 6)
        luz = P('M129 92 C126 114 128 132 134 142 C150 134 166 138 172 130 L172 92 Z M231 92 C234 114 232 132 226 142 C210 134 194 138 188 130 L188 92 Z', SOMBRA)+P('M172 104 H188 L190 143 H170 Z', LUZ)+P('M137 151 C146 151 149 157 151 171 M223 151 C214 151 211 157 209 171', s=SOMBRA, w=7)
        nariz = P('M171 145 h.1 M189 145 h.1', s=HUECO, w=7)+P('M166 140 C166 132 170 128 172 122 M194 140 C194 132 190 128 188 122', s=SOMBRA, w=4)
        barba = P('M168 180 V186 M176 182 V188 M184 182 V188 M192 180 V186', s=HUECO, w=3)
        cinta = P('M124 96 C128 144 146 180 180 197 C214 180 232 144 236 96', s=K, w=5)
        sombra = P('M127 88 H233 V104 C200 110 160 110 127 104 Z', '#3A333F')
        sombrero = G(f'translate(0 {-ala[0]}) rotate({ala[1]} 180 80)', self.sombrero(marca))
        return G('', G('', self.pelo(pelo)), orejas, cara, luz, sombra, G('', self.ojos(ojo, mira)), nariz, G('', self.boca(boca)), barba, cinta, C(180, 197, 7, 7, CUERO, K, 4), sombrero)

    # ---- medio cuerpo tras la barra
    def cuerpo(self): return G('', P('M80 216 C82 196 108 188 144 184 H216 C252 188 278 196 280 216 Z', CAMISA, K, 7), P('M156 170 H204 L214 186 L194 216 H166 L146 186 Z', PIEL, K, 5), P('M164 176 L170 204 M196 176 L190 204', s=SOMBRA, w=7), P('M144 184 L166 216 M216 184 L194 216', s=CAMISA2, w=8), P('M104 200 L98 214 M256 200 L262 214', s=CAMISA2, w=6))
    def apoyada(self, lado, alza=0): return brazo(lado, (68, 190), (50, 184-alza), 0, 'arana')
    def busto(self, x=0, y=0, giro=0, s=1, izq=None, der=None, saco=0, **p):
        """``izq``/``der``: None = apoyada, () = sin brazo, o (codo, muñeca, giro, mano) en coordenadas de la izquierda. ``s``: lo cerca que está."""
        b = lambda l, v: self.apoyada(l) if v is None else brazo(l, *v) if v else ''
        return G('', G('', costal(saco)) if saco is not None else '', G(f'translate(180 207) scale({s:g}) translate(-180 -207)', G(f'translate({x*.5:g} {max(0, y*.7):g})', self.cuerpo()), G(f'translate({x} {y}) rotate({giro} 180 190)', self.cabeza(**p))))+b(-1, izq)+b(1, der)
    def cuadro_(self, *encima, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima, top=top)

    # ---- estados
    def idle(self):                     # silba: las notas se van haciendo chicas y él, a la vez, está más cerca
        q = self.cuadro_
        return {1: q(top=0), 2: q(ojo='cerrado', y=6, pelo=.5), 3: q(silbo(56, 34, 1.5), boca='silba2', ojo='cerrado', y=3, s=.95, pelo=1), 4: q(silbo(40, 10, 1), silbo(76, 32, .8), boca='silba', y=0, s=1, pelo=-1), 5: q(silbo(50, 0, .45), boca='silba', ojo='brasa', s=1.08, pelo=1), 6: q(ojo='brasa', s=1.1, pelo=-.6), 7: q(pelo=.4, s=1.02)}
    def hablando(self):                 # habla silbando: nota grande y él lejos, nota chica y él encima
        q = lambda *a, **p: self.busto(izq=(), der=(), **p)+''.join(a); n = lambda s: silbo(58, 30, s, giro=-6)+silbo(312, 24, s*.9, OCASO, 6)
        return self.dichos(q(), q(n(1.45), boca='silba2', s=.92), q(n(1.05), boca='silba', s=.96), q(n(.7), boca='abierta', s=1), q(n(.9), boca='silba2', s=.98), q(silbo(54, 6, .4), boca='silba', ojo='brasa', s=1.12))
    def patas(self):
        q = lambda *a, **p: self.busto(izq=(), der=(), **p)+''.join(a)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(mira=(0, 3)), q(ojo='brasa', boca='silba'), alza(brazo, ((68, 190), (50, 184), 0, 'arana'), ((54, 168), (46, 112), -6, 'abierta'), self.apoyada))
    def teclear(self):                  # de respaldo
        alto, bajo = ((54, 168), (46, 112), -6, 'abierta'), ((64, 184), (50, 206), 0, 'arana')
        q = lambda l, **p: self.svg(self.busto(izq=bajo if l < 0 else alto, der=bajo if l > 0 else alto, giro=l*2, **p), top=0, bajo=BAJO)
        return [q(-1, mira=(-4, 3)), q(1, ojo='brasa', boca='silba')]
    def saludar(self):                  # suena fuerte y es una figurita al fondo; se calla, y está encima
        return [self.svg(cielo(), silbo(120, 60, 2.1)), self.svg(cielo(), bulto(180, 207, .5), silbo(112, 50, 2.1)), self.svg(cielo(), bulto(184, 207, .72), silbo(108, 30, 1.3)), self.svg(cielo(), bulto(178, 209, 1.05, 1), silbo(116, 20, .7)),
            self.svg(cielo()), self.cuadro_(atras=cielo(), ojo='brasa', s=1.12, izq=(), der=(), pelo=1), self.cuadro_(atras=cielo(70), ojo='brasa', s=1.05, pelo=-1), self.cuadro_(atras=cielo(200))]
    def despedir(self):                 # un perro, lo único que teme; queda el sombrero, y la nota es muy chica
        def can(x, y, g=0): return G(f'translate({x} {y}) rotate({g}) scale(1.1)', P('M62 90 C64 40 58 -4 34 -26 C16 -40 -10 -36 -22 -20 L-58 -14 C-70 -12 -70 6 -58 8 L-26 12 L-50 26 C-56 36 -48 44 -38 42 L-6 38 C-2 52 -6 70 -10 90 Z', PERRO, K, 7), P('M-24 14 L-48 28 C-50 36 -44 38 -38 36 L-12 30 Z', '#7C2430'), P('M-54 9 L-49 20 L-43 10 M-36 12 L-32 20 L-27 13 M-46 30 L-41 19 L-36 28', HUESO, K, 3),
            P('M16 -34 C28 -60 48 -52 56 -30 C62 -8 54 16 44 18 C32 10 26 -10 16 -34 Z', PERRO2, K, 6), C(-62, -9, 8, 7, K), C(-10, -16, 5, 6, K), P('M-22 -28 L-4 -24', s=K, w=5), P('M-8 48 C10 60 38 62 62 54', s=K, w=17), P('M-8 48 C10 60 38 62 62 54', s='#B8475F', w=9))
        gua = G('', *[P('M218 104 L200 92 M212 130 H190 M220 160 L202 172', s=c, w=w) for c, w in ((K, 16), (OCASO, 8))])
        solo = lambda x, y, g, *b: G(f'translate({x} {y}) rotate({g}) translate(-180 -74)', *b, self.sombrero())
        ojitos = G('', self.pelo())+P(CARA, HUECO, K, 6)+C(153, 121, 10, 9, BRILLO, OCASO, 4)+C(207, 121, 10, 9, BRILLO, OCASO, 4)
        manos = ((58, 168), (44, 120), -16, 'abierta')
        return [self.cuadro_(silbo(60, 30, .6), boca='silba'), self.svg(self.busto(x=-14, y=-6, giro=-5, ojo='miedo', mira=(3, 0), boca='grito', ala=(16, -6), izq=manos, der=(), pelo=1), can(300, 134)),
            self.svg(G('translate(-52 56) rotate(-9 180 200)', self.busto(ojo='miedo', mira=(5, 0), boca='grito', ala=(50, 10), izq=(), der=(), saco=None, pelo=2)), hueso(190, -30, 70), hueso(236, 0, -30), hueso(268, 34, 40), can(300, 128, -5), gua),
            self.svg(solo(170, 60, 24), hueso(60, 60, 70), hueso(96, 130, -20), hueso(38, 160, 30), can(312, 140)), self.svg(solo(176, 168, -4), hueso(44, 194, 84), hueso(312, 196, -80), silbo(80, 60, 1.9)),
            self.svg(solo(180, 168, 0), hueso(44, 194, 84), hueso(312, 196, -80), silbo(80, 50, 1.1)), self.svg(solo(180, 126, 0, ojitos), hueso(40, 194, 84), hueso(320, 196, -80), silbo(84, 40, .5))]
    def pensar(self):                   # bucle: cuenta los huesos a silbidos; siempre falta el que muerde la calavera
        sitios = (28, 72, 116, 160, 212)
        def q(i):
            i %= 8; alto = lambda j: max(0, 1-abs(i-j-.5)*1.25); lejos = max(0, 1-abs(i-6)/1.9); u = min(i, 5.2)/5.2 if i < 6 else max(0, 1-(i-6)/2)
            h = ''.join(hueso(x, 188-26*math.sin(math.pi/2*alto(j)), 0, 1.05, 34-3*j) for j, x in enumerate(sitios[:4]))
            d = 'M0 -11 V11 M-5 -15 h.1 M5 -15 h.1 M-5 15 h.1 M5 15 h.1'; falta = G(f'translate({sitios[4]} 188)', P(d, s=K, w=24), P(d, s=OCASO, w=17), P(d, s='#3A2430', w=9))
            return self.svg(self.busto(y=-12, x=-6+12*u, giro=-3+6*u, izq=(), der=(), saco=None, ojo='brasa' if 5 <= i < 7 else 'calma', mira=(round(-7+14*u), 4), boca='silba' if i < 4 else 'w', pelo=math.sin(math.tau*i/8)), h, falta, padre(298, 150+5*lejos*math.sin(math.tau*i) , 1.2, 0 if not lejos else 9*lejos*abs(math.sin(math.tau*i)), 8*lejos*math.sin(math.tau*i), True))
        return vuelta(q)
    def caricia(self):                  # nadie lo toca: se queda tieso, te mira y te apunta en la cuenta
        m = lambda x, y, g=0: mano(x, y, borde=K, manga='#3F6F8F', giro=g); raya = lambda x=0: ((74, 146), (136+x, 90+2*x), 25, 'dedo', (84, 214))
        return [self.cuadro_(m(140, -26), mira=(0, 0)), self.cuadro_(m(140, 14), y=6, mira=(-5, -4), ojo='abierto'), self.cuadro_(m(140, 14), y=6, ojo='brasa'), self.cuadro_(m(120, -44, 14), izq=raya(), ojo='brasa', giro=2), self.cuadro_(izq=raya(6), ojo='brasa', marca=1, giro=4, pelo=1), self.cuadro_(ojo='brasa', marca=1, s=1.08, pelo=-.6)]

    # ---- de cuerpo entero, por piezas
    def cabecita(self, x, y, s, **p): return G(f'translate({x} {y}) scale({s:g}) translate(-180 -190)', self.cabeza(**p))
    @staticmethod
    def miembro(raiz, a, b, punta, dobla, dib, fin, mueve=(0, 0), rumbo=0):
        """Dos huesos que cuelgan de ``raiz`` y llegan adonde diga ``punta(f)``. ``dib``: (dibujo de arriba, de abajo) hacia abajo desde 0,0; ``rumbo(f)``: giro del final."""
        v = lambda g, f: g(f) if callable(g) else g; (X, Y) = raiz
        def angulos(f):
            x, y = punta(f); x -= X+v(mueve[0], f); y -= Y+v(mueve[1], f); d = min(math.hypot(x, y), a+b-.4); fi = math.atan2(x, y)
            s = fi+dobla*math.acos(max(-1, min(1, (a*a+d*d-b*b)/(2*a*d)))); c = fi-dobla*math.acos(max(-1, min(1, (b*b+d*d-a*a)/(2*b*d)))); return math.degrees(s), math.degrees(c)
        en = lambda d, y: G(f'translate({X} {y})', d)
        pie = Pieza(en(fin, Y+a+b), eje=(X, Y+a+b), giro=lambda f: v(rumbo, f)+angulos(f)[1])
        abajo = Pieza('', Pieza(en(dib[1], Y+a)), pie, eje=(X, Y+a), giro=lambda f: angulos(f)[0]-angulos(f)[1])
        return Pieza('', abajo, Pieza(en(dib[0], Y)), eje=(X, Y), giro=lambda f: -angulos(f)[0], x=mueve[0], y=mueve[1])
    @staticmethod
    def tubo(h, c, w, roto=False): return P(f'M0 0 V{h}', s=K, w=w+8)+P(f'M0 0 V{h}', s=c, w=w)
    def paso(self):                     # más alto que las palmas, a zancadas por encima de las casas
        T, S, A = 64, 64, 50; cad = lambda f: -3*math.cos(math.tau*2*f)
        def pie(fase):
            def p(f):
                u = (f+fase) % 1
                if u < .5: return 176+A-4*A*u, 197
                t = (u-.5)*2; return 176-A+2*A*(t*t*(3-2*t)), 197-46*math.sin(math.pi*t)
            return p
        def rumbo(fase): return lambda f: 0 if (u := (f+fase) % 1) < .5 else 28*math.sin(math.tau*(u-.5)*2)
        alpargata = P('M-9 -7 H6 C16 -4 24 0 24 9 H-10 Z', CUERO, K, 5); muslo, canilla = self.tubo(T, PANTALON, 13), self.tubo(S-6, PIEL, 7)+self.tubo(S*.45, PANTALON, 12)
        pierna = lambda fase: self.miembro((176, 76), T, S, pie(fase), 1, (muslo, canilla), alpargata, (0, cad), rumbo(fase))
        palma = P('M0 0 C3 -16 1 -30 0 -42', s=K, w=11)+P('M0 0 C3 -16 1 -30 0 -42', s='#8A6748', w=5)+capas('M0 -42 C-10 -56 -22 -54 -28 -42 M0 -42 C-6 -62 -14 -66 -22 -64 M0 -42 C10 -56 22 -54 28 -42 M0 -42 C6 -62 14 -66 22 -64', [(K, 13), ('#5E8A5A', 7)])
        rancho = P('M-20 0 V-20 H20 V0 Z', '#C9A67A', K, 5)+P('M-28 -18 L0 -38 L28 -18 Z', '#8A6748', K, 5)+P('M-6 0 V-13 H6 V0 Z', '#FFD36B', K, 3)
        def pasa(d, fase):              # el suelo corre como el pie que pisa: 4A por vuelta; sale de la tierra y se hunde al irse
            r = []
            for k in (0, 1):
                u = lambda f, k=k: ((f+fase) % 1+k)/2; al = lambda f, u=u: max(.02, min(1, u(f)/.16, (1-u(f))/.16))
                r.append(Pieza(G('translate(180 206)', d), eje=(180, 206), x=lambda f, u=u: 200-400*u(f), sy=al, sx=al, ve=lambda f, u=u: 1 if .03 < u(f) < .97 else 0))
            return r
        saco = Pieza(G('translate(140 24)', hueso(-20, -10, -30, .6), hueso(2, -14, 10, .6), P('M-34 48 C-46 20 -28 0 -2 -4 C16 0 24 26 14 46 C4 62 -24 62 -34 48 Z', SACO, K, 6), P('M-26 8 C-14 14 0 12 8 6 M-20 26 L-8 38 M-8 26 L-20 38', s=SACO2, w=5)), eje=(152, 22), giro=lambda f: 6*onda(f, 2, .1), y=lambda f: cad(f))
        torso = Pieza(P('M156 82 C152 56 158 34 172 26 H188 C202 34 202 58 194 82 Z', CAMISA, K, 6)+P('M178 30 L184 56 L190 30 Z', PIEL, K, 4)+P('M164 58 L166 78', s=CAMISA2, w=6), y=cad)
        cab = Pieza(self.cabecita(184, 38, .46, mira=(6, 0)), eje=(184, 38), y=lambda f: cad(f)*.6, giro=lambda f: 4+1.5*onda(f, 2, .2))
        colgando = self.miembro((190, 40), 34, 34, lambda f: (194+24*onda(f, 1, .25), 100), -1, (self.tubo(34, CAMISA, 12), self.tubo(34, PIEL, 6)), P('M-4 0 L-7 18 M0 0 V22 M4 0 L7 18', s=K, w=9)+P('M-4 0 L-7 18 M0 0 V22 M4 0 L7 18', s=PIEL, w=4), (0, cad))
        agarra = Pieza(capas('M164 40 L172 60 L158 30', [(K, 17), (CAMISA, 9)])+C(156, 26, 8, 8, PIEL, K, 4), y=cad)
        return [*pasa(palma, .1), *pasa(rancho, .55), saco, pierna(.5), torso, pierna(0), cab, agarra, colgando]
    def joropo(self):                   # zapatea con cara de entierro, dos huesos por maracas y su padre cantando
        cad = lambda f: 5*abs(math.sin(math.tau*2*f)); lado = lambda f: 7*math.cos(math.tau*2*f)
        def pie(s, golpes):
            def p(f):
                a = 0
                for g in golpes:            # sube justo antes del golpe y cae en él
                    t = (f-(g-.2)) % 1/.2
                    if t < 1: a = math.sin(math.pi*t**1.7)
                return 142+s*(22+13*a), 196-44*a
            return p
        zap = lambda s: G(f'scale({s} 1)', P('M-8 -7 H6 C16 -4 23 0 23 9 H-10 Z', CUERO, K, 5)); muslo, canilla = self.tubo(50, PANTALON, 13), self.tubo(46, PIEL, 7)+self.tubo(22, PANTALON, 12)
        pierna = lambda s, g: self.miembro((142+s*9, 100), 50, 52, pie(s, g), s, (muslo, canilla), zap(s), (lado, cad))
        IZQ, DER = (0, .5), (.25, .75, .875)
        def puno_(s, n): return lambda f: (142+s*(88-4*abs(onda(f, n))), 62-36*abs(math.sin(math.tau*2*f+(.6 if s > 0 else 0))))
        maraca = lambda s: hueso(0, 0, 90+s*70, 1)+C(0, 0, 9, 9, PIEL, K, 5)
        brazo_ = lambda s: self.miembro((142+s*18, 60), 37, 40, puno_(s, 2), s, (self.tubo(37, CAMISA, 12), self.tubo(40, PIEL, 6)), maraca(s), (lado, cad), lambda f: s*(34*onda(f, 4)))
        torso = Pieza(G('translate(-18 0)', P('M140 106 C136 80 140 58 150 50 H170 C180 58 184 80 180 106 Z', CAMISA, K, 6)+P('M151 52 L160 80 L169 52 Z', PIEL, K, 4)+P('M147 82 L149 100 M173 82 L171 100', s=CAMISA2, w=5)), x=lado, y=cad)
        cab = Pieza('', *[Pieza(self.cabecita(142, 60, .52, ojo=o), corta=True, ve=v) for o, v in (('calma', entre((0, .72), (.98, 1.1))), ('cerrado', entre((.72, .98))))], x=lambda f: lado(f)*.5, y=lambda f: cad(f)*.4)
        polvo = lambda s, g: Pieza(G(f'translate({142+s*52} 200)', C(0, 0, 9, 6, '#C9B08C', K, 4), C(s*15, -5, 6, 5, '#C9B08C', K, 4)), eje=(142+s*30, 206), quieta=0, sx=lambda f: .9+1.0*min(((f-q) % 1) for q in g)/.12, sy=lambda f: .9+.8*min(((f-q) % 1) for q in g)/.12, ve=lambda f: max(0, 1-min(((f-q) % 1) for q in g)/.12))
        abre = lambda f: 12*abs(math.sin(math.tau*2*f))
        viejo = Pieza('', Pieza(G('translate(306 166)', quijada()), y=lambda f: abre(f)-4), Pieza(G('translate(306 162)', craneo())), eje=(306, 207), giro=lambda f: 7*math.cos(math.tau*2*f), y=lambda f: -abre(f)*.6)
        return [viejo, polvo(-1, IZQ), polvo(1, DER), pierna(-1, IZQ), pierna(1, DER), torso, cab, brazo_(-1), brazo_(1)]
    def fluido(self): return super().fluido() | {'caminar': (self.paso(), 1200, 64, 0), 'bailar': (self.joropo(), 2720, 96, 350, 4)}
    def caminar(self): p = self.paso(); return [self.svg(foto(p, i/8)) for i in range(8)]
    def bailar(self): p = self.joropo(); return [self.svg(foto(p, i/8)) for i in range(8)]
    def transformar(self):              # se estira hasta que solo se le ven las piernas, con el rancho entre los pies
        pierna = lambda x, s: P(f'M{x} -70 L{x+s*5} 60 L{x+s*2} 190', s=K, w=32)+P(f'M{x} -70 L{x+s*5} 60 L{x+s*3.4:.0f} 126', s=PANTALON, w=23)+P(f'M{x+s*3.4:.0f} 132 L{x+s*2} 190', s=K, w=21)+P(f'M{x+s*3.4:.0f} 128 L{x+s*2} 190', s=PIEL, w=12)+P(f'M{x+s*3.4-12:.0f} 126 l8 8 l5 -7 l7 8 l5 -9', s=K, w=5)+G(f'translate({x+s*2} 192) scale({s*1.7} 1.5)', P('M-8 -7 H6 C16 -4 23 0 23 9 H-10 Z', CUERO, K, 4))
        rancho = G('translate(180 206) scale(1.1)', P('M-20 0 V-20 H20 V0 Z', '#C9A67A', K, 5), P('M-28 -18 L0 -38 L28 -18 Z', '#8A6748', K, 5), P('M-6 0 V-13 H6 V0 Z', '#FFD36B', K, 3))
        alto = G('', G('translate(180 207) scale(.86 1.24) translate(-180 -207)', self.busto(izq=(), der=(), ojo='brasa', pelo=.5)))
        return [self.svg(alto), self.svg(G('translate(42 -34) scale(.8)', costal()), pierna(122, -1), pierna(238, 1), rancho), self.svg(aplasta(.96, 1.04, dentro(self.caminar()[0])))]

if __name__ == '__main__': Silbon.principal()
