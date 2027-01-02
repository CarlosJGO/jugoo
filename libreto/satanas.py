"""Dibuja a Satanás: python3 libreto/satanas.py shell/assets/cat/keyboard/satanas [estado…]

Dos almas. Lucifer es lo que te enseña; el de Dante, lo que queda debajo: enorme, tres caras, metido en el hielo hasta
el pecho, llorando de rabia. Lo que no cambia entre los dos: las mitades del halo roto, que hacen de cuernos, y la grieta.
"""
import math
from gatolib import BAJO, C, G, Gato, P, Pieza, alza, aplasta, capas, capas_patas, entre, espejo, foto, grupo, mano, nota, onda, silueta, suave, tramo

TINTA, FILO = '#150B18', '#7FA9C9'                                  # el filo es la luz del hielo, que le viene de abajo
ROJA = ('#B8352F', '#7C1D27', '#E2694C'); PALIDA = ('#E6D5A2', '#B0935C', '#FBF0CC'); NEGRA = ('#544D75', '#332D4B', '#7C74A3')
ALA, ALA2, HUESO_ALA = '#33263F', '#4A3656', '#6B5578'
PECHO, PECHO2 = '#2B1E2E', '#47334A'
ORO, ORO2, ORO3 = '#B98A3A', '#7A5626', '#EBC873'
HIELO, HIELO2, HIELO3, HIELO4 = '#A9DDF2', '#6FB2D4', '#ECFBFF', '#3F7799'
BRASA, LUZ, DIENTE, LLANTO = '#FF8A3A', '#FFE08A', '#F3E9CF', '#9BE4FF'
DEFS = f'<defs><radialGradient id="frio"><stop offset="0" stop-color="{HIELO3}" stop-opacity=".8"/><stop offset="1" stop-color="{HIELO}" stop-opacity="0"/></radialGradient><radialGradient id="gloria"><stop offset=".45" stop-color="#FFE9A0" stop-opacity=".75"/><stop offset="1" stop-color="#FFD970" stop-opacity="0"/></radialGradient><radialGradient id="gloria2"><stop offset="0" stop-color="#FFE9A0" stop-opacity=".9"/><stop offset="1" stop-color="#FFD970" stop-opacity="0"/></radialGradient><radialGradient id="ascua"><stop offset="0" stop-color="{LUZ}" stop-opacity=".95"/><stop offset=".5" stop-color="{BRASA}" stop-opacity=".55"/><stop offset="1" stop-color="{BRASA}" stop-opacity="0"/></radialGradient></defs>'

# ---- el halo partido
def mitad_halo(s, filo=FILO):
    """Media aureola: abajo, clavada en la cabeza; arriba, por donde se partió. Juntas cierran el aro."""
    d = 'M164 62 A58 58 0 0 1 152 -44'
    r = G('rotate(-5 164 62) translate(-7 0)', capas(d, [(filo, 24), (TINTA, 19), (ORO, 10)])+P('M152 50 A52 52 0 0 1 137 -26', s=ORO3, w=4)+P('M145 -37 L147 -51 L155 -45 L164 -56 L162 -42 L170 -37 L158 -33 Z', ORO, TINTA, 4)+P('M150 -40 L158 -42', s=ORO, w=9))
    return espejo(r) if s > 0 else r
# ---- las alas
def ala(s):
    d = 'M120 168 L62 -32 C40 -20 14 -6 4 26 C22 26 26 40 18 62 C10 68 6 76 4 92 C22 88 32 98 30 120 C28 128 30 134 34 142 C54 134 80 146 120 168 Z'
    r = capas(d, [(FILO, 12), (TINTA, 7)], ALA)+P('M62 -32 C62 20 40 56 18 62 C34 84 34 104 30 120 C44 128 70 138 110 160 L66 0 Z', ALA2)
    r += P('M62 -30 C44 -16 18 0 6 24 M62 -30 C60 16 36 66 6 90 M62 -30 C70 36 60 104 36 140', s=TINTA, w=7)+P('M62 -30 C44 -16 18 0 6 24 M62 -30 C60 16 36 66 6 90 M62 -30 C70 36 60 104 36 140', s=HUESO_ALA, w=3)
    r += capas('M118 164 L62 -30', [(TINTA, 17), (HUESO_ALA, 9)])+P('M54 -28 L56 -52 L70 -32 Z', DIENTE, TINTA, 4)
    return espejo(r) if s > 0 else r
# ---- las caras
def ojo_lado(t):
    if t == 'cerrado': return P('M60 110 C68 116 78 114 86 106', s=TINTA, w=6)
    k = {'calma': 1, 'grande': 1.25, 'rendija': .55}[t]
    return G(f'translate(74 108) scale({min(k, 1.1)} {k}) translate(-74 -108)', P('M58 108 C64 97 80 96 90 102 C86 114 70 119 58 108 Z', HIELO3, TINTA, 5)+C(69, 107, 4, 5, TINTA))
def lado_base(s, boca):
    """De perfil, mirando hacia fuera: la pálida a la izquierda y la negra a la derecha."""
    c, c2, c3 = PALIDA if s < 0 else NEGRA
    b = {'gime': ('L50 142 L70 147 L54 157', 'M50 142 L76 146 L54 157 Z'), 'abierta': ('L46 138 L74 146 L54 170', 'M46 138 L84 145 L54 170 Z'), 'cerrada': ('L50 143 L60 146 L52 150', 'M52 145 L74 148')}[boca]
    d = f'M140 58 C100 48 64 60 58 90 L48 97 L55 108 L34 129 L52 135 {b[0]} L58 176 C80 188 116 182 140 176 Z'
    r = capas(d, [(FILO, 12), (TINTA, 7)], c)+P('M140 62 C112 84 106 112 112 138 C104 150 96 164 74 178 C100 186 124 182 140 176 Z', c2)+P('M62 120 C60 130 66 134 70 132', s=c3, w=5)
    r += P(b[1], TINTA, TINTA, 4)
    if boca != 'cerrada': y = 155 if boca == 'gime' else 165; r += P('M53 143 L58 153 L64 145 Z', DIENTE)+P(f'M59 {y} L63 {y-10} L68 {y-4} Z', DIENTE)
    r += P('M146 52 C112 34 74 44 56 84 L72 78 L70 94 L88 80 L92 98 L106 84 L112 112 L124 96 L128 160 L150 160 Z', TINTA, TINTA, 6)+P('M74 66 C86 54 100 52 114 54 M96 72 C104 66 112 66 120 70', s=PECHO2, w=5)
    return G('translate(0 -14)', espejo(r) if s > 0 else r)
def lado_ojo(s, t): return G('translate(0 -14)', espejo(ojo_lado(t)) if s > 0 else ojo_lado(t))
def lado_encima(s):
    r = P('M48 97 C62 88 82 90 98 99', s=TINTA, w=9)+P('M43 127 L50 130', s=TINTA, w=4)+hilo('M76 117 C80 130 84 146 80 166', 9); return G('translate(0 -14)', espejo(r) if s > 0 else r)
def ojo_c(s, t):
    x, y = 180+s*29, 102
    if t == 'cerrado': return P(f'M{x-s*16} {y+5} C{x-s*6} {y+11} {x+s*8} {y+9} {x+s*17} {y}', s=TINTA, w=7)
    k = {'calma': 1, 'grande': 1.3, 'rendija': .5, 'triste': 1.05}[t]; sube = -5 if t == 'triste' else 0
    return G(f'translate({x} {y}) scale({min(k, 1.12)} {k}) translate({-x} {-y})', P(f'M{x-s*17} {y+5} C{x-s*12} {y-9} {x+s*6} {y-14} {x+s*19} {y-6} C{x+s*17} {y+10} {x-s*4} {y+15} {x-s*17} {y+5} Z', HIELO3, TINTA, 5.5)+C(x-s*2, y+1+sube, 4, 5, TINTA))
def ceja_c(s, pena=0):
    x = 180+s*29; return G(f'rotate({s*pena} {x} 86)', P(f'M{x-s*22} 99 C{x-s*12} 88 {x+s*8} 78 {x+s*27} 82 L{x+s*24} 92 C{x+s*8} 90 {x-s*8} 97 {x-s*20} 106 Z', ROJA[1], TINTA, 5))
BOCAS = {'muerde': P('M140 152 C152 138 208 138 220 152 C218 170 204 178 180 178 C156 178 142 170 140 152 Z', TINTA, TINTA, 6)+P('M146 151 L153 162 L160 148 L168 161 L176 147 L184 161 L192 147 L200 161 L207 148 L213 161 L215 151 C204 142 156 142 146 151 Z M150 167 L157 161 L163 172 L172 162 L180 174 L189 162 L197 172 L204 161 L210 167 C202 176 158 176 150 167 Z', DIENTE),
    'abierta': P('M140 146 C152 134 208 134 220 146 C224 180 204 194 180 194 C156 194 136 180 140 146 Z', TINTA, TINTA, 6)+P('M146 146 L153 160 L161 143 L170 156 L180 142 L190 156 L199 143 L207 160 L214 146 C202 137 158 137 146 146 Z M150 180 L158 169 L165 186 L180 176 L195 186 L202 169 L210 180 C200 192 160 192 150 180 Z', DIENTE)+C(180, 168, 13, 6, ROJA[1]),
    'cerrada': P('M148 164 C160 150 200 150 212 164', s=TINTA, w=7)+P('M156 158 L160 170 L166 154 Z M204 158 L200 170 L194 154 Z', DIENTE, TINTA, 3),
    'o': P('M158 150 C166 140 194 140 202 150 C206 172 194 182 180 182 C166 182 154 172 158 150 Z', TINTA, TINTA, 6)+P('M163 150 L168 161 L174 147 Z M197 150 L192 161 L186 147 Z', DIENTE)}
CRANEO = 'M116 72 C106 106 118 130 132 146 C134 176 156 200 180 200 C204 200 226 176 228 146 C242 130 254 106 244 72 C230 40 130 40 116 72 Z'
GRIETA = 'M240 104 L224 118 L232 130 L216 142 L222 156 M224 118 L212 120'
def hilo(d, w=9): return capas(d, [(HIELO4, w+5), (LLANTO, w)])+P(d, s=HIELO3, w=w*.3)      # una lágrima que se ha helado al caer
def pelo():
    """Greñas mojadas hacia atrás, con dos mechones que le caen entre cara y cara."""
    d = ('M180 40 C158 26 126 30 112 56 C100 62 96 84 100 104 C98 122 104 138 100 156 C112 148 118 132 117 116 C124 108 122 92 130 80 C140 78 150 66 156 56 C160 66 172 72 180 84 '
        'C188 72 200 66 204 56 C210 66 220 78 230 80 C238 92 236 108 243 116 C242 132 248 148 260 156 C256 138 262 122 260 104 C264 84 260 62 248 56 C234 30 202 26 180 40 Z')
    return P(d, TINTA, TINTA, 6)+P('M118 64 C110 78 110 94 110 112 M242 64 C250 78 250 94 250 112 M132 54 C140 44 152 42 164 46 M228 54 C220 44 208 42 196 46', s=PECHO2, w=5)
