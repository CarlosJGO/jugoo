"""Dibuja los estados del capibara: python3 libreto/capibara.py shell/assets/cat/keyboard/capibara [estado…]

El del meme. Sin original en SVG: se dibuja todo, también idle/1 y teclear.
Idea: pase lo que pase, él ni se inmuta. Las gafas van en la frente, y se las baja cuando toca tener estilo.
"""
import math
from gatolib import aplasta, dentro, foto, grupo, vuelta, BAJO, C, G, Gato, P, Pieza, capas, corazon, entre, estrella, mano, nota

K, PELO, CLARO, MORRO, OSCURO = '#2B1810', '#B9824C', '#D3A06A', '#8E5D38', '#5F3B24'
LENTE, REFLEJO, ORO, ORO2 = '#262A45', '#8FE3FF', '#F5C542', '#FFE99A'
ROJO, ROJO2, NARANJA, HOJA, TALLO = '#D8304A', '#A31C36', '#FF9A2E', '#6FBF4A', '#1F5A2B'
CROCO, CROCO2, PANZA, FAUCES, DIENTE = '#5FA84E', '#3F7D3A', '#CFE08A', '#6E1626', '#FFF8E0'
ESPIGA, SECO, SECO2, ROSA, AZUL = '#E9C46A', '#B98A4E', '#7A5429', '#F08A8A', '#58B8F0'
ARRIBA, CHICAS = -35, .8                # las gafas en la frente, respecto a los ojos

# ---- cosas
def gafas(y=ARRIBA, giro=0, x=0):       # en la frente, más pequeñas, para que asomen las orejas
    l = lambda s: P(f'M{180+s*10} 74 L{180+s*74} 70 C{180+s*76} 94 {180+s*66} 106 {180+s*44} 106 C{180+s*22} 106 {180+s*12} 96 {180+s*10} 74 Z', LENTE, K, 7)
    return G(f'translate({x:g} {y:g}) rotate({giro:g} 180 88) translate(180 88) scale({CHICAS if y == ARRIBA else 1}) translate(-180 -88)', P('M168 78 H192', s=K, w=11), l(-1), l(1), P('M130 80 L118 95 M146 80 L132 98 M228 80 L216 95 M244 80 L230 98', s=REFLEJO, w=5))
def espiga(giro=0): return G(f'rotate({giro:g} 202 160)', capas('M202 160 C224 160 244 152 262 134', [(K, 11), (ESPIGA, 5)]), P('M254 144 C254 128 268 112 286 106 C290 124 278 142 260 148 Z', ESPIGA, K, 5), P('M264 138 L276 120', s=SECO, w=4))
def pajaro(x, y, vuela=0, giro=0):
    ala = P('M-4 0 C-16 -30 -34 -30 -38 -22 C-30 -4 -18 6 -4 6 Z', '#2F86C9', K, 5) if vuela else P('M-14 -2 C-4 -10 8 -4 8 4 C0 12 -12 8 -14 -2 Z', '#2F86C9', K, 4)
    return G(f'translate({x} {y}) rotate({giro})', P('M-6 14 V22 M5 14 V22', s=K, w=5), P('M-22 -2 L-40 -8 L-36 6 Z', AZUL, K, 5), P('M-24 2 C-22 -12 -8 -12 0 -20 C10 -30 28 -22 26 -8 C26 10 10 18 -4 16 C-16 15 -24 10 -24 2 Z', AZUL, K, 6), P('M25 -14 L39 -9 L25 -3 Z', NARANJA, K, 4), C(14, -12, 3.5, 3.5, K), ala)
