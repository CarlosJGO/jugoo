"""De cuadros a piezas: el movimiento de los estados que no se dibujan pieza a pieza.

Los cuadros de un estado son poses. Aquí se emparejan sus trazos de una pose a otra y sale una lista de ``Pieza``
(``gatolib.escena``) que va de pose en pose sin saltos:

- un grupo que cambia de ``transform`` se mueve, gira o se escala;
- un trazo que cambia de puntos se mueve lo que se pueda y, si se deforma, se cambia por otro dibujo a medio camino;
- lo que está en unas poses y en otras no (ojos, bocas) cambia de golpe; lo pequeño que flota aparece y se va.

Una unidad del lienzo son 0,14 px en la barra: ``TOLERA`` es lo que puede fallar un punto sin que se note.
"""
import math, re
import xml.etree.ElementTree as ET
from functools import lru_cache
import numpy as np

TOLERA = 5
SALE = 155              # lo que baja una pata para esconderse bajo la barra
LEJOS = 120             # más que esto entre dos poses no es el mismo adorno: uno se va y sale otro
_NUM = re.compile(r'-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?')
_GEO = {'path': ('d',), 'ellipse': ('cx', 'cy', 'rx', 'ry'), 'circle': ('cx', 'cy', 'r')}
_ARGS = dict(M=2, L=2, H=1, V=1, C=6, S=4, Q=4, T=2, A=7, Z=0)

# ---- el dibujo, en árbol
class Nodo:
    __slots__ = ('tag', 'attrs', 'hijos', 'texto', 'clave', 'nums', 'orden', 'mat', 'ops', 'hojas', '_puntos')
    def __init__(self, e, con_t=True):
        self.tag = e.tag.split('}')[-1]; self.attrs = dict(e.attrib); self._puntos = None; t = self.attrs.pop('transform', '') if con_t else ''
        if self.tag != 'g' and t:                                   # un trazo con transform: como si fuera un grupo
            e = ET.fromstring(ET.tostring(e)); del e.attrib['transform']; g = Nodo(e); self.tag, self.attrs, self.hijos = 'g', {}, [g]
        else: self.hijos = [Nodo(h) for h in e] if self.tag == 'g' else []
        self.nums = self.orden = None; self.ops = _ops(t); self.mat = _matriz(self.ops); self.hojas = sum(h.hojas for h in self.hijos) or 1
        resto = {k: v for k, v in self.attrs.items() if k not in _GEO.get(self.tag, ())}
        a = lambda d: ''.join(f' {k}="{v}"' for k, v in d.items())
        if self.tag == 'g':
            self.clave = ('g', a(resto)); self.texto = f'<g{a(resto)}' + (f' transform="{t}"' if t else '') + '>' + ''.join(h.texto for h in self.hijos) + '</g>'
        elif self.tag == 'path':
            self.orden, self.nums = _trazo(self.attrs['d']); self.clave = ('path', a({k: v for k, v in resto.items() if k != 'stroke-width'}), self.orden); self.texto = f'<path{a(self.attrs)}/>'
        elif self.tag in _GEO:
            self.nums = np.array([float(self.attrs[k]) for k in _GEO[self.tag]]); self.nums = self.nums if self.tag == 'ellipse' else np.append(self.nums, self.nums[2])
            self.clave = ('ellipse', a({k: v for k, v in resto.items() if k != 'stroke-width'})); self.texto = f'<{self.tag}{a(self.attrs)}/>'
        else: self.texto = re.sub(r'\s*xmlns(:\w+)?="[^"]*"', '', ET.tostring(e, encoding='unicode')).strip(); self.clave = (self.tag, self.texto)
    def puntos(self):
        """Los puntos del dibujo, vistos desde fuera de él."""
        if self._puntos is None:
            if self.hijos: p = np.vstack([h.puntos() for h in self.hijos])
            elif self.nums is not None: p = _abs(self.orden, self.nums) if self.tag == 'path' else _elipse(self.nums)
            else: p = np.zeros((1, 2))
            self._puntos = p@self.mat[:2, :2].T+self.mat[:2, 2]
        return self._puntos
    def con(self, nums):
        """El mismo trazo con otros números."""
        at = dict(self.attrs)
        if self.tag == 'path':
            d = ''; it = iter(nums); o = iter(self.orden)
            for c in o:
                if c in 'Aa': a = [f'{next(it):.1f}' for _ in range(3)]; b = [next(o), next(o)]; d += c+' '.join(a+b+[f'{next(it):.1f}' for _ in range(2)])
                else: d += c+' '.join(f'{next(it):.1f}' for _ in range(_ARGS[c.upper()]))
            at['d'] = d
        else: at |= dict(zip(('cx', 'cy', 'rx', 'ry'), (f'{max(0, v) if i > 1 else v:.1f}' for i, v in enumerate(nums)))); at.pop('r', None)
        return f'<{"path" if self.tag == "path" else "ellipse"}'+''.join(f' {k}="{v}"' for k, v in at.items())+'/>'