FRENTE = capas(CRANEO, [(TINTA, 8)], ROJA[0])+P('M118 84 C112 108 124 128 138 144 L146 120 Z M242 84 C248 108 236 128 222 144 L214 120 Z', ROJA[1])+P('M138 178 C150 194 210 194 222 178 C210 200 150 200 138 178 Z', ROJA[1])+P('M150 72 C160 66 172 64 180 64', s=ROJA[2], w=6)
NARIZ = P('M168 128 C170 112 190 112 192 128 L186 134 L180 129 L174 134 Z', ROJA[1], TINTA, 5)
LLANTOS = ('M136 112 C130 126 138 140 138 158 C138 166 142 172 142 186',)                # en la otra mejilla la brasa de la grieta la derrite
# ---- cuerpo, hielo y manos
def pecho(): d = 'M52 300 V206 C52 176 80 158 120 152 H240 C280 158 308 176 308 206 V300 Z'; return capas(d, [(FILO, 12), (TINTA, 7)], PECHO)
def hielo():
    d = 'M-20 300 V190 L14 182 L40 192 L74 180 L104 194 L140 184 L180 196 L222 184 L256 194 L288 180 L320 192 L348 182 L380 190 V300 Z'
    return P(d, HIELO, TINTA, 7)+P('M-20 210 L20 200 L44 214 V300 H-20 Z M110 204 L142 196 L176 208 L150 300 H100 Z M262 206 L290 192 L318 206 L300 300 H270 Z', HIELO2)+P('M-10 196 L14 189 L38 199 M78 188 L102 201 L138 191 M226 191 L256 201 L286 187 M324 198 L346 189', s=HIELO3, w=5)
def garra(s):
    x = 180+s*128; ds = (-22, -7, 8, 22)
    d = [f'M{x+a*.6:.0f} 186 C{x+a} 178 {x+a*1.1:.0f} 184 {x+a*1.15:.0f} 195' for a in ds]
    return G('', P(f'M{x-22} 196 C{x-26} 176 {x-14} 170 {x} 170 C{x+14} 170 {x+26} 176 {x+22} 196 Z', ROJA[1], TINTA, 7), capas(d, [(TINTA, 18), (ROJA[0], 10)]), *(P(f'M{x+a*1.15-6:.0f} 194 L{x+a*1.2:.0f} 213 L{x+a*1.15+6:.0f} 194 Z', TINTA, FILO, 2.5) for a in ds))
ALITA = (38, .56)
def alita(s): return G(f'translate({180+s*92} 178) rotate({s*ALITA[0]}) scale({ALITA[1]}) translate({-180-s*60} -168)', ala(s))

def garra_alta(x, y, alto=60):
    """Abierta, enseñando la palma; ``y``: la punta de los dedos."""
    ds = [(-15, 48, -36, 20), (-6, 42, -13, 8), (7, 42, 12, 7), (16, 47, 34, 18)]; d = [f'M{x+a} {y+b} L{x+c} {y+e}' for a, b, c, e in ds]
    return G('', P(f'M{x-21} {y+62} V{y+70+alto} H{x+21} V{y+62} Z', ROJA[1], TINTA, 7), *(P(f'M{x+c-6} {y+e+4} L{x+c+(c-a)*.35:.0f} {y+e-19} L{x+c+6} {y+e+4} Z', TINTA, FILO, 3) for a, b, c, e in ds), capas(d, [(TINTA, 21), (ROJA[0], 12)]),
        P(f'M{x-25} {y+46} C{x-28} {y+76} {x+28} {y+76} {x+25} {y+46} C{x+12} {y+36} {x-12} {y+36} {x-25} {y+46} Z', ROJA[0], TINTA, 6)+P(f'M{x-12} {y+54} C{x-4} {y+48} {x+6} {y+48} {x+13} {y+53} M{x-9} {y+63} C{x-2} {y+58} {x+5} {y+58} {x+10} {y+62}', s=ROJA[1], w=4))

def puno(x, y, alto=200):
    """El puño en alto, a punto de caer sobre el hielo; ``y``: los nudillos."""
    n = ''.join(P(f'M{x+a} {y+34} V{y+14} C{x+a} {y-2} {x+a+17} {y-2} {x+a+17} {y+14} V{y+34} Z', ROJA[0], TINTA, 5.5) for a in (-34, -17, 0, 17))
    return G('', P(f'M{x-22} {y+58} V{y+66+alto} H{x+22} V{y+58} Z', ROJA[1], TINTA, 7), P(f'M{x-34} {y+26} C{x-36} {y+72} {x+36} {y+72} {x+34} {y+26} Z', ROJA[0], TINTA, 7), n, P(f'M{x-30} {y+44} C{x-14} {y+34} {x+6} {y+36} {x+14} {y+44} C{x+10} {y+56} {x-16} {y+58} {x-30} {y+52} Z', ROJA[0], TINTA, 5), P(f'M{x-25} {y+12} V{y+18} M{x-8} {y+12} V{y+18} M{x+9} {y+12} V{y+18} M{x+26} {y+12} V{y+18}', s=ROJA[2], w=5))

# ---- Lucifer: la misma cara que Jesús (``jesus.py``) en negativo; la luz le viene de abajo, de una brasa
PORC, PORC2, PORC3, CARMIN = '#F6EDE2', '#CDB9BF', '#FFFFFF', '#6E3138'
NEGRO, NEGRO2, NEGRO3, LUMBRE = '#2A2036', '#45355A', '#6A5488', '#D39A55'      # LUMBRE: su filo, cálido; el de Dante es frío
IRIS, PLUMA, PLUMA2 = '#E0A63C', '#FFFDF6', '#CFC6D6'
PAPEL, PAPEL2 = '#F0DFB4', '#C7A76C'
def ala_l(s):
    """Plumas quemadas. En la izquierda queda una blanca: la última."""
    d = 'M128 180 C112 128 100 70 72 34 C50 22 22 34 4 64 C10 68 17 68 23 66 C9 84 3 102 4 122 C13 120 20 116 27 109 C16 130 13 148 18 166 C28 162 36 154 42 145 C38 164 40 180 48 192 C58 186 65 177 69 166 C71 182 80 194 94 198 Z'
    r = capas(d, [(LUMBRE, 12), (TINTA, 7)], NEGRO)+P('M70 46 C50 42 32 50 20 60 M80 74 C58 74 34 92 18 112 M90 102 C68 108 42 132 28 156 M102 130 C84 138 64 160 54 180', s=NEGRO2, w=10)+P('M23 66 C34 56 46 52 60 52 M27 109 C40 92 58 82 76 80 M42 145 C54 126 70 114 88 110 M69 166 C78 152 90 142 104 138', s=TINTA, w=5)
    return espejo(r) if s > 0 else r
def pluma(c=PLUMA, c2=PLUMA2, borde=TINTA):
    """Con la punta abajo, en (0, 0)."""
    return P('M0 0 C-4 -12 -14 -24 -12 -44 C-10 -62 0 -72 8 -78 C16 -62 18 -44 12 -28 C8 -16 4 -10 0 0 Z', c, borde, 5)+P('M1 -6 C2 -28 4 -48 7 -66 M2 -30 L-7 -38 M4 -44 L12 -50', s=c2, w=4)
BLANCA = G('translate(34 158) rotate(33) scale(.9 1)', pluma())
TUNICA_L = (capas('M54 300 V214 C60 190 96 176 146 172 H214 C264 176 300 190 306 214 V300 Z', [(LUMBRE, 12), (TINTA, 7)], NEGRO)+P('M150 170 L180 208 L210 170 Z', PORC2, TINTA, 6)+P('M148 172 C100 176 62 190 56 216 V300 H172 C158 240 150 200 148 172 Z', '#4A2744', TINTA, 6)
    +P('M148 174 C150 204 158 244 172 296', s=TINTA, w=13)+P('M148 176 C150 204 158 244 172 296', s=ORO, w=6)+P('M104 190 C100 202 96 210 94 220 M78 200 C74 208 72 214 72 222', s='#6B3A60', w=6))
MELENA_L = 'M180 26 C118 16 88 60 90 108 C90 140 84 158 58 178 C70 186 80 186 88 183 C86 192 82 199 74 207 C98 208 122 204 138 192 H222 C238 204 262 208 286 207 C278 199 274 192 272 183 C280 186 290 186 302 178 C276 158 270 140 270 108 C272 60 242 16 180 26 Z'
ROSTRO_L = 'M120 92 C117 126 124 150 140 170 C152 186 166 193 180 193 C194 193 208 186 220 170 C236 150 243 126 240 92 C232 40 128 40 120 92 Z'
CORTINA_L = 'M181 70 C172 54 152 52 139 72 C127 92 130 112 124 132 C118 152 112 170 92 190 C96 172 90 168 84 166 C92 150 90 128 91 108 C92 58 128 22 181 30 Z'
def ojo_l(s, t, mira=(0, 0)):
    x, y = 180+s*30, 108; f = lambda a, b: f'{x+s*a:.0f} {y+b:.0f}'; u, v = x+mira[0], y+mira[1]
    if t == 'cerrado': return P(f'M{f(-16, 0)} C{f(-8, 11)} {f(10, 11)} {f(18, 1)}', s=TINTA, w=6)+P(f'M{f(14, 6)} L{f(21, 10)} M{f(18, 1)} L{f(25, 3)}', s=TINTA, w=4)
    blanco = P(f'M{f(-17, 3)} C{f(-11, -13)} {f(10, -15)} {f(19, 3)} C{f(12, 13)} {f(-8, 14)} {f(-17, 3)} Z', PORC3, TINTA, 4.5)
    if t == 'grande': return C(x, y-1, 18, 17, PORC3, TINTA, 5)+C(u, v, 7, 7.5, IRIS, TINTA, 3)+C(u, v, 2.6, 3, TINTA)
    iris = lambda dy=0: C(u, v+dy, 8.5, 9, IRIS, TINTA, 3)+C(u, v+dy, 4, 5, TINTA)+C(u-3, v-3+dy, 2.6, 2.6, PORC3)
    pestana = lambda b: P(f'M{f(-18, 4)} C{f(-10, b)} {f(8, b-1)} {f(20, 3)} L{f(26, 1)}', s=TINTA, w=6.5)
    if t == 'triste': return blanco+iris(-5)+P(f'M{f(-18, 1)} C{f(-10, -14)} {f(8, -15)} {f(20, 3)}', s=TINTA, w=6)
    b = {'calma': -6, 'rendija': 1}[t]                    # cuánto le baja el párpado
    return blanco+iris(1)+P(f'M{f(-18, 3)} C{f(-12, -14)} {f(10, -16)} {f(21, 3)} C{f(8, b)} {f(-10, b+1)} {f(-18, 3)} Z', '#E6D6D2')+pestana(b)
