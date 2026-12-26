"""Lo común a todos los cursores de Jugoo. La guía está en libreto/CURSORES.md.

    python3 libreto/cursorlib.py pixeles <imagen.png> [grados]   endereza un sprite ampliado y lo pasa a texto
    python3 libreto/cursorlib.py revisar <carpeta del cursor>    formas que faltan, puntos de clic fuera…
    python3 libreto/cursorlib.py hoja    <carpeta del cursor> <salida.png>   todas las formas, con su punto de clic

Cada cursor es un script (``cuchillo.py``) que dibuja sus formas en un lienzo de
``U``×``U`` unidades y llama a ``generar``. De ahí sale el paquete entero:

    hyprcursors/*.hlc   lo que usa Hyprland
    cursors/*           lo mismo en XCursor, para las apps que pintan su propio cursor
    vista/*.png         las muestras de Configuración → Cursores
"""
import math, multiprocessing, shutil, struct, subprocess, sys, tempfile
from pathlib import Path

import cairo
import numpy as np

U = 32              # con tamaño 24 (el normal) una unidad es exactamente un píxel
NOMINAL = 24 / U    # hyprcursor: lado de la imagen = tamaño / NOMINAL
TAMANOS = (*range(16, 65, 4), 72, 80, 96, 128)   # los del ajuste, y los de pantallas con escala
TAMANOS_X = (24, 32, 48, 64)                     # XCursor va sin comprimir: solo los usuales
FINO = 8            # se dibuja 8 veces más grande y se promedia

# Cada forma con los otros nombres con que la piden las apps: los de Wayland/CSS
# (los que faltan caen en «default») y los de X11, que GTK, Qt y XWayland aún usan.
FORMAS = {
    'default': 'left_ptr arrow top_left_arrow left-arrow wayland-cursor',
    'pointer': 'hand1 hand2 pointing_hand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106',
    'text': 'xterm ibeam',
    'vertical-text': '',
    'wait': 'watch',
    'progress': 'left_ptr_watch half-busy 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599',
    'help': 'question_arrow left_ptr_help whats_this dnd-ask 5c6cd98b3f3ebcb1f9c7f1c204630408 d9ce0ab605698f320427677b458ad60b',
    'context-menu': '',
    'crosshair': 'cross tcross cross_reverse diamond_cross',
    'cell': 'plus',
    'copy': 'dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8',
    'alias': 'link dnd-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8',
    'not-allowed': 'no-drop forbidden circle crossed_circle dnd-no-drop X_cursor pirate 03b6e0fcb3499374a867c041f52298f0',
    'grab': 'openhand',
    'grabbing': 'closedhand dnd-move dnd-none 4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff',
    'move': 'all-scroll all-resize fleur size_all',
    'ns-resize': 'n-resize s-resize top_side bottom_side size_ver v_double_arrow sb_v_double_arrow 00008160000006810000408080010102',
    'ew-resize': 'e-resize w-resize left_side right_side size_hor h_double_arrow sb_h_double_arrow 028006030e0e7ebffc7f7070c0600140',
    'nwse-resize': 'nw-resize se-resize top_left_corner bottom_right_corner size_fdiag bd_double_arrow c7088f0f3e6c8088236ef8e1e3e70000',
    'nesw-resize': 'ne-resize sw-resize top_right_corner bottom_left_corner size_bdiag fd_double_arrow fcf1c3c7cd4491d801f1e1c78f100000',
    'col-resize': 'split_h',
    'row-resize': 'split_v',
    'zoom-in': '',
    'zoom-out': '',
}
VISTAS = ('default', 'pointer', 'text', 'wait')

COLORES = {'K': '#0b0607', 'W': '#ffffff', 'R': '#c4161c', 'r': '#7d0b10', 'G': '#4fae4a', 'B': '#4a8fd8', 'Y': '#e8b53a'}


