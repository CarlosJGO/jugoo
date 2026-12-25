"""The radial launcher is a revolver: its cylinder spinning, each change and the shot.

The sounds are ``assets/revolver/*.wav``, mixed in one open stream: the changes
can come every 30 ms and the shot falls on top of the last one, so they cannot
wait for each other to end.
"""

from __future__ import annotations

from array import array
import queue
import sys
import threading
import wave

from ...identity import assets_dir
from .chasquido import RATE, _Stream

# With nothing to play for this long the stream is closed.
_IDLE_SEC = 3.0
_BLOCK = RATE // 200  # 5 ms: how late a sound can join the others


def _load(name: str) -> array:
    samples = array("h")
    try:
        with wave.open(str(assets_dir() / "revolver" / f"{name}.wav"), "rb") as file:
            if (file.getnchannels(), file.getsampwidth(), file.getframerate()) != (1, 2, RATE):
                raise wave.Error(f"it must be mono, 16 bits, {RATE} Hz")
            samples.frombytes(file.readframes(file.getnframes()))
    except (OSError, EOFError, wave.Error) as error:
        print(f"shell: radial: {name}.wav: {error}")
    if sys.byteorder == "big":
        samples.byteswap()
    return samples


def _mix(voices: list) -> bytes:
    """The next block of all the voices, which move on."""
    block = [0] * _BLOCK
    for voice in voices:
        samples, start = voice
        for n, sample in enumerate(samples[start:start + _BLOCK]):
            block[n] += sample
        voice[1] = start + _BLOCK
    return array("h", (max(-32768, min(32767, sample)) for sample in block)).tobytes()


class Revolver:
    """Plays from its own thread, so the menu never waits for the audio server."""

    def __init__(self, open_stream=None) -> None:
        self._open_stream = open_stream or (lambda: _Stream("Radial", latency_ms=30))
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._warned = False

    def play(self, name: str) -> None:
        """``spin``, ``change`` or ``shot``; ``arm`` only gets the stream ready."""
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="jugoo-revolver", daemon=True)
            self._thread.start()
        self._queue.put(name)

    def close(self) -> None:
        if self._thread is not None:
            self._queue.put(None)
            self._thread.join(timeout=2.0)
            self._thread = None

    def _run(self) -> None:
        sounds = {name: _load(name) for name in ("spin", "change", "shot")}
        stream, voices = None, []   # voices: [samples, how much of them has been played]
        while True:
            try:
                name = self._queue.get(timeout=_IDLE_SEC if stream else None) if not voices else self._queue.get_nowait()
                if name is None:
                    break
                if name != "arm":
                    voices.append([sounds[name], 0])
                if not self._queue.empty():
                    continue
            except queue.Empty:
                if not voices:
                    stream.close()
                    stream = None
                    continue
            try:
                if stream is None:
                    stream = self._open_stream()
                if voices:
                    stream.write(_mix(voices))
                    voices = [voice for voice in voices if voice[1] < len(voice[0])]
            except OSError as error:
                voices = []
                if stream is not None:
                    stream.close()
                    stream = None
                if not self._warned:
                    self._warned = True
                    print(f"shell: radial sin sonido: {error}")
        if stream is not None:
            stream.close()