def _trazo(d):
    """(órdenes, números). Los interruptores de los arcos van con las órdenes: si cambian, es otro dibujo."""
    orden, nums = '', []
    for c, r in re.findall(r'([A-Za-z])([^A-Za-z]*)', re.sub(r'e-\d+', '', d)):
        v = _NUM.findall(r); n = _ARGS[c.upper()]
        if not n: orden += c; continue
        for i in range(0, len(v), n):
            q = v[i:i+n]; k = c if i == 0 or c not in 'Mm' else 'Ll'[c == 'm']
            if k in 'Aa': orden += k+q[3]+q[4]; q = q[:3]+q[5:]
            else: orden += k
            nums += map(float, q)
    return orden, np.array(nums)
def _abs(orden, nums):
    p, x, y, x0, y0, i = [], 0., 0., 0., 0., 0
    for c in orden:
        if c in '01': continue
        C = c.upper(); r = c != C
        if C == 'Z': x, y = x0, y0; continue
        n = 5 if C == 'A' else _ARGS[C]; v = nums[i:i+n]; i += n
        if C == 'H': x = v[0]+(x if r else 0); q = [(x, y)]
        elif C == 'V': y = v[0]+(y if r else 0); q = [(x, y)]
        else:
            v = v[3:] if C == 'A' else v; q = [(v[k]+(x if r else 0), v[k+1]+(y if r else 0)) for k in range(0, len(v), 2)]; x, y = q[-1]
            if C == 'M': x0, y0 = x, y
        p += q
    return np.array(p)
def _elipse(v): return np.array([(v[0]-v[2], v[1]), (v[0]+v[2], v[1]), (v[0], v[1]-v[3]), (v[0], v[1]+v[3])])
@lru_cache(None)
def _ops(t): return tuple((n, tuple(float(v) for v in _NUM.findall(a))) for n, a in re.findall(r'(\w+)\(([^)]*)\)', t))
@lru_cache(None)
def _matriz(ops):
    m = np.eye(3)
    for n, v in ops:
        q = np.eye(3)
        if n == 'translate': q[0, 2], q[1, 2] = v[0], v[1] if len(v) > 1 else 0
        elif n == 'scale': q[0, 0], q[1, 1] = v[0], v[1] if len(v) > 1 else v[0]
        elif n == 'rotate':
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0])); q[:2, :2] = [[c, -s], [s, c]]
            if len(v) > 1: p = np.array(v[1:]); q[:2, 2] = p-q[:2, :2]@p
        elif n == 'matrix': q[:2] = np.array(v).reshape(3, 2).T
        else: raise ValueError(f'transform {n}')
        m = m@q
    return m
def _suelta(m, eje):
    """Matriz -> (x, y, giro, sx, sy) alrededor de ``eje``."""
    a = m[:2, :2]; det = np.linalg.det(a); sx = math.hypot(a[0, 0], a[1, 0]) or 1e-3; sx = -sx if det < 0 else sx
    e = np.array(eje); x, y = a@e+m[:2, 2]-e
    return [x, y, math.degrees(math.atan2(a[1, 0]/sx, a[0, 0]/sx)), sx, det/sx]

