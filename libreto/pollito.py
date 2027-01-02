"""El pollito: sale de tres vídeos con fondo blanco, no de piezas de ``gatolib``.

    python3 libreto/pollito.py <carpeta con los vídeos> shell/assets/cat/keyboard/pollito

``polloyurle1.mp4`` (H) es el huevo que se abre, ``pollo3.mp4`` (N) el pollito aleteando
en el cascarón y ``pollo2.mp4`` (F) el pollito que sale del nido, corre y salta; nueve cuadros cada
uno. Se quita el fondo, se alinean por el nido y se guardan como PNG de 180 px de ancho (360 unidades, como los
demás gatos). ``idle/1`` y las capas de ``patas/`` son SVG con el PNG dentro.
Necesita ffmpeg, Pillow y numpy.
"""
import base64, io, json, math, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
try: from PIL import Image, ImageDraw, ImageFilter
except ImportError: pass                 # ``hablando`` no lo necesita

VIDEOS = {'H': 'polloyurle1.mp4', 'N': 'pollo3.mp4', 'F': 'pollo2.mp4'}
LADO, SALIDA = 505, 180                  # ancho del lienzo en píxeles del vídeo, y del PNG
ALTO, REPOSO, BAJO = 280, 268, 92        # en unidades de 360: los cuadros, idle/1 y teclear, y lo que las capas tienen bajo la barra
# vídeo -> escala, x del centro y altura del suelo en el original: el nido queda siempre en el mismo sitio
SITIO = {'H': (1, 211, 377), 'N': (.97, 208, 398), 'F': (.92, 212, 379)}
# Cada cuadro: vídeo, número y, si hace falta, «s» suelto (sin nido, césped ni marcas) y «e» en espejo.
# «P» es un paso pintado: el cuerpo de F4 con patas nuevas.
ESTADOS = {
    'idle': 'N1 N2 N5 N2',
    'teclear': 'N8 N1 N2 N9',
    'saludar': 'H1 H2 H3 H4 H5 H6 H7 H8 H9',          # nace
    'despedir': 'H8 H9 H7 H6 H5 H4 H1',               # se encierra otra vez en el huevo, y ahí se queda
    'pensar': 'H4 H5 H6 H7 H6 H5',                    # se asoma y se esconde, sin final
    'caricia': 'N3 N4 N5 N4',
    # los 3 primeros salen del nido (al parar se ven al revés); el resto es el bucle, ver PASO
    'caminar': 'F1 F2 F3 P0 P1 P2 P3 P4 P5',
    'bailar': 'F3s F2s F3se F2se',                    # par = golpe, arriba
}

# En los cuadros de correr del vídeo va siempre la misma pata delante. Aquí cada una recorre estas seis
# posturas y la otra va tres por detrás: (avance, altura, giro del pie). 0-2 apoyada, hacia atrás; 3-5 en el aire.
PASO = ((56, 0, 24), (4, 0, 0), (-50, 17, -34), (-62, 40, -62), (-4, 38, -22), (50, 20, 16))
SUBE = (0, 9, 4)                         # el cuerpo: más alto al pasar una pata junto a la otra
CADERAS = ((204, 270), (226, 270))       # la de cerca y la de lejos, en F4
PISA = 365                               # suelo del paso: patas algo más largas que en el vídeo, para que se vean

# Las alas en N1, izquierda y derecha: su contorno, hasta dónde se meten en el cuerpo (del mismo naranja, para que
# al moverse no se vea el corte), el hombro y cuánto giran al levantarse.
ALAS = (([(66, 92), (128, 96), (142, 112), (149, 132), (147, 160), (142, 176), (66, 182)], 26, (152, 158), -40),
        ([(319, 143), (362, 126), (384, 168), (376, 224), (326, 216), (318, 198)], -14, (312, 176), 52))


def zonas(m):
    """Etiqueta las zonas conectadas de ``m``: propaga el máximo por filas y columnas hasta que no cambia."""
    e = np.where(m, np.arange(1, m.size+1).reshape(m.shape), 0)
    while True:
        antes = e.copy()
        for t in (e, e.T):
            for s in (t, t[:, ::-1]):
                for i in range(1, s.shape[1]):
                    s[:, i] = np.where((s[:, i] > 0) & (s[:, i-1] > 0), np.maximum(s[:, i], s[:, i-1]), s[:, i])
        if (antes == e).all(): return e


