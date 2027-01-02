"""Dibuja los estados del biter de Factorio, el azul: python3 libreto/biter.py shell/assets/cat/keyboard/biter [estado…]

Sin original. El usuario pidió una pequeña pesadilla, y que se note que es un insecto con la boca del Predator.
Idea: huele la fábrica y viene a comérsela. No tiene párpados, así que nunca parpadea: lo que siente lo dicen
la cabeza, que gira más de lo que debería, las placas, que se erizan, y las cuatro mandíbulas.
"""
import math, re
from gatolib import capas_patas, aplasta, vuelta, salto, BAJO, C, G, Gato, P, SUELO, capas, espejo, mano, nota

K, HUESO, SOMBRA, CLARO, OXIDO = '#2A1411', '#D09A7E', '#8F5A48', '#F0CBB0', '#A8492F'
AZUL, AZUL2, CIELO, GASTADO = '#5C9FCC', '#356A94', '#A9D8F2', '#8A6358'
NEGRO, BRILLO, FAUCES, CARNE, DIENTE, BRASA = '#120C10', '#F4FBFF', '#4A0A14', '#C22F3E', '#FFF1D6', '#FF4A2A'
HIERRO, HIERRO2, AMARILLO, CINTA, CIRCUITO, COBRE = '#C9CED6', '#7C8593', '#FFC93C', '#3B3A42', '#4FB35A', '#F08A45'
MUDA = {AZUL: '#F3E3C8', AZUL2: '#CDB597', CIELO: '#FFFBEF', GASTADO: '#E8D2B4', HUESO: '#FBE9D8', SOMBRA: '#D9B7A0', CLARO: '#FFF9F0', OXIDO: '#E8A590'}      # recién mudado: blando y pálido
CASCARA = {AZUL: '#7D97A6', AZUL2: '#566B78', CIELO: '#A9BBC4', GASTADO: '#7A6C66', HUESO: '#B7A08F', SOMBRA: '#7F6A5D', CLARO: '#D2C2B4', OXIDO: '#8B6656'}
CRIA = {AZUL: '#D9B45C', AZUL2: '#A27C34', CIELO: '#F6E09A', GASTADO: '#B98F45'}                       # los pequeños son color arena
def tinta(d, colores):
    for a, b in colores.items(): d = d.replace(a, b)
    return d

# ---- patas
def pata(*p, w=15, punta=True):
    """De la cadera a la uña, por sus codos. El último tramo se afina, como en la captura."""
    (a, b), (x, y) = p[-2:]; n = math.hypot(x-a, y-b) or 1; u, v = (x-a)/n, (y-b)/n; r = w*.5
    una = f'M{a-v*r:.1f} {b+u*r:.1f} L{x:.1f} {y:.1f} L{a+v*r:.1f} {b-u*r:.1f} Z'; q = .5
    fin = f'M{a+u*n*q-v*r*(1-q):.1f} {b+v*n*q+u*r*(1-q):.1f} L{x:.1f} {y:.1f} L{a+u*n*q+v*r*(1-q):.1f} {b+v*n*q-u*r*(1-q):.1f} Z'
    d = 'M'+' L'.join(f'{a:.1f} {b:.1f}' for a, b in p[:-1])
    return G('', P(una, K, K, 8), capas(d, [(K, w+8), (HUESO, w)]), P(una, HUESO), P(fin, OXIDO), P(d, s=CLARO, w=3.5))
def garfio(x, y, giro=0):               # la mano: dos ganchos de insecto, con la muñeca en 0,0
    g = 'M-6 4 C-22 -8 -24 -30 -10 -46 C-12 -30 -6 -20 4 -12 Z'; h = 'M6 4 C22 -8 24 -30 10 -46 C12 -30 6 -20 -4 -12 Z'
    return G(f'translate({x} {y}) rotate({giro}) scale(1.3)', P(g, HUESO, K, 5.5), P(h, HUESO, K, 5.5), P('M-16 -26 C-18 -34 -15 -40 -10 -46 C-11 -38 -10 -32 -8 -26 Z M16 -26 C18 -34 15 -40 10 -46 C11 -38 10 -32 8 -26 Z', OXIDO), C(0, 2, 9, 8, HUESO))
