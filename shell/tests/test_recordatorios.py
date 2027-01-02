"""Recordatorios de la mascota: entender la frase, guardarla y decirla a su hora."""
import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell.controllers.ai_prompt import AiPromptController
from shell.eventbus import EventBus
from shell.servicios.notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from shell.servicios.recordatorios import decir, servicio
from shell.servicios.recordatorios.entender import CONFIRMAR, FALTA, NADA, RECORDAR, entender
from shell.servicios.recordatorios.repetir import en_palabras, siguiente
from shell.servicios.recordatorios.servicio import DESHACER, HECHO, MAS_TARDE, TERMINAR, Recordatorios, dia_y_hora

AHORA = datetime(2026, 12, 30, 15, 0)  # miércoles


@pytest.mark.parametrize("frase, cuando, que", [
    ("recuérdame en 20 sacar la ropa", "30 15:20", "sacar la ropa"),
    ("ahorita en 30 tengo que llamar a mi mamá, me recuerdas", "30 15:30", "llamar a mi mamá"),
    ("tengo que sacar la basura en media hora, avísame", "30 15:30", "sacar la basura"),
    ("en una hora y media toca apagar el horno", "30 16:30", "apagar el horno"),
    ("en 1 hora y 20 minutos avísame del horno", "30 16:20", "horno"),
    ("ponme a llamar al banco en treinta y cinco minutos, me avisas?", "30 15:35", "ponme a llamar al banco"),
    ("oye que no se me olvide pagar el internet mañana a las 9", "31 09:00", "pagar el internet"),
    ("a las 5 y media tengo reunión con Laura", "30 17:30", "reunión con Laura"),
    ("a las 6 menos cuarto tengo reunión", "30 17:45", "reunión"),
    ("me avisas en veinte minuticos para bajar el arroz porfa", "30 15:20", "bajar el arroz"),
    ("Avísame a las 8 de la noche que empieza el partido", "30 20:00", "empieza el partido"),
    ("dentro de 2 horas debo tomarme la pastilla", "30 17:00", "tomarme la pastilla"),
    ("acuérdame el viernes a las 10 am de entregar el informe", "01 10:00", "entregar el informe"),
    ("no me dejes olvidar la leche, en 15", "30 15:15", "la leche"),
    ("recuérdame comprar pan, leche y 2 huevos en 10 min", "30 15:10", "comprar pan, leche y 2 huevos"),
    ("recuérdame caminar 30 minutos mañana a las 6 pm", "31 18:00", "caminar 30 minutos"),
    ("recuérdame mañana por la mañana a las 7 regar las matas", "31 07:00", "regar las matas"),
    ("recuérdame el 15 de enero a las 9 pagar el arriendo", "15 09:00", "pagar el arriendo"),
    ("recuérdame a las 12 de la noche felicitar a Ana", "31 00:00", "felicitar a Ana"),
    ("ey recuerdame q en 40 min empieza la clase", "30 15:40", "empieza la clase"),
    ("hazme acordar de la reunión del jueves a las 4 pm", "31 16:00", "la reunión"),
    ("ponme una alarma a las 17:45", "30 17:45", "alarma"),
    ("recuérdame lavar todas las ollas en 20", "30 15:20", "lavar todas las ollas"),
    ("me hablas en 3 minutos para ver si esto funciona", "30 15:03", "ver si esto funciona"),
    ("recuérdame a las 8 am tomar agua", "31 08:00", "tomar agua"),  # ya pasaron: las de mañana
])
def test_entiende_cuando_y_que(frase, cuando, que):
    pedido = entender(frase, AHORA)
    assert (pedido.clase, pedido.cuando and pedido.cuando.strftime("%d %H:%M"), pedido.que) == (RECORDAR, cuando, que)


