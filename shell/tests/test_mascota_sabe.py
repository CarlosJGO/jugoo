"""Lo que la mascota sabe del equipo, de otros días y de quien la tiene: libreta, lecciones, historia, preguntas y sorpresas."""
import json
import random
from datetime import date, datetime, timedelta
from types import SimpleNamespace as N
from unittest.mock import Mock

import pytest

from shell.controllers.ai_prompt import ejemplo
from shell.models import NOTIFICATION_KIND_NORMAL, NetworkSnapshot
from shell.servicios.busqueda.archivos import Archivos
from shell.servicios.charla import servicio as charla_modulo
from shell.servicios.charla.diario import Diario, dia_de
from shell.servicios.charla.gramatica import _CAMPO, _GRUPO
from shell.servicios.charla.historia import costumbre
from shell.servicios.charla.servicio import Charla
from shell.servicios.charla.sorpresas import LOGROS, PALABRAS, dia_raro, logro_nuevo, redondo
from shell.servicios.hilo.lecciones import Lecciones
from shell.servicios.libreta import frases as frases_libreta, servicio as libreta_modulo
from shell.servicios.libreta.entender import cosas, de_habito, de_lista, gasto, lo_hizo
from shell.servicios.libreta.servicio import Libreta, racha
from shell.servicios.memoria.conocerte import PREGUNTAS, Conocerte
from shell.servicios.sistema import mascota as equipo_modulo
from shell.servicios.sistema.battery import BatteryStatus
from shell.servicios.sistema.mascota import EstadoMascota
from shell.servicios.sistema.system import CpuStats, GpuStats, MemoryStats, SystemStats
from shell.tests.test_mascota_lista import AHORA, m as lista  # noqa: F401  (fixture; AHORA es un miércoles)

HOY = AHORA.date()


@pytest.fixture
def m(lista, tmp_path, monkeypatch):  # noqa: F811
    random.seed(5)
    m, caja = lista, lista.caja
    centro = caja._notifications
    centro.snapshots = ()
    m.centro = centro
    for modulo in (charla_modulo, equipo_modulo):
        monkeypatch.setattr(modulo.GLib, "timeout_add", lambda _ms, f: m.relojes.update(medir=f) or 1)
        monkeypatch.setattr(modulo.GLib, "timeout_add_seconds", lambda _s, _f: 1)
        monkeypatch.setattr(modulo.GLib, "source_remove", lambda _n: None)
    def reloj(): return m.ahora
    m.libreta = Libreta(m.bus, centro, path=tmp_path / "libreta.json", reloj=reloj)
    m.lecciones = Lecciones(m.bus, centro, path=tmp_path / "lecciones.json")
    m.conocerte = Conocerte(m.bus, m.m, decir=lambda tema: m.c.responder(tema), reloj=reloj)
    gib = 1024**3
    m.stats = SystemStats(CpuStats(20, 50), MemoryStats(8 * gib, 6 * gib), GpuStats())
    m.bateria = BatteryStatus(40, "Discharging", False, 90)
    m.red, m.gastos, m.capturas = NetworkSnapshot.empty(), {}, []
    monkeypatch.setattr(equipo_modulo, "gastos", lambda _a: m.gastos)
    m.c = Charla(m.bus, centro, nivel=lambda: "normal", hablando=lambda: False, bloqueada=lambda: False, escritorio=lambda: None,
                 clima=N(ajustes=lambda: {"mostrar": False}, estado=lambda: {}), saludar=Mock(), equipo=lambda: m.stats, red=lambda: m.red,
                 nombres=lambda: ("Kira",), bateria=lambda: m.bateria, path=tmp_path / "charla.json", reloj=reloj,
                 saberes=lambda ahora: {**m.libreta.temas(ahora), **m.conocerte.temas(ahora)})
    m.estado = EstadoMascota(centro, leer=lambda: m.stats, apps=m.c.apps, red=lambda: m.red, capturar=m.capturas.append, bateria=lambda: m.bateria, home=tmp_path)
    hilo, *demas = caja._skills
    caja._skills = (m.lecciones, hilo, m.conocerte, m.estado, m.libreta, m.c.historia, *demas, m.c)
    caja._lessons = m.lecciones
    for servicio in (m.libreta, m.lecciones, m.conocerte):
        servicio.start()
    m.archivo = tmp_path / "libreta.json"
    return m