def lados(f): return f(-1)+f(1)
def en(lado, d): return espejo(d) if lado > 0 else G('', d)

# ---- la cabeza, de frente
def mandibula(lado, alta, abre):
    """Una de las cuatro. Gira desde su raíz: cerradas se cruzan delante de la boca; abiertas, en aspa."""
    if alta: d = G(f'translate({136-6*abre:.1f} {128+2*abre:.1f}) rotate({abre*98:.1f}) scale({1.32+.16*abre:.3f})', P('M-13 -8 C-19 14 -12 31 5 38 L14 23 C6 16 8 4 13 -8 Z', HUESO, K, 5.5), P('M3 39 C15 45 29 41 36 24 C27 27 19 24 13 19 Z', DIENTE, K, 5), P('M-7 2 C-8 13 -5 21 2 27', s=CLARO, w=3.5))
    else: d = G(f'translate({155-13*abre:.1f} {152+6*abre:.1f}) rotate({abre*50:.1f}) scale({1.3+.12*abre:.3f})', P('M-10 -6 C-17 10 -11 25 2 30 L12 17 C5 12 6 2 10 -4 Z', HUESO, K, 5.5), P('M0 31 C11 34 21 26 21 6 C15 13 12 16 8 15 Z', DIENTE, K, 5), P('M-6 6 C-7 14 -4 20 1 24', s=SOMBRA, w=3.5))
    return en(lado, d)
def boca(abre):
    e = max(.05, abre); t = ''.join(P(f'M{x-5} {y} L{x} {y+s*12} L{x+5} {y} Z', DIENTE) for x, y, s in ((-17, -17, 1), (-6, -20, 1), (6, -20, 1), (17, -17, 1), (-12, 20, -1), (0, 23, -1), (12, 20, -1)))
    return G(f'translate(180 160) scale({.6+.6*e:.2f} {1.2*e:.2f})', C(0, 0, 32, 28, FAUCES, K, 7), C(0, 8, 15, 11, CARNE), t)
def ojo(lado, t, mira):
    """Sin párpados: una bola negra. El brillo es la mirada; con ``furia`` se enciende."""
    x, y = 180+lado*40, 92; e = {'calma': 1, 'grande': 1.13, 'furia': 1.08, 'hueco': 1}[t]
    if t == 'hueco': return C(x, y, 25, 27, '#3A2A26', K, 7)+P(f'M{x-15} {y+13} C{x-6} {y+22} {x+6} {y+22} {x+15} {y+13}', s=SOMBRA, w=5)
    luz = C(x+mira[0], y+2+mira[1], 11, 12, BRASA)+C(x+mira[0], y+2+mira[1], 4.5, 7, '#FFE27A') if t == 'furia' else C(x-3+mira[0], y-7+mira[1], 6, 6.5, BRILLO)
    return G('', C(x, y, 25*e, 27*e, NEGRO, K, 7), P(f'M{x-15} {y+12} C{x-8} {y+22} {x+8} {y+22} {x+15} {y+12}', s='#4A4350', w=5), G('', luz))
def cabeza(ojos='calma', mira=(0, 0), abre=0, giro=0, x=0, y=0):
    craneo = 'M108 92 C106 52 140 34 180 34 C220 34 254 52 252 92 C252 116 238 126 222 132 C218 146 208 154 180 154 C152 154 142 146 138 132 C122 126 108 116 108 92 Z'
    ceja = lambda s: P(f'M{180+s*70} 74 C{180+s*58} 58 {180+s*30} 58 {180+s*12} 80', s=SOMBRA, w=9) if ojos != 'hueco' else ''
    cara = P(craneo, HUESO, K, 8)+P('M126 74 C130 54 150 44 172 43', s=CLARO, w=8)+P('M180 40 L176 52 L183 60 L179 70', s=SOMBRA, w=4)+P('M118 112 C126 122 134 124 142 126 M242 112 C234 122 226 124 218 126', s=SOMBRA, w=6)
    nariz = P('M164 124 C168 104 174 100 180 100 C186 100 192 104 196 124 C190 136 170 136 164 124 Z', CLARO)+P('M173 116 L169 126 M187 116 L191 126', s=K, w=6)
    y -= 16*abre                        # se alza para que quepan abiertas
    t = f'translate({x:g} {y:g}) rotate({giro:g} 180 100)' if x or y or giro else ''
    return G('translate(180 200) scale(.84) translate(-180 -200)', G(t, boca(abre), lados(lambda s: mandibula(s, 0, abre)), cara, lados(lambda s: ojo(s, ojos, mira)), lados(ceja), nariz, lados(lambda s: mandibula(s, 1, abre))))