@pytest.mark.parametrize("frase, clase, pista", [
    ("recuérdame pagar la luz", FALTA, "Cuándo"),
    ("recuérdame en un rato lavar los platos", FALTA, "cuánto tiempo"),
    ("dentro de un rato me recuerdas tomar agua", FALTA, "cuánto tiempo"),
    ("avísame cuando sean las 9 de la noche", FALTA, "Qué te recuerdo"),
    ("recuérdame estudiar mañana", FALTA, "qué hora"),
    ("en 5 me acuerdas", FALTA, "Qué te recuerdo"),
    ("a las 3 tengo cita", FALTA, "De la mañana"),          # son las 3 en punto
    ("recuérdame mañana a las 6 salir", FALTA, "De la mañana"),
    ("recuérdame cada año el cumpleaños de Ana", FALTA, "no lo sé repetir"),
    ("recuérdame todos los días leer", FALTA, "qué hora"),
    ("recuérdame todos los meses a las 9 pagar la luz", FALTA, "Qué día del mes"),
    ("recuérdame cada semana a las 9 pagar la luz", FALTA, "Qué día de la semana"),
    ("recuérdame cada 5 segundos parpadear", FALTA, "demasiado seguido"),
    ("recuérdame todos los días hasta el viernes a las 9 leer", FALTA, "hasta"),
    ("recuérdame los lunes a las 6 correr", FALTA, "De la mañana"),
    ("me gusta comer todos los días", NADA, ""),
    ("háblame de los perros", NADA, ""),
    ("dime un chiste", NADA, ""),
    ("recuérdame hoy a las 9 am correr", FALTA, "ya pasó"),
    ("recuérdame el 31 de febrero a las 9 correr", FALTA, "no existe"),
    ("recuérdame a las 27 correr", FALTA, "no existe"),
    ("en 20 llega el domicilio", CONFIRMAR, ""),
    ("cuánto es 20 por 30", NADA, ""),
    ("quién ganó el mundial en 2014", NADA, ""),
    ("abre steam", NADA, ""),
    ("mañana es viernes", NADA, ""),
    ("tengo sueño", NADA, ""),
    ("", NADA, ""),
])
def test_si_duda_pregunta_y_si_no_es_para_el_lo_deja(frase, clase, pista):
    pedido = entender(frase, AHORA)
    assert pedido.clase == clase and pista in pedido.pregunta


@pytest.fixture
def mascota(tmp_path, monkeypatch):
    """El servicio con un reloj y un temporizador de mentira, y sin globo de verdad."""
    m = SimpleNamespace(ahora=AHORA, relojes={}, avisos={}, visible=None, bus=EventBus())
    monkeypatch.setattr(servicio.GLib, "timeout_add", lambda ms, f: m.relojes.setdefault(max(m.relojes, default=0) + 1, (ms, f)) and max(m.relojes))
    monkeypatch.setattr(servicio.GLib, "source_remove", lambda n: m.relojes.pop(n))

    def poner(**datos):
        aviso = SimpleNamespace(id=len(m.avisos) + 1, dismissed=False, **datos)
        m.avisos[aviso.id], m.visible = aviso, aviso.id
        return aviso
    m.centro = SimpleNamespace(paused=False, post_assistant=poner, get=m.avisos.get,
                               dismiss=lambda n: setattr(m.avisos[n], "dismissed", True))

    def crear():
        m.r = Recordatorios(m.bus, m.centro, a_la_vista=lambda n: m.visible == n, path=tmp_path / "r.json",
                            frases=tmp_path / "f.txt", reloj=lambda: m.ahora)
        m.r.start()

    def pasan(minutos):
        """Avanza el reloj y dispara lo que haya puesto; nunca debe haber más de un reloj."""
        m.ahora += timedelta(minutes=minutos)
        assert len(m.relojes) <= 1
        for clave, (_ms, f) in list(m.relojes.items()):
            del m.relojes[clave]
            f()

    def contestar(accion):
        numero, m.visible = m.visible, None
        m.bus.emit(NOTIFICATION_ACTION_INVOKED, (numero, accion))
    m.crear, m.pasan, m.contestar, m.guardado = crear, pasan, contestar, lambda: json.loads((tmp_path / "r.json").read_text())["recordatorios"]
    m.ultimo = lambda: m.avisos[max(m.avisos)]
    monkeypatch.setattr(decir.random, "choice", lambda frases: frases[0])
    crear()
    return m


def test_lo_guarda_lo_dice_a_su_hora_y_hecho_lo_quita(mascota):
    assert not mascota.relojes  # sin recordatorios no hay ningún reloj
    assert mascota.r.pedir("recuérdame en 20 sacar la ropa") == (True, None)
    assert mascota.ultimo().body == "Listo, a las 15:20 te recuerdo sacar la ropa."
    mascota.pasan(5)
    assert len(mascota.avisos) == 1
    mascota.r.close(); mascota.crear()  # Jugoo se reinicia
    mascota.pasan(15)
    assert mascota.ultimo().body == "¡Hora de sacar la ropa!" and mascota.ultimo().urgency == 2 and mascota.guardado()
    mascota.contestar(HECHO)
    assert mascota.guardado() == [] and not mascota.relojes