def uso(diario, cuando, app, horas=1.0, teclas=0):
    for _ in range(round(horas * 60)):
        diario.sumar(cuando, 60, app, "", 0)
    diario.sumar(cuando, 0, app, "", teclas)


# ── la libreta ──
def test_ninguna_frase_de_la_libreta_pide_lo_que_no_sabe():
    def campos(grupo):
        return {c for o in frases_libreta.GRUPOS[grupo] for c in _CAMPO.findall(o)} | {c for o in frases_libreta.GRUPOS[grupo] for g, _q in _GRUPO.findall(o) for c in campos(g)}
    for tema, suyos in frases_libreta.CAMPOS.items():
        assert campos(tema) <= suyos, tema


def test_la_lista_del_mercado(m):
    assert "leche" in m.di("agrega leche, 2 panes y huevos a la lista") and "Van 3" in m.avisos[-1].body or m.libreta._datos["listas"]["mercado"] == ["leche", "2 panes", "huevos"]
    m.di("se acabó el café")
    assert m.libreta._datos["listas"]["mercado"][-1] == "café"
    assert "ya" in m.di("agrega la leche a la lista").lower() and len(m.libreta._datos["listas"]["mercado"]) == 4
    assert "• huevos" in m.di("¿qué hay que comprar?")
    m.di("ya compré los huevos y la leche")
    assert m.libreta._datos["listas"]["mercado"] == ["2 panes", "café"]
    m.di("deshazlo")
    assert len(m.libreta._datos["listas"]["mercado"]) == 4
    m.di("agrega martillo a la lista de la ferretería"); m.di("agrega clavos a la lista de la ferreteria")
    assert m.libreta._datos["listas"]["ferretería"] == ["martillo", "clavos"]
    m.di("ya compré todo")
    assert "mercado" not in m.libreta._datos["listas"] and "ferretería" in m.di("mis listas").lower()
    assert json.loads(m.archivo.read_text())["listas"] == {"ferretería": ["martillo", "clavos"]} and m.archivo.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("frase", ["tengo que comprar pan mañana", "se acabó el tiempo", "lista de tareas", "no hay nadie", "ya no queda nada"])
def test_no_todo_es_una_lista(frase):
    assert de_lista(frase) is None


def test_comprar_algo_que_no_estaba_no_es_tacharlo(m):
    assert m.libreta.pedir("compré un celular nuevo") == (False, None) and m.libreta.pedir("ya tengo sueño") == (False, None)
    assert cosas("el pan, la leche y unos huevos") == ("pan", "leche", "huevos")


@pytest.mark.parametrize("frase, cuanto, que, hace", [
    ("gasté 20 mil en almuerzo", 20_000, "almuerzo", 0), ("gasté 20.000 en el almuerzo ayer", 20_000, "almuerzo", 1), ("pagué $45.000 por el gas", 45_000, "gas", 0),
    ("compré pan por 5000", 5_000, "pan", 0), ("el taxi me costó 15 mil", 15_000, "taxi", 0), ("me gasté veinte mil en cerveza", 20_000, "cerveza", 0),
    ("gasté un millón y medio en el arriendo", 1_500_000, "arriendo", 0), ("el lunes gasté 10 mil en copias", 10_000, "copias", 2), ("gasto: 20000 almuerzo", 20_000, "almuerzo", 0),
    ("gasté 12,5 k en uber", 12_500, "uber", 0), ("le di 50 mil a mi mamá", 50_000, "mamá", 0),
])
def test_gastos_dichos_de_muchas_formas(frase, cuanto, que, hace):
    assert gasto(frase, HOY) == (cuanto, que, HOY - timedelta(days=hace))


@pytest.mark.parametrize("frase", ["gasté 3 horas en esto", "gasté mucho", "di 2 vueltas al parque", "¿gasté 20 mil en almuerzo?", "el vuelo me costó 2 horas", "compré un libro"])
def test_lo_que_no_es_un_gasto(frase):
    assert gasto(frase, HOY) is None


