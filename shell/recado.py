"""``jugoo action …`` con Jugoo ya abierto: pasarle la orden y salir."""

from __future__ import annotations

from .identity import APPLICATION_ID


def dar_recado(argv: list[str], app_id: str = APPLICATION_ID) -> int | None:
    """El código de salida, o None si no hay ningún Jugoo abierto a quien dárselo."""
    try:
        from gi.repository import Gio, GLib
    except ImportError:
        return None  # lo cuenta comprobar_antes_de_cargar
    # IS_LAUNCHER: nunca ocupa el nombre; sin nadie al otro lado, register falla.
    app = Gio.Application(application_id=app_id,
                          flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE | Gio.ApplicationFlags.IS_LAUNCHER)
    try:
        app.register(None)
    except GLib.Error:
        return None
    return app.run(argv) if app.get_is_remote() else None