def placas(eriza=0, raja=0):
    """El caparazón visto de frente: cuatro placas, una detrás de otra. ``eriza``: cuánto se separan."""
    a = G(f'translate(0 {-eriza*20:g})', P('M116 90 C114 24 144 9 180 9 C216 9 246 24 244 90 V150 H116 Z', AZUL2, K, 7), P('M142 26 C152 19 164 17 176 17', s=AZUL, w=6))
    b = G(f'translate(0 {-eriza*12:g})', P('M92 190 C82 70 118 25 180 25 C242 25 278 70 268 190 Z', AZUL, K, 7), P('M116 66 C124 48 140 38 158 35', s=CIELO, w=7), P('M212 35 C230 38 242 50 248 62 C238 60 234 52 226 50 C218 46 208 42 212 35 Z', GASTADO))
    c = G(f'translate(0 {-eriza*5:g})', P('M70 207 C58 110 96 44 180 44 C264 44 302 110 290 207 Z', AZUL2, K, 7), P('M92 104 C100 82 116 68 134 60', s=AZUL, w=7))
    d = P('M62 207 C52 126 88 62 180 62 C272 62 308 126 298 207 Z', AZUL, K, 8)+P('M80 146 C84 120 98 98 118 86', s=CIELO, w=9)+P('M262 104 C278 116 286 134 288 152 C276 150 276 134 268 128 C260 122 256 110 262 104 Z M76 166 C86 160 90 172 88 184 C84 194 74 190 74 180 Z', GASTADO)+P('M106 207 C104 172 126 152 180 152 C234 152 256 172 254 207 Z', SOMBRA, K, 6)
    return a+b+c+d+(P('M180 4 L172 18 L188 30 L174 44 L186 58', s='#FFF3C8', w=6+raja*4) if raja else '')
# ---- las seis patas, de frente (coordenadas del lado izquierdo)
FONDO, MEDIA = ((110, 110), (44, 58), (22, 124), (13, 206)), ((96, 160), (48, 122), (46, 162), (38, 206))
def baja_(p, y): return ((p[0][0], p[0][1]+y), (p[1][0], p[1][1]+y*.55), (p[2][0], p[2][1]+y*.3), p[3])      # se hunde el cuerpo, no los pies
def delantera(alza=0): return pata((114, 188), (80, 150), (76, 178-alza), (72, 206-alza), w=17)
def alzada(x, y, giro, codo=(66, 150)): return G('', capas(f'M126 190 L{codo[0]} {codo[1]} L{x} {y}', [(K, 25), (HUESO, 17)]), P(f'M126 190 L{codo[0]} {codo[1]} L{x} {y}', s=CLARO, w=3.5), garfio(x, y, giro))
def brazo(lado, u):
    """Del garfio clavado en el suelo al levantado, para teclear."""
    if u == 0: return en(lado, delantera())
    m = lambda a, b: tuple(round(p+(q-p)*u, 1) for p, q in zip(a, b)); c, (x, y) = m((80, 150), (66, 150)), m((76, 178), (48, 96))
    return en(lado, pata((118, 189), c, (x, y), (x-4, y+28-30*u), w=17) if u < .45 else alzada(x, y, f'{-6*u:.1f}) scale(1 {min(1, .3+u*.8):.2f}', c))

