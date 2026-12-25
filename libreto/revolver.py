"""El disparo del radial de apps, que es un revólver.

    python3 libreto/revolver.py shell/assets/revolver

Los otros dos sonidos de esa carpeta son del usuario, pasados a mono, 16 bits y
48 kHz con ffmpeg: ``spin.wav`` (el tambor al abrir) y ``change.wav`` (cambio de
app, sin su silencio inicial). Se pueden cambiar por otros con el mismo formato;
el giro de ``RadialLauncherWindow.qml`` (``entrance``) sigue la curva de ``spin.wav``.
"""
from pathlib import Path
import sys
import wave

import numpy as np

RATE = 48000


def _soften(noise, cutoff):
    kernel = np.exp(-2 * np.pi * cutoff / RATE * np.arange(int(RATE / cutoff)))
    out = np.convolve(noise, kernel)[:len(noise)]
    return out / np.abs(out).max()


def _finish(wave, volume):
    fade = min(len(wave), RATE // 100)
    wave[-fade:] *= np.linspace(1, 0, fade)
    return (wave / np.abs(wave).max() * volume).astype(np.float32)


def disparo(volume: float = 0.62):
    """The crack, the blast behind it, the thump in the chest and the room."""
    t = np.arange(int(0.75 * RATE)) / RATE
    noise = np.random.default_rng(11).uniform(-1, 1, len(t))
    pitch = 48 + 135 * np.exp(-t / 0.028)
    thump = np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * np.exp(-t / 0.085)
    blast = _soften(noise, 1900) * np.exp(-t / 0.05)
    room = _soften(noise[::-1], 650) * np.exp(-t / 0.17) * (1 - np.exp(-t / 0.02))
    wave = 1.2 * noise * np.exp(-t / 0.005) + 1.5 * blast + 1.1 * thump + 0.45 * room
    echo = int(0.085 * RATE)
    wave[echo:] += 0.16 * wave[:-echo].copy()
    return _finish(np.tanh(1.9 * wave), volume)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for name, sound in {"shot": disparo()}.items():
        with wave.open(str(folder / f"{name}.wav"), "wb") as out:
            out.setparams((1, 2, RATE, 0, "NONE", ""))
            out.writeframes((sound * 32767).astype("<i2").tobytes())
