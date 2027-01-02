"""Los ojos del dibujante: lo que las hojas de ``gatolib.py`` no enseñan. ``carpeta`` es la de la mascota, o una copia.

    python3 libreto/mirar.py lupa     <carpeta> <salida.png> idle/1 bailar/3 …   esos cuadros, en grande
    python3 libreto/mirar.py empalmes <carpeta>                                  si cada estado por piezas sale del reposo y vuelve a él sin saltar
    python3 libreto/mirar.py barra    <carpeta> <salida.png>                     el QML de la barra en vivo: descansa y teclea con una mano, la otra, las dos y en ráfaga
    python3 libreto/mirar.py habla    <carpeta> <salida.png>                     lo mismo hablando: 1,5 s callada de manos y luego tecleando a la vez
"""
import os, sys, tempfile, time
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; os.environ['QT_QUICK_BACKEND'] = 'software'
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(RAIZ), str(RAIZ/'libreto')]
import numpy as np
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtQml import QQmlExpression, qmlContext
from PyQt6.QtQuick import QQuickItem, QQuickView      # noqa: F401  (sin QQuickItem la raíz llega como QObject)
from PyQt6.QtTest import QTest
import gatolib
FONDO = '#1b1b26'; QML = RAIZ/'shell/qt/qml'

def puntos(im):
    im = im.convertToFormat(QImage.Format.Format_RGB32); b = im.constBits(); b.setsize(im.sizeInBytes())
    return np.frombuffer(b, np.uint8).reshape(im.height(), im.width(), 4)[..., :3].astype(int).copy()
