"""Dibuja a Santa y a Krampus: python3 libreto/santa_y_krampus.py shell/assets/cat/keyboard/santa_y_krampus [estado…]

Sin original en SVG: se dibuja todo. Idea: los dos viven en el mismo cuerpo y solo cabe uno. Santa es redondo, cálido y
demasiado bueno; Krampus es de grabado antiguo: pelo de cabra a mechones, rayado, y brasas por ojos. Krampus sale
partiendo a Santa por la mitad (``cambio``) y Santa vuelve metiéndolo en su saco, donde estalla (``volver``). Quien
llega se queda (``suyos``: lo que hace Krampus). Mientras está Santa, el otro se le escapa: un ojo de cabra, el saco que patalea.
"""
import math, re
import xml.etree.ElementTree as ET
from gatolib import BAJO, C, G, Gato, P, Pieza, aplasta, capas, capas_patas, corazon, entre, espejo, foto, grupo, mano, onda, silueta, suave, tramo

# ---- Santa
K, ROJO, ROJO2, ROJO3 = '#3B1420', '#D8303A', '#A81D2E', '#F0635C'
NIEVE, NIEVE2, PIEL, PIEL2, MEJILLA, NARIZ = '#FFF8EE', '#D9D3DA', '#F9CFAE', '#E0A07F', '#F2787A', '#E8545A'
GUANTE, GUANTE2, GUANTE3, SACO, SACO2, SACO3, CUERDA = '#2F8A57', '#1F6140', '#5DB67F', '#A8743F', '#7C5029', '#C99558', '#F0D9A0'
# ---- Krampus: tinta y papel viejo
TINTA, PELO, PELO2, RAYA, FILO = '#120C0E', '#2B2023', '#3D2E2F', '#8C7359', '#C0A078'
CARA, CARA2, HUESO, HUESO2, HUESO3 = '#7A6156', '#4A3835', '#A58C68', '#6A543C', '#D8C49A'
BRASA, BRASA2, FUEGO, LENGUA, LENGUA2, DIENTE, CREMA_, ORO_ = '#FF8A1E', '#FFD95A', '#E8431A', '#C2203A', '#F0586A', '#EFE3C2', '#F6E7BE', '#FFD95A'
MASCARA = lambda n, x: f'<mask id="{n}" maskUnits="userSpaceOnUse" x="-60" y="-120" width="480" height="440"><path d="M{x} -120 {TAJO} V320 H{x} Z" fill="#fff"/></mask>'
# shortcut: las mitades de Santa son máscaras, que QtSvg entiende desde la 6.7; con otra más vieja no se vería el corte
TAJO = 'H186 L172 20 L192 46 L170 74 L190 100 L172 128 L190 156 L172 184 L184 208'
DEFS = f'<defs><radialGradient id="brasa"><stop offset="0" stop-color="{BRASA}" stop-opacity=".75"/><stop offset="1" stop-color="{FUEGO}" stop-opacity="0"/></radialGradient></defs>'

def nube(l, c, borde, w=7):
    """Algo mullido: bolas fundidas en una sola mancha."""
    b = lambda x, y, r: f'M{x-r:.1f} {y:.1f} a{r:.1f} {r:.1f} 0 1 0 {2*r:.1f} 0 a{r:.1f} {r:.1f} 0 1 0 {-2*r:.1f} 0 Z'; return capas([b(*q) for q in l], [(borde, 2*w)] if borde else [], c)
BARBA = 'M108 112 C92 122 90 142 100 152 C92 166 104 182 118 182 C122 198 142 206 154 200 C164 212 196 212 206 200 C218 206 238 198 242 182 C256 182 268 166 260 152 C270 142 268 122 252 112 C244 136 116 136 108 112 Z'
def saco(x, y, s=1, sy=1, giro=0, ojos=0, atado=True):
    """El saco, apoyado en (x, y). ``ojos``: lo que hay dentro mirando por la boca."""
    c = P('M-46 -4 C-66 -30 -62 -78 -22 -96 H22 C62 -78 66 -30 46 -4 C26 4 -26 4 -46 -4 Z', SACO, K, 7)+P('M30 -12 C46 -34 44 -64 24 -84', s=SACO2, w=9)+P('M-40 -30 C-42 -50 -34 -68 -22 -78', s=SACO3, w=7)
    c += P('M-14 -52 L18 -46 L14 -20 L-18 -26 Z', SACO3, SACO2, 4, ' stroke-dasharray="6 5"')
    c += P('M-20 -96 C-34 -108 -28 -124 -16 -118 C-8 -128 8 -128 16 -118 C28 -124 34 -108 20 -96 Z', SACO, K, 6)+P('M-22 -96 H22', s=K, w=13)+P('M-22 -96 H22', s=CUERDA, w=6)
    if ojos: c += C(0, -110, 20, 11, TINTA)+C(-8, -110, 4.5, 5, BRASA2)+C(8, -110, 4.5, 5, BRASA2)
    return G(f'translate({x:g} {y:g}) rotate({giro:g}) scale({s:g} {s*sy:g})', c)
def abrigo():
    return (P('M66 290 V216 C64 178 88 158 126 152 H234 C272 158 296 178 294 216 V290 Z', ROJO, K, 7)+P('M262 166 C280 178 286 196 286 212 V288 H262 Z', ROJO2)+P('M84 188 C88 176 96 168 108 164', s=ROJO3, w=7))
def gorro(pompon=True, giro=0):
    d = 'M110 62 C116 20 158 2 196 8 C236 14 254 34 250 62 Z'
    punta = 'M150 14 C112 6 80 24 68 58 L88 66 C96 48 116 42 134 46 Z'
    return G('translate(0 0) scale(1 .92)', P(d, ROJO, K, 7)+G('', P(punta, ROJO, K, 7), P('M136 18 C116 18 98 28 88 44', s=ROJO3, w=6), nube([(74, 72, 17)], NIEVE, K, 3.5)+C(70, 67, 7, 6, '#FFFFFF') if pompon else '')+P('M116 58 C122 26 156 12 190 14 L176 58 Z', ROJO)+P('M214 22 C234 30 242 42 242 56', s=ROJO2, w=9)
        +P('M104 62 C98 50 108 42 118 46 C124 38 140 38 146 44 C154 36 172 36 180 42 C190 36 206 36 214 44 C222 38 238 38 242 46 C254 42 262 52 256 62 C262 74 252 82 242 78 C234 84 222 84 214 79 C204 85 190 84 180 80 C170 84 156 85 146 79 C138 84 124 84 118 78 C106 82 98 72 104 62 Z', NIEVE, K, 7)+P('M118 70 C126 75 138 75 146 71 M182 73 C192 76 204 76 214 72', s=NIEVE2, w=5))
def pupila_cabra(x, y, r=13):
    """El ojo del otro: ámbar, con la pupila tumbada."""
    return C(x, y, r, r*.95, BRASA2, TINTA, 5)+P(f'M{x-r*.55:.1f} {y} H{x+r*.55:.1f}', s=TINTA, w=6)
def ojo_s(s, t, mira=(0, 0)):
    x, y = 180+s*28, 101; a, b = x+mira[0], y+mira[1]
    if t == 'calma': return C(a, b, 9, 11, K)+C(a-3, b-4, 3.6, 4, '#FFFFFF')+C(a+3, b+4, 1.8, 1.8, '#FFFFFF')
    if t == 'grande': return C(x, y, 14, 15, '#FFFFFF', K, 5)+C(a, b, 7, 8, K)+C(a-2.5, b-3, 2.8, 2.8, '#FFFFFF')
    if t == 'vacio': return C(x, y, 14, 15, '#FFFFFF', K, 5)+C(a, b, 2.8, 2.8, K)
    if t == 'cabra': return pupila_cabra(x, y)
    if t == 'feliz': return P(f'M{x-13} {y+5} C{x-7} {y-11} {x+7} {y-11} {x+13} {y+5}', s=K, w=7)
    if t == 'cerrado': return P(f'M{x-13} {y-3} C{x-7} {y+8} {x+7} {y+8} {x+13} {y-3}', s=K, w=7)
BIGOTE = P('M180 126 C164 116 138 120 118 138 C126 152 160 154 180 140 C200 154 234 152 242 138 C222 120 196 116 180 126 Z', NIEVE, K, 6)+P('M134 139 C148 144 160 142 170 136 M226 139 C212 144 200 142 190 136', s=NIEVE2, w=4)
BOCAS_S = {'u': P('M168 153 C174 161 186 161 192 153', s=K, w=6), 'abierta': P('M162 150 C172 155 188 155 198 150 C198 174 162 174 162 150 Z', '#7A1C2A', K, 5.5)+C(180, 166, 9, 5, '#F0788A'), 'o': C(180, 158, 8.5, 9.5, '#7A1C2A', K, 5.5), 'raya': P('M168 156 H192', s=K, w=6),
    'jo': P('M156 149 C170 156 190 156 204 149 C206 184 154 184 156 149 Z', '#7A1C2A', K, 5.5)+C(180, 172, 12, 6, '#F0788A'), 'colmillos': P('M154 149 C170 157 190 157 206 149 C206 182 154 182 154 149 Z', TINTA, K, 5.5)+P('M160 153 L165 166 L170 155 L176 168 L181 156 L187 168 L192 155 L197 166 L201 152 Z', DIENTE)}
