"""Copy SDDM backgrounds into the theme staging tree with safe filenames."""

from __future__ import annotations

import hashlib
import io
import json
import math
import shutil
from pathlib import Path

_ALLOWED_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp"})


def install_background(source: Path, backgrounds_dir: Path) -> str:
    """Copy ``source`` into ``backgrounds_dir`` and return a theme-relative path.

    The destination name is ASCII-safe (hash + original suffix) so SDDM never
    depends on spaces or Unicode in the filename. The source path may contain
    both.
    """
    source = Path(source).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(str(source))

    suffix = source.suffix.casefold()
    if suffix not in _ALLOWED_SUFFIXES:
        raise ValueError(f"unsupported background type: {suffix or '(none)'}")

    backgrounds_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(str(source).encode("utf-8")).hexdigest()[:16]
    dest_name = f"user-{digest}{suffix}"
    dest = backgrounds_dir / dest_name
    shutil.copy2(source, dest)
    return f"Backgrounds/{dest_name}"


def clear_user_backgrounds(backgrounds_dir: Path) -> None:
    """Remove previously staged user-* backgrounds (keep other assets)."""
    if not backgrounds_dir.is_dir():
        return
    for path in backgrounds_dir.glob("user-*"):
        if path.is_file():
            try:
                path.unlink()
            except OSError:
                pass


def render_avatar(source: Path, crop: object, dest: Path, *, size: int = 384) -> None:
    """Write ``source`` as a circular PNG with the framing chosen in Settings.

    Same geometry as ``CircleImage.qml``: x/y pick the visible part, zoom >= 1.
    """
    import cairo
    import gi

    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf

    try:
        data = json.loads(str(crop)) if crop else {}
    except json.JSONDecodeError:
        data = {}
    data = data if isinstance(data, dict) else {}

    def number(key: str, default: float, low: float, high: float) -> float:
        try:
            value = float(data.get(key, default))
        except (TypeError, ValueError):
            return default
        return max(low, min(high, value)) if math.isfinite(value) else default

    pixbuf = GdkPixbuf.Pixbuf.new_from_file(str(source))
    pixbuf = pixbuf.apply_embedded_orientation() or pixbuf
    width, height = pixbuf.get_width(), pixbuf.get_height()
    scale = size / min(width, height) * number("zoom", 1, 1, 4)
    # Scaled here: cairo alone would alias a big photo.
    width, height = max(size, round(width * scale)), max(size, round(height * scale))
    pixbuf = pixbuf.scale_simple(width, height, GdkPixbuf.InterpType.BILINEAR)

    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    context = cairo.Context(surface)
    context.arc(size / 2, size / 2, size / 2, 0, 2 * math.pi)
    context.clip()
    _saved, png = pixbuf.save_to_bufferv("png", [], [])
    context.set_source_surface(
        cairo.ImageSurface.create_from_png(io.BytesIO(png)), (size - width) * number("x", 0.5, 0, 1), (size - height) * number("y", 0.5, 0, 1)
    )
    context.paint()
    surface.write_to_png(str(dest))
