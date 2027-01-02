"""La mascota recuerda lo que le cuentan, sabe de fechas y sigue una conversación."""
import json
import random
import re
from datetime import date, datetime, timedelta
from types import SimpleNamespace as N
from unittest.mock import Mock

import pytest

from shell.controllers import ai_prompt
from shell.controllers.ai_prompt import AiPromptController
from shell.eventbus import EventBus
from shell.models import NOTIFICATION_KIND_ASSISTANT
from shell.servicios.agenda import frases as frases_agenda
from shell.servicios.agenda.fechas import cuenta, hora_en, que_dia
from shell.servicios.agenda.servicio import Agenda
from shell.servicios.charla.gramatica import _CAMPO, _GRUPO, Gramatica
from shell.servicios.hilo.entender import continuar, erratas, partir
from shell.servicios.hilo.servicio import Hilo
from shell.servicios.memoria import frases as frases_memoria, servicio as modulo
from shell.servicios.memoria.entender import a_quien_lo_conto, apuntar, fechar, proxima
from shell.servicios.memoria.servicio import Memoria
from shell.servicios.notificaciones.notifications import NOTIFICATION_ACTION_INVOKED, NOTIFICATION_RECEIVED
from shell.servicios.recordatorios import servicio as recordatorios
from shell.servicios.recordatorios.servicio import Recordatorios
from shell.servicios.tareas.mascota import TareasMascota
from shell.servicios.tareas.tasks import TasksService

AHORA = datetime(2026, 12, 30, 15, 0)  # miércoles


# ── las frases ──
@pytest.mark.parametrize("frases", [frases_memoria, frases_agenda])
def test_ninguna_frase_sale_rota(frases):
    random.seed(7)
    gramatica = Gramatica(frases.GRUPOS)
    for grupo, opciones in frases.GRUPOS.items():
        for opcion in opciones:
            assert {g for g, _q in _GRUPO.findall(opcion)} <= set(frases.GRUPOS), opcion
    for tema, campos in frases.CAMPOS.items():
        usadas = []
        for _ in range(200):
            texto = gramatica.armar(tema, {campo: f"X{campo}" for campo in campos}, usadas)
            assert texto and not re.search(r"[\[\]{}<>]|  | [.,;:]|\.\.(?!\.)|:\S* \S+:$", texto), (tema, texto)
    usados = {campo for opciones in frases.GRUPOS.values() for opcion in opciones for campo in _CAMPO.findall(opcion)}
    assert usados <= set().union(*frases.CAMPOS.values())


# ── memoria ──
@pytest.mark.parametrize("frase, guarda", [
    ("la clave del wifi es Mi Casa 12", "la clave del wifi es Mi Casa 12"), ("mi talla es M.", "mi talla es M"),
    ("anota que Juan viene en bus", "Juan viene en bus"), ("apunta: código 445", "código 445"), ("recuerda que soy alérgico al maní", "soy alérgico al maní"),
    ("dejé las llaves en el cajón", "dejé las llaves en el cajón"), ("Juan me debe 50.000", "Juan me debe 50.000"), ("la entrega es el viernes", "la entrega es el viernes"),
    ("la vida es bella", None), ("¿mi talla es M?", None), ("cuál es mi talla", None), ("anota como tarea pagar la luz", None),
    ("recuerda que tengo que pagar la luz", None), ("recuérdame pagar la luz", None), ("recuerda comprar pan", None), ("abre mi carpeta", None), ("hola", None), ("", None),
])
def test_que_es_contarle_algo(frase, guarda):
    contado = apuntar(frase)
    assert (contado and contado[0]) == guarda


@pytest.mark.parametrize("texto, dicho", [
    ("mi placa es mi1me2", "tu placa es mi1me2"), ("dejé las llaves en mi cajón", "dejaste las llaves en tu cajón"), ("me llamo Carlos", "te llamas Carlos"),
    ("le presté 20.000 a Juan", "le prestaste 20.000 a Juan"), ("Juan me debe 50.000", "Juan te debe 50.000"), ("soy alérgico al maní", "eres alérgico al maní"),
    ("la clave de mi casa es dame", "la clave de tu casa es dame"),
])
def test_lo_devuelve_a_quien_lo_conto_sin_tocar_el_dato(texto, dicho):
    assert a_quien_lo_conto(texto) == dicho


