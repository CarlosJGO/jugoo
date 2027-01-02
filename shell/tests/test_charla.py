"""La mascota durante el día: que las frases se armen bien, que hable cuando toca y que sepa lo que dice."""
import json
import random
import re
from datetime import datetime, timedelta
from types import SimpleNamespace as N

import pytest

from shell.eventbus import EventBus
from shell.models import (ActiveWindow, HyprlandSnapshot, NetworkConnectivitySnapshot, NetworkInterfaceSnapshot, NetworkSnapshot,
                          Window, Workspace)
from shell.servicios.charla import equipo as equipo_modulo
from shell.servicios.charla import servicio as modulo
from shell.servicios.charla.diario import Diario, duracion
from shell.servicios.charla.frases import CAMPOS, GRUPOS
from shell.servicios.charla.gramatica import _CAMPO, _GRUPO, _SI, Gramatica
from shell.servicios.charla.servicio import Charla, clase_de
from shell.servicios.sistema.system import CpuStats, GpuStats, MemoryStats, SystemStats

AHORA = datetime(2026, 9, 9, 10, 0)  # miércoles
SIEMPRE = {"hora", "dia", "nombre"}
MOMENTOS = {"manana", "tarde", "noche", "madrugada", "finde", "largo", "pocos", "sube", "lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo",
            "culpable", "llego", "wifi", "cable", "router", "sin_red"}


# ── las frases ──
def test_cada_hueco_existe_y_cada_tema_sabe_lo_que_dice():
    def campos(grupo, camino=()):
        assert grupo not in camino, f"[{grupo}] se llama a sí mismo"
        suyos = set()
        for opcion in GRUPOS[grupo]:
            suyos |= set(_CAMPO.findall(opcion))
            if si := _SI.match(opcion):
                assert {c.lstrip("!") for c in si[1].split(",")} <= MOMENTOS, opcion
            for otro, _quiza in _GRUPO.findall(opcion):
                assert otro in GRUPOS, f"[{otro}] en «{opcion}»"
                suyos |= campos(otro, (*camino, grupo))
        return suyos
    for tema, suyos in CAMPOS.items():
        assert campos(tema) <= suyos | SIEMPRE, tema
    assert set(modulo._TEMAS) | set(modulo._CLASES) | set(equipo_modulo.TEMAS_EQUIPO) <= set(CAMPOS)


def test_ninguna_frase_sale_rota(monkeypatch):
    random.seed(4)
    gramatica = Gramatica(GRUPOS)
    datos = {c: f"X{c}" for campos in CAMPOS.values() for c in campos} | {"hora": "10:00", "dia": "lunes", "nombre": "Kira"}
    for tema in CAMPOS:
        for momento in ("manana", "tarde", "noche", "madrugada"):
            usadas, todo = [], {**datos, momento: True, "lunes": True, "largo": True, "culpable": True, "llego": True, "wifi": True, "cable": True, "router": True, "sin_red": True}
            if not any(gramatica.sirve(opcion, todo) for opcion in GRUPOS[tema]):
                assert tema == "momento"  # de madrugada tiene su propio tema
                continue
            for _ in range(max(60, 2 * len(GRUPOS[tema]))):
                texto = gramatica.armar(tema, todo, usadas)
                assert texto and not re.search(r"[\[\]{}<>]|  | [.,;:]|\.\.(?!\.)", texto), (tema, texto)
                assert texto[0].isupper() or not texto[0].isalpha(), texto
            assert "seguidos" not in texto or "días" in texto, texto


def test_la_gramatica_no_pide_lo_que_no_sabe_ni_se_confunde_con_los_datos():
    gramatica = Gramatica({"a": ("<noche> de noche", "{que} y ya", "sin datos"), "b": ("[a] [c?]",), "c": ("<finde> x",)})
    assert {gramatica.armar("a", {}, []) for _ in range(40)} == {"Sin datos"}
    assert {gramatica.armar("a", {"que": "uno [a] {b}"}, ["sin datos"])} == {"uno [a] {b} y ya"}
    assert gramatica.armar("b", {}, []) == "Sin datos"


