"""Tasks panel: AIDYC never syncs on open/tab switch; mine vs team; Qt adapter."""
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell.eventbus import EventBus
from shell.models import TaskSnapshot
from shell.qt.bridge.protocol import BridgeError, validate_message
from shell.qt.host.tasks import QtTasksPanel
from shell.servicios.tareas import panel as model
from shell.servicios.tareas.aidyc_client import AidycAuthError, AidycConflictError
from shell.servicios.tareas.aidyc_service import AIDYC_TASKS_CHANGED, AidycTasksService
from shell.servicios.tareas.tasks import TasksService


def _snap(local_id, title, status="pending"):
    return TaskSnapshot(id=local_id, title=title, notes="", repeat="none", due_date=None, month_day=1,
                        status=status, period_key="", missed_count=0, created_at="",
                        occurrence_date="2026-12-14")


class FakeProvider:
    def __init__(self, *, gestor=True, needs_login=False, usuario="yo"):
        self.es_gestor = gestor
        self.needs_login = needs_login
        self.session_active = not needs_login
        self.connected = True
        self.last_error = ""
        self.last_sync = "2026-12-14T10:00:00"
        self.identity = SimpleNamespace(usuario=usuario)
        self.identity_label = usuario
        self.calls = []
        self._links = []
        self._board = []

    def add(self, ident, title, *, asignado="", creador="", estado="pendiente"):
        snap = {"asignado_a": asignado, "creado_por_id": creador, "titulo": title, "estado": estado}
        local = f"aidyc:{ident}"
        self._links.append(SimpleNamespace(local_id=local, snapshot=snap))
        self._board.append(_snap(local, title, "completed" if estado == "completada" else "pending"))

    def links(self):
        return tuple(self._links)

    def board(self, _today=None):
        return tuple(self._board)

    def __getattr__(self, name):  # pull, toggle, posponer, create, update, login, list_usuarios…
        def call(*args, **kwargs):
            self.calls.append(name)
            return [{"usuario": "ana", "nombre": "Ana"}] if name == "list_usuarios" else True
        return call


def _service(provider):
    bus = EventBus()
    events = []
    bus.subscribe(AIDYC_TASKS_CHANGED, lambda _p: events.append(1))
    service = AidycTasksService(bus, lambda _k: None, dispatch_main=lambda fn: fn(),
                                run_job=lambda job: job(), provider_factory=lambda _get: provider)
    return service, events


def test_sync_pulls_once_and_loads_team_once():
    provider = FakeProvider()
    service, events = _service(provider)
    assert service.sync()
    assert service.sync()
    assert provider.calls == ["pull", "list_usuarios", "pull"]
    assert service.users == [{"usuario": "ana", "nombre": "Ana"}]
    assert not service.busy and events


def test_sync_refused_without_login():
    service, _ = _service(FakeProvider(needs_login=True))
    assert not service.sync()


def test_login_error_is_reported_and_does_not_pull():
    provider = FakeProvider(needs_login=True)

    def bad_login(*_a, **_k):
        raise AidycAuthError("Usuario o contraseña incorrectos")

    provider.login = bad_login
    service, _ = _service(provider)
    service.login("yo", "mal")
    assert service.login_error == "Usuario o contraseña incorrectos"
    assert "pull" not in provider.calls


def test_conflict_on_save_reloads_and_explains():
    provider = FakeProvider()

    def conflict(*_a, **_k):
        raise AidycConflictError("409")

    provider.update = conflict
    service, _ = _service(provider)
    service.save("aidyc:1", {"titulo": "x"})
    assert "Otra persona" in service.notice and provider.calls == ["pull"]


def test_worker_runs_off_the_calling_thread():
    import threading

    provider = FakeProvider()
    seen = []
    provider.pull = lambda: seen.append(threading.current_thread().name)
    service = AidycTasksService(EventBus(), lambda _k: None, dispatch_main=lambda fn: fn(),
                                provider_factory=lambda _get: provider)
    service.sync()
    for _ in range(100):
        if seen:
            break
        threading.Event().wait(0.01)
    assert seen == ["aidyc-tasks"]


def _sections(provider, order=model.ORDER_GROUPS, tab=model.TAB_TODAY, local=None, tmp=None):
    service = local or TasksService(EventBus(), path=tmp / "t.json")
    return model.task_sections(service, provider, model.Taxonomy(lambda _k: None), tab=tab,
                               browse_date=date.today(), order=order)


def test_gestor_groups_local_mine_and_team(tmp_path):
    local = TasksService(EventBus(), path=tmp_path / "t.json")
    local.add_task("Comprar pan")
    provider = FakeProvider(gestor=True, usuario="yo")
    provider.add(1, "Asignada a mí", asignado="yo")
    provider.add(2, "Mía sin asignar", creador="yo")
    provider.add(3, "De Ana", asignado="ana")
    provider.add(4, "Hecha", asignado="ana", estado="completada")
    sections, empty = _sections(provider, local=local)
    titles = {s["title"]: [r["title"] for r in s["rows"]] for s in sections}
    assert empty == ""
    assert titles == {"Local": ["Comprar pan"], "AIDYC · Asignadas a mí": ["Asignada a mí", "Mía sin asignar"],
                      "AIDYC · Equipo": ["De Ana"]}
    sources = {r["title"]: r["source"] for s in sections for r in s["rows"]}
    assert sources["Comprar pan"] == "local" and sources["De Ana"] == "aidyc"
    assert all(not r["can_delete"] for s in sections[1:] for r in s["rows"])
    done, _ = _sections(provider, tab=model.TAB_DONE, local=local)
    assert [(s["title"], [r["title"] for r in s["rows"]]) for s in done] == [("AIDYC", ["Hecha"])]


