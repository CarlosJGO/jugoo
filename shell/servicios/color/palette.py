"""Turn swatches into ThemeColors. Does not capture, and does not touch GTK itself.

Importing ThemeColors loads the theme module. These functions never open a display.
"""

from __future__ import annotations

from collections.abc import Mapping

from ...ui.theme import Theme, ThemeColors
from .types import Swatch

_LOCKED = ("success", "warning", "error", "info")
_RUNTIME = (
    "background",
    "surface",
    "surface_alt",
    "surface_hover",
    "surface_active",
    "primary",
    "secondary",
    "accent",
    "text",
    "text_muted",
    "text_disabled",
    "border",
    "border_active",
)
_TEXT_CONTRAST = 4.5
_MUTED_CONTRAST = 3.0
_ACCENT_CONTRAST = 3.0
_CHROMA_FLOOR = 0.18
_FIELD_DISTANCE = 40.0

Rgb = tuple[float, float, float]


def roles(base: Theme, swatches: tuple[Swatch, ...], *, chroma: float = 0.85) -> ThemeColors:
    """Build a runtime palette. Status colors and the base accents survive a gray scene.

    ``chroma`` is 0–1. A colored field keeps its hue; a real gray stays gray.
    """
    if not swatches:
        return base.colors
    field = _field_rgb(swatches)
    background, light = _fit_background(field, chroma)
    chromatic = _chromatic(swatches, field)
    if chromatic:
        primary = _fit_accent(_hex_to_rgb(chromatic[0].hex))
        if len(chromatic) > 1:
            secondary = _fit_accent(_hex_to_rgb(chromatic[1].hex))
        else:
            secondary = _rotate(primary, 28.0)
        accent = _rotate(primary, 52.0)
    else:
        primary = _hex_to_rgb(base.colors.primary)
        secondary = _hex_to_rgb(base.colors.secondary)
        accent = _hex_to_rgb(base.colors.accent)
    primary = _contrast_against(primary, background, _ACCENT_CONTRAST, light_bg=light)
    secondary = _contrast_against(secondary, background, _ACCENT_CONTRAST, light_bg=light)
    accent = _contrast_against(accent, background, _ACCENT_CONTRAST, light_bg=light)
    return _assemble(base.colors, background, light, primary, secondary, accent)


def roles_from_manual(base: Theme, overrides: Mapping[str, str]) -> ThemeColors:
    """Keep locked roles and reject a bad hex. Contrast is repaired before return."""
    colors = {name: getattr(base.colors, name) for name in (*_RUNTIME, *_LOCKED)}
    for name, value in overrides.items():
        if name in _LOCKED or name not in _RUNTIME:
            continue
        colors[name] = _normalize_hex(value)
    background = _hex_to_rgb(colors["background"])
    light = _prefers_dark_ink(background)
    primary = _contrast_against(
        _hex_to_rgb(colors["primary"]), background, _ACCENT_CONTRAST, light_bg=light
    )
    secondary = _contrast_against(
        _hex_to_rgb(colors["secondary"]), background, _ACCENT_CONTRAST, light_bg=light
    )
    accent = _contrast_against(
        _hex_to_rgb(colors["accent"]), background, _ACCENT_CONTRAST, light_bg=light
    )
    return _assemble(base.colors, background, light, primary, secondary, accent)


def contrast_hex(left: str, right: str) -> float:
    return contrast_ratio(_hex_to_rgb(left), _hex_to_rgb(right))


def saturation_hex(color: str) -> float:
    _hue, saturation, _lightness = _rgb_to_hsl(*_hex_to_rgb(color))
    return saturation


def ensure_readable(colors: ThemeColors) -> ThemeColors:
    """Rebuild text and accents so they stay readable on ``colors.background``.

    A straight RGB fade between a dark palette and a light one crosses a band
    where text and background share the same grey. Icons that follow
    ``shell_text_*`` / ``shell_accent`` go with them. Call this after any mix.
    """
    background = _hex_to_rgb(colors.background)
    light = _prefers_dark_ink(background)
    surface = _surfaces(background, light)[0]
    primary = _hex_to_rgb(colors.primary)
    secondary = _hex_to_rgb(colors.secondary)
    accent = _hex_to_rgb(colors.accent)
    for anchor in (background, surface):
        ink = _prefers_dark_ink(anchor)
        primary = _contrast_against(primary, anchor, _ACCENT_CONTRAST, light_bg=ink)
        secondary = _contrast_against(secondary, anchor, _ACCENT_CONTRAST, light_bg=ink)
        accent = _contrast_against(accent, anchor, _ACCENT_CONTRAST, light_bg=ink)
    return _assemble(colors, background, light, primary, secondary, accent)