def test_cuanto_se_ha_gastado(m):
    m.di("gasté 20 mil en almuerzo"); m.di("gasté 5 mil en café ayer"); m.di("gasté 8 mil en almuerzo")
    semana = m.di("cuánto he gastado esta semana")
    assert "$33.000" in semana and "• Almuerzo: $28.000" in semana
    assert "$28.000" in m.di("cuánto gasté en almuerzos este mes") and "$5.000" in m.di("cuánto gasté ayer")
    assert "$8.000" in m.di("borra el último gasto") and "$25.000" in m.di("mis gastos")
    m.ahora += timedelta(days=31)
    assert "$25.000" in m.di("gastos del mes pasado") and "$" not in m.di("cuánto gasté hoy").replace("20 mil", "")


def test_costumbres_que_se_cogen_y_que_se_dejan(m):
    m.di("lleva la cuenta de leer")
    for _ in range(3):
        m.ahora += timedelta(days=1)
        m.di("hoy leí un rato")
    assert "3 días seguidos" in m.avisos[-1].body and "3 días seguidos" in m.di("cómo voy con leer")
    m.di("ya leí")
    assert len(m.libreta._datos["habitos"]["leer"]) == 3
    m.di("dejé de fumar hace 3 días")
    assert "3 días" in m.di("cuántos días llevo sin fumar")
    assert "3 días" in m.di("volví a fumar") and "hoy" in m.di("cuántos días llevo sin fumar").lower()
    assert "sin fumar" in m.di("mis hábitos").lower()
    assert racha(["2026-12-28", "2026-12-29"], HOY) == 2 and racha(["2026-12-27"], HOY) == 0


@pytest.mark.parametrize("frase", ["dejé de comer", "dejé de tomar la medicina", "llevo 3 días sin dormir", "llevo dos días sin comida", "dejé de trabajar"])
def test_lo_que_no_se_celebra(frase):
    assert de_habito(frase, HOY) is None


@pytest.mark.parametrize("frase, habito, si", [
    ("hoy hice ejercicio", "ejercicio", True), ("fui al gimnasio", "ir al gimnasio", True), ("toqué guitarra", "tocar guitarra", True), ("medité", "meditar", True),
    ("no hice ejercicio", "ejercicio", False), ("quiero leer", "leer", False), ("le di comida al perro", "leer", False), ("¿hice ejercicio?", "ejercicio", False),
])
def test_cuando_se_cumple(frase, habito, si):
    assert lo_hizo(frase, habito) is si


def test_la_libreta_rota_no_se_pisa_y_sin_disco_lo_dice(m, monkeypatch):
    m.archivo.write_text("{roto")
    otra = Libreta(m.bus, m.centro, path=m.archivo)
    otra.start()
    assert otra._datos["listas"] == {} and m.archivo.with_suffix(".roto").read_text() == "{roto"
    monkeypatch.setattr(libreta_modulo, "escribir", Mock(side_effect=OSError("lleno")))
    assert "no cuentes con ello" in m.di("gasté 20 mil en almuerzo") and m.libreta._datos["gastos"] == []


# ── lecciones ──
def test_aprende_frases(m):
    m.di("cuando te diga modo mercado, agrega leche a la lista y agrega pan a la lista")
    assert m.libreta._datos["listas"] == {}  # solo lo aprendió
    m.di("Modo mercado!")
    assert m.libreta._datos["listas"]["mercado"] == ["leche"] and m.caja._pending == ["agrega pan a la lista"]
    m.caja._pending = []
    m.di("si te digo «marco» responde polo")
    assert m.di("marco") == "polo" and "te digo «polo»" in m.di("qué te he enseñado")
    m.lecciones.start()
    assert m.di("marco") == "polo"
    m.di("olvida marco")
    assert m.di("marco") != "polo"
    assert "Dímelo así" in m.di("cuando te diga hola")
    assert m.lecciones.pedir("si te digo la verdad estoy cansado") == (False, None)


def test_una_leccion_no_se_llama_a_si_misma(m):
    m.di("cuando te diga uno, dos"); m.di("cuando te diga dos, uno")
    assert m.lecciones.traducir("uno") == "dos"
    m.di("uno")  # y no se queda dando vueltas


