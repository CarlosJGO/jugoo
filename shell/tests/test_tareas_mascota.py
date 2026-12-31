"""La mascota recuerda las tareas de hoy, las apunta y las enseña."""
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell import config
from shell.eventbus import EventBus
from shell.models import ActiveWindow
from shell.servicios.escritorio.hyprland import ACTIVE_WINDOW_CHANGED
from shell.servicios.notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from shell.servicios.recordatorios import decir
from shell.servicios.tareas import mascota as modulo
from shell.servicios.tareas.aidyc_service import AIDYC_TASKS_CHANGED
from shell.servicios.tareas.mascota import DESHACER, HECHA, LUEGO, TareasMascota
from shell.servicios.tareas.tasks import TasksService
from shell.servicios.tareas.vigilancia.estado import ReminderState
from shell.tests.test_tasks_panel import FakeProvider

HOY = date.today()  # TasksService usa la fecha de verdad


@pytest.fixture
def m(tmp_path, monkeypatch):
    m = SimpleNamespace(ahora=datetime.combine(HOY, datetime.min.time()) + timedelta(hours=10), dichos=[], reloj=None,
                        hablando=False, bloqueada=False, bus=EventBus())
    monkeypatch.setattr(config, "TASK_WATCHER_ENABLED", True)
    monkeypatch.setattr(decir.random, "choice", lambda frases: frases[0])

    def poner_reloj(_seg, f):
        assert m.reloj is None
        m.reloj = f
        return 7
    monkeypatch.setattr(modulo.GLib, "timeout_add_seconds", poner_reloj)
    monkeypatch.setattr(modulo.GLib, "source_remove", lambda _n: setattr(m, "reloj", None))

    def decirlo(**datos):
        m.dichos.append(datos)
        return SimpleNamespace(id=len(m.dichos))
    m.avisos = SimpleNamespace(paused=False, post_assistant=decirlo, expire=lambda _n: None)
    m.tareas = TasksService(m.bus, path=tmp_path / "tasks.json")
    m.aidyc = SimpleNamespace(provider=None, toggle=Mock())
    m.t = TareasMascota(m.bus, m.tareas, m.aidyc, m.avisos, hablando=lambda: m.hablando, bloqueada=lambda: m.bloqueada,
                        reloj=lambda: m.ahora, memoria=ReminderState())
    m.t.start()

    def a_las(hora, minuto=0):
        m.ahora = m.ahora.replace(hour=hora, minute=minuto)
        antes = len(m.dichos)
        assert m.reloj()
        return [d["body"] for d in m.dichos[antes:]]
    m.a_las = a_las
    m.pulsar = lambda clave: m.bus.emit(NOTIFICATION_ACTION_INVOKED, (len(m.dichos), clave))
    return m


def test_el_reloj_corre_solo_si_queda_algo_y_esta_encendido(m, monkeypatch):
    assert m.reloj is None
    tarea = m.tareas.add_task("Comprar pan")
    assert m.reloj
    m.tareas.toggle(tarea.id)
    assert m.reloj is None
    m.tareas.toggle(tarea.id)
    monkeypatch.setattr(config, "TASK_WATCHER_ENABLED", False)
    m.t.ajustar()
    assert m.reloj is None


def test_lo_dice_al_caer_la_tarde_y_no_insiste(m):
    m.tareas.add_task("Comprar pan")
    m.tareas.add_task("Informe del mes")
    assert m.a_las(10) == [] and m.a_las(18, 50) == []
    assert m.a_las(19, 5) == ["Para hoy te falta comprar pan."] and m.dichos[-1]["meta"] == "Vence hoy · y 1 más"
    assert m.a_las(19, 6) == ["Para hoy sigue pendiente «Informe del mes»."]
    assert m.a_las(19, 30) == []


@pytest.mark.parametrize("estorbo", ["hablando", "bloqueada", "paused"])
def test_espera_a_que_haya_alguien_y_no_interrumpe(m, estorbo):
    m.tareas.add_task("Comprar pan")
    quien = m.avisos if estorbo == "paused" else m
    setattr(quien, estorbo, True)
    assert m.a_las(19, 5) == []
    setattr(quien, estorbo, False)
    assert len(m.a_las(19, 6)) == 1