def test_no_repite_hasta_gastarlas():
    usadas, gramatica = [], Gramatica({"a": tuple("abcdef")})
    assert len({gramatica.armar("a", {}, usadas) for _ in range(6)}) == 6


def red(nivel, tipo="wifi", conectada=True, encendido=True):
    interfaz = NetworkInterfaceSnapshot("x0", tipo, "connected" if conectada else "disconnected", "MiCasa" if conectada else "", "", conectada, None, "")
    return NetworkSnapshot(interfaz if tipo == "ethernet" else None, interfaz if tipo == "wifi" else None, interfaz,
                           NetworkConnectivitySnapshot(nivel), wireless_enabled=encendido)


# ── cuándo habla ──
@pytest.fixture
def m(tmp_path, monkeypatch):
    random.seed(1)
    m = N(ahora=AHORA, bus=EventBus(), dichos=[], nivel="normal", hablando=False, bloqueada=False, saludos=0, bateria=None,
          windows=(), memoria=50, serie=[], path=tmp_path / "charla.json", mostrados=[])
    monkeypatch.setattr(modulo.GLib, "timeout_add_seconds", lambda _s, f: 9)
    monkeypatch.setattr(modulo.GLib, "source_remove", lambda _n: None)
    monkeypatch.setattr(modulo.time, "time", lambda: m.ahora.timestamp())

    def decir(**d):
        m.dichos.append(d)
        return N(id=len(m.dichos))
    m.avisos = N(paused=False, post_assistant=decir, snapshots=())
    gib = 1024**3
    m.cpu, m.cpu_c, m.gpu_c, m.vram, m.vram_total = 10, 50, None, 0, 8
    m.equipo = lambda: SystemStats(CpuStats(m.cpu, m.cpu_c), MemoryStats(100 * gib, (100 - m.memoria) * gib),
                                   GpuStats(temperature_c=m.gpu_c, vram_used_bytes=int(m.vram * gib), vram_total_bytes=m.vram_total * gib))
    m.gastos = {}
    monkeypatch.setattr(equipo_modulo, "gastos", lambda _apps: m.gastos)
    m.red = red("full")

    def escritorio():
        return HyprlandSnapshot((Workspace(1, "1", True, tuple(m.windows), (), None),), m.ventana)

    def nueva():
        return Charla(m.bus, m.avisos, nivel=lambda: m.nivel, hablando=lambda: m.hablando, bloqueada=lambda: m.bloqueada,
                      escritorio=escritorio, clima=N(ajustes=lambda: {"mostrar": True}, estado=lambda: {"obtenido": m.ahora.timestamp(), "serie": m.serie}),
                      saludar=lambda: setattr(m, "saludos", m.saludos + 1), equipo=m.equipo, red=lambda: m.red, nombres=lambda: ("Kira",), bateria=lambda: m.bateria,
                      path=m.path, reloj=lambda: m.ahora)
    m.nueva = nueva
    m.ventana = ActiveWindow("0x1", "kitty", "kitty", "", "")
    m.c = nueva()
    decir_de_verdad = m.c._decir
    m.temas = []
    monkeypatch.setattr(m.c, "_decir", lambda tema, datos, **mas: (m.temas.append((tema, dict(datos))), decir_de_verdad(tema, datos, **mas))[1])
    m.c.start()
    m.bus.emit("active_window_changed", m.ventana)

    def pasar(minutos, teclas=20):
        antes = len(m.temas)
        for _ in range(minutos):
            m.ahora += timedelta(minutes=1)
            for _ in range(teclas):
                m.bus.emit("keyboard_activity", {"kind": "press", "code": 30})
            assert m.c.revisar()
        return [tema for tema, _d in m.temas[antes:]]
    m.pasar = pasar
    return m


