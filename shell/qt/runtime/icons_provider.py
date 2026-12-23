"""QML image provider: FreeDesktop icon theme names → pixmaps."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote, parse_qs

from PyQt6.QtCore import QSize, Qt, QStandardPaths
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor
from PyQt6.QtQuick import QQuickImageProvider

from ...icons import FALLBACK_ICON

# Jugoo's own two-tone icons, named like the freedesktop ones they replace.
# Workspace icons are not here on purpose: they keep the system theme.
OWN_ICONS = Path(__file__).resolve().parents[2] / "assets" / "icons"


def own_icon(name: str) -> QIcon | None:
    path = OWN_ICONS / f"{name}.svg"
    return QIcon(str(path)) if path.is_file() else None


def configure_icon_theme(name: str = "") -> None:
    roots = QStandardPaths.standardLocations(QStandardPaths.StandardLocation.GenericDataLocation)
    paths = [str(Path(root) / "icons") for root in roots]
    QIcon.setThemeSearchPaths(list(dict.fromkeys(paths + QIcon.themeSearchPaths())))
    QIcon.setFallbackThemeName("Adwaita")
    _warn_if_no_svg_support()
    if name:
        QIcon.setThemeName(name)
    elif not QIcon.themeName():
        QIcon.setThemeName("Adwaita")


_svg_checked = False


def _warn_if_no_svg_support() -> None:
    """Without Qt's SVG plugin, symbolic icons (SVG only) are skipped and the bar
    shows the tinted ``application-x-executable`` silhouette (coloured diamonds)."""
    global _svg_checked
    if _svg_checked:
        return
    _svg_checked = True
    from PyQt6.QtGui import QImageReader
    if b"svg" not in [bytes(f) for f in QImageReader.supportedImageFormats()]:
        import logging
        logging.getLogger(__name__).warning(
            "Qt sin soporte SVG: los iconos saldrán como rombos. "
            "Instala qt6-svg (Arch) o qt6-svg-plugins (Debian), o ejecuta instalar.sh."
        )


class ThemeIconProvider(QQuickImageProvider):
    """``image://themeIcon/<icon-name>`` for AppsView rows and pin/star glyphs."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, identifier: str | None, requested_size: QSize) -> tuple[QPixmap, QSize]:
        name_part, _, query = (identifier or "").partition("?")
        tint = QColor(parse_qs(query).get("tint", [""])[0])
        name = unquote(name_part).strip() or FALLBACK_ICON
        if "/" in name or name.startswith("."):
            # Reject path-like ids; desktop icons are theme names only.
            name = FALLBACK_ICON
        # Only tinted requests are Jugoo's interface; the rest are apps and tray items.
        icon = (own_icon(name) if tint.isValid() else None) or QIcon.fromTheme(name)
        if icon.isNull():
            icon = QIcon.fromTheme(FALLBACK_ICON)
        side = 32
        if requested_size.isValid() and requested_size.width() > 0:
            side = max(requested_size.width(), requested_size.height())
        pixmap = icon.pixmap(QSize(side, side), QIcon.Mode.Normal, QIcon.State.Off)
        if pixmap.isNull():
            pixmap = QPixmap(side, side)
            pixmap.fill(Qt.GlobalColor.transparent)
        if tint.isValid() and not pixmap.isNull():
            painter = QPainter(pixmap)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            painter.fillRect(pixmap.rect(), tint)
            painter.end()
        return pixmap, pixmap.size()
