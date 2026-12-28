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

def test_ciclo_una_barra_que_suma():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("a", "A", 0.5), Proceso("b", "B", 1.0), Proceso("c", "C", None)], 0)
    data = ciclo.payload()
    assert data["active"] and data["cuts"] == [] and not data["waiting"]
    # Lo desconocido no cuenta en la barra.
    assert data["percent"] == 75 and data["progress"] == pytest.approx(0.75)
    assert "segments" not in data


def test_ciclo_corta_al_terminar_y_sigue_desde_el_corte():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso(k, k, 0.0) for k in "abc"], 0)
    ciclo.actualizar([Proceso("a", "a", 0.9), Proceso("b", "b", 0.3), Proceso("c", "c", 0.3)], 1)
    assert ciclo.avance == pytest.approx(0.5)
    ciclo.actualizar([Proceso("b", "b", 0.4), Proceso("c", "c", 0.4)], 2)  # «a» terminó
    # Salta con «a» al 100 %: (1 + .3 + .3) / 3 y ahí se corta.
    corte = (1 + 0.3 + 0.3) / 3
    assert ciclo.cortes == [pytest.approx(corte, abs=1e-4)]
    assert ciclo.avance > corte
    # Desde el corte, lo que queda lo reparten b y c (cuentan desde 0.3).
    ciclo.actualizar([Proceso("b", "b", 0.65), Proceso("c", "c", 0.65)], 3)
    assert ciclo.avance == pytest.approx(corte + (1 - corte) * 0.5, abs=1e-4)
    ciclo.actualizar([Proceso("c", "c", 0.85)], 4)  # «b» terminó
    assert len(ciclo.cortes) == 2 and ciclo.cortes[1] > ciclo.cortes[0]
    ciclo.actualizar([], 5)  # todo terminó: lleno, sin corte al final
    assert ciclo.porcentaje() == 100 and len(ciclo.cortes) == 2


def test_ciclo_no_retrocede_al_entrar_otro():
    ciclo = Ciclo()
    # Con sitio de sobra (queda > 20 %), entrar otro no hace retroceder.
    ciclo.actualizar([Proceso("a", "A", 0.5)], 0)
    ciclo.actualizar([Proceso("a", "A", 0.6), Proceso("b", "B", 0.0)], 1)
    assert ciclo.avance == pytest.approx(0.6)
    ciclo.actualizar([Proceso("a", "A", 1.0), Proceso("b", "B", 1.0)], 2)
    assert ciclo.avance == pytest.approx(1.0)


def test_ciclo_termina_lleno_y_vuelve_al_gato():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("a", "A", 0.2), Proceso("b", "B", 0.4)], 0)
    ciclo.actualizar([], 2)  # todo terminó: se queda al 100 %
    assert ciclo.activo and ciclo.porcentaje() == 100
    ciclo.actualizar([], 2 + modelo.FINAL_SEGUNDOS)
    assert not ciclo.activo
    ciclo.actualizar([Proceso("z", "Z", 0.1)], 10)
    assert ciclo.cortes == [] and ciclo.avance == pytest.approx(0.1)


def test_ciclo_solo_desconocidos_late():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("u", "AidyCOS", None)], 0)
    data = ciclo.payload()
    assert data["waiting"] and data["percent"] is None


def test_ciclo_vuelve_a_empezar_si_no_queda_barra():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("f", "fuentes", 0.5)], 0)
    ciclo.actualizar([], 1)  # terminó: lleno
    assert ciclo.avance == 1.0
    reinicios = ciclo.payload()["restarts"]
    ciclo.actualizar([Proceso("c", "compilar", 0.1)], 2)  # llega otro: ciclo nuevo
    data = ciclo.payload()
    assert data["restarts"] == reinicios + 1 and data["cuts"] == []
    assert data["progress"] == pytest.approx(0.1) and "fuentes" not in data["tooltip"]


def test_ciclo_casi_lleno_retrocede_con_lo_activo():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("a", "A", 0.9)], 0)
    ciclo.actualizar([Proceso("a", "A", 0.9), Proceso("b", "B", 0.1)], 1)
    assert ciclo.avance == pytest.approx(0.5)  # (0.9 + 0.1) / 2


def test_ciclo_quita_lo_cancelado():
    ciclo = Ciclo()
    ciclo.actualizar([Proceso("a", "A", 0.2), Proceso("b", "B", 0.4)], 0)
    ciclo.actualizar([Proceso("a", "A", cancelado=True), Proceso("b", "B", 0.5)], 1)
    assert ciclo.cortes == [] and "A" not in ciclo.payload()["tooltip"]
    assert ciclo.avance == pytest.approx(0.5, abs=1e-4)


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


