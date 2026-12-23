"""Qué es un tema y cómo se lee de ``themes/<nombre>.toml``. No aplica nada.

Un tema necesita tres colores: ``background``, ``primary`` y ``accent``. Los demás
se deducen de ellos, y cualquiera se puede fijar en el archivo. El resto de
secciones tiene valores de serie.
"""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

from . import escenas

_HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
REQUIRED_COLORS = ("background", "primary", "accent")


@dataclass(frozen=True)
class ThemeColors:
    background: str
    surface: str
    surface_alt: str
    surface_hover: str
    surface_active: str
    primary: str
    secondary: str
    accent: str
    text: str
    text_muted: str
    text_disabled: str
    border: str
    border_active: str
    success: str
    warning: str
    error: str
    info: str


@dataclass(frozen=True)
class ThemeEffects:
    blur: int
    opacity: float
    background: str = escenas.PREDETERMINADA


@dataclass(frozen=True)
class ThemeShape:
    radius: int


@dataclass(frozen=True)
class ThemeAnimation:
    enabled: bool
    duration: int


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    colors: ThemeColors
    effects: ThemeEffects
    shape: ThemeShape
    animation: ThemeAnimation

    @property
    def spectrum_palette(self) -> tuple[str, str, str]:
        return (self.colors.primary, self.colors.secondary, self.colors.accent)


@dataclass(frozen=True)
class CatalogEntry:
    """Un archivo de ``themes/``: su tema, o por qué no se puede usar."""
    key: str
    theme: Theme | None
    error: str = ""


_SECTIONS = {
    "meta": {"name"},
    "colors": {field.name for field in fields(ThemeColors)},
    "effects": {"background", "blur", "opacity"},
    "shape": {"radius"},
    "animation": {"enabled", "duration"},
}


def discover_themes(directory: Path) -> dict[str, Path]:
    """Temas de la carpeta. Los que empiezan por ``_`` o ``.`` no cuentan."""
    if not directory.is_dir():
        return {}
    return {
        path.stem: path
        for path in sorted(directory.glob("*.toml"))
        if path.is_file() and not path.name.startswith((".", "_"))
    }


def theme_catalog(directory: Path) -> tuple[CatalogEntry, ...]:
    entries = []
    for key, path in discover_themes(directory).items():
        try:
            entries.append(CatalogEntry(key, load_theme(path)))
        except ValueError as error:
            entries.append(CatalogEntry(key, None, str(error)))
    return tuple(entries)


def load_theme(path: Path, *, key: str | None = None) -> Theme:
    try:
        payload = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError(f"no se puede leer {path.name}: {error}") from error

    # Un nombre mal escrito se avisa: si no, el valor deducido taparía el fallo.
    for section, values in payload.items():
        if section not in _SECTIONS or not isinstance(values, dict):
            raise ValueError(f"[{section}] no es una sección de los temas")
        for name in values:
            if name not in _SECTIONS[section]:
                raise ValueError(f"{section}.{name} no existe; opciones: {', '.join(sorted(_SECTIONS[section]))}")

    meta = payload.get("meta", {})
    effects = payload.get("effects", {})
    shape = payload.get("shape", {})
    animation = payload.get("animation", {})

    name = meta.get("name", path.stem.replace("-", " ").replace("_", " ").title())
    if not isinstance(name, str) or not name.strip():
        raise ValueError("meta.name debe ser un texto")
    background = effects.get("background", escenas.PREDETERMINADA)
    if background not in escenas.nombres():
        raise ValueError(f"effects.background debe ser uno de: {', '.join(escenas.nombres())}")
    enabled = animation.get("enabled", True)
    if not isinstance(enabled, bool):
        raise ValueError("animation.enabled debe ser true o false")

    return Theme(
        key=key or path.stem,
        name=name.strip(),
        colors=_colors(payload.get("colors", {})),
        effects=ThemeEffects(
            blur=int(_number(effects, "blur", 8, 0, 64, whole=True)),
            opacity=_number(effects, "opacity", 0.94, 0.2, 1.0),
            background=background,
        ),
        shape=ThemeShape(radius=int(_number(shape, "radius", 12, 0, 48, whole=True))),
        animation=ThemeAnimation(
            enabled=enabled,
            duration=int(_number(animation, "duration", 160, 0, 5000, whole=True)),
        ),
    )


def validated_colors(colors: ThemeColors) -> ThemeColors:
    return ThemeColors(**{field.name: _hex(field.name, getattr(colors, field.name)) for field in fields(ThemeColors)})


def _colors(given: dict) -> ThemeColors:
    values = {name: _hex(name, value) for name, value in given.items()}
    for name in REQUIRED_COLORS:
        if name not in values:
            raise ValueError(f"falta colors.{name}")
    return ThemeColors(**(_derived(*(values[name] for name in REQUIRED_COLORS)) | values))


def _derived(background: str, primary: str, accent: str) -> dict[str, str]:
    """Paleta completa a partir de tres colores, con las proporciones de Space."""
    light = _luminance(background) > 0.4
    text = _mix("#14161F" if light else "#F1F2F8", primary, 0.06)
    return {
        "background": background, "primary": primary, "accent": accent,
        "secondary": _mix(primary, accent, 0.4),
        "surface": _mix(background, primary, 0.06),
        "surface_alt": _mix(background, primary, 0.10),
        "surface_hover": _mix(background, primary, 0.16),
        "surface_active": _mix(background, primary, 0.26),
        "border": _mix(background, primary, 0.30),
        "border_active": _mix(background, primary, 0.65),
        "text": text,
        "text_muted": _mix(_mix(text, background, 0.28 if light else 0.36), primary, 0.12),
        "text_disabled": _mix(_mix(text, background, 0.62), primary, 0.08),
        **({"success": "#0B6B49", "warning": "#7A5000", "error": "#B02445", "info": "#1F66B8"} if light else
           {"success": "#5CE6A8", "warning": "#F5C76B", "error": "#FF6B8A", "info": "#65B7FF"}),
    }


def _hex(name: str, value: object) -> str:
    if not isinstance(value, str) or not _HEX_COLOR.fullmatch(value):
        raise ValueError(f"colors.{name} debe ser un color #RRGGBB")
    return value.upper()


def _channels(color: str) -> tuple[int, int, int]:
    return tuple(int(color[index:index + 2], 16) for index in (1, 3, 5))  # type: ignore[return-value]


def _mix(a: str, b: str, amount: float) -> str:
    return "#" + "".join(f"{round(x + (y - x) * amount):02X}" for x, y in zip(_channels(a), _channels(b)))


def _luminance(color: str) -> float:
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (v / 255 for v in _channels(color))]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _number(section: dict, name: str, default: float, minimum: float, maximum: float, *, whole: bool = False) -> float:
    value = section.get(name, default)
    if isinstance(value, bool) or not isinstance(value, int if whole else (int, float)):
        raise ValueError(f"{name} debe ser un número{' entero' if whole else ''}")
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} debe estar entre {minimum} y {maximum}")
    return value if whole else float(value)
