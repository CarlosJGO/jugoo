"""Dibuja los estados de Rizos: python3 libreto/rizos.py shell/assets/cat/keyboard/rizos [estado…]

Un niño de Roblox de pelo rizado y jersey rojo, con cara de sobrado. Sin original en SVG: se dibuja
todo, también idle/1 y teclear, a partir de una captura.
Idea: ya lo sabía. Su cara es una calcomanía pegada a una cabeza lisa: puede irse de paseo, pero la
expresión no se le mueve. Todo él son bloques rígidos, así que cada estado se hace por piezas, a mano,
y sus cuadros son fotos de ellas.
"""
import math
from gatolib import BAJO, C, G, Gato, P, Pieza, aplasta, capas, capas_patas, corazon, entre, foto, grupo, manaza, mano, onda, suave, tramo

K, PIEL, SOMBRA, RUBOR, TINTA = '#20120E', '#F3CFB3', '#DBA98A', '#F2AC98', '#0B0708'
PELO, RIZO, CLARO, LUZ = '#3B2317', '#6B4229', '#936241', '#CDA077'
ROJO, PANA, ROJO2, AZUL, AZUL2 = '#D4322C', '#A9201F', '#EE6152', '#3459A8', '#24407E'
AMARILLO, VERDE, CIELO = '#FFD23F', '#7BC043', '#4FA3F7'

# ---- la cara: calcada en su sitio de la captura, de tres cuartos hacia la derecha
MARCAS = C(158, 126, 25, 9, RUBOR)+C(245, 120, 13, 8, RUBOR)+P('M194 113 C204 107 214 104 226 104', s=SOMBRA, w=3)
OJO_I = P('M135 100 L182 95 C182 107 178 113 168 114 L150 115 C140 115 136 110 135 100 Z', TINTA, TINTA, 4)+P('M133 99 L191 92', s=TINTA, w=6.5)
OJO_D = P('M228 91 L254 90 C254 100 250 106 243 106 L237 106 C231 106 228 101 228 91 Z', TINTA, TINTA, 4)+P('M225 90 L261 88', s=TINTA, w=6.5)+P('M230 115 L243 116', s=TINTA, w=3.5)
CIERRA_I, CIERRA_D = P('M132 98 C144 112 174 111 190 94', s=TINTA, w=8), P('M225 91 C232 103 250 102 260 88', s=TINTA, w=8)
OJOS = {'calma': OJO_I+OJO_D, 'cerrado': CIERRA_I+CIERRA_D, 'guino': OJO_I+CIERRA_D}
BOCAS = {'o': C(214, 148, 13, 14, TINTA), 'abierta': P('M178 136 C198 142 226 137 247 121 C254 160 232 180 211 179 C190 178 178 160 178 136 Z', TINTA, TINTA, 7)+P('M184 141 C202 145 226 140 243 128 L242 138 C224 148 202 152 186 149 Z', '#FFFFFF')+P('M196 169 C204 158 224 156 232 164 C226 174 206 178 196 169 Z', '#E4566A'),
    'sonrisa': P('M181 145 C194 161 224 158 244 129', s=TINTA, w=8.5), 'dientes': P('M176 141 C198 146 226 141 249 123 C250 152 232 168 209 168 C191 168 180 157 176 141 Z', TINTA, TINTA, 7)+P('M181 144 C200 149 226 144 245 130 C243 139 240 144 236 148 C218 156 196 158 185 152 Z', '#FFFFFF')}
CEJA = P('M163 81 C167 71 176 65 191 64', s=TINTA, w=7)
def cara(ojos='calma', bocas='sonrisa', ceja=0, **mov):
    """La calcomanía. ``ojos`` y ``bocas``: uno, o {cuál: cuándo se ve}."""
    l = lambda q, d, base: [Pieza(d[n], corta=True, quieta=int(n == base), ve=v) for n, v in ({q: 1} if isinstance(q, str) else q).items()]
    return grupo(Pieza(MARCAS), *l(ojos, OJOS, 'calma'), Pieza(CEJA, y=ceja), *l(bocas, BOCAS, 'sonrisa'), **{'eje': (197, 112)} | mov)