def test_15_min_mas_y_deshacer(mascota):
    mascota.r.pedir("recuérdame en 20 sacar la ropa")
    mascota.pasan(20)
    mascota.contestar(MAS_TARDE)
    mascota.pasan(14)
    assert len(mascota.avisos) == 2
    mascota.pasan(1)
    assert len(mascota.avisos) == 3 and mascota.ultimo().body == "Aquí voy otra vez: te toca sacar la ropa."
    mascota.contestar(HECHO)
    mascota.r.pedir("recuérdame en 20 otra cosa")
    mascota.contestar(DESHACER)
    assert mascota.guardado() == []


def test_sin_contestar_vuelve_a_salir_y_respeta_no_molestar(mascota):
    mascota.r.pedir("recuérdame en 20 sacar la ropa")
    mascota.centro.paused = True
    mascota.pasan(20)
    assert len(mascota.avisos) == 1
    mascota.centro.paused = False
    mascota.pasan(10)
    assert mascota.ultimo().meta == "Era a las 15:20"
    mascota.pasan(1)
    assert len(mascota.avisos) == 2  # sigue en pantalla: no se repite
    mascota.r.pedir("recuérdame en 40 otra cosa")
    mascota.visible = None  # el globo se quita solo
    mascota.pasan(3)
    assert len(mascota.avisos) == 3  # no se le echa encima
    mascota.pasan(1)
    assert mascota.ultimo().body == "Aquí voy otra vez: te toca sacar la ropa." and mascota.avisos[2].dismissed
    mascota.visible = None
    mascota.pasan(9)
    assert len(mascota.avisos) == 4  # cada vez con más espacio
    mascota.pasan(1)
    assert len(mascota.avisos) == 5
    mascota.centro.dismiss(max(mascota.avisos))  # borrado en el historial: ya lo vio
    mascota.pasan(1)
    assert [r["que"] for r in mascota.guardado()] == ["otra cosa"]


def test_uno_sin_contestar_no_calla_a_los_demas(mascota):
    mascota.r.pedir("recuérdame en 20 sacar la ropa")
    mascota.r.pedir("recuérdame en 21 llamar a Ana")
    mascota.pasan(20)
    ropa, mascota.visible = mascota.visible, None
    mascota.pasan(1)
    assert mascota.ultimo().body == "¡Hora de llamar a Ana!"
    mascota.bus.emit(NOTIFICATION_ACTION_INVOKED, (ropa, HECHO))  # se contesta el de antes
    assert [r["que"] for r in mascota.guardado()] == ["llamar a Ana"]
    ana = mascota.visible
    assert mascota.r.pedir("borra el recordatorio de Ana") == (True, None)
    assert mascota.avisos[ana].dismissed and not mascota.relojes  # y ya no espera respuesta


def test_con_la_pantalla_bloqueada_espera(mascota):
    mascota.r._bloqueada = lambda: True
    mascota.r.pedir("recuérdame en 20 sacar la ropa")
    mascota.pasan(20); mascota.pasan(30)
    assert len(mascota.avisos) == 1
    mascota.r._bloqueada = lambda: False
    mascota.pasan(1)
    assert len(mascota.avisos) == 2


def test_lo_que_falta_se_contesta_aparte_o_en_la_misma_frase(mascota):
    assert "Cuándo" in mascota.r.pedir("recuérdame pagar la luz")[1]
    assert mascota.r.pedir("10 minutos") == (True, None)
    mascota.r.pedir("recuérdame estudiar mañana")
    assert mascota.r.pedir("a las 9") == (True, None)
    assert [r["que"] for r in mascota.guardado()] == ["pagar la luz", "estudiar"]
    mascota.r.pedir("recuérdame pagar el agua")
    mascota.ahora += timedelta(minutes=6)
    assert mascota.r.pedir("10 minutos") == (False, None)  # ya no viene a cuento
    assert "¿Te lo recuerdo a las 15:26?" in mascota.r.pedir("en 20 llega el domicilio")[1]
    assert mascota.r.pedir("sí") == (True, None)
    assert "llega el domicilio" in [r["que"] for r in mascota.guardado()]