# ---- dibujar
class Lienzo:
    """Un cuadro. Las coordenadas son unidades (0 a ``U``), con el 0,0 arriba a la izquierda."""

    def __init__(self, lado):
        self.lado = lado
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lado * FINO, lado * FINO)
        self.c = cairo.Context(self.s)
        self.c.scale(lado * FINO / U, lado * FINO / U)
        self.c.set_antialias(cairo.ANTIALIAS_NONE)   # sin costuras entre píxeles; lo suaviza el promedio

    def sprite(self, filas, x, y, giro=0, escala=1, ancla=(0, 0), colores=COLORES, hasta=None):
        """Pega un dibujo de texto: su punto ``ancla`` cae en ``x, y`` y gira alrededor de él.
        ``hasta`` = no pinta por debajo de esa altura del lienzo."""
        c = self.c
        c.save()
        if hasta is not None:
            c.rectangle(0, 0, U, hasta); c.clip()
        c.translate(x, y); c.rotate(math.radians(giro)); c.scale(escala, escala); c.translate(-ancla[0], -ancla[1])
        for j, fila in enumerate(filas):
            for i, letra in enumerate(fila):
                if letra in ' .':
                    continue
                h = colores[letra].lstrip('#')
                c.set_source_rgb(*(int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)))
                c.rectangle(i, j, 1, 1); c.fill()
        c.restore()
        return self

    def pixeles(self):
        """ARGB premultiplicado de ``lado``×``lado``, ya suavizado."""
        self.s.flush()
        n = self.lado
        a = np.ndarray((n * FINO, n * FINO, 4), np.uint8, self.s.get_data())
        return a.reshape(n, FINO, n, FINO, 4).mean((1, 3)).round().astype(np.uint8)


def contorno(filas, letra='K'):
    """El mismo dibujo con un borde de un píxel alrededor."""
    ancho = max(map(len, filas)) + 2
    g = [' ' * ancho, *(f' {f.replace(".", " "):<{ancho - 1}}' for f in filas), ' ' * ancho]
    lleno = lambda j, i: 0 <= j < len(g) and 0 <= i < ancho and g[j][i] != ' '
    return [''.join(g[j][i] if g[j][i] != ' ' else letra if any(lleno(j + b, i + a) for b in (-1, 0, 1) for a in (-1, 0, 1)) else ' '
                    for i in range(ancho)) for j in range(len(g))]


def centro(filas):
    return max(map(len, filas)) / 2, len(filas) / 2


# Insignias para pegar junto al cursor normal, ya con su contorno.
MAS = contorno(['..G..', '..G..', 'GGGGG', '..G..', '..G..'])
AYUDA = contorno(['.YYY.', 'Y...Y', '....Y', '..YY.', '..Y..', '.....', '..Y..'])
ENLACE = contorno(['.BBBBB', '...BBB', '..BBBB', '.BB.BB', 'BB...B', 'B.....'])
MENU = contorno(['WWWWWWW', 'WKKKKKW', 'WWWWWWW', 'WKKKKKW', 'WWWWWWW', 'WKKKKKW', 'WWWWWWW'])
PROHIBIDO = contorno(['..RRRR..', '.RR..RR.', 'RRRR..RR', 'R.RRR..R', 'R..RRR.R', 'RR..RRRR', '.RR..RR.', '..RRRR..'])
_lupa = lambda centro: contorno(['.BBBBB...', 'BWWWWWB..', 'BWWKWWB..'.replace('K', centro), 'BWKKKWB..', 'BWWKWWB..'.replace('K', centro), 'BWWWWWB..', '.BBBBBB..', '......BB.', '.......BB'])
LUPA_MAS, LUPA_MENOS = _lupa('K'), _lupa('W')


# ---- escribir el paquete
def _png(pix, ruta):
    n = len(pix)
    datos = bytearray(pix.tobytes())
    cairo.ImageSurface.create_for_data(datos, cairo.FORMAT_ARGB32, n, n).write_to_png(str(ruta))


def _xcursor(imagenes):
    """[(tamaño nominal, píxeles, x, y, ms)…] -> archivo XCursor (formato de Xcursor(3))."""
    pos = 16 + 12 * len(imagenes)
    indice, cuerpo = b'', b''
    for tam, pix, x, y, ms in imagenes:
        n = len(pix)
        indice += struct.pack('<III', 0xfffd0002, tam, pos + len(cuerpo))
        cuerpo += struct.pack('<9I', 36, 0xfffd0002, tam, 1, n, n, x, y, ms) + pix.tobytes()
    return b'Xcur' + struct.pack('<III', 16, 0x10000, len(imagenes)) + indice + cuerpo


_tarea = None


