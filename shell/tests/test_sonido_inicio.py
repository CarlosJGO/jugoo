"""Login sound: once per session, with Jugoo's own file by default."""

from __future__ import annotations

from shell.servicios.sesion import sonido_inicio
from shell.settings.schema import settings_by_key


def _setup(monkeypatch, tmp_path):
    monkeypatch.setattr("shell.servicios.sesion.xdg_runtime_dir", lambda: tmp_path / "run")
    started = []
    monkeypatch.setattr(sonido_inicio, "_play", lambda path, delay: started.append(path))
    monkeypatch.setattr(sonido_inicio.threading, "Thread",
                        lambda target, args, kwargs, **_: type("T", (), {"start": lambda self: target(*args, **kwargs)})())
    return started


def test_plays_once_per_session(monkeypatch, tmp_path):
    started = _setup(monkeypatch, tmp_path)
    assert sonido_inicio.play_login_sound_once(True)
    assert not sonido_inicio.play_login_sound_once(True)  # e.g. shellr
    assert started == [sonido_inicio.sound_path()]


def test_disabled_still_claims_the_session(monkeypatch, tmp_path):
    started = _setup(monkeypatch, tmp_path)
    assert not sonido_inicio.play_login_sound_once(False)
    assert not sonido_inicio.play_login_sound_once(True)
    assert started == []


def test_asset_and_setting_exist():
    assert sonido_inicio.sound_path().is_file()
    definition = settings_by_key()["general.sonido_inicio_sesion"]
    assert definition.value_type == "bool" and definition.default is True
