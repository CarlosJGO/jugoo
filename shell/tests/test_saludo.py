"""El saludo al prender el PC: qué dice según el momento, y que no se repita. Y las cuentas dichas con palabras."""
from datetime import datetime, timedelta
from string import Formatter
from types import SimpleNamespace

import pytest

from shell.servicios.busqueda.cuentas import Cuentas, pregunta
from shell.servicios.saludo import frases, servicio as modulo
from shell.servicios.saludo.servicio import Saludo

MIERCOLES = datetime(2026, 9, 9, 9, 5)
VALORES = {"hora", "dia", "dias", "n", "que", "temp", "bateria", "hora_min"}


@pytest.fixture
def s(tmp_path, monkeypatch):
    s = SimpleNamespace(ahora=MIERCOLES, tareas=[], recado=None, bateria=None, serie=[], hablando=False, bloqueada=False,
                        primera=True, dichos=[], reloj=None, esperas=[])
    monkeypatch.setattr(modulo, "claim_session", lambda _n: s.primera)

    def poner(seg, f):
        s.reloj = f
        s.esperas.append(seg)
        return 5
    monkeypatch.setattr(modulo.GLib, "timeout_add_seconds", poner)
    s.avisos = SimpleNamespace(paused=False, post_assistant=lambda **d: s.dichos.append(d["body"]))
    clima = SimpleNamespace(ajustes=lambda: {"mostrar": True, "unidad": "c"},
                            estado=lambda: {"obtenido": s.ahora.timestamp(), "serie": s.serie})
    s.nuevo = lambda: Saludo(s.avisos, tareas=lambda: s.tareas, recordatorio=lambda: s.recado, clima=clima,
                             hablando=lambda: s.hablando, bloqueada=lambda: s.bloqueada, bateria=lambda: s.bateria,
                             path=tmp_path / "saludo.json", reloj=lambda: s.ahora)
    s.s = s.nuevo()
    return s


def _es_de(texto, grupo, **valores):
    return any(f.format(**{v: valores.get(v, "") for v in VALORES}) in texto for f in grupo)


def _tarea(titulo, estado="pending"):
    return SimpleNamespace(title=titulo, status=estado)


def test_las_frases_solo_usan_lo_que_se_rellena():
    todas = [f for grupos in (frases.SALUDOS, frases.FECHAS, frases.COMENTARIOS, frases.DATOS) for g in grupos.values() for f in g]
    assert len(todas) >= 100 and len(set(todas)) == len(todas)
    for frase in todas:
        assert {campo for _t, campo, _f, _c in Formatter().parse(frase) if campo} <= VALORES, frase


@pytest.mark.parametrize("hora, grupo", [(5, "temprano"), (9, "manana"), (13, "tarde"), (18, "tarde"), (19, "noche"), (23, "noche"), (3, "madrugada")])
def test_saluda_segun_la_hora(s, hora, grupo):
    s.ahora = MIERCOLES.replace(hour=hora)
    assert _es_de(s.s.componer(), frases.SALUDOS[grupo], hora=f"{hora}:05")


def test_nota_si_vuelve_o_si_faltaba_hace_dias(s):
    s.s.componer()
    s.ahora += timedelta(hours=4)
    assert _es_de(s.nuevo().componer(), frases.SALUDOS["vuelve"])
    s.ahora += timedelta(hours=11)  # 00:05: sigue siendo la misma noche
    assert _es_de(s.s.componer(), frases.SALUDOS["vuelve"])
    s.ahora += timedelta(hours=9)
    assert _es_de(s.s.componer(), frases.SALUDOS["manana"], hora="9:05")
    s.ahora += timedelta(days=5)
    assert _es_de(s.s.componer(), frases.SALUDOS["ausente"], dias=5)


def test_no_repite_mientras_queden_frases(s):
    vistos = []
    for _ in frases.SALUDOS["tarde"]:
        s.ahora = (s.ahora + timedelta(days=1)).replace(hour=15)
        texto = s.nuevo().componer()
        vistos.append(max((f for f in frases.SALUDOS["tarde"] if texto.startswith(f.format(hora="15:05"))), key=len))
    assert set(vistos) == set(frases.SALUDOS["tarde"])