def grandes(m, minimo):
    e = zonas(m); n = np.bincount(e.ravel()); n[0] = 0
    return (n >= minimo)[e]


def recorta(im):
    """Fondo blanco fuera. Los brillos de los ojos son blancos también: solo se quitan las zonas grandes."""
    a = np.asarray(im.convert('RGB')).astype(float)
    fondo = np.median(np.concatenate([a[:6].reshape(-1, 3), a[:, :6].reshape(-1, 3)]), 0)
    falta = np.clip((fondo-a)/fondo, 0, 1).max(2)          # cuánto le falta para ser fondo
    blanco = grandes(falta < .07, 60)
    # solo el borde es translúcido: por dentro la acuarela clara sigue opaca
    borde = np.asarray(Image.fromarray(blanco).convert('L').filter(ImageFilter.MaxFilter(7))) > 0
    alfa = np.where(borde, np.clip((falta-.05)/.45, 0, 1), 1.0); alfa[blanco] = 0
    alfa[:, :4] = alfa[:, -4:] = 0                          # el vídeo trae una raya tenue en el canto
    color = np.clip((a-fondo*(1-alfa[..., None]))/np.maximum(alfa[..., None], .05), 0, 255)
    return np.dstack([color, alfa*255])


def suelta(a):
    """Solo el pollito: fuera lo verde, lo azul y, junto al suelo, lo que no sea naranja como las patas."""
    r, g, b, alfa = np.moveaxis(a, 2, 0)
    alto = np.arange(a.shape[0])[:, None]
    verde = (g >= r*.98) & (g > b+12) & (r < 225)
    fuera = (verde | (b > r+8)) & (alto > 200) | (alto > 372)      # 372: raya de recorte del vídeo
    fuera |= (alto > 300) & (r-g < 45) | (alto > 240) & (a[..., :3].max(2)-a[..., :3].min(2) < 90)
    a = a.copy(); a[fuera, 3] = 0
    a[..., 3] *= grandes(a[..., 3] > 25, 3000)
    return a


def pata(lienzo, cadera, postura, lejos):
    """Una pata con tres dedos: cada trazo, primero más ancho en oscuro y encima el naranja."""
    k = 4; avance, altura, giro = postura; x, y = cadera
    tx, ty = x+avance, PISA-15-altura                                       # talón
    rx, ry = (x+tx)/2-9-altura*.25, (y+ty)/2+2                              # la rodilla de un pájaro dobla hacia atrás
    pie = [(tx+l*math.cos(math.radians(giro+d)), ty-l*math.sin(math.radians(giro+d))) for d, l in ((30, 33), (-9, 31), (10, 39))]
    trazos = [([(x, y), (rx, ry), (tx, ty)], 13)]+[([(tx, ty), p], 11) for p in pie]
    borde, color, luz = (('#8F2F05', '#C4480A', '#CF5A16') if lejos else ('#C2470A', '#F2660F', '#FF8B33'))
    d = ImageDraw.Draw(lienzo)
    for tinta, mas in ((borde, 5), (color, 0), (luz, -8)):
        for puntos, ancho in trazos:
            w = (ancho+mas)*k; q = [(a*k, b*k) for a, b in puntos]
            d.line(q, tinta, round(w), joint='curve')
            for a, b in q: d.ellipse((a-w/2, b-w/2, a+w/2, b+w/2), tinta)


def paso(video, n):
    a = suelta(recorta(video[3])); alto, ancho = a.shape[:2]
    y = np.arange(alto)[:, None]
    a[(y > 272) & (a[..., 0]-a[..., 1] > 105) | (y > 287), 3] = 0          # sin sus patas
    a[(y > 225) & (np.arange(ancho) < 150) & ((a[..., 3] < 200) | (a[..., 0] < 190)), 3] = 0     # resto de las rayas azules
    a[..., 3] *= grandes(a[..., 3] > 25, 3000)
    sube, ladeo = SUBE[n % 3], (2.5, 0, -1.5)[n % 3]*(1 if n < 3 else -1)
    cuerpo = Image.fromarray(a.round().astype('uint8'), 'RGBA').convert('RGBa').rotate(
        ladeo, Image.Resampling.BICUBIC, center=(215, 270), translate=(0, -sube)).convert('RGBA')
    patas = Image.new('RGBA', (ancho*4, alto*4), (242, 102, 15, 0))
    for lado in (1, 0):
        x, cy = CADERAS[lado]
        pata(patas, (x, cy-sube), PASO[(n+3*lado) % 6], lado)
    im = patas.convert('RGBa').resize((ancho, alto), Image.Resampling.LANCZOS).convert('RGBA')
    im.alpha_composite(cuerpo)
    return np.asarray(im).astype(float)


