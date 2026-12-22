"""Decide si lo que suena es música (de momento, para que baile el gato).

No se analiza el sonido: solo se mira de dónde viene.

1. Strawberry está reproduciendo.
2. Algo suena en el espacio de trabajo de música (p. ej. un navegador).
3. YouTube Music está sonando, en el espacio que sea.
"""
from __future__ import annotations

from collections.abc import Iterator

from ...config import MUSIC_WORKSPACE
from ...models import AudioSnapshot, AudioStream, HyprlandSnapshot, MediaSnapshot
from .media import strawberry_playback_status

_YOUTUBE_MUSIC_HOST = "music.youtube.com"
_YOUTUBE_MUSIC_NAMES = ("youtube music", "youtube-music", "youtube_music")


def _names_youtube_music(*texts: str) -> bool:
    return any(name in text.casefold() for text in texts for name in _YOUTUBE_MUSIC_NAMES)


def _audible(audio: AudioSnapshot) -> Iterator[AudioStream]:
    for workspace in audio.workspaces_audio:
        for stream in workspace.streams:
            if stream.stream_kind == "playback" and stream.is_playing and not stream.is_muted:
                yield stream


def suena_musica(
    media: MediaSnapshot,
    audio: AudioSnapshot,
    hyprland: HyprlandSnapshot | None,
) -> bool:
    if strawberry_playback_status(media.players) == "playing":
        return True
    # La dirección que publica el navegador vale aunque la pestaña esté detrás.
    if any(player.is_playing
           and (_YOUTUBE_MUSIC_HOST in player.url or _names_youtube_music(player.identity))
           for player in media.players):
        return True
    workspaces = hyprland.workspaces if hyprland is not None else ()
    music_ids = {workspace.id for workspace in workspaces if workspace.name == MUSIC_WORKSPACE}
    windows = {window.address: window for workspace in workspaces for window in workspace.windows}
    for stream in _audible(audio):
        if stream.workspace_id in music_ids or _names_youtube_music(stream.application_name):
            return True
        window = windows.get(stream.window_address or "")
        if window is not None and _names_youtube_music(window.title, window.app_class):
            return True
    return False
