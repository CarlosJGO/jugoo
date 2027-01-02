"""Lo común a todos los gatos de la barra. La guía está en libreto/GATOS.md.

    python3 libreto/gatolib.py piezas  <original.svg> <salida.png>   qué número tiene cada pieza
    python3 libreto/gatolib.py vista   <carpeta del gato> <salida.png> [estado…]   hoja con todos los cuadros
    python3 libreto/gatolib.py patas   <carpeta del gato>… <salida.png>   cómo teclea: las patas a varias alturas
    python3 libreto/gatolib.py fluido  <carpeta del gato> <salida.png> [estado…]   los estados por piezas, en 16 momentos de la vuelta
    python3 libreto/gatolib.py revisar <carpeta del gato>            recortes, cuadros que no se notan…

Cada gato es un script que hereda de ``Gato``, define sus piezas y cambia los
estados donde quiera personalidad propia. Los que no toque salen de las
coreografías de aquí.
"""
import json, math, re, shutil, sys
import anima
import xml.etree.ElementTree as ET
from pathlib import Path

W = 360; SUELO = 207; TOP = 55          # TOP: aire de más por arriba; el suelo no cambia
ESTADOS = ('idle', 'teclear', 'hablando', 'saludar', 'despedir', 'pensar', 'caricia', 'caminar', 'bailar', 'otra', 'otra_caricia', 'volver', 'cambio', 'otra_hablando')     # los cinco últimos, de quien tiene otra forma

AJUSTES = {'saludar': ('cae',), 'idle': ('espera',), 'caricia': ('cambia',), 'caminar': ('transicion', 'prisa'), 'cambio': ('suyos',)}    # lo que cada estado escribe en su ``ajustes.json``

# ---- trazos
def P(d, fill='none', s=None, w=7, x=''): return f'<path d="{d}" fill="{fill}"' + (f' stroke="{s}" stroke-width="{w}"' if s else '') + f'{x}/>'
def C(x, y, rx, ry, fill, s=None, w=6, x_=''): return f'<ellipse cx="{x:g}" cy="{y:g}" rx="{rx:g}" ry="{ry:g}" fill="{fill}"' + (f' stroke="{s}" stroke-width="{w}"' if s else '') + f'{x_}/>'
FINO = 1                                # al hacer piezas, cuántas poses se sacan de cada cuadro de una ``vuelta``
def salto(i): return i % 2 if isinstance(i, int) else .5-.5*math.cos(math.pi*i)       # 0 en los cuadros pares y 1 en los impares, también entre medias
def vuelta(q, n=8): return [q(i) for i in range(n)] if FINO == 1 else [q(k/FINO) for k in range(n*FINO)]
SUELTO = False                          # al hacer piezas (anima.py), todo grupo se nota aunque en esa pose no se mueva
def G(t, *c): return f'<g transform="{t}">' + ''.join(c) + '</g>' if t or SUELTO else ''.join(c)
def espejo(d, cx=180): return G(f'translate({2*cx} 0) scale(-1 1)', d)
def capas(ds, colores, relleno=None):
    """Contorno por capas [(color, ancho)…] de fuera adentro. Varias formas a la vez
    se funden en una sola silueta, sin costuras entre patas, cuerpo y cola."""
    ds = [ds] if isinstance(ds, str) else ds
    return ''.join(P(d, s=c, w=w) for c, w in colores for d in ds) + (''.join(P(d, relleno) for d in ds) if relleno else '')
def linea(d, color, borde, w=8, b=8): return capas(d, [(borde, w+b), (color, w)])
def estrella(x, y, r, c, borde=None, w=5, giro=0):
    q = r*.28
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro})', P(f'M0 {-r:.1f} L{q:.1f} {-q:.1f} L{r:.1f} 0 L{q:.1f} {q:.1f} L0 {r:.1f} L{-q:.1f} {q:.1f} L{-r:.1f} 0 L{-q:.1f} {-q:.1f} Z', c, borde, w))
def corazon(x, y, s, c='#FF5FA2', borde='#0E1430', w=6): return G(f'translate({x:.1f} {y:.1f}) scale({s})', P('M0 14 C-26 -4 -14 -24 0 -10 C14 -24 26 -4 0 14 Z', c, borde, w))
def nota(x, y, c, borde='#0E1430'):
    d = f'M{x} {y} V{y-34} L{x+20} {y-40} V{y-8}'
    return G('', linea(d, c, borde, 6, 8), C(x-6, y, 9, 7, c, borde, 5), C(x+14, y-7, 9, 7, c, borde, 5), P(d, s=c, w=6))
def llamas(l, borde='#0E1430', w=9, colores=('#FF6A2E', '#FFA23A', '#FFE27A')):
    """Fuego fundido en una sola mancha: [(x, y, medio ancho, alto, hacia dónde se tuerce)…]"""
    f = lambda x, y, w, h, v: f'M{x-w:.1f} {y:.1f} C{x-w*1.55:.1f} {y-h*.5:.1f} {x+v-w*.45:.1f} {y-h*.62:.1f} {x+v:.1f} {y-h:.1f} C{x+v+w*.6:.1f} {y-h*.7:.1f} {x+w*1.55:.1f} {y-h*.5:.1f} {x+w:.1f} {y:.1f} Z'
    return capas([f(*q) for q in l], [(borde, w)], colores[0])+''.join(P(f(x, y, w*.68, h*.66, v*.6), colores[1])+P(f(x, y, w*.38, h*.4, v*.4), colores[2]) for x, y, w, h, v in l)
def mano(x, y, piel='#FFD0A6', manga='#7C8CFF', borde='#0E1430', giro=0):
    """La mano de quien acaricia: dedos hacia abajo y el brazo se sale por arriba (con ``giro``, por donde sea)."""
    dedos = [f'M{x+a} {y-14} L{x+a*1.1:.0f} {y+b}' for a, b in ((-21, 6), (-7, 12), (7, 12), (21, 6))]+[f'M{x+24} {y-26} L{x+40} {y-14}']; palma = f'M{x-13} {y-24} H{x+13}'; brazo = f'M{x} {y-34} V{min(-100, y-134)}'
    return G(f'rotate({giro} {x} {y})' if giro else '', capas(brazo, [(borde, 44), (manga, 32)])+P(palma, s=borde, w=42)+capas(dedos, [(borde, 23)])+P(palma, s=piel, w=30)+capas(dedos, [(piel, 12)]))