def ceja_s(s, alza=0, malo=0): x = 180+s*30; return G(f'rotate({s*malo} {x} 82)', P(f'M{x-14} {87-alza} C{x-8} {77-alza} {x+8} {77-alza} {x+14} {87-alza}', s=K, w=13)+P(f'M{x-14} {87-alza} C{x-8} {77-alza} {x+8} {77-alza} {x+14} {87-alza}', s=NIEVE, w=7))
def cabeza_s(ojo='calma', boca='u', mira=(0, 0), ceja=0, malo=0, bigote=0, barba=0):
    """``ojo``: uno, o (izquierdo, derecho)."""
    l, r = ojo if isinstance(ojo, tuple) else (ojo, ojo)
    return (C(108, 104, 11, 14, PIEL, K, 6)+C(252, 104, 11, 14, PIEL, K, 6)+P('M110 78 C104 122 128 146 180 146 C232 146 256 122 250 78 Z', PIEL, K, 6)
        +G(f'translate(0 {barba})' if barba else '', P(BARBA, NIEVE, K, 7)+P('M116 160 C122 170 132 174 140 172 M150 186 C158 194 170 194 178 188 M198 188 C206 192 216 190 222 182 M232 166 C240 166 246 160 248 152', s=NIEVE2, w=6))
        +G('', C(134, 121, 15, 10, MEJILLA), C(226, 121, 15, 10, MEJILLA), ojo_s(-1, l, mira), ojo_s(1, r, mira), ceja_s(-1, ceja, malo), ceja_s(1, ceja, malo))
        +G('', BOCAS_S[boca])+G(f'translate(0 {bigote})' if bigote else '', BIGOTE)+C(180, 119, 14, 12, NARIZ, K, 5)+C(175, 115, 4.5, 3.5, '#FFC2BC'))

# ---- Krampus
def mechones(l, c=PELO, borde=TINTA, w=5, raya=RAYA):
    """Pelo de cabra: [(x, y, largo, ancho, hacia dónde cae)…], cada mechón con su rayado de buril."""
    f = lambda x, y, h, a, d: f'M{x-a:.0f} {y:.0f} C{x-a*1.1:.0f} {y+h*.5:.0f} {x+d-a*.5:.0f} {y+h*.78:.0f} {x+d:.0f} {y+h:.0f} C{x+d*.7+a*.5:.0f} {y+h*.72:.0f} {x+a*1.1:.0f} {y+h*.46:.0f} {x+a:.0f} {y:.0f}'
    r = lambda x, y, h, a, d, k: f'M{x+k*a:.0f} {y+h*.08:.0f} C{x+k*a:.0f} {y+h*.4:.0f} {x+d*.6+k*a*.6:.0f} {y+h*.6:.0f} {x+d*.85:.0f} {y+h*.84:.0f}'
    return P(' '.join(f(*q) for q in l), c, borde, w)+(P(' '.join(r(*q, k) for q in l for k in (-.4, .3)), s=raya, w=2.6) if raya else '')
def cuerno(s, largo=150, x=150, y=66):
    """Hacia atrás y hacia fuera, con sus anillos; se afina hasta la punta."""
    n = 14; p = [(x, y)]; g = []
    for i in range(n+1): t = i/n; a = math.radians(-112-46*math.sin(t*2.4)+92*t**1.7); g.append(a); u, v = p[-1]; p.append((u+largo/n*math.cos(a), v+largo/n*math.sin(a)))
    m = lambda i: 17*(1-i/n)**.7+1.5; lado = lambda q: [(p[i][0]-q*m(i)*math.sin(g[i]), p[i][1]+q*m(i)*math.cos(g[i])) for i in range(n+1)]
    a, b = lado(1), lado(-1); d = 'M'+' L'.join(f'{u:.1f} {v:.1f}' for u, v in a+b[::-1])+' Z'
    aro = ' '.join(f'M{a[i][0]:.1f} {a[i][1]:.1f} Q{p[i][0]+7*math.cos(g[i]):.1f} {p[i][1]+7*math.sin(g[i]):.1f} {b[i][0]:.1f} {b[i][1]:.1f}' for i in range(1, n-1))
    luz = 'M'+' L'.join(f'{p[i][0]+m(i)*.45*math.sin(g[i]):.1f} {p[i][1]-m(i)*.45*math.cos(g[i]):.1f}' for i in range(1, n-2))
    r = capas(d, [(FILO, 13), (TINTA, 7)], HUESO)+P(luz, s=HUESO3, w=4)+P(aro, s=HUESO2, w=4.5); return espejo(r) if s > 0 else r
def filas(alza=0):
    """El cuerpo encorvado: tres capas de pelo largo, de abajo arriba."""
    fila = lambda y, x0, x1, n, h, a, abre: [(x0+(x1-x0)*i/(n-1), y+10*abs(2*i/(n-1)-1)**2, h, a, abre*(2*i/(n-1)-1)) for i in range(n)]
    return [fila(182, 52, 308, 11, 46, 15, 16), fila(158, 66, 294, 9, 52, 17, 18), fila(136, 92, 268, 7, 54, 18, 20)]
SILUETA_K = 'M34 290 V216 C30 186 44 158 72 146 C92 128 128 116 180 116 C232 116 268 128 288 146 C316 158 330 186 326 216 V290 Z'
def lomo(): return P(SILUETA_K, s=FILO, w=13)+P(SILUETA_K, PELO, TINTA, 7)+''.join(mechones(f, c) for f, c in zip(filas(), (PELO, PELO2, PELO)))
def ojo_k(s, t, mira=(0, 0)):
    x, y = 180+s*25, 106; a = f'M{x-s*17} {y+7} C{x-s*8} {y-11} {x+s*8} {y-16} {x+s*20} {y-13} C{x+s*18} {y+6} {x+s*2} {y+13} {x-s*17} {y+7} Z'
    if t == 'cerrado': return P(f'M{x-s*16} {y+4} C{x-s*4} {y+8} {x+s*10} {y+2} {x+s*19} {y-7}', s=TINTA, w=7)+P(f'M{x-s*14} {y+3} C{x-s*4} {y+6} {x+s*8} {y+1} {x+s*16} {y-6}', s=FUEGO, w=2.5)
    b = {'calma': 1, 'grande': 1.25, 'rendija': .5}[t]; p = P(f'M{x+mira[0]-7} {y-2+mira[1]} H{x+mira[0]+7}', s=TINTA, w=6)
    return C(x, y-1, 31, 27, 'url(#brasa)')+G(f'translate({x} {y}) scale({b if t == "grande" else 1} {b}) translate({-x} {-y})', P(a, BRASA2, TINTA, 6)+P(f'M{x-s*13} {y+5} C{x-s*2} {y+9} {x+s*12} {y+5} {x+s*17} {y-7}', s=BRASA, w=5)+p)
def lengua(d='M184 171 C184 186 212 176 216 194 C220 208 240 204 244 188'):
    return P(d, s=TINTA, w=25)+P(d, s=LENGUA, w=17)+P(d, s=LENGUA2, w=4, x=' stroke-dasharray="1 9"')
# (el hueco y los dientes de abajo, los de arriba): la lengua pasa entre los dos
dientes = lambda d: P(d, s=TINTA, w=5)+P(d, DIENTE)
BOCAS_K = {'mueca': (P('M138 142 C150 154 166 157 180 157 C194 157 210 154 222 142 C218 164 202 171 180 171 C158 171 142 164 138 142 Z', TINTA, TINTA, 5), dientes('M143 149 L149 160 L155 153 L161 165 L168 156 L174 167 L180 157 L186 167 L192 156 L199 165 L205 153 L211 160 L217 149 C208 156 194 159 180 159 C166 159 152 156 143 149 Z')),
    'abierta': (P('M136 140 C150 151 210 151 224 140 C226 180 206 196 180 196 C154 196 134 180 136 140 Z', TINTA, TINTA, 5)+dientes('M150 184 L157 174 L163 189 L171 178 L178 192 L187 178 L195 189 L203 175 L210 184 C200 194 160 194 150 184 Z'), dientes('M142 147 L148 162 L155 150 L162 164 L170 152 L180 166 L190 152 L198 164 L205 150 L212 162 L218 147 C204 153 156 153 142 147 Z')),
    'cerrada': (P('M142 148 C158 160 202 160 218 148', s=TINTA, w=7), dientes('M152 154 L156 164 L161 157 M199 157 L204 164 L208 154'))}