def _escribir_forma(forma):
    formas, fuente, listo = _tarea
    (hx, hy), cuadros, ms = formas[forma]
    ms = ms if len(cuadros) > 1 else 0
    carpeta = fuente / 'hyprcursors' / forma
    carpeta.mkdir()
    meta = [f'resize_algorithm = bilinear\nnominal_size = {NOMINAL}', f'hotspot_x = {hx / U:.4f}', f'hotspot_y = {hy / U:.4f}']
    meta += [f'define_override = {otro}' for otro in FORMAS[forma].split()]
    equis = []
    for tam in TAMANOS:
        lado = round(tam / NOMINAL)
        for k, dibujar in enumerate(cuadros):
            lienzo = Lienzo(lado); dibujar(lienzo); pix = lienzo.pixeles()
            _png(pix, carpeta / f'{lado}-{k}.png')
            meta.append(f'define_size = {lado}, {lado}-{k}.png' + (f', {ms}' if ms else ''))
            if tam in TAMANOS_X:
                equis.append((tam, pix, round(hx / U * lado), round(hy / U * lado), ms))
            if tam == 48 and k == 0 and forma in VISTAS:
                _png(pix, listo / 'vista' / f'{forma}.png')
    (carpeta / 'meta.hl').write_text('\n'.join(meta) + '\n')
    (listo / 'cursors' / forma).write_bytes(_xcursor(equis))
    for otro in FORMAS[forma].split():
        (listo / 'cursors' / otro).symlink_to(forma)


def generar(destino, titulo, descripcion, formas):
    """``formas``: {nombre: (punto de clic, [función(lienzo)…], ms por cuadro)}; una función por cuadro."""
    destino = Path(destino)
    nombre = f'jugoo-{destino.name}'      # con este nombre la conocen Hyprland y las apps
    sobran = set(formas) - set(FORMAS)
    if sobran or 'default' not in formas:
        raise SystemExit(f'Formas desconocidas: {sobran}' if sobran else 'Falta la forma «default»')
    with tempfile.TemporaryDirectory() as tmp:
        fuente, listo = Path(tmp, 'fuente'), Path(tmp, 'listo')
        for d in (fuente / 'hyprcursors', listo, listo / 'cursors', listo / 'vista'):
            d.mkdir(parents=True)
        (fuente / 'manifest.hl').write_text(
            f'name = {nombre}\ndescription = {descripcion}\nversion = 1.0\ncursors_directory = hyprcursors\n')
        # Una forma por proceso. Con «fork» heredan ``formas``, que lleva funciones.
        global _tarea
        _tarea = formas, fuente, listo
        with multiprocessing.get_context('fork').Pool() as procesos:
            procesos.map(_escribir_forma, formas, chunksize=1)
        subprocess.run(['hyprcursor-util', '--create', str(fuente), '--output', tmp], check=True, stdout=subprocess.DEVNULL)
        hecho = Path(tmp, f'theme_{nombre}')
        shutil.move(hecho / 'hyprcursors', listo / 'hyprcursors')
        shutil.move(hecho / 'manifest.hl', listo / 'manifest.hl')
        (listo / 'index.theme').write_text(f'[Icon Theme]\nName={titulo}\nComment={descripcion}\nInherits=Adwaita\n')
        if destino.exists():
            if not (destino / 'manifest.hl').is_file():
                raise SystemExit(f'{destino} existe y no es un cursor: no lo toco')
            shutil.rmtree(destino)
        shutil.copytree(listo, destino, symlinks=True)
    print(f'{destino}: {len(formas)} formas')
    revisar(destino)


# ---- herramientas
def leer_xcursor(ruta):
    """{tamaño nominal: [(píxeles, x, y, ms)…]}"""
    d = Path(ruta).read_bytes()
    cabecera, _, n = struct.unpack_from('<III', d, 4)
    salida = {}
    for k in range(n):
        tipo, tam, pos = struct.unpack_from('<III', d, cabecera + 12 * k)
        if tipo == 0xfffd0002:
            _, _, _, _, w, h, x, y, ms = struct.unpack_from('<9I', d, pos)
            salida.setdefault(tam, []).append((np.frombuffer(d, np.uint8, w * h * 4, pos + 36).reshape(h, w, 4), x, y, ms))
    return salida