def mandarina(x, y, giro=0): return G(f'translate({x} {y}) rotate({giro})', C(0, 0, 21, 18, NARANJA, K, 6), P('M-11 -5 C-9 -10 -5 -11 -2 -11', s='#FFD08A', w=5), P('M1 -15 C6 -27 18 -27 23 -22 C18 -13 10 -11 1 -15 Z', HOJA, K, 4))
def alfombra(a, b): return P(f'M{a} 197 H{b} V214 H{a} Z', ROJO, K, 6)+P(f'M{a} 203 H{b}', s=ORO, w=4)
def rollo(x, r):
    y = 207-r; d = 'M'+' L'.join(f'{x+r*.8*(1-t/26)*math.cos(t*.62):.1f} {y+r*.8*(1-t/26)*math.sin(t*.62):.1f}' for t in range(24))
    return C(x, y, r, r, ROJO, K, 7)+P(d, s=ROJO2, w=5)
def rayas(*l, c=ORO2): return capas([' '.join(f'M{a} {b} L{x} {y}' for a, b, x, y in l)], [(K, 15), (c, 8)])
def rodadora(x, y, giro, s):
    aro = lambda g: 'M'+' L'.join(f'{19*math.cos(t)*math.cos(g)-8*math.sin(t)*math.sin(g):.1f} {19*math.cos(t)*math.sin(g)+8*math.sin(t)*math.cos(g):.1f}' for t in (k*math.tau/16 for k in range(16)))+' Z'
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro:.0f}) scale({s:.2f})', C(0, 0, 20, 20, ESPIGA, SECO2, 5), P(' '.join(aro(g) for g in (.3, 1.35, 2.4)), s=SECO2, w=3.5), P('M-15 -15 Q-24 -16 -25 -23 M22 4 Q28 8 27 15 M-8 21 Q-10 28 -17 28', s=SECO2, w=4.5))
def dientes(a, b, y, alto, n):
    p = (b-a)/n; return P(f'M{a} {y} '+' '.join(f'L{a+p*(k+.5):.1f} {y+alto} L{a+p*(k+1):.1f} {y}' for k in range(n))+' Z', DIENTE, K, 5)
def bulto(x, y): return C(x, y, 27, 27, CROCO, K, 7)+C(x, y+2, 15, 15, '#FFE45A', K, 5)+C(x, y+3, 4, 10, K)