@pytest.mark.parametrize("texto, guardado, fecha", [
    ("mi mamá cumple el 12 de marzo", "mi mamá cumple el 12 de marzo", "03-12"),
    ("la entrega es el viernes", "la entrega es el viernes 1 de enero", "2027-01-01"),
    ("la boda es el 5 de mayo de 2028", "la boda es el 5 de mayo de 2028", "2028-05-05"),
    ("mañana es el cumpleaños de Ana", "el 31 de diciembre es el cumpleaños de Ana", "12-31"),
    ("la boda es el 31 de febrero", "la boda es el 31 de febrero", ""), ("mi talla es M", "mi talla es M", ""), ("odio los lunes", "odio los lunes", ""),
])
def test_las_fechas_quedan_escritas(texto, guardado, fecha):
    assert fechar(texto, AHORA.date()) == (guardado, fecha)


def test_el_29_de_febrero_existe_todos_los_anos():
    assert proxima("02-29", date(2027, 1, 1)) == date(2027, 2, 28) and proxima("02-29", date(2028, 1, 1)) == date(2028, 2, 29)


# ── fechas ──
@pytest.mark.parametrize("texto, pasado, fecha", [
    ("navidad", False, "2027-12-25"), ("navidad", True, "2026-12-25"), ("semana santa", False, "2027-03-21"), ("viernes santo de 2024", False, "2024-03-29"),
    ("el dia de la madre", False, "2027-05-09"), ("el viernes", False, "2027-01-01"), ("el viernes", True, "2026-12-25"), ("15 de marzo de 2028", False, "2028-03-15"),
    ("en 45 dias", False, "2027-02-13"), ("en 2 meses", False, "2027-02-28"), ("el 3 de mayo", True, "2026-05-03"), ("el 31 de febrero", False, None), ("la fiesta", False, None),
])
def test_de_que_dia_se_habla(texto, pasado, fecha):
    dia = que_dia(texto, AHORA.date(), pasado=pasado)[0]
    assert (dia and dia.isoformat()) == fecha


def test_cuentas_y_zonas():
    assert [cuenta(n) for n in (1, 13, 15, 21, 90)] == ["1 día", "13 días", "15 días (2 semanas y 1 día)", "21 días (3 semanas)", "90 días (unos 3 meses)"]
    bogota = datetime.fromisoformat("2026-12-30T15:00:00-05:00")
    assert hora_en("Tokio", bogota).strftime("%d %H:%M") == "31 05:00" and hora_en("nueva york", bogota).hour == 15
    assert hora_en("la luna", bogota) is None


# ── el hilo ──
@pytest.mark.parametrize("frase, partes", [
    ("abre descargas y recuérdame en 20 comer", ["abre descargas", "recuérdame en 20 comer"]),
    ("busca el contrato, abre la carpeta web y luego dime un chiste", ["busca el contrato", "abre la carpeta web", "dime un chiste"]),
    ("recuérdame mañana a las 9 abrir la tienda y llamar a Ana", None), ("abre pan y queso", None), ("anota leer y busca ideas", None),
    ("busca el contrato y cópiame la ruta", None), ("busca el contrato y dame la ruta", None),
    ("dame la ruta de lo último que descargué y recuérdame en 20 mandarla", ["dame la ruta de lo último que descargué", "recuérdame en 20 mandarla"]), ("copia la ruta del contrato y recuérdame en 20 mandarla", ["copia la ruta del contrato", "recuérdame en 20 mandarla"]),
    ("la clave es y abre", None), ("anota leer; abre descargas", ["anota leer", "abre descargas"]), ("recuérdame en 20 que abre la tienda", None),
])
def test_dos_ordenes_solo_si_esta_claro(frase, partes):
    assert partir(frase) == (partes or [frase])


@pytest.mark.parametrize("antes, frase, entera", [
    ("qué tengo mañana", "¿y el viernes?", "qué tengo el viernes"), ("va a llover", "y mañana", "va a llover mañana"),
    ("cuánto llevo en firefox", "y en discord", "cuánto llevo en discord"), ("cuál es la clave del wifi", "¿y la del banco?", "cuál es la clave del banco"),
    ("cuánto falta para navidad", "y para pascua", "cuánto falta para pascua"), ("hola", "y ya", ""), ("", "y el viernes", ""), ("qué tengo mañana", "el viernes", ""),
])
def test_lo_que_sigue_a_lo_anterior(antes, frase, entera):
    assert continuar(frase, antes) == entera