@pytest.mark.parametrize("nivel, cuantas", [("poco", (5, 7)), ("normal", (10, 14)), ("mucho", (24, 33))])
def test_habla_segun_el_nivel_y_sin_cansar(m, nivel, cuantas):
    m.nivel = nivel
    dichos = m.pasar(8 * 60)
    assert cuantas[0] <= len(dichos) <= cuantas[1]
    assert len(set(dichos)) >= 5
    assert all(d["urgency"] == 0 for d in m.dichos)
    assert len({d["body"] for d in m.dichos}) == len(m.dichos)


@pytest.mark.parametrize("estorbo", ["hablando", "bloqueada", "paused", "fullscreen"])
def test_no_interrumpe(m, estorbo):
    if estorbo == "paused":
        m.avisos.paused = True
    elif estorbo == "fullscreen":
        m.bus.emit("active_window_changed", ActiveWindow("0x1", "mpv", "mpv", "", "", fullscreen=2))
    else:
        setattr(m, estorbo, True)
    assert m.pasar(180) == []


def test_apagada_no_escucha_ni_habla(m):
    m.nivel = "off"
    m.c.ajustar()
    assert m.c._source == 0
    m.bus.emit("keyboard_activity", {"kind": "press", "code": 30})
    assert m.c._teclas == 0 and m.c.avisar("bateria_baja", {"nivel": 20}) is None


def test_sin_nadie_delante_se_calla_y_nota_cuando_vuelve(m):
    m.pasar(20)
    assert m.pasar(40, teclas=0) == [] and m.pasar(60, teclas=0) == []
    assert m.pasar(1) == ["volviste"]
    assert m.temas[-1][1]["tiempo"] == "1 hora y 41 minutos"
    total = m.c._diario.dia(m.ahora)["total"]
    assert 20 * 60 <= total <= 27 * 60  # lo que faltó no cuenta
    m.ahora += timedelta(hours=9)
    m.pasar(1)
    assert m.saludos == 1


def test_sabe_cuanto_llevas_seguido_y_en_que(m):
    m.pasar(80)
    ahora = m.c._posibles(m.ahora)
    assert ahora["pausa"]["tiempo"] == "1 hora y 20 minutos" and ahora["terminal"]["app"] == "kitty"
    m.bus.emit("active_window_changed", ActiveWindow("0x2", "firefox", "Firefox", "Correo", ""))
    m.pasar(3)
    m.bus.emit("active_window_changed", m.ventana)
    m.pasar(1)
    assert "terminal" in m.c._posibles(m.ahora)  # un vistazo al navegador no borra lo que llevaba
    m.bus.emit("active_window_changed", ActiveWindow("0x2", "firefox", "Firefox", "Correo", ""))
    m.pasar(70)
    assert "navegador" in m.c._posibles(m.ahora) and "terminal" not in m.c._posibles(m.ahora)


def test_descargas_solo_las_largas(m):
    def van(haciendo, hechas=(), activo=True):
        m.bus.emit("downloads_changed", {"active": activo, "doing": list(haciendo), "done": list(hechas)})
    van(["corta.zip"])
    m.ahora += timedelta(seconds=5)
    van([], ["corta.zip"])
    assert m.pasar(1) == []
    van(["peli.mkv", "pacman: instalación"])
    m.ahora += timedelta(minutes=3)
    van([], ["corta.zip", "peli.mkv", "pacman: instalación"])
    van([], (), activo=False)
    assert set(m.pasar(3)) == {"descarga", "actualizado"}
    assert ("descarga", {"que": "peli.mkv", "tiempo": "4 minutos"}) in m.temas or ("descarga", {"que": "peli.mkv", "tiempo": "3 minutos"}) in m.temas
    van(["a", "b"])
    m.ahora += timedelta(minutes=1)
    van([], ["a", "b"])
    assert m.pasar(1) == ["descargas"]