# ---- emparejar
@lru_cache(None)
def _parecido(a, b, raiz):
    """Cuánto se parecen, o ``None`` si no son lo mismo en otra pose."""
    if a.texto == b.texto: return 10*a.hojas**.5
    if a.clave != b.clave: return None
    if raiz and max(a.hojas, b.hojas) < 9 and np.linalg.norm(a.puntos().mean(0)-b.puntos().mean(0)) > LEJOS: return None
    if a.tag != 'g': return 4-min(3, np.abs(a.puntos().mean(0)-b.puntos().mean(0)).sum()/60)
    if not a.hijos or not b.hijos: return None
    r = sum(p for *_, p in _pares([[h] for h in a.hijos], b.hijos))/(10*max(sum(h.hojas**.5 for h in a.hijos), sum(h.hojas**.5 for h in b.hijos)))
    return (1+8*r)*min(a.hojas, b.hojas)**.5 if r > .3 else None
def _pares(vistos, nuevos, raiz=False):
    """Programación dinámica: [(i, j, parecido)…] sin cruces. ``vistos``: las poses de cada pieza que ya hay."""
    n, m = len(vistos), len(nuevos); s = np.zeros((n+1, m+1)); q = {}
    for i in range(n-1, -1, -1):
        for j in range(m-1, -1, -1):
            igual = any(v.texto == nuevos[j].texto for v in vistos[i]); p = 10*nuevos[j].hojas**.5 if igual else _parecido(vistos[i][-1], nuevos[j], raiz)
            if p: q[i, j] = p
            s[i, j] = max(s[i+1, j], s[i, j+1], (p+s[i+1, j+1]) if p else 0)
    i = j = 0; r = []
    while i < n and j < m:
        if (i, j) in q and abs(s[i, j]-q[i, j]-s[i+1, j+1]) < 1e-9: r.append((i, j, q[i, j])); i += 1; j += 1
        elif s[i+1, j] >= s[i, j+1]: i += 1
        else: j += 1
    return r
def _pistas(poses, raiz=False):
    """{pose: [nodos]} -> [{pose: nodo}…], una por pieza y en orden de pintado."""
    r = []
    for k, l in poses.items():
        nueva = []; i = 0; j = 0
        for a, b, _ in _pares([list(p.values()) for p in r], l, raiz)+[(len(r), len(l), 0)]:
            nueva += r[i:a]+[{k: h} for h in l[j:b]]
            if a < len(r): r[a][k] = l[b]; nueva.append(r[a])
            i, j = a+1, b+1
        r = nueva
    return r