@pytest.mark.parametrize("frase, primera", [
    ("recuerdme en 20 llamar a Dominga", "recuérdame en 20 llamar a Dominga"), ("holaaaa", "hola"), ("cuentame algo a ver", "cuentame algo"),
    ("un chsite", "un chiste"), ("cuento falta para navida", "cuánto falta para navidad"), ("hoy comí en casa de Ana", None), ("olvdia todo", None),
])
def test_erratas(frase, primera):
    assert next(iter(erratas(frase)), None) == primera


# ── todo junto, por la caja ──
@pytest.fixture
def m(tmp_path, monkeypatch):
    m = N(ahora=AHORA, avisos=[], bus=EventBus(), relojes={}, hablando=False, clima={"obtenido": AHORA.timestamp(), "serie": []})

    def reloj_de(gl):
        monkeypatch.setattr(gl, "timeout_add", lambda ms, f: m.relojes.setdefault(f.__name__, f) and 1)
        monkeypatch.setattr(gl, "timeout_add_seconds", lambda s, f: m.relojes.setdefault(f.__name__, f) and 1)
        monkeypatch.setattr(gl, "source_remove", lambda _n: None)
    for donde in (modulo, recordatorios, ai_prompt):
        reloj_de(donde.GLib)
    monkeypatch.setattr("shell.config.TASK_WATCHER_AI_ENABLED", False)

    def poner(**datos):
        aviso = N(id=len(m.avisos) + 1, kind=NOTIFICATION_KIND_ASSISTANT, dismissed=False, body=datos["body"],
                  actions=tuple(N(key=k, label=e) for k, e in datos.get("actions", ())), urgency=datos.get("urgency", 1))
        m.avisos.append(aviso)
        m.bus.emit(NOTIFICATION_RECEIVED, aviso)
        return aviso
    centro = N(paused=False, post_assistant=poner, get=lambda n: m.avisos[n - 1], dismiss=lambda _n: None, expire=lambda _n: None)
    def reloj(): return m.ahora
    m.r = Recordatorios(m.bus, centro, a_la_vista=lambda _n: False, path=tmp_path / "r.json", frases=tmp_path / "f.txt", reloj=reloj)
    m.tareas = TasksService(m.bus, path=tmp_path / "t.json")
    m.t = TareasMascota(m.bus, m.tareas, N(provider=None), centro, hablando=lambda: False, bloqueada=lambda: False, reloj=reloj, memoria=Mock())

    def crear():
        m.m = Memoria(m.bus, centro, recordar=m.r.pedir, hablando=lambda: m.hablando, bloqueada=lambda: False, path=tmp_path / "memoria.json", reloj=reloj)
        m.m.start()
    crear()
    m.crear, m.fichero = crear, tmp_path / "memoria.json"
    hilo = Hilo(m.bus, centro, corregibles=(m.r, m.t), reloj=reloj)
    clima = N(ajustes=lambda: {"mostrar": True, "unidad": "c"}, estado=lambda: m.clima)
    agenda = Agenda(centro, recordatorios=m.r, tareas=m.t.de_dia, memoria=m.m, clima=clima, reloj=reloj)
    m.r.start(); m.t.start(); hilo.start()
    m.caja = AiPromptController(Mock(), centro, close_other_overlays=Mock(), reminders=m.r, tasks=m.t, thread=hilo, memory=m.m, agenda=agenda,
                                assistant=N(speaking=False, answer=lambda *_a: False))

    def di(frase):
        """Lo que contesta en el globo o, si falta algo, en la caja."""
        antes = len(m.avisos)
        falta = m.caja.ask(frase)
        return f"? {falta}" if falta else m.avisos[-1].body if len(m.avisos) > antes else ""
    m.di = di
    return m


def test_recuerda_contesta_corrige_y_olvida(m):
    assert "la placa de tu carro es ABC123" in m.di("la placa de mi carro es ABC123").replace("La placa", "la placa")
    m.di("la clave del wifi es Hola 12"); m.di("la clave del banco es 99")
    assert "sin cifrar" in m.avisos[-1].body and all(aviso.urgency == 0 for aviso in m.avisos)  # no queda en el historial
    assert "ABC123" in m.di("¿cuál es la placa del coche?") and "Hola 12" in m.di("contraseña del internet")
    varias = m.di("cuál es la clave")
    assert "Hola 12" in varias and "99" in varias
    assert "99" in m.di("¿y la del banco?") and "Hola 12" not in m.avisos[-1].body
    cambio = m.di("la placa de mi carro es XYZ999")
    assert "XYZ999" in cambio and "ABC123" in cambio and "ABC123" not in m.di("cuál es la placa")
    assert "? De eso no tengo nada" in m.di("olvida lo del gimnasio") and "2 cosas" in m.di("olvida la clave")
    m.di("olvida la clave del wifi")
    assert "no me lo has contado" in m.di("cuál es la clave del wifi")
    m.di("deshazlo")
    assert "no me lo has contado" in m.di("cuál es mi talla")
    m.di("olvida la clave del wifi"); m.di("no, eso no")
    assert "Hola 12" in m.di("clave del wifi")