# ── el equipo ──
def test_bateria_memoria_disco_y_red(m):
    for frase in ("cuánta batería tengo", "cuanta carga tengo", "batería", "cuánta batería queda"):
        assert "40 %" in m.di(frase) and "1 hora y 30 minutos" in m.avisos[-1].body
    m.bateria = None
    assert "enchufe" in m.di("batería")
    assert "25 %" in m.di("cuánta ram uso") and "libres de" in m.di("cuánto espacio tengo")
    assert "no hay ninguna red" in m.di("¿hay internet?") and "ninguna red" in m.di("cuál es mi ip")


def test_el_pc_con_un_veredicto_y_quien_tiene_la_culpa(m):
    m.gastos = {"Zen": (10.0, 3 * 1024**3)}
    m.di("cómo está el pc")
    m.relojes["medir"]()
    assert m.avisos[-1].body.startswith("Ojo: no hay internet") and "Procesador: 20 %" in m.avisos[-1].body
    m.di("qué está gastando tanta memoria")
    m.relojes["medir"]()
    assert "Zen (3,0 GB)" in m.avisos[-1].body and "procesador" not in m.avisos[-1].body


def test_capturas(m):
    for frase, zona in (("hazme una captura", False), ("toma una captura de una zona", True)):
        m.di(frase)
        m.relojes["medir"]()
        assert m.capturas[-1] is zona


# ── historia y costumbres ──
def test_otros_dias(m):
    d = m.c._diario
    uso(d, AHORA - timedelta(days=2), "Zen", 2, 500); uso(d, AHORA - timedelta(days=1), "kitty", 1); uso(d, AHORA, "kitty", 0.5)
    lunes = m.di("¿recuerdas lo que hice el lunes?")
    assert "2 horas" in lunes and "Zen" in lunes and "500" in lunes
    assert "kitty" in m.di("qué hice ayer") and "3 días" in m.di("cómo me fue esta semana")
    assert "el lunes, con 2 horas" in m.di("qué día usé más el pc") and "15:00" in m.di("a qué hora rindo más")
    assert "2 días" in m.di("cuánto llevamos juntos")
    d.guardar()
    otro = Diario(d._path)
    assert otro.desde == "2026-12-28" and otro.dias["2026-12-28"]["horas"] == {"15": {"Zen": 7200.0}}


def test_un_diario_de_antes_sigue_valiendo(tmp_path):
    viejo = {"dias": {"2026-12-20": {"total": 5, "teclas": 1, "meta": 0, "apps": {}, "musica": {}}}, "usadas": [], "dicho": {}, "callada_hasta": ""}
    (tmp_path / "c.json").write_text(json.dumps(viejo))
    d = Diario(tmp_path / "c.json")
    assert d.desde == "2026-12-20" and d.dias["2026-12-20"]["horas"] == {} and d.logros == {}


def test_nota_las_costumbres(m):
    d = m.c._diario
    for n in range(1, 6):
        uso(d, AHORA - timedelta(days=n), "Zen", 0.5)
    assert costumbre(d, AHORA) == ("Zen", 5) and costumbre(d, AHORA + timedelta(hours=3)) is None
    temas = m.c._posibles(AHORA + timedelta(minutes=30))
    assert temas["costumbre"] == {"app": "Zen"} and "costumbre_si" not in temas


def test_lo_que_llego_mientras_no_estaba(m):
    m.c._fuera = (AHORA - timedelta(hours=1), AHORA)
    aviso = N(app_name="Discord", kind=NOTIFICATION_KIND_NORMAL, dismissed=False, timestamp=(AHORA - timedelta(minutes=5)).timestamp())
    m.centro.snapshots = (aviso, aviso, N(**{**vars(aviso), "timestamp": (AHORA - timedelta(hours=9)).timestamp()}))
    assert "2 de Discord" in m.di("¿qué me perdí?")


