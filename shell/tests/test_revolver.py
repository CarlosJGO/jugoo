"""Los sonidos del radial: el trinquete, el cerrojo y el disparo."""
import time
from unittest.mock import Mock

import numpy as np

from shell.servicios.audio import revolver


def _oido(canal):
    return np.frombuffer(b"".join(c.args[0] for c in canal.write.call_args_list), "<i2")


def test_los_sonidos_se_mezclan_en_un_solo_canal():
    canal = Mock()
    abrir = Mock(return_value=canal)
    arma = revolver.Revolver(open_stream=abrir)
    for nombre in ("arm", "spin", "change", "shot"):
        arma.play(nombre)
    limite = time.monotonic() + 5
    while len(_oido(canal)) < len(revolver._load("shot")) and time.monotonic() < limite:
        time.sleep(0.01)
    arma.close()
    abrir.assert_called_once()
    assert canal.close.called
    # A la vez, no uno detrás de otro: dura lo que el más largo.
    assert len(revolver._load("shot")) <= len(_oido(canal)) < len(revolver._load("shot")) + 2 * revolver._BLOCK


def test_el_disparo_es_lo_mas_fuerte_y_ninguno_satura_ni_acaba_de_golpe():
    ondas = [np.array(revolver._load(nombre)) / 32768 for nombre in ("spin", "change", "shot")]
    assert np.abs(ondas[2]).max() == max(np.abs(onda).max() for onda in ondas)
    for onda in ondas:
        assert 0.1 < np.abs(onda).max() < 0.7 and np.abs(onda[-5:]).max() < 0.01


def test_un_wav_que_falta_o_no_vale_solo_deja_sin_ese_sonido(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(revolver, "assets_dir", lambda: tmp_path)
    (tmp_path / "revolver").mkdir()
    (tmp_path / "revolver/spin.wav").write_bytes(b"no es un wav")
    canal = Mock()
    arma = revolver.Revolver(open_stream=lambda: canal)
    for nombre in ("change", "spin", "shot"):
        arma.play(nombre)
    time.sleep(0.1)
    assert arma._thread.is_alive()
    arma.close()
    assert "spin.wav" in capsys.readouterr().out


def test_sin_servidor_de_sonido_no_falla(capsys):
    arma = revolver.Revolver(open_stream=Mock(side_effect=OSError("no hay")))
    for nombre in ("shot", "change"):
        arma.play(nombre)
        limite = time.monotonic() + 5
        while not (arma._warned and arma._queue.empty()) and time.monotonic() < limite:
            time.sleep(0.01)
    arma.close()
    assert capsys.readouterr().out.count("sin sonido") == 1