def _assemble(
    base: ThemeColors,
    background: Rgb,
    light: bool,
    primary: Rgb,
    secondary: Rgb,
    accent: Rgb,
) -> ThemeColors:
    surface, surface_alt, surface_hover, surface_active = _surfaces(background, light)
    # Labels and symbolic icons sit on the module surface; pick ink per anchor.
    surface_light = _prefers_dark_ink(surface)
    text = _readable_text(surface, surface_light)
    if contrast_ratio(text, background) < _TEXT_CONTRAST:
        text = _readable_text(background, light)
    muted = _contrast_against(
        _mix(text, surface, 0.42), surface, _MUTED_CONTRAST, light_bg=surface_light
    )
    if contrast_ratio(muted, background) < _MUTED_CONTRAST:
        muted = _contrast_against(
            _mix(text, background, 0.42), background, _MUTED_CONTRAST, light_bg=light
        )
    disabled = _mix(text, surface, 0.62)
    border = _mix(surface, primary, 0.28)
    border_active = _mix(primary, accent, 0.45)
    return ThemeColors(
        background=_rgb_to_hex(background),
        surface=_rgb_to_hex(surface),
        surface_alt=_rgb_to_hex(surface_alt),
        surface_hover=_rgb_to_hex(surface_hover),
        surface_active=_rgb_to_hex(surface_active),
        primary=_rgb_to_hex(primary),
        secondary=_rgb_to_hex(secondary),
        accent=_rgb_to_hex(accent),
        text=_rgb_to_hex(text),
        text_muted=_rgb_to_hex(muted),
        text_disabled=_rgb_to_hex(disabled),
        border=_rgb_to_hex(border),
        border_active=_rgb_to_hex(border_active),
        success=base.success,
        warning=base.warning,
        error=base.error,
        info=base.info,
    )


def _chromatic(swatches: tuple[Swatch, ...], field: Rgb) -> tuple[Swatch, ...]:
    field_saturation = _rgb_to_hsl(*field)[1]
    picked: list[Swatch] = []
    for swatch in swatches:
        rgb = _hex_to_rgb(swatch.hex)
        saturation = _rgb_to_hsl(*rgb)[1]
        if saturation < _CHROMA_FLOOR:
            continue
        if _distance(rgb, field) < _FIELD_DISTANCE and saturation < field_saturation + 0.15:
            continue
        picked.append(swatch)
    picked.sort(
        key=lambda swatch: swatch.weight * (0.25 + _rgb_to_hsl(*_hex_to_rgb(swatch.hex))[1]),
        reverse=True,
    )
    return tuple(picked)


def _field_rgb(swatches: tuple[Swatch, ...]) -> Rgb:
    """Heaviest color, unless it is a dark gray sitting on a real colored area."""
    field = _hex_to_rgb(swatches[0].hex)
    hue, saturation, lightness = _rgb_to_hsl(*field)
    if saturation >= 0.16 or lightness >= 0.62:
        return field
    for swatch in swatches[1:]:
        if swatch.weight < 0.15:
            continue
        other = _hex_to_rgb(swatch.hex)
        other_hue, other_saturation, _other_light = _rgb_to_hsl(*other)
        if other_saturation < 0.22:
            continue
        return _hsl_to_rgb(other_hue, max(saturation, other_saturation), lightness)
    return field


def _fit_background(rgb: Rgb, chroma: float) -> tuple[Rgb, bool]:
    """Keep the bar dark or light, and keep a tint when the source actually has one."""
    chroma = _clamp(chroma, 0.0, 1.0)
    hue, saturation, lightness = _rgb_to_hsl(*rgb)
    light = lightness >= 0.62
    if light:
        lightness = _clamp(lightness, 0.88, 0.96)
        saturation = min(saturation, 0.08 + 0.24 * chroma)
    elif saturation >= 0.18:
        lightness = _clamp(lightness, 0.06, 0.18)
        saturation = _clamp(saturation, 0.32 * chroma, 0.24 + 0.36 * chroma)
    else:
        lightness = _clamp(lightness, 0.06, 0.18)
        saturation = min(saturation, 0.12)
    return _hsl_to_rgb(hue, saturation, lightness), light


def _fit_accent(rgb: Rgb) -> Rgb:
    hue, saturation, lightness = _rgb_to_hsl(*rgb)
    return _hsl_to_rgb(hue, _clamp(saturation, 0.35, 0.72), _clamp(lightness, 0.42, 0.68))


def _rotate(rgb: Rgb, degrees: float) -> Rgb:
    hue, saturation, lightness = _rgb_to_hsl(*rgb)
    return _hsl_to_rgb(hue + degrees, saturation, lightness)


def _surfaces(background: Rgb, light: bool) -> tuple[Rgb, Rgb, Rgb, Rgb]:
    hue, saturation, lightness = _rgb_to_hsl(*background)
    levels = []
    for shift in (0.035, 0.06, 0.085, 0.11):
        level = lightness - shift if light else lightness + shift
        levels.append(_hsl_to_rgb(hue, saturation, _clamp(level, 0.02, 0.98)))
    return levels[0], levels[1], levels[2], levels[3]