def manaza(piel, pliegue, borde):
    """La mano de la zarpa de quien tiene dedos (muñeca en 0,0): cada dedo cae debajo de una uña, y el pulgar no las descoloca."""
    dedos = [f'M{a} -46 L{b} {c}' for a, b, c in ((-17, -30, -88), (-6, -10, -100), (6, 10, -100), (17, 30, -88))]+['M-14 -14 L-46 -26']; palma = 'M-9 -34 H9 M0 -34 V-8'
    return capas(dedos, [(borde, 28)])+P(palma, s=borde, w=58)+capas(dedos, [(piel, 18)])+P(palma, s=piel, w=48)+P('M-10 -48 V-68 M10 -48 V-68 M-26 -52 L-30 -66 M26 -52 L30 -66 M-18 -26 C-6 -34 8 -32 18 -22 M-14 -10 C-4 -18 8 -16 14 -10', s=pliegue, w=4)
def silueta(d, c='#FFF9E0', engorda=0):
    """El mismo dibujo de un solo color; ``engorda`` ensancha los trazos (detrás del original hace de aura)."""
    d = re.sub(r'(fill|stroke)="(?!none)[^"]*"', rf'\1="{c}"', d)
    return re.sub(r'stroke-width="([\d.]+)"', lambda m: f'stroke-width="{float(m[1])+engorda:g}"', d) if engorda else d

def dentro(cuadro):
    """Lo dibujado en un cuadro ya hecho, sin lienzo ni marco, para meterlo en otro."""
    return cuadro[cuadro.index('stroke-linecap="round">')+23:cuadro.rindex('</g></svg>')]
def aplasta(sx, sy, *c, cx=180, y=0): return G(f'translate({cx} {207+y:g}) scale({sx:g} {sy:g}) translate({-cx} -207)', *c)     # desde el suelo

# ---- teclear: el cuerpo y las patas sueltas, que mueve la barra (CatPaws.qml)
BAJO = 92                               # lienzo bajo el suelo en esas capas
SUBE, FUERA = 56.5, 12.2                # lo que sube y se abre una pata de altura 0 a 1, en unidades del lienzo: lo dice CatPaws.qml
PASO = .13                              # de una postura del brazo a la siguiente, también en CatPaws.qml
CAPAS = ('cuerpo', 'frenesi', 'izquierda', 'derecha')
def capas_patas(q, cuerpo, frenesi, pata, arriba=None):
    """{capa: svg}. ``q`` envuelve en el lienzo con ``BAJO``. Cada brazo son varias posturas suyas, de la tecla hacia
    arriba (``izquierda``, ``izquierda-1``…), y la barra enseña la de su altura: la primera es la de ``idle/1``.
    Con hombro: ``pata(lado, u)`` dibuja el brazo entero a la altura ``u`` (0 apoyado, 1 en alto, hasta 1,3) sin mover
    el hombro; casi siempre, ``alza(...)``. Pata que sale del suelo: ``pata(lado)`` es la apoyada y ``arriba(lado)`` la
    levantada, con brazo de sobra (acaba bajo el suelo); aquí se juntan las puntas y una se funde en la otra."""
    e = re.search(r'scale\(([\d.]+)', q('')); e = float(e[1]) if e else 1; r = {'cuerpo': q(cuerpo), 'frenesi': q(frenesi)}
    for l, n in ((-1, 'izquierda'), (1, 'derecha')):
        if arriba:
            d, a = pata(l), arriba(l); (x, y), (u, v) = _punta(q(d)), _punta(q(a)); a = G(f'translate({(x-u)/e:.1f} {(y-v)/e:.1f})', a)
            l_ = [d]+[sube(l, k*PASO, a+(f'<g opacity="{ve}">{d}</g>' if ve else ''), e) for k, ve in enumerate((.8, .5, .2, 0), 1)]      # de ahí para arriba solo se mueve
        else: l_ = [pata(l, round(k*PASO, 2)) for k in range(11)]
        for k, d in enumerate(l_): r[f'{n}-{k}' if k else n] = q(d)
    return r
def sube(lado, h, d, e=1):
    """El dibujo de una pata apoyada, a la altura ``h``: como la mueve la barra."""
    return G(f'translate({lado*FUERA*h/e:.1f} {-SUBE*h/e:.1f}) rotate({lado*h*3:.1f} 180 299)', d)
def alza(brazo, baja, alta, apoyada=None, gira=.45, entera=False, **p):
    """``pata(lado, u)`` de un brazo con hombro: del gesto ``baja`` al ``alta``, lo que lleva ``brazo`` tras el lado (codo, muñeca, giro, mano).
    ``apoyada(lado)``: la de ``idle/1``, si no es ``baja``. La mano se ve de canto cuando cambia, a la altura ``gira``; con ``entera``, hasta ahí
    sube ``apoyada`` tal cual (un puño que tapa el brazo)."""
    def pata(l, u):
        if apoyada and (u == 0 or entera and u < gira): return sube(l, u, apoyada(l)) if u else apoyada(l)
        m = lambda a, b: tuple(map(m, a, b)) if isinstance(a, tuple) else a if isinstance(a, str) and u < gira else b if isinstance(b, str) else round(a+(b-a)*u, 1)
        v = [m(a, b) for a, b in zip(baja, alta)]; canto = 1-.35*max(0, 1-abs(u-gira)/.35)
        if baja[-1] != alta[-1]: v[-2] = f'{v[-2]}) scale(1 {canto:.2f}'        # entra en el rotate() de la mano
        return brazo(l, *v, **p)
    return pata
def escribe_capas(d, capas):
    for f in d.glob('*.svg'):                                       # las que sobran de otra versión
        if f.stem not in capas: f.unlink()
    for nombre, s in capas.items(): (d/f'{nombre}.svg').write_text(s)
def con_brazo(mano, color, borde, medio=26, y=74, w=9):
    """Una palma original (centrada en 0,0 y cerrada en ``y``) con brazo de sobra, sin la raya de la costura."""
    return G('translate(180 80)', P(f'M{-medio} {y-6} V260 H{medio} V{y-6}', color, borde, w), mano, P(f'M{-medio+w/2} {y-w/2-1} H{medio-w/2} V260 H{-medio+w/2} Z', color))      # dentro del lienzo, que luego se mide
