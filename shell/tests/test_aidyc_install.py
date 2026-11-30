"""AidyC download-on-click and the visible Synaptic launcher."""

from pathlib import Path

from shell.eventbus import EventBus
from shell.servicios.aplicaciones import aidyc_install
from shell.servicios.aplicaciones.aidyc_install import open_synaptic, relaxed_depends
from shell.servicios.aplicaciones.applications import ApplicationsService


def test_relaxed_depends_replaces_removed_policykit_package() -> None:
    updated = relaxed_depends(
        "libc6, policykit-1, python3, pkexec"
    )
    assert updated == "libc6, pkexec, polkitd, python3"


def test_synaptic_uses_a_terminal_when_polkit_agent_is_missing(monkeypatch) -> None:
    monkeypatch.setattr(aidyc_install, "_notify", lambda *args, **kwargs: None)
    launched: list[tuple[str, ...]] = []
    handled = open_synaptic(
        lambda command: launched.append(tuple(command)),
        agent_running=False,
        terminal="foot",
    )
    assert handled is True
    assert launched == [("foot", "sudo", "synaptic")]


def test_synaptic_keeps_the_desktop_launch_when_agent_is_running() -> None:
    launched: list[tuple[str, ...]] = []
    handled = open_synaptic(
        lambda command: launched.append(tuple(command)),
        agent_running=True,
        terminal="foot",
    )
    assert handled is False
    assert launched == []


def test_aidyc_click_downloads_when_the_program_is_missing(tmp_path: Path, monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(aidyc_install, "aidyc_is_installed", lambda: False)
    monkeypatch.setattr(
        "shell.servicios.aplicaciones.applications.aidyc_is_installed",
        lambda: False,
    )
    monkeypatch.setattr(
        "shell.servicios.aplicaciones.applications.begin_aidyc_install",
        lambda: calls.append("download"),
    )
    launched: list[list[str]] = []
    service = ApplicationsService(
        EventBus(),
        path=tmp_path / "pinned-apps.json",
        directories=(tmp_path,),
        executor=lambda command: launched.append(list(command)),
    )
    service.start()
    service.launch("aidyc")
    assert calls == ["download"]
    assert launched == []
