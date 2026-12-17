"""Círculo de descargas: ciclo, navegadores, pacman/apt, avisos externos."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path

import pytest

from shell.eventbus import EventBus
from shell.servicios.descargas import modelo
from shell.servicios.descargas.externos import CarpetaProgreso, LauncherEntry
from shell.servicios.descargas.modelo import Ciclo, Proceso
from shell.servicios.descargas.navegadores import Chrome, Firefox
from shell.servicios.descargas.paquetes import Apt, Pacman, orden_apt, orden_pacman
from shell.servicios.descargas.servicio import DescargasService


# ------------------------------------------------------------ ciclo

def test_ciclo_reparte_y_suma():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("a", "A", 0.5), Proceso("b", "B", 1.0), Proceso("c", "C", None)], 0)
    data = ciclo.payload()
    assert data["active"]
    # Lo desconocido tiene su parte pero no cuenta en el número.
    assert data["percent"] == 75
    assert [s["color"] for s in data["segments"]] == [0, 1, 2]
    assert data["segments"][2]["progress"] == -1


def test_ciclo_termina_lleno_y_vuelve_al_gato():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("a", "A", 0.2), Proceso("b", "B", 0.4)], 0)
    ciclo.actualizar([Proceso("b", "B", 0.6)], 1)  # «a» terminó
    seg = ciclo.payload()["segments"]
    assert seg[0]["done"] and seg[0]["progress"] == 1
    assert ciclo.porcentaje() == 80
    ciclo.actualizar([], 2)  # todo terminó: se queda al 100 %
    assert ciclo.activo and ciclo.porcentaje() == 100
    ciclo.actualizar([], 2 + modelo.FINAL_SEGUNDOS)
    assert not ciclo.activo
    # Un ciclo nuevo vuelve a empezar los colores.
    ciclo.actualizar([Proceso("z", "Z", 0.1)], 10)
    assert ciclo.payload()["segments"][0]["color"] == 0


def test_ciclo_quita_lo_cancelado():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("a", "A", 0.2), Proceso("b", "B", 0.4)], 0)
    ciclo.actualizar([Proceso("a", "A", cancelado=True), Proceso("b", "B", 0.5)], 1)
    assert [s["label"] for s in ciclo.payload()["segments"]] == ["B"]


# ------------------------------------------------------------ navegadores

def _perfil_firefox(home: Path, entradas: list[dict]) -> Path:
    perfil = home / ".config/zen/abc.Default"
    perfil.mkdir(parents=True, exist_ok=True)
    (perfil / "downloads.json").write_text(json.dumps({"version": 2, "list": entradas}))
    return perfil


def test_firefox_lee_total_y_part(tmp_path):
    destino = tmp_path / "Descargas/disco.iso"
    destino.parent.mkdir()
    parcial = Path(str(destino) + ".part")
    parcial.write_bytes(b"x" * 250)
    _perfil_firefox(tmp_path, [
        {"source": "https://x/disco.iso", "target": {"path": str(destino), "partFilePath": str(parcial)},
         "totalBytes": 1000},
        {"source": "https://x/viejo.zip", "target": str(tmp_path / "viejo.zip"), "succeeded": True},
    ])
    firefox = Firefox(tmp_path)
    [proceso] = firefox.sondear()
    assert proceso.titulo == "disco.iso" and proceso.progreso == pytest.approx(0.25)

    # Terminó: Firefox la quita de la lista y el archivo final existe.
    _perfil_firefox(tmp_path, [])
    parcial.unlink()
    destino.write_bytes(b"x" * 1000)
    assert firefox.sondear() == []


def test_firefox_pausada_no_cuenta_y_cancelada_se_quita(tmp_path):
    destino = tmp_path / "a.bin"
    parcial = tmp_path / "a.bin.part"
    parcial.write_bytes(b"x" * 10)
    _perfil_firefox(tmp_path, [{"target": {"path": str(destino), "partFilePath": str(parcial)},
                                "totalBytes": 100}])
    firefox = Firefox(tmp_path)
    assert len(firefox.sondear()) == 1
    viejo = time.time() - 120
    os.utime(parcial, (viejo, viejo))
    [cancelada] = firefox.sondear()  # pausada: sale del círculo sin contarse hecha
    assert cancelada.cancelado


def test_chrome_total_del_historial(tmp_path):
    descargas = tmp_path / "Descargas"
    descargas.mkdir()
    parcial = descargas / "video.mp4.crdownload"
    parcial.write_bytes(b"x" * 300)
    perfil = tmp_path / ".config/google-chrome/Default"
    perfil.mkdir(parents=True)
    con = sqlite3.connect(perfil / "History")
    con.execute("CREATE TABLE downloads (current_path TEXT, target_path TEXT, total_bytes INTEGER, state INTEGER)")
    con.execute("INSERT INTO downloads VALUES (?, ?, 1200, 0)", (str(parcial), str(descargas / "video.mp4")))
    con.commit()
    con.close()
    chrome = Chrome(tmp_path, [descargas])
    [proceso] = chrome.sondear()
    assert proceso.titulo == "video.mp4" and proceso.progreso == pytest.approx(0.25)
    parcial.unlink()
    (descargas / "video.mp4").write_bytes(b"x")
    assert chrome.sondear() == []


# ------------------------------------------------------------ órdenes

def test_orden_pacman():
    assert orden_pacman(["pacman", "-Syu"]).plan == [
        "pacman", "-Sp", "--noconfirm", "--print-format", "%f %s", "-u", "--"]
    yay = orden_pacman(["pacman", "-S", "--config", "/etc/pacman.conf", "--", "extra/foo", "bar"])
    assert yay.plan[-5:] == ["--config", "/etc/pacman.conf", "--", "extra/foo", "bar"]
    assert "-u" not in yay.plan
    assert orden_pacman(["pacman", "-Sy"]) is None
    assert orden_pacman(["pacman", "-Ss", "x"]) is None
    assert orden_pacman(["pacman", "-Si", "x"]) is None
    assert orden_pacman(["pacman", "-Scc"]) is None
    local = orden_pacman(["pacman", "-U", "--noconfirm", "/tmp/a.pkg.tar.zst", "/tmp/b.pkg.tar.zst"])
    assert local.plan is None and local.instalar_fijo == 2
    assert orden_pacman(["pacman", "-Rns", "x"]) is None


def test_orden_apt():
    orden = orden_apt(["apt", "upgrade", "-y"])
    assert orden.plan == ["apt-get", "--print-uris", "-qq", "-y", "--with-new-pkgs", "upgrade"]
    assert orden.contar[:2] == ["apt-get", "-s"]
    orden = orden_apt(["apt-get", "-o", "Dpkg::Options::=--force-confold", "install", "--no-install-recommends", "curl"])
    assert orden.plan[-3:] == ["--no-install-recommends", "install", "curl"]
    assert orden_apt(["apt-get", "full-upgrade"]).plan[-1] == "dist-upgrade"
    assert orden_apt(["apt", "update"]) is None


# ------------------------------------------------------------ pacman con /proc falso

def _proc(tmp_path: Path, procesos: dict[int, tuple[str, list[str], int]]) -> Path:
    proc = tmp_path / "proc"
    for pid, (comm, argv, ppid) in procesos.items():
        d = proc / str(pid)
        d.mkdir(parents=True)
        (d / "comm").write_text(comm + "\n")
        (d / "cmdline").write_bytes(b"\0".join(a.encode() for a in argv) + b"\0")
        (d / "stat").write_text(f"{pid} ({comm}) S {ppid} 0 0")
    net = tmp_path / "net_dev"
    net.write_text("h1\nh2\n    lo: 999 0\n wlan0: 1000 0\n")
    return proc


def test_pacman_descarga_e_instalacion(tmp_path, monkeypatch):
    proc = _proc(tmp_path, {
        50: ("yay", ["yay", "-Syu"], 1),
        60: ("sudo", ["sudo", "pacman", "-Syu"], 50),
        70: ("pacman", ["pacman", "-Syu"], 60),
    })
    cache = tmp_path / "cache"
    cache.mkdir()
    log = tmp_path / "pacman.log"
    log.write_text("[x] [PACMAN] viejo\n")
    salidas = {"pacman": "a-1-x86_64.pkg.tar.zst 600\nb-1-x86_64.pkg.tar.zst 400\nc-1-any.pkg.tar.zst 0\n"}
    monkeypatch.setattr("shell.servicios.descargas.paquetes._ejecutar", lambda orden: salidas[orden[0]])
    pacman = Pacman({"pacman"}, "pacman", log, [cache], proc=proc, red=tmp_path / "net_dev",
                    sincro=tmp_path / "sync")

    [descarga] = pacman.sondear(en_hilo=False)
    assert descarga.titulo == "yay: descarga" and descarga.progreso == 0
    (cache / "a-1-x86_64.pkg.tar.zst").write_bytes(b"x")
    [descarga] = pacman.sondear(en_hilo=False)
    assert descarga.progreso == pytest.approx(0.6)

    with log.open("a") as f:
        f.write("[x] [ALPM] transaction started\n[x] [ALPM] upgraded a (0 -> 1)\n")
    [instalacion] = pacman.sondear(en_hilo=False)  # la descarga ya no aparece: terminada
    assert instalacion.titulo == "yay: instalación"
    assert instalacion.progreso == pytest.approx(1 / 3)


def test_apt_desde_aidycos(tmp_path, monkeypatch):
    proc = _proc(tmp_path, {
        40: ("bash", ["bash", "/tmp/x/scripts/install-debian-profile.sh", "--no-reboot"], 1),
        41: ("apt-get", ["apt-get", "-y", "install", "curl"], 40),
    })
    archivos = tmp_path / "archives"
    archivos.mkdir()
    log = tmp_path / "dpkg.log"
    log.write_text("")
    salidas = {"--print-uris": "'http://d/curl.deb' curl_8_amd64.deb 1000 SHA256:x\n",
               "-s": "Inst curl (8 Debian:13)\nInst libcurl4 (8 Debian:13)\nConf curl\n"}
    monkeypatch.setattr("shell.servicios.descargas.paquetes._ejecutar", lambda orden: salidas[orden[1]])
    apt = Apt({"apt", "apt-get"}, "apt", log, [archivos], proc=proc, red=tmp_path / "net_dev")
    [descarga] = apt.sondear(en_hilo=False)
    assert descarga.titulo == "AidyCOS: descarga"
    (archivos / "curl_8_amd64.deb").write_bytes(b"x")
    log.write_text("2026 startup archives unpack\n2026 status installed curl:amd64 8\n")
    [instalacion] = apt.sondear(en_hilo=False)
    assert instalacion.progreso == pytest.approx(0.5)


# ------------------------------------------------------------ externos y servicio

def test_carpeta_progreso(tmp_path):
    (tmp_path / "aidycos.json").write_text('{"titulo": "AidyCOS", "progreso": 0.4}')
    (tmp_path / "otro.json").write_text('{"titulo": "Otro"}')
    (tmp_path / "roto.json").write_text("{")
    procesos = CarpetaProgreso(tmp_path).sondear()
    assert [(p.titulo, p.progreso) for p in procesos] == [("AidyCOS", 0.4), ("Otro", None)]


def test_launcher_entry():
    launcher = LauncherEntry()
    launcher.recibir("application://nada-de-esto.desktop", {"progress": 0.3, "progress-visible": True}, ahora=0)
    [proceso] = launcher.sondear(ahora=1)
    assert proceso.progreso == 0.3 and proceso.titulo == "nada-de-esto"
    launcher.recibir("application://nada-de-esto.desktop", {"progress-visible": False}, ahora=2)
    assert launcher.sondear(ahora=3) == []
    # Sin haberse mostrado nunca, un progreso suelto no cuenta.
    launcher.recibir("application://otra.desktop", {"progress": 0.5}, ahora=4)
    assert launcher.sondear(ahora=5) == []


class _Fuente:
    def __init__(self):
        self.procesos = []

    def sondear(self):
        return list(self.procesos)


def test_servicio_emite_solo_si_cambia():
    bus = EventBus()
    recibidos = []
    bus.subscribe("downloads_changed", recibidos.append)
    fuente = _Fuente()
    servicio = DescargasService(bus, fuentes=[fuente], launcher=LauncherEntry())
    servicio.sondear(0)
    assert recibidos == []
    fuente.procesos = [Proceso("a", "A", 0.5)]
    servicio.sondear(1)
    servicio.sondear(2)
    assert len(recibidos) == 1 and recibidos[0]["percent"] == 50
    assert servicio.payload["active"]


# ------------------------------------------------------------ barra (QML)

def test_barra_cambia_gato_por_circulo():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QObject, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest

    from shell.qt.bridge.protocol import Message
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.tests.qt_support import gui_application

    qml = Path(__file__).parents[1] / "qt/qml"
    app = gui_application()
    api = CenterApi()
    api._connected = True
    api._safe_request = lambda *args: {}
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(qml))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    configure_layer_shell(engine)
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.load(QUrl.fromLocalFile(str(qml / "BarWindow.qml")))
    window = engine.rootObjects()[0]
    base = {"enabled": True, "media": {}, "cat": {"enabled": True, "typing": False, "source": ""},
            "clock": {}, "tasks": {}, "stats": {}, "tray": [], "workspaces": [],
            "sound": {"icon": "audio-speakers-symbolic"}, "network": {}, "bluetooth": {}}
    try:
        api._handle_push(Message(op="bar.state", payload=base | {"downloads": {"active": False}}))
        window.setWidth(400)
        QTest.qWait(500)
        ring = window.findChild(QObject, "bar-download-ring")
        cat = window.findChild(QObject, "bar-keyboard-cat")
        assert not ring.property("visible") and cat.property("visible")

        downloads = {"active": True, "percent": 58, "tooltip": "a\nb", "segments": [
            {"label": "zen", "progress": 0.9, "color": 0, "done": False},
            {"label": "pacman", "progress": 0.25, "color": 1, "done": False},
            {"label": "apt", "progress": -1, "color": 2, "done": False}]}
        api._handle_push(Message(op="bar.state", payload=base | {"downloads": downloads}))
        QTest.qWait(700)
        assert ring.property("visible") and ring.property("opacity") == pytest.approx(1)
        assert not cat.property("visible")
        percent = window.findChild(QObject, "download-ring-percent")
        assert percent.property("text") == "58%"
        if os.environ.get("JUGOO_GUARDAR_ANILLO"):
            from PyQt6.QtCore import QPointF

            punto = ring.mapToScene(QPointF(0, 0))
            window.grabWindow().copy(int(punto.x()) - 30, 0, 110, 55).scaled(330, 165).save(
                os.environ["JUGOO_GUARDAR_ANILLO"])
    finally:
        for root in engine.rootObjects():
            root.setProperty("visible", False)
        engine.deleteLater()
        app.processEvents()
    assert not [w for w in warnings if "not a wayland window" not in w]
