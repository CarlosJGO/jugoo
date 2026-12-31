"""Dibuja los estados del gato morado: python3 libreto/morado.py shell/assets/cat/keyboard/morado [estado…]

idle/1 y teclear/1-2 son los originales y no se tocan; de ellos salen las piezas.
Idea: un soñador que vive en las nubes. La estrella de su cola va por libre, llega en un
meteorito, mira la luna, pasea sobre un planeta y al irse se queda de constelación.
"""
import math
from pathlib import Path
from gatolib import C, G, Gato, Original, P, Pieza, capas, con_brazo, curva, entre, estrella, grupo, linea, mano, onda, silueta, suave, tramo

A = Path(__file__).parents[1]/'shell/assets/cat/keyboard/morado'
O, T, U = Original(A/'idle/1.svg'), Original(A/'teclear/1.svg'), Original(A/'teclear/2.svg')
K, ORO, ROSA, CIELO, LILA, NOCHE = '#140a26', '#FFD36B', '#FF6FAE', '#A5D6FF', '#7B55E0', '#35249A'
GL = '<radialGradient id="po"><stop offset="0" stop-color="#FFF3C4" stop-opacity=".95"/><stop offset=".45" stop-color="#FFC24D" stop-opacity=".5"/><stop offset="1" stop-color="#FF7A2B" stop-opacity="0"/></radialGradient></defs>'

def cinco(x, y, s=1, g=0, c=ORO):       # la estrella de cinco puntas de la cola
    d = ' L'.join(f'{(28 if i % 2 == 0 else 14)*math.sin(math.pi*i/5):.1f} {-(28 if i % 2 == 0 else 14)*math.cos(math.pi*i/5):.1f}' for i in range(10))
    return G(f'translate({x:.1f} {y:.1f}) rotate({g:g}) scale({s:g})', P(f'M{d} Z', c, K, 8))
def polvo(l): return ''.join(estrella(x, y, r, (ORO, '#fff', ROSA)[i % 3], K, 5) for i, (x, y, r) in enumerate(l))
def aro(x, y, rx, ry, g, delante, w=11):
    d = f'M{-rx} 0 A{rx} {ry} 0 0 {0 if delante else 1} {rx} 0'
    return G(f'translate({x} {y}) rotate({g})', capas(d, [(K, w+10), ('#FFC24D', w)]), P(d, s='#FFE9A8', w=w*.3))

