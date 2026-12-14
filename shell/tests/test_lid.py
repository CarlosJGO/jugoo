"""Laptop lid action: logind drop-in via pkexec helper, laptop-only setting."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

from shell.servicios.energia import lid
from shell.settings.schema import build_settings_catalog, settings_by_key

ROOT = Path(__file__).parents[2]


def _completed(stdout="", rc=0, stderr=""):
    return subprocess.CompletedProcess([], rc, stdout=stdout, stderr=stderr)


def test_has_lid_follows_acpi(tmp_path):
    assert not lid.has_lid((str(tmp_path / "lid/*/state"),))
    (tmp_path / "lid/LID0").mkdir(parents=True)
    (tmp_path / "lid/LID0/state").write_text("state: open\n")
    assert lid.has_lid((str(tmp_path / "lid/*/state"),))


def test_configured_action_reads_jugoo_dropin(tmp_path):
    dropin = tmp_path / "90-jugoo-lid.conf"
    assert lid.configured_action(dropin) is None
    dropin.write_text("[Login]\nHandleLidSwitch=lock\n")
    assert lid.configured_action(dropin) == "lock"


def test_apply_runs_helper_through_pkexec(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(lid, "SYSTEM_HELPER", tmp_path / "helper")
    monkeypatch.setattr(lid, "SYSTEM_POLICY", tmp_path / "policy")
    (tmp_path / "helper").write_text("")
    (tmp_path / "policy").write_text("")

    def pkexec(argv):
        calls.append(argv)
        return _completed(json.dumps({"ok": True, "message": "Acción configurada: lock."}))

    result = lid.LidActionService(pkexec=pkexec).apply("lock")
    assert result.ok and "lock" in result.message
    assert calls == [[str(tmp_path / "helper"), "apply", "lock"]]


def test_apply_rejects_unknown_action_and_reports_cancel(monkeypatch, tmp_path):
    monkeypatch.setattr(lid, "SYSTEM_HELPER", tmp_path / "helper")
    monkeypatch.setattr(lid, "SYSTEM_POLICY", tmp_path / "policy")
    (tmp_path / "helper").write_text("")
    (tmp_path / "policy").write_text("")
    service = lid.LidActionService(pkexec=lambda argv: _completed(rc=126))
    assert not service.apply("reboot").ok
    cancelled = service.apply("suspend")
    assert not cancelled.ok and "Polkit" in cancelled.message


def test_helper_refuses_to_run_without_root():
    result = subprocess.run([sys.executable, str(ROOT / "shell/helpers/jugoo-lid-helper"), "apply", "lock"],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert json.loads(result.stdout)["ok"] is False


def test_setting_lives_in_pantalla_and_matches_helper():
    definition = settings_by_key()[lid.SETTING_KEY]
    assert definition.category.value == "pantalla_bloqueo"
    assert {value for value, _ in definition.choices} == set(lid.ACTIONS)
    helper = (ROOT / "shell/helpers/jugoo-lid-helper").read_text()
    for action in lid.ACTIONS:
        assert f'"{action}"' in helper


def test_catalog_hides_lid_setting_without_lid(monkeypatch):
    from shell.qt.host import controller
    catalog = build_settings_catalog()
    monkeypatch.setattr(lid, "has_lid", lambda: False)
    assert lid.SETTING_KEY not in {d.key for d in controller._available_settings(catalog)}
    monkeypatch.setattr(lid, "has_lid", lambda: True)
    assert lid.SETTING_KEY in {d.key for d in controller._available_settings(catalog)}


def _fake_shell(monkeypatch, ok):
    import shell.app as app_module
    posted, sets, applied = [], [], []

    class FakeService:
        def apply_async(self, action, on_done):
            applied.append(action)
            on_done(lid.LidActionResult(ok, "msg"))
            return True

    monkeypatch.setattr(lid, "LidActionService", FakeService)
    monkeypatch.setattr(lid, "DROPIN", Path("/nonexistent/90-jugoo-lid.conf"))  # logind default: suspend
    monkeypatch.setattr(app_module.GLib, "idle_add", lambda fn, *args: fn(*args))
    fake = NS(_lid_applied="suspend", _lid_reverting=False,
              notification_service=NS(post=lambda **kw: posted.append(kw)))

    def set_(key, value):
        sets.append((key, value))
        app_module.ShellApplication._apply_lid_action(fake, None, None, value)  # hook fires on revert

    fake.settings_manager = NS(set=set_)
    return app_module, fake, posted, sets, applied


def test_hook_keeps_value_on_success(monkeypatch):
    app_module, fake, posted, sets, applied = _fake_shell(monkeypatch, ok=True)
    app_module.ShellApplication._apply_lid_action(fake, None, None, "lock")
    assert applied == ["lock"] and fake._lid_applied == "lock" and sets == []
    assert posted[0]["summary"] == "Tapa del portátil"


def test_hook_reverts_when_pkexec_fails_without_looping(monkeypatch):
    app_module, fake, posted, sets, applied = _fake_shell(monkeypatch, ok=False)
    app_module.ShellApplication._apply_lid_action(fake, None, None, "poweroff")
    assert sets == [(lid.SETTING_KEY, "suspend")]
    assert applied == ["poweroff"]  # the revert did not re-run pkexec
    assert not fake._lid_reverting


def test_startup_hook_with_unchanged_value_never_asks_for_root(monkeypatch, tmp_path):
    app_module, fake, posted, sets, applied = _fake_shell(monkeypatch, ok=True)
    dropin = tmp_path / "90-jugoo-lid.conf"
    dropin.write_text("[Login]\nHandleLidSwitch=lock\n")
    monkeypatch.setattr(lid, "DROPIN", dropin)
    # SettingsManager.start() runs every live hook with the stored value.
    app_module.ShellApplication._apply_lid_action(fake, None, None, "lock")
    assert applied == [] and posted == [] and fake._lid_applied == "lock"


def test_logind_default_needs_no_dropin(monkeypatch):
    app_module, fake, posted, sets, applied = _fake_shell(monkeypatch, ok=True)
    app_module.ShellApplication._apply_lid_action(fake, None, None, "suspend")
    assert applied == [] and posted == []