def test_los_lista_y_los_borra_por_su_nombre(mascota):
    mascota.r.pedir("mis recordatorios")
    assert mascota.ultimo().body == "No tienes recordatorios."
    mascota.r.pedir("recuérdame en 20 sacar la ropa")
    mascota.r.pedir("recuérdame mañana a las 9 llamar a mamá")
    mascota.r.pedir("¿Qué recordatorios tengo?")
    assert mascota.ultimo().body == "• a las 15:20: sacar la ropa\n• mañana a las 9:00: llamar a mamá"
    assert "¿Cuál?" in mascota.r.pedir("borra el recordatorio")[1] and len(mascota.guardado()) == 2
    assert mascota.r.pedir("borra el recordatorio de la ropa") == (True, None)
    assert [r["que"] for r in mascota.guardado()] == ["llamar a mamá"]


def test_un_archivo_roto_se_aparta_y_el_disco_lleno_se_dice(mascota, tmp_path, monkeypatch):
    mascota.r.close()
    (tmp_path / "r.json").write_text("{roto")
    mascota.crear()
    assert (tmp_path / "r.roto").read_text() == "{roto"
    monkeypatch.setattr(servicio, "escribir", Mock(side_effect=OSError("lleno")))
    assert "No pude guardarlo" in mascota.r.pedir("recuérdame en 20 sacar la ropa")[1]


def test_la_ventana_le_pregunta_primero_a_el(mascota, monkeypatch, tmp_path):
    hilo = Mock()
    monkeypatch.setattr("shell.controllers.ai_prompt.threading.Thread", hilo)
    monkeypatch.setattr("shell.config.TASK_WATCHER_AI_ENABLED", False)
    control = AiPromptController(Mock(), Mock(), close_other_overlays=Mock(), reminders=mascota.r)
    assert control.ask("recuérdame en 20 sacar la ropa") is None
    assert "Cuándo" in control.ask("recuérdame pagar la luz")
    assert "todavía no lo sé" in control.ask("abre steam")
    assert (tmp_path / "f.txt").read_text() == "abre steam\n" and not hilo.called
    monkeypatch.setattr("shell.config.TASK_WATCHER_AI_ENABLED", True)
    assert control.ask("cuéntame algo") is None and hilo.called


def test_dia_y_hora():
    assert dia_y_hora(AHORA.replace(hour=13, minute=5), AHORA) == "a las 13:05"
    assert dia_y_hora(datetime(2027, 1, 1, 1, 0), AHORA) == "el viernes 1 a la 1:00"
    assert dia_y_hora(datetime(2027, 1, 15, 9, 0), AHORA) == "el viernes 15/1 a las 9:00"


@pytest.mark.parametrize("frase, regla, primera, que", [
    ("recuérdame todos los días a las 8 de la noche tomarme la pastilla", "dias:0123456", "30 20:00", "tomarme la pastilla"),
    ("todos los días a las 8 tengo que leer, me recuerdas", "dias:0123456", "31 08:00", "leer"),
    ("todas las noches a las 9 recuérdame sacar la basura", "dias:0123456", "30 21:00", "sacar la basura"),
    ("de lunes a viernes a las 7 am recuérdame sacar al perro", "dias:01234", "31 07:00", "sacar al perro"),
    ("recuérdame los lunes, miércoles y viernes a las 6 pm entrenar", "dias:024", "30 18:00", "entrenar"),
    ("recuérdame los sábados a las 10 am lavar la moto", "dias:5", "02 10:00", "lavar la moto"),
    ("cada semana recuérdame el domingo a las 5 pm llamar a mamá", "dias:6", "03 17:00", "llamar a mamá"),
    ("recuérdame los lunes a las 12 de la noche cerrar todo", "dias:1", "05 00:00", "cerrar todo"),  # ya es martes
    ("recuérdame el 15 de cada mes a las 9 pagar el arriendo", "mes:15", "15 09:00", "pagar el arriendo"),
    ("todos los meses el 5 a las 10 am recuérdame pagar", "mes:5", "05 10:00", "pagar"),
    ("recuérdame cada 2 horas tomar agua", "cada:7200", "30 17:00", "tomar agua"),
    ("cada media hora recuérdame pararme", "cada:1800", "30 15:30", "pararme"),
    ("recuérdame cada 8 horas desde las 6 am el antibiótico", "cada:28800", "31 06:00", "el antibiótico"),
    ("recuérdame cada 15 días a las 8 am cortarme el pelo", "cada:1296000", "31 08:00", "cortarme el pelo"),
])
def test_entiende_lo_que_se_repite(frase, regla, primera, que):
    pedido = entender(frase, AHORA)
    assert (pedido.clase, pedido.repite, pedido.cuando.strftime("%d %H:%M"), pedido.que) == (RECORDAR, regla, primera, que)