MEDIA, RADIO, LADEO = 52, 83, 14        # grados que ocupa la cara a cada lado, radio de la cabeza y cuánto mira ya hacia la derecha
def gira(a):
    """La cara cuando la cabeza da ``a(f)`` grados: se estrecha al llegar al borde y sale por el otro."""
    def sitio(g):                       # (centro, ancho) respecto a la cara quieta, que ocupa 130 alrededor de x = 197
        g = (g+LADEO+180) % 360-180; x, y = (180+RADIO*math.sin(math.radians(max(-90, min(90, g+m)))) for m in (-MEDIA, MEDIA)); return (x+y)/2-197, (y-x)/130
    x0, s0 = sitio(0); frente = lambda f: max(0, math.cos(math.radians(a(f))))**4      # de frente, clavada en su sitio
    ancho = lambda f: sitio(a(f))[1]+(1-s0)*frente(f)
    return dict(x=lambda f: sitio(a(f))[0]-x0*frente(f), sx=lambda f: max(.02, ancho(f)), ve=lambda f: int(ancho(f) > .08), corta=True)

# ---- la cabeza y el pelo, que se quita y se pone como un accesorio
CRANEO = P('M148 40 V20 C148 14 212 14 212 20 V40 Z', PIEL, K, 7)+P('M94 66 C94 42 118 34 180 34 C242 34 266 42 266 66 V150 C266 177 244 188 214 190 C192 191 168 191 146 190 C116 188 94 177 94 150 Z', PIEL, K, 7)+P('M99 150 C101 172 120 183 146 185 C168 187 192 187 214 185 C240 183 259 172 261 150 C250 168 232 174 180 175 C128 174 110 168 99 150 Z', SOMBRA)
def rizo(x, y, r, a, n=4):
    """Un tirabuzón de pocos polígonos: un hexágono sin cerrar."""
    return 'M'+' L'.join(f'{x+r*math.cos(math.radians(a+60*k)):.0f} {y+r*math.sin(math.radians(a+60*k)):.0f}' for k in range(n+1))
PICO = ' stroke-linejoin="miter" stroke-linecap="butt"'
MATA = 'M90 164 L70 148 L55 118 L48 84 L58 50 L78 26 L112 10 L150 3 L196 2 L240 7 L270 20 L290 44 L299 74 L297 104 L284 132 L272 116 L268 84 L256 62 L240 42 L222 46 L206 30 L188 42 L170 30 L150 48 L140 62 L126 82 L106 82 L98 100 L95 134 Z'
FUERA = [(82, 158, 10, 20, 4), (60, 140, 14, 100, 3), (46, 108, 11, 130, 4), (42, 76, 15, 150, 4), (54, 44, 11, 170, 3), (74, 20, 14, 190, 4), (106, 8, 11, 200, 3), (138, 4, 14, 200, 4), (174, 2, 10, 190, 3), (212, 4, 14, 230, 4), (248, 8, 11, 230, 3), (276, 24, 14, 270, 4), (298, 54, 11, 280, 3), (304, 86, 14, 290, 4), (296, 118, 11, 330, 4), (282, 142, 9, 350, 4)]
CAEN = [(108, 82, 11, 330, 4), (130, 58, 13, 0, 3), (154, 40, 10, 340, 4), (186, 34, 12, 320, 4), (214, 37, 10, 0, 3), (244, 47, 12, 340, 4)]
DENTRO = [(80, 62, 17, 130, 2), (72, 104, 13, 110, 2), (112, 34, 18, 190, 2), (156, 20, 15, 210, 2), (200, 18, 17, 220, 2), (238, 26, 15, 260, 2), (270, 58, 17, 280, 2), (282, 98, 12, 300, 2)]
def _pelo():
    todos = lambda l, giro=0, n=None: ' '.join(rizo(x, y, r, a+giro, n or m) for x, y, r, a, m in l)
    return (P(MATA, K, K, 9)+P(todos(FUERA+CAEN), s=K, w=20, x=PICO)+P(MATA, PELO)+P(todos(DENTRO), s=RIZO, w=11, x=PICO)+P(todos(DENTRO[::2], 60, 1), s=CLARO, w=11, x=PICO)
        +P(todos(FUERA+CAEN), s=RIZO, w=10, x=PICO)+P(todos(FUERA[1::2]+CAEN[1::2], 60, 1), s=CLARO, w=10, x=PICO)+P(todos(FUERA[3:14:4]+CAEN[3:4], 120, 1), s=LUZ, w=10, x=PICO))