def test_sabe_que_mi_novia_es_ana(m):
    m.di("mi novia se llama Ana"); m.di("el cumpleaños de Ana es el 14 de febrero")
    assert "14 de febrero" in m.di("cuándo cumple mi novia") and "46 días" in m.di("cuánto falta para el cumpleaños de mi novia")


def test_la_memoria_sobrevive_y_es_privada(m):
    m.di("mi talla es M")
    assert m.fichero.stat().st_mode & 0o777 == 0o600
    m.crear()
    assert [i["texto"] for i in m.m._items] == ["mi talla es M"]
    m.fichero.write_text("{roto")
    m.crear()
    assert m.m._items == [] and m.fichero.with_suffix(".roto").read_text() == "{roto"


def test_olvidarlo_todo_pide_confirmacion(m):
    m.di("mi talla es M"); m.di("me gusta el café")
    assert "¿Seguro? Son 2" in m.di("olvida todo")
    m.di("qué tengo mañana")
    assert "¿Seguro?" in m.di("olvida todo") and len(m.m._items) == 2
    m.di("olvida todo")
    assert m.m._items == []


def test_si_no_se_puede_guardar_lo_dice(m, monkeypatch):
    monkeypatch.setattr(modulo, "escribir", Mock(side_effect=OSError("lleno")))
    assert "no cuentes con ello" in m.di("mi talla es M") and "no me lo has contado" in m.di("cuál es mi talla")


def test_avisa_la_vispera_y_el_dia_una_sola_vez(m):
    m.di("mi mamá cumple el 2 de enero")
    avisos = []
    for _ in range(4 * 24 * 4):
        m.ahora += timedelta(minutes=15)
        antes = len(m.avisos)
        m.hablando = m.ahora.hour == 17
        m.m.revisar()
        avisos += [(m.ahora.strftime("%d %H"), a.body) for a in m.avisos[antes:]]
    assert [cuando for cuando, _t in avisos] == ["01 18", "02 06"] and all("tu mamá cumple" in t.lower() for _c, t in avisos)
    assert json.loads(m.fichero.read_text())["recuerdos"][0]["avisado"] == "2027-01-02:es_hoy"


def test_con_hora_es_un_recordatorio(m):
    assert "15:00" in m.di("anota la cita con el médico el viernes a las 3 pm") and m.m._items == []
    assert m.r._items[0]["que"] == "la cita con el médico"


def test_la_agenda_lo_junta_todo(m, monkeypatch):
    monkeypatch.setattr("shell.servicios.tareas.tasks.datetime", N(now=lambda: AHORA))  # una tarea no sale en días de antes de crearla
    m.di("recuérdame mañana a las 9 pagar mi arriendo"); m.di("recuérdame todos los días a las 8 pm leer")
    m.tareas.add_task("Comprar pan", due_date="2026-12-31")
    m.di("la entrega es mañana")
    epoca = datetime(2026, 12, 31).timestamp()
    m.clima["serie"] = [{"t": epoca + h * 3600, "temp": 20 + h % 10, "s1": "rain" if h == 15 else "cloudy", "p1": 2.0 if h == 15 else 0.0} for h in range(24)]
    hoy = m.di("qué tengo mañana")
    assert "• Tarea: Comprar pan" in hoy and "• 9:00: pagar tu arriendo" in hoy and "• 20:00: leer" in hoy and "la entrega es el jueves 31" in hoy and "lluvia desde las 15:00" in hoy
    assert hoy.index("9:00: p") < hoy.index("20:00")
    viernes = m.di("¿y el viernes?")
    assert "20:00: leer" in viernes and "arriendo" not in viernes
    assert "Mañana: " in m.di("qué tengo esta semana")
    assert "15:00" in m.di("¿va a llover mañana?") and "20°" in m.di("qué clima hace mañana")
    assert "no llega el pronóstico" in m.di("va a llover el martes")
    m.clima["serie"] = []
    assert "no tengo el clima" in m.di("necesito sombrilla")