class Capibara(Gato):
    marco, cx, borde, color1, color2 = '', 180, K, ORO, NARANJA
    movido = {'pensar': dict(fino=4), 'caminar': dict(fino=4)}
    def reposo(self): return self.busto()

    # ---- la cabeza
    def oreja(self, lado, giro=0):
        x = 180+lado*62; return G(f'rotate({lado*giro:g} {x-lado*4} 66)', P(f'M{x-lado*12} 62 C{x-lado*12} 38 {x+lado*4} 24 {x+lado*16} 30 C{x+lado*28} 40 {x+lado*20} 68 {x} 78 Z', PELO, K, 7), P(f'M{x+lado*1} 60 C{x+lado*1} 46 {x+lado*8} 38 {x+lado*13} 41 C{x+lado*18} 48 {x+lado*12} 60 {x+lado*4} 66 Z', OSCURO))
    def ojos(self, t, mira=(0, 0)):
        r = ''
        for s in (-1, 1):
            x, y = 180+s*50, 88
            if t in ('feliz', 'cerrado'): r += P(f'M{x-15} {y+5} C{x-8} {y-11} {x+8} {y-11} {x+15} {y+5}' if t == 'feliz' else f'M{x-15} {y} C{x-8} {y+9} {x+8} {y+9} {x+15} {y}', s=K, w=8); continue
            a = {'calma': 0, 'abierto': -7}[t]              # el párpado a media asta
            r += G('', P(f'M{x-14} {y+a} C{x-14} {y+19} {x+14} {y+19} {x+14} {y+a} Z', '#FFFFFF', K, 5), C(x+mira[0], y+6+a*.5+mira[1], 7, 7, K), P(f'M{x-19} {y+a} H{x+19}', s=K, w=9))
        return r
    def boca(self, t):
        if t == 'w': return P('M180 142 V157 M156 161 C166 164 174 162 180 157 C186 162 194 164 204 161', s=K, w=6)
        if t == 'mastica': return P('M180 142 V154 M160 158 C168 152 176 166 184 158 C190 152 198 158 202 162', s=K, w=6)
        return P('M150 150 C162 142 198 142 210 150 C218 178 204 190 180 190 C156 190 142 178 150 150 Z', FAUCES, K, 6)+P('M170 148 H190 V161 H170 Z M180 148 V160', DIENTE, K, 4)
    def cabeza(self, ojo='calma', boca='w', mira=(0, 0), rubor=False, lentes=(ARRIBA, 0, 0), orejas=(0, 0), tallo=0):
        """``lentes``: (y, giro, x) de las gafas, 0 en los ojos; ``tallo``: giro de la espiga. Con None no salen."""
        testa = P('M124 54 C134 32 226 32 236 54 C243 68 246 86 251 104 C264 118 270 134 268 150 C265 178 232 188 180 188 C128 188 95 178 92 150 C90 134 96 118 109 104 C114 86 117 68 124 54 Z', PELO, K, 7)
        morro = P('M152 86 C156 76 204 76 208 86 C214 104 246 114 247 146 C247 172 216 179 180 179 C144 179 113 172 113 146 C114 114 146 104 152 86 Z', MORRO)
        nariz = P('M138 120 C144 104 216 104 222 120 C222 136 200 142 180 142 C160 142 138 136 138 120 Z', OSCURO)+P('M152 117 C158 121 160 126 158 131 M208 117 C202 121 200 126 202 131', s=K, w=9)
        r = C(115, 114, 11, 7, ROSA)+C(245, 114, 11, 7, ROSA) if rubor else ''
        return G('', self.oreja(-1, orejas[0]), self.oreja(1, orejas[1]), testa, morro, nariz, r, G('', self.ojos(ojo, mira)), G('', self.boca(boca)), '' if tallo is None else espiga(tallo), '' if lentes is None else gafas(*lentes))

    # ---- medio cuerpo tras la barra
    def cuerpo(self): return G('', P('M80 216 C80 184 108 166 144 164 H216 C252 166 280 184 280 216 Z', PELO, K, 7), P('M140 178 C146 206 214 206 220 178', s=K, w=17), P('M140 178 C146 206 214 206 220 178', s=ORO, w=9))
    def apoyada(self, lado, alza=0):
        x = 180+lado*122; return G(f'translate(0 {-alza})' if alza else '', P(f'M{x-29} 216 C{x-33} 186 {x-18} 173 {x} 173 C{x+18} 173 {x+33} 186 {x+29} 216 Z', PELO, K, 7), P(f'M{x-19} 207 V199 M{x} 207 V196 M{x+19} 207 V199', s=OSCURO, w=9))
    def palma(self, lado, alza, giro):
        x, y = 180+lado*122, 214-alza; d = f'M{x-17} {y+4} L{x-20} {y-9} M{x-6} {y-1} L{x-7} {y-17} M{x+6} {y-1} L{x+7} {y-17} M{x+17} {y+4} L{x+20} {y-9}'
        return G(f'rotate({giro} {x} 214)', P(d, s=K, w=22), P(f'M{x-24} {y+300} V{y+14} C{x-28} {y-8} {x+28} {y-8} {x+24} {y+14} V{y+300} Z', PELO, K, 7), P(d, s=PELO, w=14), C(x, y+15, 13, 10, MORRO), P(f'M{x-18} {y-6} h.1 M{x-7} {y-13} h.1 M{x+7} {y-13} h.1 M{x+18} {y-6} h.1', s=MORRO, w=8))
    def busto(self, x=0, y=0, giro=0, izq=0, der=0, encima='', **p):
        """``izq``/``der``: subida de la pata apoyada, (alza, giro) = palma, None = sin pata. ``encima``: lo que lleva en la cabeza."""
        b = lambda l, v: '' if v is None else self.palma(l, *v) if isinstance(v, tuple) else self.apoyada(l, v)
        return G(f'translate({x*.5:g} {max(0, y*.6):g})' if x or y > 0 else '', self.cuerpo())+G(f'translate({x:g} {y:g}) rotate({giro:g} 180 190)' if x or y or giro else '', self.cabeza(**p), encima)+b(-1, izq)+b(1, der)
    def capi(self, *encima_, atras='', top=55, **p): return self.svg(atras, self.busto(**p), *encima_, top=top)

    # ---- estados
    def idle(self):                     # mastica; se le posa un pájaro en la cabeza, y como si nada
        q = self.capi
        return {1: q(top=0), 2: q(boca='mastica', tallo=-16, y=3), 3: q(pajaro(196, -10, 1, -14), boca='w', tallo=8), 4: q(encima=pajaro(196, 19), y=5, boca='mastica', mira=(4, -4), tallo=-14),
            5: q(encima=pajaro(196, 19, 0, 14), y=5, ojo='cerrado', tallo=6), 6: q(pajaro(266, -16, 1, -20), boca='mastica', orejas=(0, 26), tallo=-10)}
    def hablando(self):                 # la cara ni se entera: habla la espiga, y al final se le caen las gafas en los ojos
        q = lambda boca, tallo=0, **p: self.busto(izq=None, der=None, boca=boca, tallo=tallo, **p)
        return self.dichos(q('w'), q('mastica', -12), q('abierta', -22), q('mastica', 8), q('abierta', 4), q('mastica', -30, lentes=(0, 0, 0), y=-3))
    def caras(self): return self.busto(izq=None, der=None, mira=(0, 3)), self.busto(izq=None, der=None, lentes=(0, 0, 0), boca='mastica', tallo=-14)
    def teclear(self):                  # de respaldo; lo que baja de 207 queda bajo el borde de la barra
        q = lambda **p: self.svg(self.busto(y=4, **p), top=0, bajo=BAJO)
        return [q(der=(76, 5), giro=-2, mira=(-3, 3)), q(izq=(76, -5), giro=2, lentes=(0, 0, 0), boca='mastica', tallo=-14)]
    def saludar(self):                  # le extienden la alfombra roja, llega sin mover un músculo y le caen las gafas
        roja = alfombra(-12, 372); q = lambda *e, **p: self.capi(*e, atras=roja, **p); fuera = lambda x, giro: self.svg(roja, G(f'translate({x} 0) rotate({giro} 180 207)', self.busto()))
        brillo = estrella(248, 62, 24, '#FFFFFF', K, 5)
        return [self.svg(alfombra(-12, 92), rollo(96, 52)), self.svg(roja, rollo(306, 30), G('translate(-228 0) rotate(-7 180 207)', self.busto())), fuera(-96, -9), fuera(10, 7),
            q(lentes=(-96, -24, 6), y=6, mira=(0, -4), tallo=10), q(lentes=(0, 0, 0), y=8), q(brillo, lentes=(0, 0, 0), y=-8, giro=-5, der=(92, 7), tallo=-14), q(lentes=(0, 0, 0), y=4, giro=2, der=(92, -7))]
    def enrollado(self, giro=0, x=0, *encima, **p):
        """La alfombra hecha un rollo tumbado, con la cabeza asomando por un lado y las patas por el otro."""
        pies = ''.join(P(f'M296 {y} H330 C346 {y} 346 {y+24} 330 {y+24} H296 Z', PELO, K, 7)+P(f'M334 {y+7} H341 M334 {y+17} H341', s=OSCURO, w=5) for y in (144, 174))
        tubo = P('M112 118 H304 C322 124 322 200 304 207 H112 Z', ROJO, K, 7)+P('M286 121 C298 134 298 192 286 204 M148 121 V204', s=ORO, w=8)+P('M176 146 H262 M176 176 H262', s=ROJO2, w=6)
        return self.svg(G(f'translate({x} 0)', pies, tubo, G(f'translate(92 {150}) rotate({giro}) scale(.68) translate(-180 -114)', self.cabeza(lentes=(0, 0, 0), **p))), *encima)
    def despedir(self):                 # se va como llegó: la alfombra se lo lleva enrollado, y a él le da igual
        roja = alfombra(-12, 372)
        return [self.capi(atras=roja, mira=(-5, 0)), self.capi(atras=roja, lentes=(0, 0, 0), y=7), self.svg(alfombra(-12, 250), G('translate(-20 12) rotate(-24 120 207)', self.busto(izq=None, der=None, lentes=(0, 0, 0))), rollo(300, 52)),
            self.enrollado(180, 6, rayas((40, 84, 22, 70), (92, 60, 90, 38))), self.enrollado(-70, 8, rayas((22, 74, 8, 60), (150, 90, 160, 70)), tallo=-10), self.enrollado(-6, 6)]
    def pensar(self):                   # bucle: en su cabeza solo pasa una planta rodadora
        nube = 'M104 24 C78 22 76 -8 98 -12 C98 -38 134 -46 150 -34 C168 -52 206 -50 220 -36 C242 -48 280 -40 282 -16 C306 -12 304 20 280 24 Z'
        def q(i):
            f = i/8; u = (f+.5) % 1; s = min(1, 9*u, 9*(1-u)); k = int(i) % 8
            boc = G('', C(268, 62, 6, 6, '#FFFFFF', K, 5), C(284, 43, 9, 8, '#FFFFFF', K, 5))+P(nube, '#FFFFFF', K, 7)+P('M112 13 H270', s='#D9C7A0', w=6)
            return self.svg(self.busto(y=24, ojo='cerrado' if k == 2 else 'calma', mira=(-6+12*u if s > .3 else 0, -3), boca='mastica' if k % 4 > 1 else 'w', tallo=9*math.sin(math.tau*f*2)), boc, rodadora(110+160*u, -8-9*abs(math.sin(3*math.pi*u)), 540*u, s) if s > .15 else '')
        return vuelta(q)
    def caricia(self):                  # en vez de caricias le apilan mandarinas; se come una sin cambiar de cara
        m = lambda x, y: mano(x, y, borde=K, manga='#6C7BE0'); A, B, D = 20, -10, -40
        return [self.capi(mandarina(180, A-2), m(180, -16), mira=(0, -4), y=3), self.capi(mandarina(182, B+4), m(182, -30), encima=mandarina(180, A), mira=(0, -4), y=10),
            self.capi(encima=mandarina(180, A)+mandarina(174, B, -6)+mandarina(164, D, -12), giro=-4, y=22, tallo=8), self.capi(encima=mandarina(180, A)+mandarina(187, B, 6)+mandarina(200, D, 14), giro=4, y=22, orejas=(0, 24), tallo=-8, mira=(3, -4)),
            self.capi(encima=mandarina(180, A)+mandarina(178, B)+mandarina(180, 166, 40), y=4, boca='abierta', tallo=None), self.capi(corazon(316, 30, 1.4, borde=K), encima=mandarina(180, A)+mandarina(181, B), y=10, ojo='feliz', boca='mastica', rubor=True)]

    # ---- de paseo, montado en un cocodrilo
    def perfil(self, tallo=0, giro=0):
        cab = G(f'rotate({giro:.1f} 140 96)', P('M136 52 C124 32 134 18 147 22 C160 26 162 42 156 50 Z', PELO, K, 6), P('M126 104 C116 70 128 42 158 40 C188 38 214 42 234 47 C250 52 254 64 253 84 C252 104 244 114 224 116 C196 121 158 124 140 118 Z', PELO, K, 7),
            P('M216 46.5 C240 50 250 56 249.5 84 C248 102 242 111 224 112.5 C208 110 206 66 216 46.5 Z', MORRO), P('M238 62 C234 65 233 69 235 74', s=K, w=8), P('M248 94 C236 99 222 98 212 92', s=K, w=6),
            G(f'rotate({tallo:.1f} 240 98)', capas('M240 98 C256 100 268 94 280 82', [(K, 11), (ESPIGA, 5)]), P('M274 90 C274 76 286 64 302 60 C304 76 294 90 278 94 Z', ESPIGA, K, 5)), P('M146 62 H176', s=K, w=9), P('M168 58 L208 60 C210 80 202 88 188 88 C174 88 168 78 168 58 Z', LENTE, K, 6), P('M186 65 L177 79 M197 66 L188 81', s=REFLEJO, w=5))
        lomo = P('M46 166 C22 118 48 76 100 74 C136 74 160 96 164 166 Z', PELO, K, 7)+P('M66 160 C62 132 82 118 104 124 C124 132 124 150 118 162', s=OSCURO, w=6)+P('M130 82 C138 104 156 112 170 112', s=K, w=15)+P('M130 82 C138 104 156 112 170 112', s=ORO, w=8)
        pies = P('M84 154 H122 C136 154 136 172 122 172 H84 Z M140 154 H174 C188 154 188 172 174 172 H140 Z', PELO, K, 6)
        return G('', lomo, cab, pies)
    def montado(self, i, *encima):
        f = i/8; v = math.sin(math.tau*f); y = -11+2.5*math.sin(math.tau*f*2)
        def pata(hx, u, c):             # hacia atrás apoyada y hacia delante en el aire
            u %= 1; x, py, g = (hx+17-34*u*2, 200, 0) if u < .5 else (hx-17+34*(u-.5)*2, 200-13*math.sin(math.pi*(u-.5)*2), 14*math.sin(math.pi*(u-.5)*2))
            return G('', capas(f'M{hx} {178+y:.1f} L{x:.1f} {py-6:.1f}', [(K, 30), (c, 19)]), G(f'translate({x:.1f} {py:.1f}) rotate({-g:.0f})', P('M-13 5 C-14 -8 8 -9 22 -2 C26 1 25 5 22 5 Z', c, K, 6)))
        cola = G(f'translate(0 {y:.1f}) rotate({5*v:.1f} 70 176)', P('M84 158 C54 158 32 150 6 122 C4 160 34 196 84 196 Z', CROCO, K, 7), P('M20 142 L16 128 M40 156 L40 142', s=CROCO2, w=7))
        cuerpo = G(f'translate(0 {y:.1f})', P('M62 196 C52 176 60 160 84 158 H222 C240 160 246 176 240 196 C200 204 100 204 62 196 Z', CROCO, K, 7), P('M74 190 C110 197 190 197 232 190', s=PANZA, w=9))
        cabeza = G(f'translate(0 {y:.1f}) rotate({2.5*math.sin(math.tau*f+1):.1f} 224 176)', P('M214 200 C206 176 214 158 232 154 C238 134 264 134 268 152 C296 158 322 160 344 160 C360 164 360 180 350 184 L346 198 C310 206 250 208 214 200 Z', CROCO, K, 7),
            dientes(262, 344, 181, 13, 6), P('M246 176 C254 182 262 181 350 181', s=K, w=6), C(251, 151, 9, 9, '#FFE45A', K, 5), P('M239 147 H263', s=K, w=8), P('M340 167 h.1', s=K, w=8))
        lejos = pata(122, f+.25, CROCO2)+pata(232, f+.75, CROCO2); cerca = pata(88, f+.5, CROCO)+pata(198, f, CROCO)
        return self.svg(aplasta(.93, .93, cola, lejos, cuerpo, G(f'translate(0 {y+1.7*math.sin(math.tau*f*2)-2:.1f})', self.perfil(8*v, 2*v)), cabeza, cerca, *encima))
    def caminar(self): return vuelta(self.montado)
    def transformar(self):              # un cocodrilo se lo come de un bocado, y sale montado en él
        abre = self.svg(bulto(112, -14), bulto(248, -14), P('M52 214 C36 120 50 0 110 -6 H250 C310 0 324 120 308 214 Z', CROCO, K, 7), P('M74 214 C64 130 74 44 116 36 H244 C286 44 296 130 286 214 Z', FAUCES, K, 6), dientes(92, 268, 38, 24, 6), self.busto(y=28, izq=None, der=None, lentes=(0, 0, 0)),
            P('M44 218 C44 188 60 184 80 184 H280 C300 184 316 188 316 218 Z', CROCO, K, 7), dientes(76, 284, 185, -22, 7))
        cierra = self.svg(bulto(118, 38), bulto(242, 38), P('M40 214 C24 150 60 58 122 52 H238 C300 58 336 150 320 214 Z', CROCO, K, 7), P('M150 76 C146 84 148 90 154 92 M210 76 C214 84 212 90 206 92', s=K, w=8), P('M66 104 L76 96 M294 104 L284 96 M168 58 H192', s=CROCO2, w=8),
            dientes(62, 298, 140, 24, 8), P('M44 128 C54 142 62 140 80 140 H280 C298 140 306 142 316 128', s=K, w=8), G('translate(4 -14)', espiga(10)), P('M96 190 H264', s=PANZA, w=11))
        return [abre, cierra, self.svg(aplasta(1.05, .88, dentro(self.montado(1))))]

    # ---- bailar, a mano: el cuello sube y baja como un acordeón y la cara no se entera
    def baile(self):
        x = lambda f: 26*math.cos(math.tau*2*f); y = lambda f: -14-34*math.cos(math.tau*4*f)
        base, alto = 196, 100; largo = lambda f: base-(158+y(f)); giro = lambda f: math.degrees(math.atan2(x(f), largo(f)))
        cuello = P(f'M132 {base+8} C142 {base-30} 142 {base-70} 138 {base-alto} H222 C218 {base-70} 218 {base-30} 228 {base+8} Z', PELO, K, 7)+P(' '.join(f'M150 {v} C164 {v+7} 196 {v+7} 210 {v}' for v in (186, 166, 146, 126)), s=OSCURO, w=5)
        cadena = P('M138 192 C150 212 210 212 222 192', s=K, w=17)+P('M138 192 C150 212 210 212 222 192', s=ORO, w=9)
        lomo = P('M80 216 C80 184 108 166 144 164 H216 C252 166 280 184 280 216 Z', PELO, K, 7)
        suena = lambda a, d, c: Pieza(nota(a, 6, c, K), quieta=0, eje=(a, -10), y=lambda f: -12*math.sin(math.pi*min(1, ((f-d) % .5)/.25)), ve=entre(*((d+k, d+k+.25) for k in (0, .5))), corta=True)
        pie = lambda l: Pieza(self.apoyada(l), y=lambda f: -9*max(0, l*math.cos(math.tau*2*f)))
        cab = grupo(Pieza(self.cabeza(lentes=None, tallo=None)), Pieza(espiga(), eje=(202, 160), giro=lambda f: 12*math.cos(math.tau*2*f+.8)), Pieza(gafas(0), eje=(180, 88), sx=1, sy=1, y=0, reposo={'y': ARRIBA, 'sx': CHICAS, 'sy': CHICAS}), x=x, y=y, giro=lambda f: .25*giro(f), eje=(180, 170))
        return [Pieza(lomo), Pieza(cuello, eje=(180, base), sy=lambda f: max(.2, largo(f)/alto), giro=giro, reposo={'sy': .3}), Pieza(cadena), cab, pie(-1), pie(1), suena(34, 0, ORO), suena(306, .25, NARANJA)]
    def bailar(self): return [self.svg(foto(self.baile(), i/8)) for i in range(8)]
    def fluido(self):
        self.movido = self.movido | {'bailar': None}
        return super().fluido() | {'bailar': (self.baile(), 2720, 48, 350, 4)}

if __name__ == '__main__': Capibara.principal()