def test_internet_que_se_va_y_vuelve(m, monkeypatch):
    esperas = []
    monkeypatch.setattr(modulo.GLib, "timeout_add_seconds", lambda _s, f: esperas.append(f) or 9)

    def llega(foto, espera=0):
        antes = len(m.temas)
        m.bus.emit("network_changed", foto)
        m.ahora += timedelta(seconds=espera)
        while esperas:
            esperas.pop()()
        return m.temas[antes:]
    assert llega(red("none", conectada=False), 5) == [] and llega(red("full")) == [] and m.pasar(2) == []  # un parpadeo no es noticia
    # sin ningún evento antes: la red ya estaba cuando empezó a escuchar
    assert llega(red("none", conectada=False), 16) == [("sin_internet", {"wifi": True, "red": "MiCasa", "n": None})]  # sin esperar al minuto
    assert m.pasar(3) == [] and [t for t, _d in llega(red("full"))] == ["internet"]
    assert llega(red("none", conectada=False), 16) == [] and llega(red("full")) == []  # va y viene: no se queja cada vez
    m.pasar(10)
    assert llega(red("limited"), 16) == [("sin_internet", {"router": True, "n": 3})]
    llega(red("full")), m.pasar(11)
    assert llega(red("none", conectada=False, encendido=False), 16)[0][0] == "wifi_apagado"
    llega(red("full", "ethernet")), m.pasar(11)
    assert llega(red("none", "ethernet", conectada=False), 16)[0][1]["cable"]


def test_notificaciones_vacias_tres_burlas_por_media_hora(m):
    def abrir(minutos=0):
        m.ahora += timedelta(minutes=minutos)
        antes = len(m.temas)
        m.bus.emit("notifications_found_empty")
        return [datos["n"] for _tema, datos in m.temas[antes:]]
    assert abrir() == [None] and abrir() == [] and abrir(2) == []  # a menos de 3 minutos, nada
    assert abrir(1) == [4] and abrir(3) == [5]
    assert abrir(3) == [] and abrir(20) == []  # ya van tres en la media hora
    assert abrir(1) == [6]  # la primera burla ya cumplió la media hora, y las dos aperturas de entonces ya no cuentan
    assert abrir(3) == [5]
    m.c.pedir("silencio")
    assert abrir(40) == []


def _del_equipo(m, minutos):
    return [tema for tema in m.pasar(minutos) if tema in equipo_modulo.TEMAS_EQUIPO]


def test_calor_sostenido_y_con_descanso(m):
    m.pasar(5)
    m.cpu_c = 90
    assert _del_equipo(m, 1) == []  # un pico no es noticia
    m.cpu_c = 50
    assert _del_equipo(m, 3) == []
    m.cpu_c = 90
    assert _del_equipo(m, 2) == ["calor"] and _del_equipo(m, 60) == []
    m.cpu_c = 96
    assert _del_equipo(m, 2) == ["calor_critico"]  # esto no espera su turno


def test_lo_que_sube_y_lo_que_se_llena(m):
    m.pasar(5)
    m.memoria, m.cpu_c, m.gpu_c = 70, 68, 50
    assert _del_equipo(m, 2) == ["memoria_sube"] and m.temas[-1][1]["antes"] == 50 and m.temas[-1][1]["nivel"] == 70
    m.pasar(25)
    m.cpu = 97
    assert _del_equipo(m, 3) == ["cpu_llena"]
    m.cpu, m.vram = 10, 7.6
    assert _del_equipo(m, 25) == ["grafica_memoria"] and m.temas[-1][1]["gigas"] == "7,6 GB"
    m.vram, m.vram_total, m.memoria = 1.9, 1, 50  # una integrada con su poquita memoria siempre llena
    assert m.c._equipo.mirar(m.ahora) is None and m.c._equipo._lecturas[-1]["vram"] is None


def test_sabe_que_app_es_la_culpable(m):
    m.cpu, m.gastos = 95, {"Firefox": (100.0, 3 * 1024**3), "kitty": (5.0, 1024**2)}
    m.pasar(2)
    m.gastos = {"Firefox": (100.0 + 55 * (equipo_modulo.os.cpu_count() or 1), 3 * 1024**3), "kitty": (6.0, 1024**2)}
    assert _del_equipo(m, 1) == ["cpu_llena"] and m.temas[-1][1]["app"] == "Firefox"
    m.cpu, m.memoria = 10, 96
    assert _del_equipo(m, 2) == ["memoria_critica"] and m.temas[-1][1] == {"nivel": 96, "libre": "4,0 GB", "culpable": True, "app": "Firefox", "gigas": "3,0 GB"}