def _punta(svg):
    """Centro y altura de lo más alto del dibujo."""
    import numpy as np
    _qt(); im = _imagen(svg, W); b = im.constBits(); b.setsize(im.sizeInBytes()); t = np.frombuffer(b, np.uint8).reshape(im.height(), W, 4)[..., 3] > 128
    y = int(np.argmax(t.any(axis=1))); x = np.nonzero(t[y:y+34].any(axis=0))[0]; return (x[0]+x[-1])/2, y

# ---- estados por piezas: en vez de cuadros, dibujos sueltos que mueve la barra (CatRig.qml)
FLUIDOS = ('idle', 'pensar', 'caminar', 'caricia', 'bailar', 'saludar', 'otra', 'otra_caricia', 'volver', 'cambio')
class Pieza:
    """Un dibujo que se mueve entero, o un grupo de piezas que se mueven juntas (``hijos``).

    Cada propiedad es un número o una función de ``f``, que va de 0 a 1 en una vuelta: ``x`` e ``y`` lo desplazan,
    ``giro`` (grados), ``sx`` y ``sy`` (escala) son alrededor de ``eje``, y ``ve`` es la opacidad. Con ``corta``, ``ve``
    pasa de golpe en vez de fundirse (ojos y bocas). ``quieta``: si sale en ``idle/1`` (1) o es algo que aparece (0).
    También vale una lista con las muestras ya hechas. ``reposo``: {propiedad: valor} en ``idle/1``, si no es el dibujo tal cual.
    ``azar``: (x, y), hasta dónde se va de su sitio, a saltos y cada vez a un lado distinto (lo sortea la barra)."""
    def __init__(self, dibujo='', *hijos, eje=(180, 207), quieta=1, corta=False, reposo=None, azar=None, **mov):
        assert not mov.keys()-{'x', 'y', 'giro', 'sx', 'sy', 've'}, mov
        self.dibujo, self.hijos, self.eje, self.quieta, self.corta, self.reposo, self.azar, self.mov = dibujo, hijos, eje, quieta, corta, reposo, azar, mov
def grupo(*hijos, **mov): return Pieza('', *hijos, **mov)
def foto(piezas, f, azar=()):
    """Las piezas en el momento ``f``, como un dibujo: los cuadros de un estado hecho a mano. ``azar``: adónde mira cada pieza que va por libre, de -1 a 1."""
    sitios = iter(azar)
    def una(p):
        v = lambda k, d=0: p.mov[k](f) if callable(p.mov.get(k)) else p.mov.get(k, d)
        x, y, ve = v('x'), v('y'), v('ve', 1); a, b = p.eje
        if p.azar: m, n = next(sitios, (0, 0)); x += m*p.azar[0]; y += n*p.azar[1]
        d = p.dibujo+''.join(una(h) for h in p.hijos if h)
        if ve < (.5 if p.corta else .03): return ''
        d = G(f'translate({x+a:.1f} {y+b:.1f}) rotate({v("giro"):.1f}) scale({v("sx", 1):.3f} {v("sy", 1):.3f}) translate({-a:g} {-b:g})', d)
        return d if p.corta or ve > .97 else f'<g opacity="{ve:.2f}">{d}</g>'
    return ''.join(una(p) for p in piezas if p)
def onda(f, vueltas=1, fase=0): return math.sin(math.tau*(f*vueltas+fase))
def suave(t): t = max(0, min(1, t)); return t*t*(3-2*t)
def tramo(*puntos):
    """Función de ``f`` que pasa por (cuándo, valor) con arranque y frenada suaves: tramo((0, 0), (.3, 8), (1, 0))."""
    def v(f):
        for (a, p), (b, q) in zip(puntos, puntos[1:]):
            if f <= b: return p+(q-p)*suave((f-a)/(b-a) if b > a else 1)
        return puntos[-1][1]
    return v
def curva(*puntos):
    """Como ``tramo``, pero sin pararse en cada punto: para lo que vuela."""
    def v(f):
        n = len(puntos); i = next((k for k in range(n-1) if f <= puntos[k+1][0]), n-2); (a, p), (b, q) = puntos[i], puntos[i+1]
        m = lambda k: 0 if k in (0, n-1) else (puntos[k+1][1]-puntos[k-1][1])/(puntos[k+1][0]-puntos[k-1][0])
        h = b-a; t = max(0, min(1, (f-a)/h)); return (2*t**3-3*t*t+1)*p+(t**3-2*t*t+t)*h*m(i)+(3*t*t-2*t**3)*q+(t**3-t*t)*h*m(i+1)
    return v
def entre(*ratos, si=1, no=0): return lambda f: si if any(a <= f < b for a, b in ratos) else no
def _matriz(t):
    """translate/scale/rotate de un ``transform`` -> (escala, función que lleva un punto fuera del marco)."""
    e, x, y = 1, 0, 0
    for n, v in re.findall(r'(\w+)\(([^)]*)\)', t):
        v = [float(q) for q in re.split(r'[ ,]+', v.strip())]
        if n == 'translate': x += e*v[0]; y += e*(v[1] if len(v) > 1 else 0)
        elif n == 'scale' and len(set(v)) == 1: e *= v[0]
        else: raise ValueError(f'marco con {n}: las piezas solo entienden mover y escalar')
    return e, lambda a, b: (e*a+x, e*b+y)
