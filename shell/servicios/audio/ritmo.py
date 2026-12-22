"""Sigue el pulso de la música: cada cuánto cae un golpe y cuándo cae el próximo.

Recibe el mismo PCM que el visualizador. Cada 10 ms mide cuánto *aparece* de
nuevo en el sonido (ataques), busca con qué periodo se repiten y dónde caen.
Como el resultado es una rejilla («un golpe en ``at`` y luego cada
``period``»), quien la usa puede moverse justo con el golpe, no después.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

RATE = 100  # ataques por segundo
_WINDOW = 512
_HISTORY = 8 * RATE
_MIN_HISTORY = 3 * RATE
_UPDATE = RATE // 2
_BPM_MIN, _BPM_MAX, _BPM_LIKED = 65.0, 165.0, 105.0
# Qué parte de los ataques debe repetirse con el periodo para creérselo.
_CONFIDENT, _LOST = 0.18, 0.09
_KEEP_UPDATES = 6  # 3 s sin pulso claro antes de soltarlo
_GAP_SEC = 0.25
_BATCH = 8  # ataques por tanda: calcularlos de uno en uno cuesta el triple
# Para cambiar de tempo o de fase, lo nuevo debe ser así de mejor y repetirse.
_BETTER, _INSIST = 1.15, 4


@dataclass(frozen=True)
class Pulso:
    at: float  # momento de un golpe par (los impares van al otro lado)
    period: float  # segundos entre golpes


class Ritmo:
    def __init__(self, sample_rate: int = 16_000) -> None:
        self._rate = sample_rate
        self._hop = sample_rate // RATE
        self._hann = np.hanning(_WINDOW)
        hz = np.fft.rfftfreq(_WINDOW, 1 / sample_rate)[1:]
        # El bombo y el bajo llevan el pulso; el resto ayuda si no los hay.
        self._weights = np.where(hz < 200, 4.0, np.where(hz < 2000, 1.0, 0.5))
        self._weights /= self._weights.sum()
        self.pulso: Pulso | None = None
        self.reset()

    def reset(self) -> None:
        """Escuchar de cero, p. ej. otra canción. El pulso que hubiera sigue
        valiendo hasta encontrar el nuevo, para no quedarse parado."""
        self._pcm = np.zeros(0, dtype=np.float32)
        self._last_mag: np.ndarray | None = None
        self._onsets = np.zeros(0)
        self._seen = 0  # muestras recibidas
        self._hops = 0  # ataques calculados
        self._since_update = 0
        self._offset: float | None = None  # reloj - tiempo del sonido
        self._weak = 0
        self._other_tempo = 0
        self._other_beat = 0
        self._inherited = self.pulso is not None

    def feed(self, pcm: bytes, now: float) -> Pulso | None:
        samples = np.frombuffer(pcm[: len(pcm) // 2 * 2], dtype="<i2").astype(np.float32) / 32768.0
        # El trozo que menos tardó en leerse da el reloj bueno.
        offset = now - (self._seen + len(samples)) / self._rate
        if self._offset is not None and offset - self._offset > _GAP_SEC:
            self.reset()  # la captura se paró: lo de antes ya no encaja
            offset = now - len(samples) / self._rate
        self._seen += len(samples)
        self._offset = offset if self._offset is None else min(offset, self._offset + 2e-5)
        self._pcm = np.concatenate((self._pcm, samples))
        count = (len(self._pcm) - _WINDOW) // self._hop + 1
        if count >= _BATCH:
            self._add_onsets(count)
        if self._since_update >= _UPDATE and len(self._onsets) >= _MIN_HISTORY:
            self._since_update = 0
            self._update()
        return self.pulso

    def _add_onsets(self, count: int) -> None:
        frames = np.lib.stride_tricks.sliding_window_view(self._pcm, _WINDOW)[:: self._hop][:count]
        mags = np.log1p(200.0 * np.abs(np.fft.rfft(frames * self._hann, axis=1))[:, 1:] * (2 / _WINDOW))
        previous = mags[:1] if self._last_mag is None else self._last_mag[None]
        rise = np.maximum(0.0, np.diff(np.concatenate((previous, mags)), axis=0))
        self._last_mag = mags[-1]
        self._onsets = np.concatenate((self._onsets, rise @ self._weights))[-_HISTORY:]
        self._pcm = self._pcm[count * self._hop :]
        self._hops += count
        self._since_update += count

    def _update(self) -> None:
        onsets = self._onsets
        # Sin la tendencia local: cuentan los golpes, no lo fuerte que suena.
        local = np.convolve(onsets, np.ones(41) / 41, mode="same")
        clean = np.maximum(0.0, onsets - local)
        clean = np.convolve(clean, (0.25, 0.5, 0.25), mode="same")
        if onsets.max() < 1e-3:
            self._doubt()
            return
        period, confidence = self._find_period(clean)
        if confidence < (_LOST if self._settled_pulse else _CONFIDENT):
            self._doubt()
            return
        self._weak = 0
        beat, clear = self._find_beat(clean, period)
        self._follow(beat, period, clear)
        self._inherited = False

    @property
    def _settled_pulse(self) -> bool:
        return self.pulso is not None and not self._inherited

    def _end_time(self) -> float:
        # El ataque se nota cuando entra en la ventana, no en su centro.
        end = (self._hops - 1) * self._hop + _WINDOW * 0.7
        return self._offset + end / self._rate

    def _doubt(self) -> None:
        self._weak += 1
        if self._weak >= _KEEP_UPDATES:
            self.pulso = None

    def _find_period(self, clean: np.ndarray) -> tuple[float, float]:
        centred = clean - clean.mean()
        size = len(centred)
        spectrum = np.fft.rfft(centred, 2 * size)
        corr = np.fft.irfft(np.abs(spectrum) ** 2)[:size]
        corr = corr / (corr[0] + 1e-12) * size / np.arange(size, 0, -1)
        lags = np.arange(int(60 * RATE / _BPM_MAX), int(60 * RATE / _BPM_MIN) + 1)
        # Con menos de un segundo de solape la correlación no dice nada.
        known = np.append(np.where(np.arange(size) < size - RATE, corr, 0.0), 0.0)
        # Un pulso de verdad se repite también a los 2 y a los 4 golpes.
        def near(multiple: int) -> np.ndarray:
            return np.max([known[np.minimum(lags * multiple + d, size)]
                           for d in range(-multiple // 2, multiple // 2 + 1)], axis=0)
        # Los cuatro golpes, solo cuando caben con cualquier tempo: si no, ganan
        # los rápidos por ser los únicos que se pueden comprobar.
        settled = size - RATE > lags[-1] * 4 + 2
        strength = (corr[lags] + near(2) + 0.5 * near(4)) / 2.5 if settled else (corr[lags] + near(2)) / 2
        liked = np.exp(-0.5 * (np.log2(60 * RATE / lags / _BPM_LIKED) / 0.7) ** 2)
        best = int(np.argmax(np.maximum(0, strength) * liked))
        # No saltar entre un tempo y su doble por una diferencia pequeña.
        if settled and self._settled_pulse:
            current = int(np.argmin(np.abs(lags / RATE - self.pulso.period)))
            near_current = slice(max(0, current - 1), current + 2)
            held = current - 1 + int(np.argmax(strength[near_current])) if current else 0
            if abs(lags[best] / lags[current] - 1) <= 0.08:
                self._other_tempo = 0
            else:
                better = strength[best] * liked[best] > _BETTER * max(0.0, strength[held]) * liked[held]
                self._other_tempo = self._other_tempo + 1 if better else 0
                if self._other_tempo < _INSIST and strength[held] > _LOST:
                    best = held
                else:
                    self._other_tempo = 0
        # Afinar con el máximo a cuatro golpes: cuatro veces más preciso.
        around = np.arange(int(lags[best]) * 4 - 6, int(lags[best]) * 4 + 7)
        around = around[around < size - RATE]
        period = float(lags[best])
        if len(around) > 2:
            top = int(np.argmax(corr[around]))
            fine = float(around[top])
            if 0 < top < len(around) - 1:
                a, b, c = corr[around[top] - 1 : around[top] + 2]
                fine += 0.5 * (a - c) / (a - 2 * b + c - 1e-12)
            period = fine / 4
        return period / RATE, float(strength[best])

    def _find_beat(self, clean: np.ndarray, period: float) -> tuple[float, bool]:
        """Momento (reloj) del último golpe, y si gana claramente al actual."""
        lag = period * RATE
        steps = np.arange(0, lag, 0.5)
        beats = np.arange(int(min(len(clean) - 2, 6 * RATE) / lag))
        positions = len(clean) - 1 - (steps[:, None] + beats[None] * lag)
        values = np.interp(positions, np.arange(len(clean)), clean)
        score = values @ (0.9 ** beats)
        back = float(steps[int(np.argmax(score))])
        end_time = self._end_time()
        clear = True
        if self._settled_pulse:
            now_back = ((end_time - self.pulso.at) % period) * RATE
            distance = np.abs((steps - now_back + lag / 2) % lag - lag / 2)
            clear = score.max() > _BETTER * score[distance <= 3].max()
        return end_time - back / RATE, bool(clear)

    def _follow(self, beat: float, period: float, clear: bool) -> None:
        old = self.pulso
        count = 0 if old is None else round((beat - old.at) / old.period)
        if self._settled_pulse and abs(period / old.period - 1) <= 0.08:
            error = beat - (old.at + count * old.period)
            if abs(error) <= 0.2 * old.period:
                self._other_beat = 0
                beat -= error * 0.5
                period = old.period + (period - old.period) * 0.4
            else:
                # Un golpe a contratiempo no mueve la rejilla; si insiste, sí.
                self._other_beat = self._other_beat + 1 if clear else 0
                if self._other_beat < _INSIST:
                    return
                self._other_beat = 0
        # Mantener el lado: ``at`` siempre es un golpe par.
        self.pulso = Pulso(beat - (count % 2) * period, period)
