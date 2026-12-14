"""AidyC tasks for the shell: one provider, every network call off the UI thread.

Syncing is explicit: once when Jugoo starts, after a login and when the user
presses Sync. Opening the tasks panel or switching to the AIDYC tab only reads
the local cache, so it never waits on the network. Mutations (complete, reopen,
snooze, create, edit) run on the same single worker, in order, and publish
``AIDYC_TASKS_CHANGED`` when they finish.
"""

from __future__ import annotations

import queue
import threading
from typing import Any, Callable

from .aidyc_client import AidycClientError, AidycConflictError
from .aidyc_provider import AidycTaskProvider, build_aidyc_provider_from_settings

AIDYC_TASKS_CHANGED = "aidyc_tasks_changed"
AIDYC_SETTING_KEYS = (
    "aidyc.enabled", "aidyc.base_url", "aidyc.api_key",
    "aidyc.padre_db", "aidyc.timeout_sec",
)

Job = Callable[[], None]


class AidycTasksService:
    def __init__(
        self,
        event_bus,
        get_setting: Callable[[str], Any],
        *,
        dispatch_main: Callable[[Callable[[], Any]], None] | None = None,
        run_job: Callable[[Job], None] | None = None,
        provider_factory: Callable[..., AidycTaskProvider | None] = build_aidyc_provider_from_settings,
    ) -> None:
        self._event_bus = event_bus
        self._get = get_setting
        self._dispatch_main = dispatch_main or _glib_idle
        self._factory = provider_factory
        self._provider: AidycTaskProvider | None = None
        self._built = False
        self._pending = 0
        self._lock = threading.Lock()
        self.users: list[dict[str, Any]] = []
        self.login_error = ""
        self.notice = ""
        self._run_job = run_job or self._start_worker()

    # —— state (read on the main thread) ——
    @property
    def provider(self) -> AidycTaskProvider | None:
        if not self._built:
            self._provider = self._factory(self._get)
            self._built = True
        return self._provider

    @property
    def enabled(self) -> bool:
        return self.provider is not None

    @property
    def busy(self) -> bool:
        return self._pending > 0

    def invalidate(self) -> None:
        """Settings changed: rebuild the provider on next use."""
        self._built = False
        self._provider = None
        self.users = []

    # —— commands ——
    def sync(self) -> bool:
        """Pull tasks (and the team list once). Returns False when not possible."""
        provider = self.provider
        if provider is None or provider.needs_login:
            return False

        def job() -> None:
            provider.pull()
            if provider.connected and not self.users:
                self.users = provider.list_usuarios()

        self._submit(job)
        return True

    def login(self, username: str, password: str, *, remember: bool = False) -> None:
        provider = self.provider
        if provider is None:
            self.login_error = "Activa la integración AIDYC en Ajustes"
            self._changed()
            return
        if not username.strip() or not password:
            self.login_error = "Escribe usuario y contraseña"
            self._changed()
            return
        self.login_error = ""

        def job() -> None:
            try:
                provider.login(username, password, remember=remember)
            except AidycClientError as error:
                self.login_error = str(error) or "No se pudo iniciar sesión"
                return
            except Exception as error:  # noqa: BLE001 — shown in the form
                self.login_error = str(error) or "No se pudo iniciar sesión"
                return
            provider.pull()
            self.users = provider.list_usuarios()

        self._submit(job)

    def logout(self) -> None:
        provider = self.provider
        if provider is not None:
            provider.logout()  # local only: session file + cache
        self.users = []
        self.login_error = ""
        self._changed()

    def toggle(self, task_id: str) -> None:
        self._mutate(lambda provider: provider.toggle(task_id))

    def snooze(self, task_id: str, minutes: int = 15) -> None:
        self._mutate(lambda provider: provider.posponer(task_id, minutos=minutes))

    def save(self, task_id: str | None, body: dict[str, Any]) -> None:
        def run(provider: AidycTaskProvider) -> None:
            if not task_id:
                provider.create(body)
                return
            try:
                provider.update(task_id, body)
            except AidycConflictError:
                self.notice = "Otra persona cambió esta tarea: se recargó, revisa y vuelve a guardar."
                provider.pull()

        self._mutate(run)

    # —— internals ——
    def _mutate(self, action: Callable[[AidycTaskProvider], Any]) -> None:
        provider = self.provider
        if provider is None or provider.needs_login:
            return
        self.notice = ""
        self._submit(lambda: action(provider))

    def _submit(self, job: Job) -> None:
        with self._lock:
            self._pending += 1
        self._changed()  # show "busy" right away

        def wrapped() -> None:
            try:
                job()
            finally:
                with self._lock:
                    self._pending -= 1
                self._changed()

        self._run_job(wrapped)

    def _changed(self) -> None:
        def emit() -> bool:
            self._event_bus.emit(AIDYC_TASKS_CHANGED, None)
            return False

        self._dispatch_main(emit)

    def _start_worker(self) -> Callable[[Job], None]:
        jobs: queue.Queue[Job] = queue.Queue()

        def loop() -> None:
            while True:
                job = jobs.get()
                try:
                    job()
                except Exception as error:  # noqa: BLE001 — keep the worker alive
                    print(f"jugoo aidyc: {error}", flush=True)

        threading.Thread(target=loop, name="aidyc-tasks", daemon=True).start()
        return jobs.put


def _glib_idle(callback: Callable[[], Any]) -> None:
    from gi.repository import GLib

    GLib.idle_add(callback)