def ceja_l(s): x = 180+s*30; return P(f'M{x-s*18} 90 C{x-s*6} 80 {x+s*8} 77 {x+s*21} 83 C{x+s*8} 84 {x-s*4} 88 {x-s*16} 95 Z', TINTA, TINTA, 4)
BOCAS_L = {'sonrie': P('M160 156 C170 165 190 166 204 153', s=CARMIN, w=6)+P('M203 149 C207 151 208 154 207 158', s=CARMIN, w=4),
    'raya': P('M166 160 C174 158 188 158 196 160', s=CARMIN, w=6), 'triste': P('M166 163 C174 156 188 156 196 163', s=CARMIN, w=6), 'o': C(180, 160, 8.5, 9.5, '#4A1420', CARMIN, 5),
    'abierta': P('M160 152 C172 157 190 157 202 151 C200 172 190 176 180 176 C170 176 162 168 160 152 Z', '#4A1420', CARMIN, 5)+P('M166 155 C176 158 188 158 197 155 L195 161 H168 Z', PORC3),
    'colmillo': P('M154 149 C168 158 194 158 210 146 C208 170 196 178 182 178 C168 178 156 168 154 149 Z', '#4A1420', CARMIN, 5)+P('M160 153 C172 158 192 158 204 151 L200 167 L194 158 C186 160 176 160 170 159 L165 168 Z', PORC3)}
CARA_L = P(ROSTRO_L, PORC, TINTA, 6)+P('M124 122 C126 150 148 189 180 190 C212 189 234 150 236 122 C228 152 206 173 180 174 C154 173 132 152 124 122 Z', '#F2C79A')+P('M180 118 C177 126 174 131 178 134 H184', s=PORC2, w=5)
CORTINAS_L = P(CORTINA_L, NEGRO, TINTA, 6)+espejo(P(CORTINA_L, NEGRO, TINTA, 6))+P('M160 46 C130 50 110 78 108 110 M106 136 C106 148 104 158 100 168 M200 46 C230 50 250 78 252 110 M254 136 C254 148 256 158 260 168 M146 52 C136 58 128 66 122 78 M214 52 C224 58 232 66 238 78', s=NEGRO3, w=5)+capas('M181 62 C184 76 168 78 160 94', [(TINTA, 15), (NEGRO, 6)])
def grieta(n=1):
    """La de la mejilla. ``n``: 1 la de siempre, 2 crecida, 3 le cruza la cara."""
    d = [GRIETA]+[GRIETA+' M216 142 L204 148 L198 162 M224 118 L236 88 L228 72'][:n > 1]+[' M240 104 L224 118 L212 120 L198 104 L204 84 L188 66 L192 46 M212 120 L216 142 L196 150 L184 176 L172 190 M198 104 L176 112 L160 98 L142 112 L126 104 M160 98 L164 76 L146 62'][:n > 2]; d = d[-1]
    return P(d, s=TINTA, w=8)+P(d, s=BRASA, w=4)
def mano_l(m='apoyada', s=-1):
    """La muñeca en (0, 0), los dedos hacia arriba. Uñas negras."""
    dedos = lambda l, w=12: capas([f'M{a} {b} L{c} {d}' for a, b, c, d in l], [(TINTA, w+8), (PORC, w)])+''.join(P(f'M{c-4:.1f} {d+1:.1f} L{c+(c-a)*.16:.1f} {d-13:.1f} L{c+4:.1f} {d+1:.1f} Z', TINTA, TINTA, 1) for a, b, c, d in l)
    palma = P('M-17 0 C-21 -18 -16 -32 0 -32 C16 -32 21 -18 17 0 Z', PORC, TINTA, 6)
    if m == 'apoyada': r = P('M-22 10 C-27 -12 -16 -24 0 -24 C16 -24 27 -12 23 10 Z', PORC, TINTA, 6)+P('M-12 8 V-8 M0 8 V-10 M12 8 V-8', s=PORC2, w=4.5)
    elif m == 'abierta': r = dedos([(-11, -24, -20, -50), (-4, -28, -7, -60), (5, -28, 8, -59), (12, -23, 22, -47)])+palma+dedos([(15, -10, 32, -24)], 11)+P('M-11 -12 C-3 -18 6 -18 12 -12', s=PORC2, w=4)
    elif m == 'dedo': r = dedos([(8, -24, 14, -56)], 11)+palma+P('M-10 -10 V-22 M0 -8 V-20', s=PORC2, w=4)
    elif m == 'pluma': r = G('translate(18 -4) rotate(-8)', pluma(NEGRO2, NEGRO3))+P('M18 -2 L14 12', s=TINTA, w=8)+P('M18 -2 L14 12', s=ORO3, w=4)+palma+P('M8 -6 C14 -14 22 -16 27 -12', s=TINTA, w=15)+P('M8 -6 C14 -14 22 -16 27 -12', s=PORC, w=8)+P('M-9 -8 V-20', s=PORC2, w=4)
    elif m == 'sello': r = P('M-9 -22 H9 L7 -58 C14 -66 8 -78 0 -78 C-8 -78 -14 -66 -7 -58 Z', ORO, TINTA, 5)+P('M-3 -44 V-62', s=ORO3, w=4)+palma+P('M-16 -12 C-8 -20 8 -20 17 -14', s=TINTA, w=14)+P('M-16 -12 C-8 -20 8 -20 17 -14', s=PORC, w=7)+P('M-15 4 H15', s=TINTA, w=17)+P('M-13 4 H13', s='#A5263A', w=9)
    return espejo(r, 0) if s > 0 else r
def manga(d, filo=True): return capas(d, [(LUMBRE, 39), (TINTA, 34), (NEGRO, 24)])
def brazo_l(lado, codo, muneca, giro=0, m='apoyada', hombro=(104, 214)):
    (a, b), (c, d), (e, f) = hombro, codo, muneca; x, y = c+(e-c)*.8, d+(f-d)*.8
    s = manga(f'M{a} {b} L{c} {d} L{x:.0f} {y:.0f}')+G(f'translate({e} {f}) rotate({giro})', mano_l(m, -1 if m in ('apoyada', 'abierta', 'dedo') else 1))+P(f'M{x-15:.0f} {y+1:.0f} L{x+15:.0f} {y+1:.0f}', s=TINTA, w=13)+P(f'M{x-15:.0f} {y+1:.0f} L{x+15:.0f} {y+1:.0f}', s=ORO, w=6)
    return G('', espejo(s) if lado > 0 else s)
def alto_l(m, s, largo=200):
    """Una mano en alto con su manga, recta hasta debajo de la barra; la muñeca en (0, 0)."""
    return G('', manga(f'M0 22 V{largo}'), mano_l(m, s), P('M-16 10 H16', s=TINTA, w=14), P('M-16 10 H16', s=ORO, w=7))

# ---- piezas
pico = lambda t, a, m=.05: max(0, 1-abs(t-a)/m)          # un golpe: 1 en ``a`` y 0 a ``m`` de ahí
val = lambda v, f: v(f) if callable(v) else v
def caras_(tipos, dibuja, de_serie):
    """{tipo: cuándo se ve} -> piezas que se relevan de golpe; una sola se dice con su nombre."""
    if isinstance(tipos, str): tipos = {tipos: lambda f: 1}
    return [Pieza(dibuja(t), corta=True, quieta=int(t == de_serie), ve=v) for t, v in tipos.items()]
def ratos(*l):
    """(desde, tipo)… -> {tipo: cuándo se ve}; cada uno dura hasta el siguiente."""
    r = {}
    for (a, t), b in zip(l, [q[0] for q in l[1:]]+[2]): r.setdefault(t, []).append((a, b))
    return {t: entre(*q) for t, q in r.items()}
def copo(x, a, dura=.3, r=5, cae=150, y=24, dx=14):
    return Pieza(C(0, 0, r, r, HIELO3, HIELO4, 2.5), eje=(0, 0), quieta=0, x=lambda f: x+dx*math.sin(9*(f-a)/dura), y=lambda f: y+cae*max(0, f-a)/dura, ve=tramo((a, 0), (a+.02, 1), (a+dura*.8, 1), (a+dura, 0)))
def esquirla(x, a, dx, alto=90, dura=.16, r=1):
    """Un trozo de hielo que salta y vuelve a caer."""
    t = lambda f: max(0, min(1, (f-a)/dura)); return Pieza(G(f'scale({r})', P('M-11 6 L-2 -14 L11 -3 L5 9 Z', HIELO, TINTA, 4)), eje=(0, 0), quieta=0, corta=True, ve=entre((a, a+dura)), x=lambda f: x+dx*t(f), y=lambda f: 190-alto*4*t(f)*(1-t(f))+30*t(f), giro=lambda f: 300*t(f)*(1 if dx > 0 else -1))
def esquirla_(x, a, dx, alto): return Pieza(P('M-13 8 L-4 -16 L13 -4 L7 11 Z', '#4A3B57', LUMBRE, 4), eje=(0, 0), quieta=0, corta=True, ve=entre((a, a+.2)), x=lambda f: x+dx*(f-a)/.2, y=lambda f: 190-4*alto*(f-a)/.2*(1-(f-a)/.2), giro=lambda f: 400*(f-a)/.2)      # roca
def vuela_pluma(a, grados, lejos, dura=.24):
    """Sale disparada del centro y se deshace."""
    c, n = math.cos(math.radians(grados)), math.sin(math.radians(grados)); k = lambda f: suave((f-a)/dura/2)*2; return Pieza(pluma(NEGRO2, NEGRO3), eje=(0, 0), quieta=0, x=lambda f: 180+c*(70+lejos*k(f)), y=lambda f: 100+n*(60+lejos*k(f)*.7)+60*max(0, (f-a)/dura)**2, giro=lambda f: grados+90+220*(f-a)/dura, sx=.7, sy=.7, ve=tramo((a, 0), (a+.005, 1), (a+dura*.7, 1), (a+dura, 0)))
AROS = lambda c, c2: C(180, 4, 58, 56, 'none', TINTA, 19)+C(180, 4, 58, 56, 'none', c, 10)+P('M132 -14 A52 50 0 0 1 166 -46', s=c2, w=4)

MIMO = capas('M0 -90 V-380', [(TINTA, 44), ('#7C8CFF', 32)])+mano(0, 0, borde=TINTA)+P('M0 -60 V-380', s='#7C8CFF', w=32)
SELLO = C(0, 0, 15, 14, '#A5263A', TINTA, 4)+P('M-6 -5 A7 7 0 0 0 -2 7 M6 -5 A7 7 0 0 1 2 7', s=ORO3, w=3.5)        # lacre, con el halo partido
def contrato(y0=-74, firmado=False):
    """Un pergamino colgando de su rodillo; la firma va en (0, 26)."""
    return P(f'M-36 {y0} H36 V44 L24 38 L12 46 L0 38 L-12 46 L-24 38 L-36 44 Z', PAPEL, TINTA, 6)+P(f'M-22 {y0+24} H20 M-22 {y0+40} H12 M-22 {y0+56} H22 M-22 {y0+72} H6', s=PAPEL2, w=6)+P(f'M-43 {y0} H43', s=TINTA, w=21)+P(f'M-41 {y0} H41', s=PAPEL2, w=11)+(SELLO.replace('cx="0" cy="0"', 'cx="0" cy="24"') if firmado else '')
