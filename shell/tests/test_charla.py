"""La mascota durante el día: que las frases se armen bien, que hable cuando toca y que sepa lo que dice."""
import json
import random
import re
from datetime import datetime, timedelta
from types import SimpleNamespace as N

import pytest

from shell.eventbus import EventBus
from shell.models import ActiveWindow, HyprlandSnapshot, Window, Workspace
from shell.servicios.charla import servicio as modulo
from shell.servicios.charla.diario import Diario, duracion
from shell.servicios.charla.frases import CAMPOS, GRUPOS
from shell.servicios.charla.gramatica import _CAMPO, _GRUPO, _SI, Gramatica
from shell.servicios.charla.servicio import Charla, clase_de

AHORA = datetime(2026, 9, 9, 10, 0)  # miércoles
SIEMPRE = {"hora", "dia"}
MOMENTOS = {"manana", "tarde", "noche", "madrugada", "finde", "largo", "lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"}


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
    assert set(modulo._TEMAS) | {t for t in modulo._CLASES} <= set(CAMPOS)


def test_ninguna_frase_sale_rota(monkeypatch):
    random.seed(4)
    gramatica = Gramatica(GRUPOS)
    datos = {c: f"X{c}" for campos in CAMPOS.values() for c in campos} | {"hora": "10:00", "dia": "lunes"}
    for tema in CAMPOS:
        for momento in ("manana", "tarde", "noche", "madrugada"):
            usadas, todo = [], {**datos, momento: True, "lunes": True, "largo": True}
            if not any(gramatica.sirve(opcion, todo) for opcion in GRUPOS[tema]):
                assert tema == "momento"  # de madrugada tiene su propio tema
                continue
            for _ in range(60):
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
    m.avisos = N(paused=False, post_assistant=decir)
    m.equipo = lambda: N(memory=N(total_bytes=100, available_bytes=100 - m.memoria), cpu=N(temperature_c=50))

    def escritorio():
        return HyprlandSnapshot((Workspace(1, "1", True, tuple(m.windows), (), None),), m.ventana)

    def nueva():
        return Charla(m.bus, m.avisos, nivel=lambda: m.nivel, hablando=lambda: m.hablando, bloqueada=lambda: m.bloqueada,
                      escritorio=escritorio, clima=N(ajustes=lambda: {"mostrar": True}, estado=lambda: {"obtenido": m.ahora.timestamp(), "serie": m.serie}),
                      saludar=lambda: setattr(m, "saludos", m.saludos + 1), equipo=m.equipo, bateria=lambda: m.bateria,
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


def test_internet_que_se_va_y_vuelve(m):
    red = lambda nivel: m.bus.emit("network_changed", N(connectivity=N(level=nivel, has_internet=nivel == "full")))
    red("full"), red("none"), red("full")
    assert m.pasar(2) == []  # un parpadeo no es noticia
    red("none")
    assert m.pasar(2) == ["sin_internet"]
    red("full")
    assert m.pasar(1) == ["internet"]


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
