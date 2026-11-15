"""Quantize a downscaled sample into a few representative swatches. No GTK."""

from __future__ import annotations

import numpy as np

from .types import ColorSample, Swatch

_MERGE_DISTANCE = 40.0
_MIN_SHARE = 0.02


def extract(sample: ColorSample, *, limit: int = 5) -> tuple[Swatch, ...]:
    count = sample.width * sample.height
    if count <= 0 or len(sample.pixels) != count * 3 or limit <= 0:
        return ()
    raw = np.frombuffer(sample.pixels, dtype=np.uint8)
    pixels = raw.reshape(-1, 3)
    quantized = pixels // 16
    keys = (
        quantized[:, 0].astype(np.int32) * 256
        + quantized[:, 1].astype(np.int32) * 16
        + quantized[:, 2].astype(np.int32)
    )
    histogram = np.bincount(keys, minlength=4096)
    order = np.argsort(histogram, kind="stable")[::-1]
    accepted: list[list[float]] = []
    for key in order:
        weight = int(histogram[int(key)])
        if weight <= 0:
            break
        if accepted and weight / count < _MIN_SHARE:
            break
        red, green, blue = _bucket_center(int(key))
        merged = False
        for bucket in accepted:
            if _distance(bucket[0], bucket[1], bucket[2], red, green, blue) <= _MERGE_DISTANCE:
                _blend(bucket, red, green, blue, weight)
                merged = True
                break
        if merged:
            continue
        if len(accepted) >= limit:
            continue
        accepted.append([float(red), float(green), float(blue), float(weight)])
    accepted.sort(key=lambda item: item[3], reverse=True)
    return tuple(
        Swatch(hex=_to_hex(item[0], item[1], item[2]), weight=item[3] / count)
        for item in accepted
    )


def _bucket_center(key: int) -> tuple[int, int, int]:
    return (
        (key // 256) * 16 + 8,
        ((key // 16) % 16) * 16 + 8,
        (key % 16) * 16 + 8,
    )


def _blend(bucket: list[float], red: int, green: int, blue: int, weight: int) -> None:
    total = bucket[3] + weight
    bucket[0] = (bucket[0] * bucket[3] + red * weight) / total
    bucket[1] = (bucket[1] * bucket[3] + green * weight) / total
    bucket[2] = (bucket[2] * bucket[3] + blue * weight) / total
    bucket[3] = total


def _distance(red: float, green: float, blue: float, other_red: float, other_green: float, other_blue: float) -> float:
    return (
        (red - other_red) ** 2
        + (green - other_green) ** 2
        + (blue - other_blue) ** 2
    ) ** 0.5


def _to_hex(red: float, green: float, blue: float) -> str:
    channels = (int(round(red)), int(round(green)), int(round(blue)))
    clamped = tuple(min(255, max(0, channel)) for channel in channels)
    return "#{:02X}{:02X}{:02X}".format(*clamped)