# ── conocerte ──
def test_pregunta_recuerda_y_lo_usa(m):
    tema = m.conocerte.temas(AHORA)["conocerte"]
    assert tema["eso"] == PREGUNTAS[0][1]
    m.c._decir("conocerte", tema)
    assert "Carlos" in m.di("me llamo carlos") and m.m.dato("me llamo") == "Carlos"
    m.c._decir("conocerte", m.conocerte.temas(AHORA)["conocerte"])
    m.di("la pizza")
    assert m.m.dato("mi comida favorita") == "pizza" or m.m.dato("mi comida favorita") == "la pizza"
    assert m.conocerte.temas(AHORA.replace(hour=12))["sabe_comida"]["que"] in {"pizza", "la pizza"}


def test_si_no_quiere_contestar_o_habla_de_otra_cosa(m):
    m.c._decir("conocerte", m.conocerte.temas(AHORA)["conocerte"])
    m.di("recuérdame en 20 comer")
    assert len(m.r._items) == 1 and m.m._items == []
    m.c._decir("conocerte", m.conocerte.temas(AHORA)["conocerte"])
    m.di("prefiero no decirlo")
    assert m.m._items == [] and m.conocerte.temas(AHORA)["conocerte"]["eso"] == PREGUNTAS[1][1]
    m.ahora += timedelta(minutes=30)
    m.di("pizza")
    assert m.m._items == []


# ── lo demás ──
def test_sorpresas():
    assert "viernes 13" in dia_raro(datetime(2027, 8, 13)) and "256" in dia_raro(datetime(2027, 9, 13)) and not dia_raro(datetime(2027, 1, 2))
    assert redondo(date(2026, 1, 1), date(2027, 1, 1)) == "1 año" and redondo(HOY - timedelta(days=100), HOY) == "100 días" and not redondo(HOY, HOY)


def test_logros_de_uno_en_uno_y_los_demas_en_secreto(m):
    d = m.c._diario
    uso(d, AHORA - timedelta(days=1), "Zen", 1, 12_000); uso(d, AHORA, "Zen", 1)
    ganados = []
    while logro := logro_nuevo(d, AHORA):
        ganados.append(logro["que"])
    assert ganados == ["Nos conocemos", "Dedos de fuego"] and d.logros["teclas"] == dia_de(AHORA)
    dicho = m.di("mis logros")
    assert f"2 de {len(LOGROS)}" in dicho and dicho.count("???") == len(LOGROS) - 2
    m.di("konami")
    assert "secreto" in d.logros and PALABRAS


def test_abre_la_app_de_siempre(monkeypatch):
    bus = Mock()
    apps = N(snapshot=N(applications=(N(id="zen", name="Zen Browser", categories=()), N(id="kitty", name="kitty", categories=("System", "TerminalEmulator")))))
    monkeypatch.setattr("shell.servicios.busqueda.archivos.Gio", N(AppInfo=N(get_default_for_type=lambda _t, _u: N(get_id=lambda: "zen.desktop"))))
    a = Archivos(bus, Mock(), apps, buscador=Mock())
    assert a.pedir("abre el navegador") == (True, None) and bus.emit.call_args[0][1] == "zen"
    assert a.pedir("abre la terminal") == (True, None) and bus.emit.call_args[0][1] == "kitty"


def test_que_hay_en_una_carpeta(tmp_path, monkeypatch):
    (tmp_path / "Descargas").mkdir()
    (tmp_path / "Descargas" / "a.txt").write_text("x")
    monkeypatch.setattr("shell.servicios.busqueda.archivos.GLib.idle_add", lambda f: f())
    avisos = Mock()
    a = Archivos(Mock(), avisos, N(snapshot=N(applications=())), home=tmp_path, buscador=Mock())
    assert a.pedir("¿qué hay en descargas?") == (True, None) and avisos.post_assistant.call_args[1]["body"] == "En Descargas: a.txt."
    assert a.pedir("qué hay en la vida") == (False, None)


def test_la_ayuda_sale_entera(m):
    assert all(que in m.di("ayuda") for que in ("Recordatorios", "Gastos", "Enseñarme", "El equipo", "Charlar"))


def test_si_no_entiende_da_un_ejemplo_que_viene_al_caso(m):
    assert "20 mil" in ejemplo("pagame la plata") and "lista" in ejemplo("la del mercado") and "recuérdame" in ejemplo("xyz")
