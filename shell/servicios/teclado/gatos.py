"""Gatos de la barra: cada carpeta de ``assets/cat/keyboard/`` es un gato.

Dentro hay una carpeta por estado y dentro de ella los cuadros de su
animación, con un número como nombre que dice el orden::

    morado/
        idle/1.svg
        teclear/1.svg 2.svg
        hablando/1.svg 2.svg 3.svg 4.svg
        saludar/1.png 2.png 3.png 4.png

Solo ``idle`` es obligatorio. Un estado sin carpeta, o con la carpeta vacía,
es un estado que ese gato no tiene. En ``caminar``, los tres primeros lo
llevan de reposo a caminar y el bucle empieza en el cuarto. Valen SVG, PNG y WebP. El nombre que se
muestra sale del de la carpeta, sin el sufijo ``_svg`` que trae el zip
(``demonio_negro_svg`` -> «Demonio negro»).

``patas``, si está completa, es ``teclear`` en capas: la barra mueve cada pata
con su tecla en vez de alternar los cuadros.

``hablando`` son cuerpos sin patas, en el mismo lienzo que esas capas: así habla
y teclea a la vez. El 1, callado; los demás, sílabas; el último, el énfasis.

``fluido/<estado>/`` es un estado por piezas: dibujos sueltos y, en
``escena.json``, cómo se mueve cada uno. La barra los anima sin saltos y los
cuadros de ese estado quedan para cuando las animaciones están apagadas.

``trajes/<nombre>/`` es el mismo gato con otra ropa: los mismos estados, con la
misma duración, y las mismas piezas salvo la prenda. En cada reposo se pone el
siguiente, por orden de nombre: su ``idle`` empieza con uno y acaba con otro, y
el último enlaza con el gato tal cual.

Un gato vetado es como si no existiera. Los vetos están en los datos del
usuario (``gatos-vetados.txt``), fuera del repositorio: actualizar no los toca.
Desde Jugoo solo se añaden; para quitar uno hay que borrar su línea a mano.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
import json
from pathlib import Path
import re
import struct
from urllib.parse import unquote, urlsplit

from ...identity import assets_dir
from ...runtime_paths import vetoed_cats_path

IDLE = "idle"
TECLEAR = "teclear"
HABLANDO = "hablando"
SALUDAR = "saludar"
DESPEDIR = "despedir"
PENSAR = "pensar"
CARICIA = "caricia"
CAMINAR = "caminar"
BAILAR = "bailar"
# Los primeros cuadros de ``caminar`` lo llevan de reposo a caminar: se ven una
# vez al empezar y, al revés, al parar. Los demás son el bucle.
TRANSICION = 3
# Opcional: su otra forma. ``idle`` es entonces el cambio y acaba en ella; ``otra`` es su
# reposo, ``otra_caricia`` lo que hace si lo acarician, y ``volver`` el camino de regreso, que se ve antes de cualquier otro estado.
OTRA = "otra"
OTRA_CARICIA = "otra_caricia"
VOLVER = "volver"
# Con ``cambio`` son dos que se turnan: el camino hacia la otra (``volver``, el de regreso) no es su reposo, y se queda
# en la que esté hasta que toque un estado de la otra o le llegue la hora. ``otra_hablando``: cómo habla en ella.
CAMBIO = "cambio"
OTRA_HABLANDO = "otra_hablando"
# No es un estado: las capas de ``teclear`` del gato que las tiene.
PATAS = "patas"
# Las de su otra forma. Ahí teclear es aplaudir: cada mano cierra la palmada contra la otra.
OTRA_PATAS = "otra_patas"
# Opcional. En ``patas``: {"inclina": grados, "recorre": veces, "enteras": sí o no}; en ``saludar``: {"cae": sí o no};
# en ``idle``: {"espera": veces lo que descansan los demás}; en ``caricia``: {"cambia": "caricia"}, si es ella
# la que lo pasa a su otra forma; en ``caminar``: {"transicion": cuadros, "prisa": veces lo que corren los demás}; en ``cambio``: {"suyos": estados que hace
# la otra forma, de los de ``CON_DUENO``}.
AJUSTES = "ajustes.json"
CAPAS = ("cuerpo", "frenesi", "izquierda", "derecha")
# Opcional: su armario, una carpeta de gato por cada cosa que se pone.
TRAJES = "trajes"
# Tampoco es un estado: los que van por piezas (``CatRig.qml``), en vez de por cuadros.
FLUIDO = "fluido"
ESCENA = "escena.json"
FORMA = (OTRA, OTRA_CARICIA, VOLVER, CAMBIO, OTRA_HABLANDO)
FLUIDOS = (IDLE, PENSAR, CAMINAR, CARICIA, BAILAR, SALUDAR, OTRA, OTRA_CARICIA, VOLVER, CAMBIO)
CON_DUENO = (SALUDAR, DESPEDIR, PENSAR, CAMINAR, BAILAR)
ESTADOS = (IDLE, TECLEAR, HABLANDO, SALUDAR, DESPEDIR, PENSAR, CARICIA, CAMINAR, BAILAR)

_EXTENSIONES = (".svg", ".png", ".webp")
# Parte de un cuadro de ``teclear`` que queda sobre el suelo, si no se puede medir.
_SUELO = 207 / 299
# Lo que las capas y los cuerpos que hablan tienen bajo el borde de la barra, respecto al ancho.
_BAJO = 92 / 360


@dataclass(frozen=True)
class Gato:
    carpeta: Path
    estados: dict[str, tuple[Path, ...]] = field(default_factory=dict)
    # Los cuadros de ``teclear`` traen la pata bajada y sus marcas por debajo
    # del borde de la barra: solo esta fracción, desde arriba, queda a la vista.
    suelo: float = 1.0
    # Alto visible del cuadro más alto, respecto al ancho del gato: con él la
    # barra lo encoge si no cabe, igual en todos los estados.
    alto: float = 1.0
    # ``teclear`` en capas (cuerpo y patas sueltas), que la barra mueve sola.
    patas: Path | None = None
    inclina: float = 3.5  # grados que se ladea hacia la pata que golpea
    recorre: float = 1.0  # cuánto suben sus patas, respecto a lo normal
    # Cada pata es un personaje entero: la que habla es ella (``hablando/izquierda-1``, ``derecha-1``…).
    enteras: bool = False
    # Estado -> (carpeta de sus piezas, ms que dura una vuelta).
    fluidos: dict[str, tuple[Path, int]] = field(default_factory=dict)
    # Al armarse la barra cae en su sitio, ya saludando. Si no, su saludo es la
    # entrada (sale de una trampilla, de una estrella…) y empieza donde está.
    cae: bool = True
    # Cuánto más que los demás tarda en empezar su ``idle``.
    espera: float = 1.0
    otra_patas: Path | None = None
    # De la mano izquierda y de la derecha (unidades del dibujo, el suelo en 207): {"eje": el codo,
    # "va": lo que se mueve y gira hasta la otra mano, "chispa": dónde suena}.
    palmas: tuple[dict[str, list[float]], ...] = ()
    cambia: str = IDLE  # el estado que lo pasa a su otra forma: este o ``caricia``
    transicion: int = TRANSICION
    prisa: float = 1.0  # cuánto más deprisa que los demás cruza la barra
    trajes: tuple[Gato, ...] = ()  # él mismo con otra ropa, en el orden en que se la pone
    posturas: tuple[int, int] = (1, 1)  # cuántos dibujos tiene cada brazo en ``patas`` y en ``otra_patas``
    suyos: frozenset[str] = frozenset()  # de quien son dos que se turnan (``cambio``), los estados de la otra forma

    def tiene(self, estado: str) -> bool:
        return bool(self.estados.get(estado))

    @property
    def dos_almas(self) -> bool:
        """Cambia de forma por su cuenta. A quien lo cambia una caricia ya se le pide con un clic."""
        return self.tiene(OTRA) and self.cambia == IDLE


def cats_root() -> Path:
    return assets_dir() / "cat" / "keyboard"


def cuadros(carpeta: Path, estado: str) -> tuple[Path, ...]:
    """Cuadros de un estado en orden numérico (el 10 va después del 9)."""
    try:
        numerados = {int(p.stem): p for p in (carpeta / estado).iterdir()
                     if p.stem.isdecimal() and p.suffix.lower() in _EXTENSIONES and p.is_file()}
    except OSError:
        return ()
    return tuple(numerados[numero] for numero in sorted(numerados))


# Con qué abre el workspace scratch quien no tiene garras: un archivo de ``qt/qml/stage/openings``.
# Quien no está aquí lo rasga con su zarpa (o con su ``rayo``).
ABRE = {
    "alien_svg": "Abduction", "atropos": "Moths", "bauhaus": "Composition", "blackhole_svg": "Singularity",
    "blanco": "Mochi", "camaleon": "Tongue", "capibara": "Ripple", "CC": "Fizz", "ciborg_svg": "Glitch",
    "cthulhu": "Tentacles", "cuter": "Slice", "dave": "Sprouts", "diego": "Clock", "iride": "Aperture",
    "isaac": "Pixels", "jesus": "Ripple", "kira": "Impact", "kobeni": "Shatter", "luchador_svg": "Impact", "luffy": "Impact",
    "mago": "Portal", "makima": "Aperture", "mutante": "Ooze", "pollito": "Eggshell", "pulpitos": "Unravel",
    "rizos": "Pixels", "santa_y_krampus": "Gift", "serafin": "Wings", "simio": "Swing", "tux": "Shatter",
}


def rayo(carpeta: Path) -> str:
    """El color del rayo con el que abre el workspace scratch quien no lo rasga (``zarpazo/ajustes.json``), o ``""``."""
    try:
        color = json.loads((carpeta / "zarpazo" / AJUSTES).read_text())["rayo"]
    except (OSError, ValueError, TypeError, KeyError):
        return ""
    return color if isinstance(color, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", color) else ""


@lru_cache(maxsize=None)
def zarpa(carpeta: Path) -> str:
    """La pata con la que abre el workspace scratch (``libreto/zarpazo.py``), o la de otro."""
    propia = cuadros(carpeta, "zarpazo") or cuadros(cats_root() / "explorador", "zarpazo")
    return propia[0].as_uri() if propia else ""


def _vetados() -> frozenset[str]:
    """Por su nombre visible: que la carpeta gane o pierda ``_svg`` no levanta el veto."""
    try:
        lineas = vetoed_cats_path().read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return frozenset()
    return frozenset(cat_label(linea) for linea in lineas if linea.strip() and not linea.startswith("#"))


def vetar(name: str) -> bool:
    """El gato no vuelve a salir. El último que queda no se puede vetar."""
    cats = available_cats()
    if name not in cats or len(cats) < 2:
        return False
    ruta = vetoed_cats_path()
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("a", encoding="utf-8") as archivo:
            if not archivo.tell():
                archivo.write("# Gatos vetados, uno por línea. Borra una línea para que ese gato vuelva.\n")
            # Si se editó a mano, la última línea puede no estar terminada.
            elif not ruta.read_bytes().endswith(b"\n"):
                archivo.write("\n")
            archivo.write(f"{name}\n")
    except OSError as error:
        print(f"Jugoo: no se pudo vetar el gato {name}: {error}")
        return False
    return True


def available_cats() -> tuple[str, ...]:
    vetados = _vetados()
    try:
        return tuple(sorted((p.name for p in cats_root().iterdir()
                             if cat_label(p.name) not in vetados and cuadros(p, IDLE)), key=str.lower))
    except OSError:
        return ()


def cat_dir(name: object) -> Path:
    """Carpeta del gato pedido; si no está disponible, la del primero que haya."""
    cats = available_cats()
    chosen = str(name or "")
    if chosen not in cats:
        chosen = cats[0] if cats else ""  # sin gatos: una carpeta sin cuadros
    return cats_root() / chosen


def _proporcion(cuadro: Path) -> float:
    """Alto entre ancho, o 0 si no se puede leer. Solo mira la cabecera:
    GdkPixbuf tarda unos 70 ms por SVG, demasiado para el hilo de la barra."""
    try:
        with cuadro.open("rb") as archivo:
            cabecera = archivo.read(4096)
    except OSError:
        return 0.0
    if cabecera.startswith(b"\x89PNG") and len(cabecera) >= 24:  # aunque se llame .svg
        ancho, alto = struct.unpack(">II", cabecera[16:24])
    elif etiqueta := re.search(rb"<svg\b[^>]*>", cabecera):
        medida = lambda nombre: re.search(rb"\s" + nombre + rb"\s*=\s*[\"']\s*([\d.]+)(?:px)?\s*[\"']", etiqueta[0])
        caja = re.search(rb"\sviewBox\s*=\s*[\"']([^\"']+)[\"']", etiqueta[0])
        try:
            if (w := medida(b"width")) and (h := medida(b"height")):
                ancho, alto = float(w[1]), float(h[1])
            else:
                ancho, alto = map(float, caja[1].replace(b",", b" ").split()[2:4])
        except (TypeError, ValueError):
            return 0.0
    else:
        from gi.repository import GdkPixbuf

        _formato, ancho, alto = GdkPixbuf.Pixbuf.get_file_info(str(cuadro))
    return alto / ancho if ancho > 0 and alto > 0 else 0.0


def _ajuste(carpeta: Path, nombre: str, normal: float, menos: float, tope: float) -> float:
    """Un número de su ``ajustes.json``; si falta o está mal, el de los demás."""
    try:
        return max(menos, min(tope, float(json.loads((carpeta / AJUSTES).read_text())[nombre])))
    except (OSError, ValueError, TypeError, KeyError):
        return normal


def _ajustes(patas: Path) -> tuple[float, float]:
    """(inclina, recorre) de este gato."""
    return _ajuste(patas, "inclina", Gato.inclina, 0, 20), _ajuste(patas, "recorre", Gato.recorre, 0, 2)


def posturas(patas: Path) -> int:
    """Cuántos dibujos tiene cada brazo, de la tecla hacia arriba: ``izquierda``, ``izquierda-1``…"""
    n = 1
    while all((patas / f"{lado}-{n}.svg").is_file() for lado in ("izquierda", "derecha")):
        n += 1
    return n


def _enteras(carpeta: Path, bocas: int) -> bool:
    """Si lo dice y no le falta ninguna cara."""
    return bool(bocas) and _ajuste(carpeta / PATAS, "enteras", 0, 0, 1) == 1 and all(
        (carpeta / HABLANDO / f"{lado}-{i}.svg").is_file() for lado in ("izquierda", "derecha") for i in range(1, bocas + 1))


def _cae(carpeta: Path, saludo: int) -> bool:
    """Un saludo largo (se ve una sola vez) cuenta su propia entrada, salvo que diga otra cosa."""
    try:
        return bool(json.loads((carpeta / SALUDAR / AJUSTES).read_text())["cae"])
    except (OSError, ValueError, TypeError, KeyError):
        return saludo < 8


def _cambia(carpeta: Path) -> str:
    try:
        return CARICIA if json.loads((carpeta / CARICIA / AJUSTES).read_text())["cambia"] == CARICIA else IDLE
    except (OSError, ValueError, TypeError, KeyError):
        return IDLE


def _suyos(carpeta: Path) -> frozenset[str]:
    try:
        return frozenset(json.loads((carpeta / CAMBIO / AJUSTES).read_text())["suyos"]) & frozenset(CON_DUENO)
    except (OSError, ValueError, TypeError, KeyError):
        return frozenset()


def _palmas(patas: Path) -> tuple[dict[str, list[float]], ...]:
    """Cómo aplaude; vacío si falta un dibujo o algo está mal."""
    if not all((patas / f"{capa}.svg").is_file() for capa in (*CAPAS, "chispa")):
        return ()
    try:
        izquierda, derecha = json.loads((patas / AJUSTES).read_text())["palmas"]
        return tuple({clave: [float(mano[clave][i]) for i in range(cuantos)]
                      for clave, cuantos in (("eje", 2), ("va", 3), ("chispa", 2))} for mano in (izquierda, derecha))
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        return ()


def _fluidos(carpeta: Path, estados: dict) -> dict[str, tuple[Path, int]]:
    """Los estados por piezas; uno roto o sin sus cuadros se queda como si no lo hubiera."""
    fluidos = {}
    for estado in FLUIDOS:
        piezas = carpeta / FLUIDO / estado
        try:
            datos = json.loads((piezas / ESCENA).read_text())
            if estado in estados and datos["piezas"] and int(datos["ms"]) > 0:
                fluidos[estado] = (piezas, int(datos["ms"]))
        except (OSError, ValueError, TypeError, KeyError):
            pass
    return fluidos


def escena(uri: str) -> str:
    """El ``escena.json`` de una carpeta de piezas (como la manda la barra), o ``""``."""
    carpeta = Path(unquote(urlsplit(uri).path)).resolve()
    if not carpeta.is_relative_to(cats_root().resolve()):
        return ""
    try:
        return (carpeta / ESCENA).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""


def truco(uri: str) -> list[str]:
    """Los dos cuadros con los que un gato deja de parecerse a sí mismo al ir a caminar: el que
    parte del reposo y el del truco. Con ellos se va y llega al cambiarlo por otro (``CatSwap.qml``)."""
    carpeta = Path(unquote(urlsplit(uri).path)).resolve()
    if not carpeta.is_relative_to(cats_root().resolve()):
        return []
    lista = cuadros(carpeta, CAMINAR)
    transicion = int(_ajuste(carpeta / CAMINAR, "transicion", TRANSICION, 1, 20))
    return [lista[0].as_uri(), lista[transicion - 2].as_uri()] if len(lista) > transicion > 1 else []


def _trajes(gato: Gato) -> Gato:
    """Con su armario. Uno al que le falte algún estado, o que tarde distinto, no cuenta: se cambia en marcha."""
    try:
        carpetas = sorted(p for p in (gato.carpeta / TRAJES).iterdir() if p.is_dir())
    except OSError:
        return gato
    forma = lambda g: ({e: len(l) for e, l in g.estados.items()}, {e: ms for e, (_, ms) in g.fluidos.items()}, bool(g.patas))
    trajes = [t for t in map(cargar_gato, carpetas) if forma(t) == forma(gato)]
    alto = max([gato.alto, *(t.alto for t in trajes)])  # que no cambie de tamaño al cambiarse
    return replace(gato, alto=alto, trajes=tuple(replace(t, carpeta=gato.carpeta, alto=alto) for t in trajes))


def cargar_gato(carpeta: Path) -> Gato:
    patas = carpeta / PATAS
    estados = {estado: lista for estado in ESTADOS + FORMA if (lista := cuadros(carpeta, estado))}
    reposo = _proporcion(estados[IDLE][0]) if IDLE in estados else 0.0
    suelo = 1.0
    if TECLEAR in estados:
        tecleo = _proporcion(estados[TECLEAR][0])
        # El cuerpo queda a la misma altura que en reposo.
        suelo = max(0.05, min(1.0, reposo / tecleo)) if reposo and tecleo else _SUELO
    altos = [min(1.0, _proporcion(cuadro) - (_BAJO if estado in (HABLANDO, OTRA_HABLANDO) else 0)) * (suelo if estado == TECLEAR else 1.0)
             for estado, lista in estados.items() for cuadro in lista]
    if not {OTRA, VOLVER, CAMBIO} <= estados.keys():
        estados.pop(CAMBIO, None)  # sin ida, vuelta y dónde quedarse no se turnan
    otra = carpeta / OTRA_PATAS
    palmas = _palmas(otra)
    completas = lambda capas: all((capas / f"{capa}.svg").is_file() for capa in CAPAS)
    por_capas = TECLEAR in estados and completas(patas)
    if not por_capas:
        estados.pop(HABLANDO, None)  # las patas las ponen esas capas
    # Sin ajustes teclea como los demás; con ellos aplaude, y si están mal vuelve a su forma para teclear.
    con_otras = palmas or completas(otra) and not (otra / AJUSTES).exists()
    return _trajes(Gato(carpeta, estados, suelo, max((alto for alto in altos if alto), default=1.0),
                patas if por_capas else None, *_ajustes(patas), _enteras(carpeta, len(estados.get(HABLANDO, ()))), _fluidos(carpeta, estados),
                _cae(carpeta, len(estados.get(SALUDAR, ()))), _ajuste(carpeta / IDLE, "espera", Gato.espera, .1, 20),
                otra if con_otras else None, palmas, _cambia(carpeta),
                int(_ajuste(carpeta / CAMINAR, "transicion", TRANSICION, 1, 20)), _ajuste(carpeta / CAMINAR, "prisa", Gato.prisa, .1, 20),
                posturas=(posturas(patas), posturas(otra)), suyos=_suyos(carpeta) if CAMBIO in estados else frozenset()))


def tecleadores() -> list[dict[str, object]]:
    """Los gatos que saben teclear por capas, y cómo bailan, para ``DriftingCat.qml``."""
    gatos = []
    for carpeta in (cats_root() / nombre for nombre in available_cats()):
        patas = carpeta / PATAS
        if not all((patas / f"{capa}.svg").is_file() for capa in CAPAS):
            continue
        inclina, recorre = _ajustes(patas)
        baile = cuadros(carpeta, BAILAR)
        piezas = carpeta / FLUIDO / BAILAR
        gatos.append({"layers": patas.as_uri(), "lean": inclina, "reach": recorre, "poses": posturas(patas),
                      "idle": cuadros(carpeta, IDLE)[0].as_uri(), "steps": [cuadro.as_uri() for cuadro in baile],
                      "rig": piezas.as_uri() if baile and (piezas / ESCENA).is_file() else ""})
    return gatos


# Cómo se llaman las que no se llaman como su carpeta: por las tildes, o porque su otra forma tiene otro nombre.
NOMBRES = {
    "atropos": ("Átropos",), "camaleon": ("Camaleón",), "ciborg_svg": ("Cíborg",), "cuter": ("Cúter",),
    "iride": ("Íride",), "jesus": ("Jesús", "Jesucristo"), "julius": ("Julius", "Lucius"), "santa_y_krampus": ("Santa", "Krampus"),
    "satanas": ("Lucifer", "Satanás"), "serafin": ("Serafín",), "silbon": ("Silbón",),
}


def nombres(name: str, otra: bool = False) -> tuple[str, ...]:
    """Los nombres por los que responde una mascota; el primero, el de la forma en la que está."""
    etiqueta = " ".join(p if p in {"y", "con", "de"} else p[:1].upper() + p[1:] for p in cat_label(name).split())
    suyos = NOMBRES.get(name, (etiqueta,))
    # «Lobo Oveja» también es «Lobo».
    return tuple(dict.fromkeys((*(suyos[::-1] if otra else suyos), etiqueta, etiqueta.split()[0]))) if etiqueta else ()


def cat_label(name: str) -> str:
    words = name.replace("-", " ").replace("_", " ").split()
    if len(words) > 1 and words[-1].lower() == "svg":
        words.pop()
    label = " ".join(words)
    return label[:1].upper() + label[1:]  # «CC» conserva sus mayúsculas


def cat_choices() -> tuple[tuple[str, str], ...]:
    return tuple((name, cat_label(name)) for name in available_cats())


def idle_uri(name: str) -> str:
    """Primer cuadro de reposo de un gato existente (vista previa en Configuración)."""
    if name not in available_cats():
        return ""
    return cuadros(cats_root() / name, IDLE)[0].as_uri()


def saludo(name: str) -> dict[str, object]:
    """El saludo de un gato existente: sus cuadros y, si va por piezas, su carpeta."""
    if name not in available_cats():
        return {"frames": [], "rig": ""}
    gato = cargar_gato(cats_root() / name)
    piezas = gato.fluidos.get(SALUDAR)
    return {"frames": [cuadro.as_uri() for cuadro in gato.estados.get(SALUDAR, ())],
            "rig": piezas[0].as_uri() if piezas else ""}