def test_los_gastos_son_de_la_ventana_mas_cercana_y_en_la_terminal_de_la_orden(monkeypatch):
    from shell.servicios.descargas.procesos import Proc
    procesos = {1: Proc(1, 0, "init"), 10: Proc(10, 1, "kitty", cpu=1), 11: Proc(11, 10, "fish", cpu=2), 12: Proc(12, 11, "cargo", cpu=30),
                20: Proc(20, 11, "firefox", cpu=4), 21: Proc(21, 20, "Web Content", cpu=5), 30: Proc(30, 1, "ajeno", cpu=99)}
    monkeypatch.setattr(equipo_modulo, "tabla", lambda: procesos)
    monkeypatch.setattr(equipo_modulo.Lector, "bytes", lambda _s, _pid, _que: b"900 30 10 0 0 0 0")
    suma = equipo_modulo.gastos([("kitty", 10, True), ("Firefox", 20, False)])
    assert {app: cpu for app, (cpu, _m) in suma.items()} == {"kitty": 1, "fish": 2, "cargo": 30, "Firefox": 9}
    assert suma["Firefox"][1] == 40 * equipo_modulo._PAGINA


def test_aparatos_solo_los_que_llegan(m):
    def con(*aparatos, hay=True):
        m.bus.emit("bluetooth_changed", N(available=hay, devices=[N(address=n, name=n, connected=True, battery_percent=b) for n, b in aparatos]))
    con(hay=False)
    con(("Ratón", 80))
    assert m.pasar(1) == []
    con(("Ratón", 80), ("Audífonos", None))
    assert m.pasar(1) == ["aparato"] and "Audífonos" in m.dichos[-1]["body"] and "None" not in m.dichos[-1]["body"]
    con(("Ratón", 9)), con(("Ratón", 8))
    assert m.pasar(3) == ["aparato_bajo"]


def test_bateria_llena_una_vez_por_carga(m):
    m.bateria = N(plugged=True, percent=60)
    m.pasar(1)
    m.bateria = N(plugged=True, percent=100)
    assert m.pasar(5) == ["cargada"]


def test_musica(m):
    def suena(cancion, artista="Aterciopelados"):
        m.bus.emit("media_changed", N(active=N(title=cancion, artist=artista, is_playing=True)))
    for cancion in ("A", "B", "C", "A", "B", "A"):
        suena(cancion)
    temas = m.c._posibles(m.ahora)
    assert temas["repetida"] == {"cancion": "A", "n": 3} and temas["artista"]["n"] == 6
    m.c.pedir("¿qué suena?")
    assert "«A»" in m.dichos[-1]["body"]
    m.bus.emit("media_changed", N(active=None))
    assert "suena" not in m.c._posibles(m.ahora)


def test_juego_terminado(m):
    m.windows = [Window("0x9", "steam_app_1", "Hades", 1, "Hades", is_game=True)]
    m.pasar(30)
    m.windows = []
    assert m.pasar(1) == ["fin_juego"] and m.temas[-1][1] == {"juego": "Hades", "tiempo": "30 minutos"}


def test_lluvia_que_viene(m):
    tramo = lambda horas, mm: {"t": int((m.ahora + timedelta(hours=horas)).timestamp()), "p1": mm}
    m.serie = [tramo(0, 0.0), tramo(1, 0.0), tramo(2, 2.0)]
    assert m.c._lluvia(m.ahora) == "12:00"
    m.serie[0]["p1"] = 1.0
    assert m.c._lluvia(m.ahora) == ""