# ---- el paso de una pose a otra
class Reloj:
    """Las muestras de una vuelta. ``horas``: cuándo está en cada pose (0 a 1); ``quieto``: qué parte del camino a la siguiente
    pasa parado; ``corre``: no se para en ninguna (lo que anda, gira o flota)."""
    def __init__(self, horas, pasos, bucle, quieto=.3, corre=False):
        self.n, self.pasos, self.bucle, self.corre, self.m = len(horas), pasos, bucle, corre, []; h = list(horas)+([1+horas[0]] if bucle else [])
        for j in range(pasos+1):
            f = j/pasos; f = f+1 if f < h[0] else f; k = max(0, min(len(h)-2, next((i for i in range(len(h)-1) if f <= h[i+1]+1e-9), len(h)-2)))
            u = max(0, min(1, (f-h[k])/(h[k+1]-h[k])))
            if not corre: u = max(0, min(1, (u-quieto/2)/(1-quieto))); u = u*u*(3-2*u)
            self.m.append((k, u))
    def llena(self, v):
        """{pose: valor} -> lista con todas; donde falta, el de la pose más cercana."""
        d = lambda a, b: min(abs(a-b), self.n-abs(a-b)) if self.bucle else abs(a-b)
        return [v[k] if k in v else v[min(v, key=lambda q: d(q, k))] for k in range(self.n)]
    def valores(self, l, cierra=None):
        l = np.array(l, float); cierra = np.zeros_like(l[0]) if cierra is None else cierra
        q = (lambda k: l[k % self.n]+(k//self.n)*cierra) if self.bucle else (lambda k: l[max(0, min(self.n-1, k))]); r = []
        for k, u in self.m:
            a, b = q(k), q(k+1)
            if self.corre: m0, m1 = (b-q(k-1))/2, (q(k+2)-a)/2; r.append((2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*m0+(3*u*u-2*u**3)*b+(u**3-u*u)*m1)
            else: r.append(a+(b-a)*u)
        return np.array(r)
    def esta(self, claves, funde=False):
        v = [int(k in claves) for k in range(self.n)]; q = lambda k: v[k % self.n]
        return [q(k)+(q(k+1)-q(k))*u if funde else q(k) if u < .5 else q(k+1) for k, u in self.m]

_vistos = {}
def _encaja(p, q, *o):
    if len(p) > 28: k = np.linspace(0, len(p)-1, 28).astype(int); c = p.mean(0); m = _encaja_(p[k], q[k], *o); return m if abs(c-p[k].mean(0)).max() < .05 else (_a_otro_eje(m[0], p[k].mean(0), c), m[1])
    return _encaja_(p, q, *o)
def _a_otro_eje(m, c, e):
    """El mismo movimiento contado alrededor de ``e`` en vez de ``c``."""
    x, y, g, sx, sy = m; a, b = math.cos(math.radians(g)), math.sin(math.radians(g)); u, v = (e[0]-c[0])*sx, (e[1]-c[1])*sy
    return [x+c[0]-e[0]+a*u-b*v, y+c[1]-e[1]+b*u+a*v, g, sx, sy]
def _encaja_(p, q, gira, lo, hi):
    k = (p.tobytes(), q.tobytes(), gira, lo, hi)
    if k not in _vistos: _vistos[k] = _busca(p, q, gira, lo, hi)
    return _vistos[k]
def _busca(p, q, gira, lo, hi):
    """(x, y, giro, sx, sy) alrededor del centro de ``p`` que mejor lo lleva a ``q``, y lo que falla."""
    n = len(p); c = p.sum(0)/n; d = q.sum(0)/n; a, b = p-c, q-d; mejor = None; pruebas = [(0, 1, 1)]
    if gira:
        g = math.atan2((a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]).sum(), (a*b).sum()); e = math.sqrt((b*b).sum()/max(1e-6, (a*a).sum())); pruebas += [(g, 1, 1), (g, e, e)]
        m = np.linalg.solve(a.T@a+np.eye(2)*max(1, .002*(a*a).sum()), a.T@b+np.array([[math.cos(g), math.sin(g)], [-math.sin(g), math.cos(g)]])*max(1, .002*(a*a).sum())).T
        sx = math.hypot(m[0, 0], m[1, 0]); pruebas.append((math.atan2(m[1, 0], m[0, 0]), sx, np.linalg.det(m)/sx if sx > 1e-3 else 1))
    else:
        w = lambda k: (np.ptp(q[:, k])/np.ptp(p[:, k])) if np.ptp(p[:, k]) > 1e-6 else 1
        pruebas.append((0, w(0), w(1)))
    for g, sx, sy in pruebas:
        sx, sy = min(hi, max(lo, sx)), min(hi, max(lo, sy)); r = np.array([[math.cos(g), -math.sin(g)], [math.sin(g), math.cos(g)]]); f = (a*(sx, sy))@r.T-b; f = math.sqrt((f*f).sum(1).max())
        if mejor is None or f < mejor[1]-.4: mejor = ([*(d-c), math.degrees(g), sx, sy], f)
    return mejor
def _seguido(g):
    """Ángulos sin saltos de 360."""
    r = [g[0]]
    for v in g[1:]: r.append(v+360*round((r[-1]-v)/360))
    return r

def _luz(n): return all(map(_luz, n.hijos)) if n.hijos else n.tag == 'ellipse' and 'url(' in n.attrs.get('fill', '') and 'stroke' not in n.attrs
NOMBRES = ('x', 'y', 'giro', 'sx', 'sy')
class Anima:
    def __init__(self, reloj, Pieza, tolera=TOLERA): self.r, self.Pieza, self.tolera = reloj, Pieza, tolera
    def pieza(self, dibujo, hijos, eje, mov, ve, en_reposo, corta, reposo=None, pts=None):
        """``mov``: matriz de muestras × (x, y, giro, sx, sy); ``reposo``: lo mismo en ``idle/1``."""
        d, base = {}, (0, 0, 0, 1, 1)
        if mov is not None:
            for n, v, b, q in zip(NOMBRES, np.array(mov).T, base, reposo if reposo is not None else base):
                v = np.round(v, 3 if n[0] == 's' else 1)
                if np.ptp(v) > 0 or v[0] != b or reposo is not None and abs(q-b) > .001: d[n] = [float(k) for k in v]
        q = None if reposo is None else {n: round(float(v), 3) for n, v, b in zip(NOMBRES, reposo, base) if abs(v-b) > .001}
        ve = [round(float(v), 2) for v in ve]
        if set(ve) != {1.}: d['ve'] = ve
        if 've' not in d and not en_reposo: d['ve'] = ve
        if 've' not in d: corta = False
        p = self.Pieza(dibujo, *hijos, eje=tuple(round(float(v), 1) for v in eje), quieta=int(en_reposo), corta=corta, reposo=q, **d); p.pts = pts; return p
    def lista(self, poses, raiz=False):
        if raiz: self.cajas = {k: [(h, h.puntos().min(0), h.puntos().max(0)) for h in l if not _luz(h)] for k, l in poses.items()}
        r = []
        for pista in _pistas(poses, raiz): r += self.construye(pista, set(poses)-{'reposo'}, raiz, 'reposo' in poses)
        return self.junta(r)
    def construye(self, pista, vivas, raiz, hay):
        """``vivas``: las poses en las que está el grupo que lo lleva: fuera de ellas da igual si está o no. ``hay``: ese grupo sale en reposo."""
        claves = set(pista)-{'reposo'}; reposo = pista.get('reposo'); nodos = list(pista.values()); siempre = claves >= vivas
        ve = [1.]*(self.r.pasos+1) if siempre else self.r.esta(claves); corta = True
        if raiz and not siempre and reposo is None:
            p = np.vstack([n.puntos() for n in nodos]); uno = nodos[0].puntos()
            if np.ptp(uno, axis=0).max() < 95 and p[:, 1].max() < 185 and not any(self.encima(k, n) for k, n in pista.items()) or all(_luz(n) for n in nodos): ve, corta = self.r.esta(claves, True), False
        if raiz and not siempre and corta and claves:
            p = np.vstack([n.puntos() for n in nodos]); uno = nodos[0].puntos(); sale = SALE if p[:, 1].max() > 192 else -SALE-45 if uno[:, 1].min() < -60 else 0
            if sale and not self.r.corre and np.ptp(uno[:, 0]) < 150:                    # una pata o una mano: sube de debajo del suelo, o baja de arriba
                k = np.array(self.r.esta(claves, True)); d = self.construye(pista, claves, False, hay)
                return [self.pieza('', d, (0, 0), [[0, (1-v)*sale, 0, 1, 1] for v in k], [float(v > 0) for v in k], reposo is not None or not hay, True, [0, 0, 0, 1, 1] if reposo is not None else None)]
        if all(n.texto == nodos[0].texto for n in nodos): return [self.pieza(nodos[0].texto, (), nodos[0].puntos().mean(0), None, ve, reposo is not None or not hay, corta, pts=nodos[0].puntos())]
        if nodos[0].tag == 'g': return self.grupo(pista, claves, reposo, nodos, ve, corta, hay)
        return self.trazo(pista, claves, reposo, nodos, ve, corta, hay)
    def encima(self, k, n):
        """¿Va sobre otra cosa más grande? Fundirse ahí dejaría ver lo de debajo: mejor de golpe."""
        a, b = n.puntos().min(0), n.puntos().max(0); s = np.prod(np.maximum(b-a, 4))
        return any(h is not n and np.prod(d-c) > s and np.prod(np.clip(np.minimum(b, d)-np.maximum(a, c)+4, 0, None)) > .5*s for h, c, d in self.cajas[k])
    def grupo(self, pista, claves, reposo, nodos, ve, corta, hay):
        eje = next((o[1][1:] for n in nodos for o in n.ops if o[0] == 'rotate' and len(o[1]) == 3), (0, 0)); hijos = {k: n.hijos for k, n in pista.items()}
        if not claves: return [self.pieza(reposo.texto, (), eje, None, ve, True, True, pts=reposo.puntos())]
        l = {k: _suelta(pista[k].mat, eje) for k in sorted(claves)}; q = self.r.llena(l); g = _seguido([v[2] for v in q]); q = [[*v[:2], a, *v[3:]] for v, a in zip(q, g)]
        cierra = np.array([0, 0, _seguido([g[-1], g[0]])[1]-g[0], 0, 0]); mov = self.r.valores(q, cierra); rep = _suelta(reposo.mat, eje) if reposo else None
        if rep: rep[2] = _seguido([mov[0][2], rep[2]])[1]
        if not corta: mov = mov*np.array([1, 1, 1, 0, 0])+np.array([0, 0, 0, 1, 1])*mov*(.35+.65*np.array(ve))[:, None]
        l = self.lista(hijos)
        if not l: return []
        if len(l) == 1 and not l[0].mov and not l[0].hijos and l[0].quieta: return [self.pieza(l[0].dibujo, (), eje, mov, ve, reposo is not None or not hay, corta, rep, l[0].pts)]
        return [self.pieza('', l, eje, mov, ve, reposo is not None or not hay, corta, rep)]
    def trazo(self, pista, claves, reposo, nodos, ve, corta, hay):
        """Un trazo que cambia de forma: los menos dibujos posibles, cada uno movido por todas las muestras donde vale."""
        n = nodos[0]; es = n.tag == 'path'; pts = (lambda v: _abs(n.orden, v)) if es else _elipse; borde = float(n.attrs.get('stroke-width', 0) or 0) if n.attrs.get('stroke', 'none') != 'none' else 0
        lo, hi = (.72, 1.38) if borde else (.4, 2.5) if es else (.12, 6); vs = self.r.valores(self.r.llena({k: pista[k].nums for k in claves})) if claves else None
        muestras = list(vs) if claves else []; usa = [j for j, v in enumerate(ve) if v > 0]; P = [pts(v) for v in muestras]; dib, de = [], {}
        if reposo is not None: dib.append((reposo.nums, pts(reposo.nums), reposo)); de['reposo'] = 0
        orden = sorted(usa, key=lambda j: abs(j-usa[len(usa)//2])) if usa else []
        for j in usa:
            prueba = ([de[j-1]] if j-1 in de else [])+list(range(len(dib)))
            i = next((i for i in prueba if _encaja(dib[i][1], P[j], es, lo, hi)[1] <= self.tolera), None)
            if i is None: dib.append((muestras[min(j+(2 if j+2 in usa else 0), len(muestras)-1)], None, n)); dib[-1] = (dib[-1][0], pts(dib[-1][0]), n); i = len(dib)-1; i = i if _encaja(dib[i][1], P[j], es, lo, hi)[1] <= self.tolera else None
            if i is None: dib[-1] = (muestras[j], P[j], n); i = len(dib)-1
            de[j] = i
        r = []
        for i, (v, p, m) in enumerate(dib):
            js = [j for j in usa if de.get(j) == i]; rep = i == 0 and reposo is not None
            if not js and not rep: continue
            mov = []; ult = None
            for j in range(self.r.pasos+1):
                if j in js or j-1 in js or j+1 in js: ult = _encaja(p, P[j], es, lo, hi)[0]
                mov.append(ult)
            pri = next((q for q in mov if q), [0, 0, 0, 1, 1]); mov = [q or pri for q in mov]; g = _seguido([q[2] for q in mov]); mov = [[*q[:2], a, *q[3:]] for q, a in zip(mov, g)]
            visto = [ve[j]*(j in js or not usa) if len(dib) > 1 or not usa else ve[j] for j in range(self.r.pasos+1)] if usa else [0.]*(self.r.pasos+1)
            r.append(self.pieza(m.texto if rep else n.con(v), (), p.mean(0), mov, visto, rep or not hay, corta or len(dib) > 1, [0, 0, 0, 1, 1] if rep else None, p))
        return r
    def junta(self, l):
        """Los seguidos que se mueven casi igual, en un solo dibujo."""
        r = []
        for p in l:
            a = r[-1] if r else None; m = self.junto(a, p) if a else None
            if m is None: r.append(p); continue
            if not np.allclose(m, np.eye(3), atol=.004) or np.abs(m[:2, 2]).max() > .3: p.dibujo = '<g transform="matrix('+' '.join(f'{v:.4f}' for v in m[:2].T.ravel())+f')">{p.dibujo}</g>'; p.pts = p.pts@m[:2, :2].T+m[:2, 2]
            a.dibujo += p.dibujo; a.pts = np.vstack([a.pts, p.pts])
        return r
    def matrices(self, p):
        """La de cada muestra y, al final, la de reposo."""
        n = self.r.pasos+1; q = lambda k, d: p.mov.get(k, d) if isinstance(p.mov.get(k, d), list) else [p.mov.get(k, d)]*n
        v = np.array([q(k, d)+[(p.reposo or {}).get(k, d)] for k, d in zip(NOMBRES, (0, 0, 0, 1, 1))]); g = np.radians(v[2]); c, s = np.cos(g), np.sin(g); x, y = p.eje; m = np.zeros((n+1, 3, 3)); m[:, 2, 2] = 1
        m[:, 0, 0], m[:, 0, 1], m[:, 1, 0], m[:, 1, 1] = c*v[3], -s*v[4], s*v[3], c*v[4]
        m[:, 0, 2] = v[0]+x-m[:, 0, 0]*x-m[:, 0, 1]*y; m[:, 1, 2] = v[1]+y-m[:, 1, 0]*x-m[:, 1, 1]*y; return m
    def junto(self, a, p):
        """La matriz con la que ``p`` se dibuja dentro de ``a``, si van a la vez; ``None`` si no."""
        if a.hijos or p.hijos or a.quieta != p.quieta or a.corta != p.corta or a.mov.get('ve') != p.mov.get('ve') or a.pts is None or p.pts is None: return None
        ve = a.mov.get('ve', 1); n = self.r.pasos+1; ve = ve if isinstance(ve, list) else [ve]*n; usa = [j for j in range(n) if ve[j] > 0]+([n] if a.quieta else [])
        if not usa: return None
        A, B = self.matrices(a)[usa], self.matrices(p)[usa]
        if min(abs(np.linalg.det(A[-1])), abs(np.linalg.det(B[-1]))) < 1e-4: return None
        m = np.linalg.inv(A[-1])@B[-1]; q = np.c_[p.pts, np.ones(len(p.pts))].T; return m if np.linalg.norm((A@m@q-B@q)[:, :2], axis=1).max() < max(.8, self.tolera/4) else None

def dentro(cuadro):
    """Lo dibujado en un cuadro, sin lienzo ni marco."""
    s = cuadro.rstrip(); i = s.rindex('</g></svg>'); m = re.search(r'stroke-line(?:cap|join)="round">', s); return s[m.end():i]
def piezas(cuadros, Pieza, horas=None, pasos=96, bucle=True, reposo=None, quieto=.3, corre=False, tolera=(TOLERA,), vale=lambda l: True):
    """Los cuadros (SVG) de un estado, hechos piezas. ``reposo``: el de ``idle/1``, para entrar y salir de él sin salto.
    ``tolera``: se prueban en orden hasta que la lista ``vale``."""
    arbol = lambda c: Nodo(ET.fromstring('<g>'+dentro(c)+'</g>')).hijos
    poses = {k: arbol(c) for k, c in enumerate(cuadros)}
    if reposo: poses = {'reposo': arbol(reposo)} | poses
    n = len(cuadros); horas = horas or [k/(n if bucle else n-1) for k in range(n)]
    _vistos.clear(); reloj = Reloj(horas, pasos, bucle, quieto, corre)
    for t in tolera:
        l = Anima(reloj, Pieza, t).lista(poses, True)
        if vale(l): break
    return l