def _prefers_dark_ink(background: Rgb) -> bool:
    """True when near-black ink beats near-white on this background.

    WCAG relative luminance of a mid grey is still ``dark`` (< 0.4), so a
    luminance cut wrongly keeps white text while the bar is already pale.
    """
    dark = (0.09, 0.09, 0.11)
    bright = (0.91, 0.91, 0.95)
    return contrast_ratio(dark, background) >= contrast_ratio(bright, background)


def _readable_text(background: Rgb, light: bool | None = None) -> Rgb:
    if light is None:
        light = _prefers_dark_ink(background)
    text = (0.09, 0.09, 0.11) if light else (0.91, 0.91, 0.95)
    toward = (0.0, 0.0, 0.0) if light else (1.0, 1.0, 1.0)
    for _step in range(8):
        if contrast_ratio(text, background) >= _TEXT_CONTRAST:
            return text
        text = _mix(text, toward, 0.35)
    return toward


def _contrast_against(rgb: Rgb, background: Rgb, minimum: float, *, light_bg: bool) -> Rgb:
    hue, saturation, lightness = _rgb_to_hsl(*rgb)
    for _step in range(12):
        current = _hsl_to_rgb(hue, saturation, lightness)
        if contrast_ratio(current, background) >= minimum:
            return current
        lightness = _clamp(lightness + (-0.04 if light_bg else 0.04), 0.22, 0.82)
    return _hsl_to_rgb(hue, saturation, lightness)


def _normalize_hex(value: str) -> str:
    text = str(value).strip()
    if len(text) != 7 or not text.startswith("#"):
        raise ValueError(f"color must be #RRGGBB, got {value!r}")
    try:
        int(text[1:], 16)
    except ValueError as error:
        raise ValueError(f"color must be #RRGGBB, got {value!r}") from error
    return text.upper()


def contrast_ratio(left: Rgb, right: Rgb) -> float:
    lighter = max(_relative_luminance(left), _relative_luminance(right))
    darker = min(_relative_luminance(left), _relative_luminance(right))
    return (lighter + 0.05) / (darker + 0.05)


def _relative_luminance(rgb: Rgb) -> float:
    red, green, blue = (_linearize(channel) for channel in rgb)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _linearize(channel: float) -> float:
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def _mix(left: Rgb, right: Rgb, amount: float) -> Rgb:
    keep = 1.0 - amount
    return (
        left[0] * keep + right[0] * amount,
        left[1] * keep + right[1] * amount,
        left[2] * keep + right[2] * amount,
    )


def _distance(left: Rgb, right: Rgb) -> float:
    return (
        ((left[0] - right[0]) * 255) ** 2
        + ((left[1] - right[1]) * 255) ** 2
        + ((left[2] - right[2]) * 255) ** 2
    ) ** 0.5


def _clamp(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


def _hex_to_rgb(color: str) -> Rgb:
    value = _normalize_hex(color)
    return tuple(int(value[index:index + 2], 16) / 255.0 for index in (1, 3, 5))  # type: ignore[return-value]


def _rgb_to_hex(rgb: Rgb) -> str:
    channels = tuple(min(255, max(0, int(round(channel * 255)))) for channel in rgb)
    return "#{:02X}{:02X}{:02X}".format(*channels)


def _rgb_to_hsl(red: float, green: float, blue: float) -> tuple[float, float, float]:
    high = max(red, green, blue)
    low = min(red, green, blue)
    lightness = (high + low) / 2.0
    delta = high - low
    if delta == 0:
        return 0.0, 0.0, lightness
    saturation = delta / (1.0 - abs(2.0 * lightness - 1.0))
    if high == red:
        hue = ((green - blue) / delta) % 6.0
    elif high == green:
        hue = (blue - red) / delta + 2.0
    else:
        hue = (red - green) / delta + 4.0
    return hue * 60.0, saturation, lightness


def _hsl_to_rgb(hue: float, saturation: float, lightness: float) -> Rgb:
    chroma = (1.0 - abs(2.0 * lightness - 1.0)) * saturation
    sector = (hue % 360.0) / 60.0
    secondary = chroma * (1.0 - abs(sector % 2.0 - 1.0))
    if sector < 1:
        red, green, blue = chroma, secondary, 0.0
    elif sector < 2:
        red, green, blue = secondary, chroma, 0.0
    elif sector < 3:
        red, green, blue = 0.0, chroma, secondary
    elif sector < 4:
        red, green, blue = 0.0, secondary, chroma
    elif sector < 5:
        red, green, blue = secondary, 0.0, chroma
    else:
        red, green, blue = chroma, 0.0, secondary
    match = lightness - chroma / 2.0
    return red + match, green + match, blue + match