def test_recuerda_otros_dias(m):
    dia = lambda total, app: {"total": total, "teclas": 0, "meta": 0, "apps": {app: total}, "musica": {}}
    m.path.write_text(json.dumps({"dias": {f"2026-09-0{n}": dia(5400.0, "Firefox") for n in range(4, 9)}, "usadas": [], "dicho": {}, "callada_hasta": ""}))
    m.c._diario = Diario(m.path)
    m.pasar(95)
    m.c._diario.dia(m.ahora)["total"] = 7500
    temas = m.c._posibles(m.ahora)
    assert temas["racha"] == {"n": 6} and temas["record"]["tiempo"] == "2 horas y 5 minutos" and temas["ayer_menos"]["ayer"] == "1 hora y 30 minutos"
    assert temas["app_semana"]["app"] == "Firefox"
    assert m.c._nueva == "kitty" or "novedad" in [t for t, _d in m.temas]
    m.c.close()
    vuelto = Diario(m.path)
    assert vuelto.racha(m.ahora) == 6 and vuelto.dicho and m.path.stat().st_mode & 0o077 == 0


def test_teclas_por_metas_y_solo_la_cantidad(m):
    m.c._diario.dia(m.ahora)["teclas"] = 5100
    assert m.c._posibles(m.ahora)["teclas"] == {"n": "5.000"}
    m.c._decir("teclas", {"n": "5.000"})
    assert "teclas" not in m.c._posibles(m.ahora)
    m.c.close()
    assert '"code"' not in m.path.read_text()


def test_un_diario_roto_empieza_de_cero(tmp_path):
    (tmp_path / "c.json").write_text('{"dias": 3}')
    assert Diario(tmp_path / "c.json").dias == {}


# ── lo que se le escribe ──
@pytest.mark.parametrize("frase, tema", [
    ("cuéntame un chiste", "chiste"), ("cuéntame algo", "curioso"), ("¿Cómo voy?", "resumen"), ("cuánto llevo hoy", "resumen"),
    ("¡gracias!", "de_nada"), ("te quiero", "carino"), ("chao", "chao"), ("qué sabes hacer", "ayuda"),
])
def test_contesta(m, frase, tema):
    m.pasar(10)
    assert m.c.pedir(frase) == (True, None)
    texto = m.dichos[-1]["body"]
    if tema == "resumen":
        assert "10 minutos" in texto and "kitty" in texto and "200" in texto
    assert texto


def test_cuanto_en_una_app(m):
    m.pasar(12)
    assert m.c.pedir("cuánto llevo hoy en Kitty") == (True, None) and "12 minutos" in m.dichos[-1]["body"]
    assert m.c.pedir("cuánto he usado firefox esta semana") == (True, None) and "firefox" in m.dichos[-1]["body"].casefold()


def test_silencio_hasta_manana(m):
    m.c.pedir("silencio")
    assert m.pasar(12 * 60) == []
    m.ahora = m.ahora.replace(hour=5, minute=1) + timedelta(days=1)
    assert m.pasar(60)
    m.c.pedir("cállate"), m.c.pedir("ya puedes hablar")
    assert m.pasar(60)


@pytest.mark.parametrize("frase", ["abre descargas", "recuérdame en 20 comer", "busca chiste.pdf", "hola", "cuánto es 2+2"])
def test_deja_pasar_lo_que_no_es_suyo(m, frase):
    assert m.c.pedir(frase) == (False, None)


@pytest.mark.parametrize("clase, titulo, tipo", [
    ("kitty", "", "terminal"), ("code-oss", "", "codigo"), ("org.telegram.desktop", "", "chat"), ("libreoffice-writer", "", "oficina"),
    ("firefox", "Correo", "navegador"), ("firefox", "Gatos - YouTube", "video"), ("steam_app_70", "", "juego"), ("cosa", "", "otra"), ("", "", ""),
])
def test_clase_de_app(clase, titulo, tipo):
    assert clase_de(ActiveWindow("0x1", clase, clase, titulo, "")) == tipo


def test_duracion():
    assert [duracion(s) for s in (30, 60, 3600, 5400, 7260, 16000)] == ["un momento", "1 minuto", "1 hora", "1 hora y 30 minutos", "2 horas y 1 minuto", "4 horas"]