def lienzo(a, escala, cx, suelo, alto=ALTO, bajo=0):
    """``a`` al tamaño de salida, con ``suelo`` a ``bajo`` unidades del borde de abajo."""
    u = LADO/360; ancho, largo = LADO, round((alto+bajo)*u)
    im = Image.fromarray(a.round().astype('uint8'), 'RGBA')
    # premultiplicado al reducir: sin halo del color de fondo
    im = im.convert('RGBa').transform((ancho, largo), Image.Transform.AFFINE,
        (1/escala, 0, cx-ancho/2/escala, 0, 1/escala, suelo-alto*u/escala), Image.Resampling.BICUBIC)
    return im.resize((SALIDA, (alto+bajo)*SALIDA//360), Image.Resampling.LANCZOS).convert('RGBA')


def cuadro(videos, clave, alto=ALTO):
    v, n, como = clave[0], int(clave[1]), clave[2:]
    escala, cx, suelo = SITIO['F' if v == 'P' else v]
    a = paso(videos['F'], n) if v == 'P' else recorta(videos[v][n-1])
    if v == 'P': suelo = PISA
    if 's' in como:                       # al bailar, de cada cuadro interesa el pollito: centrado y con su salto
        a = suelta(a); escala = 1.1
        xs = np.where(a[..., 3].max(0) > 60)[0]; cx = (xs[0]+xs[-1])/2; suelo = {2: 353, 3: 348}[n]
    im = lienzo(a, escala, cx, suelo, alto)
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if 'e' in como else im


def svg(im, ruta):
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); w, h = 360, im.height*360//SALIDA
    ruta.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
                    f'<image width="{w}" height="{h}" xlink:href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/></svg>\n')


def mascara(forma, puntos, suave=1.2):
    m = Image.new('L', (forma[1], forma[0])); ImageDraw.Draw(m).polygon(puntos, 255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(suave))).astype(float)/255


def patas(video, carpeta):
    """Las capas de ``qml/bar/CatPaws.qml``: el cuerpo de N1 y sus alas, que hacen de patas. En el suelo están
    como en reposo; levantadas, giradas desde el hombro."""
    carpeta.mkdir(parents=True, exist_ok=True)
    a = recorta(video[0]); guarda = lambda capa, nombre: svg(lienzo(capa, *SITIO['N'], REPOSO, BAJO), carpeta/f'{nombre}.svg')
    cuerpo = a.copy()
    for (puntos, dentro, hombro, giro), lado in zip(ALAS, ('izquierda', 'derecha')):
        fuera = mascara(a.shape, puntos)
        cuerpo[..., 3] *= 1-fuera
        raiz = [(x+dentro, y) if abs(x-hombro[0]) < 16 else (x, y) for x, y in puntos]
        ala = a.copy(); ala[..., 3] *= np.maximum(fuera, mascara(a.shape, raiz, 2.5))
        guarda(ala, lado)
    guarda(cuerpo, 'cuerpo')
    # escribiendo con ritmo: la cara feliz de N5, que está 31 px más arriba
    feliz = np.roll(recorta(video[4]), 31, 0); m = mascara(a.shape, [(188, 114), (289, 114), (289, 194), (188, 194)], 3)[..., None]
    cuerpo[..., :3] = cuerpo[..., :3]*(1-m)+feliz[..., :3]*m
    guarda(cuerpo, 'frenesi')
    (carpeta/'ajustes.json').write_text(json.dumps({'inclina': 1.5})+'\n')      # el nido se ladea poco
    alas(carpeta)


def alas(carpeta):
    """Las posturas de cada ala en ``patas/``: la apoyada, girada desde su hombro. No hacen falta los vídeos: python3 libreto/pollito.py alas <carpeta/patas>"""
    u = LADO/360; e, cx, suelo = SITIO['N']
    for f in carpeta.glob('palma-*.svg'): f.unlink()
    for (_, _, (x, y), giro), lado in zip(ALAS, ('izquierda', 'derecha')):
        q = (carpeta/f'{lado}.svg').read_text(); x, y = ((x-cx)*e+LADO/2)/u, ((y-suelo)*e)/u+REPOSO
        for k in range(1, 11): (carpeta/f'{lado}-{k}.svg').write_text(q.replace('<image', f'<g transform="rotate({-giro*k*.1:.1f} {x:.1f} {y:.1f})"><image').replace('</svg>', '</g></svg>'))