def test_tabla_nombre_con_caracter_partido(tmp_path):
    from shell.servicios.descargas.paquetes import procesos_por_nombre
    from shell.servicios.descargas.procesos import tabla

    proc = _proc(tmp_path, {7: ("pacman", ["pacman", "-Syu"], 1), 8: ("x", ["x"], 1)})
    # El kernel corta el nombre a 15 bytes: puede quedar medio carácter, y lleva paréntesis.
    (proc / "8" / "stat").write_bytes(b"8 (a) (descargaci\xc3) S 7 0 0")
    assert tabla(proc)[8].ppid == 7 and tabla(proc)[8].comm.startswith("a) (descargaci")
    assert procesos_por_nombre({"pacman"}, proc) == [(7, ["pacman", "-Syu"])]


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
    from PyQt6.QtCore import QObject, QPointF, QUrl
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

        downloads = {"active": True, "percent": 58, "progress": 0.58, "cuts": [0.3],
                     "waiting": False, "tooltip": "a\nb"}
        api._handle_push(Message(op="bar.state", payload=base | {"downloads": downloads}))
        QTest.qWait(1500)
        assert ring.property("visible") and ring.property("opacity") == pytest.approx(1)
        # Al lado del gato, que sigue en su sitio, y en su misma capa.
        assert cat.property("visible") and cat.property("opacity") == 1 and cat.property("scale") == 1
        assert ring.window() is cat.window()
        fin = cat.mapToScene(QPointF(cat.property("width"), 0)).x()
        inicio = ring.mapToScene(QPointF(0, 0)).x()
        assert 0 < inicio - fin < 12
        assert inicio + ring.property("width") <= ring.window().width()
        percent = window.findChild(QObject, "download-ring-percent")
        assert percent.property("text") == "58%"
        if os.environ.get("JUGOO_GUARDAR_ANILLO"):
            ring.window().grabWindow().save(os.environ["JUGOO_GUARDAR_ANILLO"])
    finally:
        for root in engine.rootObjects():
            root.setProperty("visible", False)
        engine.deleteLater()
        app.processEvents()
    assert not [w for w in warnings if "not a wayland window" not in w]


# ------------------------------------------------------------ AUR (yay/paru)

def _proc_falso(raiz: Path, pid: int, ppid: int, comm: str, argv: list[str], cwd: Path | None = None,
                tty: int = 0, inicio: int = 0) -> None:
    d = raiz / str(pid)
    d.mkdir(parents=True)
    (raiz / "uptime").write_text("1000.0 0.0")
    resto = " ".join(["0"] * 14)
    (d / "stat").write_text(f"{pid} ({comm}) S {ppid} 0 0 {tty} {resto} {inicio * 100}")
    (d / "cmdline").write_bytes(b"\0".join(a.encode() for a in argv) + b"\0")
    (d / "environ").write_bytes(b"")
    if cwd is not None:
        (d / "cwd").symlink_to(cwd)


def test_aur_fuentes_y_compilacion(tmp_path):
    from shell.servicios.descargas.aur import Aur, nombre_fuente

    assert nombre_fuente("x::git+https://h/a/b.git") == ("x", True)
    assert nombre_fuente("git+https://h/a/quill-icons.git#branch=main") == ("quill-icons", True)
    assert nombre_fuente("https://h/v1.0/app-1.0.tar.gz") == ("app-1.0.tar.gz", False)
    assert nombre_fuente("arreglo.patch") is None

    build = tmp_path / "cache/hyprfm-git"
    build.mkdir(parents=True)
    (build / ".SRCINFO").write_text(
        "pkgbase = hyprfm-git\n\tsource = hyprfm-git::git+https://h/hyprfm.git\n"
        "\tsource = git+https://h/quill.git\n\tsource = git+https://h/quill-icons.git\n"
        "\tsource_aarch64 = https://h/solo-arm.tar.gz\n\tsource = local.patch\n")
    (build / "hyprfm-git").mkdir()
    (build / "quill").mkdir()          # clonándose ahora mismo
    proc = tmp_path / "proc"
    _proc_falso(proc, 10, 1, "fish", ["fish"])
    _proc_falso(proc, 20, 10, "yay", ["yay", "-S", "hyprfm-git"])
    aur = Aur(proc=proc, arch="x86_64")
    assert aur.sondear() == []  # esperando una respuesta: nada

    _proc_falso(proc, 30, 20, "makepkg", ["/usr/bin/bash", "/usr/bin/makepkg", "--verifysource"], build)
    _proc_falso(proc, 31, 30, "git", ["git", "clone", "--mirror", "https://h/quill.git", str(build / "quill")])
    (p,) = aur.sondear()
    assert p.id == "aur:20:hyprfm-git:fuentes" and p.titulo.startswith("yay · hyprfm-git")
    assert p.progreso == pytest.approx(1 / 3)  # «quill» aún no cuenta; quill-icons no está

    import shutil
    shutil.rmtree(proc / "31")
    (p,) = aur.sondear()
    assert p.progreso == pytest.approx(2 / 3)

    shutil.rmtree(proc / "30")
    _proc_falso(proc, 40, 20, "makepkg", ["/usr/bin/bash", "/usr/bin/makepkg", "-f", "-c"], build)
    (p,) = aur.sondear()
    assert p.id == "aur:20:hyprfm-git:compilar" and p.progreso is None

    # yay -> sudo -> pacman -U: lo cuenta la fuente de pacman.
    shutil.rmtree(proc / "40")
    _proc_falso(proc, 50, 20, "sudo", ["sudo", "pacman", "-U", "x.pkg.tar.zst"])
    _proc_falso(proc, 51, 50, "pacman", ["pacman", "-U", "x.pkg.tar.zst"])
    assert aur.sondear() == []


