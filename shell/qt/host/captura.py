"""Screenshots: freezes the focused screen and hands it to the window that picks an area.

``region`` shows the frozen frame until the user copies, saves or leaves.
``full`` takes the whole screen without stopping anything: it is saved and
copied, and only then the shutter is drawn over it.
"""
from __future__ import annotations

from pathlib import Path
from threading import Thread

from ...servicios.pantalla import captura
from ...servicios.portapapeles.servicio import copy_image_bytes
from ..bridge.protocol import Message


def _short(path: Path) -> str:
    try:
        return f"~/{path.relative_to(Path.home())}"
    except ValueError:
        return str(path)


class QtCaptura:
    def __init__(self, host, post, *, run=None):
        self._host, self._post = host, post
        self._run = run or (lambda work: Thread(target=work, name="captura", daemon=True).start())
        self._session = 0
        self._frame = None      # the one on screen, while an area is being chosen
        self._taking = False
        self._whole = False     # full was asked for while the frame was being taken
        captura.limpiar()

    @property
    def visible(self) -> bool:
        return self._frame is not None

    def region(self) -> None:
        if self._taking or self.visible:
            return
        if not self._host._server.client_count:
            self._host.start_if_needed()
            self._fail("La interfaz de Jugoo aún no está lista")
            return
        self._take(self._open)

    def full(self) -> None:
        if self._taking:
            self._whole = True
        elif self.visible:      # it was already choosing an area: that same frame, whole
            frame, self._frame = self._frame, None
            self._deliver_whole(frame)
        else:
            self._whole = True
            self._take(self._open)

    def reset(self) -> None:
        """The UI has just connected: whatever it was showing is gone."""
        if self._frame is not None:
            self._frame.soltar()
            self._frame = None

    def handle(self, payload):
        if self._frame is None or payload["session"] != self._session:
            return {"ok": False}
        frame, self._frame = self._frame, None
        kind = payload["kind"]
        if kind == "close":
            frame.soltar()
        elif kind == "full":
            self._deliver_whole(frame)
        else:
            self._deliver(frame, payload["rect"], copy=kind == "copy", save=kind == "save")
        return {"ok": True}

    def _take(self, then) -> None:
        self._taking = True
        self._session += 1
        session = self._session

        def work():
            try:
                frame, error = captura.tomar(session), None
            except captura.CapturaError as reason:
                frame, error = None, str(reason)

            def finish():
                self._taking = False
                if frame is None:
                    self._whole = False
                    self._fail(error)
                else:
                    then(frame)
                return False
            self._host._dispatch_main(finish)
        self._run(work)

    def _open(self, frame) -> None:
        if self._whole:
            self._whole = False
            self._deliver_whole(frame)
            return
        self._frame = frame
        self._send(visible=True, image=frame.ruta.as_uri(), screen=frame.pantalla)

    def _deliver_whole(self, frame) -> None:
        self._send(visible=False, shutter=True, screen=frame.pantalla)
        self._deliver(frame, None, copy=True, save=True)

    def _deliver(self, frame, area, *, copy: bool, save: bool) -> None:
        def work():
            path = error = None
            try:
                if copy and not copy_image_bytes(captura.png(frame, area, rapido=True)):
                    error = "No se pudo copiar al portapapeles"
                if save:
                    path = captura.guardar(captura.png(frame, area))
            except captura.CapturaError as reason:
                error = str(reason)
            finally:
                frame.soltar()

            def finish():
                if path is not None:
                    self._post(app_name="Jugoo", summary="Captura guardada", body=_short(path),
                               app_icon="camera-photo-symbolic", image_path=str(path))
                if error:
                    self._fail(error)
                return False
            self._host._dispatch_main(finish)
        self._run(work)

    def _fail(self, reason: str) -> None:
        self._post(app_name="Jugoo", summary="No se pudo hacer la captura", body=reason,
                   app_icon="camera-photo-symbolic")

    def _send(self, **state) -> None:
        self._host._server.broadcast(Message(op="shot.state", payload={"session": self._session, **state}))