def chispas(x, y, r0, r1, n, c=ORO3, w=7): return capas(' '.join(f'M{x+r0*math.sin(a):.0f} {y-r0*math.cos(a):.0f} L{x+r1*math.sin(a):.0f} {y-r1*math.cos(a):.0f}' for a in (math.tau*(i+.5)/n for i in range(n))), [(TINTA, w+7), (c, w)])
def nube(r, c): return C(-r*.7, 2, r*.75, r*.7, c)+C(r*.75, 3, r*.7, r*.62, c)+C(0, -r*.35, r, r*.9, c)
def humo(x, y, r, a, c='#4A3B57', dx=0, sube=40, dura=.16):
    k = lambda f: suave((f-a)/dura); return Pieza(nube(r, c), eje=(0, 0), quieta=0, x=lambda f: x+dx*k(f), y=lambda f: y-sube*k(f), sx=lambda f: .4+k(f), sy=lambda f: .4+k(f), ve=tramo((a, 0), (a+.015, 1), (a+dura*.5, .9), (a+dura, 0)))
def cae_pluma(x, y, a, dura=.4, cae=150, dx=20, c=None, v=3):
    """Baja meciéndose; sin color, sale blanca y se quema por el camino."""
    t = lambda f: max(0, min(1, (f-a)/dura)); d = [Pieza(pluma(c, NEGRO3), eje=(0, 0), quieta=0)] if c else [Pieza(pluma(), eje=(0, 0), quieta=0, corta=True, ve=lambda f: int(t(f) < .45)), Pieza(pluma(NEGRO2, NEGRO3), eje=(0, 0), quieta=0, corta=True, ve=lambda f: int(t(f) >= .45))]
    return grupo(*d, eje=(0, -40), quieta=0, x=lambda f: x+dx*math.sin(v*math.tau*t(f)), y=lambda f: y+cae*t(f), giro=lambda f: 34*math.cos(v*math.tau*t(f)), sx=.55, sy=.55, ve=tramo((a, 0), (a+.02, 1), (a+dura*.82, 1), (a+dura, 0)))
# ---- el ajedrez: las suyas, negras; las de enfrente se mueven solas, y su rey lleva halo entero
def ficha(d, blanca=False): return P(d+' M-17 0 H17 V-10 H-17 Z', PLUMA if blanca else NEGRO2, TINTA if blanca else LUMBRE, 5)
CABALLO = ficha('M-12 -10 C-14 -24 2 -26 -2 -34 L-16 -28 L-19 -38 L-4 -54 L0 -62 L6 -54 C18 -46 16 -26 12 -10 Z')+C(0, -46, 2.6, 2.6, LUMBRE)
REY_N = ficha('M-10 -10 L-7 -44 H7 L10 -10 Z M-13 -44 H13 L9 -56 H-9 Z')+P('M-10 -60 A13 13 0 0 1 -6 -78 M10 -60 A13 13 0 0 0 6 -78', s=ORO, w=5)
PEON = ficha('M-10 -10 L-5 -32 H5 L10 -10 Z', True)+C(0, -40, 12, 11, PLUMA, TINTA, 5)
REY_B = ficha('M-10 -10 L-7 -44 H7 L10 -10 Z M-13 -44 H13 L9 -56 H-9 Z', True)+C(0, -72, 14, 7, 'none', TINTA, 9)+C(0, -72, 14, 7, 'none', '#FFD970', 5)
TABLERO = P('M-20 300 V192 H380 V300 Z', NEGRO, LUMBRE, 5)+''.join(P(f'M{x} 196 h38 v20 h-38 Z', PORC if i % 2 else NEGRO2) for i, x in enumerate(range(-10, 370, 38)))
# ---- la serpiente, enroscada en la manzana, con su halo partido
def serpiente():
    tubo = lambda d: capas(d, [(LUMBRE, 38), (TINTA, 33), (NEGRO2, 23)])+P(d, s=NEGRO3, w=5, x=' stroke-dasharray="1 14"')
    manzana = P('M180 62 C146 38 100 60 102 110 C104 160 146 188 180 178 C214 188 256 160 258 110 C260 60 214 38 180 62 Z', '#B8352F', TINTA, 7)+P('M120 104 C118 84 128 74 142 72', s='#E2694C', w=9)+P('M150 168 C164 172 176 168 184 168', s=ROJA[1], w=8)+P('M262 84 C244 78 232 88 234 100 C218 102 214 118 226 126 C222 140 236 150 256 142 Z', '#FBE9C0', TINTA, 6)+C(246, 116, 5, 8, '#6B3F26')
    halo = ''.join(G('translate(76 4) scale(.5)', mitad_halo(s, LUMBRE)) for s in (-1, 1))
    cabeza = P('M134 76 L112 92 L118 76 M112 92 L122 102', s=TINTA, w=11)+P('M134 76 L112 92 L118 76 M112 92 L122 102', s=BRASA, w=5)+P('M206 36 C200 14 158 12 138 42 C124 64 126 80 142 82 C172 84 212 70 206 36 Z', NEGRO2, LUMBRE, 12)+P('M206 36 C200 14 158 12 138 42 C124 64 126 80 142 82 C172 84 212 70 206 36 Z', NEGRO2, TINTA, 6)+P('M138 56 L158 50 L151 65 Z M174 46 L192 44 L183 59 Z', IRIS, TINTA, 3)
    return tubo('M268 150 C292 104 272 46 204 42')+manzana+tubo('M96 142 C130 176 224 178 268 150')+tubo('M96 142 C60 164 62 190 110 196 H250 C300 194 304 176 282 168')+halo+cabeza
def zarpa(x, y):
    """La del workspace scratch: la mano de porcelana, rajada hasta la muñeca; las uñas las pone ``zarpazo.py``."""
    d = [(-15, -28, -38, -96), (-5, -36, -13, -118), (7, -36, 13, -118), (16, -28, 39, -96)]; h = [f'M{a} {b} L{c} {e}' for a, b, c, e in d]
    return G(f'translate({x} {y})', P('M-22 -10 H22 V300 H-22 Z', PORC, TINTA, 8), capas(h+['M16 -8 L46 -36'], [(TINTA, 27), (PORC, 16)]), P('M-20 12 C-28 -20 -22 -46 0 -46 C22 -46 28 -20 20 12 V110 H-20 Z', PORC, TINTA, 8), capas(h+['M16 -8 L46 -36'], [(PORC, 16)]), P('M-16 4 V108 H16 V4 Z', PORC),
        P('M4 -38 L-6 -20 L6 -6 L-6 14 L4 34 L-4 60 M6 -6 L18 2', s=TINTA, w=10), P('M4 -38 L-6 -20 L6 -6 L-6 14 L4 34 L-4 60 M6 -6 L18 2', s=BRASA, w=5), P('M-52 880 L-38 90 H38 L52 880 Z', NEGRO, LUMBRE, 14), P('M-52 880 L-38 90 H38 L52 880 Z', NEGRO, TINTA, 8), P('M-38 98 H38', s=TINTA, w=24), P('M-36 98 H36', s=ORO, w=13))