def revisar(carpeta):
    carpeta = Path(carpeta)
    for forma in FORMAS:
        if not (carpeta / 'hyprcursors' / f'{forma}.hlc').is_file():
            print(f'  falta {forma}: saldrá el cursor normal'); continue
        for tam, cuadros in leer_xcursor(carpeta / 'cursors' / forma).items():
            for k, (pix, x, y, _) in enumerate(cuadros):
                a = pix[..., 3]; n = len(a)
                if tam == 24 and max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) > 200:
                    print(f'  {forma} cuadro {k}: toca el borde del lienzo, puede estar recortado')
                if tam == 24 and forma in ('default', 'pointer') and not a[max(0, y - 2):y + 3, max(0, x - 2):x + 3].max() > 128:
                    print(f'  {forma}: el punto de clic no cae en el dibujo')


def hoja(carpeta, salida, tam=48):
    """Todas las formas sobre fondo claro y oscuro, con su punto de clic en rojo."""
    formas = [f for f in FORMAS if (Path(carpeta) / 'cursors' / f).is_file()]
    celda, por = 100, 8
    alto = celda * -(-len(formas) // por)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, celda * por, alto * 2); c = cairo.Context(s)
    for mitad, fondo in enumerate(((.12, .11, .16), (.93, .93, .93))):
        c.set_source_rgb(*fondo); c.rectangle(0, alto * mitad, celda * por, alto); c.fill()
        for k, forma in enumerate(formas):
            pix, x, y, _ = leer_xcursor(Path(carpeta) / 'cursors' / forma)[tam][0]
            n = len(pix); ox, oy = k % por * celda + (celda - n) // 2, alto * mitad + k // por * celda + 6
            c.set_source_surface(cairo.ImageSurface.create_for_data(bytearray(pix.tobytes()), cairo.FORMAT_ARGB32, n, n), ox, oy); c.paint()
            c.set_source_rgb(1, 0, 0); c.rectangle(ox + x - 1, oy + y - 1, 2, 2); c.fill()
            c.set_source_rgb(*(1 - v for v in fondo)); c.set_font_size(11); c.move_to(k % por * celda + 6, alto * mitad + k // por * celda + 90); c.show_text(forma)
    s.write_to_png(str(salida))


def pixeles(ruta, giro=0):
    """Un sprite ampliado (y quizá girado) -> sus píxeles de verdad, uno por celda."""
    img = cairo.ImageSurface.create_from_png(str(ruta))
    w, h = img.get_width(), img.get_height(); n = int(math.hypot(w, h)) + 4
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n); c = cairo.Context(s)
    c.translate(n / 2, n / 2); c.rotate(math.radians(giro)); c.translate(-w / 2, -h / 2); c.set_source_surface(img); c.paint(); s.flush()
    a = np.ndarray((n, n, 4), np.uint8, s.get_data()).astype(float)
    x = np.arange(1, n)
    def rejilla(p):   # cuánto coinciden los cambios de color con una rejilla de paso p, y dónde empieza
        r = [(np.abs(np.diff(a, axis=e)).sum((1 - e, 2)) * np.exp(2j * np.pi * x / p)).sum() for e in (1, 0)]
        return abs(r[0]) + abs(r[1]), [np.angle(v) / (2 * np.pi) * p % p for v in r]
    p = max(np.arange(3, 24, .02), key=lambda p: rejilla(p)[0]); ox, oy = rejilla(p)[1]
    celdas = [[a[max(0, int(oy + (j + .5) * p) - 1):int(oy + (j + .5) * p) + 2, max(0, int(ox + (i + .5) * p) - 1):int(ox + (i + .5) * p) + 2].reshape(-1, 4).mean(0)
               for i in range(int((n - ox) / p))] for j in range(int((n - oy) / p))]
    filas = [j for j, f in enumerate(celdas) if any(v[3] > 128 for v in f)]; cols = [i for i in range(len(celdas[0])) if any(f[i][3] > 128 for f in celdas)]
    print(f'paso {p:.2f}: {cols[-1] - cols[0] + 1}×{filas[-1] - filas[0] + 1} píxeles')
    for j in range(filas[0], filas[-1] + 1):
        print(' '.join('%02x%02x%02x' % tuple(int(v) for v in celdas[j][i][2::-1]) if celdas[j][i][3] > 128 else '......' for i in range(cols[0], cols[-1] + 1)))


if __name__ == '__main__':
    orden = {'pixeles': lambda r, g=0: pixeles(r, float(g)), 'revisar': revisar, 'hoja': hoja}
    if len(sys.argv) < 3 or sys.argv[1] not in orden:
        raise SystemExit(__doc__)
    orden[sys.argv[1]](*sys.argv[2:])