class Morado(Gato):
    defs, marco, cx, borde, color1, color2 = O.defs.replace('</defs>', GL), O.marco, 164, K, ORO, ROSA
    def cuerpo(self): return O('3')
    def cola(self, v=0, con=True): return G(f'rotate({(v-1)*3.5:g} 292 196)' if v else '', O('0-1'), O('2') if con else '')
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})' if alza else '', O('26-27' if lado < 0 else '28-29'))
    def palma(self, lado, alza, giro):
        x = 44 if lado < 0 else 298; giro = max(giro, -4)
        return G(f'translate({-9*lado} 0) rotate({giro} {x} 214)', P(f'M{x-25} {205-alza} V222 H{x+25} V{205-alza}', '#A04BEA', K, 9) if alza > 4 else '', G(f'translate(0 {-alza})', (U if lado < 0 else T)('5')))
    def testa(self, ojo='calma', boca='w', mira=(0, 0), cejas=''):
        mx, my = mira; lagr = ''
        if ojo == 'calma': o = O('13-22') if mira == (0, 0) else O('13-14')+C(112+mx, 107+my, 17, 17, '#FF7A2B')+C(112+mx, 107+my, 13, 13, '#05030c')+O('18-19')+C(217+mx, 110+my, 6, 6, K)+O('21-22')
        elif ojo in ('feliz', 'risa', 'cerrado'):
            f = lambda x, r: {'feliz': f'M{x-r} 118 C{x-r*.7:.0f} 88 {x+r*.7:.0f} 88 {x+r} 118', 'cerrado': f'M{x-r} 104 C{x-r*.7:.0f} 124 {x+r*.7:.0f} 124 {x+r} 104'}.get(ojo) or (f'M{x-r+4} 90 L{x+r-8} 107 L{x-r+4} 124' if x < 160 else f'M{x+r-4} 90 L{x-r+8} 107 L{x+r-4} 124')
            o = capas([f(112, 28), f(217, 22)], [(K, 12)]); lagr = C(66, 122, 9, 13, CIELO, K, 5)+C(256, 120, 9, 13, CIELO, K, 5) if ojo == 'risa' else ''
        elif ojo == 'mareo':
            esp = lambda x, r: C(x, 107, r+3, r+3, '#fff', K, 9)+G(f'translate({x} 107) scale({r/30})', P('M0 0 C8 -8 16 4 6 12 C-8 20 -20 6 -14 -8 C-6 -24 20 -22 24 0', s=K, w=7))
            o = O('13')+esp(112, 29)+esp(217, 21)
        else: o = O('13')+C(112, 107, 32, 32, '#fff', K, 9)+C(112+mx, 107+my, 20, 20, '#FF7A2B')+C(112+mx, 107+my, 14, 14, '#05030c')+C(106+mx, 99+my, 5, 5, '#fff')+O('18')+C(217, 108, 24, 24, '#fff', K, 9)+C(217+mx*.8, 108+my*.8, 7, 7, K)
        b = {'w': O('23-24'), 'dientes': T('4.19-20'), 'abierta': U('4.19-21'), 'o': C(166, 166, 13, 14, '#3A0A3C', K, 8)}[boca]
        return O('4-12')+o+lagr+b+O('25')
    # ---- idle, pensar y caminar por piezas: los mismos dibujos de sus cuadros, sueltos
    def cara(self, ojos, bocas, mira=(0, 0), **mov):
        """La cabeza en piezas. ``ojos`` y ``bocas``: {cuál: cuándo se ve}; ``mira`` mueve las pupilas de los abiertos."""
        l = [Pieza(O('4-12'))]; calma = lambda q, v: dict(ve=v, corta=True, quieta=int(q in ('calma', 'w')))
        for q, v in ojos.items():
            if q != 'abierto': l.append(Pieza(self.solo_ojos(q), **calma(q, v))); continue
            l.append(grupo(Pieza(O('13')+C(112, 107, 32, 32, '#fff', K, 9)+O('18')+C(217, 108, 24, 24, '#fff', K, 9)),
                Pieza(C(112, 107, 20, 20, '#FF7A2B')+C(112, 107, 14, 14, '#05030c')+C(106, 99, 5, 5, '#fff')+C(217, 108, 7, 7, K), x=mira[0], y=mira[1]), **calma(q, v)))
        return grupo(*l, *(Pieza(self.solo_boca(q), **calma(q, v)) for q, v in bocas.items()), Pieza(O('25')), **mov)
    def solo_ojos(self, ojo): t = self.testa(ojo, 'w'); return t[len(O('4-12')):-len(O('23-24')+O('25'))]
    def solo_boca(self, boca): t = self.testa('calma', boca); return t[len(O('4-12')+O('13-22')):-len(O('25'))]
    def fluido(self): return {'idle': (self.vuelo(), 3500, 70, 0), 'pensar': (self.lunatico(), 4000, 64, 350), 'caminar': (self.planeta(), 960, 32, 0), 'caricia': (self.cosquillas(), 2600, 104, 0),
        'bailar': (self.hulahoop(), 2720, 128, 350, 4), 'saludar': self.de_cuadros('saludar')}
    def vuelo(self):                    # la estrella se suelta de la cola, da una vuelta, se le posa en la nariz y vuelve
        sx = curva((.08, 331), (.2, 268), (.34, 160), (.48, 44), (.58, 60), (.68, 164), (.74, 164), (.84, 268), (.93, 331)); sy = curva((.08, 50), (.2, -14), (.34, -26), (.48, 24), (.58, 96), (.68, 124), (.74, 124), (.84, 0), (.93, 50))
        fuera = lambda f: suave((f-.1)/.06)*suave((.93-f)/.06); lado = lambda f: max(-1, min(1, (sx(f)-164)/110))*fuera(f); alto = lambda f: max(-1, min(1, (sy(f)-60)/70))*fuera(f)
        toque = tramo((.64, 0), (.69, 1), (.78, 0)); caza = tramo((.88, 0), (.93, 1), (.97, -.5), (1, 0)); abre, rie = ((.07, .16), (.19, .76)), (.76, .92)
        brazo = lambda x: P(f'M{x-25} 196 V250 H{x+25} V196', '#A04BEA', K, 9)      # si no, al levantar la pata se ve dónde acaba
        estela = [Pieza(estrella(0, 0, r, c, K, 5), eje=(0, 0), quieta=0, x=lambda f, d=d: sx(max(.08, f-d)), y=lambda f, d=d: sy(max(.08, f-d)), giro=lambda f: 360*f,
            ve=lambda f, d=d: fuera(f)*min(1, math.hypot(sx(f)-sx(f-d), sy(f)-sy(f-d))/40)) for d, r, c in ((.075, 7, ROSA), (.05, 9, '#fff'), (.028, 11, ORO))]
        return [Pieza(O('0-1'), eje=(292, 196), giro=lambda f: 5*onda(f, 2)*suave(f*8)*suave((1-f)*8)+6*caza(f)), Pieza(O('3'), eje=(190, 213), sy=lambda f: 1+.02*onda(f, 1)-.03*toque(f)),
            self.cara({'calma': entre((0, .07), (.92, 2)), 'cerrado': entre((.16, .19)), 'abierto': entre(*abre), 'feliz': entre(rie)}, {'w': entre((0, .24), (.76, 2)), 'o': entre((.24, .76))}, (lambda f: 10*lado(f), lambda f: 11*alto(f)),
                eje=(164, 200), giro=lambda f: 4*lado(f), x=lambda f: 3*lado(f), y=lambda f: 1.5*onda(f, 1)+7*toque(f), sy=lambda f: 1-.04*toque(f)),
            Pieza(brazo(44)+self.apoyada(-1), y=tramo((.36, 0), (.46, -16), (.56, 0))), Pieza(brazo(298)+self.apoyada(1), y=tramo((.8, 0), (.88, -12), (.95, 0))),
            *estela, Pieza(O('2'), eje=(331, 50), x=lambda f: sx(f)-331, y=lambda f: sy(f)-50, giro=lambda f: 360*suave((f-.08)/.85), sx=lambda f: 1+.2*fuera(f), sy=lambda f: 1+.2*fuera(f))]
    def hulahoop(self):                 # cuatro golpes por vuelta: en cada uno sube y se va a un lado, y el anillo da media vuelta
        d = lambda f: math.cos(math.pi*4*f); alto = lambda f: .5+.5*math.cos(math.tau*4*f); y = lambda f: -14-28*alto(f); g = 9; cerca = lambda f, k, n=4: abs((4*f-k+n/2) % n-n/2) < .33
        golpe = lambda *ks: lambda f: int(any(cerca(f, k) for k in ks)); hueco = lambda f: 1-golpe(0, 1, 2, 3)(f)
        def brazo(l): return Pieza(capas(f'M{182+l*92} 142 Q{182+l*140} 140 {182+l*146} 62', [(K, 44), ('#8790FF', 26)])+C(182+l*146, 60, 9, 9, ROSA), eje=(182+l*92, 142), quieta=0, giro=lambda f: l*28*(1-alto(f))+6*d(f), sx=lambda f: .76+.24*alto(f), sy=lambda f: .76+.24*alto(f))
        def gema(fase, s, c, delante):  # da la vuelta al anillo: por delante o por detrás de él
            a = lambda f: math.tau*(2*f+fase); return Pieza(cinco(180, 160, s, 0, c), eje=(180, 160), quieta=0, corta=True, ve=lambda f: int((math.sin(a(f)) >= 0) == delante), x=lambda f: 146*math.cos(a(f)), y=lambda f: 25*math.sin(a(f)), giro=lambda f: 360*f)
        anillo = lambda delante: grupo(Pieza(aro(180, 160, 160, 25, 0, delante, 13)), gema(0, .8, ROSA, delante), gema(.5, .6, '#fff', delante), eje=(180, 160), quieta=0, y=lambda f: 9-18*alto(f), giro=lambda f: g*d(f))
        chispa = lambda x, y, r, c, *ks: Pieza(estrella(x, y, r, c, K, 5), eje=(x, y), quieta=0, ve=(v := lambda f: max(0, 1-2.2*min(abs((4*f-k+2) % 4-2) for k in ks))**.6), sx=lambda f: .4+.7*v(f), sy=lambda f: .4+.7*v(f), giro=lambda f: 30*d(f))
        return [Pieza(O('0-2'), eje=(292, 196), giro=lambda f: 3.5*(d(f)-1)), anillo(False),
            grupo(Pieza(P('M70 226 C66 150 120 92 200 94 C274 96 312 146 312 226 Z', 'url(#b)', K, 9)), brazo(-1), brazo(1), x=lambda f: 4*d(f), y=lambda f: .4*y(f)),
            self.cara({'calma': 0, 'cerrado': hueco, 'feliz': golpe(0, 2), 'abierto': golpe(1), 'risa': golpe(3)}, {'w': hueco, 'abierta': golpe(0, 1, 2, 3)}, (lambda f: 7*d(f), 0), eje=(164, 200), x=lambda f: 5-9*d(f), y=lambda f: y(f)-16, giro=lambda f: -7*d(f), sx=.92, sy=.92),
            Pieza(self.apoyada(-1), ve=0), Pieza(self.apoyada(1), ve=0), anillo(True), chispa(24, 10, 16, ORO, 0, 2), chispa(332, -6, 16, '#fff', 1, 3), chispa(110, -37, 13, ROSA, 0, 2), chispa(250, -37, 13, CIELO, 1, 3)]
    def cosquillas(self):               # la mano le rasca la cabeza, rueda panza arriba, patalea de risa y se levanta contento
        A, B = .31, .77; sentado = entre((0, A), (B, 2)); d = lambda f, fase=0: onda(f, 8, fase); rasca = tramo((.1, 0), (.14, 1), (.24, 1), (.3, 0))
        caida = tramo((.24, 0), (A, 1), (A+.001, 0), (B, 0), (B+.001, 1), (.82, -.3), (.87, 0)); panza = tramo((A, 1), (.36, -.35), (.41, 0), (.72, 0), (B, 1)); bota = tramo((.8, 0), (.85, -14), (.9, 0))
        def zarpa(x, y, a, b, giro):    # corta y gordita, con almohadillas; patalea desde donde nace
            return Pieza(capas(f'M{x} {y} L{x+a} {y+b}', [(K, 56), ('#8790FF', 38)])+C(x+a, y+b+4, 9, 7, ROSA)+''.join(C(x+a+k, y+b-9+abs(k)*.4, 4, 4, ROSA) for k in (-11, 0, 11)), eje=(x, y), giro=giro)
        ja = [Pieza(capas(f'M{x} {y} l{a} {b}', [(K, 16), ('#fff', 7)]), eje=(x, y), quieta=0, ve=lambda f, q=q: .35+.65*(d(f, q) > -.2), sx=lambda f, q=q: 1+.3*d(f, q), sy=lambda f, q=q: 1+.3*d(f, q)) for x, y, a, b, q in ((26, 34, -12, -14, 0), (62, 14, -4, -20, .33), (106, 14, 6, -18, .66))]
        chispas = [Pieza(estrella(x, y, r, c, K, 6), eje=(x, y), quieta=0, giro=lambda f: 90*suave((f-B)/.2), ve=tramo((.79+q, 0), (.83+q, 1), (.9+q, 1), (.95+q, 0)), sx=(s := tramo((.79+q, .2), (.85+q, 1.15), (.9+q, 1), (.95+q, .3))), sy=s) for x, y, r, c, q in ((40, 14, 18, ORO, 0), (112, -34, 14, '#fff', .02), (222, -36, 15, ROSA, .01), (300, 0, 18, ORO, .03))]
        return [grupo(Pieza(O('0-2'), eje=(292, 196), giro=lambda f: 7*onda(f, 6)*suave(f*10)*suave((1-f)*10)), Pieza(O('3')),
                self.cara({'calma': entre((0, .03), (.95, 2)), 'abierto': entre((.03, .12)), 'risa': entre((.12, .5)), 'feliz': entre((.5, .95))}, {'w': entre((0, .12), (.95, 2)), 'dientes': entre((.12, .5)), 'abierta': entre((.5, .95))}, (4, -12),
                    eje=(164, 200), giro=lambda f: 7*onda(f, 7)*rasca(f), x=lambda f: 4*onda(f, 7)*rasca(f), y=lambda f: 5*rasca(f)+bota(f)),
                Pieza(self.apoyada(-1)), Pieza(self.apoyada(1)), ve=sentado, corta=True, eje=(180, 207), sx=lambda f: 1+.14*caida(f), sy=lambda f: 1-.3*caida(f), giro=lambda f: -7*max(0, caida(f))*(f < .5)),
            grupo(Pieza(G('translate(312 190) rotate(21)', linea('M0 0 C10 -20 -8 -34 4 -46', LILA, K, 13, 11), cinco(4, -56, .8)), eje=(312, 190), giro=lambda f: 9*d(f)),
                zarpa(212, 140, -6, -18, lambda f: 26*d(f)), zarpa(300, 146, 14, -24, lambda f: -22*d(f, .1)), Pieza(P('M120 210 C110 136 180 112 246 118 C318 126 346 168 342 210 Z', 'url(#b)', K, 9)+C(250, 150, 52, 22, CIELO, x_=' opacity=".75"'), eje=(230, 210), sy=lambda f: 1+.025*d(f, .25)),
                Pieza(G('translate(102 126) rotate(-128) scale(.74) translate(-164 -108)', self.testa('risa', 'abierta')), eje=(102, 126), x=lambda f: 3*d(f), giro=lambda f: 7*d(f, .1)), zarpa(312, 168, 6, -14, lambda f: -28*d(f)), *ja,
                ve=entre((A, B)), corta=True, quieta=0, eje=(210, 207), sx=lambda f: 1+.14*panza(f), sy=lambda f: 1-.3*panza(f), giro=lambda f: 6*max(0, panza(f))),
            Pieza(capas('M0 90 V-300', [(K, 44), (ORO, 32)])+mano(0, 124, borde=K, manga=ORO), eje=(0, 110), quieta=0, corta=True, ve=entre((.005, .92)),
                x=lambda f: tramo((0, 176), (.24, 172), (.37, 252), (.72, 252), (.85, 290))(f)+20*onda(f, 7)*rasca(f)+15*d(f, .2)*suave((f-.36)/.03)*suave((.72-f)/.03), y=tramo((0, -340), (.1, -104), (.24, -92), (.3, -140), (.38, 0), (.7, 0), (.84, -340), (1, -340)), giro=lambda f: 7*d(f, .2)*suave((f-.36)/.03)*suave((.72-f)/.03)),
            *chispas]
    def lunatico(self):                 # embobado con la luna, que crece y mengua sin saltos
        x, y, r, n = 163, -4, 41, 16; lejos = lambda f, c: abs((f-c+.5) % 1-.5)
        fase = lambda k: Pieza(self.luz(k/n, x, y, r), ve=lambda f: max(0, min(1, 2-2*n*lejos(f, k/n))))
        brillo = lambda a, b, c, d: Pieza(estrella(a, b, 15, c, K, 5), eje=(a, b), quieta=0, giro=lambda f: 14*onda(f, 1, d), sx=lambda f: .75+.25*onda(f, 2, d), sy=lambda f: .75+.25*onda(f, 2, d))
        return [*(brillo(a, b, c, k*.27) for k, (a, b, c) in enumerate(((24, 10, ORO), (78, -36, '#fff'), (252, -34, ROSA), (304, -6, CIELO)))), Pieza(O('0-2'), eje=(292, 196), giro=lambda f: -3+5*onda(f, 1)), Pieza(O('3'), eje=(190, 213), sy=lambda f: 1+.015*onda(f, 2)),
            self.cara({'calma': 0, 'abierto': entre((.03, .56), (.59, .62), (.65, 2)), 'cerrado': entre((0, .03), (.56, .59), (.62, .65))}, {'w': entre((0, .42), (.6, 2)), 'o': entre((.42, .6))}, (lambda f: 6*onda(f), -12), eje=(164, 200), giro=lambda f: 3*onda(f), y=lambda f: 2+3*onda(f, 1, .25)),
            Pieza(self.apoyada(-1)), Pieza(self.apoyada(1)),
            grupo(Pieza(C(x, y, r+20, r+20, 'url(#po)'), ve=lambda f: suave(1.5-4*lejos(f, .5))), Pieza(C(x, y, r+1, r+1, '#3A2A78', K, 9)), *(fase(k) for k in range(1, n)),
                Pieza(''.join(C(x+a, y+b, q, q, '#E0A93C') for a, b, q in ((-13, -10, 6), (12, 8, 8), (-8, 16, 4))), ve=lambda f: suave(1.6-7*lejos(f, .5))), eje=(x, y), quieta=0, y=lambda f: 3*onda(f))]
    def luz(self, f, x, y, r):          # la parte iluminada de la luna; f: 0 nueva, .5 llena
        k = math.cos(math.tau*f)*r; crece = f <= .5
        return P(f'M{x} {y-r} A{r} {r} 0 0 {1 if crece else 0} {x} {y+r} A{max(.1, abs(k)):.1f} {r} 0 0 {int((k < 0) == crece)} {x} {y-r} Z', '#FFE9A8')
    def planeta(self):                  # el planeta gira debajo y las patas lo siguen
        cx, cy, r = 180, 356, 200; bota = lambda f: -4*onda(f)**2; suelo = lambda x: cy-math.sqrt(r*r-(x-cx)**2)-7
        crater = ''.join(G(f'rotate({a} {cx} {cy})', C(cx, cy-r+z, w, w*.5, '#D9568F', '#A93A78', 5)) for k in range(-1, 7) for a0 in [k*24-60] for a, z, w in ((a0, 22, 15), (a0+12, 37, 9)))
        def pata(x, fase, *trazo):      # gira desde la cadera; al ir hacia delante se encoge, que es levantar el pie
            largo = suelo(x)-104; pie = lambda f: (19*math.cos(math.tau*(f+fase)), largo-bota(f)-max(0, -math.sin(math.tau*(f+fase)))*15)
            return Pieza(capas(f'M{x} 104 Q{x+5} 130 {x} {suelo(x):.0f} h7', trazo), eje=(x, 104), giro=lambda f: -math.degrees(math.atan2(*pie(f))), sy=lambda f: math.hypot(*pie(f))/largo)
        borde, piel = (K, 27), ('#7F86FF', 15); cerca = ((112, 0), (192, .25)); lomo = 'M112 100 H200'
        cabeza = grupo(Pieza(G('translate(226 54) scale(.6) translate(-164 -108)', self.testa('abierto', 'w', (9, -4)))), Pieza(G('translate(226 54) scale(.6) translate(-164 -108)', self.testa('abierto', 'abierta', (9, -4))), ve=entre((.5, 2)), corta=True), eje=(226, 54), y=lambda f: 1.4*bota(f), giro=lambda f: 3*onda(f))
        return [*(Pieza(estrella(a, b, 13, c, K, 5), eje=(a, b), giro=lambda f, d=d: 15*onda(f, 1, d), sx=lambda f, d=d: .8+.2*onda(f, 1, d), sy=lambda f, d=d: .8+.2*onda(f, 1, d)) for a, b, c, d in ((26, 20, '#fff', 0), (128, -20, ORO, .33), (336, 10, ROSA, .66))),
            Pieza(C(cx, cy, r, r, '#FF8FB8', K, 9)+P(f'M{cx-150} {cy-r*.62:.0f} Q{cx} {cy-r*1.12:.0f} {cx+150} {cy-r*.62:.0f}', s='#FFB9D2', w=10)), Pieza(crater, eje=(cx, cy), giro=lambda f: -24*f),
            grupo(pata(128, .5, borde, ('#5B45C8', 14)), pata(208, .75, borde, ('#5B45C8', 14)),
                Pieza(linea('M104 96 C72 94 66 68 74 38', LILA, K, 14, 11)+cinco(74, 26, .8), eje=(104, 96), giro=lambda f: 8*onda(f, 1)),
                *(pata(x, q, borde) for x, q in cerca), Pieza(capas(lomo, [(K, 58), ('#7F86FF', 44)])), *(pata(x, q, piel) for x, q in cerca), y=bota), cabeza]
    def gato(self, x=0, y=0, giro=0, pi=0, pd=0, cola=0, con=True, medio='', **p):
        pata = lambda l, v: '' if v is None else self.palma(l, *v) if isinstance(v, tuple) else self.apoyada(l, v)
        return ('' if cola is None else self.cola(cola, con))+G(f'translate({x*.5:g} {max(y, 0):g})', self.cuerpo())+medio+G(f'translate({x:g} {y:g}) rotate({giro:g} 164 200)', self.testa(**p))+pata(-1, pi)+pata(1, pd)

    # ---- teclear por capas
    def arriba(self, lado): return con_brazo(G('translate(-298 -137)', T('5')), '#A04BEA', K)
    def hablando(self):                 # cada pupila a lo suyo, y la estrella de la cola bate las sílabas
        q = lambda ojo, boca, mira=(0, 0), cola=0, **p: self.gato(pi=None, pd=None, ojo=ojo, boca=boca, mira=mira, cola=cola, **p)
        return self.dichos(q('calma', 'w'), q('calma', 'o', cola=1), q('calma', 'abierta', cola=-1.4, giro=2), q('calma', 'dientes', cola=.6), q('calma', 'abierta', cola=1.6, giro=-2), q('mareo', 'abierta', cola=-2, y=-9))
    def caras(self): return self.gato(pi=None, pd=None, ojo='abierto', boca='dientes', mira=(4, 6), cola=.5), self.gato(pi=None, pd=None, ojo='mareo', boca='abierta', cola=-.5)

    # ---- estados
    def idle(self):                     # la estrella de la cola se va de paseo y él la persigue con la mirada
        q = lambda *c, **p: self.svg(self.gato(**p), *c)
        return {2: q(polvo([(300, 20, 10)]), ojo='abierto', mira=(9, -5), cola=.6), 3: q(cinco(262, -20, 1, 25), polvo([(308, 6, 9), (330, 34, 7)]), ojo='abierto', mira=(9, -10), con=False), 4: q(cinco(160, -16, 1.1, -10), polvo([(212, -34, 10), (248, -18, 7)]), ojo='abierto', mira=(0, -12), con=False, boca='o'),
            5: q(cinco(40, 32, 1.1, 30), polvo([(66, -14, 10), (104, -32, 7)]), ojo='abierto', mira=(-10, -8), con=False, giro=-4, pi=(8, 0)), 6: q(cinco(164, 128, 1.15, 8), polvo([(100, 40, 9), (228, 44, 9)]), ojo='abierto', mira=(7, 9), con=False, boca='o', giro=2),
            7: q(polvo([(286, 14, 12), (300, -16, 9)]), ojo='feliz', boca='w', cola=-.5)}
    def saludar(self):                  # ocho cuadros: cae un meteorito y dentro venía él
        def meteoro(x, y, s):
            est = [f'M{x} {y} L{x+150*s:.0f} {y-150*s:.0f}', f'M{x+14*s:.0f} {y+20*s:.0f} L{x+150*s:.0f} {y-90*s:.0f}', f'M{x-20*s:.0f} {y-14*s:.0f} L{x+90*s:.0f} {y-150*s:.0f}']
            return C(x, y, 90*s, 90*s, 'url(#po)')+capas(est, [(K, 34*s), ('#FF7A2B', 24*s), ('#FFD36B', 11*s)])+cinco(x, y, 1.7*s, 20)
        nube = lambda k: ''.join(C(x, y, r*k, r*k, '#CFC4FF', K, 7) for x, y, r in ((30, 190, 28), (78, 202, 24), (330, 190, 28), (284, 202, 24)))
        ronda = lambda f: ''.join(estrella(164+120*math.cos(a), -6+22*math.sin(a), 15+3*math.sin(a), c, K, 6) for a, c in ((f+k*math.tau/3, c) for k, c in enumerate((ORO, '#fff', ROSA))))
        h = lambda g, *c, **p: self.svg(self.gato(pi=(20, g), giro=(g-5)/4, cola=(g-5)/12, **p), *c)
        return [self.svg(meteoro(292, -12, .55)), self.svg(meteoro(218, 78, 1)), self.svg(C(180, 170, 190, 150, 'url(#po)'), estrella(180, 130, 170, ORO, K, 9), estrella(180, 130, 110, '#fff', giro=45), nube(1.2)),
            self.svg(ronda(0), self.gato(ojo='mareo', boca='o', giro=-5, y=6, cola=-1), nube(.9)), self.svg(self.gato(ojo='mareo', boca='w', giro=5, y=4, cola=1), ronda(1), nube(.5)),
            h(-7, ojo='abierto', boca='dientes'), h(17, ojo='feliz', boca='abierta'), h(-7, ojo='abierto', boca='abierta')]
    PUNTOS = ((54, 84), (50, 10), (108, 44), (150, 34), (214, 46), (270, 16), (264, 90), (290, 130), (230, 186), (164, 197), (84, 184), (36, 128))
    def constelacion(self, n, i=0, ojos=True):
        p = self.PUNTOS; seg = [f'M{p[k][0]} {p[k][1]} L{p[(k+1) % 12][0]} {p[(k+1) % 12][1]}' for k in range(n)]
        cara = capas(['M86 108 C96 126 124 126 134 108', 'M198 108 C206 124 228 124 236 108', 'M140 152 C146 164 158 162 166 152 C174 162 186 164 192 152'], [(NOCHE, 20), ('#EFEAFF', 10)]) if ojos else ''
        return capas(seg, [(NOCHE, 19), ('#CDBEFF', 9)])+cara+''.join(estrella(x, y, (28 if (k+i) % 3 == 0 else 18), (ORO, '#fff', ROSA, CIELO)[k % 4], NOCHE, 6) for k, (x, y) in enumerate(p))
    def despedir(self):                 # se hace de noche por dentro y queda convertido en constelación
        cielo = ''.join(C(x, y, r, r, c) for x, y, r, c in ((90, 60, 4, '#fff'), (140, 80, 3, ORO), (200, 74, 5, '#fff'), (70, 150, 4, ROSA), (150, 130, 4, '#fff'), (246, 150, 4, ORO), (112, 170, 5, CIELO), (206, 170, 3, '#fff'), (250, 60, 3, CIELO), (170, 180, 4, ORO)))
        noche = lambda o: G('', f'<g opacity="{o}">', silueta(self.gato(ojo='cerrado', pi=None, pd=None, cola=None), NOCHE), '</g>', cielo)
        return [self.svg(self.gato(pi=(20, -7), ojo='abierto', giro=-2)), self.svg(self.gato(pi=(20, 17), ojo='feliz', boca='abierta', giro=3, cola=1)), self.svg(self.gato(pi=(20, -7), ojo='cerrado'), polvo([(60, -20, 15), (176, -34, 18), (300, 0, 15)])),
            self.svg(noche(1), capas(['M86 108 C96 126 124 126 134 108', 'M198 108 C206 124 228 124 236 108'], [('#EFEAFF', 10)]), polvo([(50, 10, 18), (270, 16, 18), (164, 197, 14)])), self.svg(noche(.7), self.constelacion(7)), self.svg(noche(.3), self.constelacion(12, 1)), self.svg(self.constelacion(12, 0), cinco(330, 40, .8, 12))]
    def pensar(self):                   # bucle: se queda embobado con la luna y sus ocho fases
        def luna(i, x, y, r):
            f = i/8; k = math.cos(math.tau*f)*r; crece = f <= .5                # k > 0: menos de media luna
            borde_ = f'M{x} {y-r} A{r} {r} 0 0 {1 if crece else 0} {x} {y+r} A{abs(k):.1f} {r} 0 0 {int((k < 0) == crece)} {x} {y-r} Z'
            cr = ''.join(C(x+a, y+b, q, q, '#E0A93C') for a, b, q in ((-13, -10, 6), (12, 8, 8), (-8, 16, 4))) if i == 4 else ''
            return C(x, y, r+18, r+18, 'url(#po)')*(2 < i < 6)+C(x, y, r+1, r+1, '#3A2A78', K, 9)+(P(borde_, '#FFE9A8') if i else '')+cr
        def q(i):
            m = math.tau*i/8; est = ''.join(estrella(x, y, 15 if (i+k) % 4 < 2 else 8, c, K, 5) for k, (x, y, c) in enumerate(((24, 10, ORO), (78, -36, '#fff'), (252, -34, ROSA), (304, -6, CIELO))))
            return self.svg(est, self.gato(ojo='cerrado' if i == 0 else 'abierto', boca='o' if i == 4 else 'w', mira=(5*math.sin(m), -12), y=4-6*math.sin(m/2), giro=2*math.sin(m), cola=.8*math.sin(m)), luna(i, 163, -4, 41))
        return [q(i) for i in range(8)]
    def caricia(self):                  # seis cuadros: tiene cosquillas; panza arriba y pataleando de risa
        def zarpa(x, y, a, b):          # corta y gordita, con almohadillas
            return capas(f'M{x} {y} L{x+a} {y+b}', [(K, 56), ('#8790FF', 38)])+C(x+a, y+b+4, 9, 7, ROSA)+''.join(C(x+a+k, y+b-9+abs(k)*.4, 4, 4, ROSA) for k in (-11, 0, 11))
        def panza(d, mx, my):           # patas arriba: la cabeza a la izquierda, del revés
            cab = G(f'translate({102+d*3} 126) rotate({-128+d*8}) scale(.74) translate(-164 -108)', self.testa('risa', 'abierta'))
            cuerpo = P('M120 210 C110 136 180 112 246 118 C318 126 346 168 342 210 Z', 'url(#b)', K, 9)+C(250, 150, 52, 22, CIELO, x_=' opacity=".75"')
            cola = G(f'translate(312 190) rotate({24+d*14})', linea('M0 0 C10 -20 -8 -34 4 -46', LILA, K, 13, 11), cinco(4, -56, .8))
            ja = ''.join(capas(f'M{x} {y} l{a} {b}', [(K, 16), ('#fff', 7)]) for x, y, a, b in ((26, 34, -12, -14), (62, 14, -4, -20), (106, 14, 6, -18)))
            return self.svg(cola, zarpa(212, 140, -6+d*8, -18+d*8), zarpa(300, 146, 14+d*6, -24-d*10), cuerpo, cab, zarpa(312, 168, 6-d*8, -14+d*9), mano(mx, my, borde=K, manga=ORO), ja)
        m = lambda x, y: mano(x, y, borde=K, manga=ORO)
        return [self.svg(self.gato(ojo='abierto', mira=(4, -12)), m(176, -14)), self.svg(self.gato(ojo='risa', boca='dientes', giro=9, x=6, y=4, cola=1), m(150, 30)), panza(1, 246, 124), panza(-1, 266, 128), panza(1, 248, 124),
            self.svg(self.gato(ojo='feliz', boca='abierta', giro=-3, cola=.6), polvo([(40, 14, 18), (112, -34, 14), (222, -36, 15), (300, 0, 18)]))]
    def caminar(self):                  # de paseo por un planeta pequeño, que gira debajo
        def q(i):
            f = math.tau*i/8; v = math.sin(f); b = -4*abs(v); cx, cy, r = 180, 356, 200
            crater = ''.join(G(f'rotate({a} {cx} {cy})', C(cx, cy-r+z, w, w*.5, '#D9568F', '#A93A78', 5)) for k in range(6) for a0 in [k*24-60-i*3] for a, z, w in ((a0, 22, 15), (a0+12, 37, 9)))
            y0 = lambda x: cy-math.sqrt(r*r-(x-cx)**2)
            def pierna(x, fase): a = f+fase; px = x+19*math.cos(a); return f'M{x} {104+b:.0f} Q{(x+px)/2+5:.0f} {130+b:.0f} {px:.0f} {y0(px)-7-max(0, -math.sin(a))*15:.0f} h7'
            lejos = [pierna(128, math.pi), pierna(208, math.pi*1.5)]; cerca = [pierna(112, 0), pierna(192, math.pi/2)]; lomo = f'M112 {100+b:.0f} H200'
            cola = f'M104 {96+b:.0f} C72 {94+b:.0f} {66+v*7:.0f} {68+b:.0f} {74+v*9:.0f} {38+b:.0f}'
            cab = G(f'translate(226 {54+b*1.4:.1f}) rotate({3*v:.1f}) scale(.6) translate(-164 -108)', self.testa('abierto', 'w' if i % 4 < 2 else 'abierta', (9, -4)))
            pl = C(cx, cy, r, r, '#FF8FB8', K, 9)+P(f'M{cx-150} {cy-r*.62:.0f} Q{cx} {cy-r*1.12:.0f} {cx+150} {cy-r*.62:.0f}', s='#FFB9D2', w=10)
            cie = ''.join(estrella(x, y, 13 if (i+k) % 4 < 2 else 8, c, K, 5) for k, (x, y, c) in enumerate(((26, 20, '#fff'), (128, -20, ORO), (336, 10, ROSA))))
            return self.svg(cie, pl, crater, capas(lejos, [(K, 27), ('#5B45C8', 14)]), linea(cola, LILA, K, 14, 11), cinco(74+v*9, 26+b, .8, 10*v), capas(cerca+[lomo], [(K, 27)]), capas(lomo, [(K, 58), ('#7F86FF', 44)]), capas(cerca, [('#7F86FF', 15)]), cab)
        return [q(i) for i in range(8)]
    def bailar(self):                   # el anillo de Saturno hace de hula-hoop
        def q(i):
            golpe = i % 2 == 0; d = (1, 1, -1, -1)[i % 4]; k = i//2; g = d*(9 if golpe else 3); y = -42 if golpe else -14; ay = 152 if golpe else 170
            a = math.tau*i/8; gema = lambda dl: (lambda x, z: G(f'rotate({g} 180 {ay})', cinco(180+146*x, ay+25*z, .8, i*45, ROSA)) if (z >= 0) == dl else '')(math.cos(a), math.sin(a))
            cuerpo = G(f'translate({d*6} {y*.4:.0f})', P('M70 226 C66 150 120 92 200 94 C274 96 312 146 312 226 Z', 'url(#b)', K, 9))
            br = lambda l: capas(f'M{182+l*92} 142 Q{182+l*140} 140 {182+l*(146 if golpe else 150)} {62 if golpe else 112}', [(K, 44), ('#8790FF', 26)])+C(182+l*(146 if golpe else 150), 60 if golpe else 110, 9, 9, ROSA)
            chis = polvo([(24, 10, 16), (332, -6, 16), (180-d*70, -37, 13)] if golpe else [])
            return self.svg(self.cola(d), aro(180, ay, 160, 25, g, False, 13), gema(False), cuerpo, br(-1), br(1), G(f'translate({-d*9} {y}) rotate({-d*(7 if golpe else 2)} 164 200) translate(18 0) scale(.92)', self.testa(('feliz', 'abierto', 'feliz', 'risa')[k] if golpe else 'cerrado', 'abierta' if golpe else 'w', (d*7, 0))),
                aro(180, ay, 160, 25, g, True, 13), gema(True), chis)
        return [q(i) for i in range(8)]

    def transformar(self):              # sube un planeta debajo, duerme encima hecho un ovillo y se despereza
        def planeta(baja, i=0):
            cx, cy, r = 180, 356+baja, 200
            crater = ''.join(G(f'rotate({a} {cx} {cy})', C(cx, cy-r+z, w, w*.5, '#D9568F', '#A93A78', 5)) for k in range(6) for a0 in [k*24-60+i*3] for a, z, w in ((a0, 22, 15), (a0+12, 37, 9)))
            return C(cx, cy, r, r, '#FF8FB8', K, 9)+P(f'M{cx-150} {cy-r*.62:.0f} Q{cx} {cy-r*1.12:.0f} {cx+150} {cy-r*.62:.0f}', s='#FFB9D2', w=10)+crater
        cab = lambda x, y, g, s, **p: G(f'translate({x} {y}) rotate({g}) scale({s}) translate(-164 -108)', self.testa(**p))
        ovillo = capas('M150 116 H196', [(K, 100), ('#7F86FF', 86)])+cab(196, 104, 8, .56, ojo='cerrado')+linea('M96 120 C92 158 150 166 206 154', LILA, K, 17, 11)+cinco(222, 148, .9, 16)
        zeta = capas(['M262 34 h24 l-24 26 h24', 'M300 -14 h30 l-30 32 h30'], [(K, 17), (CIELO, 8)])
        estira = capas(['M112 84 L96 150', 'M130 84 L128 146', 'M196 126 L272 150', 'M190 120 L262 164'], [(K, 27), ('#5B45C8', 14)])+linea('M104 84 C70 78 62 44 78 12', LILA, K, 14, 11)+cinco(80, 2, .85, -12)+capas('M116 84 C146 84 164 104 194 122', [(K, 56), ('#7F86FF', 42)])
        return [self.svg(G('translate(164 100) scale(.84) translate(-164 -122)', self.gato(ojo='cerrado', giro=-3)), planeta(42)),
            self.svg(ovillo, planeta(8, 1), zeta), self.svg(planeta(0, 0), estira, cab(238, 92, 6, .6, ojo='cerrado', boca='o'), polvo([(26, 20, 13), (318, 4, 12)]))]
if __name__ == '__main__': Morado.principal()