# ---- de perfil, como en la captura (mirando a la derecha)
FILOS = [((272, 62), (238, 124)), ((230, 22), (206, 130)), ((150, 8), (160, 134)), ((116, 20), (134, 130)), ((92, 36), (112, 124)), ((72, 54), (92, 114)), ((54, 74), (70, 102))]
def lomo(eriza=0):
    r = ''
    for i in range(6, 0, -1):
        (a, b), (c, d) = FILOS[i-1]; (x, y), (u, v) = FILOS[i]; dx = -eriza*i*1.5; y -= eriza*4; panza = 24 if i < 3 else 15
        f = f'M{a+4} {b} Q{(a+x)/2+(8 if i == 1 else 3):.0f} {min(b, y)-(-6 if i == 1 else 4 if i == 2 else -1)} {x+dx:.0f} {y:.0f} C{x+dx-panza:.0f} {y+(v-y)*.35:.0f} {u+dx-panza:.0f} {y+(v-y)*.8:.0f} {u+dx:.0f} {v} Q{(u+c)/2:.0f} {v+3} {c} {d} Z'
        r += P(f, AZUL if i < 3 or i % 2 else AZUL2, K, 7)
        if i < 6: r += P(f'M{x+dx-panza*.3+4:.0f} {y+(v-y)*.2:.0f} C{x+dx-panza*.6+3:.0f} {y+(v-y)*.4:.0f} {u+dx-panza*.6+4:.0f} {y+(v-y)*.65:.0f} {u+dx-2:.0f} {y+(v-y)*.85:.0f}', s=CIELO, w=5)
    return r+P('M176 20 C194 16 210 20 218 28 C206 36 198 30 190 38 C182 42 172 32 176 20 Z M176 84 C190 78 196 92 192 106 C182 110 172 98 176 84 Z M236 50 C248 54 252 66 246 78 C238 72 232 62 236 50 Z', GASTADO)
def testa(abre=0, ojos='calma', giro=0):
    """La cabeza de lado: el hocico de calavera, con los dos garfios de arriba y el de abajo."""
    def brazo(x, y, g, s, d=1):       # como los de frente, pero de lado: brazo de hueso y colmillo hacia dentro
        return G(f'translate({x} {y}) rotate({g:.0f}) scale(1 {s})', P('M-8 -9 C8 -18 30 -14 40 2 L30 12 C22 4 10 4 -6 9 Z', HUESO if d else SOMBRA, K, 7), P('M41 -1 C48 10 44 24 32 32 C32 24 31 16 27 11 Z', DIENTE, K, 5))
    lejos = brazo(312, 104, -abre*34-14, 1, 0)+brazo(296, 126, 6+abre*36, -.85, 0)
    m, s = brazo(290, 128, 16+abre*40, -.9), brazo(316, 106, -abre*30+4, 1)
    f = lejos+P('M284 116 L330 104 L322 132 L294 138 Z', FAUCES, K, 6)
    c = P('M250 62 C276 48 304 58 314 82 C322 90 334 96 336 108 C334 120 318 124 304 128 C286 140 254 138 242 118 C232 98 236 74 250 62 Z', HUESO, K, 8)+P('M258 72 C270 62 286 62 298 70', s=CLARO, w=7)+P('M250 116 C260 126 276 128 290 124', s=SOMBRA, w=7)+P('M322 100 L328 104', s=K, w=6)
    luz = C(291, 94, 10, 11, BRASA)+C(292, 94, 4, 6, '#FFE27A') if ojos == 'furia' else C(292, 86, 6, 6.5, BRILLO)
    return G(f'rotate({giro:g} 250 100)' if giro else '', f, m, c, C(287, 93, 23, 24, NEGRO, K, 7), P('M273 104 C280 113 294 113 301 104', s='#4A4350', w=5), G('', luz), P('M264 74 C274 62 294 62 306 76', s=SOMBRA, w=8), s)
def paso(o, x, alza, w=15): return pata(o, (o[0]+(x-o[0])*.75, o[1]+8-alza*.5), (o[0]+(x-o[0])*.42, o[1]+42-alza*.8), (x, 206-alza), w=w)
def perfil(i=0, y=0, abre=0, ojos='calma', eriza=0, giro=0, pies=None):
    """``i``: el paso, de 0 a 8. Trípode, como los insectos: van a la vez la primera y la última de un lado y la de en medio del otro."""
    def pie(f):
        f = f % 1; return (24-48*f/.5, 0) if f < .5 else (-24+48*(f-.5)/.5, 26*math.sin(math.pi*(f-.5)/.5))
    caderas = ((228, 124+y), 262), ((188, 130+y), 182), ((146, 126+y), 88)
    una = lambda k, lado: paso(caderas[k][0], *(lambda d, a: (caderas[k][1]+(14 if lado else 0)+d, a))(*(pies[k] if pies else pie(i/8+.5*((k+lado) % 2)))))
    lejos = tinta(''.join(una(k, 1) for k in (2, 1, 0)), {HUESO: SOMBRA, CLARO: SOMBRA, OXIDO: '#6E3626'})
    return lejos+G(f'translate(0 {y:g})', lomo(eriza), testa(abre, ojos, giro))+''.join(una(k, 0) for k in (2, 1, 0))