def escena(gato, piezas, ms, pasos, suave=0, golpes=0, una=0):
    """({archivo: svg}, json) de un estado. ``pasos``: muestras por vuelta, la barra une una con otra; ``suave``: los ms que
    tarda en salir del reposo y en volver; ``golpes``: los de música que dura una vuelta (pares), que entonces sigue el
    pulso y ``ms`` solo vale si no se conoce; ``una``: no es un bucle, y al acabar se queda en el final. Cada SVG se recorta a su dibujo, así que puede empezar fuera del lienzo."""
    import numpy as np
    _qt(); escala, punto = _matriz(gato.marco); svgs, vistos = {}, {}
    def recorte(d):
        if d in vistos: return vistos[d]
        M = 360; hoja = lambda x, y, w, h: (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}">{gato.defs if "url(#" in d else ""}'
            f'<g{f""" transform="{gato.marco}\"""" if gato.marco else ""} stroke-linejoin="round" stroke-linecap="round">{d}</g></svg>\n')
        im = _imagen(hoja(-M, -M, W+2*M, W+2*M), (W+2*M)//2); b = im.constBits(); b.setsize(im.sizeInBytes()); t = np.frombuffer(b, np.uint8).reshape(im.height(), im.width(), 4)[..., 3] > 0
        ys, xs = np.nonzero(t.any(axis=1))[0], np.nonzero(t.any(axis=0))[0]; assert len(xs), 'pieza vacía'
        x, y, x2, y2 = (int(q)*2-M+r for q, r in ((xs[0], -4), (ys[0], -4), (xs[-1], 6), (ys[-1], 6)))
        n = f'{len(svgs)+1}.svg'; svgs[n] = hoja(x, y, x2-x, y2-y); vistos[d] = (n, [x, y, x2-x, y2-y]); return vistos[d]
    def nodo(p):
        r = {}
        if p.dibujo: r['svg'], r['caja'] = recorte(p.dibujo)
        if p.hijos: r['hijos'] = [nodo(h) for h in p.hijos if h]
        if not p.quieta: r['quieta'] = 0
        if p.corta: r['corta'] = 1
        if p.azar: r['azar'] = [round(v*escala, 2) for v in p.azar]; r['x'] = r['y'] = 0
        for k, v in p.mov.items():
            m = escala if k in 'xy' else 1; assert not isinstance(v, list) or len(v) == pasos+1; v = [round(q*m, 3) for q in (v if isinstance(v, list) else [v(i/pasos) for i in range(pasos+1)])] if callable(v) or isinstance(v, list) else round(v*m, 3)
            r[k] = v[0] if isinstance(v, list) and len(set(v)) == 1 else v
        if p.reposo is not None: r['reposo'] = {k: round(v*(escala if k in 'xy' else 1), 3) for k, v in p.reposo.items()}
        if any(k in {**r, **(p.reposo or {})} for k in ('giro', 'sx', 'sy')) or not p.quieta: r['eje'] = [round(q, 2) for q in punto(*p.eje)]
        return r
    datos = {'ms': ms, 'suave': suave, **({'golpes': golpes} if golpes else {}), **({'una': 1} if una else {}), 'piezas': [nodo(p) for p in piezas if p]}
    return svgs, json.dumps(datos, separators=(',', ':'))+'\n'

MUCHAS = 80                             # piezas en una escena: montarla es ~1 ms por dibujo y cada paso ~10 µs por pieza a la vista
def cuantas(l): return sum(1+cuantas(p.hijos) for p in l if p)
def mueve(gato, estado, cuadros, reposo, ms=0, pasos=0, fino=1, **op):
    """Un estado hecho piezas a partir de sus propios cuadros (``anima.py``). ``cuadros`` y ``reposo``: funciones que los dibujan.
    ``fino``: poses por cuadro, si el estado usa ``vuelta``; ``quieto``, ``corre`` y ``tolera``, los de ``anima``."""
    global FINO, SUELTO
    FINO, SUELTO = fino, True
    try: r = None if estado == 'saludar' else reposo(); l = cuadros()        # el saludo no sale del reposo ni vuelve a él
    finally: FINO, SUELTO = 1, False
    n = len(l)//fino; una = estado in ('idle', 'caricia'); entrada = estado == 'saludar' and n > 7     # un saludo largo cuenta algo; uno corto es un vaivén
    if una: l = [r]+([l[k] for k in sorted(l) if k > 1] if isinstance(l, dict) else l)+[r]; n = len(l)-1
    ms = ms or n*{'idle': 500, 'pensar': 500, 'caricia': 400, 'caminar': 120, 'bailar': 340, 'saludar': 280}[estado]
    pasos = pasos or {'caminar': 6, 'bailar': 12, 'caricia': 18}.get(estado, 14)*n; op = {'corre': estado == 'caminar' or fino > 1} | op
    op = {'tolera': (5, 7, 10)} | op            # si salen demasiadas piezas, menos dibujos por forma
    p = anima.piezas(l, Pieza, pasos=pasos, bucle=not (una or entrada), reposo=None if estado == 'caminar' else r, vale=lambda p: cuantas(p) <= MUCHAS, **op)
    return p, ms, pasos, 350 if estado in ('pensar', 'bailar') else 0, n//2 if estado == 'bailar' else 0, int(entrada)

def escribe_escena(gato, carpeta, estado, l):
    assert estado in FLUIDOS, estado
    d = Path(carpeta)/'fluido'/estado; d.mkdir(parents=True, exist_ok=True); svgs, datos = escena(gato, *l)
    if gato.traje:                                                          # lo que no cambia con la ropa, de la carpeta de la mascota
        de = {f.read_text(): f'../../../../fluido/{estado}/{f.name}' for f in (Path(carpeta)/'../../fluido'/estado).glob('*.svg')}
        datos = re.sub(r'"svg":"([^"]+)"', lambda m: f'"svg":"{de.get(svgs[m[1]], m[1])}"', datos); svgs = {n: svg for n, svg in svgs.items() if svg not in de}
    for f in d.glob('*.svg'):
        if f.name not in svgs: f.unlink()
    for n, svg in svgs.items(): (d/n).write_text(svg)
    (d/'escena.json').write_text(datos)
def escribe_fluido(carpeta, F, reposo, camina, defs, marco=''):
    """Para los gatos que no son un ``Gato`` (alien, explorador): los cuadros ya hechos, en ``F``."""
    from types import SimpleNamespace
    g = SimpleNamespace(defs=defs, marco=marco, traje='')
    for e in FLUIDOS:
        if e != 'caminar' and e not in F: continue
        l = camina if e == 'caminar' else F[e]; l = l[1:] if e == 'idle' and isinstance(l, list) else l
        escribe_escena(g, carpeta, e, mueve(g, e, lambda: l, lambda: reposo))

# ---- reutilizar los dibujos originales
class Original:
    """Las piezas de un SVG original, por número (``gatolib.py piezas`` los enseña).

    o('0-5 7')   hijos 0 a 5 y 7 del grupo principal
    o('14.0-6')  hijos 0 a 6 del hijo 14, sin el transform del 14 (ese lo da o.t('14'))
    """
    def __init__(self, ruta):
        ET.register_namespace('', 'http://www.w3.org/2000/svg')
        raiz = ET.parse(ruta).getroot()
        defs = raiz.find('{*}defs')
        self.defs = self._texto(defs) if defs is not None else ''
        hijos = [e for e in raiz if e is not defs]
        self.raiz, self.marco = hijos, ''
        while len(self.raiz) == 1 and self.raiz[0].tag.endswith('}g'):     # el grupo que lo envuelve todo
            self.marco += ' ' + self.raiz[0].get('transform', '')
            self.raiz = list(self.raiz[0])
        self.marco = self.marco.strip()
    @staticmethod
    def _texto(e): return re.sub(r'\s*xmlns(:\w+)?="[^"]*"', '', ET.tostring(e, encoding='unicode')).strip()
    def t(self, que):
        e = self
        for n in que.split('.'): e = (e.raiz if e is self else list(e))[int(n)]
        return e.get('transform', '')
    def __call__(self, que):
        r = []
        for q in que.split():
            *camino, ultimo = q.split('.')
            lista = self.raiz
            for n in camino: lista = list(lista[int(n)])
            a, _, b = ultimo.partition('-')
            r += lista[int(a):int(b or a)+1]
        return ''.join(map(self._texto, r))

# ---- un gato
class Gato:
    """Piezas que define cada gato (devuelven SVG). ``lado`` es -1 izquierda, 1 derecha.

    ojos: calma, abierto, grande, feliz, cerrado      bocas: w, feliz, abierta, o
    """
    original = None                     # Path de su carpeta en assets, si se quiere usar Original
    defs = ''
    marco = 'translate(180 207) scale(.94) translate(-180 -207)'   # el del dibujo original
    cx = 180                            # centro del cuerpo en las coordenadas de dentro del marco
    borde, color1, color2 = '#0E1430', '#FFE07A', '#7FF0FF'
    alza = 86                           # cuánto sube la palma sobre la pata apoyada
    inclina = 3.5                       # grados que se ladea el cuerpo hacia la pata que golpea
    cae = None                          # al armarse la barra: True cae ya saludando, False su saludo es la entrada; None: cae si el saludo tiene menos de 8 cuadros
    espera = None                       # cuántas veces más que los demás tarda en empezar su ``idle``
    cambia = None                       # 'caricia': pasa a su otra forma al acariciarlo, y no al descansar
    suyos = None                        # de quien son dos que se turnan (``cambio``): los estados que hace el otro
    transicion = None                   # cuántos cuadros tiene ``transformar``, si no son 3
    prisa = None                        # cuántas veces más deprisa que los demás cruza la barra
    trajes = ()                         # su armario: nombres de la ropa que se va poniendo, una por reposo; su ``idle`` empieza con ``traje`` y acaba con la siguiente
    traje = ''                          # la que lleva ahora; '' es sin nada, la primera
    recorre = 1                         # cuánto suben las patas al teclear, respecto a lo normal
    enteras = None                      # True: cada pata es un personaje entero, con su cara; entonces ``voces`` da {'izquierda-1': svg…}, las de ``hablando``

    def cola(self, v): return ''                                    # v de -1 a 1: hacia dónde va
    def cuerpo(self): return ''
    def cabeza(self, ojo, boca, mira, rubor): raise NotImplementedError
    def apoyada(self, lado, alza=0): raise NotImplementedError
    def palma(self, lado, alza, giro): raise NotImplementedError     # pata levantada enseñando la palma
    def detras(self, **p): return ''                                # entre el cuerpo y la cabeza
    def delante(self, **p): return ''                               # entre la cabeza y las patas

    # ---- teclear por capas; casi siempre basta con cambiar ``caras``
    def caras(self):
        """El cuerpo sin patas, escribiendo normal y cuando coge ritmo."""
        return self.figura(ojo='abierto', boca='feliz', mira=(0, 6), izq=None, der=None), self.figura(ojo='grande', boca='abierta', mira=(0, 6), izq=None, der=None)
    def arriba(self, lado): return self.palma(lado, 100, 0)         # con brazo de sobra: ha de acabar bajo el suelo
    def patas(self): return capas_patas(lambda *c: self.svg(*c, top=0, bajo=BAJO), *self.caras(), self.apoyada, self.arriba)

    # ---- hablar: el cuerpo sin patas, que las pone la barra (CatPaws.qml) y así sigue tecleando
    def hablando(self):
        """El 1, callado (igual que en reposo); luego, sílabas en cualquier orden; el último, el énfasis. El rebote lo pone la barra."""
        q = lambda ojo, boca, **p: self.figura(ojo=ojo, boca=boca, izq=None, der=None, **p)
        return self.dichos(q('calma', 'w'), q('calma', 'o', giro=-2), q('calma', 'abierta', giro=2), q('calma', 'feliz', giro=-1), q('feliz', 'abierta', giro=5, y=-8, rubor=True))
    def dichos(self, *cuerpos): return [self.svg(c, bajo=BAJO) for c in cuerpos]

    # ---- montaje
    def svg(self, *c, top=TOP, bajo=0):
        """``bajo``: lienzo que sobra bajo el suelo, para lo que se mueve solo y no debe verse cortado."""
        t = f'translate(0 {top}) {self.marco}' if top else self.marco; alto = SUELO+top+bajo
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{alto}" viewBox="0 0 {W} {alto}">{self.defs}'
                f'<g transform="{t}" stroke-linejoin="round" stroke-linecap="round">' + ''.join(c) + '</g></svg>\n')
    def figura(self, ojo='calma', boca='w', mira=(0, 0), giro=0, x=0, y=0, izq=0, der=0, cola=0, rubor=False, **p):
        """El gato entero. ``izq``/``der``: número = pata apoyada, subida eso; (alza, giro) = palma; None = sin pata."""
        cola = "" if cola is None else self.cola(cola); pata = lambda lado, v: '' if v is None else self.palma(lado, *v) if isinstance(v, tuple) else self.apoyada(lado, v)
        cab = G(f'translate({x} {y}) rotate({giro} {self.cx} 200)' if x or y or giro else '', self.cabeza(ojo, boca, mira, rubor))
        return (cola + G(f'translate({x*.6:.1f} {max(0, y)})' if x or y else '', self.cuerpo()) +
                self.detras(x=x, y=y, giro=giro, **p) + cab + self.delante(x=x, y=y, giro=giro, **p) + pata(-1, izq) + pata(1, der))
    def cuadro(self, *encima, atras='', top=TOP, **p): return self.svg(atras, self.figura(**p), *encima, top=top)

    # ---- por piezas: {estado: (piezas, ms de una vuelta, muestras, ms de entrada y salida, golpes de música)}; los que falten van por cuadros
    movido = {}                         # {estado: opciones de ``mueve`` que cambian}; None = ese estado, por cuadros
    def reposo(self): return self.figura()          # el dibujo de idle/1, con las piezas de los demás cuadros
    def fluido(self): return {e: self.de_cuadros(e) for e in FLUIDOS if hasattr(self, e) and self.movido.get(e, {}) is not None}
    def de_cuadros(self, estado): return mueve(self, estado, lambda: getattr(self, estado)(), lambda: self.svg(self.reposo()), **self.movido.get(estado, {}))

    # ---- coreografías de serie: lista de cuadros, o {número: cuadro}
    def idle(self):                     # el 1 es el original, por eso va en el lienzo de 207
        q = lambda **p: self.cuadro(top=0, **p)
        return {2: q(ojo='abierto', mira=(-7, 0), cola=.5), 3: q(ojo='abierto', mira=(7, 0), cola=1), 4: q(ojo='cerrado', cola=.3)}
    def saludar(self):
        a = self.alza; q = lambda g, **p: self.cuadro(izq=(a, g), giro=(g-5)/6, cola=(g-5)/12, **p)
        return [q(-7, ojo='grande'), q(17, ojo='feliz', boca='abierta', rubor=True), q(-7, ojo='feliz', boca='abierta', rubor=True), q(17, ojo='feliz', boca='abierta', rubor=True)]
    def despedir(self):                 # dice adiós y se esconde bajo la barra; se queda en el último
        a = self.alza; q = lambda baja, g, **p: self.svg(G(f'translate(0 {baja})', self.figura(izq=(a, g), **p)))
        return [q(0, -7, ojo='abierto'), q(0, 17, ojo='feliz', boca='abierta'), q(0, -7, ojo='feliz', boca='abierta'), q(45, 14, ojo='calma'), q(100, -10, ojo='cerrado'), q(150, 10, ojo='cerrado')]
    def pensar(self):                   # bucle: tres puntos en ola que sigue con la mirada; nunca «da con ello»
        def q(i):
            pts = ''.join(C(self.cx+dx, -34-(14 if j == i % 3 else 0), *((14, 14) if j == i % 3 else (9, 9)), self.color1 if j == i % 3 or SUELTO else self.color2, self.borde, 6) for j, dx in enumerate((-46, 0, 46)))
            return self.cuadro(pts, ojo='cerrado' if i == 4 else 'abierto', mira=((i % 3-1)*7, -8), giro=(-3, 0, 3)[i % 3], der=8*(i % 2), cola=(-1, 0, 1)[i % 3])
        return [q(i) for i in range(6)]
    def caricia(self):
        c = lambda *h: ''.join(corazon(*q, borde=self.borde) for q in h); q = lambda g, h: self.cuadro(h, ojo='feliz', boca='feliz', rubor=True, giro=g*1.6, x=g*1.5, y=3, cola=g/3)
        return [q(-3, c((36, 104, 1))), q(3, c((28, 62, 1.25), (322, 24, .9))), q(-3, c((36, 10, 1.4), (316, -12, 1.15))), q(3, c((44, -30, 1.1), (304, -40, 1.2)))]
    def caminar(self):                  # de frente, a pasitos; de cuerpo entero queda mejor
        return [self.cuadro(ojo='abierto', x=d*5, y=y, giro=d*2.5, izq=22 if d > 0 else 0, der=22 if d < 0 else 0, cola=d) for d, y in ((-1, 0), (0, 7), (1, 0), (0, 7))]
    def transformar(self):              # los 3 cuadros de reposo a caminar; al parar se ven al revés
        return [self.cuadro(ojo='cerrado', y=12), self.cuadro(ojo='abierto', y=-10, izq=16, der=16), self.svg(aplasta(1.08, .84, dentro(self.caminar()[0])))]
    def bailar(self):                   # dos cuadros por golpe: arriba (par) y agachado (impar)
        r = []
        for i in range(4):
            d = (-1, 0, 1, 0)[i]; a = (self.alza+16, d*6)
            r.append(self.cuadro('' if not d else nota(20 if d > 0 else 318, 4, self.color1 if d > 0 else self.color2, self.borde),
                ojo='feliz' if d else 'abierto', boca='abierta' if d else 'feliz', rubor=True, x=d*10, y=0 if d else 9, giro=d*7, izq=a if d < 0 else 0, der=a if d > 0 else 0, cola=-d))
        return r

    def escribir(self, carpeta, solo=()):
        """No toca los originales: idle/1 y teclear, salvo que el gato los genere."""
        if not solo or 'patas' in solo:
            d = Path(carpeta)/'patas'; d.mkdir(parents=True, exist_ok=True)
            escribe_capas(d, self.patas())
            propios = {n: getattr(self, n) for n in ('inclina', 'recorre', 'enteras') if getattr(self, n) != getattr(Gato, n)}
            if propios: (d/'ajustes.json').write_text(json.dumps(propios)+'\n')
            else: (d/'ajustes.json').unlink(missing_ok=True)
        if hasattr(self, 'otra_patas') and (not solo or 'patas' in solo):      # las manos con las que aplaude su otra forma
            d = Path(carpeta)/'otra_patas'; d.mkdir(parents=True, exist_ok=True); l, ajustes = self.otra_patas()
            escribe_capas(d, l)
            if ajustes: (d/'ajustes.json').write_text(json.dumps(ajustes)+'\n')
            else: (d/'ajustes.json').unlink(missing_ok=True)
        if not solo or 'fluido' in solo:
            for e, l in self.fluido().items(): escribe_escena(self, carpeta, e, l)
        for e in ESTADOS:
            if not hasattr(self, e) or solo and e not in solo: continue
            cuadros = getattr(self, e)()
            if e == 'caminar':
                paso = self.transformar(); assert len(paso) == (self.transicion or 3), 'transformar() son 3 cuadros, o los de ``transicion``'; cuadros = paso+cuadros
            cuadros = cuadros if isinstance(cuadros, dict) else dict(enumerate(cuadros, 1))
            d = Path(carpeta)/e; d.mkdir(parents=True, exist_ok=True)
            for f in d.glob('*.svg'):                               # cuadros que sobran de otra versión
                if f.stem.isdecimal() and int(f.stem) > max(cuadros): f.unlink()
            for i, s in cuadros.items(): (d/f'{i}.svg').write_text(s)
            if e == 'hablando' and self.enteras:
                for n, s in self.voces().items(): (d/f'{n}.svg').write_text(s)
            if e in AJUSTES:
                propios = {n: getattr(self, n) for n in AJUSTES[e] if getattr(self, n) is not None}
                if propios: (d/'ajustes.json').write_text(json.dumps(propios)+'\n')
                else: (d/'ajustes.json').unlink(missing_ok=True)
        if self.trajes and not self.traje:                          # todo otra vez con cada uno; la última enlaza con la primera
            d = Path(carpeta)/'trajes'; nombres = {t: f'{i:02}_{t}' for i, t in enumerate(self.trajes, 1)}
            for f in d.glob('*'):
                if f.name not in nombres.values(): shutil.rmtree(f)
            for t, n in nombres.items(): g = type(self)(); g.traje = t; g.escribir(d/n, solo)
    @classmethod
    def principal(cls):
        if len(sys.argv) < 2: sys.exit(f'uso: python3 {sys.argv[0]} <carpeta de salida> [estado…]')
        cls().escribir(sys.argv[1], sys.argv[2:])

