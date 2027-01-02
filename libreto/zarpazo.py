"""La zarpa de cada gato: ``assets/cat/keyboard/<gato>/zarpazo/1.svg``.

    python3 libreto/zarpazo.py <carpeta con los gatos> [gato…]

Es la palma que ya tiene el gato (``palma``), con el brazo muy largo y las uñas
fuera, de pie y mirando hacia arriba. La usa ``qml/stage/Claw.qml`` para abrir el
workspace scratch de un zarpazo. No es un estado: el gato de la barra no la lee.
"""
import importlib, json, sys
from pathlib import Path
import gatolib
from gatolib import P

LARGO = 760; ANCHO = 132; AIRE = 34     # del brazo, del lienzo y de lo que asoman las uñas
SUBE = 640
# nombre de la carpeta -> módulo, y cómo pedirle la palma (y sus defs, su contorno)
RAROS = {
    'alien_svg': lambda m: (m.abierta(180, 214-SUBE, 0, SUBE+40), m.DEFS, m.K),
    'explorador': lambda m: (m.alta(180, 214-SUBE, 0, SUBE+40), m.DEFS, m.K),
    'atropos': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'blanco': lambda m: (m.Blanco().pata(0, None, SUBE, .1), m.Blanco.defs, m.K),
    'batman': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'biter': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'bills': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'camaleon': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'CC': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'cthulhu': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'cuter': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'dave': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'diego': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'garou': lambda m: (m.zarpa(180, 214-SUBE+60), m.DEFS, m.K),
    'goku': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'isaac': lambda m: (m.zarpa(180, 214-SUBE), '', m.COLOR['K']),
    'julius': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'kira': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'kobeni': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'lobo_oveja': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'luffy': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'makima': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'mago': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'pulpitos': lambda m: (m.zarpa(180, 214-SUBE+60), '', '#2A1830'),
    'rizos': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'santa_y_krampus': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'silbon': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'simio': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'tux': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
    'yoruichi': lambda m: (m.zarpa(180, 214-SUBE+60), '', m.K),
}
# (centro de la muñeca, color, medio ancho): la palma original acaba en un borde; aquí sigue el brazo
MANGAS = {'morado': (289, '#A04BEA', 21), 'mutante': (52, '#C74C8C', 21), 'serafin': (310, '#EDB3B4', 21)}
SIN_UNAS = {'batman', 'biter', 'CC', 'cuter', 'garou', 'goku', 'isaac', 'julius', 'kobeni', 'lobo_oveja', 'luffy', 'makima', 'pulpitos', 'rizos', 'santa_y_krampus', 'silbon'}               # CC no es una pata, sino un chorro que ya acaba en cuatro puntas; las de Batman, el biter, el cúter, Garou, Isaac y Astaroth (julius) el Silbón y el lobo traen las suyas; las de Goku, Kobeni, Luffy, Makima y Rizos son manos normales
RAYO = {'goku': '#4FC3FF'}              # quien no rasga la pantalla, sino que la abre con un rayo de este color (``qml/stage/Beam.qml``)
def palma(nombre):
    m = importlib.import_module(nombre.removesuffix('_svg').lower())
    if nombre in RAROS: return RAROS[nombre](m)
    g = next(c for c in vars(m).values() if isinstance(c, type) and issubclass(c, gatolib.Gato) and c is not gatolib.Gato)()
    d, k = g.palma(1, SUBE, 0), getattr(m, 'K', g.borde)
    if nombre in MANGAS:
        x, c, a = MANGAS[nombre]; y = 214-SUBE
        d = P(f'M{x-a-4} {y-10} V240 H{x+a+4} V{y-10}', c, k, 9)*(nombre == 'serafin')+d+P(f'M{x-a} {y-8} H{x+a} V{y+30} H{x-a} Z', c)
    return d, g.defs, k
def lienzo(dentro, defs, caja):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{caja[2]:g}" height="{caja[3]:g}" viewBox="{" ".join(f"{n:g}" for n in caja)}">{defs}'
            f'<g stroke-linejoin="round" stroke-linecap="round">{dentro}</g></svg>\n')
def alturas(dentro, defs):
    """Por cada x, dónde empieza el dibujo; y los bordes de la mano."""
    import os; os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    x0, y0, w, h = -100, -700, 560, 900
    im = gatolib._imagen(lienzo(dentro, defs, (x0, y0, w, h)), w)
    tapa = {}
    for x in range(im.width()):
        for y in range(im.height()):
            if im.pixelColor(x, y).alpha() > 120: tapa[x+x0] = y+y0; break
    alto = min(tapa.values()); mano = [x for x, y in tapa.items() if y < alto+70]
    return tapa, alto, min(mano), max(mano)
def zarpa(nombre):
    dentro, defs, k = palma(nombre)
    tapa, alto, a, b = alturas(dentro, defs); c = (a+b)/2; r = (b-a)/2
    unas = ''; aire = 6 if nombre in SIN_UNAS else AIRE
    for f in () if nombre in SIN_UNAS else (-.62, -.22, .22, .62):
        x = c+f*r; y = min(tapa.get(round(x)+d, 0) for d in (-3, 0, 3))+13; v = f*15
        unas += P(f'M{x-8:.1f} {y:.1f} C{x-8+v*.3:.1f} {y-16:.1f} {x-3+v*.8:.1f} {y-30:.1f} {x+v*1.5:.1f} {y-40:.1f} C{x+7+v:.1f} {y-26:.1f} {x+9+v*.3:.1f} {y-14:.1f} {x+8:.1f} {y:.1f} Z', '#FFF6E4', k, 6)
    return lienzo(unas+dentro, defs, (round(c-ANCHO/2), round(alto-aire), ANCHO, LARGO))
if __name__ == '__main__':
    raiz = Path(sys.argv[1])
    for g in sys.argv[2:] or sorted(p.name for p in raiz.iterdir()):
        (raiz/g/'zarpazo').mkdir(exist_ok=True); (raiz/g/'zarpazo/1.svg').write_text(zarpa(g)); print(g)
        if g in RAYO: (raiz/g/'zarpazo/ajustes.json').write_text(json.dumps({'rayo': RAYO[g]})+'\n')