def test_member_sees_one_aidyc_group(tmp_path):
    provider = FakeProvider(gestor=False)
    provider.add(1, "Mía", asignado="yo")
    sections, _ = _sections(provider, tmp=tmp_path)
    assert [s["title"] for s in sections] == ["AIDYC"]


def test_creation_order_mixes_sources(tmp_path):
    local = TasksService(EventBus(), path=tmp_path / "t.json")
    local.add_task("Local nueva")
    provider = FakeProvider()
    provider.add(1, "Remota vieja")
    provider._board[0] = provider._board[0].__class__(**{**provider._board[0].__dict__, "created_at": "2020-01-01 09:00:00"})
    sections, _ = _sections(provider, order=model.ORDER_CREATED, local=local)
    assert len(sections) == 1 and sections[0]["title"] == ""
    assert [r["title"] for r in sections[0]["rows"]] == ["Remota vieja", "Local nueva"]


def test_aidyc_hidden_while_logged_out(tmp_path):
    provider = FakeProvider(needs_login=True)
    provider.add(1, "No se ve")
    sections, empty = _sections(provider, tmp=tmp_path)
    assert sections == [] and empty == "No hay tareas pendientes"


@pytest.fixture
def panel(tmp_path):
    host = SimpleNamespace(_show_generation=5, is_visible=True, current_view="tasks",
                           _server=SimpleNamespace(broadcast=Mock()))
    local = TasksService(EventBus(), path=tmp_path / "tasks.json")
    provider = FakeProvider()
    aidyc, _ = _service(provider)
    return QtTasksPanel(host, local, aidyc, lambda _k: None), provider


def test_snapshot_and_order_read_cache_without_network(panel):
    qt, provider = panel
    provider.add(1, "Remota")
    assert qt.handle({"session": 5, "kind": "view", "order": "creacion"})["ok"]
    snapshot = qt.snapshot()
    assert snapshot["order"] == "creacion" and snapshot["aidyc"]["enabled"]
    assert [r["title"] for s in snapshot["sections"] for r in s["rows"]] == ["Remota"]
    assert provider.calls == []  # no pull, no users


def test_actions_route_by_task_source(panel):
    qt, provider = panel
    provider.add(1, "Remota")
    qt.handle({"session": 5, "kind": "save", "title": "Nueva AIDYC", "source": "aidyc"})
    qt.handle({"session": 5, "kind": "save", "title": "Nueva local", "source": "local"})
    qt.handle({"session": 5, "kind": "toggle", "id": "aidyc:1"})
    assert "create" in provider.calls and "toggle" in provider.calls
    assert [r.title for r in qt.service.records()] == ["Nueva local"]
    assert qt.handle({"session": 5, "kind": "delete", "id": "aidyc:1"})["error"]


def test_local_save_toggle_delete_and_date_view(panel):
    qt, _ = panel
    assert qt.handle({"session": 5, "kind": "save", "title": "Comprar pan", "due_date": date.today().isoformat()})["ok"]
    rows = [r for s in qt.snapshot()["sections"] for r in s["rows"]]
    assert [r["title"] for r in rows] == ["Comprar pan"] and rows[0]["edit"]["title"] == "Comprar pan"
    qt.handle({"session": 5, "kind": "toggle", "id": rows[0]["id"], "date": rows[0]["date"]})
    assert [r["done"] for s in qt.snapshot()["sections"] for r in s["rows"]] == [True]
    assert qt.handle({"session": 5, "kind": "view", "date": "no-es-fecha"})["error"]
    qt.handle({"session": 5, "kind": "delete", "id": rows[0]["id"]})
    assert qt.snapshot()["empty"] == "No hay tareas pendientes"


def test_stale_session_is_rejected(panel):
    qt, _ = panel
    assert not qt.handle({"session": 4, "kind": "sync"})["ok"]


def test_disabled_aidyc_shows_only_local(tmp_path):
    host = SimpleNamespace(_show_generation=1, is_visible=True, current_view="tasks",
                           _server=SimpleNamespace(broadcast=Mock()))
    aidyc, _ = _service(None)
    qt = QtTasksPanel(host, TasksService(EventBus(), path=tmp_path / "t.json"), aidyc, lambda _k: None)
    snapshot = qt.snapshot()
    assert snapshot["aidyc"] == {"enabled": False}
    assert qt.handle({"session": 1, "kind": "save", "title": "x", "source": "aidyc"})["error"]


def _msg(payload):
    return {"type": "request", "id": "1", "op": "tasks.action", "payload": payload}


def test_protocol_validates_tasks_actions():
    validate_message(_msg({"session": 1, "kind": "login", "username": "a", "password": "b", "remember": True}))
    for bad in ({"session": 1, "kind": "rm"}, {"session": "1", "kind": "sync"},
                {"session": 1, "kind": "save", "title": 3}, {"session": 1, "kind": "login", "remember": "si"}):
        with pytest.raises(BridgeError):
            validate_message(_msg(bad))
