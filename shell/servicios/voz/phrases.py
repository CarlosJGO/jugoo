"""Voice command catalog: phrases → app launch or Jugoo action."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ..atajos.user_apps import UserAppShortcut, load_user_app_shortcuts
from .normalize import normalize_voice_text

VoiceKind = Literal["app", "action"]


@dataclass(frozen=True, slots=True)
class VoiceCommand:
    """One voice-triggerable capability."""

    id: str
    phrases: tuple[str, ...]
    kind: VoiceKind
    target: str
    confirm: str

    @property
    def normalized_phrases(self) -> tuple[str, ...]:
        seen: list[str] = []
        for phrase in self.phrases:
            cleaned = normalize_voice_text(phrase)
            if cleaned and cleaned not in seen:
                seen.append(cleaned)
        return tuple(seen)


def builtin_voice_commands() -> tuple[VoiceCommand, ...]:
    """Default Spanish phrases for common apps and Jugoo actions."""
    return (
        VoiceCommand(
            id="app:firefox",
            phrases=(
                "abre el navegador",
                "abre navegador",
                "abrir el navegador",
                "abre firefox",
                "abrir firefox",
                "abre el browser",
            ),
            kind="app",
            target="firefox",
            confirm="Abriendo el navegador",
        ),
        VoiceCommand(
            id="app:firefox-esr",
            phrases=("abre firefox esr",),
            kind="app",
            target="firefox-esr",
            confirm="Abriendo Firefox ESR",
        ),
        VoiceCommand(
            id="app:terminal",
            phrases=(
                "abre el terminal",
                "abre terminal",
                "abrir terminal",
                "abre la terminal",
            ),
            kind="app",
            target="xfce4-terminal",
            confirm="Abriendo el terminal",
        ),
        VoiceCommand(
            id="app:files",
            phrases=(
                "abre archivos",
                "abre el administrador de archivos",
                "abre thunar",
                "abrir archivos",
            ),
            kind="app",
            target="thunar",
            confirm="Abriendo archivos",
        ),
        VoiceCommand(
            id="action:launcher",
            phrases=(
                "abre el lanzador",
                "abrir lanzador",
                "busca aplicaciones",
                "buscar aplicaciones",
                "abre buscador",
            ),
            kind="action",
            target="launcher",
            confirm="Abriendo el lanzador",
        ),
        VoiceCommand(
            id="action:ask",
            phrases=(
                "abre el asistente",
                "abrir asistente",
                "quiero preguntar",
                "abre preguntar",
            ),
            kind="action",
            target="ask",
            confirm="Abriendo el asistente",
        ),
        VoiceCommand(
            id="action:tasks",
            phrases=(
                "abre tareas",
                "abrir tareas",
                "muestra las tareas",
                "mostrar tareas",
            ),
            kind="action",
            target="tasks",
            confirm="Abriendo tareas",
        ),
        VoiceCommand(
            id="action:settings",
            phrases=(
                "abre configuraciones",
                "abrir configuraciones",
                "abre ajustes",
                "abrir ajustes",
            ),
            kind="action",
            target="settings",
            confirm="Abriendo configuraciones",
        ),
        VoiceCommand(
            id="action:notifications",
            phrases=(
                "abre notificaciones",
                "mostrar notificaciones",
                "abre el historial de notificaciones",
            ),
            kind="action",
            target="notifications",
            confirm="Abriendo notificaciones",
        ),
        VoiceCommand(
            id="action:control-center",
            phrases=(
                "abre el centro de control",
                "abrir centro de control",
                "centro de control",
            ),
            kind="action",
            target="control-center",
            confirm="Abriendo el centro de control",
        ),
        VoiceCommand(
            id="action:clipboard",
            phrases=(
                "abre el portapapeles",
                "abrir portapapeles",
                "historial del portapapeles",
            ),
            kind="action",
            target="clipboard",
            confirm="Abriendo el portapapeles",
        ),
        VoiceCommand(
            id="action:session",
            phrases=(
                "abre el menu de sesion",
                "menu de energia",
                "apagar o reiniciar",
            ),
            kind="action",
            target="session",
            confirm="Abriendo el menú de sesión",
        ),
        VoiceCommand(
            id="action:media",
            phrases=(
                "abre multimedia",
                "abre el panel multimedia",
                "mostrar musica",
            ),
            kind="action",
            target="media",
            confirm="Abriendo multimedia",
        ),
    )


def commands_from_user_shortcuts(
    shortcuts: tuple[UserAppShortcut, ...] | None = None,
) -> tuple[VoiceCommand, ...]:
    """Derive «abre {app_name}» phrases from managed app shortcuts."""
    items = shortcuts if shortcuts is not None else load_user_app_shortcuts()
    result: list[VoiceCommand] = []
    seen_targets: set[str] = set()
    for item in items:
        app_id = (item.app_id or "").strip()
        if not app_id or app_id in seen_targets:
            continue
        seen_targets.add(app_id)
        name = (item.app_name or app_id).strip() or app_id
        phrases = (
            f"abre {name}",
            f"abrir {name}",
            f"abre {app_id}",
        )
        result.append(
            VoiceCommand(
                id=f"user-app:{app_id}",
                phrases=phrases,
                kind="app",
                target=app_id,
                confirm=f"Abriendo {name}",
            )
        )
    return tuple(result)


def build_voice_catalog(
    *,
    include_user_shortcuts: bool = True,
    extra: tuple[VoiceCommand, ...] = (),
) -> tuple[VoiceCommand, ...]:
    """Merge builtins, optional user shortcuts, and extra commands.

    Later entries with the same ``id`` replace earlier ones.
    """
    ordered: list[VoiceCommand] = list(builtin_voice_commands())
    if include_user_shortcuts:
        ordered.extend(commands_from_user_shortcuts())
    ordered.extend(extra)
    by_id: dict[str, VoiceCommand] = {}
    for command in ordered:
        by_id[command.id] = command
    return tuple(by_id.values())