def test_cuenta_lo_que_hay_pendiente(s):
    s.tareas = [_tarea("Llamar a mi mamá"), _tarea("Informe"), _tarea("Hecha", "completed"), _tarea("Vieja", "overdue")]
    texto = s.s.componer()
    assert _es_de(texto, frases.DATOS["tareas"], n=2, que="llamar a tu mamá") and "Vieja" not in texto
    s.tareas = [_tarea("Vieja", "overdue")]
    assert "Vieja" in s.s.componer()
    s.recado = {"que": "sacar la ropa", "tipo": "", "cuando": s.ahora.replace(hour=15, minute=0)}
    s.bateria = SimpleNamespace(plugged=False, percent=12)
    texto = s.s.componer()  # solo caben dos datos: los más importantes
    assert "12 %" in texto and "sacar la ropa" in texto and "15:00" in texto and "Vieja" not in texto


def test_el_clima_que_queda_del_dia(s):
    def tramo(hora, temp, lluvia):
        return {"t": int(s.ahora.replace(hour=hora, minute=0).timestamp()), "temp": temp, "p1": lluvia, "s1": "rain"}
    s.serie = [tramo(6, 20, 9.0), tramo(12, 24, 0.0)]
    assert s.s._tiempo(s.ahora) == []  # llovió temprano, ya no importa
    s.serie.append(tramo(16, 22, 3.0))
    assert s.s._tiempo(s.ahora) == [("lluvia", {})]
    s.serie = [tramo(14, 34, 0.0)]
    assert s.s._tiempo(s.ahora) == [("calor", {"temp": "34°"})]


def test_las_fechas_mandan_sobre_el_comentario(s):
    s.ahora = datetime(2026, 12, 31, 10)
    assert _es_de(s.s.componer(), frases.FECHAS[(12, 31)])


def test_solo_al_prender_y_sin_interrumpir(s):
    s.primera = False
    s.s.start(True)
    assert s.reloj is None
    s.primera = True
    s.s.start(False)
    assert s.reloj is None
    s.s.start(True)
    s.bloqueada = True
    s.reloj()
    s.bloqueada, s.hablando = False, True
    s.reloj()
    assert s.dichos == [] and len(s.esperas) == 3
    s.hablando = False
    s.reloj()
    assert len(s.dichos) == 1 and len(s.esperas) == 3
    s.avisos.paused = True
    s.reloj()
    assert len(s.dichos) == 1 and len(s.esperas) == 3


def test_contesta_si_la_saludan_y_no_gasta_el_saludo_del_dia(s):
    for frase in ("hola", "¡Hola!", "buenas tardes", "hola, ¿cómo estás?", "qué más"):
        assert s.s.pedir(frase) == (True, None)
        assert _es_de(s.dichos[-1], frases.SALUDOS["hola"])
    for frase in ("hola recuérdame en 20 comer", "abre descargas", "buenas tardes noticias"):
        assert s.s.pedir(frase) == (False, None)
    assert _es_de(s.s.componer(), frases.SALUDOS["manana"], hora="9:05")


def test_un_archivo_roto_no_la_calla(s, tmp_path):
    (tmp_path / "saludo.json").write_text("{", encoding="utf-8")
    assert s.s.componer()


@pytest.mark.parametrize("frase, valor", [
    ("cuánto es el 19% de 80.000", "15.200"), ("¿cuánto es 80.000 más el 19%?", "95.200"), ("1.250.000 menos 10%", "1.125.000"),
    ("15 por ciento de 200", "30"), ("cuánto es 45 por 12", "540"), ("0,1+0,2", "0,3"), ("10 entre 3", "más o menos 3,33"),
    ("$ 50.000 + $ 3.500", "53.500"), ("5-8", "-3"), ("en 20", None), ("recuérdame en 20 comer", None), ("abre descargas", None),
    ("el 5 de cada mes", None), ("tarea: pagar 50.000 + 3.000", None),
])
def test_cuentas_con_palabras(frase, valor):
    assert pregunta(frase) == valor


def test_las_cuentas_las_dice_la_mascota(s):
    cuentas = Cuentas(s.avisos)
    assert cuentas.pedir("2+2") == (True, None) and cuentas.pedir("5/0") == (True, None) and cuentas.pedir("hola") == (False, None)
    assert s.dichos == ["Da 4.", "No se puede dividir entre cero."]