def test_cuanto_falta(m):
    m.di("mi cumpleaños es el 12 de marzo")
    assert "72 días" in m.di("cuánto falta para mi cumpleaños") and "72 días" in m.di("cuándo es mi cumpleaños")
    assert "360 días" in m.di("cuento falta para navida") and "domingo 9 de mayo" in m.di("cuándo es el día de la madre")
    assert "No sé cuándo es eso" in m.di("cuánto falta para el concierto") and "2 horas" in m.di("cuánto falta para las 5 pm")
    assert "martes 29" in m.di("qué día fue ayer") and "miércoles" in m.di("qué día es hoy").lower() and "15:00" in m.di("qué hora es")


def test_mejor_a_las_6_y_deshazlo(m):
    def hora(): return [(i["cuando"].strftime("%d %H:%M"), i["que"]) for i in m.r._items]
    m.di("recuérdame el viernes a las 4 pm llamar a Ana")
    m.di("mejor a las 6")
    assert hora() == [("01 18:00", "llamar a Ana")]  # sigue siendo el viernes y por la tarde
    m.di("no, mañana")
    assert hora() == [("31 18:00", "llamar a Ana")]
    assert "no lo sé hacer" in m.di("mejor con calma")
    m.di("deshazlo")
    assert hora() == [("01 18:00", "llamar a Ana")]
    m.di("recuérdame los lunes a las 9 pm leer"); m.di("mejor a las 8 pm")
    assert hora()[-1] == ("04 20:00", "leer") and m.r._items[-1]["repite"] == "dias:0"
    m.ahora += timedelta(seconds=5)
    m.di("tarea: pagar la luz mañana"); m.di("mejor para el viernes")
    assert [(t.title, t.due_date) for t in m.tareas.records()] == [("Pagar la luz", "2027-01-01")]
    m.ahora += timedelta(hours=1)
    assert "nada reciente" in m.di("deshazlo") and "de qué hablábamos" in m.di("mejor a las 6")


def test_repite_y_entiende_dedazos(m):
    m.di("recuerdme en 20 sacar la ropa")
    dicho = m.avisos[-1].body
    assert "15:20" in dicho and m.di("repite") == dicho
    assert "no lo sé hacer" in m.di("xyz abc")
    hora = m.di("qué hora es en tokio")
    assert "05:00" in hora.replace(" 5:", " 05:") and "5:00" in m.di("otra")


def test_dos_ordenes_de_una_vez(m):
    m.di("recuérdame en 20 comer y tarea: pagar la luz")
    assert len(m.r._items) == 1 and not m.tareas.records()
    siguiente = m.relojes["_next"]
    m.caja._assistant.speaking = True
    assert siguiente() and not m.tareas.records()  # aún está leyendo lo primero
    m.caja._assistant.speaking = False
    assert not siguiente() and [t.title for t in m.tareas.records()] == ["Pagar la luz"]
    # Si a la primera le falta algo no se hace ninguna: la frase entera sigue en la caja.
    assert m.di("recuérdame comer y tarea: leer").startswith("? ¿Cuándo?") and len(m.tareas.records()) == 1
    m.di("qué hora es y recuérdame cenar")
    m.caja._next()
    assert "Lo otro no lo hice, «recuérdame cenar»" in m.avisos[-1].body


@pytest.mark.parametrize("frase", ["recuérdame en 20 sacar la ropa", "tarea: leer", "qué tareas tengo", "mis recordatorios"])
def test_no_se_mete_en_lo_de_los_demas(m, frase):
    for skill in (m.m, m.caja._skills[0], next(s for s in m.caja._skills if isinstance(s, Agenda))):
        assert skill.pedir(frase) == (False, None)


def test_cobrar_de_vez_en_cuando_desde_la_caja(m):
    dicho = m.di("recuerdame de vez en cuando para cobrarle hasta el dia que me pague, de vez en cuando")
    assert dicho.startswith("Listo, cada 1 o 2 días te recuerdo cobrarle, hasta que te pague.")
    assert "cobrarle" not in m.di("qué tengo el domingo")  # qué día tocará después no se sabe
    assert m.di("ya me pagó") == "Listo, ya no te lo recuerdo más: cobrarle." and m.r._items == []
    m.di("deshazlo")
    assert [i["hasta"] for i in m.r._items] == ["me pague"]