MELENA = _pelo()

# ---- el cuerpo: cajas de pana
def caja(x, y, w, h, c, b=6): return P(f'M{x} {y} H{x+w} V{y+h} H{x} Z', c, K, b)
def pana(x0, x1, y0, y1, paso=9): return P(' '.join(f'M{x} {y0} V{y1}' for x in range(x0, x1, paso)), s=PANA, w=3)
TORSO = (P('M12 224 V194 L22 186 H76 V224 Z M348 224 V194 L338 186 H284 V224 Z', ROJO, K, 7)+P('M72 224 V188 L86 178 H274 L288 188 V224 Z', ROJO, K, 7)+P('M80 189 L88 183 H272 L280 189 Z M20 195 L25 190 H70 V195 Z M340 195 L335 190 H290 V195 Z', ROJO2)
    +pana(82, 284, 194, 222)+P('M136 190 H226 C222 212 204 224 181 224 C158 224 140 212 136 190 Z', AZUL, AZUL2, 5))
def bloque(x, y, largo):
    """Un brazo en alto, de una pieza, con la mano enseñando la palma; ``y``: la punta."""
    return P(f'M{x-25} {y+4} Q{x-25} {y} {x-21} {y} H{x+21} Q{x+25} {y} {x+25} {y+4} V{y+largo} H{x-25} Z', ROJO, K, 7)+pana(x-17, x+20, y+48, y+largo, 9)+P(f'M{x-21} {y+4} H{x+21} V{y+42} H{x-21} Z', PIEL)+P(f'M{x-25} {y+44} H{x+25}', s=K, w=6)+P(f'M{x-9} {y+4} V{y+18} M{x+1} {y+4} V{y+18} M{x+11} {y+4} V{y+18} M{x-14} {y+33} C{x-6} {y+26} {x+6} {y+26} {x+14} {y+33}', s=SOMBRA, w=4)
def zarpa(x, y):
    """El brazo del workspace scratch (``zarpazo.py``)."""
    return G(f'translate({x} {y})', P('M-30 -8 H30 V880 H-30 Z', ROJO, K, 8), pana(-22, 26, 6, 880, 11), manaza(PIEL, SOMBRA, K), P('M-34 -6 H34 V14 H-34 Z', ROJO2, K, 7))