def hablando(carpeta):
    """Los cuerpos de ``patas/`` con el pico pintado encima; no hacen falta los vídeos: python3 libreto/pollito.py hablando <carpeta>"""
    def pico(abre, sube=0):
        """``abre``: lo que bajan las dos mitades desde el centro."""
        rojo, y = '#C3140F', 109-sube
        return (f'<g stroke-linejoin="round"><ellipse cx="200" cy="110" rx="13" ry="15" fill="#FBDD22"/><path d="M188 {y} L200 {y+abre+13} L212 {y} Z" fill="#5E0F12" stroke="#5E0F12" stroke-width="2"/>'
                f'<path d="M187 {y} Q194 {y-4} 200 {y-13} Q206 {y-4} 213 {y} L200 {y+3} Z" fill="{rojo}" stroke="{rojo}" stroke-width="2"/><path d="M191 {y+abre} L200 {y+abre-3} L209 {y+abre} L200 {y+abre+12} Z" fill="#9E0F0D" stroke="#9E0F0D" stroke-width="2"/></g>')
    (carpeta/'hablando').mkdir(exist_ok=True)
    for i, (cuerpo, encima) in enumerate((('cuerpo', ''), ('cuerpo', pico(7)), ('cuerpo', pico(15, 2)), ('cuerpo', pico(10, 1)), ('frenesi', pico(22, 4))), 1):
        (carpeta/f'hablando/{i}.svg').write_text((carpeta/f'patas/{cuerpo}.svg').read_text().replace('</svg>', encima+'</svg>'))


def zarpa(carpeta):
    """Su pata, para ``qml/stage/Claw.qml``: tres dedos con uña y la caña muy larga."""
    naranja, borde = '#F47A1C', '#B8440C'
    dedos = ''.join(f'<g transform="rotate({g} 66 150)"><path d="M58 40 Q64 20 66 4 Q70 20 74 40 Z" fill="#FFF6E4"/>'
                    f'<rect x="52" y="34" width="28" height="126" rx="14" fill="{naranja}"/>'
                    '<path d="M57 78 H75 M57 104 H75"/></g>' for g in (-24, 24, 0))
    anillos = ' '.join(f'M50 {y} H82' for y in range(210, 760, 44))
    (carpeta/'zarpazo').mkdir(parents=True, exist_ok=True)
    (carpeta/'zarpazo/1.svg').write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="132" height="760" viewBox="0 0 132 760">'
        f'<g stroke="{borde}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round">'
        f'<rect x="48" y="140" width="36" height="640" rx="12" fill="{naranja}"/><path d="{anillos}" fill="none"/>{dedos}</g></svg>\n')


def principal(origen, carpeta):
    videos = {}
    with tempfile.TemporaryDirectory() as tmp:
        for v, nombre in VIDEOS.items():
            subprocess.run(['ffmpeg', '-v', 'error', '-i', str(origen/nombre), '-fps_mode', 'passthrough', f'{tmp}/{v}%d.png'], check=True)
            videos[v] = [Image.open(f'{tmp}/{v}{i}.png').copy() for i in range(1, 10)]
    for estado, claves in ESTADOS.items():
        (carpeta/estado).mkdir(parents=True, exist_ok=True)
        for viejo in (carpeta/estado).glob('*.*'): viejo.unlink()
        for i, clave in enumerate(claves.split(), 1):
            if (estado, i) == ('idle', 1): svg(cuadro(videos, clave, REPOSO), carpeta/'idle/1.svg'); continue
            cuadro(videos, clave, REPOSO if estado == 'teclear' else ALTO).save(carpeta/estado/f'{i}.png', optimize=True)
    (carpeta/'saludar/ajustes.json').write_text('{"cae": true}\n')       # el huevo cae entero
    patas(videos['N'], carpeta/'patas')
    hablando(carpeta)
    zarpa(carpeta)


if __name__ == '__main__': {'hablando': hablando, 'alas': alas}[sys.argv[1]](Path(sys.argv[2])) if sys.argv[1] in ('hablando', 'alas') else principal(Path(sys.argv[1]), Path(sys.argv[2]))