@pytest.mark.parametrize("regla, cuando, ahora, toca, dicho", [
    ("dias:0123456", "2026-12-30 08:00", "2026-12-30 08:00", "2026-12-31 08:00", "todos los días"),
    ("dias:0123456", "2026-12-30 08:00", "2027-01-05 07:00", "2027-01-05 08:00", "todos los días"),  # días apagado
    ("dias:2", "2026-12-30 08:00", "2026-12-30 08:01", "2027-01-06 08:00", "los miércoles"),
    ("dias:056", "2026-12-28 08:00", "2026-12-28 09:00", "2027-01-02 08:00", "los lunes, sábados y domingos"),
    ("mes:31", "2027-01-31 09:00", "2027-01-31 09:00", "2027-02-28 09:00", "el 31 de cada mes"),
    ("mes:31", "2027-02-28 09:00", "2027-02-28 09:00", "2027-03-31 09:00", "el 31 de cada mes"),
    ("cada:7200", "2026-12-30 15:00", "2026-12-30 20:30", "2026-12-30 21:00", "cada 2 horas"),
    ("cada:172800", "2026-12-30 15:00", "2026-12-30 15:00", "2027-01-01 15:00", "cada 2 días"),
])
def test_la_proxima_vez(regla, cuando, ahora, toca, dicho):
    assert siguiente(datetime.fromisoformat(cuando), regla, datetime.fromisoformat(ahora)) == datetime.fromisoformat(toca)
    assert en_palabras(regla) == dicho


def test_el_repetido_sigue_y_aplazarlo_no_le_cambia_la_hora(mascota):
    mascota.r.pedir("recuérdame todos los días leer")
    assert mascota.r.pedir("a las 4 de la tarde") == (True, None)
    assert mascota.ultimo().body == "Listo, todos los días a las 16:00 te recuerdo leer. La primera, hoy a las 16:00."
    mascota.r.close(); mascota.crear()
    mascota.pasan(60)
    assert mascota.ultimo().body == "¡Hora de leer!" and mascota.ultimo().meta == "Todos los días"
    mascota.contestar(MAS_TARDE)
    assert [(r["cuando"], r["repite"]) for r in mascota.guardado()] == [
        ("2026-12-30T16:15:00", ""), ("2026-12-31T16:00:00", "dias:0123456")]
    mascota.pasan(15)
    assert mascota.ultimo().body == "Aquí voy otra vez: te toca leer."
    mascota.contestar(HECHO)
    assert [r["cuando"] for r in mascota.guardado()] == ["2026-12-31T16:00:00"]
    mascota.pasan(24 * 60 * 3)  # tres días apagado: lo dice una vez, no tres
    assert mascota.ultimo().meta == "Era el jueves 31/12 a las 16:00 · Todos los días"
    mascota.contestar(MAS_TARDE)
    mascota.r.pedir("mis recordatorios")
    assert "todos los días (próxima, " in mascota.ultimo().body
    assert mascota.r.pedir("borra el recordatorio de leer") == (True, None) and mascota.guardado() == []


@pytest.mark.parametrize("dicho, a_mi", [
    ("llamar a mi mamá", "llamar a tu mamá"), ("tomarme la pastilla", "tomarte la pastilla"),
    ("algo para mi", "algo para ti"), ("dármelo", "dártelo"), ("que confirme si me duerme", "que confirme si te duerme"),
    ("hablar con Mi Banco", "hablar con Mi Banco"), ("ver si puedo ir", "ver si puedes ir"),
])
def test_le_da_la_vuelta(dicho, a_mi):
    assert decir.a_ti(dicho) == a_mi


@pytest.mark.parametrize("frase, dicho", [
    ("me hablas en 3 minutos para ver si esto funciona", "¡Aquí estoy! Querías ver si esto funciona."),
    ("háblame en 5", "¡Aquí estoy! Me pediste que te hablara."),
    ("despiértame a las 6 am para ir al gimnasio", "¡Arriba! Son las 6:00. Te toca ir al gimnasio."),
    ("recuérdame en 20 llamar a mi mamá", "¡Hora de llamar a tu mamá!"),
    ("en 20 tengo reunión con mi jefe", "Oye, tienes reunión con tu jefe."),
    ("recuérdame en 20 la leche", "Que no se te olvide la leche."),
    ("recuérdame en 20 no comer dulces", "Acuérdate de no comer dulces."),
    ("me recuerdas en 20 que ponga a cargar el celular", "Oye, me pediste que te dijera que pongas a cargar el celular."),
    ("avísame en 20 que empieza el partido", "¡Ojo! Empieza el partido."),
    ("ponme una alarma a las 17:45", "¡Alarma! Son las 17:45."),
])
def test_lo_dice_con_sus_palabras(frase, dicho, monkeypatch):
    monkeypatch.setattr(decir.random, "choice", lambda frases: frases[0])
    pedido = entender(frase, AHORA)
    assert decir.recordar(pedido.que, pedido.tipo, pedido.cuando) == dicho