BOCAS_K['o'] = (P('M156 146 C166 152 194 152 204 146 C208 172 196 180 180 180 C164 180 152 172 156 146 Z', TINTA, TINTA, 5), dientes('M160 151 L166 162 L172 153 L180 164 L188 153 L194 162 L200 151 Z'))
OREJA = capas('M130 92 C112 80 82 84 66 104 C84 118 112 118 130 108 Z', [(FILO, 12), (TINTA, 7)], PELO)+P('M120 97 C106 92 92 96 82 103 C94 108 108 108 120 104 Z', CARA2)
CRANEO = 'M132 80 C122 104 130 130 146 146 C154 168 166 184 180 184 C194 184 206 168 214 146 C230 130 238 104 228 80 C212 58 148 58 132 80 Z'
def cabeza_k(ojo='calma', boca='mueca', mira=(0, 0), lame=None, cuernos=True):
    l, r = ojo if isinstance(ojo, tuple) else (ojo, ojo)
    barba = mechones([(156, 166, 34, 9, -4), (204, 166, 34, 9, 4), (168, 172, 42, 9, -2), (192, 172, 42, 9, 2), (180, 174, 50, 9, 0)], PELO)
    flequillo = mechones([(134, 62, 34, 11, -12), (226, 62, 34, 11, 12), (152, 56, 36, 12, -6), (208, 56, 36, 12, 6), (168, 54, 40, 11, -2), (192, 54, 40, 11, 2), (180, 52, 48, 11, 0)], PELO2)
    arrugas = P('M150 124 C146 132 146 138 150 142 M210 124 C214 132 214 138 210 142 M156 122 C153 128 153 132 155 136 M204 122 C207 128 207 132 205 136 M168 92 L174 100 M192 92 L186 100', s=CARA2, w=3.5)
    hocico = P('M166 128 C170 118 190 118 194 128 C192 138 186 142 180 142 C174 142 168 138 166 128 Z', CARA2, TINTA, 5)+C(173, 130, 3, 4, TINTA)+C(187, 130, 3, 4, TINTA)
    return ((cuerno(-1)+cuerno(1) if cuernos else '')+OREJA+espejo(OREJA)+barba+capas(CRANEO, [(FILO, 11), (TINTA, 7)], CARA)+P('M136 88 C130 106 136 126 148 138 L154 118 Z M224 88 C230 106 224 126 212 138 L206 118 Z', CARA2)+arrugas
        +G('', ojo_k(-1, l, mira), ojo_k(1, r, mira))+P('M134 88 C148 86 164 94 174 104 M226 88 C212 86 196 94 186 104', s=TINTA, w=9)+P('M124 84 C122 52 150 42 180 42 C210 42 238 52 236 84 Z', PELO2, TINTA, 6)+hocico+G('', BOCAS_K[boca][0])+(lengua() if lame is None else lengua(lame) if lame else '')+G('', BOCAS_K[boca][1])+flequillo)

# ---- manos: Santa, manoplas; Krampus, garras
def manopla(x, y, s, alto=60):
    """En alto, enseñando la palma; ``y``: la punta. Con su manga hasta ``alto`` más abajo."""
    return G('', P(f'M{x-23} {y+62} V{y+62+alto} H{x+23} V{y+62} Z', ROJO, K, 7), P(f'M{x-s*20} {y+42} C{x-s*44} {y+36} {x-s*42} {y+10} {x-s*28} {y+16} C{x-s*22} {y+18} {x-s*20} {y+24} {x-s*18} {y+30} Z', GUANTE, K, 6), P(f'M{x-23} {y+58} C{x-28} {y+20} {x-20} {y} {x} {y} C{x+20} {y} {x+28} {y+20} {x+23} {y+58} Z', GUANTE, K, 7), P(f'M{x-s*21} {y+42} C{x-s*32} {y+38} {x-s*34} {y+22} {x-s*29} {y+20}', s=GUANTE, w=6),
        C(x, y+32, 11, 12, GUANTE3), nube([(x-19, y+62, 11), (x, y+63, 12), (x+19, y+62, 11)], NIEVE, K, 3.5))
def garra(x, y, alto=60):
    """La garra abierta: cuatro dedos largos de hueso con uña, y el brazo de pelo."""
    dedos = [(x+a, y+b, x+c, y+d) for a, b, c, d in ((-13, 50, -36, 20), (-6, 44, -14, 6), (6, 44, 12, 4), (14, 48, 34, 16))]
    d = [f'M{a} {b} L{c} {e}' for a, b, c, e in dedos]; una = ''.join(P(f'M{c-6:.0f} {e+6:.0f} L{c+(c-a)*.35:.0f} {e-20:.0f} L{c+6:.0f} {e+6:.0f} Z', TINTA, FILO, 3) for a, b, c, e in dedos)
    pelo = mechones([(x-20, y+66, 34, 9, -8), (x+20, y+66, 34, 9, 8), (x-7, y+68, 38, 9, -3), (x+7, y+68, 38, 9, 3)], PELO2, w=4)
    return G('', P(f'M{x-24} {y+70} V{y+70+alto} H{x+24} V{y+70} Z', PELO, FILO, 12)+P(f'M{x-24} {y+70} V{y+70+alto} H{x+24} V{y+70} Z', PELO, TINTA, 6), capas(d, [(FILO, 23), (TINTA, 18)]), una, P(f'M{x-15} {y+56} H{x+15}', s=TINTA, w=36), capas(d, [(CARA, 11)]), P(f'M{x-13} {y+56} H{x+13}', s=CARA, w=27), P(f'M{x-12} {y+48} C{x-4} {y+42} {x+6} {y+42} {x+13} {y+48} M{x-10} {y+60} C{x-2} {y+54} {x+6} {y+54} {x+11} {y+59}', s=CARA2, w=3.5), pelo)


# ---- piezas: las mismas cabezas, sueltas para moverlas
pico = lambda t, a, m=.05: max(0, 1-abs(t-a)/m)          # un golpe: 1 en ``a`` y 0 a ``m`` de ahí
brinco = lambda t: 4*t*(1-t) if 0 < t < 1 else 0
siempre = lambda f: 1
def caras_(tipos, dibuja, de_serie):
    """{tipo: cuándo se ve} -> piezas que se relevan de golpe; una sola se dice con su nombre."""
    if isinstance(tipos, str): tipos = {tipos: siempre}
    return [Pieza(dibuja(t), corta=True, quieta=int(t == de_serie), ve=v) for t, v in tipos.items()]
def cabeza_sp(ojos='calma', bocas='u', izq=None, ceja=0, mira=0, encima=(), **mov):
    """La cabeza de Santa. ``izq``: el ojo izquierdo, si va por su cuenta. ``ceja``: cuánto las sube; ``mira``: a qué lado."""
    cara = G('', C(108, 104, 11, 14, PIEL, K, 6), C(252, 104, 11, 14, PIEL, K, 6), P('M110 78 C104 122 128 146 180 146 C232 146 256 122 250 78 Z', PIEL, K, 6), P(BARBA, NIEVE, K, 7), P('M116 160 C122 170 132 174 140 172 M150 186 C158 194 170 194 178 188 M198 188 C206 192 216 190 222 182 M232 166 C240 166 246 160 248 152', s=NIEVE2, w=6), C(134, 121, 15, 10, MEJILLA), C(226, 121, 15, 10, MEJILLA))
    m = lambda f: 6*(mira(f) if callable(mira) else mira)
    return grupo(Pieza(cara), grupo(*caras_(izq or ojos, lambda t: ojo_s(-1, t), 'calma'), x=m), grupo(*caras_(ojos, lambda t: ojo_s(1, t), 'calma'), x=m), Pieza(ceja_s(-1)+ceja_s(1), y=lambda f: -(ceja(f) if callable(ceja) else ceja)),
        *caras_(bocas, BOCAS_S.get, 'u'), Pieza(BIGOTE+C(180, 119, 14, 12, NARIZ, K, 5)+C(175, 115, 4.5, 3.5, '#FFC2BC')), Pieza(gorro()), *encima, eje=(180, 190), **mov)
def cabeza_kp(ojos='calma', bocas='mueca', lame=siempre, lengua_=None, encima=(), mira=0, **mov):
    """La de Krampus. ``lame``: cuándo le cuelga la lengua; ``lengua_``: cómo se mueve."""
    todo = cabeza_k('calma', 'mueca'); ojo2 = ojo_k(-1, 'calma')+ojo_k(1, 'calma'); lame_ = lengua(); boca = G('', BOCAS_K['mueca'][0])+lame_+G('', BOCAS_K['mueca'][1])
    a, resto = todo.split(ojo2); b, flequillo = resto.split(boca)
    par = lambda t: ojo_k(-1, t)+ojo_k(1, t)
    return grupo(Pieza(a), grupo(*caras_(ojos, par, 'calma'), x=mira), Pieza(b), *caras_(bocas, lambda t: BOCAS_K[t][0], 'mueca'), Pieza(lame_, eje=(184, 171), corta=True, ve=lame, **(lengua_ or {})), *caras_(bocas, lambda t: BOCAS_K[t][1], 'mueca'), Pieza(flequillo), *encima, eje=(180, 190), **mov)
def humo(x, y, r, cuando, c='#6B6264', dx=0, sube=40, dura=.14):
    """Una bocanada: sale, crece y se deshace."""
    a = cuando; return Pieza(nube([(-r*.7, 0, r*.7), (0, -r*.4, r), (r*.8, 0, r*.65)], c, TINTA, 2.5), eje=(0, 0), quieta=0, x=lambda f: x+dx*suave((f-a)/dura), y=lambda f: y-sube*suave((f-a)/dura), sx=lambda f: .3+suave((f-a)/dura), sy=lambda f: .3+suave((f-a)/dura), ve=tramo((a, 0), (a+.015, 1), (a+dura*.5, .9), (a+dura, 0)))