def test_distraido_lo_dice_antes(m, monkeypatch):
    m.tareas.add_task("Comprar pan")
    monkeypatch.setattr("shell.servicios.tareas.vigilancia.contexto.time.time", lambda: m.ahora.timestamp())
    m.bus.emit(ACTIVE_WINDOW_CHANGED, ActiveWindow(app_class="steam_app_1", title="Juego", application_name="Juego", address="0x1", icon=""))
    assert m.a_las(10, 15) == []
    assert m.a_las(10, 25) == ["Llevas 25 minutos de descanso. Para hoy te falta comprar pan."]


def test_ya_la_hice_y_en_una_hora(m):
    tarea = m.tareas.add_task("Comprar pan")
    m.tareas.add_task("Informe")
    m.a_las(19)
    m.pulsar(HECHA)
    assert m.dichos[-1]["body"] == "¡Una menos! Te queda una para hoy."
    assert {t.id: t.status for t in m.tareas.snapshot.tasks}[tarea.id] == "completed"
    m.a_las(19, 10)
    m.pulsar(LUEGO)
    assert m.a_las(20, 5) == []
    assert len(m.a_las(20, 11)) == 1
    numero = len(m.dichos)
    m.tareas.toggle(next(t.id for t in m.tareas.snapshot.tasks if t.title == "Informe"))  # en el panel
    m.pulsar(HECHA)
    assert len(m.dichos) == numero and all(t.status == "completed" for t in m.tareas.snapshot.tasks)  # no la reabre


def test_de_aidyc_solo_las_mias_y_con_fecha(m):
    remoto = FakeProvider(usuario="yo")
    for numero, (titulo, quien, vence) in enumerate((("Mía", "yo", HOY), ("De Ana", "ana", HOY), ("Sin fecha", "yo", None),
                                                     ("Luego", "yo", HOY + timedelta(days=3)))):
        remoto.add(numero, titulo, asignado=quien)
        antes = remoto._board[-1]
        remoto._board[-1] = type(antes)(**{**antes.__dict__, "due_date": vence and vence.isoformat(),
                                           "occurrence_date": (vence or HOY).isoformat()})
    m.aidyc.provider = remoto
    m.bus.emit(AIDYC_TASKS_CHANGED, None)
    assert m.a_las(19) == ["Para hoy sigue pendiente «Mía»."] and m.dichos[-1]["meta"] == "Vence hoy"
    m.pulsar(HECHA)
    m.aidyc.toggle.assert_called_once_with("aidyc:0")
    remoto.needs_login = True
    m.t.ajustar()
    assert m.reloj is None


@pytest.mark.parametrize("frase, titulo, dia, repite", [
    ("tarea: comprar pan", "Comprar pan", 0, "none"),
    ("anota como tarea pagar la luz para mañana", "Pagar la luz", 1, "none"),
    ("agrégame una tarea: leer todos los días", "Leer", 0, "daily"),
    ("nueva tarea pagar el arriendo el 5 de cada mes", "Pagar el arriendo", 0, "monthly"),
    ("crea una tarea de llamar a mamá pasado mañana", "Llamar a mamá", 2, "none"),
])
def test_apunta_tareas(m, frase, titulo, dia, repite):
    assert m.t.pedir(frase) == (True, None)
    (tarea,) = m.tareas.records()
    assert (tarea.title, tarea.repeat) == (titulo, repite)
    if repite == "none":
        assert tarea.due_date == (HOY + timedelta(days=dia)).isoformat()
    elif repite == "monthly":
        assert tarea.month_day == 5
    m.pulsar(DESHACER)
    assert m.tareas.records() == ()


def test_pregunta_lista_y_deja_pasar_lo_que_no_es_suyo(m):
    assert "¿Qué tarea?" in m.t.pedir("nueva tarea")[1]
    assert "cada día o cada mes" in m.t.pedir("tarea: correr los lunes")[1]
    assert "no existe" in m.t.pedir("tarea: correr el 31 de febrero")[1]
    m.t.pedir("mis tareas")
    assert m.dichos[-1]["body"] == "No tienes tareas para hoy."
    m.tareas.add_task("Comprar pan")
    m.tareas.add_task("Vieja", due_date=(HOY - timedelta(days=2)).isoformat())
    for frase in ("¿qué tareas tengo para hoy?", "tareas pendientes", "qué tengo para hoy"):
        assert m.t.pedir(frase) == (True, None)
        assert set(m.dichos[-1]["body"].splitlines()) == {"• Comprar pan", "• Vieja (vencida)"}
    for frase in ("recuérdame en 20 hacer la tarea", "la tarea de mates es en 20, recuérdame", "abre la carpeta tareas", "hola"):
        assert m.t.pedir(frase) == (False, None)
