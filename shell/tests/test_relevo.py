"""«Pásame con Luffy»: sale esa mascota y, cuando ya se ve, contesta ella."""
import random
from types import SimpleNamespace as N

import pytest

from shell.eventbus import EventBus
from shell.servicios.charla import relevo as modulo
from shell.servicios.charla.relevo import Relevo, quien_es
from shell.servicios.charla.repertorio import limpiar
from shell.servicios.recordatorios.entender import llano
from shell.servicios.teclado import gato as modulo_gato
from shell.servicios.teclado.gato import GatoTeclado
from shell.tests.test_mascota_lista import m as lista  # noqa: F401  (fixture)
from shell.tests.test_repertorio import m  # noqa: F401  (fixture)


@pytest.fixture
def r(m, monkeypatch):  # noqa: F811
    """La caja con la mascota de verdad; ``pasar`` hace correr el reloj."""
    random.seed(2)
    m.reloj, m.timer, m.guardadas = 10_000, [], []
    monkeypatch.setattr(modulo_gato, "_ahora", lambda: m.reloj)
    monkeypatch.setattr(modulo_gato.GLib, "timeout_add", lambda _ms, f: m.timer.append(f) or len(m.timer))
    monkeypatch.setattr(modulo_gato.GLib, "source_remove", lambda _n: None)
    monkeypatch.setattr("shell.config.KEYBOARD_CAT_STYLE", "kira")
    m.gato = GatoTeclado(EventBus())
    m.gato._activo = True
    m.gato.actualizar()
    m.nombres = None
    m.c._nombres = m.caja._names = lambda: m.gato.nombres
    m.relevo = Relevo(m.gato, elegir=m.guardadas.append, decir=m.c.responder)
    m.caja._skills = (m.caja._skills[0], m.relevo, *m.caja._skills[1:])

    def pasar(ms):
        for _ in range(ms // 100):
            m.reloj += 100
            m.gato.actualizar()
            if m.relevo._source and m.reloj % 900 == 0 and not m.timer_de_relevo():
                m.relevo._source = 0

    def timer_de_relevo():
        return (m.relevo._ceder if m.relevo._tema == "cede" else m.relevo._presentarse)()
    m.timer_de_relevo, m.pasar = timer_de_relevo, pasar
    m.sale = lambda: m.gato.gato.carpeta.name
    return m


@pytest.mark.parametrize("frase, quien", [
    ("pásame con Luffy", "luffy"), ("¿me pasas con luffy, por favor?", "luffy"), ("¿Puedes pasarme con Luffy un momento?", "luffy"), ("me puedes comunicar con Makima", "makima"), ("comunícame con el silbón", "silbon"),
    ("quiero hablar con Yoruichi", "yoruichi"), ("necesito hablar con yoruchi", "yoruichi"), ("me gustaría hablar un rato con Goku", "goku"), ("¿puedo hablar con tux?", "tux"), ("déjame hablar con Dave", "dave"), ("hablar con Batman", "batman"),
    ("que venga Goku", "goku"), ("dile a Tux que venga", "tux"), ("quiero que salga Diego", "diego"), ("llama a Garou", "garou"), ("tráeme a Isaac", "isaac"), ("ponme a Kobeni", "kobeni"), ("pon a Rizos", "rizos"), ("dame a Bills", "bills"),
    ("cámbiate por el pollito", "pollito"), ("cambia a Cthulhu", "cthulhu"), ("conviértete en cthulu", None), ("transfórmate en Mago", "mago"), ("¿está Julius?", "julius"), ("¿está Julius por ahí?", "julius"), ("quiero a Jesús", "jesus"),
    ("Luffy, ven", "luffy"), ("yo te elijo, pollito", "pollito"), ("ahora con Luffy", "luffy"), ("Kira, pásame con Luffy", "luffy"), ("oye pásame con luffy porfa", "luffy"), ("hola, quiero hablar con luffy", "luffy"), ("sal, capibara", "capibara"),
])
def test_de_muchas_maneras(r, frase, quien):
    r.di(frase)
    if quien is None:
        assert r.sale() == "kira"
        return
    assert r.sale() == quien and r.guardadas == [quien] and not r.avisos  # aún hay humo
    r.pasar(1800)
    assert r.temas[-1:] == ["relevo"] and len(r.avisos) == 1 and not r.relevo._source
    assert not r.r._items and not r.m._items


@pytest.mark.parametrize("frase", [
    "quiero hablar con mi jefe", "recuérdame hablar con Luffy mañana a las 9 am", "quiero comer pizza", "busca luffy", "abre explorador", "ponme una multiplicación", "llama a mi mamá", "quiero a mi mamá", "mi prima se llama Kira", "cambia de mascota", "dame otra", "dime un chiste",
    "Isaac me debe 20 mil", "qué hora es", "estoy en casa", "cámbiala al viernes",
])
def test_lo_que_no_es_para_cambiar(r, frase):
    r.di(frase)
    assert r.sale() == "kira" and not r.guardadas


def test_la_que_ya_esta_una_cualquiera_y_nadie(r):
    r.di("pásame con Kira")
    assert r.temas == ["relevo_ya"] and not r.guardadas
    r.di("pásame con otra")
    assert r.sale() != "kira"
    r.pasar(1800)
    antes = r.sale()
    dicho = r.di("pásame con Rigoberto")
    assert r.temas[-1] == "relevo_nadie" and "{" not in dicho and r.sale() == antes


def test_dos_almas(r):
    r.di("pásame con Krampus")
    assert r.sale() == "santa_y_krampus" and not r.gato.animador.otra
    r.pasar(900)
    assert r.gato.cambiando and not r.avisos  # sale partiendo a Santa por la mitad
    r.pasar(9000)
    assert r.gato.animador.otra and r.temas == ["relevo"] and r.gato.nombres[0] == "Krampus"
    r.di("ahora pásame con Santa")
    r.pasar(9000)
    assert not r.gato.animador.otra and r.temas == ["relevo"] * 2 and r.guardadas == ["santa_y_krampus"]
    r.di("pásame con Santa")
    assert r.temas[-1] == "relevo_ya"


def test_lucius_no_habla_asi_que_lo_anuncia_julius(r):
    r.di("quiero hablar con Lucius")
    r.pasar(900)
    assert r.temas == ["relevo_otra"] and "Lucius" in r.avisos[-1].body
    r.relevo._tema = "cede"
    r.gato.hablar(2000)
    r.pasar(1800)
    assert not r.gato.animador.otra and r.gato.habla
    r.pasar(20_000)
    assert r.gato.animador.otra and not r.relevo._source


def test_si_esta_paseando_espera_a_que_llegue(r):
    assert r.gato.pasear(200)
    r.di("pásame con Luffy")
    r.pasar(900)
    assert r.sale() == "kira" and not r.avisos
    r.pasar(r.gato.viaje + 2700)
    assert r.sale() == "luffy" and r.temas == ["relevo"]


def test_casi_nunca_dice_lo_mismo(r):
    dichos = {r.c._frase("relevo", {"antes": "Tux"}) for _ in range(200)}
    assert len(dichos) > 170 and not any("{" in d or "[" in d or "  " in d for d in dichos)
    assert quien_es("papa") is None and quien_es("el lobo") == ("lobo_oveja", False) and quien_es("satanas") == ("satanas", True)