RAYOS = lambda x, y, r0, r1, n, c, w=9: capas(' '.join(f'M{x+r0*math.sin(a):.0f} {y-r0*math.cos(a):.0f} L{x+r1*math.sin(a):.0f} {y-r1*math.cos(a):.0f}' for a in (math.tau*(i+.5)/n for i in range(n))), [(TINTA, w+8), (c, w)])
def carbon(x, y, s=1):
    return G(f'translate({x} {y}) scale({s})', P('M-44 0 L-54 -24 L-34 -52 L0 -62 L36 -50 L54 -22 L42 0 Z', TINTA, FILO, 12), P('M-44 0 L-54 -24 L-34 -52 L0 -62 L36 -50 L54 -22 L42 0 Z', '#2C2629', TINTA, 6), P('M-34 -50 L-14 -34 L2 -60 M-14 -34 L-22 -4 M-14 -34 L24 -26 L36 -48 M24 -26 L30 -2', s='#6A5C5E', w=4),
        P('M0 -62 L-8 0 M-50 -30 L50 -24', s=TINTA, w=16)+P('M0 -62 L-8 0 M-50 -30 L50 -24', s=ROJO, w=9), P('M0 -62 C-34 -100 -52 -66 0 -62 C52 -66 34 -100 0 -62 Z', ROJO, TINTA, 6), C(0, -63, 8, 7, ROJO3, TINTA, 4))
def varas(x, y, giro=0):
    """El manojo de abedul, cogido por abajo."""
    d = 'M-4 0 L-26 -78 M0 0 L-8 -92 M2 0 L10 -90 M5 0 L28 -76 M-16 -46 L-32 -56 M16 -46 L34 -54 M-5 -58 L-18 -72'
    return G(f'translate({x} {y}) rotate({giro})', capas(d, [(FILO, 14), (TINTA, 10)])+P(d, s=HUESO2, w=5)+P('M-9 -14 H11', s=TINTA, w=15)+P('M-8 -14 H10', s=ROJO, w=8))

