"""Short sounds of the stopwatch/timer window, generated here and played in-process.

One playback stream stays open while the clock is ticking. A ``pw-play`` per
second would create and destroy a stream each time, and every one of those
wakes Jugoo's audio service (four ``pactl`` queries). Writing to an open stream
wakes nobody.
"""

from __future__ import annotations

from array import array
import ctypes
import math
import queue
import random
import threading

RATE = 48000
# With nothing to play for this long the stream is closed.
_IDLE_SEC = 3.0
_NO_VALUE = 0xFFFFFFFF


def _pcm(seconds: float, sample) -> bytes:
    return array("h", (
        round(32767 * max(-1.0, min(1.0, sample(n / RATE)))) for n in range(int(seconds * RATE))
    )).tobytes()


def chasquido(volume: float = 0.5, pitch: float = 1.0) -> bytes:
    """A finger snap: a very short burst of noise and the hollow knock behind it."""
    noise = random.Random(7)

    def sample(t: float) -> float:
        burst = noise.uniform(-1, 1) * math.exp(-t / 0.0014)
        knock = (0.55 * math.sin(2 * math.pi * 1850 * pitch * t) * math.exp(-t / 0.006)
                 + 0.35 * math.sin(2 * math.pi * 3100 * pitch * t) * math.exp(-t / 0.003))
        return volume * (0.6 * burst + knock)

    return _pcm(0.05, sample)


def campana(volume: float = 0.4) -> bytes:
    """Two bell notes and a rest: one round of the alarm (it is repeated)."""

    def note(t: float, freq: float) -> float:
        if t < 0:
            return 0.0
        return math.exp(-t / 0.16) * min(1.0, t / 0.003) * (
            math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(2 * math.pi * freq * 2.76 * t))

    return _pcm(0.9, lambda t: volume * 0.7 * (note(t, 1046.5) + note(t - 0.18, 1568.0)))


class _Spec(ctypes.Structure):
    _fields_ = [("format", ctypes.c_int), ("rate", ctypes.c_uint32), ("channels", ctypes.c_uint8)]


class _Buffer(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint32) for name in ("maxlength", "tlength", "prebuf", "minreq", "fragsize")]


class _Stream:
    """Playback through libpulse-simple (pipewire-pulse or PulseAudio)."""

    def __init__(self, name: str = "Cronómetro", latency_ms: int = 100) -> None:
        lib = ctypes.CDLL("libpulse-simple.so.0")
        lib.pa_simple_new.restype = ctypes.c_void_p
        lib.pa_simple_new.argtypes = [
            ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p,
            ctypes.POINTER(_Spec), ctypes.c_void_p, ctypes.POINTER(_Buffer), ctypes.POINTER(ctypes.c_int)]
        lib.pa_simple_write.argtypes = [
            ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_int)]
        lib.pa_simple_free.argtypes = [ctypes.c_void_p]
        self._lib = lib
        self._error = ctypes.c_int(0)
        # prebuf: after a silence, playback starts again as soon as 5 ms are
        # written. With 0 the server drops whatever arrives after the silence.
        buffer = _Buffer(_NO_VALUE, RATE * latency_ms // 1000 * 2, RATE // 200 * 2, _NO_VALUE, _NO_VALUE)
        self._handle = lib.pa_simple_new(
            None, b"Jugoo", 1, None, name.encode(),
            ctypes.byref(_Spec(3, RATE, 1)), None, ctypes.byref(buffer), ctypes.byref(self._error))
        if not self._handle:
            raise OSError(f"libpulse: error {self._error.value}")

    def write(self, data: bytes) -> None:
        if self._lib.pa_simple_write(self._handle, data, len(data), ctypes.byref(self._error)) < 0:
            raise OSError(f"libpulse: error {self._error.value}")

    def close(self) -> None:
        self._lib.pa_simple_free(self._handle)


class Sonidos:
    """Plays from its own thread, so the clock never waits for the audio server."""

    def __init__(self, open_stream=_Stream) -> None:
        self._open_stream = open_stream
        self._queue: queue.Queue[bytes | None] = queue.Queue(maxsize=3)
        self._thread: threading.Thread | None = None
        self._warned = False
        # Two pitches, like the tick and the tock of a clock.
        self._clicks = (chasquido(), chasquido(pitch=0.86))
        self._detent = chasquido(volume=0.22, pitch=1.35)
        self._bell = campana()

    def click(self, second: int) -> None:
        self._play(self._clicks[second % 2])

    def detent(self) -> None:
        self._play(self._detent)

    def bell(self) -> None:
        self._play(self._bell)

    def _play(self, data: bytes) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="jugoo-chasquido", daemon=True)
            self._thread.start()
        try:
            self._queue.put_nowait(data)
        except queue.Full:
            pass  # late sounds are worse than a missing one

    def close(self) -> None:
        if self._thread is not None:
            self._queue.put(None)
            self._thread.join(timeout=2.0)
            self._thread = None

    def _run(self) -> None:
        stream = None
        while True:
            try:
                data = self._queue.get(timeout=_IDLE_SEC if stream else None)
            except queue.Empty:
                stream.close()
                stream = None
                continue
            if data is None:
                break
            try:
                if stream is None:
                    stream = self._open_stream()
                stream.write(data)
            except OSError as error:
                if stream is not None:
                    stream.close()
                    stream = None
                if not self._warned:
                    self._warned = True
                    print(f"shell: cronómetro sin sonido: {error}")
        if stream is not None:
            stream.close()