# ---- herramientas (con Qt, que es quien los pinta en la barra)
def _qt():
    from PyQt6.QtGui import QGuiApplication
    _qt.app = QGuiApplication.instance() or QGuiApplication(['gatolib', '-platform', 'offscreen'])
def _es_png(f): return f.read_bytes()[:4] == b'\x89PNG'     # hay originales que son PNG aunque se llamen .svg
def _imagen(svg, ancho, fondo=None):
    from PyQt6.QtCore import QByteArray, QRectF
    from PyQt6.QtGui import QColor, QImage, QPainter
    from PyQt6.QtSvg import QSvgRenderer
    if isinstance(svg, Path) and _es_png(svg):
        from PyQt6.QtCore import Qt
        return QImage.fromData(svg.read_bytes()).convertToFormat(QImage.Format.Format_ARGB32_Premultiplied).scaledToWidth(ancho, Qt.TransformationMode.SmoothTransformation)
    q = QSvgRenderer(str(svg)) if isinstance(svg, Path) else QSvgRenderer(QByteArray(svg.encode()))
    s = q.defaultSize(); im = QImage(ancho, max(1, round(ancho*s.height()/s.width())), QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(QColor(fondo) if fondo else QColor(0, 0, 0, 0)); p = QPainter(im); q.render(p, QRectF(0, 0, im.width(), im.height())); p.end()
    return im
def _cuadros(carpeta, estados=()):
    for e in ESTADOS:
        l = sorted((f for f in (Path(carpeta)/e).glob('*.svg') if f.stem.isdecimal()), key=lambda f: int(f.stem))
        if l and (not estados or e in estados): yield e, l
def vista(carpeta, salida, *estados):
    """Cada estado en grande y, a la derecha, al tamaño de la barra sobre oscuro y claro."""
    from PyQt6.QtGui import QColor, QImage, QPainter
    _qt(); G_, M = 230, 51; filas = list(_cuadros(carpeta, estados)); n = max(len(l) for _, l in filas); alto = 178; franja = n*(M+4)+12
    im = QImage(n*G_+franja, len(filas)*alto, QImage.Format.Format_RGB32); im.fill(QColor('#1b1b26')); p = QPainter(im)
    for r, (e, l) in enumerate(filas):
        y = r*alto; p.fillRect(n*G_, y+alto//2, franja, alto//2, QColor('#e8e8ee'))
        for c, f in enumerate(l):
            for ancho, x, base in ((G_, c*G_, y+alto-4), (M, n*G_+6+c*(M+4), y+alto//2-8), (M, n*G_+6+c*(M+4), y+alto-8)):
                d = _imagen(f, ancho); suelo = d.height()-ancho*BAJO/W if e in ('teclear', 'hablando', 'otra_hablando') else d.height()      # lo que baja del suelo no se ve en la barra
                p.save(); p.setClipRect(int(x), y, ancho, int(base-y)); p.drawImage(int(x), round(base-suelo), d)
                for l in sorted(f.parent.glob(f'*-{f.stem}.svg'), reverse=True): p.drawImage(int(x), round(base-suelo), _imagen(l, ancho))      # quien habla son las patas
                p.restore()
        p.setPen(QColor('#fff')); p.drawText(6, y+14, e); p.setPen(QColor('#444')); p.drawLine(0, y, im.width(), y)
    p.end(); im.save(str(salida))
def patas(*args):
    """Una fila por gato: reposo, y las patas a varias alturas con la cara normal y la de ritmo; a la derecha, a 51 px."""
    from PyQt6.QtCore import QRectF
    from PyQt6.QtGui import QColor, QImage, QPainter
    from PyQt6.QtSvg import QSvgRenderer
    _qt(); *gatos, salida = args; G_, A, M = 236, 190, 51
    casos = [None, ('cuerpo', 0, 0), ('cuerpo', .1, .9), ('cuerpo', .42, .9), ('cuerpo', .9, .9), ('cuerpo', .9, 0), ('frenesi', 1.25, 0), ('frenesi', 0, 1.25)]
    im = QImage(len(casos)*G_+4*(M+6), len(gatos)*A, QImage.Format.Format_RGB32); im.fill(QColor('#1b1b26')); p = QPainter(im); p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    for j, g in enumerate(map(Path, gatos)):
        d = g/'patas'; R = {f.stem: QSvgRenderer(str(f)) for f in d.glob('*.svg')}; aj = d/'ajustes.json'; aj = json.loads(aj.read_text()) if aj.exists() else {}; inc, rec = aj.get('inclina', Gato.inclina), aj.get('recorre', Gato.recorre)
        def pinta(caso, x, base, w):
            p.save(); p.setClipRect(QRectF(x, j*A, w, base-j*A)); k = w/W
            if not caso: f = _imagen(g/'idle/1.svg', w); p.drawImage(int(x), round(base-f.height()), f)
            else:
                cara, i, r = caso; caja = lambda n: (lambda s: QRectF(-w/2, -(s.height()/s.width()*w-BAJO*k), w, s.height()/s.width()*w))(R[n].defaultSize()); aplana = max(0, 1-i, 1-r) if min(i, r) == 0 and i != r else 0
                p.translate(x+w/2, base); p.save(); p.rotate(inc*((r == 0)-(i == 0))); p.scale(1+.02*aplana, 1-.05*min(2, inc/3.5)*aplana); R[cara].render(p, caja(cara)); p.restore()
                for l, n, h in ((-1, 'izquierda', i), (1, 'derecha', r)): h *= rec; i = min(round(h/PASO), sum(c.startswith(n) for c in R)-1); n += f'-{i}'*(i > 0); h -= i*PASO; p.save(); p.translate(l*h*FUERA*k, -h*SUBE*k); R[n].render(p, caja(n)); p.restore()
            p.restore()
        for i, caso in enumerate(casos): pinta(caso, i*G_, j*A+A-6, G_-8)
        for i, caso in enumerate([casos[q] for q in (0, 1, 4, 3, 5, 6, 7, 1)]): pinta(caso, len(casos)*G_+(i % 4)*(M+6), j*A+(i//4+1)*A//2-6, M)
        p.setPen(QColor('#fff')); p.drawText(6, j*A+14, g.name)
    p.end(); im.save(str(salida))
def fluido(carpeta, salida, *estados):
    """Lo pinta el mismo QML de la barra. Una fila por estado y, debajo, lo mismo a 51 px sobre oscuro y claro."""
    from PyQt6.QtCore import QObject, QUrl
    from PyQt6.QtGui import QColor, QImage, QPainter
    from PyQt6.QtQuick import QQuickView
    import os
    os.environ['QT_QUICK_BACKEND'] = 'software'; _qt(); N, G_, A = 16, 180, 215; qml = Path(__file__).parents[1]/'shell/qt/qml/bar/CatRig.qml'
    filas = [e for e in FLUIDOS if (carpeta/'fluido'/e/'escena.json').exists() and (not estados or e in estados)]
    im = QImage(N//2*G_, len(filas)*2*A, QImage.Format.Format_RGB32); im.fill(QColor('#1b1b26')); p = QPainter(im)
    for j, e in enumerate(filas):
        for ancho in (G_, 51):
            v = QQuickView(); v.setColor(QColor(0, 0, 0, 0)); v.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView); v.resize(ancho, round(ancho*.76)); v.setSource(QUrl.fromLocalFile(str(qml))); r = v.rootObject(); assert r, v.errors()
            r.setProperty('drawnSize', ancho); d = carpeta/'fluido'/e; r.setProperty('folder', QUrl.fromLocalFile(str(d))); r.setProperty('scene', (d/'escena.json').read_text()); v.show()
            for i in range(N):
                r.pose(i/N, 1); _qt.app.processEvents(); c = v.grabWindow(); x, y = i % (N//2)*G_, j*2*A+i//(N//2)*A
                if ancho == G_: p.drawImage(x, y+16, c)
                else: p.fillRect(x+90, y+157, 90, 58, QColor('#e8e8ee')); p.drawImage(x+20, y+165, c); p.drawImage(x+110, y+165, c)
        p.setPen(QColor('#fff')); p.drawText(4, j*2*A+13, e)
    p.end(); im.save(str(salida))
def piezas(svg, salida):
    from PyQt6.QtGui import QColor, QImage, QPainter
    _qt(); o = Original(svg); base = Gato(); base.defs, base.marco = o.defs, o.marco; l = []
    for i, e in enumerate(o.raiz):
        l.append((str(i), e))
        if len(e): l += [(f'{i}.{j}', h) for j, h in enumerate(e)]
    A, H, cols = 180, 130, 8; im = QImage(cols*A, -(-len(l)//cols)*H, QImage.Format.Format_RGB32); im.fill(QColor('#6a7080')); p = QPainter(im)
    for k, (n, e) in enumerate(l):
        t = o.raiz[int(n.split('.')[0])].get('transform', '') if '.' in n else ''
        x, y = k % cols*A, k//cols*H; p.drawImage(x, y+20, _imagen(base.svg(G(t, o._texto(e)), top=0), A)); p.setPen(QColor('#fff')); p.drawText(x+6, y+16, n)
        print(n, e.tag.split('}')[-1], e.get('transform') or (e.get('d') or '')[:60], e.get('fill') or '', e.get('stroke') or '')
    p.end(); im.save(str(salida)); print('marco =', repr(o.marco))
def revisar(carpeta):
    """Avisos que a ojo se escapan. Devuelve cuántos hay."""
    import time
    import numpy as np
    _qt(); avisos = []; total = 0
    def tinta(f, w):
        im = _imagen(f, w); b = im.constBits(); b.setsize(im.sizeInBytes()); return np.frombuffer(b, np.uint8).reshape(im.height(), w, 4).astype(int)
    for e, l in _cuadros(carpeta):
        antes = None; t0 = time.perf_counter(); medidas = set()
        for f in l:
            if _es_png(f): continue
            n = f'{e}/{f.stem}'; s = f.read_text(); total += len(s); a = tinta(f, W); alfa = a[..., 3]; medidas.add(a.shape[:2])
            for lado, v in (('izquierda', alfa[:, 0]), ('derecha', alfa[:, -1]), ('arriba', alfa[0])):
                if (v > 60).sum() > 3: avisos.append(f'{n}: recortado por {lado}')
            if m := set(re.findall(r'<(filter|mask|clipPath|style|foreignObject|image)\b', s)): avisos.append(f'{n}: Qt puede no pintar {sorted(m)}')
            chico = tinta(f, 51)
            if antes is not None and antes.shape == chico.shape and (d := np.abs(chico-antes).mean()) < 2: avisos.append(f'{n}: a 51 px casi no cambia respecto al anterior ({d:.1f})')
            antes = chico
        if len({m for m in medidas} - ({(SUELO, W)} if e == 'idle' else set())) > 1: avisos.append(f'{e}: lienzos distintos {sorted(medidas)}')
        print(f'{e}: {len(l)} cuadros, {(time.perf_counter()-t0)*1000/len(l):.0f} ms cada uno al revisar')
    if faltan := [n for n in CAPAS if not (Path(carpeta)/'patas'/f'{n}.svg').exists()]: avisos.append(f'patas: faltan {faltan}; tecleará con dos cuadros')
    print(f'{total//1024} KB en total'); print('\n'.join(avisos) or 'sin avisos'); return len(avisos)

if __name__ == '__main__':
    orden = {'piezas': piezas, 'vista': vista, 'patas': patas, 'fluido': fluido, 'revisar': revisar}.get(sys.argv[1] if len(sys.argv) > 1 else '')
    if not orden or len(sys.argv) < 3: sys.exit(__doc__)
    orden(Path(sys.argv[2]), *sys.argv[3:])