class SantaYKrampus(Gato):
    defs, borde, color1, color2 = DEFS, K, ROJO, GUANTE
    suyos = ('bailar', 'despedir')
    # ---- los dos, enteros
    def santa(self, x=0, y=0, giro=0, manos=True, saco_=(296, 200, .82), **p):
        q = G('', saco(*saco_)) if saco_ else ''
        return q+abrigo()+G(f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else '', cabeza_s(**p)+gorro())+(self.apoyada(-1)+self.apoyada(1) if manos else '')
    def krampus(self, x=0, y=0, giro=0, manos=True, **p):
        return lomo()+G(f'translate({x} {y}) rotate({giro} 180 190)' if x or y or giro else '', cabeza_k(**p))+(self.zarpas(-1)+self.zarpas(1) if manos else '')
    def apoyada(self, lado):
        x = 180+lado*118; return G('', P(f'M{x-20} 236 V420 H{x+20} V236 Z', ROJO, K, 7), nube([(x-15, 236, 12), (x, 238, 13), (x+15, 236, 12)], NIEVE, K, 3.5), P(f'M{x-lado*20} 190 C{x-lado*36} 186 {x-lado*38} 206 {x-lado*30} 222 H{x-lado*14} Z', GUANTE, K, 6)+P(f'M{x-25} 232 V218 C{x-30} 184 {x-18} 172 {x} 172 C{x+18} 172 {x+30} 184 {x+25} 218 V232 Z', GUANTE, K, 7)+P(f'M{x-14} 188 C{x-10} 182 {x-4} 180 {x+2} 180', s=GUANTE3, w=5))
    def zarpas(self, lado):
        x = 180+lado*128; ds = (-22, -8, 7, 21); d = [f'M{x+a*.7:.0f} 190 C{x+a} 182 {x+a*1.15:.0f} 186 {x+a*1.2:.0f} 200' for a in ds]; m = f'M{x-24} 216 C{x-28} 184 {x-14} 174 {x} 174 C{x+14} 174 {x+28} 184 {x+24} 216 Z'
        return P(m, PELO, FILO, 11)+P(m, PELO, TINTA, 6)+capas(d, [(TINTA, 18), (CARA, 11)])+''.join(P(f'M{x+a*1.2-6:.0f} 200 L{x+a*1.25:.0f} 222 L{x+a*1.2+6:.0f} 200 Z', TINTA, FILO, 3) for a in ds)+mechones([(x-14, 168, 24, 9, -5), (x+14, 168, 24, 9, 5), (x, 166, 26, 9, 0)], PELO2, w=4)
    def sp(self, cabeza=None, saco_=None, izq=None, der=None, fuera=(), **cuerpo):
        """Santa por piezas; ``izq``, ``der`` y ``saco_``: cómo se mueven sus manos y el saco."""
        return [grupo(*fuera, Pieza(saco(296, 200, .82), eje=(296, 200), **(saco_ or {}))), grupo(Pieza(abrigo()), cabeza_sp(**(cabeza or {})), **cuerpo), Pieza(self.apoyada(-1), eje=(62, 207), **(izq or {})), Pieza(self.apoyada(1), eje=(298, 207), **(der or {}))]
    def kp(self, cabeza=None, izq=None, der=None, **cuerpo):
        return [grupo(Pieza(lomo()), cabeza_kp(**(cabeza or {})), **cuerpo), Pieza(self.zarpas(-1), eje=(52, 207), **(izq or {})), Pieza(self.zarpas(1), eje=(308, 207), **(der or {}))]
    def reposo(self): return self.santa()
    def fotos(self, l, momentos, **p): return [self.svg(foto(l, f), **p) for f in momentos]

    # ---- teclear y hablar, cada uno a su manera
    def patas(self): return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), self.santa(manos=False), self.santa(manos=False, ojo='feliz', boca='jo', ceja=4), self.apoyada, lambda l: manopla(180, 60, l, 200))
    def otra_patas(self): return capas_patas(lambda *c: self.svg(*c, bajo=BAJO), self.krampus(manos=False), self.krampus(manos=False, ojo='grande', boca='abierta'), self.zarpas, lambda l: garra(180, 60, 200)), None
    def teclear(self):                  # de respaldo
        alta = lambda l: manopla(180+l*118, 96, l); return [self.svg(self.santa(manos=False, giro=l*3), self.apoyada(l), alta(-l), top=0, bajo=BAJO) for l in (-1, 1)]
    def hablando(self):                 # habla a carcajadas; en la última se le escapa el otro
        q = lambda **p: self.santa(manos=False, **p); return self.dichos(q(), q(boca='o', giro=-2, bigote=-3), q(boca='abierta', giro=2, bigote=-4), q(boca='u', giro=-1, bigote=-1), q(boca='jo', ojo='feliz', giro=-3, y=-3, bigote=-4), q(boca='colmillos', ojo=('calma', 'cabra'), giro=4, y=-6, bigote=-5, malo=8))
    def otra_hablando(self):            # masca las palabras, y para cada una se traga la lengua
        q = lambda **p: self.krampus(manos=False, **p); return self.dichos(q(), q(boca='o', lame=False, giro=-2), q(boca='abierta', lame=False, giro=3), q(boca='cerrada', lame=False, ojo='rendija'), q(boca='o', lame=False, giro=5), q(boca='abierta', ojo='grande', giro=-6, y=-6))

    # ---- por piezas
    def fluido(self): return {'idle': (self.el_otro_asoma(), 5200, 130, 0), 'pensar': (self.lista(), 5600, 140, 350), 'caminar': (self.arrastra(), 960, 48, 0), 'caricia': (self.mimos(), 4200, 126, 0), 'saludar': (self.chimenea(), 3200, 128, 0, 0, 1),
        'otra': (self.acecha(), 5600, 112, 0), 'otra_caricia': (self.azotaina(), 3800, 114, 0), 'bailar': (self.pisotones(), 2720, 96, 350, 4), 'cambio': (self.lo_parte(), 2400, 96, 0, 0, 1), 'volver': (self.al_saco(), 3000, 120, 0, 0, 1)}
    def el_otro_asoma(self):            # el saco patalea y él lo calla a palmadas, sonriendo; entonces se le va un ojo
        patea = lambda f: sum(pico(f, a, .022) for a in (.1, .15, .19, .27)); da = lambda f: pico(f, .33, .035)+pico(f, .41, .035); cabra = entre((.56, .76))
        return self.sp(dict(ojos={'calma': entre((0, .3), (.46, .56), (.82, .9), (.93, 2)), 'feliz': entre((.3, .46)), 'cabra': cabra, 'grande': entre((.76, .82)), 'cerrado': entre((.9, .93))}, izq={'calma': entre((0, .3), (.46, .76), (.82, .9), (.93, 2)), 'feliz': entre((.3, .46)), 'grande': entre((.76, .82)), 'cerrado': entre((.9, .93))},
                bocas={'u': entre((0, .12), (.46, .64), (.84, 2)), 'raya': entre((.12, .3)), 'abierta': entre((.3, .46)), 'colmillos': entre((.64, .76)), 'o': entre((.76, .84))}, mira=tramo((.1, 0), (.13, 1), (.28, 1), (.31, 0)), ceja=lambda f: 4*pico(f, .13, .06)+5*pico(f, .79, .06), giro=lambda f: tramo((.28, 0), (.33, 4), (.43, 4), (.5, 0), (.57, 0), (.66, -7), (.75, -7), (.78, 0))(f)+1.2*onda(f, 60)*cabra(f)),
            dict(giro=lambda f: 9*patea(f)*(1 if f < .17 else -1), sx=lambda f: 1+.1*patea(f)+.1*da(f), sy=lambda f: 1+.09*patea(f)-.13*da(f)), der=dict(x=tramo((.28, 0), (.31, 6), (.43, 6), (.47, 0)), y=lambda f: tramo((.27, 0), (.31, -96), (.43, -96), (.48, 0))(f)+26*da(f)))
    def lista(self):                    # no se acaba nunca: bueno, malo, bueno, malo… y con cada malo le cambia la cara
        T = lambda f: f*4; mala = lambda f: int(T(f)+1e-9) % 2 == 1 and .22 < T(f) % 1; malo = lambda f: int(mala(f)); bueno = lambda f: 1-malo(f); PASO = 38
        def renglon(i):                 # sube un renglón por compás; a media altura le cae el veredicto
            alto = lambda f: ((i-T(f)-suave(((T(f) % 1)-.7)/.3)+T(f) % 1+1) % 4)      # 1 = el que toca
            m = P('M50 -2 L57 7 L72 -14', s='#2F8A57', w=8) if i % 2 == 0 else P('M52 -12 L70 6 M70 -12 L52 6', s=ROJO, w=8)
            return grupo(Pieza(P(f'M4 0 H{(38, 30, 40, 26)[i]}', s='#8C7359', w=6), quieta=0, eje=(0, 0)), Pieza(m, eje=(61, -3), quieta=0, corta=True, ve=lambda f: int(alto(f) < .999 or abs(alto(f)-1) < .01 and T(f) % 1 > .22), sx=lambda f: 1+.7*pico(T(f) % 1, .24, .09)*(abs(alto(f)-1) < .01), sy=lambda f: 1+.7*pico(T(f) % 1, .24, .09)*(abs(alto(f)-1) < .01)),
                eje=(0, 0), x=238, y=lambda f: 62+PASO*alto(f), ve=lambda f: min(1, max(0, alto(f)*2.2), max(0, (3.45-alto(f))*2.2)), quieta=0)
        papel = P('M226 30 H322 V230 H226 Z', CREMA_, K, 7)+P('M318 40 V228', s='#E3CFA0', w=6)+capas('M222 28 H326', [(K, 24), ('#E3CFA0', 12)])
        pluma = P('M0 0 L10 -20 C2 -52 26 -76 44 -84 C48 -56 40 -30 14 -18 Z', '#FFFFFF', K, 5)+P('M10 -20 C18 -42 28 -58 40 -76', s=NIEVE2, w=4)
        l = self.sp(dict(ojos={'calma': bueno, 'cabra': malo}, bocas={'u': bueno, 'colmillos': malo}, mira=1, giro=lambda f: 4+3*pico(T(f) % 1, .26, .12)-7*malo(f), ceja=lambda f: 3*bueno(f), x=-4), x=-34, saco_=dict(y=tramo((0, 160), (1, 160))), der=dict(y=60), izq=dict(x=-6))
        return [*l, Pieza(papel, quieta=0, eje=(274, 28)), *(renglon(i) for i in range(4)), Pieza(self.guante(), eje=(0, 0), quieta=0, x=222, y=60), Pieza(pluma+self.guante(6, 8), eje=(0, 0), quieta=0, x=lambda f: 292+tramo((0, 14), (.16, 0), (.2, -14), (.26, 8), (.4, 14), (1, 14))(T(f) % 1), y=lambda f: 132+tramo((0, 34), (.16, -26), (.2, -20), (.26, -34), (.45, 34), (1, 34))(T(f) % 1))]
    def guante(self, x=0, y=0): return G('', C(x, y, 19, 17, GUANTE, K, 6), P(f'M{x-9} {y-6} C{x-4} {y-10} {x+3} {y-10} {x+8} {y-6}', s=GUANTE3, w=4))
    def mimos(self):                    # se deja, encantado; del saco sale una garra que también quiere la mano y él la manda para dentro
        frota = tramo((.08, 0), (.12, 1), (.74, 1), (.8, 0)); sale = tramo((.34, 0), (.52, 1), (.6, 1), (.63, 0)); zas = .61
        mx = lambda f: 180+tramo((0, 0), (.6, 0), (.66, -34), (.8, 0))(f)+20*onda(f, 9)*frota(f); my = tramo((0, -240), (.09, 4), (.8, 4), (.92, -240), (1, -240))
        amor = lambda x, y, a: Pieza(corazon(0, 0, 1.3, borde=K), eje=(0, 0), quieta=0, x=x, y=lambda f: y-36*suave((f-a)/.13), ve=tramo((a, 0), (a+.02, 1), (a+.09, 1), (a+.13, 0)))
        zarpa_ = Pieza(garra(0, -66, 60), eje=(0, 66), quieta=0, corta=True, ve=entre((.34, .635)), x=296, y=lambda f: 118-62*sale(f)+0, giro=lambda f: -26*sale(f)+7*onda(f, 26)*sale(f), sx=.72, sy=lambda f: .2+.6*sale(f))
        l = self.sp(dict(ojos={'calma': entre((0, .1), (.93, 2)), 'feliz': entre((.1, .56), (.64, .93)), 'grande': entre((.56, .64))}, bocas={'u': entre((0, .16), (.66, .7), (.93, 2)), 'abierta': entre((.16, .56), (.7, .93)), 'raya': entre((.56, .66))}, mira=entre((.56, .64)), giro=lambda f: 4*onda(f, 9, -.06)*frota(f), y=lambda f: 7*frota(f)),
            dict(sx=lambda f: 1+.16*pico(f, .34, .04)+.14*pico(f, zas+.015, .035), sy=lambda f: 1-.18*pico(f, zas+.015, .035)+.06*pico(f, .34, .04)), der=dict(x=tramo((.55, 0), (.585, 4), (.66, 4), (.71, 0)), y=lambda f: tramo((.55, 0), (.585, -150), (zas, -84), (.65, -84), (.71, 0))(f)), fuera=[zarpa_])
        return [*l, Pieza(mano(0, 0, borde=K), eje=(0, 0), quieta=0, x=mx, y=my), amor(36, 70, .16), amor(66, 30, .28), amor(30, 90, .7), amor(74, 26, .76)]
    def arrastra(self):                 # el saco no quiere ir: patalea a cada paso
        paso = lambda f, d: onda(f, 1, d); tira = lambda f: abs(onda(f, 1))
        bota = lambda: P('M-13 -34 H11 V-12 C24 -12 30 -6 30 0 H-13 Z', '#5C4348', K, 6)+P('M-13 -40 H11', s=K, w=15)+P('M-13 -40 H11', s=NIEVE, w=8)
        pierna = lambda d: grupo(Pieza(P('M-12 -62 H12 V-34 H-12 Z', ROJO2, K, 6)+bota()), eje=(0, -62), giro=lambda f: 24*paso(f, d), x=214, y=lambda f: 207-9*max(0, onda(f, 1, d+.25)))
        cuerpo = P('M170 176 C158 128 176 104 212 102 C252 104 268 132 262 176 Z', ROJO, K, 7)+P('M166 172 H265', s=K, w=20)+P('M167 172 H264', s=NIEVE, w=12)+P('M170 148 C200 156 236 156 264 146', s='#5C4348', w=12)+P('M214 144 H232 V160 H214 Z', '#F4C64E', K, 4)
        cab = G('translate(222 118) scale(.54) translate(-180 -190)', cabeza_s('feliz', 'abierta')+gorro())
        brazo = lambda a, b: capas(f'M192 122 Q160 124 {a} {b}', [(K, 34), (ROJO, 22)])+self.guante(a, b)
        k = lambda f: max(0, onda(f, 2))
        return [pierna(.5), grupo(Pieza(saco(0, 0, .92), eje=(0, 0), giro=lambda f: 14+7*onda(f, 2), sx=lambda f: 1+.12*k(f), sy=lambda f: 1-.1*k(f)), Pieza(P('M-46 -58 L-66 -74 M-50 -40 L-74 -42 M-42 -76 L-52 -96', s=ORO_, w=6), eje=(-40, -56), quieta=0, corta=True, ve=lambda f: int(k(f) > .6)), eje=(0, 0), x=lambda f: 88+7*onda(f, 1, .1), y=207), pierna(0), grupo(Pieza(cuerpo), Pieza(cab, eje=(222, 118), giro=lambda f: 4*onda(f, 2, .1)), Pieza(brazo(122, 110), eje=(192, 122), giro=lambda f: 5*onda(f, 1, .1)), eje=(214, 170), y=lambda f: -7*tira(f), giro=8)]
    def chimenea(self):                 # se atasca, patalea, cae lleno de hollín y se sacude como un perro
        cae, limpia = .3, .52; atasco = entre((0, cae-.03)); llega = tramo((0, -450), (cae-.03, -450), (cae+.02, 0)); sacude = lambda f: 13*onda(f, 26)*tramo((.42, 0), (.45, 1), (limpia-.02, 1), (limpia+.02, 0))(f)
        ladrillo = ''.join(P(f'M{x} {-62+22*j} h{w} v18 h-{w} Z', ('#A5493A', '#B9604B')[(i+j) % 2]) for j in range(3) for i, (x, w) in enumerate([(51, 15), *((70+37.5*k, 34) for k in range(6)), (295, 14)] if j % 2 else [(51+37.5*k, 34) for k in range(7)])); tubo = P('M48 -66 H312 V2 H48 Z', '#5A2A26', K, 7)+ladrillo+P('M34 2 H326 V18 H34 Z', '#C9705A', K, 7)
        bota = lambda s: P('M-17 -70 H17 V-10 H-17 Z', ROJO, K, 7)+P('M-19 -12 H19 V26 C19 40 -30 42 -34 26 C-34 16 -22 14 -19 12 Z', '#5C4348', K, 6)+P('M-19 -12 H19', s=K, w=20)+P('M-19 -12 H19', s=NIEVE, w=12) if s < 0 else espejo(bota(-1), 0)
        pies = [Pieza(bota(s), eje=(0, -40), quieta=0, corta=True, ve=atasco, x=180+s*32, y=lambda f, s=s: 72+tramo((0, -110), (.05, 0), (cae-.08, 0), (cae-.03, 60))(f), giro=lambda f, s=s: 26*onda(f, 14, .25*s)*tramo((.06, 0), (.1, 1), (.24, 1), (.26, 0))(f)) for s in (-1, 1)]
        tizne = {ROJO: '#4A3A3C', ROJO2: '#352A2C', ROJO3: '#5E4C4E', NIEVE: '#6B5E60', NIEVE2: '#4C4143', PIEL: '#7A6660', MEJILLA: '#7A6660', NARIZ: '#8A5250', GUANTE: '#33403A', GUANTE2: '#33403A', GUANTE3: '#46564E', SACO: '#54453A', SACO2: '#3E332B', SACO3: '#665546', CUERDA: '#7A6C58', '#FFC2BC': '#A07470', '#5A1C2A': '#5A1C2A'}
        def negro(d):
            for a, b in tizne.items(): d = d.replace(f'"{a}"', f'"{b}"')
            return d
        ojo_n = lambda s: ojo_s(s, 'grande'); sucio = Pieza(negro(self.santa(ojo='cerrado', boca='raya')), quieta=0, corta=True, ve=entre((cae-.03, limpia))); blancos = Pieza(ojo_n(-1)+ojo_n(1), quieta=0, corta=True, ve=entre((.36, .42)))
        hola = entre((.62, .93)); mano_ = Pieza(manopla(300, 74, 1, 120), eje=(300, 230), quieta=0, corta=True, ve=hola, y=tramo((.6, 130), (.66, 0), (.88, 0), (.93, 130)), giro=lambda f: 13*onda(f, 14)*tramo((.64, 0), (.67, 1), (.88, 1), (.92, 0))(f))
        limpio = self.sp(dict(ojos={'calma': entre((limpia, .58), (.94, 2)), 'feliz': entre((.58, .94))}, bocas={'u': entre((limpia, .58), (.94, 2)), 'jo': entre((.58, .94))}, y=lambda f: -5*abs(onda(f, 9))*entre((.58, .92))(f)), der=dict(y=tramo((.58, 0), (.62, 60), (.92, 60), (.97, 0))))
        aplasta_ = dict(eje=(180, 207), sx=lambda f: 1+.18*pico(f, cae+.025, .035), sy=lambda f: 1-.26*pico(f, cae+.025, .035))
        polvo = [humo(x, y, r, a, '#4A3F41', dx, s) for x, y, r, a, dx, s in ((70, 200, 26, cae+.01, -30, 20), (290, 200, 26, cae+.01, 30, 20), (90, 90, 22, .44, -40, 30), (270, 80, 22, .46, 40, 30), (120, 40, 20, .49, -30, 34), (240, 30, 20, .5, 30, 34), (180, 24, 26, limpia-.01, 0, 40))]
        granos = [Pieza(C(0, 0, 6, 6, '#4A3F41', TINTA, 3), eje=(0, 0), quieta=0, corta=True, ve=entre((a, a+.09)), x=x, y=lambda f, a=a: 20+190*((f-a)/.09)**2) for x, a in ((120, .02), (230, .07), (160, .12), (250, .16), (100, .2), (200, .23))]
        return [grupo(sucio, blancos, y=llega, giro=lambda f: sacude(f)*.6, x=sacude, **aplasta_), grupo(*limpio[:-1], limpio[-1], corta=True, ve=entre((limpia, 2))), mano_, *pies, *granos, Pieza(tubo, quieta=0, corta=True, ve=entre((0, .46)), y=tramo((.34, 0), (.45, -120)), x=lambda f: 4*onda(f, 30)*entre((.08, .27))(f)), *polvo]

    # ---- Krampus
    def acecha(self):                   # no se mueve; solo ladea la cabeza a tirones, mirándote, y se relame
        t = tramo((.14, 0), (.17, 7), (.3, 7), (.33, 15), (.62, 15), (.645, -9), (.86, -9), (.93, 0)); lento = tramo((.36, 0), (.6, 1)); lejos = entre((0, 1/3), (2/3, 2))
        return self.kp(dict(ojos={'calma': entre((0, .3), (.72, .8), (.84, 2)), 'rendija': entre((.3, .62)), 'grande': entre((.62, .72)), 'cerrado': entre((.8, .84))}, bocas={'mueca': entre((0, .62), (.74, 2)), 'abierta': entre((.62, .74))}, giro=t, mira=tramo((.05, 0), (.08, -5), (.26, -5), (.3, 0)),
            lengua_=dict(giro=lambda f: 7*onda(f, 3)*lejos(f)-46*lento(f)*(f < .64)+tramo((.64, -46), (.68, 0))(f)*(f >= .64), sy=lambda f: 1+.12*onda(f, 3)*lejos(f)+.35*pico(f, .68, .06))),
            izq=dict(y=lambda f: -9*pico(f, .42, .02)-9*pico(f, .5, .02)), der=dict(y=lambda f: -9*pico(f, .46, .02)-9*pico(f, .54, .02)), sy=lambda f: 1+.012*onda(f, 2))
    def azotaina(self):                 # la lengua le caza la mano, se la guarda y le da tres con las varas
        caza, suelta = .2, .8; golpes = (.42, .54, .66); presa = entre((caza, suelta)); zas = lambda f: sum(pico(f, g, .028) for g in golpes); tiembla = lambda f: 3*onda(f, 57)*presa(f)
        d = 'M184 171 C196 218 268 214 278 160 C288 112 262 70 214 48'
        larga = Pieza(P(d, s=TINTA, w=25)+P(d, s=LENGUA, w=17)+P(d, s=LENGUA2, w=4, x=' stroke-dasharray="1 9"'), eje=(184, 171), quieta=0, corta=True, ve=entre((caza-.035, suelta+.03)), sx=tramo((caza-.035, .1), (caza, 1), (suelta, 1), (suelta+.03, .1)), sy=tramo((caza-.035, .1), (caza, 1), (suelta, 1), (suelta+.03, .1)))
        v = 'M-34 18 C-14 30 16 28 32 14 M-32 0 C-12 12 14 10 32 -4 M-28 -18 C-10 -8 12 -10 28 -22'; lazo = Pieza(P(v, s=TINTA, w=20)+P(v, s=LENGUA, w=13)+P(v, s=LENGUA2, w=3, x=' stroke-dasharray="1 9"'), eje=(0, 0), quieta=0, corta=True, ve=presa)
        roja = tramo((.5, 0), (.7, 1)); m = grupo(Pieza(mano(0, 0, borde=TINTA), quieta=0, corta=True, ve=lambda f: int(f < golpes[1])), Pieza(mano(0, 0, piel='#F0786A', borde=TINTA), quieta=0, corta=True, ve=lambda f: int(f >= golpes[1])), lazo, eje=(0, -30), quieta=0, x=lambda f: 180+tiembla(f)-9*zas(f), y=lambda f: tramo((0, -260), (.12, 26), (suelta, 26), (suelta+.07, -260), (1, -260))(f)+10*zas(f), giro=lambda f: -7*zas(f))
        brazo = grupo(Pieza(varas(0, -58)+garra(0, -66, 200)), eje=(0, 150), quieta=0, corta=True, ve=entre((.29, suelta+.04)), x=84, y=lambda f: 76+tramo((.29, 170), (.36, 0), (.74, 0), (suelta+.03, 190))(f), giro=lambda f: -10+tramo(*((t, a) for g in golpes for t, a in ((g-.06, -14), (g, 26))), (.74, -10))(f))
        chasca = [Pieza(RAYOS(158, 30, 26, 46, 7, BRASA2, 7), eje=(158, 30), quieta=0, corta=True, ve=entre((g-.005, g+.035)), sx=lambda f, g=g: .7+9*(f-g), sy=lambda f, g=g: .7+9*(f-g)) for g in golpes]
        cabecea = lambda f: tramo((.05, 0), (.12, -5), (.17, -5), (caza, 5), (.3, 0))(f)+3*zas(f); muerde = grupo(Pieza(BOCAS_K['abierta'][1]), eje=(180, 190), quieta=0, corta=True, ve=entre((caza-.035, suelta+.03)), giro=cabecea)
        l = self.kp(dict(ojos={'calma': entre((0, .1), (.92, 2)), 'rendija': entre((.1, caza-.03), (.3, .42), (.84, .92)), 'grande': entre((caza-.03, .3), (.42, .84))}, bocas={'mueca': entre((0, caza-.04), (.84, 2)), 'abierta': entre((caza-.04, .84))}, lame=lambda f: int(not caza-.035 <= f < suelta+.03), lengua_=dict(giro=lambda f: 16*onda((f-suelta)*6)*entre((suelta, 1))(f)), giro=cabecea), izq=dict(y=tramo((.26, 0), (.3, 60), (suelta+.03, 60), (.92, 0))))
        return [*l, larga, muerde, brazo, m, *chasca]
    def pisotones(self):                # de cuerpo entero: un pie de hombre y una pezuña, y en cada pisotón suena el cencerro
        T = lambda f: f*4; de = lambda p: lambda f: math.sin(math.pi*min(1, (T(f) % 1)/.86))**.8 if int(T(f)+1e-9) % 2 == p and T(f) % 1 < .86 and f < 1 else 0; pisa = lambda f: max(0, 1-(T(f) % 1)/.2) if f < 1 else 1
        muslo = lambda s: mechones([(s*0-14, -76, 48, 12, -4), (14, -76, 48, 12, 4), (0, -78, 54, 13, 0)], PELO)
        pezuna = capas('M-4 -40 L4 -14', [(FILO, 28), (TINTA, 22)])+P('M-4 -40 L4 -14', s=PELO2, w=14)+P('M-14 -16 H16 L24 0 H-20 Z', TINTA, FILO, 5)+P('M2 -14 V0', s=FILO, w=4)
        pie = capas('M0 -40 V-10', [(FILO, 26), (TINTA, 20)])+P('M0 -40 V-10', s=CARA, w=12)+P('M-12 -14 C-24 -8 -34 -4 -36 0 H14 V-14 Z', CARA, TINTA, 6)+P('M-28 -1 V-6 M-20 -1 V-8', s=TINTA, w=4)
        def pata(s, d, p): a = de(p); return grupo(Pieza(d+muslo(s)), eje=(0, -76), quieta=0, x=180+s*30, y=lambda f: 207-34*a(f), giro=lambda f: s*-13*a(f), sy=lambda f: 1-.14*a(f))
        torso = P('M116 150 C108 112 130 84 180 82 C230 84 252 112 244 150 Z', PELO, FILO, 12)+P('M116 150 C108 112 130 84 180 82 C230 84 252 112 244 150 Z', PELO, TINTA, 7)+mechones([(x, 126+abs(x-180)*-.08, 40, 13, (x-180)*.1) for x in range(126, 240, 18)], PELO2)+mechones([(x, 98, 40, 13, (x-180)*.12) for x in range(140, 226, 20)], PELO)
        eslabon = lambda n: ''.join((C(0, 11+17*i, 7, 10, 'none', TINTA, 10)+C(0, 11+17*i, 7, 10, 'none', '#9A9CA8', 5)) if i % 2 == 0 else P(f'M0 {2+17*i} V{20+17*i}', s=TINTA, w=11)+P(f'M0 {4+17*i} V{18+17*i}', s='#C4C6D0', w=5) for i in range(n))
        def brazo(s, p):                # el que levanta la pata del otro lado lanza la cadena arriba y la estrella
            a = de(p); return grupo(Pieza(capas('M0 0 C20 2 38 -10 46 -30', [(FILO, 34), (TINTA, 28)])+P('M0 0 C20 2 38 -10 46 -30', s=PELO2, w=20)+C(47, -34, 13, 12, CARA, TINTA, 6)), Pieza(eslabon(5), eje=(0, 0), x=47, y=-30, giro=lambda f: -s*0+100*a(f)*1.35-20*pisa(f)), eje=(0, 0), quieta=0, x=180+s*50, y=112, sx=s, giro=lambda f: s*(18-46*a(f)))
        cencerro = Pieza(P('M-11 -2 H11 L19 28 H-19 Z', '#C99A3A', TINTA, 6)+P('M-8 4 L-12 24', s='#F2D27A', w=5)+C(0, 32, 6, 6, TINTA)+P('M-34 -8 Q0 8 34 -8', s=TINTA, w=9)+P('M-34 -8 Q0 8 34 -8', s='#9A5B33', w=4), eje=(0, -4), quieta=0, x=180, y=118, giro=lambda f: 34*math.cos(math.pi*T(f))*(1 if f <= 1 else 0))
        cab = grupo(cabeza_kp({'calma': entre((0, 0)), 'grande': siempre}, {'mueca': lambda f: int(pisa(f) < .4), 'abierta': lambda f: int(pisa(f) >= .4)}, lengua_=dict(giro=lambda f: 26*math.cos(math.pi*T(f)))), eje=(180, 190), quieta=0, sx=.52, sy=.52, y=-84, giro=lambda f: 11*math.sin(math.pi*T(f)))
        suelo = lambda s, p: Pieza(capas('M-34 0 L-50 -12 M-22 -4 L-30 -20 M34 0 L50 -12 M22 -4 L30 -20', [(TINTA, 13), (BRASA2, 6)]), eje=(0, 0), quieta=0, corta=True, x=180+s*36, y=203, ve=lambda f: int(pisa(f) > .25 and int(T(f)+1e-9) % 2 != p))
        return [suelo(-1, 0), suelo(1, 1), pata(-1, pie, 0), pata(1, pezuna, 1), grupo(brazo(-1, 1), brazo(1, 0), Pieza(torso, quieta=0), cencerro, cab, eje=(180, 160), quieta=0, y=lambda f: 8*pisa(f)-6*(de(0)(f)+de(1)(f)), giro=lambda f: 4*de(0)(f)-4*de(1)(f), sy=lambda f: 1-.05*pisa(f))]

    # ---- los dos cambios
    def lo_parte(self):                 # se le congela la sonrisa, se raja de arriba abajo y el otro lo abre como una cáscara
        raja, abre, fuera = .24, .46, .66; tiembla = lambda f: 2.6*onda(f, 52)*entre((.17, abre))(f)
        entero = self.sp(dict(ojos={'calma': entre((0, .15)), 'vacio': entre((.15, 2))}, bocas={'u': entre((0, .2)), 'o': entre((.2, 2))}))
        q = TAJO.split()[1:]; grieta = [Pieza(P(d, s=TINTA, w=13)+P(d, s=BRASA, w=5), quieta=0, corta=True, ve=entre((raja+(n-1)*.018, raja+n*.018 if n < 8 else abre))) for n in range(1, 9) for d in ('M178 12 '+' '.join(q[:2*n]),)]
        roto = self.santa(ojo='vacio', boca='o'); va = tramo((abre-.02, 0), (abre+.03, 9), (.55, 14), (.6, 40), (.7, 52)); cae = lambda f: 290*max(0, (f-.57)/.17)**2
        dedos = lambda s: ''.join(capas(f'M{178-s*4} {y} Q{180+s*l*.6:.0f} {y-9} {180+s*l} {y+3}', [(FILO, 21), (TINTA, 16)])+P(f'M{178-s*4} {y} Q{180+s*l*.6:.0f} {y-9} {180+s*l} {y+3}', s=CARA, w=9)+P(f'M{180+s*(l-3)} {y-7} L{180+s*(l+25)} {y+15} L{180+s*(l-7)} {y+9} Z', TINTA, FILO, 3) for y, l in ((84, 24), (106, 32), (129, 34), (152, 27)))
        def mitad(s):
            garras = Pieza(dedos(s), eje=(180, 110), quieta=0, corta=True, ve=entre((.38, .6)), sx=tramo((.38, .1), (.42, 1), (.57, 1), (.6, .1)))
            borde = P('M178 12 '+TAJO[5:], s=TINTA, w=11)
            return grupo(Pieza((MASCARA('izq', -60) if s < 0 else MASCARA('der', 420))+f'<g mask="url(#{"izq" if s < 0 else "der"})">{roto}{borde}</g>', quieta=0, corta=True, ve=entre((abre, .78))), garras, eje=(180+s*90, 207), quieta=0, x=lambda f: s*va(f)+tiembla(f), y=cae, giro=lambda f: s*tramo((abre, 0), (.55, 4), (.74, 24))(f))
        dentro_ = Pieza(P('M100 214 C92 90 130 20 180 16 C230 20 268 90 260 214 Z', TINTA)+C(171, 52, 7, 6, BRASA2, FUEGO, 5)+C(191, 52, 7, 6, BRASA2, FUEGO, 5), quieta=0, corta=True, ve=entre((raja+.1, .57)))
        talla = tramo((.55, .66), (fuera, 1.1), (.74, .98), (.8, 1)); ruge = entre((.6, .84))
        el = grupo(*self.kp(dict(ojos={'grande': entre((0, .86)), 'calma': entre((.86, 2))}, bocas={'mueca': entre((0, .6), (.84, 2)), 'abierta': ruge}, lame=entre((.84, 2)), lengua_=dict(sy=tramo((.84, .1), (.9, 1.25), (.96, 1)), sx=tramo((.84, .4), (.9, 1))), giro=lambda f: 3*onda(f, 40)*ruge(f)+0, y=tramo((.6, 0), (.66, -8), (.82, -8), (.9, 0)))), eje=(180, 207), quieta=0, corta=True, ve=entre((.55, 2)), sx=talla, sy=talla)
        return [el, dentro_, grupo(*entero, corta=True, ve=entre((0, abre)), x=tiembla), *grieta, mitad(-1), mitad(1)]
    def al_saco(self):                  # le echa el saco encima, le da la vuelta y lo ata; dentro patalea, se infla, ¡pum!… y ya no se mueve
        tapa, vuelca, pum = .11, .2, .56; g = 1.78
        el = grupo(*self.kp(dict(ojos={'calma': entre((0, .04)), 'grande': entre((.04, 2))}, bocas={'mueca': entre((0, .05)), 'abierta': entre((.05, 2))}, y=tramo((.04, 0), (tapa, 26)))), sx=tramo((.05, 1), (tapa-.01, .5)), sy=tramo((.05, 1), (tapa-.01, .55)), corta=True, ve=entre((0, tapa+.005)))
        patea = lambda f: tramo((vuelca+.05, 0), (vuelca+.08, 1), (.46, 1), (.5, .3))(f)*(f < pum); infla = tramo((.44, 0), (pum, 1), (pum+.015, 1.5), (pum+.05, -.5), (pum+.1, .12), (pum+.15, 0)); hombro = tramo((.76, 0), (.86, 1)); chafa = tramo((pum+.03, 0), (.72, 1), (.76, 1), (.86, 0))
        grande = lambda f: g+(.82-g)*hombro(f)
        bulto = lambda x, y, giro, a, b: Pieza(P('M-17 6 C-13 -14 -5 -30 0 -34 C5 -30 13 -14 17 6', SACO, K, 5), eje=(0, 4), quieta=0, corta=True, x=x, y=y, giro=giro, ve=entre((a, b)), sy=lambda f: .5+.7*math.sin(math.pi*(f-a)/(b-a)) if a < f < b else .5)
        bultos = [bulto(-50, -58, -62, .27, .31), bulto(50, -70, 60, .3, .345), bulto(-44, -78, -46, .34, .38), bulto(54, -40, 78, .37, .41), bulto(-55, -36, -82, .4, .44), bulto(42, -82, 42, .43, .475)]
        costuras = Pieza(P('M-30 -84 L-46 -98 M34 -84 L50 -96 M-56 -46 L-74 -50 M56 -44 L76 -46', s=BRASA2, w=6), eje=(0, -50), quieta=0, corta=True, ve=entre((pum-.01, pum+.035)))
        # boca abajo cae sobre él; luego da la vuelta en el aire y se planta
        s_ = grupo(*bultos, Pieza(saco(0, 0), eje=(0, 0), quieta=0), costuras, eje=(0, -62), quieta=0, x=lambda f: 180+(296-180)*hombro(f)+5*onda(f, 44)*patea(f), y=lambda f: tramo((0, -330), (.03, -330), (tapa, -86+124), (.13, 124-86), (vuelca, 200), (1, 200))(f)-60*brinco((f-.13)/(vuelca-.13))-46*brinco(hombro(f)),
            giro=lambda f: tramo((.13, 180), (vuelca, 360))(f)-360*(f >= vuelca)+9*onda(f, 21)*patea(f), sx=lambda f: grande(f)*(1+.17*infla(f)+.12*chafa(f)-.08*patea(f)*onda(f, 33)+.14*pico(f, vuelca+.015, .03)), sy=lambda f: grande(f)*(1+.13*infla(f)-.42*chafa(f)+.08*patea(f)*onda(f, 33)-.16*pico(f, vuelca+.015, .03)))
        s_.eje = (0, 0)
        manos_ = [Pieza(self.guante(), eje=(0, 0), quieta=0, corta=True, ve=entre((0, .15)), x=180+s*92, y=tramo((0, -330), (.03, -300), (tapa, 40), (.15, 270))) for s in (-1, 1)]
        humos = [humo(x, y, r, pum+a, '#5C5254', dx, 46, .16) for x, y, r, a, dx in ((110, 70, 24, .0, -30), (252, 64, 24, .01, 32), (180, 30, 30, .02, 0), (84, 130, 20, .04, -26), (276, 130, 20, .05, 26), (180, 20, 20, .1, 8))]
        sube = tramo((.7, 250), (.8, -14), (.85, 0)); santa = self.sp(dict(ojos={'calma': entre((0, .84), (.95, 2)), 'feliz': entre((.84, .95))}, bocas={'u': entre((0, .82), (.96, 2)), 'jo': entre((.82, .96))}, y=lambda f: -5*abs(onda(f, 14))*entre((.85, .95))(f)))
        return [el, s_, *humos, *manos_, grupo(*santa[1:], y=sube, corta=True, ve=entre((.7, 2)))]

    # ---- cuadros
    def idle(self): return {1: self.svg(self.santa(), top=0)} | dict(enumerate(self.fotos(self.el_otro_asoma(), (.15, .33, .5, .7, .79, .95)), 2))
    def otra(self): return self.fotos(self.acecha(), (0, .2, .4, .66, .78, .9))
    def cambio(self): return self.fotos(self.lo_parte(), [i/12 for i in range(13)])
    def volver(self): return self.fotos(self.al_saco(), [i/14 for i in range(15)])
    def saludar(self): return self.fotos(self.chimenea(), (.1, .2, .31, .39, .47, .56, .68, .75, .82, 1))
    def pensar(self): return self.fotos(self.lista(), [i/8+.06 for i in range(8)])
    def caricia(self): return self.fotos(self.mimos(), (.05, .2, .3, .5, .6, .64, .76, .9))
    def otra_caricia(self): return self.fotos(self.azotaina(), (.1, .22, .36, .42, .48, .54, .66, .8, .9))
    def caminar(self): return self.fotos(self.arrastra(), [i/8 for i in range(8)])
    def bailar(self): return self.fotos(self.pisotones(), [i/8 for i in range(8)])
    def transformar(self):              # se mete él también en el saco, y el saco echa a andar
        return [self.svg(aplasta(1.06, .88, self.santa(ojo='cerrado'))), self.svg(G('', saco(190, 207, 1.6, 1.05, -6)), self.guante(150, 40), self.guante(232, 40)), self.svg(aplasta(1.08, .84, foto(self.arrastra(), 0)))]
    def despedir(self):                 # las luces le cuelgan de cuerno a cuerno; las apaga una a una, se queda en ascuas y deja un regalo
        bombillas = [(112, -16, '#FF5A5A'), (142, 6, '#FFD95A'), (180, 14, '#6BE38A'), (218, 6, '#5AB8FF'), (248, -16, '#FF8AD0')]
        def luces(n):
            q = P('M92 -34 C120 22 240 22 268 -34', s=TINTA, w=8)+P('M92 -34 C120 22 240 22 268 -34', s='#3F7A52', w=4)
            return q+''.join((C(x, y+10, 21, 23, c, x_=' fill-opacity=".28"') if i >= n else '')+C(x, y+10, 9, 13, c if i >= n else '#3A3336', TINTA, 5)+(C(x-3, y+6, 2.6, 4, '#FFFFFF') if i >= n else '') for i, (x, y, c) in enumerate(bombillas))
        ascuas = lambda y, r=1, **p: G(f'translate(0 {y})', silueta(self.krampus(lame=False), '#0B0809'), P(SILUETA_K, s='#3A2A26', w=3), *(ojo_k(s, 'rendija' if r < 1 else 'grande') for s in (-1, 1)))
        dedo = lambda x, y: garra(x, y, 260)
        return [self.svg(self.krampus(), luces(0)), self.svg(self.krampus(ojo='rendija', giro=-3), luces(1), dedo(100, 6)), self.svg(self.krampus(ojo='rendija', boca='cerrada', lame=False), luces(3), dedo(190, 34)), self.svg(self.krampus(ojo='grande', boca='abierta', giro=3), luces(4), dedo(262, 6)),
            self.svg(ascuas(0)), self.svg(ascuas(2, .5), carbon(180, 204, .85)), self.svg(carbon(180, 204, 1.1))]

def zarpa(x, y):
    """La del workspace scratch: la manga de Santa, reventada por la garra del otro (``zarpazo.py``)."""
    manga = P('M-40 60 V880 H40 V60 Z', ROJO, K, 9)+P('M26 70 V876', s=ROJO2, w=12)+P('M-26 80 V860', s=ROJO3, w=7)
    puno = nube([(-37, 62, 21), (-13, 69, 22), (13, 69, 22), (37, 62, 21)], NIEVE, K, 5); roto = P('M-52 48 L-38 20 L-26 46 L-10 14 L4 46 L20 16 L30 46 L44 22 L54 50 Z', ROJO, K, 7)
    return G(f'translate({x} {y})', manga, G('translate(0 -100) scale(1.35)', garra(0, 0, 60)), roto, puno)

if __name__ == '__main__': SantaYKrampus.principal()