def cria(x, y, giro=0, s=.27): return G(f'translate({x:g} {y:g}) rotate({giro:g}) scale({s}) translate(-190 -206)', re_gordo(tinta(perfil(1, pies=[(0, 0)]*3), CRIA)))
def re_gordo(d):                        # en pequeño, el contorno no puede encoger con ella
    return re.sub(r'stroke="#2A1411" stroke-width="([\d.]+)"', lambda m: f'stroke="{K}" stroke-width="{float(m[1])*2.1:g}"', d)

# ---- cosas de la fábrica
def engranaje(x, y, giro=0, s=1):
    d = 'M'+' L'.join(f'{r*math.cos(a):.1f} {r*math.sin(a):.1f}' for k in range(8) for r, a in ((17, k*math.tau/8-.3), (24, k*math.tau/8-.22), (24, k*math.tau/8+.22), (17, k*math.tau/8+.3)))+' Z'
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f}) scale({s*1.35:.3f})', P(d, HIERRO, K, 4), C(0, 0, 7, 7, HIERRO2, K, 4))
def circuito(x, y, giro=0, s=1): return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f}) scale({s*1.3:.3f})', P('M-21 -16 H21 V16 H-21 Z', CIRCUITO, K, 6), P('M-13 -8 H0 V6 H12', s=AMARILLO, w=5), C(12, -7, 4, 4, COBRE))
def cinta(t):
    """Sin fin: cada flecha recorre la cinta entera en una vuelta, y en las puntas encoge hasta nada."""
    def flecha(k):
        f = (k/8+t) % 1; e = max(.01, min(1, f*12, (1-f)*12)); return G(f'translate({22+f*316:.1f} 194) scale({e:.3f})', P('M-7 -6 L4 0 L-7 6', s=AMARILLO, w=6))
    return P('M20 180 H340 C352 180 352 208 340 208 H20 C8 208 8 180 20 180 Z', CINTA, K, 7)+P('M22 184 H338', s=HIERRO2, w=4)+''.join(map(flecha, range(8)))

