"""Shared values for adaptive color capture. No GTK."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ColorMode(str, Enum):
    OFF = "off"
    WALLPAPER = "wallpaper"
    SCREEN = "screen"
    WINDOW = "window"
    MANUAL = "manual"


CAPTURE_MODES = frozenset({ColorMode.WALLPAPER, ColorMode.SCREEN, ColorMode.WINDOW})


class CaptureSkipped(Exception):
    """The source refused this request. The previous palette stays."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class CaptureRequest:
    """Already clipped. The source does not decide what to exclude."""

    mode: ColorMode
    monitor_name: str
    region: tuple[int, int, int, int] | None
    window_address: str
    window_app_id: str
    toplevel_id: str
    wallpaper_id: str
    generation: int


@dataclass(frozen=True)
class ColorSample:
    """Downscaled RGB8. Drop it after the swatches are extracted."""

    width: int
    height: int
    pixels: bytes
    monitor_name: str
    generation: int


@dataclass(frozen=True)
class Swatch:
    hex: str
    weight: float


@dataclass(frozen=True)
class OutputFrame:
    """One Hyprland monitor, in compositor pixels."""

    name: str
    x: int
    y: int
    width: int
    height: int
    # left, top, right, bottom. Hyprland 0.57 `reserved` uses this order.
    reserved: tuple[int, int, int, int] = (0, 0, 0, 0)