class Satanas(Gato):
    defs, borde, color1, color2 = DEFS, TINTA, ORO3, LLANTO
    suyos = ('bailar',)                 # el de Dante está atrapado: no saluda, ni pasea, ni se va
    def dp(self, ojos='calma', bocas='muerde', pena=0, izq=None, der=None, halo=0, aro=(), alas=0, alitas=0, garras=({}, {}), helada=None, manos=True, encima=(), **cabeza):
        """Dante por piezas. ``izq``/``der``: (ojos, bocas, movimiento) de las caras de los lados; ``halo``: 1, las mitades se juntan; ``alas``: grados que se cierran."""
        def lado(s, v):
            o, b, m = {**dict(enumerate(('calma', 'gime', {}))), **dict(enumerate(v or ()))}.values()
            return grupo(*caras_(b, lambda t: lado_base(s, t), 'gime'), *caras_(o, lambda t: lado_ojo(s, t), 'calma'), Pieza(lado_encima(s)), eje=(180+s*52, 178), **m)
        ala_ = lambda s, d, eje, g: Pieza(d, eje=eje, giro=lambda f: -s*val(g, f))
        media = lambda s: Pieza(mitad_halo(s), eje=(180+s*16, 62), x=lambda f: -s*7*val(halo, f), giro=lambda f: -s*5*val(halo, f))
        return [ala_(-1, alita(-1), (88, 178), alitas), ala_(1, alita(1), (272, 178), alitas), ala_(-1, ala(-1), (120, 168), alas), ala_(1, ala(1), (240, 168), alas), Pieza(pecho()), lado(-1, izq), lado(1, der),
            grupo(media(-1), media(1), *aro, Pieza(FRENTE), *caras_(ojos, lambda t: G('', ojo_c(-1, t), ojo_c(1, t)), 'calma'), *(Pieza(ceja_c(s), eje=(180+s*29, 86), giro=lambda f, s=s: s*val(pena, f)) for s in (-1, 1)), Pieza(NARIZ), *caras_(bocas, BOCAS.get, 'muerde'),
                Pieza(''.join(hilo(d) for d in LLANTOS)+P(GRIETA, s=TINTA, w=9)+P(GRIETA, s=BRASA, w=4.5)+pelo()), *encima, eje=(180, 196), **cabeza),
            Pieza(hielo(), **(helada or {}))]+([Pieza(garra(s), eje=(180+s*128, 207), **m) for s, m in zip((-1, 1), garras)] if manos else [])
    def dante(self, **p): return foto(self.dp(**p), 0)
    def lp(self, ojos='calma', bocas='sonrie', pena=0, mira=0, grietas={1: lambda f: 1}, halo=0, alas=0, izq=None, der=None, manos=True, encima=(), medio=(), blanca=None, **cabeza):
        """Lucifer por piezas; como ``dp``. ``izq``/``der``: cómo se mueven sus manos; ``grietas``: {tamaño: cuándo}; ``medio``: entre el cuerpo y la cabeza."""
        ala_ = lambda s, *mas: grupo(Pieza(ala_l(s)), *mas, eje=(180+s*56, 180), giro=lambda f: -s*val(alas, f)); pares = (lambda t, s: ojos[t][s > 0] if isinstance(ojos, dict) and isinstance(ojos[t], tuple) else t)
        media = lambda s: Pieza(mitad_halo(s, LUMBRE), eje=(180+s*16, 62), x=lambda f: -s*7*val(halo, f), giro=lambda f: -s*5*val(halo, f))
        return [ala_(-1, Pieza(BLANCA, **(blanca or {}))), ala_(1), grupo(media(-1), media(1), Pieza(P(MELENA_L, s=LUMBRE, w=12)+P(MELENA_L, NEGRO, TINTA, 7)), eje=(180, 196), **cabeza), Pieza(TUNICA_L), *medio,
            grupo(Pieza(CARA_L), grupo(*caras_(ojos, lambda t: G('', ojo_l(-1, t), ojo_l(1, t)) if t != 'guino' else G('', ojo_l(-1, 'calma'), ojo_l(1, 'cerrado')), 'calma'), x=mira), *(Pieza(ceja_l(s), eje=(180+s*30, 84), giro=lambda f, s=s: s*val(pena, f)) for s in (-1, 1)), *caras_(bocas, BOCAS_L.get, 'sonrie'),
                *caras_(grietas, grieta, 1), Pieza(CORTINAS_L), *encima, eje=(180, 196), **cabeza)]+([Pieza(self.apoyada(s), eje=(180+s*126, 207), **(m or {})) for s, m in ((-1, izq), (1, der))] if manos else [])
    def lucifer(self, **p): return foto(self.lp(**p), 0)
    def reposo(self): return self.lucifer()
    def apoyada(self, lado, alza=0): return brazo_l(lado, (74, 206), (54, 198-alza))
    def fotos(self, l, momentos, **p): return [self.svg(foto(l, f), **p) for f in momentos]
    def fluido(self): return {'idle': (self.retoque(), 5800, 145, 0), 'pensar': (self.ajedrez(), 7200, 180, 350), 'caminar': (self.escalera(), 1120, 56, 0), 'caricia': (self.firma(), 5000, 150, 0), 'saludar': (self.estrellado(), 3600, 144, 0, 0, 1),
        'otra': (self.aletea(), 5600, 140, 0), 'otra_caricia': (self.aro_entero(), 4600, 138, 0), 'bailar': (self.cabezazos(), 2720, 96, 350, 4), 'cambio': (self.se_rompe(), 2600, 104, 0, 0, 1), 'volver': (self.se_hiela(), 2400, 120, 0, 0, 1)}

    # ---- Lucifer
    def retoque(self):                  # la grieta le crece en mitad de la sonrisa; se la borra con el dedo, como quien se retoca, y aquí no ha pasado nada
        crece, borra = .16, .47; roza = tramo((.34, 0), (.38, 1), (.5, 1), (.54, 0)); sube = tramo((.25, 190), (.33, 0), (.52, 0), (.6, 190))
        dedo = Pieza(alto_l('dedo', 1), eje=(0, 0), quieta=0, corta=True, ve=entre((.25, .6)), x=lambda f: 236+3*onda(f, 16)*roza(f), y=lambda f: 176+sube(f)+9*onda(f, 16, .25)*roza(f), giro=-10)
        l = self.lp(ratos((0, 'calma'), (crece+.01, 'grande'), (.34, 'cerrado'), (.52, 'calma'), (.6, 'guino'), (.7, 'rendija'), (.88, 'calma')), ratos((0, 'sonrie'), (crece+.02, 'raya'), (.5, 'sonrie'), (.58, 'colmillo'), (.74, 'sonrie')), grietas=ratos((0, 1), (crece, 2), (borra, 1)), mira=tramo((.18, 0), (.2, 5), (.33, 5), (.36, 0)),
            alas=lambda f: 5*pico(f, .05, .05)-7*pico(f, crece+.02, .04)+6*pico(f, .62, .06), blanca=dict(eje=(66, 100), giro=lambda f: 7*pico(f, .08, .05)+9*pico(f, .64, .07)), der=dict(y=tramo((.21, 0), (.26, 60), (.57, 60), (.63, 0))), giro=lambda f: 4*roza(f)-3*tramo((.56, 0), (.62, 1), (.72, 1), (.8, 0))(f)+2*pico(f, crece+.02, .03))
        brillo = Pieza(chispas(226, 142, 13, 21, 6, BRASA, 4), eje=(226, 142), quieta=0, corta=True, ve=entre((crece, crece+.05)), sx=lambda f: .7+9*(f-crece), sy=lambda f: .7+9*(f-crece))
        return [*l, brillo, dedo]
    def firma(self):                    # por un momento lo quieren, y cierra los ojos. Luego se acuerda de quién es: la mano sale con el contrato firmado
        lleva, sella, suelta = .5, .6, .68; frota = tramo((.12, 0), (.16, 1), (.34, 1), (.38, 0)); baja = tramo((.4, 200), (.48, 0), (.84, 0), (.92, 200)); aprieta = lambda f: pico(f, sella, .03)
        m = Pieza(MIMO, eje=(0, 0), quieta=0, x=lambda f: 180+12*onda(f, 11)*frota(f)+tramo((lleva, 0), (sella-.02, 118), (.8, 118), (.9, 0))(f), y=lambda f: tramo((0, -260), (.1, 18), (lleva, 18), (.55, -6), (sella, 104), (suelta-.03, 104), (.77, -260), (1, -260))(f))
        papel = grupo(Pieza(contrato(), quieta=0), Pieza(SELLO, eje=(0, 0), quieta=0, corta=True, ve=entre((sella, 2)), y=24, sx=lambda f: 1+.5*pico(f, sella+.02, .05), sy=lambda f: 1+.5*pico(f, sella+.02, .05)), eje=(0, -74), quieta=0, corta=True, ve=entre((.4, .92)), x=298, y=lambda f: 96+baja(f)+5*aprieta(f), giro=lambda f: 3+3*onda(f, 7)*tramo((.44, 1), (.56, 0))(f), sy=tramo((.42, .15), (.5, 1.08), (.54, 1), (.77, 1), (.83, .12)))
        sujeta = Pieza(alto_l('abierta', 1, 220), eje=(0, 0), quieta=0, corta=True, ve=entre((.4, .92)), x=332, y=lambda f: 92+baja(f), giro=-8)
        toma = Pieza(chispas(298, 122, 24, 40, 9), eje=(298, 122), quieta=0, corta=True, ve=entre((sella, sella+.06)), sx=lambda f: .7+8*(f-sella), sy=lambda f: .7+8*(f-sella))
        l = self.lp(ratos((0, 'calma'), (.06, 'grande'), (.13, 'triste'), (.18, 'cerrado'), (.38, 'grande'), (.44, 'rendija'), (.74, 'guino'), (.84, 'rendija'), (.94, 'calma')), ratos((0, 'sonrie'), (.07, 'o'), (.13, 'triste'), (.22, 'sonrie'), (.37, 'o'), (.43, 'sonrie'), (sella, 'colmillo'), (.9, 'sonrie')), pena=tramo((.1, 0), (.17, 17), (.36, 17), (.39, 0)), halo=lambda f: tramo((.16, 0), (.28, .8), (.36, .8), (.39, -.5), (.43, 0))(f)+.12*onda(f, 30)*frota(f),
            mira=tramo((.43, 0), (.47, 5), (.72, 5), (.76, 0)), alas=lambda f: 8*frota(f)-5*pico(f, .39, .04), der=dict(y=tramo((.35, 0), (.4, 60), (.9, 60), (.96, 0))), y=lambda f: 6*frota(f), giro=lambda f: 3*onda(f, 11, -.06)*frota(f)+tramo((.42, 0), (.48, 4), (.84, 4), (.92, 0))(f))
        return [*l, sujeta, papel, m, toma]
    def ajedrez(self):                  # contra alguien que no se ve. Le deshace la jugada cuando cree que nadie mira, y se la deshacen a él
        mueve, juega, trampa, pillado = .1, .3, .56, .8
        cab = lambda f: tramo((mueve, 0), (mueve+.08, 1), (pillado, 1), (pillado+.06, 0))(f); peon = lambda f: tramo((juega, 0), (juega+.1, 1), (trampa, 1), (trampa+.08, 0))(f); salto_ = lambda f: 34*math.sin(math.pi*min(1, max(0, (f-mueve)/.08)))
        luz = lambda a, b, x: Pieza(C(0, 0, 34, 40, 'url(#gloria2)'), eje=(0, 0), quieta=0, x=x, y=164, ve=tramo((a-.03, 0), (a, 1), (b, 1), (b+.03, 0)))
        xc, xp = lambda f: 62+46*cab(f), lambda f: 300-46*peon(f); p = lambda d, x, **m: Pieza(d, eje=(0, 0), quieta=0, x=x, **({'y': 199} | m))
        empuja = lambda q, s, a, b, x, **m: Pieza(G(f'rotate({-s*52})', alto_l(q, s, 260)), eje=(0, 0), quieta=0, corta=True, ve=entre((a, b)), x=x, **m)
        mano_i = empuja('dedo', -1, mueve-.05, mueve+.14, lambda f: xc(f)-62-80*tramo((mueve-.05, 1), (mueve-.01, 0), (mueve+.09, 0), (mueve+.14, 1))(f), y=lambda f: 196-salto_(f)+60*tramo((mueve-.05, 1), (mueve-.01, 0), (mueve+.09, 0), (mueve+.14, 1))(f))
        mano_d = empuja('dedo', -1, trampa-.07, trampa+.13, lambda f: xp(f)-62-20*tramo((trampa-.07, 1), (trampa-.01, 0), (trampa+.08, 0), (trampa+.13, 1))(f), y=lambda f: 198+90*tramo((trampa-.07, 1), (trampa-.01, 0), (trampa+.08, 0), (trampa+.13, 1))(f))
        silba = Pieza(nota(0, 0, ORO3, TINTA), eje=(0, 0), quieta=0, x=lambda f: 74-26*(f-trampa)/.16, y=lambda f: 88-46*(f-trampa)/.16, ve=tramo((trampa-.02, 0), (trampa, 1), (trampa+.1, 1), (trampa+.15, 0)), giro=lambda f: 10*onda(f, 12))
        l = self.lp(ratos((0, 'calma'), (mueve+.09, 'rendija'), (juega+.03, 'calma'), (juega+.11, 'grande'), (trampa-.08, 'triste'), (trampa+.14, 'rendija'), (pillado-.01, 'grande'), (.94, 'calma')), ratos((0, 'sonrie'), (juega+.1, 'raya'), (trampa-.06, 'o'), (trampa+.13, 'colmillo'), (pillado-.01, 'raya'), (.95, 'sonrie')), mira=lambda f: tramo((0, 0), (.04, -4), (mueve+.1, -4), (juega, 5), (trampa-.1, 5), (trampa-.07, -6), (trampa+.13, -6), (trampa+.16, 4), (pillado, 4), (pillado+.03, -5), (.94, -5), (1, 0))(f),
            grietas={1: lambda f: int(not juega+.11 <= f < trampa-.06 and not pillado <= f < .93), 2: entre((juega+.11, trampa-.06), (pillado, .93))}, alas=lambda f: -6*pico(f, juega+.12, .04)-6*pico(f, pillado+.02, .04), manos=False, giro=tramo((0, 0), (.05, -2), (.2, -2), (juega, 2), (trampa-.1, 2), (trampa-.06, -5), (trampa+.13, -5), (trampa+.18, 2), (pillado, 2), (pillado+.05, -3), (.92, -3), (1, 0)))
        return [*l, Pieza(TABLERO, quieta=0), luz(juega, juega+.1, lambda f: xp(f)), luz(pillado, pillado+.07, lambda f: xc(f)), p(REY_N, 22), p(REY_B, 342), p(PEON, xp), p(CABALLO, xc, y=lambda f: 199-salto_(f)), mano_i, mano_d, silba]
    def figura_l(self, ojos='rendija', bocas='sonrie', t=0, mira=5):
        """De cuerpo entero, bajando: ``t``, de 0 a 2 pasos, o una función de ``f``."""
        t = t if callable(t) else (lambda v: lambda f: v)(t)
        def pie(k):                     # un paso apoyado, con el escalón; el siguiente, en el aire, hasta el de más abajo
            u = lambda f: (t(f)+k) % 2; x = lambda f: 216-70*u(f) if u(f) < 1 else 146+70*suave(u(f)-1); y = lambda f: 190-24*u(f) if u(f) < 1 else 166+24*suave(u(f)-1)-26*math.sin(math.pi*(u(f)-1))
            return Pieza(P('M-9 -46 H9 V-12 C20 -10 28 -6 28 0 H-9 Z', PORC, TINTA, 6)+P('M16 -1 V-5 M23 -1 V-4', s=PORC2, w=3), eje=(0, 0), quieta=0, x=x, y=y)
        bota = lambda f: 4*math.cos(math.tau*t(f)); v = self.lp(ojos, bocas, mira=mira, manos=False); cab = lambda *q: grupo(*q, eje=(180, 196), quieta=0, sx=.56, sy=.56, x=4, y=-88)
        ropa = capas('M152 110 C140 132 130 156 120 180 L142 173 L160 182 L180 173 L200 182 L216 173 L238 178 C230 150 224 130 214 110 Z', [(LUMBRE, 12), (TINTA, 7)], NEGRO)+P('M170 108 C172 132 166 158 159 180 L142 173 L122 179 C133 154 142 132 152 110 Z', '#4A2744', TINTA, 5)+P('M170 110 C172 132 166 158 160 178', s=ORO, w=5)
        brazo = Pieza(capas('M206 122 L232 138 L256 118', [(LUMBRE, 29), (TINTA, 24), (NEGRO, 15)])+G('translate(262 108) rotate(24) scale(.8)', mano_l('dedo', 1)), eje=(206, 122), quieta=0, giro=lambda f: 4*math.sin(math.tau*t(f)))
        fuego = Pieza(P('M0 6 C-16 4 -16 -12 -6 -22 C-2 -28 0 -32 2 -40 C14 -26 18 -14 14 -4 C11 4 6 7 0 6 Z', BRASA, TINTA, 5)+P('M1 2 C-7 0 -6 -10 2 -18 C9 -10 9 1 1 2 Z', LUZ), eje=(0, 0), quieta=0, x=lambda f: 287+math.sin(math.tau*t(f)), y=lambda f: 62+5*math.sin(math.tau*t(f)), sx=lambda f: 1+.12*math.sin(math.tau*2*t(f)), sy=lambda f: 1-.14*math.sin(math.tau*2*t(f)))
        return [pie(1), pie(0), grupo(cab(v[0], v[1], v[2]), Pieza(ropa, eje=(183, 110), quieta=0, giro=lambda f: 2.5*math.sin(math.tau*t(f)), sy=lambda f: 1+.03*math.cos(math.tau*t(f))), cab(v[-1]), brazo, fuego, quieta=0, y=bota)]
    def escalera(self):                 # baja una escalera que no se acaba, y nunca llega más abajo
        t = lambda f: 2*f; losa = lambda j: P(f'M{178+70*j} {192+24*j} h66 v15 h-66 Z', '#4B3D5E', TINTA, 6)+P(f'M{182+70*j} {194+24*j} h58', s=BRASA, w=5)
        return [grupo(Pieza(''.join(losa(j) for j in range(-4, 3)), quieta=0), eje=(0, 0), quieta=0, x=lambda f: -70*(t(f) % 1), y=lambda f: -24*(t(f) % 1)), *self.figura_l(t=t)]
    def estrellado(self):                      # el lucero cae, se estrella, y de su propio cráter sale él, sacudiéndose y con una reverencia. Las plumas bajan blancas y se queman
        choca = .17; cae = lambda f: -90+290*min(1, f/choca)**1.5; antes = entre((0, choca))
        lucero = grupo(Pieza(P('M6 -16 L150 -290 L26 14 Z', ORO3)+P('M4 -8 L110 -214 L16 8 Z', '#FFF6D0'), quieta=0), Pieza(P('M0 -40 L10 -10 L40 0 L10 10 L0 40 L-10 10 L-40 0 L-10 -10 Z', '#FFF6D0', ORO, 6), eje=(0, 0), quieta=0, giro=lambda f: 500*f), eje=(0, 0), quieta=0, corta=True, ve=antes, x=lambda f: 330-150*min(1, f/choca), y=cae)
        golpe = [Pieza(C(180, 196, 150, 120, '#FFF6D0'), eje=(180, 207), quieta=0, sx=tramo((choca, .2), (choca+.03, 1.1)), sy=tramo((choca, .2), (choca+.03, 1.1)), ve=tramo((choca-.005, 0), (choca, 1), (choca+.03, 1), (choca+.08, 0))), *(esquirla_(180+dx*.3, choca, dx, h) for dx, h in ((-130, 90), (-70, 150), (74, 140), (136, 96)))]
        nubes = [humo(x_, y_, r, choca+a, '#4A3B57', dx, sb, .24) for x_, y_, r, a, dx, sb in ((90, 196, 34, .01, -50, 30), (270, 196, 34, .01, 50, 30), (140, 180, 38, .03, -20, 60), (222, 180, 38, .04, 22, 60), (180, 190, 42, .06, 0, 80))]
        ojos_ = Pieza(C(150, 150, 12, 7, BRASA, TINTA, 4)+C(210, 150, 12, 7, BRASA, TINTA, 4), eje=(180, 150), quieta=0, corta=True, ve=entre((choca+.08, .37)), sy=lambda f: 1-.9*pico(f, .3, .015))
        sale = tramo((.33, 250), (.44, -10), (.48, 0)); baja = tramo((.6, 0), (.65, 1), (.72, 1), (.77, 0)); mano_ = Pieza(alto_l('abierta', -1, 220), eje=(0, 0), quieta=0, corta=True, ve=entre((.55, .94)), x=lambda f: 66+66*baja(f), y=lambda f: 128+tramo((.55, 200), (.6, 0), (.86, 0), (.93, 200))(f)+74*baja(f), giro=lambda f: -8+84*baja(f)+9*onda(f, 15)*tramo((.77, 0), (.79, 1), (.86, 1), (.88, 0))(f))
        l = self.lp(ratos((0, 'cerrado'), (.5, 'calma'), (.61, 'cerrado'), (.75, 'rendija'), (.79, 'guino'), (.88, 'calma')), ratos((0, 'raya'), (.5, 'sonrie'), (.77, 'colmillo'), (.9, 'sonrie')), izq=dict(y=tramo((.5, 0), (.55, 60), (.92, 60), (.97, 0))), alas=lambda f: 26*tramo((.44, 1), (.5, 0))(f)-8*pico(f, .52, .04)+10*baja(f), y=lambda f: 15*baja(f), giro=lambda f: 9*baja(f)+5*onda(f, 30)*tramo((.44, 0), (.45, 1), (.49, 1), (.51, 0))(f))
        return [lucero, grupo(*l, y=sale, corta=True, ve=entre((.33, 2))), ojos_, *golpe, *nubes, mano_, *(cae_pluma(x_, y_, a, .42, 190, dx) for x_, y_, a, dx in ((60, -10, .22, 22), (300, -20, .27, -22), (118, -30, .4, 18), (330, 0, .5, 14), (24, 0, .46, -14)))]

    # ---- los dos cambios
    def se_rompe(self):                 # la grieta le cruza la cara; se la tapa sonriendo, no le cabe en la mano, y lo de dentro se abre en tres
        uno, dos, rompe = .07, .2, .42; tiembla = lambda f: 2.6*onda(f, 52)*entre((.24, rompe))(f); tapa = tramo((.1, 200), (.17, 0), (.33, 0), (.4, 30))
        l = self.lp(ratos((0, 'calma'), (uno, 'grande'), (.15, 'rendija'), (dos+.04, 'grande')), ratos((0, 'sonrie'), (.34, 'colmillo')), grietas=ratos((0, 1), (uno, 2), (dos, 3)), pena=tramo((dos, 0), (.3, 20)), der=dict(y=tramo((.07, 0), (.1, 60))), alas=lambda f: -10*tramo((dos, 0), (rompe, 1))(f), halo=lambda f: -1.2*tramo((dos, 0), (rompe, 1))(f))
        mano_ = Pieza(alto_l('abierta', 1), eje=(0, 0), quieta=0, corta=True, ve=entre((.1, rompe)), x=lambda f: 238+tiembla(f), y=lambda f: 162+tapa(f), giro=-14)
        brasa = Pieza(C(180, 120, 130, 130, 'url(#ascua)'), eje=(180, 120), quieta=0, ve=tramo((dos, 0), (rompe-.02, 1), (rompe+.06, 1), (.58, 0)), sx=tramo((dos, .5), (rompe, 1.15)), sy=tramo((dos, .5), (rompe, 1.15)))
        pinchos = 'M'+' L'.join(f'{180+q*math.sin(i*math.pi/14):.0f} {110-q*.86*math.cos(i*math.pi/14):.0f}' for i in range(28) for q in ((92 if i % 2 else (188 if i % 4 else 150)),))+' Z'
        fogonazo = Pieza(P(pinchos, BRASA, TINTA, 7)+G('translate(180 110) scale(.74) translate(-180 -110)', P(pinchos, LUZ))+C(180, 110, 54, 50, '#FFFBEA'), eje=(180, 110), quieta=0, sx=tramo((rompe-.03, .1), (rompe+.01, 1.1)), sy=tramo((rompe-.03, .1), (rompe+.01, 1.1)), ve=tramo((rompe-.035, 0), (rompe-.03, 1), (rompe+.015, 1), (rompe+.07, 0)))
        sale = tramo((rompe, .6), (.5, 1.08), (.56, .98), (.62, 1)); ruge = entre((rompe, .78)); abre = tramo((rompe+.04, 1), (.56, -.12), (.62, 0)); sube = tramo((.55, 70), (.64, -6), (.69, 0))
        lado = lambda s: ({'grande': entre((0, .8)), 'calma': entre((.8, 2))}, {'abierta': entre((0, .8)), 'gime': entre((.8, 2))}, dict(x=lambda f: -s*58*abre(f), giro=lambda f: s*2*onda(f, 30)*ruge(f)))
        el = self.dp({'grande': entre((0, .82)), 'calma': entre((.82, 2))}, {'abierta': ruge, 'muerde': entre((.78, 2))}, izq=lado(-1), der=lado(1), alas=lambda f: 58*abre(f), alitas=lambda f: 40*abre(f), helada=dict(y=sube), garras=(dict(y=tramo((.58, 80), (.66, -8), (.7, 0))), dict(y=tramo((.61, 80), (.69, -8), (.73, 0)))), giro=lambda f: 2.5*onda(f, 38)*ruge(f), y=tramo((.5, 0), (.56, -6), (.76, -6), (.84, 0)))
        return [brasa, grupo(*l, corta=True, ve=entre((0, rompe)), x=tiembla), mano_, grupo(*el, corta=True, ve=entre((rompe, 2)), sx=sale, sy=sale), fogonazo, *(vuela_pluma(rompe+.005, a, d) for a, d in ((-150, 210), (-118, 190), (-62, 190), (-30, 210), (-175, 190), (-5, 190))), *(esquirla(x, .6, dx, h, .18) for x, dx, h in ((50, -30, 70), (120, -16, 96), (240, 16, 96), (312, 30, 70)))]
    def se_hiela(self):                 # llora tanto que se hiela entero; el hielo se rompe y sale Lucifer, quitándose la escarcha del hombro
        sube, otro, raja, rompe = .3, .42, .5, .6; dentro_ = lambda a, b: dict(corta=True, ve=entre((a, b)))
        el = self.dp({'calma': entre((0, .05)), 'triste': entre((.05, 2))}, {'muerde': entre((0, .06)), 'cerrada': entre((.06, 2))}, pena=tramo((.04, 0), (.1, 24)), izq=({'calma': entre((0, .07)), 'cerrado': entre((.07, 2))}, {'gime': entre((0, .07)), 'cerrada': entre((.07, 2))}, {}), der=({'calma': entre((0, .09)), 'cerrado': entre((.09, 2))}, {'gime': entre((0, .09)), 'cerrada': entre((.09, 2))}, {}), alas=lambda f: 26*tramo((.1, 0), (.26, 1))(f), alitas=lambda f: 50*tramo((.1, 0), (.26, 1))(f), y=tramo((.04, 0), (.14, 7)))
        chorros = [Pieza(hilo(f'M{x} {y} C{x+4} {y+20} {x-4} {y+44} {x} {y+h}', w), eje=(x, y), quieta=0, corta=True, ve=entre((a, sube)), sy=tramo((a, .05), (a+.1, 1))) for x, y, h, w, a in ((222, 114, 78, 11, .08), (150, 114, 78, 11, .1), (78, 102, 92, 10, .09), (282, 102, 92, 10, .12), (64, 104, 92, 8, .15), (296, 104, 92, 8, .17))]
        d = 'M14 300 V186 L6 120 L26 40 L20 0 L84 -42 L150 -34 L200 -50 L274 -38 L338 -4 L332 50 L354 124 L346 190 V300 Z'; bloque = lambda op: f'<g fill-opacity="{op}">'+P(d, HIELO, HIELO4, 8)+'</g>'+P('M38 44 L34 6 L88 -28 L140 -22 M330 130 L336 180 M26 130 L34 92', s=HIELO3, w=9)
        alto = tramo((.12, .02), (sube, 1.04), (sube+.03, 1)); sil = lambda d_, a, b: Pieza(silueta(d_, '#5597BB'), quieta=0, sx=.8, sy=.88, ve=tramo((a, 0), (a+.04, 1), (b, 1), (b+.05, 0)))
        tiembla = lambda f: 2.4*onda(f, 50)*entre((raja, rompe))(f); r1 = 'M204 -50 L190 6 L214 44 L176 92'; r2 = r1+' L204 140 L170 180 L186 207 M214 44 L268 66 L330 60 M176 92 L110 84 L70 118 L34 110 M204 140 L262 150 L300 190'
        hielos = grupo(Pieza(bloque(.5), quieta=0, **dentro_(0, sube+.03)), Pieza(bloque(1), quieta=0, **dentro_(sube+.03, 2)), sil(self.dante(manos=False), sube+.01, otro), sil(self.lucifer(), otro, rompe+.05), *(Pieza(P(r, s=TINTA, w=11)+P(r, s=HIELO3, w=5), quieta=0, **dentro_(a, b)) for r, a, b in ((r1, raja, raja+.05), (r2, raja+.05, 2))), eje=(180, 207), quieta=0, corta=True, ve=entre((.12, rompe)), sy=alto, x=tiembla)
        trozos = [grupo(Pieza(P(q, HIELO, TINTA, 6)+P(q2, s=HIELO3, w=6), eje=(0, 0), quieta=0), eje=(0, 0), quieta=0, corta=True, ve=entre((rompe, rompe+.18)), x=lambda f, x=x, dx=dx: x+dx*(f-rompe)/.18, y=lambda f, y=y, v=v: y-v*(f-rompe)/.18+330*max(0, (f-rompe)/.18)**2, giro=lambda f, dx=dx: dx*1.1*(f-rompe)/.18) for x, y, dx, v, q, q2 in
            ((90, 10, -90, 60, 'M-40 30 L-34 -34 L20 -40 L36 6 L4 38 Z', 'M-24 -20 L10 -26'), (264, 8, 90, 70, 'M-34 20 L-20 -38 L38 -28 L34 30 Z', 'M-8 -26 L24 -18'), (180, -10, 10, 110, 'M-28 26 L-20 -30 L22 -32 L28 18 L0 34 Z', 'M-10 -18 L12 -20'), (74, 130, -110, 20, 'M-32 30 L-36 -30 L18 -36 L30 22 Z', 'M-22 -18 L8 -24'), (288, 130, 110, 24, 'M-28 32 L-30 -24 L30 -34 L34 26 Z', 'M-16 -16 L16 -22'), (150, 120, -50, 70, 'M-24 20 L-10 -28 L26 -8 L16 26 Z', 'M-6 -14 L10 -4'), (222, 110, 56, 80, 'M-22 22 L-16 -24 L24 -18 L22 20 Z', 'M-6 -12 L12 -10'))]
        frio = Pieza(C(180, 90, 170, 150, 'url(#frio)'), eje=(180, 90), quieta=0, ve=tramo((rompe-.01, 0), (rompe, 1), (rompe+.1, 0)))
        quita = tramo((.7, 0), (.73, 1), (.88, 1), (.9, 0)); mano_ = Pieza(alto_l('abierta', 1, 220), eje=(0, 0), quieta=0, corta=True, ve=entre((.69, .95)), x=lambda f: 292+15*onda(f, 15)*quita(f), y=tramo((.69, 400), (.74, 176), (.88, 176), (.95, 400)), giro=lambda f: -34+10*onda(f, 15)*quita(f))
        yo = self.lp(ratos((0, 'cerrado'), (.7, 'rendija'), (.95, 'calma')), ratos((0, 'raya'), (.72, 'sonrie')), mira=tramo((.7, 0), (.74, 6), (.88, 6), (.94, 0)), der=dict(y=tramo((.66, 0), (.69, 60), (.93, 60), (.985, 0))), alas=lambda f: -9*pico(f, .68, .05), giro=lambda f: 6*onda(f, 20)*tramo((.62, 0), (.63, 1), (.68, 1), (.7, 0))(f))
        return [grupo(*el, **dentro_(0, sube+.03), sx=tramo((.1, 1), (.26, .88)), sy=tramo((.1, 1), (.26, .95))), *chorros, grupo(*yo, **dentro_(rompe, 2)), hielos, frio, *trozos, mano_, *(copo(x, a, .14, 6, 70, 150, dx) for x, a, dx in ((300, .75, 10), (322, .79, 8), (284, .82, -10), (330, .84, 10)))]

    # ---- lo suyo de teclear y hablar
    def patas(self):                    # cada tecla firma o sella; con ritmo, tiene el contrato delante
        ritmo = self.lucifer(ojos='rendija', bocas='colmillo', manos=False)+G('translate(180 232) scale(1.25 .8)', contrato(-50))
        pata = lambda l: alza(brazo_l, ((74, 206), (54, 198), 0, 'apoyada'), ((62, 168), (52, 122), -4, 'pluma' if l > 0 else 'sello'), self.apoyada)
        i, d = pata(-1), pata(1); return capas_patas(lambda *c: self.svg(*c, bajo=BAJO), self.lucifer(manos=False), ritmo, lambda l, u: (i if l < 0 else d)(l, u))
    def teclear(self):                  # de respaldo
        alto = lambda l: brazo_l(l, (62, 168), (52, 122), -4, 'pluma' if l > 0 else 'sello'); return [self.svg(self.lucifer(manos=False, giro=l*3), self.apoyada(l), alto(-l), bajo=BAJO) for l in (-1, 1)]
    def hablando(self):                 # susurra, y la grieta se abre con cada palabra; en la que importa, su sombra dice la verdad a gritos
        q = lambda b, n=1, **p: self.lucifer(bocas=b, grietas={n: lambda f: 1}, manos=False, **p)
        grito = lambda s: silueta(lado_base(s, 'abierta'), LUMBRE, 5)+silueta(lado_base(s, 'abierta'), '#0D0711')+G('translate(0 -14)', (lambda d: espejo(d) if s > 0 else d)(P('M56 110 L78 98 L74 112 Z', BRASA)+P('M48 139 L82 145 L55 168 L60 156 L54 151 Z', BRASA)))
        sombra = G('rotate(-7 128 178) translate(-10 -16)', grito(-1))+G('rotate(7 232 178) translate(10 -16)', grito(1)); l = self.lp('cerrado', grietas={2: lambda f: 1}, manos=False)      # las alas, detrás de las otras dos
        return self.dichos(q('sonrie'), q('o', 2, giro=-2), q('abierta', 2, giro=2), q('raya', giro=-1), q('abierta', 2, giro=-3), q('o', giro=3), foto(l[:2], 0)+sombra+foto(l[2:], 0))

    # ---- el de Dante

    def aletea(self):                   # el aleteo que lo congela; se le olvida la rabia, mira al halo, la lágrima se le quema en la grieta… y ruge
        bate = lambda f: 13*(pico(f, .07, .05)+pico(f, .19, .05))-4*(pico(f, .13, .03)+pico(f, .25, .04))+8*pico(f, .7, .07); ruge = entre((.66, .8)); cae = lambda f: max(0, min(1, (f-.47)/.06))
        gota = Pieza(C(0, 0, 6, 8, LLANTO, HIELO4, 3), eje=(0, 0), quieta=0, corta=True, ve=entre((.44, .53)), x=lambda f: 216+8*cae(f), y=lambda f: 112+12*cae(f), sx=tramo((.44, .3), (.47, 1)), sy=tramo((.44, .3), (.47, 1)))
        vapor = [Pieza(C(0, 0, 9, 8, '#E8F4FA'), eje=(0, 0), quieta=0, x=lambda f, d=d: 226+d*suave((f-.53)/.1), y=lambda f, a=a: 118-52*suave((f-a)/.11), sx=lambda f, a=a: .4+suave((f-a)/.11), sy=lambda f, a=a: .4+suave((f-a)/.11), ve=tramo((a, 0), (a+.02, .9), (a+.11, 0))) for a, d in ((.53, 12), (.55, -6), (.57, 20))]
        l = self.dp(ratos((0, 'calma'), (.36, 'cerrado'), (.385, 'triste'), (.6, 'cerrado'), (.625, 'grande'), (.8, 'calma'), (.9, 'cerrado'), (.925, 'calma')), ratos((0, 'muerde'), (.37, 'cerrada'), (.66, 'abierta'), (.8, 'muerde')), pena=tramo((.34, 0), (.42, 24), (.6, 24), (.64, -4), (.8, -4), (.86, 0)),
            izq=(ratos((0, 'calma'), (.05, 'grande'), (.14, 'calma'), (.44, 'rendija'), (.64, 'grande'), (.8, 'calma')), ratos((0, 'gime'), (.06, 'abierta'), (.14, 'gime'), (.4, 'cerrada'), (.68, 'abierta'), (.8, 'gime')), dict(giro=lambda f: -7*pico(f, .09, .06)-6*pico(f, .73, .08))),
            der=(ratos((0, 'calma'), (.17, 'grande'), (.27, 'calma'), (.46, 'rendija'), (.64, 'grande'), (.8, 'calma')), ratos((0, 'gime'), (.18, 'abierta'), (.27, 'gime'), (.42, 'cerrada'), (.7, 'abierta'), (.8, 'gime')), dict(giro=lambda f: 7*pico(f, .21, .06)+6*pico(f, .74, .08))),
            alas=bate, alitas=lambda f: .7*bate(f-.02) if f > .02 else 0, encima=[gota], y=lambda f: tramo((.34, 0), (.42, 5), (.6, 5), (.66, -6), (.79, -6), (.86, 0))(f), giro=lambda f: 2.2*onda(f, 44)*ruge(f)-3*tramo((.38, 0), (.44, 1), (.58, 1), (.62, 0))(f))
        return [*l, *vapor, *(copo(*q) for q in ((40, .06), (322, .09), (96, .12), (268, .18), (18, .2), (342, .23), (70, .26), (300, .7), (52, .71)))]
    def aro_entero(self):               # le rugen a la mano; lo acarician, y mientras dura el halo vuelve a ser uno. Al irse se rompe, y él se queda alzando la garra
        junta, rompe = .4, .7; frota = tramo((.14, 0), (.2, 1), (.64, 1), (.7, 0)); entero = entre((junta, rompe)); k = lambda f: tramo((junta-.07, 0), (junta, 1), (rompe, 1), (rompe+.015, -1.6), (rompe+.06, .3), (rompe+.1, 0))(f)
        aro = [Pieza(C(180, 4, 92, 88, 'url(#gloria)'), eje=(180, 4), quieta=0, ve=tramo((junta-.02, 0), (junta+.05, 1), (rompe-.02, 1), (rompe, 0)), sx=lambda f: 1+.06*onda(f, 9), sy=lambda f: 1+.06*onda(f, 9)), Pieza(AROS('#FFD970', '#FFF6D0'), eje=(180, 4), quieta=0, corta=True, ve=entero, sx=lambda f: 1+.1*pico(f, junta+.01, .04), sy=lambda f: 1+.1*pico(f, junta+.01, .04))]
        m = Pieza(mano(0, 0, borde=TINTA), eje=(0, 0), quieta=0, x=lambda f: 180+13*onda(f, 9)*frota(f), y=tramo((0, -260), (.12, 16), (.66, 16), (.76, -260), (1, -260)))
        trozos = [Pieza(P('M-7 4 L0 -9 L8 3 Z', ORO3, TINTA, 3.5), eje=(0, 0), quieta=0, corta=True, ve=entre((rompe, rompe+.12)), x=lambda f, d=d: 180+d*(f-rompe)/.12, y=lambda f, v=v: -44-v*(f-rompe)/.12+190*max(0, (f-rompe)/.12)**2, giro=lambda f, d=d: d*5*(f-rompe)/.12) for d, v in ((-70, 30), (-26, 60), (30, 50), (74, 24))]
        alza = Pieza(garra_alta(308, 74, 150), eje=(308, 260), quieta=0, corta=True, ve=entre((.745, .95)), y=tramo((.745, 150), (.81, 0), (.9, 0), (.95, 150)), giro=lambda f: -7+2*onda(f, 12))
        fiera = lambda d: ratos((0, 'calma'), (.06, 'grande'), (.2+d, 'rendija'), (.26+d, 'cerrado'), (rompe, 'grande'), (.8, 'rendija'), (.94, 'calma')); ladra = lambda d: ratos((0, 'gime'), (.07, 'abierta'), (.2+d, 'gime'), (.26+d, 'cerrada'), (.94, 'gime'))
        l = self.dp(ratos((0, 'calma'), (.05, 'grande'), (.2, 'triste'), (.25, 'cerrado'), (rompe, 'grande'), (.74, 'triste'), (.92, 'cerrado'), (.945, 'calma')), ratos((0, 'muerde'), (.07, 'abierta'), (.17, 'muerde'), (.22, 'cerrada'), (.95, 'muerde')), pena=tramo((.15, 0), (.24, 24), (.9, 24), (.96, 0)),
            izq=(fiera(.03), ladra(.03), dict(giro=lambda f: 9*pico(f, .13, .07)+3*frota(f))), der=(fiera(.08), ladra(.08), dict(giro=lambda f: -9*pico(f, .15, .07)-3*frota(f))), halo=k, aro=aro, alas=lambda f: 9*tramo((.26, 0), (.36, 1), (rompe, 1), (.76, 0))(f), garras=({}, dict(y=tramo((.71, 0), (.745, 60), (.94, 60), (.985, 0)))),
            y=tramo((.1, 0), (.14, 8), (.66, 8), (.76, -3), (.9, -3), (.96, 0)), giro=lambda f: 3*onda(f, 9, -.06)*frota(f)+tramo((.74, 0), (.8, 4), (.9, 4), (.96, 0))(f))
        return [*l, *trozos, alza, m]
    def cabezazos(self):                # heavy: un cabezazo por golpe, cada cara el suyo; en el cuarto, las tres, abre las alas y salta el hielo
        def da(*ks):                    # 1 en su golpe, y antes coge impulso
            def v(f): return sum((1-p/.55 if p < .55 else -.55*math.sin(math.pi*(p-3.4)/.6) if p > 3.4 else 0) for p in ((f*4-k) % 4 for k in ks))
            return v
        grita = lambda g: {'abierta': lambda f: int(g(f) > .12), 'cerrada': lambda f: int(g(f) <= .12)}; iz, ce, de, todas = da(0, 3), da(1, 3), da(2, 3), da(3); abre = lambda g: {'grande': lambda f: int(g(f) > .12), 'calma': lambda f: int(g(f) <= .12)}
        suelta = lambda f: max(0, todas(f)); puno = lambda k: dict(y=lambda f: 9*min(0, da(k, 3)(f))*2.6)
        l = self.dp(abre(ce), grita(ce), izq=(abre(iz), grita(iz), dict(giro=lambda f: -15*iz(f), y=lambda f: 9*iz(f), x=lambda f: -3*iz(f))), der=(abre(de), grita(de), dict(giro=lambda f: 15*de(f), y=lambda f: 9*de(f), x=lambda f: 3*de(f))), alas=lambda f: 7+5*onda(f, 4, .25)-14*suelta(f), alitas=lambda f: 24-36*suelta(f), garras=(puno(0), puno(2)), y=lambda f: 9*ce(f), giro=lambda f: 6*ce(f)*(1 if (f*4) % 4 < 2.5 else 0))
        raja = Pieza(P('M180 198 L164 206 M180 198 L150 190 L128 200 M180 198 L204 188 L232 200 M180 198 L196 208', s=HIELO4, w=5), eje=(180, 198), quieta=0, corta=True, ve=lambda f: int(suelta(f) > .1))
        return [*l, raja, *(esquirla(x, .752, dx, h, r=r) for x, dx, h, r in ((60, -44, 80, 1.1), (128, -26, 120, .9), (232, 26, 124, .9), (300, 44, 84, 1.1), (180, 8, 60, .8)))]

    def otra_hablando(self):            # tres bocas que no se ponen de acuerdo; en el énfasis, las tres a la vez
        q = lambda c, i, d, **p: self.dante(bocas=c, izq=('calma', i), der=('calma', d), manos=False, **p); T = dict(pena=-4, alas=8, y=-6)
        return self.dichos(self.dante(manos=False), q('abierta', 'cerrada', 'cerrada', giro=-2), q('cerrada', 'abierta', 'gime', giro=2), q('o', 'cerrada', 'abierta', giro=-1), q('cerrada', 'gime', 'abierta', giro=-2), q('o', 'abierta', 'cerrada', giro=2), self.dante(ojos='grande', bocas='abierta', izq=('grande', 'abierta', dict(giro=-8)), der=('grande', 'abierta', dict(giro=8)), manos=False, **T))
    def otra_patas(self):               # con ritmo, el hielo se le agrieta
        grietas = P('M60 200 L84 190 L104 206 M60 200 L44 186 M300 200 L276 190 L256 206 M300 200 L318 186 M150 206 L172 196 L196 208 L214 192', s=HIELO4, w=6)
        return capas_patas(lambda *c: self.svg(*c, bajo=BAJO), self.dante(manos=False), self.dante(ojos='grande', bocas='abierta', izq=('grande', 'abierta'), der=('grande', 'abierta'), manos=False)+grietas, lambda l: garra(l), lambda l: puno(180, 60)), None
    def idle(self): return dict(enumerate([self.svg(self.reposo()), *self.fotos(self.retoque(), (.2, .3, .42, .56, .65, .8, .96))], 1))
    def saludar(self): return self.fotos(self.estrellado(), (.08, .15, .19, .28, .36, .48, .58, .68, .82, 1))
    def pensar(self): return self.fotos(self.ajedrez(), (.03, .15, .28, .36, .46, .6, .72, .84))
    def caricia(self): return self.fotos(self.firma(), (.08, .16, .28, .4, .52, .6, .7, .78))
    def caminar(self): return self.fotos(self.escalera(), [i/8 for i in range(8)])
    def cambio(self): return self.fotos(self.se_rompe(), [i/12 for i in range(13)])
    def volver(self): return self.fotos(self.se_hiela(), [i/12 for i in range(13)])
    def transformar(self):              # la melena se le enrosca y queda la serpiente, abrazada a su manzana
        return [self.svg(aplasta(1.06, .88, self.lucifer(ojos='cerrado'))), self.svg(serpiente()), self.svg(aplasta(1.08, .86, foto(self.escalera(), 0)))]
    def despedir(self):                 # se abre una luz arriba, alarga la mano y se le cierra. Queda la última pluma blanca
        haz_ = lambda w, op, c='#FFF1B8': f'<g fill-opacity="{op}">'+P(f'M{262-w*.45:.0f} -60 H{262+w*.45:.0f} L{262+w} 300 H{262-w} Z', c)+'</g>'; haz = lambda w: haz_(w*1.5, .35)+haz_(w, .8)+haz_(w*.5, .9, '#FFFDF0'); alarga = lambda y, g=6: G(f'translate(252 {y}) rotate({g})', alto_l('abierta', 1, 320))
        mira_ = lambda **p: self.lucifer(ojos='triste', giro=5, manos=False, **p)+self.apoyada(-1); plumon = lambda x, y, g, k=1: G(f'translate({x} {y}) rotate({g}) scale({k})', pluma()); noche = lambda d: silueta(d, '#0D0711', 0)
        oscuro = self.lucifer(ojos='cerrado', manos=False, giro=-4, y=8); rescoldo = G('translate(0 8) rotate(-4 180 196)', P(GRIETA, s=BRASA, w=6))
        suelta = C(180, 150, 84, 74, 'url(#gloria2)')
        return [self.svg(haz(20), mira_(bocas='raya', pena=8)), self.svg(haz(70), mira_(bocas='o', pena=16, halo=.8), haz_(70, .16), alarga(112)), self.svg(haz(26), mira_(bocas='o', pena=20, halo=.8), alarga(64, 2)), self.svg(mira_(bocas='triste', pena=20), alarga(84, 10)),
            self.svg(silueta(oscuro, '#6B4A3A', 5), noche(oscuro), rescoldo, plumon(64, 120, 24)), self.svg(suelta, plumon(176, 166, -28, 1.25)), self.svg(suelta, P('M150 206 H212', s=TINTA, w=7), plumon(180, 205, 8, 1.6))]
    def palma(self, lado, alza, giro): return zarpa(180, 274-alza)      # solo la pide ``zarpazo.py``
    def otra(self): return self.fotos(self.aletea(), (0, .08, .21, .46, .56, .72, .92))
    def otra_caricia(self): return self.fotos(self.aro_entero(), (.08, .22, .36, .5, .6, .71, .76, .86))
    def bailar(self): return self.fotos(self.cabezazos(), [i/8 for i in range(8)])
if __name__ == '__main__': Satanas.principal()
