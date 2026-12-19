"""Descripciones de los atajos de base: qué hace cada combinación.

Con la configuración Lua, ``hyprctl binds`` no dice qué ejecuta cada atajo (da
el id de una función), así que la descripción sale de aquí, por combinación:

1. Lo que el usuario escribió en Configuración → Atajos
   (``$XDG_DATA_HOME/waybar-shell/atajos-descripciones.json``, fuera de git).
2. La ``description`` que traiga el propio bind en Hyprland
   (``hl.bind(..., { description = "…" })``).
3. ``descripciones.json`` junto a este módulo (en git): las de los atajos que
   vienen de base en hyprConfig y en Jugoo.
4. La etiqueta automática de ``labels.classify_bind`` («Mover foco»…).

Nunca se toca ningún bind: solo se describe.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from ...runtime_paths import shortcut_descriptions_path
from .keys import format_conf_keys, keys_signature

BASE_PATH = Path(__file__).with_name("descripciones.json")
_LIMITE = 160  # caracteres de una descripción


def firma(combinacion: str) -> str:
    """``SUPER + CONTROL + Left`` → ``SUPER+CTRL+←`` (la misma que la de la lista)."""
    partes = [p.strip() for p in combinacion.split("+") if p.strip()]
    if not partes:
        return ""
    *mods, tecla = partes
    return keys_signature(format_conf_keys(" ".join(mods), tecla))


def _expandir(clave: str, texto: str) -> dict[str, str]:
    if "{n}" not in clave:
        return {firma(clave): texto}
    salida = {}
    for tecla in "1234567890":
        numero = "10" if tecla == "0" else tecla
        salida[firma(clave.replace("{n}", tecla))] = texto.replace("{n}", numero)
    return salida


def _leer(ruta: Path) -> dict:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return datos if isinstance(datos, dict) else {}


@lru_cache(maxsize=4)
def _base(ruta: str, _mtime: float) -> tuple[dict[str, str], dict[str, str]]:
    """(descripción, categoría) por firma, de ``{"categorias": {cat: {combinación: texto}}}``."""
    textos: dict[str, str] = {}
    categorias: dict[str, str] = {}
    secciones = _leer(Path(ruta)).get("categorias")
    if not isinstance(secciones, dict):
        return textos, categorias
    for categoria, binds in secciones.items():
        if not isinstance(binds, dict):
            continue
        for clave, texto in binds.items():
            if isinstance(clave, str) and isinstance(texto, str) and texto.strip():
                expandidas = _expandir(clave, texto.strip())
                textos.update(expandidas)
                categorias.update(dict.fromkeys(expandidas, categoria))
    return textos, categorias


def _cargar(ruta: Path | None) -> tuple[dict[str, str], dict[str, str]]:
    ruta = ruta or BASE_PATH
    try:
        mtime = ruta.stat().st_mtime
    except OSError:
        return {}, {}
    return _base(str(ruta), mtime)


def base(ruta: Path | None = None) -> dict[str, str]:
    return _cargar(ruta)[0]


def categorias(ruta: Path | None = None) -> dict[str, str]:
    return _cargar(ruta)[1]


def del_usuario(ruta: Path | None = None) -> dict[str, str]:
    binds = _leer(ruta or shortcut_descriptions_path()).get("binds")
    if not isinstance(binds, dict):
        return {}
    return {firma(k): v.strip() for k, v in binds.items()
            if isinstance(k, str) and isinstance(v, str) and v.strip()}


def guardar(signature: str, texto: str, ruta: Path | None = None) -> None:
    """Guarda la descripción del usuario; vacía o igual a la de base = quitarla."""
    ruta = ruta or shortcut_descriptions_path()
    texto = " ".join((texto or "").split())[:_LIMITE]
    signature = keys_signature(signature)
    if not signature:
        raise ValueError("Atajo sin teclas.")
    actuales = del_usuario(ruta)
    if not texto or texto == base().get(signature):
        actuales.pop(signature, None)
    else:
        actuales[signature] = texto
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_text(json.dumps({"version": 1, "binds": dict(sorted(actuales.items()))},
                              indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(ruta)


def resolver(signature: str, *, de_hyprland: str = "", automatica: str = "",
             usuario: dict[str, str] | None = None, de_base: dict[str, str] | None = None
             ) -> tuple[str, str, bool]:
    """(descripción a mostrar, la que tendría sin la del usuario, ¿editada?)."""
    usuario = del_usuario() if usuario is None else usuario
    de_base = base() if de_base is None else de_base
    defecto = (de_hyprland or "").strip() or de_base.get(signature) or automatica
    propia = usuario.get(signature)
    return (propia or defecto), defecto, bool(propia)