@pytest.mark.parametrize("frase, regla, primera, que, hasta", [
    ("recuerdame de vez en cuando para cobrarle hasta el dia que me pague, de vez en cuando", "vez:86400-172800", "31 15:00", "cobrarle", "me pague"),
    ("recuérdame cobrarle a Juan hasta que me pague de vez en cuando", "vez:86400-172800", "31 15:00", "cobrarle a Juan", "me pague"),
    ("recuérdame cobrarle hasta que me pague", "vez:86400-172800", "31 15:00", "cobrarle", "me pague"),
    ("recuérdame cada tanto a las 6 pm regar las matas", "vez:86400-172800", "30 18:00", "regar las matas", ""),
    ("recuérdame cada uno o dos días llamar a mi mamá", "vez:86400-172800", "31 15:00", "llamar a mi mamá", ""),
    ("recuérdame cada 2 o 3 horas tomar agua", "vez:7200-10800", "30 17:00", "tomar agua", ""),
    ("recuérdame a cada rato tomar agua", "vez:7200-10800", "30 17:00", "tomar agua", ""),
    ("recuérdame todos los días a las 9 am buscar trabajo hasta que consiga", "dias:0123456", "31 09:00", "buscar trabajo", "consiga"),
    ("recuérdame en 20 esperar hasta que llegue Ana", "", "30 15:20", "esperar hasta que llegue Ana", ""),  # no se repite: es parte del qué
])
def test_de_vez_en_cuando_y_hasta_que_pase_algo(frase, regla, primera, que, hasta):
    pedido = entender(frase, AHORA)
    assert (pedido.clase, pedido.repite, pedido.cuando.strftime("%d %H:%M"), pedido.que, pedido.hasta) == (RECORDAR, regla, primera, que, hasta)


@pytest.mark.parametrize("frase", ["de vez en cuando me da sueño", "de vez en cuando tengo que descansar", "espera hasta que me pague"])
def test_de_vez_en_cuando_sin_pedir_nada_es_charla(frase):
    assert entender(frase, AHORA).clase == NADA


def test_la_proxima_de_vez_en_cuando():
    vistas = {siguiente(AHORA, "vez:86400-172800", AHORA + timedelta(days=4, minutes=3)) for _ in range(99)}
    assert vistas == {AHORA + timedelta(days=5), AHORA + timedelta(days=6)}  # a la misma hora
    assert [en_palabras(r) for r in ("vez:86400-172800", "vez:7200-10800", "vez:432000-604800")] == ["cada 1 o 2 días", "cada 2 o 3 horas", "cada 5 o 7 días"]


def test_insiste_hasta_que_le_paguen(mascota):
    mascota.r.pedir("recuérdame de vez en cuando cobrarle a Juan hasta que me pague")
    assert mascota.ultimo().body == "Listo, cada 1 o 2 días te recuerdo cobrarle a Juan, hasta que te pague. La primera, mañana a las 15:00."
    mascota.r.close(); mascota.crear()
    mascota.pasan(24 * 60)
    assert mascota.ultimo().meta == "Cada 1 o 2 días, hasta que te pague" and len(mascota.ultimo().actions) == 3
    mascota.contestar(MAS_TARDE)
    assert len(mascota.guardado()) == 2
    assert mascota.r.pedir("ya no me paga") == (False, None) and mascota.r.pedir("ya pagué la luz") == (False, None)
    assert mascota.r.pedir("Juan ya me pagó") == (True, None) and mascota.guardado() == [] and not mascota.relojes
    mascota.contestar(DESHACER)
    assert [(r["repite"], r["hasta"]) for r in mascota.guardado()] == [("vez:86400-172800", "me pague")]
    mascota.r.pedir("recuérdame de vez en cuando cobrarle a Ana hasta que me pague")
    assert "¿Cuál" in mascota.r.pedir("ya me pagó")[1] and len(mascota.guardado()) == 2
    assert mascota.r.pedir("ya me pagó Ana") == (True, None)
    mascota.pasan(24 * 60 * 3)
    mascota.contestar(TERMINAR)
    assert mascota.guardado() == []