def hoja(fotos, salida, w, h, n):
    """[(texto, imagen)…] en filas de ``n``, apoyadas abajo."""
    im = QImage(n*w, -(-len(fotos)//n)*h, QImage.Format.Format_RGB32); im.fill(QColor(FONDO)); p = QPainter(im); p.setPen(QColor('#fff'))
    for i, (t, f) in enumerate(fotos): p.drawImage(i % n*w, (i//n+1)*h-f.height(), f); p.drawText(i % n*w+4, i//n*h+13, t)
    p.end(); im.save(str(salida))
def vista(qml, w, h):
    v = QQuickView(); v.engine().addImportPath(str(QML)); v.setColor(QColor(FONDO)); v.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView); v.resize(w, h); v.setSource(QUrl.fromLocalFile(str(qml)))
    assert v.rootObject(), [e.toString() for e in v.errors()]
    v.show(); return v, v.rootObject()

def lupa(carpeta, salida, *cuadros): hoja([(c, gatolib._imagen(carpeta/f'{c}.svg', 560, FONDO)) for c in cuadros], salida, 560, 430, min(4, len(cuadros)))
def empalmes(carpeta):
    def pinta(estado, f):
        v, r = vista(QML/'bar/CatRig.qml', 360, 262); d = (carpeta/'fluido'/estado).resolve(); r.setProperty('drawnSize', 360); r.setProperty('folder', QUrl.fromLocalFile(str(d))); r.setProperty('scene', (d/'escena.json').read_text())
        r.setProperty('shown', True); r.pose(f, 1); QTest.qWait(1); return puntos(v.grabWindow())
    quieto = lambda n: puntos(gatolib._imagen(carpeta/n/'1.svg', 360, FONDO)); doble = (carpeta/'otra').is_dir(); base, otra = quieto('idle'), quieto('otra') if doble else None; mima = (carpeta/'caricia/ajustes.json').exists()       # su cambio es la caricia
    turno = (carpeta/'cambio').is_dir(); dueno = carpeta.resolve().parents[1] if carpeta.resolve().parent.name == 'trajes' else carpeta.resolve(); ropa = [dueno, *sorted((dueno/'trajes').glob('*'))]
    luego = puntos(gatolib._imagen(ropa[(ropa.index(carpeta.resolve())+1) % len(ropa)]/'idle/1.svg', 360, FONDO))       # su reposo acaba con la ropa siguiente
    casos = [('cambio', 0, base), ('cambio', 1, otra)]*turno+[('idle', 0, base), ('idle', 1, otra if doble and not mima and not turno else luego), ('caricia', 0, base), ('caricia', 1, otra if mima else base)]+[('otra', 0, otra), ('otra', 1, otra), ('otra_caricia', 0, otra), ('otra_caricia', 1, otra), ('volver', 0, otra), ('volver', 1, base)]*doble
    for estado, f, b in casos:
        if not (carpeta/'fluido'/estado/'escena.json').exists(): continue
        a = pinta(estado, f); h = min(len(a), len(b)); n = int((np.abs(a[-h:]-b[-h:]).max(2) > 60).sum()); print(f'{estado} {"acaba" if f else "empieza"}: {n} píxeles distintos'+('   <-- salta' if n > 150 else ''))
def habla(carpeta, salida):
    from shell.servicios.teclado.gatos import posturas
    n = sum(f.stem.isdecimal() for f in (carpeta/'hablando').glob('*.svg')); url = lambda d: QUrl.fromLocalFile(str((carpeta/d).resolve())); v, r = vista(QML/'bar/KeyboardCat.qml', 204, 150)
    for k, x in dict(imageSize=204, layers=url('patas'), source=url('idle/1.svg'), mouths=n, talk=url('hablando'), poses=posturas(carpeta/'patas'), whole=(carpeta/'hablando/izquierda-1.svg').exists()).items(): r.setProperty(k, x)
    fotos = []; ini = time.monotonic(); oye = lambda i, d, l: QQmlExpression(qmlContext(r), r, f'hear({i}, {d}, {l})').evaluate(); toca = 1600
    while (t := int((time.monotonic()-ini)*1000)) < 3600:
        if t > toca: k = (toca-1600)//110; r.setProperty('typing', True); oye('true' if k % 2 else 'false', 'false' if k % 2 else 'true', 1-k % 2); toca += 110
        QTest.qWait(8); fotos.append((t, v.grabWindow().copy()))
    s = [f for f in fotos if f[0] > 280]; hoja([(f'{t}', im) for t, im in s[::max(1, len(s)//40)][:40]], salida, 204, 165, 8)
def barra(carpeta, salida):
    from shell.servicios.teclado.animacion import Animador
    from shell.servicios.teclado.gatos import cargar_gato
    g = cargar_gato(carpeta.resolve())
    with tempfile.NamedTemporaryFile('w', suffix='.qml') as q:
        q.write(f'import QtQuick\nimport "file://{QML}/bar"\nKeyboardCat {{ property var textos: ({{}}); sceneOf: f => textos[String(f)] || "" }}'); q.flush(); v, r = vista(q.name, 204, 150)
    r.setProperty('imageSize', 204); r.setProperty('textos', {p.as_uri(): (p/'escena.json').read_text() for p, _ in g.fluidos.values()}); r.setProperty('lean', g.inclina); r.setProperty('reach', g.recorre)
    a = Animador(g); mima = g.cambia == 'caricia'; a.descansar(*[99999 if mima else 300]*2); t0 = 400+a.duracion(g.cambia)+300      # tras el idle, o la caricia si es la que lo cambia, a teclear
    plan = sorted([(t0, 0, 1), (t0+300, 0, 0), (t0+700, 1, 1), (t0+850, 1, 0), (t0+1300, 0, 1), (t0+1310, 1, 1), (t0+1600, 0, 0), (t0+1600, 1, 0)]+[(t0+2200+k*110+d*70, k % 2, 1-d) for k in range(10) for d in (0, 1)])
    fin = t0+4300; abajo = [0, 0]; antes = None; fotos = []; fondo = QColor(FONDO); fondo = [fondo.blue(), fondo.green(), fondo.red()]; ini = time.monotonic()
    while (t := int((time.monotonic()-ini)*1000)) < fin:
        toques = []
        if mima and t > 300: mima = not a.disparar('caricia', t)
        while plan and plan[0][0] <= t:
            _, l, b = plan.pop(0); abajo[l] = b; toques.append((abajo[:], l if b else -1))
            if b: a.tecla(t)
            elif not any(abajo): a.soltar(t)
        c, _ = a.actualizar(t); ahora = a.estado, c, a.fluido
        if ahora != antes:
            antes = ahora; print(f'{t:6} {a.estado}: {c.parent.name}/{c.stem} {"por piezas" if a.fluido else ""}'); patas = a.gato.otra_patas if a.otra else a.gato.patas
            for k, x in dict(typing=a.estado == 'teclear', floor=1 if a.otra else g.suelo, clap=list(g.palmas) if a.otra else [], poses=a.gato.posturas[a.otra], layers=QUrl(patas.as_uri()) if patas else QUrl(), source=QUrl(c.as_uri()), rigMs=a.fluido[1] if a.fluido else 0, rig=QUrl(a.fluido[0].as_uri()) if a.fluido else QUrl()).items(): r.setProperty(k, x)
        for (i, d), l in toques: QQmlExpression(qmlContext(r), r, f'hear({str(bool(i)).lower()}, {str(bool(d)).lower()}, {l})').evaluate()
        QTest.qWait(8); im = v.grabWindow(); fotos.append((t, a.estado, int((np.abs(puntos(im)-fondo).max(2) > 30).sum()), im.copy()))
    tinta = [f[2] for f in fotos]; print(f'lo mínimo pintado: {min(tinta)} de {max(tinta)}'+(f'   <-- parpadea: {[(t, e) for t, e, n, _ in fotos if n < max(tinta)*.05]}' if min(tinta) < max(tinta)*.2 else ''))
    tramos = [(300, t0-100, 16), (t0-20, t0+500, 12), (t0+680, t0+1100, 6), (t0+1290, t0+1700, 6), (t0+2190, t0+3000, 8)]; elige = []
    for x, y, n in tramos: s = [f for f in fotos if x <= f[0] < y]; elige += s[::max(1, -(-len(s)//n))][:n]
    hoja([(f'{t} {e}', im) for t, e, _, im in elige], salida, 204, 165, 8)

if __name__ == '__main__':
    orden = {'lupa': lupa, 'empalmes': empalmes, 'barra': barra, 'habla': habla}.get(sys.argv[1] if len(sys.argv) > 2 else '')
    if not orden: sys.exit(__doc__)
    from shell.tests.qt_support import gui_application
    gatolib._qt.app = gui_application(); orden(Path(sys.argv[2]), *sys.argv[3:])
