"""grim capture behind ColorSource. Palette code does not import this module."""

from __future__ import annotations

from collections.abc import Callable
import json
import subprocess
import threading
from typing import Protocol

import numpy as np

from .types import CaptureRequest, CaptureSkipped, ColorMode, ColorSample

MAX_EDGE = 48
_MIN_REGION = 8


class ProcessSlot:
    """The one grim process the service is allowed to kill."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._process: subprocess.Popen[bytes] | None = None

    def track(self, process: subprocess.Popen[bytes]) -> None:
        with self._lock:
            self._process = process

    def clear(self, process: subprocess.Popen[bytes]) -> None:
        with self._lock:
            if self._process is process:
                self._process = None

    def terminate(self) -> None:
        with self._lock:
            process = self._process
        if process is not None and process.poll() is None:
            process.terminate()


class ColorSource(Protocol):
    def capture(self, request: CaptureRequest) -> ColorSample:
        """Return a downscaled sample or raise CaptureSkipped."""


Resolver = Callable[[str], str]
Runner = Callable[[list[str], ProcessSlot], bytes]


def stable_id_for_address(clients: list[object], address: str) -> str:
    """Map a Hyprland window address to the id grim -T accepts.

    Hyprland 0.57 puts that id in ``stableId``. It matches
    ``ext_foreign_toplevel_handle_v1.identifier``. The ``address`` field does not.
    """
    wanted = address.lower()
    if not wanted:
        return ""
    for item in clients:
        if not isinstance(item, dict):
            continue
        if str(item.get("address", "")).lower() != wanted:
            continue
        return str(item.get("stableId") or "")
    return ""


def resolve_stable_id(address: str) -> str:
    if not address:
        return ""
    try:
        raw = subprocess.check_output(
            ["hyprctl", "clients", "-j"],
            timeout=2,
            stderr=subprocess.DEVNULL,
        )
        clients = json.loads(raw)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return ""
    if not isinstance(clients, list):
        return ""
    return stable_id_for_address(clients, address)


def build_grim_argv(request: CaptureRequest, toplevel_id: str) -> list[str]:
    argv = ["grim", "-t", "ppm"]
    if request.mode is ColorMode.WINDOW:
        if not toplevel_id:
            raise CaptureSkipped("no-toplevel")
        argv.extend(["-T", toplevel_id])
    else:
        if request.region is None:
            raise CaptureSkipped("no-region")
        origin_x, origin_y, width, height = request.region
        if width < _MIN_REGION or height < _MIN_REGION:
            raise CaptureSkipped("region-too-small")
        argv.extend(["-g", f"{origin_x},{origin_y} {width}x{height}"])
    argv.append("-")
    return argv


def downsample_ppm(payload: bytes, *, max_edge: int = MAX_EDGE) -> tuple[int, int, bytes]:
    """Pick pixels so the long edge is at most ``max_edge``.

    The PPM stays a view. Only the small sample is copied.
    """
    width, height, raster = _ppm_raster(payload)
    out_w, out_h = _fitted_size(width, height, max_edge)
    frame = np.frombuffer(raster, dtype=np.uint8, count=width * height * 3)
    frame = frame.reshape(height, width, 3)
    if out_w == width and out_h == height:
        return width, height, frame.tobytes()
    xs = (np.arange(out_w, dtype=np.intp) * width) // out_w
    ys = (np.arange(out_h, dtype=np.intp) * height) // out_h
    small = np.ascontiguousarray(frame[ys[:, None], xs])
    if small.size == 0:
        raise CaptureSkipped("empty")
    return out_w, out_h, small.tobytes()


def _fitted_size(width: int, height: int, max_edge: int) -> tuple[int, int]:
    if width > max_edge:
        height = max(height * max_edge // width, 1)
        width = max_edge
    if height > max_edge:
        width = max(width * max_edge // height, 1)
        height = max_edge
    return width, height


def _ppm_raster(payload: bytes) -> tuple[int, int, bytes]:
    if not payload.startswith(b"P6"):
        raise CaptureSkipped("not-ppm")
    index = 2
    tokens: list[bytes] = []
    length = len(payload)
    while len(tokens) < 3:
        while index < length and payload[index] in b" \t\r\n":
            index += 1
        if index >= length:
            raise CaptureSkipped("not-ppm")
        if payload[index] == 35:  # '#'
            while index < length and payload[index] != 10:
                index += 1
            continue
        start = index
        while index < length and payload[index] not in b" \t\r\n":
            index += 1
        tokens.append(payload[start:index])
    try:
        width = int(tokens[0])
        height = int(tokens[1])
        maximum = int(tokens[2])
    except ValueError as error:
        raise CaptureSkipped("not-ppm") from error
    if maximum != 255 or width < 1 or height < 1:
        raise CaptureSkipped("not-ppm")
    if index < length and payload[index] in b" \t\r\n":
        index += 1
    raster = payload[index:]
    if len(raster) < width * height * 3:
        raise CaptureSkipped("empty")
    return width, height, raster


def run_grim(argv: list[str], slot: ProcessSlot, *, timeout: float = 3.0) -> bytes:
    try:
        process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError:
        raise CaptureSkipped("grim") from None
    slot.track(process)
    try:
        stdout, _stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.terminate()
        process.communicate(timeout=1)
        raise CaptureSkipped("timeout") from None
    finally:
        slot.clear(process)
    if process.returncode != 0 or not stdout:
        raise CaptureSkipped("grim")
    return stdout


class GrimColorSource:
    def __init__(
        self,
        *,
        resolve: Resolver | None = None,
        run: Runner | None = None,
        slot: ProcessSlot | None = None,
        max_edge: int = MAX_EDGE,
    ) -> None:
        self._resolve = resolve or resolve_stable_id
        self._run = run or run_grim
        self.slot = slot or ProcessSlot()
        self._max_edge = max_edge
        self._cached_address = ""
        self._cached_id = ""

    def capture(self, request: CaptureRequest) -> ColorSample:
        toplevel_id = request.toplevel_id or self._toplevel_id(request)
        try:
            argv = build_grim_argv(request, toplevel_id)
            payload = self._run(argv, self.slot)
        except CaptureSkipped:
            if request.mode is ColorMode.WINDOW and not request.toplevel_id:
                self._cached_address = ""
                self._cached_id = ""
            raise
        width, height, pixels = downsample_ppm(payload, max_edge=self._max_edge)
        return ColorSample(
            width=width,
            height=height,
            pixels=pixels,
            monitor_name=request.monitor_name,
            generation=request.generation,
        )

    def _toplevel_id(self, request: CaptureRequest) -> str:
        if request.mode is not ColorMode.WINDOW:
            return ""
        address = request.window_address
        if address and address == self._cached_address and self._cached_id:
            return self._cached_id
        stable_id = self._resolve(address)
        self._cached_address = address
        self._cached_id = stable_id
        return stable_id