# ---- cosas
def rayas(*l, c=AMARILLO): return capas([' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l)], [(K, 15), (c, 8)])
def cubo(x, y, r, c, giro=0): return G(f'translate({x} {y}) rotate({giro})', P(f'M{-r} {-r} H{r} V{r} H{-r} Z', c, K, 6), P(f'M{-r+5} {-r+5} H{r-5}', s='#FFFFFF', w=4, x=' opacity=".5"'))
def placa(c, claro): return G('', P('M-17 193 V187 H-5 V193 M5 193 V187 H17 V193', c, K, 5), P('M-25 193 H25 V216 H-25 Z', c, K, 6), P('M-20 198 H20', s=claro, w=5))
NOVATO = P('M-9 0 V-13 H9 V0 Z M0 0 V-10', VERDE, K, 5)+P('M-17 -13 V-29 H17 V-13 Z', AMARILLO, K, 5)+P('M-9 -12 V-30 H9 V-12 Z', CIELO, K, 5)+P('M-10 -32 V-44 Q-10 -48 -6 -48 H6 Q10 -48 10 -44 V-32 Z', AMARILLO, K, 5)+P('M-3 -41 V-39 M4 -41 V-39', s=K, w=3.5)      # el muñeco de fábrica: amarillo, azul y verde

fijo = lambda v: v if callable(v) else lambda f: v
class Rizos(Gato):
    marco = 'translate(180 207) scale(.9) translate(-180 -207)'
    borde, color1, color2 = K, AMARILLO, CIELO
    def reposo(self): return foto(self.monta(), 0)
    def cabeza(self, cara_=None, pelo={}, **mov): return grupo(Pieza(CRANEO), cara_ or cara(), Pieza(MELENA, **{'eje': (172, 60)} | pelo), **{'eje': (180, 190)} | mov)
    def apoyada(self, lado, alza=0):
        x = 180+lado*132; return G(f'translate(0 {-alza})' if alza else '', P(f'M{x-25} 224 V180 Q{x-25} 175 {x-20} 175 H{x+20} Q{x+25} 175 {x+25} 180 V224 Z', ROJO, K, 7)+P(f'M{x-21} 188 H{x+21} V222 H{x-21} Z', PIEL)+P(f'M{x-25} 187 H{x+25}', s=K, w=5)+P(f'M{x-9} 210 V222 M{x+1} 210 V222 M{x+11} 210 V222', s=SOMBRA, w=4))
    def palma(self, lado, alza=100, giro=0): x = 180+lado*144; return G(f'rotate({giro} {x} 214)' if giro else '', bloque(x, 214-alza, alza+60))
    def brazo(self, lado, u=0, giro=0):
        """La mano apoyada se hunde tras la barra y sale el brazo en alto; ``u``: cuánto, de 0 a 1."""
        u = fijo(u); return grupo(Pieza(self.apoyada(lado), y=lambda f: 60*min(1, max(0, 3*u(f)))), Pieza(self.palma(lado), eje=(180+lado*144, 224), quieta=0, corta=True, ve=lambda f: int(u(f) > .02), y=lambda f: 160*(1-u(f)), giro=giro))
    def monta(self, cabeza=None, cuerpo={}, izq=(), der=()): return [Pieza(TORSO, **cuerpo), cabeza or self.cabeza(), self.brazo(-1, *izq), self.brazo(1, *der)]
    def fotos(self, l, n, desde=0): return [self.svg(foto(l, (k+desde)/n)) for k in range(n)]
    def pose(self, *encima, atras='', **p): return self.svg(atras, foto(self.monta(**p), 0), *encima)

    # ---- teclear
    def hablando(self):                 # tieso: solo le brincan el pelo y la calcomanía de la cara, que al final se le tuerce
        q = lambda y, *c, giro=0, tuerce=0: foto([Pieza(TORSO), self.cabeza(cara(*c, giro=tuerce), pelo=dict(y=-y, giro=giro))], 0)
        return self.dichos(q(0), q(5, 'calma', 'o'), q(13, 'calma', 'abierta', -5), q(3, 'guino'), q(9, 'calma', 'dientes', giro=-3), q(34, 'cerrado', 'abierta', -9, giro=9, tuerce=-13))
    def patas(self):
        q = lambda c: foto([Pieza(TORSO), self.cabeza(c)], 0)
        return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), q(cara(y=6)), q(cara('cerrado', 'dientes', -7, y=3)), self.apoyada, self.arriba)
    def teclear(self):                  # de respaldo
        return [self.svg(foto(self.monta(self.cabeza(cara(y=6), giro=l*3), izq=(int(l > 0),), der=(int(l < 0),)), 0), top=0, bajo=BAJO) for l in (-1, 1)]

    # ---- por piezas
    def fluido(self): return {'idle': (self.tornamesa(), 3600, 90, 0), 'pensar': (self.carrera(), 4000, 96, 350), 'caminar': (self.paseo(), 960, 32, 0), 'caricia': (self.despegue(), 3000, 100, 0),
        'bailar': (self.peluca(), 2720, 96, 350, 4), 'saludar': (self.entrega(), 2600, 104, 0, 0, 1)}
    def tornamesa(self):                # la cabeza da la vuelta entera, como en el catálogo, y vuelve con la misma cara
        a = tramo((.1, 0), (.16, -9), (.66, 372), (.74, 360)); ceja = tramo((.76, 0), (.8, -9), (.84, 0), (.88, -9), (.95, 0)); g = lambda f: math.radians(a(f))
        return self.monta(self.cabeza(cara({'calma': entre((0, .8), (.92, 2)), 'guino': entre((.8, .92))}, ceja=ceja, **gira(a)), dict(x=lambda f: 7*math.sin(g(f)), sx=lambda f: 1-.05*math.sin(g(f)/2)**2), giro=lambda f: 2.5*math.sin(g(f))))
    def carrera(self):                  # una carrera de obstáculos de novatos, y uno de los bloques es él
        P_ = [(8, 280), (8, 142), (26, 60), (100, 12), (180, -2), (262, 12), (338, 60), (350, 142), (350, 280)]; n = len(P_)-1
        def sitio(u):
            u = u % 1*n; k = min(n-1, int(u)); t = max(0, (u-k-.3)/.7); (a, b), (c, d) = P_[k], P_[k+1]; return a+(c-a)*t, b+(d-b)*t-4*34*t*(1-t), t
        novato = lambda fase: Pieza(NOVATO, eje=(0, 0), quieta=0, sx=1.2, x=lambda f: sitio(f+fase)[0], y=lambda f: sitio(f+fase)[1]+12*(.3 < (f+fase) % 1 < .7), sy=lambda f: 1.2-.18*math.sin(math.pi*min(1, ((f+fase) % 1*n % 1)/.3)), giro=lambda f: 9*math.sin(math.pi*sitio(f+fase)[2]))
        pisa = lambda f: max(math.sin(math.pi*min(1, ((f+q) % 1*n % 1)/.3))*(2.9 < (f+q) % 1*n < 5.4) for q in (0, .5))
        sigue = lambda f: tramo((0, 0), (.16, 3), (.27, -13), (.5, 0))(f*2 % 1/2)
        bloq = lambda x, y, c: Pieza(P(f'M{x-20} {y} H{x+20} V{y+18} H{x-20} Z', c, K, 6), eje=(x, y), quieta=0, y=lambda f: 2.5*onda(f, 2, x/360))
        dedos = lambda f: -9*max(0, onda(f, 8))*(f % .5 < .25)
        l = self.monta(self.cabeza(cara(x=sigue, y=-4, ceja=lambda f: -8*pisa(f)), dict(sy=lambda f: 1-.05*pisa(f), eje=(172, 100)), y=lambda f: 12+3*pisa(f)))
        l[3] = Pieza(self.apoyada(1), y=dedos)
        return [bloq(8, 142, CIELO), bloq(26, 60, VERDE), bloq(338, 60, AMARILLO), bloq(350, 142, ROJO2), *l, novato(0), novato(.5)]
    def despegue(self):                 # la mano se le lleva la cara pegada y se la devuelve del revés
        frota = tramo((.1, 0), (.14, 1), (.24, 1), (.28, 0)); quita, pone = .4, .7
        mx = tramo((.24, 170), (.33, 190), (.42, 197), (.52, 286), (.62, 286), (.69, 197), (.74, 197), (.86, 296)); my = tramo((0, -330), (.1, -118), (.27, -112), (.36, 0), (.41, 4), (.52, -74), (.62, -74), (.69, 0), (.73, 0), (.86, -330), (1, -330))
        vuelta = tramo((.76, 180), (.86, -16), (.91, 7), (.95, 0)); busca = tramo((.46, 0), (.51, 1), (.6, 1), (.66, 0))
        suya = cara({'calma': entre((0, .12), (.28, 2)), 'cerrado': entre((.12, .28))}, ceja=tramo((.88, 0), (.92, -10), (.98, 0)), ve=entre((0, quita), (pone, 2)), corta=True, giro=lambda f: vuelta(f) if f > .5 else 0)
        amigo = Pieza(capas('M0 80 V-300', [(K, 56), (CIELO, 42)])+G('translate(0 116) scale(1.6) translate(0 -112)', mano(0, 124, manga=CIELO, borde=K, piel='#FFE3C2')), eje=(0, 110), giro=lambda f: 7*onda(f, 14)*frota(f)+8*busca(f))
        pegada = Pieza(G('translate(0 100) scale(.66) translate(-197 -112)', foto([cara()], 0)), corta=True, quieta=0, ve=entre((quita, pone)), eje=(0, 104), giro=lambda f: 8*busca(f)+180*suave((f-.56)/.08))
        manos = grupo(amigo, pegada, quieta=0, corta=True, ve=entre((.004, .87)), x=mx, y=my)
        pop = lambda x, y, q: Pieza(corazon(0, 0, 1.25, borde=K), eje=(0, 0), quieta=0, x=x, y=lambda f: y-34*suave((f-q)/.12), ve=tramo((q, 0), (q+.02, 1), (q+.08, 1), (q+.12, 0)))
        return [*self.monta(self.cabeza(suya, dict(x=lambda f: 9*onda(f, 14)*frota(f)), y=lambda f: 6*frota(f)+9*max(0, 1-abs(f-.7)/.03), giro=lambda f: 2.5*onda(f, 14)*frota(f)+9*busca(f))), manos, pop(38, 40, .84), pop(326, 30, .87)]
    def peluca(self):                   # en cada golpe el pelo salta, da una pirueta y le cae en la cabeza
        t = lambda f: f*4 % 1; aire = lambda f: 4*t(f)*(1-t(f)); d = lambda f: math.cos(math.pi*4*f); sube = lambda l: lambda f: .62+.38*l*d(f)
        ojos = {'calma': entre((0, .22), (.47, .72)), 'cerrado': entre((.22, .47)), 'guino': entre((.72, 2))}; bocas = {'sonrisa': entre((0, .47), (.97, 2)), 'dientes': entre((.47, .97))}
        cae = lambda f: max(0, 1-min(t(f), 1-t(f))/.12)
        return self.monta(self.cabeza(cara(ojos, bocas, lambda f: -6*cae(f), x=lambda f: 7*d(f)-4), dict(y=lambda f: -74*aire(f), sx=lambda f: math.cos(math.tau*suave(t(f))) if abs(math.cos(math.tau*suave(t(f)))) > .06 else .06, sy=lambda f: 1-.1*cae(f), eje=(172, 90)),
            x=lambda f: 8*d(f), y=lambda f: 14*aire(f), giro=lambda f: 6*d(f), sx=.86, sy=.86), dict(sy=lambda f: 1-.12*aire(f)), (sube(-1), lambda f: 7*d(f)), (sube(1), lambda f: 7*d(f)))
    def entrega(self):                  # llega desmontado: caen el torso, los brazos, la cabeza y el pelo, y al final se le pega la cara
        cae = lambda a, b, bota=16: tramo((a, -330), (b, 0), (b+.035, -bota), (b+.07, 0)); golpe = lambda b, s: tramo((b-.005, 1), (b+.015, 1-s), (b+.06, 1+s*.3), (b+.1, 1))
        pega = .5; hola = tramo((.6, 0), (.66, 1), (.92, 1), (.98, 0)); vuela = tramo((pega-.12, 0), (pega, 1)); ladea = lambda f: 13*onda(f, 9, .3)*suave((f-.65)/.03)*suave((.93-f)/.03)
        suya = cara({'calma': entre((0, .7), (.86, 2)), 'guino': entre((.7, .86))}, {'sonrisa': entre((0, .64), (.92, 2)), 'dientes': entre((.64, .92))}, tramo((.54, 0), (.58, -11), (.62, 0)), corta=True, ve=entre((pega-.12, 2)), x=lambda f: 150*(1-vuela(f)), y=lambda f: -130*(1-vuela(f)), giro=lambda f: 200*(1-vuela(f)), sx=(s := lambda f: .45+.55*vuela(f)+.22*max(0, 1-abs(f-pega-.02)/.03)), sy=s)
        cab = grupo(Pieza(CRANEO), Pieza(MELENA, eje=(172, 100), y=cae(.27, .37, 22), sy=golpe(.37, .2)), suya, eje=(180, 190), y=cae(.14, .25, 20), sy=golpe(.25, .12), giro=lambda f: ladea(f)*.3-8*max(0, 1-abs(f-pega-.02)/.04))
        l = [Pieza(TORSO, y=cae(0, .09), sy=golpe(.09, .2)), cab, grupo(self.brazo(-1), y=cae(.06, .15)), grupo(self.brazo(1, hola, ladea), y=cae(.1, .19))]
        chispa = Pieza(rayas((70, 176, 44, 188), (292, 60, 322, 44), (300, 110, 334, 108), (60, 60, 34, 46), (56, 110, 22, 110)), eje=(180, 110), quieta=0, corta=True, ve=entre((pega, pega+.09)), sx=(z := tramo((pega, .8), (pega+.08, 1.08))), sy=z)
        return [*l, chispa]

    # ---- de cuerpo entero: brazos y piernas tiesos, y el suelo se le va poniendo delante
    def paseo(self, suelo=True):
        ang = lambda f: 32*onda(f); L = 54; baja = lambda f: L*(1-math.cos(math.radians(ang(f)))); cy = 139
        def pierna(x, s, c, c2): return Pieza(caja(x-15, cy-4, 30, L+4, c)+P(f'M{x-11} {cy+L-9} H{x+11}', s=c2, w=8), eje=(x, cy), giro=lambda f: s*ang(f), y=lambda f: -8*max(0, -s*onda(f, 1, .25)))
        def brazo(x, s, c): return Pieza(caja(x-13, 82, 26, 60, c)+(pana(x-6, x+9, 88, 122, 6) if c == ROJO else '')+P(f'M{x-10} 127 H{x+10} V139 H{x-10} Z', PIEL)+P(f'M{x-13} 125 H{x+13}', s=K, w=5), eje=(x, 90), giro=lambda f: s*1.15*ang(f))
        torso = Pieza(caja(136, 80, 66, 62, ROJO)+pana(143, 200, 86, 139, 8)+P('M154 83 H198 C196 97 188 103 176 103 C164 103 156 97 154 83 Z', AZUL)+P('M136 136 H202', s=AZUL2, w=9))
        c = lambda *r: cara(*r, x=3, ceja=lambda f: -7*max(0, onda(f, 1, -.1)))
        cab = grupo(self.cabeza(c(), dict(y=lambda f: -5*max(0, onda(f, 2, .1))), x=-10, y=-106, sx=.64, sy=.64), eje=(170, 84), giro=lambda f: 2.5*onda(f, 1, .15))
        cuerpo = grupo(brazo(188, 1, PANA), pierna(182, -1, AZUL2, '#8C9BC4'), pierna(154, 1, AZUL, '#FFFFFF'), torso, cab, brazo(150, -1, ROJO), y=baja)
        def losa(i):                    # sube de golpe por delante y se hunde por detrás; al cerrar la vuelta, su sitio lo toma la de dos más allá, que es igual
            x = lambda f: 8+57*i-114*f; return Pieza(placa(*((AMARILLO, '#FFF0B0'), (VERDE, '#C8EFA0'))[i % 2]), eje=(0, 207), quieta=0, corta=True, ve=lambda f: int(f < 1), x=x, y=lambda f: 46*suave((x(f)-286)/56)-9*max(0, 1-abs(x(f)-280)/16)+46*suave((50-x(f))/56), giro=lambda f: -24*suave((50-x(f))/56))
        return [*(losa(i) for i in range(8) if suelo), cuerpo]
    def caminar(self): return self.fotos(self.paseo(), 8)
    def transformar(self):              # se pliega en un cubo con su cara, y sale andando de él
        caja_ = G('translate(172 122) rotate(-8)', P('M-88 -84 L-62 -112 H116 L88 -84 Z', RIZO, K, 8), P('M88 -84 L116 -112 V52 L88 84 Z', PANA, K, 8), P('M-88 -84 H88 V84 H-88 Z', PIEL, K, 8),
            P('M-84 36 H84 V80 H-84 Z', ROJO), pana(-74, 80, 44, 78, 12), P('M-88 36 H88', s=K, w=7), P('M-34 40 H42 C38 58 24 66 4 66 C-16 66 -30 58 -34 40 Z', AZUL), G('translate(6 -18) scale(.98) translate(-197 -114)', foto([cara()], 0)),
            P('M-84 -80 H84 V-62 L66 -50 L52 -64 L34 -52 L16 -66 L-6 -54 L-26 -66 L-44 -48 L-58 -60 L-70 -36 L-84 -40 Z', PELO), P('M-72 -72 H-46 M-20 -74 H12 M40 -72 H70', s=CLARO, w=7), P('M-40 -98 H-14 M20 -98 H48', s=CLARO, w=8))
        return [self.svg(aplasta(1.14, .74, foto(self.monta(self.cabeza(cara('cerrado', ceja=-4))), 0))),
            self.svg(caja_, rayas((44, 40, 22, 22), (316, 30, 338, 10), (30, 120, 2, 122), (332, 116, 360, 112))),
            self.svg(aplasta(1.12, .84, foto(self.paseo(False), .12)), cubo(52, 150, 15, ROJO, 20), cubo(312, 140, 17, PIEL, -14), cubo(330, 60, 12, AZUL, 30), cubo(34, 66, 12, RIZO, -24))]

    # ---- cuadros
    def idle(self): return {1: self.svg(self.reposo(), top=0)} | {k+2: self.svg(foto(self.tornamesa(), f)) for k, f in enumerate((.3, .37, .46, .54, .84, 1))}
    def saludar(self): return [self.svg(foto(self.entrega(), f)) for f in (.05, .2, .31, .46, .52, .7, .76, .82)]
    def pensar(self): return self.fotos(self.carrera(), 8)
    def caricia(self): return [self.svg(foto(self.despegue(), f)) for f in (.18, .38, .57, .72, .79, .93)]
    def bailar(self): return self.fotos(self.peluca(), 8)
    def despedir(self):                 # dice adiós, se desmonta y queda la cabeza en el montón, con la misma cara
        adios = lambda g, o: self.pose(cabeza=self.cabeza(cara(o, 'dientes', -6), giro=g/4), der=(1, g))
        brazo = lambda x, y, g: G(f'translate({x} {y}) rotate({g}) translate(-324 -160)', bloque(324, 114, 92))
        torso = lambda x, y, g: G(f'translate({x} {y}) rotate({g})', caja(-70, -36, 140, 72, ROJO, 7), P('M-62 -29 H62', s=ROJO2, w=6), pana(-60, 66, -20, 32), P('M-34 -33 H34 C31 -13 18 -4 0 -4 C-18 -4 -31 -13 -34 -33 Z', AZUL, AZUL2, 5))
        testa = lambda x, y, g, pelo, **c: foto([self.cabeza(cara(**c), pelo, x=x, y=y, giro=g, sx=.86, sy=.86)], 0)
        peluca = lambda g: G(f'translate(276 142) rotate({g}) scale(.62) translate(-172 -76)', MELENA)
        return [adios(-12, 'calma'), adios(13, 'guino'),
            self.svg(brazo(34, 110, -34), brazo(326, 104, 36), torso(180, 196, 0), testa(0, -20, 0, dict(y=-34, giro=-6), ceja=-8), rayas((112, 176, 84, 184), (248, 176, 276, 184))),
            self.svg(brazo(30, 152, -68), brazo(330, 148, 74), torso(176, 206, 7), testa(8, 0, 13, dict(y=-46, x=18, giro=16), ceja=-8)),
            self.svg(brazo(40, 190, -84), torso(236, 204, -8), brazo(330, 186, 78), testa(-30, 0, -22, dict(y=-20, x=66, giro=30), ceja=-8)),
            self.svg(brazo(42, 196, -88), brazo(320, 196, 86), torso(262, 210, -5), testa(-46, 2, -13, dict(ve=0)), peluca(12)),
            self.svg(brazo(42, 196, -88), brazo(320, 196, 86), torso(262, 210, -5), testa(-46, 2, -13, dict(ve=0), ojos='guino', ceja=-9), peluca(4))]

if __name__ == '__main__': Rizos.principal()
