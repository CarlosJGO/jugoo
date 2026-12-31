from pathlib import Path

from shell import autorreparar


def _hypr(tmp_path: Path, hyprland: str) -> Path:
    root = tmp_path / "hypr"
    (root / "config").mkdir(parents=True)
    (root / "hyprland.lua").write_text(hyprland, encoding="utf-8")
    return root


def test_crea_lo_que_falta_sin_pisar_lo_existente(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    root = _hypr(tmp_path, 'require("config.jugoo_monitores")\n')
    propio = root / "config" / "jugoo_binds.lua"
    propio.write_text("-- mío\n", encoding="utf-8")

    fixes = autorreparar.reparar_hypr(juegos_activos=lambda: False, tema=False, recargar=False)

    config = root / "config"
    assert propio.read_text(encoding="utf-8") == "-- mío\n"
    for name in autorreparar.MANAGED_LUA:
        assert (config / name).is_file()
    assert "enabled = false" in (config / "jugoo_juegos.lua").read_text(encoding="utf-8")
    assert (config / "jugoo_monitores.lua").is_file()
    assert (config / "jugoo_atajos.lua").is_file()
    text = (root / "hyprland.lua").read_text(encoding="utf-8")
    assert 'pcall(require, "config.jugoo_monitores")' in text
    assert autorreparar.MARKER_BEGIN in text
    assert fixes
    assert autorreparar.reparar_hypr(juegos_activos=lambda: False, tema=False, recargar=False) == []


def test_sin_hyprland_lua_no_toca_nada(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert autorreparar.reparar_hypr(tema=False, recargar=False) == []
    assert not (tmp_path / "hypr").exists()


def test_instalador_una_vez_por_arranque(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    calls = []
    monkeypatch.setattr(autorreparar.subprocess, "Popen", lambda args, **_: calls.append(args))
    assert autorreparar.abrir_instalador(["PyQt6"]) is True
    assert autorreparar.abrir_instalador(["PyQt6"]) is False
    assert sum(1 for args in calls if args[0] == "bash") == 1


def test_el_selector_de_archivos_del_sistema(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    ordenes = []
    monkeypatch.setattr(autorreparar.subprocess, "run", lambda args, **_: ordenes.append(args))
    portal = tmp_path / "data/xdg-desktop-portal/portals/jugoo.portal"
    preferidos = tmp_path / "config/xdg-desktop-portal/hyprland-portals.conf"

    assert len(autorreparar.reparar_portal()) == 2 and len(ordenes) == 1
    assert portal.is_file() and "FileChooser=jugoo;gtk" in preferidos.read_text(encoding="utf-8")
    preferidos.write_text("mío", encoding="utf-8")
    assert autorreparar.reparar_portal() == [] and len(ordenes) == 1 and preferidos.read_text(encoding="utf-8") == "mío"
    preferidos.rename(preferidos.with_name("portals.conf"))
    assert autorreparar.reparar_portal() == [] and not preferidos.exists()
