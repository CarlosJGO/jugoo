"""Voice phrase matching, session orchestration, and listen action wiring."""

from __future__ import annotations

from pathlib import Path

from shell.actions import dispatch_action, resolve_actions_from_argv
from shell.servicios.voz.match import match_transcript
from shell.servicios.voz.normalize import normalize_voice_text
from shell.servicios.voz.phrases import build_voice_catalog, builtin_voice_commands
from shell.servicios.voz.session import run_voice_session


def test_normalize_strips_fillers_and_accents() -> None:
    assert normalize_voice_text("  ¡Oye Jugoo, abre el navegador por favor! ") == (
        "abre el navegador"
    )
    assert normalize_voice_text("¿Cómo van las ventas?") == "como van las ventas"


def test_match_abre_el_navegador() -> None:
    hit = match_transcript("abre el navegador", builtin_voice_commands())
    assert hit is not None
    assert hit.command.kind == "app"
    assert hit.command.target == "firefox"
    assert hit.score >= 0.95


def test_match_fuzzy_abre_navegador() -> None:
    hit = match_transcript("abre navegador", builtin_voice_commands())
    assert hit is not None
    assert hit.command.target == "firefox"


def test_match_action_lanzador() -> None:
    hit = match_transcript("abre el lanzador", builtin_voice_commands())
    assert hit is not None
    assert hit.command.kind == "action"
    assert hit.command.target == "launcher"


def test_match_unknown_returns_none() -> None:
    assert match_transcript("recita un poema de neruda", builtin_voice_commands()) is None


def test_user_shortcut_phrases_merge() -> None:
    from shell.servicios.atajos.user_apps import UserAppShortcut

    extra = (
        UserAppShortcut(
            id="abc123",
            app_id="kitty",
            app_name="Kitty",
            mods=("SUPER",),
            key="T",
        ),
    )
    catalog = build_voice_catalog(include_user_shortcuts=False, extra=())
    # inject via commands_from path by building with custom shortcuts:
    from shell.servicios.voz.phrases import commands_from_user_shortcuts

    derived = commands_from_user_shortcuts(extra)
    catalog = catalog + derived
    hit = match_transcript("abre kitty", catalog)
    assert hit is not None
    assert hit.command.target == "kitty"


def test_session_with_injected_stt() -> None:
    catalog = builtin_voice_commands()

    def fake_record(path: Path, *, seconds: float = 4.0, cancel_check=None) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"RIFF....")
        return path

    result = run_voice_session(
        commands=catalog,
        record=fake_record,
        transcribe=lambda _path: "abre el navegador",
        audio_path=Path("/tmp/jugoo-voice-test.wav"),
    )
    assert result.ok
    assert result.match is not None
    assert result.match.command.target == "firefox"


def test_session_empty_transcript() -> None:
    def fake_record(path: Path, *, seconds: float = 4.0, cancel_check=None) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
        return path

    result = run_voice_session(
        commands=builtin_voice_commands(),
        record=fake_record,
        transcribe=lambda _path: "   ",
        audio_path=Path("/tmp/jugoo-voice-test-empty.wav"),
    )
    assert not result.ok
    assert "escuché" in result.error.casefold() or "micrófono" in result.error.casefold()


def test_resolve_and_dispatch_listen_action() -> None:
    assert resolve_actions_from_argv(["action", "listen"]) == ("listen",)
    assert resolve_actions_from_argv(["--toggle-listen"]) == ("listen",)

    calls: list[str] = []

    class Shell:
        def toggle_voice_listen(self) -> None:
            calls.append("listen")

    assert dispatch_action("listen", Shell()) is None
    assert calls == ["listen"]


def test_listen_label() -> None:
    from shell.servicios.atajos.labels import jugoo_action_label

    assert jugoo_action_label("listen") == "Escuchar comando de voz"


if __name__ == "__main__":
    test_normalize_strips_fillers_and_accents()
    test_match_abre_el_navegador()
    test_match_fuzzy_abre_navegador()
    test_match_action_lanzador()
    test_match_unknown_returns_none()
    test_user_shortcut_phrases_merge()
    test_session_with_injected_stt()
    test_session_empty_transcript()
    test_resolve_and_dispatch_listen_action()
    test_listen_label()
    print("ok")