class Biter(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, AMARILLO, CIELO
    inclina = 2.5
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4), 'saludar': dict(tolera=(1.5, 2.5))}      # con más holgura, a las patas se les despega la uña
    def reposo(self): return self.bicho()

    def bicho(self, *medio, baja=0, eriza=0, raja=0, fuera=0, izq=0, der=0, fondo=(FONDO, FONDO), media=(MEDIA, MEDIA), cab=True, **p):
        """De frente, entero. ``baja``: el cuerpo se hunde y los pies se quedan. ``izq``/``der``: número = pata apoyada, (x, y, giro) = en alto, None = sin ella."""
        b = lambda s, v: '' if v is None else en(s, G(f'translate(0 {baja})', alzada(*v)) if isinstance(v, tuple) else delantera(v) if not baja else pata(*baja_(((114, 188), (80, 150), (76, 178), (72, 206)), baja), w=17))
        atras = [en(s, pata(*baja_(l[s > 0], baja))) for l in (fondo, media) if l for s in (-1, 1)]
        todo = ''.join(atras)+G(f'translate(0 {baja})', placas(eriza, raja))+''.join(medio)+(G(f'translate(0 {baja})', cabeza(**p)) if cab else '')+b(-1, izq)+b(1, der)
        return G(f'translate(0 {fuera*300})', todo)      # ``fuera``: se ha escondido bajo la barra
    def q(self, *encima, atras='', top=55, **p): return self.svg(atras, self.bicho(**p), *encima, top=top)
    def apoyada(self, lado, alza=0): return en(lado, delantera(alza))
    def palma(self, lado, alza, giro): return en(lado, alzada(50, 214-alza, giro))

    # ---- estados
    def idle(self):                     # quieto, mirándote; ladea la cabeza a tirones, de más, y abre las cuatro
        return {1: self.q(top=0), 2: self.q(mira=(12, 2)), 3: self.q(giro=20, mira=(4, 0)), 4: self.q(giro=74, ojos='grande', abre=.15, eriza=.3),
            5: self.q(giro=82, y=-6, ojos='furia', abre=1, eriza=1), 6: self.q(giro=24, abre=.35, eriza=.4), 7: self.q(giro=-3, mira=(-2, 0))}
    def teclear(self):
        def q(s):
            d = self.bicho(ojos='grande' if s < 0 else 'furia', giro=-4, abre=.35 if s < 0 else 1, izq=0, der=(46, 92, -8))
            return self.svg(espejo(d) if s > 0 else d, top=0).replace(f'height="{SUELO}"', 'height="299"').replace(f'0 0 360 {SUELO}', '0 0 360 299')
        return [q(-1), q(1)]
    def hablando(self):                 # habla masticando: cuatro mandíbulas, cada sílaba más abierta
        q = lambda **p: self.bicho(izq=None, der=None, **p)
        return self.dichos(q(), q(abre=.35, giro=-2), q(abre=.7, giro=2), q(abre=.5), q(abre=.9, giro=-3), q(ojos='furia', abre=1.1, eriza=.5))
    def patas(self):
        q = lambda **p: self.bicho(izq=None, der=None, **p)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(ojos='calma', mira=(2, 12), abre=.22), q(ojos='furia', mira=(0, 5), abre=.95, eriza=.2),
            lambda l, u: brazo(l, u))
    def saludar(self):                  # una pata asoma por el borde, luego otra, luego todas; y detrás, él
        nada = ((60, 330), (50, 320), (40, 320), (38, 330))
        solo = lambda *l: self.svg(''.join(en(s, pata(*p)) for s, p in l))
        d, m, f = ((110, 260), (92, 150), (80, 172), (74, 206)), ((90, 262), (58, 128), (46, 162), (38, 206)), ((80, 262), (40, 104), (20, 150), (12, 206))
        o = lambda g, x, **p: self.q(izq=(x, 96, g), giro=g*.5, **p)
        return [solo((-1, m)), solo((-1, m), (1, d), (1, m)), solo((-1, f), (1, f), (-1, m), (1, m), (-1, d), (1, d)), self.q(baja=104, ojos='grande', mira=(0, -4)),
            self.q(y=-8, ojos='furia', abre=1, eriza=1), o(-14, 40, ojos='grande', abre=.3), o(14, 56, ojos='grande', abre=.6, eriza=.4), o(-10, 42, abre=.2)]
    def despedir(self):                 # muda la piel: sale otro, blando y pálido, y queda la cáscara… con alguien dentro
        nuevo = lambda x, y, s, g=0, **p: G(f'translate({x} {y}) rotate({g}) scale({s}) translate(-180 -207)', tinta(self.bicho(**p), MUDA))
        def vacia(*dentro_, abierta=1, **p):    # la espalda se abre en dos hojas; ``dentro_`` va entre ellas
            hoja = lambda s: en(s, G(f'rotate({-abierta*9} 90 207)', P('M64 207 C52 118 90 40 150 24 C162 20 172 26 170 36 L160 52 L171 70 L158 90 L168 112 V207 Z', AZUL, K, 8), P('M84 130 C90 96 108 70 134 56', s=CIELO, w=8), P('M72 170 C92 150 130 146 160 150 M84 112 C104 100 132 94 156 96', s=AZUL2, w=6)))
            pies = ''.join(en(s, pata(*l)) for l in (FONDO, MEDIA) for s in (-1, 1))
            return tinta(pies+P('M84 207 C80 110 120 52 180 48 C240 52 280 110 276 207 Z', '#241813', K, 7), CASCARA)+''.join(dentro_)+tinta(lados(hoja)+G('translate(0 14)', cabeza('hueco', giro=7))+lados(lambda s: en(s, delantera())), CASCARA)
        ojillos = G('translate(180 58)', *(C(s*13, 0, 9, 10, NEGRO, AMARILLO, 4)+C(s*13-2, -3, 3, 3, BRILLO) for s in (-1, 1)))
        return [self.q(der=(42, 96, -12), giro=5, abre=.3), self.q(der=(56, 96, 12), giro=-5, ojos='grande', abre=.6, eriza=.4), self.q(ojos='grande', abre=1, eriza=.6, raja=1, y=6, giro=4),
            self.svg(vacia(nuevo(180, 110, .6, ojos='grande', abre=.5), abierta=.7)), self.svg(vacia(nuevo(196, 86, .62, 10, ojos='calma', abre=1, eriza=.6, izq=(42, 96, -10)))),
            self.svg(vacia(), G('translate(330 120) rotate(38) scale(.5) translate(-190 -100)', tinta(perfil(2), MUDA))), self.svg(vacia(ojillos))]
    def pensar(self):                   # bucle: la cinta de tu fábrica le va trayendo cosas, y él las mastica
        def q(i):
            t = i/8; cosas = ''; ab = 0
            for j, cosa in enumerate((engranaje, circuito)):
                f = (t+j/2) % 1; e = min(1, f*14)
                if f < .4: x, y = 22+f*316, 156
                else: k = min(1, (f-.4)/.1); x, y, e = 148+32*k, 156-8*k, 1-k*.99
                if f > .97: e = max(.01, (f-.97)*3)
                cosas += cosa(x, y, 0, max(.01, e)); ab = max(ab, 1-abs(f-.4)/.09)
            muele = max(0, ab) or .14+.14*math.sin(math.tau*t*8)
            b = self.bicho(ojos='grande' if ab > 0 else 'calma', mira=(-8*max(0, math.sin(math.tau*t*2+.6)), 8), abre=.85*muele if ab > 0 else muele, giro=3*math.sin(math.tau*t*2), y=-14, izq=None, der=None)
            return self.svg(G('translate(180 180) scale(.9) translate(-180 -190)', b), cinta(t), cosas)
        return vuelta(q)
    def caricia(self):                  # lo tocas… y se te sube por la manga
        m = lambda x, y, g=0: G(f'translate({x} {y}) rotate({g}) scale(1.45)', mano(0, 0, borde=K, manga='#E8803A'))
        sube = lambda x, y, g=0, **p: G(f'translate({x} {y}) rotate({g-90}) scale(.52) translate(-190 -120)', perfil(eriza=.3, **p))
        return [self.q(m(186, -24), ojos='calma', mira=(8, -4)), self.q(m(186, 8), ojos='grande', mira=(8, -6), giro=-9, y=6, eriza=.8, abre=.25),
            self.q(m(196, 118), sube(158, 96, i=0, abre=.4), fuera=1), self.q(m(190, 112, 8), sube(166, 40, 8, i=3, abre=.8, ojos='furia'), fuera=1),
            self.q(m(206, 84, -10), sube(142, -8, -10, i=6, abre=1, ojos='furia'), fuera=1), self.q(baja=0, ojos='grande', abre=.8, eriza=.6, y=-4, giro=6)]
    def caminar(self):                  # de perfil y en trípode, con una cría subida al lomo
        q = lambda i: self.svg(cria(153, 11-6*salto(i % 4/2), -4+3*math.sin(math.tau*i/4)), G('translate(-13 0)', perfil(i, 2.5*math.sin(math.tau*i/4), .5+.5*math.sin(math.tau*i/8), giro=3*math.sin(math.tau*i/4))))
        return vuelta(q)
    def transformar(self):              # panza arriba con las patas encogidas, como un bicho muerto; y no lo está
        def muerto(k=0):
            p = lambda s, a, b, c, d: en(s, pata(a, b, c, d))
            l = ''.join(p(s, (150-24*j, 112), (112-34*j+k*6, 44+22*j), (150-30*j, 10+22*j), (172-22*j, 40+14*j)) for j in (2, 1, 0) for s in (-1, 1))
            conc = P('M60 112 C64 178 116 207 180 207 C244 207 296 178 300 112 Z', AZUL, K, 8)+P('M92 150 C104 176 128 190 156 195', s=CIELO, w=8)+P('M250 150 C262 142 274 146 272 156 C262 170 250 172 246 164 Z', GASTADO)
            tripa = C(180, 112, 120, 30, HUESO, K, 7)+P('M112 98 C106 108 106 118 112 128 M146 92 C140 106 140 120 146 134 M214 92 C220 106 220 120 214 134 M248 98 C254 108 254 118 248 128', s=SOMBRA, w=5)
            return conc+tripa+l+G('translate(180 158) rotate(180) scale(.5) translate(-180 -96)', cabeza('grande', abre=.5))
        return [self.q(baja=26, ojos='grande', giro=-30, abre=.5, eriza=.8), self.svg(muerto()), self.svg(cria(140, 12, -14), G('translate(-14 0)', aplasta(1.04, .88, perfil(2, 0, 1, 'furia', 1))))]
    def bailar(self):                   # un grillo: el caparazón es el violín y las patas de atrás, los arcos
        suenan = lambda i: {0: (-1,), 2: (1,), 4: (-1,), 6: (-1, 1)}.get(i % 8, ())
        def arco(lado, k):              # articulada: gira en la cadera y en la rodilla, y así se mueve sin deformarse. ``k``: 0 en el suelo, 1 en lo alto del roce
            tibia = pata(*FONDO[1:], w=14); muslo = capas('M110 110 L44 58', [(K, 22), (HUESO, 14)])+P('M110 110 L44 58', s=CLARO, w=3.5)
            return en(lado, G(f'rotate({23*k:.1f} 110 110)', G(f'rotate({-142*k:.1f} 44 58)', tibia), muslo))
        def q(i):
            golpe = i % 2 == 0; s = (-1, 1)[i//2 % 2]; todo = i == 6; ahora, luego = suenan(i), suenan(i+1)
            arcos = [arco(l, 1 if l in ahora else .8 if l in luego else 0) for l in (-1, 1)]
            son = ''.join(nota(x, y, c, K) for l, x, y, c in ((-1, 26, -2, AMARILLO), (1, 318, -2, CIELO)) if l in ahora)
            return self.svg(G('translate(180 207) scale(.88) translate(-180 -207)', self.bicho(*arcos, fondo=(), baja=0 if golpe else 12, eriza=1 if golpe else 0, giro=s*9 if golpe else 0, abre=1 if todo else .55 if golpe else .08, ojos='furia' if todo else 'grande' if golpe else 'calma', izq=14 if golpe and s > 0 else 0, der=14 if golpe and s < 0 else 0)), son)
        return [q(i) for i in range(8)]

def zarpa(x, y):
    """La pata del workspace scratch: larga, con espinas, y cuatro garfios."""
    b = 'M-20 -6 '+' '.join(f'L-21 {v} L-42 {v-14} L-22 {v+24}' for v in range(70, 860, 96))+' L-22 880 H22 '+' '.join(f'L22 {v+24} L42 {v-14} L21 {v}' for v in range(838, 60, -96))+' L20 -6 Z'
    fuera = P('M-20 -4 C-46 -30 -56 -66 -40 -100 C-34 -72 -26 -50 2 -26 Z', HUESO, K, 8)+P('M-46 -72 C-47 -82 -44 -92 -40 -100 C-37 -88 -35 -80 -31 -70 Z', OXIDO)
    dentro = P('M-18 -14 C-28 -48 -26 -84 -14 -114 C-8 -84 -4 -52 6 -22 Z', HUESO, K, 8)+P('M-23 -82 C-22 -94 -18 -104 -14 -114 C-11 -102 -8 -92 -7 -82 Z', OXIDO)
    garras = ''.join(G(e, d) for d in (dentro, fuera) for e in ('', 'scale(-1 1)'))
    return G(f'translate({x} {y})', P(b, HUESO, K, 9), garras, P('M-15 0 C-24 -24 24 -24 15 0 V30 H-15 Z', HUESO), P('M-7 4 V880', s=CLARO, w=6), P('M11 20 V880', s=SOMBRA, w=6))

if __name__ == '__main__': Biter.principal()