def test_progreso_ninja(tmp_path):
    from shell.servicios.descargas import compilacion

    build = tmp_path / "build"
    build.mkdir()
    ahora = time.time()
    viejo, nuevo = int((ahora - 3600) * 1e9), int(ahora * 1e9)
    (build / ".ninja_log").write_text(
        "# ninja log v7\n"
        f"0\t5\t{viejo}\tviejo.o\taaa\n"
        f"0\t5\t{nuevo}\ta.o\tbbb\n"
        f"0\t5\t{nuevo}\t/abs/a.o\tbbb\n"   # misma orden, dos salidas
        f"0\t5\t{nuevo}\tb.o\tccc\n")
    cache = {("ninja", str(build)): 4}
    assert compilacion.progreso_ninja(build, ahora - 60, cache) == pytest.approx(0.5)


def test_terminal_busqueda_y_archivo(tmp_path):
    from shell.servicios.descargas.terminal import Terminal, raices_busqueda

    raiz = tmp_path / "datos"
    for nombre in ("a", "b", "c", "d"):
        (raiz / nombre / "x").mkdir(parents=True)
    orden = [e.name for e in os.scandir(raiz)]  # orden de readdir
    assert raices_busqueda("find", ["find", str(raiz), "-name", "*.py"], tmp_path) == [raiz]
    assert raices_busqueda("find", ["find", "-name", "x"], raiz) == [raiz]
    assert raices_busqueda("grep", ["grep", "patron", "f.txt"], tmp_path) is None
    assert raices_busqueda("grep", ["grep", "-rn", "patron", "datos"], tmp_path) == [raiz]
    assert raices_busqueda("rg", ["rg", "-e", "x", "datos"], tmp_path) == [raiz]

    proc = tmp_path / "proc"
    _proc_falso(proc, 10, 1, "fish", ["fish"], tty=34816)
    # find por la tercera carpeta (en orden de readdir) de cuatro.
    actual = raiz / orden[2]
    _proc_falso(proc, 20, 10, "find", ["find", str(raiz)], cwd=actual, tty=34816, inicio=900)
    (proc / "20/fd").mkdir()
    (proc / "20/fd/3").symlink_to(raiz)
    (proc / "20/fd/4").symlink_to(actual)
    # Archivo grande a medio leer.
    grande = tmp_path / "grande.iso"
    with grande.open("wb") as f:
        f.truncate(40 * 1024 * 1024)
    _proc_falso(proc, 30, 10, "xz", ["xz", "-9", str(grande)], cwd=tmp_path, tty=34816, inicio=900)
    (proc / "30/fd").mkdir()
    (proc / "30/fdinfo").mkdir()
    (proc / "30/fd/3").symlink_to(grande)
    (proc / "30/fdinfo/3").write_text(f"pos:\t{10 * 1024 * 1024}\nflags:\t0100000\n")
    # Recién empezado y sin terminal: no salen.
    _proc_falso(proc, 40, 10, "find", ["find", "/"], tty=34816, inicio=999)
    _proc_falso(proc, 50, 1, "cargo", ["cargo", "check"], cwd=tmp_path, inicio=0)

    salida = {p.titulo: p.progreso for p in Terminal(proc=proc).sondear()}
    assert salida == {f"find: buscando en {raiz.name}": pytest.approx(0.5),
                      "xz: grande.iso": pytest.approx(0.25)}


def test_launcher_ignora_la_posicion_de_los_reproductores(monkeypatch):
    from shell.servicios.descargas import externos

    apps = {"application://rustica.desktop": ("Rustica", True),
            "application://descargas.desktop": ("Descargas", False)}
    monkeypatch.setattr(externos, "_datos_de_app", apps.__getitem__)
    avisos = []
    launcher = externos.LauncherEntry()
    launcher.al_cambiar = lambda: avisos.append(1)
    for uri in apps:
        launcher.recibir(uri, {"progress": 0.4, "progress-visible": True}, ahora=10)
    assert [p.titulo for p in launcher.sondear(ahora=11)] == ["Descargas"]
    assert len(avisos) == 1  # tampoco despierta el sondeo cada segundo
