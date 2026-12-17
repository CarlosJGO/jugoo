"""Actualizaciones e instalaciones con pacman (también vía yay/paru) y apt.

Cada ejecución de pacman/apt que instala algo aporta hasta dos procesos al
círculo: la descarga (bytes) y la instalación (paquetes).

* Plan: se pregunta al propio gestor, sin root, qué va a descargar
  (``pacman -Sp --print-format '%f %s'``: tamaño de descarga, 0 si ya está en
  caché; ``apt-get --print-uris``) con los mismos objetivos que la orden en
  marcha (leídos de /proc/<pid>/cmdline).
* Descarga: pacman 7 (DownloadUser) y apt bajan a carpetas 0700 que el
  usuario no puede leer. Cuenta lo que ya llegó completo a la caché y, para el
  archivo en curso, el tráfico de red recibido desde que empezó (acotado).
* Instalación: líneas nuevas de pacman.log («upgraded/installed…») o de
  dpkg.log («status installed») frente al número de paquetes del plan.
"""

from __future__ import annotations

import os
import re
import subprocess
import threading
from dataclasses import dataclass, field
from pathlib import Path

from .modelo import Proceso

_PACMAN_VALOR = {"--config", "--dbpath", "-b", "--root", "-r", "--cachedir", "--arch", "--gpgdir",
                 "--hookdir", "--logfile", "--ignore", "--ignoregroup", "--assume-installed",
                 "--overwrite", "--print-format", "--color", "--sysroot"}
# pacman -S que solo consulta o limpia: nada que mostrar.
_PACMAN_CONSULTAS = {"--search", "--info", "--list", "--groups", "--print", "--clean"}
_APT_VALOR = {"-o", "-c", "-t", "--option", "--config-file", "--target-release"}
_APT_OPERACIONES = {"install", "reinstall", "upgrade", "dist-upgrade", "full-upgrade"}
_PACMAN_INSTALADO = re.compile(r"\[ALPM\] (?:installed|upgraded|reinstalled|downgraded) ")
_DPKG_INSTALADO = re.compile(r" status installed ")
_PLAN_PACMAN = re.compile(r"^(\S+\.pkg\.tar\S*) (\d+)$")
_PLAN_APT = re.compile(r"^'[^']+' (\S+) (\d+)")
# Front-ends cuyo nombre se muestra en vez de pacman/apt.
_FRONTENDS = {"yay": "yay", "paru": "paru", "pamac": "pamac"}


# ------------------------------------------------------------ /proc y red

def procesos_por_nombre(nombres: set[str], proc: Path = Path("/proc")) -> list[tuple[int, list[str]]]:
    encontrados = []
    try:
        entradas = list(proc.iterdir())
    except OSError:
        return encontrados
    for entrada in entradas:
        if not entrada.name.isdigit():
            continue
        try:
            nombre = (entrada / "comm").read_text().strip()
            if nombre not in nombres:
                continue
            argv = (entrada / "cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        encontrados.append((int(entrada.name), [a.decode(errors="replace") for a in argv if a]))
    return encontrados


def _ancestros(pid: int, proc: Path = Path("/proc"), niveles: int = 6) -> list[tuple[str, str]]:
    """(comm, cmdline) de los padres de ``pid``."""
    salida = []
    for _ in range(niveles):
        try:
            estado = (proc / str(pid) / "stat").read_text()
            pid = int(estado.rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
        if pid <= 1:
            break
        try:
            comm = (proc / str(pid) / "comm").read_text().strip()
            cmd = (proc / str(pid) / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            break
        salida.append((comm, cmd))
    return salida


def nombre_frontend(pid: int, por_defecto: str, proc: Path = Path("/proc")) -> str:
    for comm, cmd in _ancestros(pid, proc):
        if "aidycos-update" in cmd or "install-debian-profile" in cmd:
            return "AidyCOS"
        if comm in _FRONTENDS:
            return _FRONTENDS[comm]
    return por_defecto


def bytes_recibidos(ruta: Path = Path("/proc/net/dev")) -> int:
    total = 0
    try:
        lineas = ruta.read_text().splitlines()[2:]
    except OSError:
        return 0
    for linea in lineas:
        interfaz, _, datos = linea.partition(":")
        if interfaz.strip() == "lo" or not datos.split():
            continue
        try:
            total += int(datos.split()[0])
        except ValueError:
            continue
    return total


# ------------------------------------------------------------ órdenes

@dataclass(frozen=True)
class Orden:
    """Qué está haciendo pacman/apt, leído de su línea de órdenes."""

    plan: list[str] | None       # orden (sin root) que lista lo que se descargará
    contar: list[str] | None      # orden que lista lo que se instalará (apt)
    instalar_fijo: int = 0        # pacman -U: paquetes locales, nada que descargar


def orden_pacman(argv: list[str]) -> Orden | None:
    sync = upgrade_op = sysupgrade = False
    needed = consulta = False
    extra: list[str] = []
    objetivos: list[str] = []
    i, solo_objetivos = 1, False
    while i < len(argv):
        arg = argv[i]
        i += 1
        if solo_objetivos or not arg.startswith("-"):
            objetivos.append(arg)
        elif arg == "--":
            solo_objetivos = True
        elif arg.startswith("--"):
            nombre = arg.split("=", 1)[0]
            if nombre == "--sync":
                sync = True
            elif nombre == "--upgrade":
                upgrade_op = True
            elif nombre == "--sysupgrade":
                sysupgrade = True
            elif nombre == "--needed":
                needed = True
            elif nombre in _PACMAN_CONSULTAS:
                consulta = True
            elif nombre in _PACMAN_VALOR and "=" not in arg:
                valor = argv[i] if i < len(argv) else ""
                i += 1
                if nombre in {"--config", "--dbpath", "--root", "--sysroot", "--arch", "--ignore", "--ignoregroup"}:
                    extra += [nombre, valor]
            elif nombre in {"--config", "--dbpath", "--root", "--sysroot", "--arch", "--ignore", "--ignoregroup"}:
                extra.append(arg)
        else:
            letras = arg[1:]
            sync |= "S" in letras
            upgrade_op |= "U" in letras
            sysupgrade |= sync and "u" in letras
            consulta |= sync and any(letra in letras for letra in "silgpc")
            if letras[-1:] in {"b", "r"}:
                i += 1
    if upgrade_op:
        return Orden(None, None, instalar_fijo=len(objetivos)) if objetivos else None
    if not sync or consulta or not (objetivos or sysupgrade):
        return None  # -Sy, -Ss, -Si…: nada que instalar
    plan = ["pacman", "-Sp", "--noconfirm", "--print-format", "%f %s"]
    plan += ["-u"] if sysupgrade else []
    plan += ["--needed"] if needed else []
    return Orden(plan + extra + ["--"] + objetivos, None)


def orden_apt(argv: list[str]) -> Orden | None:
    programa = Path(argv[0]).name if argv else ""
    operacion = None
    banderas: list[str] = []
    objetivos: list[str] = []
    i = 1
    while i < len(argv):
        arg = argv[i]
        i += 1
        if arg in _APT_VALOR:
            i += 1
        elif arg.startswith("-"):
            if arg.startswith("--") and "=" not in arg and arg not in {"--yes", "--assume-yes", "--quiet"}:
                banderas.append(arg)
        elif operacion is None:
            operacion = arg
        else:
            objetivos.append(arg)
    if operacion not in _APT_OPERACIONES:
        return None
    operacion = "dist-upgrade" if operacion == "full-upgrade" else operacion
    if programa == "apt" and operacion == "upgrade":
        banderas.append("--with-new-pkgs")
    base = ["apt-get", "-qq", "-y", *banderas, operacion, *objetivos]
    return Orden(base[:1] + ["--print-uris"] + base[1:], base[:1] + ["-s"] + base[1:])


# ------------------------------------------------------------ transacciones

def _ejecutar(orden: list[str]) -> str:
    entorno = dict(os.environ, LC_ALL="C", LANG="C")
    try:
        return subprocess.run(orden, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              timeout=90, env=entorno).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


@dataclass
class _Transaccion:
    pid: int
    titulo: str
    orden: Orden
    log_inicio: int
    rx_inicio: int
    plan: dict[str, int] | None = None
    a_instalar: int = 0
    instalados: int = 0
    instalando: bool = False
    leyendo_log: int = 0
    calculando: bool = False
    marca_plan: float = -1.0
    lock: threading.Lock = field(default_factory=threading.Lock)


@dataclass
class _Gestor:
    nombres: set[str]
    titulo: str
    log: Path
    caches: list[Path]
    proc: Path = Path("/proc")
    red: Path = Path("/proc/net/dev")
    _activas: dict[int, _Transaccion] = field(default_factory=dict)

    # Lo concreto de cada gestor.
    def _orden(self, argv: list[str]) -> Orden | None:  # pragma: no cover - abstracto
        raise NotImplementedError

    def _leer_plan(self, salida: str) -> dict[str, int]:  # pragma: no cover - abstracto
        raise NotImplementedError

    def _contar(self, salida: str) -> int:
        return 0

    def _marca_plan(self) -> float:
        """Algo que cambia cuando el plan puede haber cambiado (BD sincronizada)."""
        return 0.0

    def _linea_instalada(self, linea: str) -> bool:  # pragma: no cover - abstracto
        raise NotImplementedError

    def _empieza_instalacion(self, linea: str) -> bool:
        return self._linea_instalada(linea)

    def _calcular_plan(self, tx: _Transaccion, marca: float, en_hilo: bool = True) -> None:
        def trabajo() -> None:
            nuevo = self._leer_plan(_ejecutar(tx.orden.plan)) if tx.orden.plan else {}
            cuenta = self._contar(_ejecutar(tx.orden.contar)) if tx.orden.contar else len(nuevo)
            with tx.lock:
                anterior = tx.plan or {}
                # Un paquete ya descargado figura con tamaño 0: se conserva el
                # tamaño que tenía en el plan anterior.
                tx.plan = {f: max(t, anterior.get(f, 0)) for f, t in nuevo.items()}
                tx.a_instalar = cuenta or tx.a_instalar
                tx.marca_plan = marca
                tx.calculando = False

        tx.calculando = True
        if en_hilo:
            threading.Thread(target=trabajo, name="jugoo-descargas-plan", daemon=True).start()
        else:
            trabajo()

    def _tam_log(self) -> int:
        try:
            return self.log.stat().st_size
        except OSError:
            return 0

    def _leer_log(self, tx: _Transaccion) -> None:
        try:
            with self.log.open("rb") as archivo:
                archivo.seek(max(tx.leyendo_log, tx.log_inicio))
                datos = archivo.read()
        except OSError:
            return
        completo = datos.rsplit(b"\n", 1)[0] if b"\n" in datos else b""
        if not completo:
            return
        tx.leyendo_log = max(tx.leyendo_log, tx.log_inicio) + len(completo) + 1
        for linea in completo.decode(errors="replace").splitlines():
            if self._empieza_instalacion(linea):
                tx.instalando = True
            if self._linea_instalada(linea):
                tx.instalados += 1

    def _en_cache(self, archivo: str) -> bool:
        return any((cache / archivo).is_file() for cache in self.caches)

    def sondear(self, en_hilo: bool = True) -> list[Proceso]:
        vivos = {pid: argv for pid, argv in procesos_por_nombre(self.nombres, self.proc)}
        for pid in list(self._activas):
            if pid not in vivos:
                del self._activas[pid]
        procesos: list[Proceso] = []
        for pid, argv in vivos.items():
            tx = self._activas.get(pid)
            if tx is None:
                orden = self._orden(argv)
                if orden is None:
                    continue
                titulo = nombre_frontend(pid, self.titulo, self.proc)
                tx = _Transaccion(pid, titulo, orden, self._tam_log(), bytes_recibidos(self.red),
                                  a_instalar=orden.instalar_fijo)
                if not orden.plan:
                    tx.plan = {}
                self._activas[pid] = tx
            marca = self._marca_plan()
            if tx.orden.plan and not tx.calculando and marca != tx.marca_plan and not tx.instalando:
                self._calcular_plan(tx, marca, en_hilo)
            self._leer_log(tx)
            procesos.extend(self._procesos(tx))
        return procesos

    def _procesos(self, tx: _Transaccion) -> list[Proceso]:
        base = f"{self.titulo}:{tx.pid}"
        with tx.lock:
            plan = None if tx.plan is None else dict(tx.plan)
            a_instalar = tx.a_instalar
        salida = []
        if plan is None:
            salida.append(Proceso(base + ":descarga", f"{tx.titulo}: preparando", None))
        else:
            total = sum(plan.values())
            hechos = sum(t for f, t in plan.items() if t and self._en_cache(f))
            pendientes = total > 0 and hechos < total
            if pendientes and not tx.instalando:
                red = max(0, bytes_recibidos(self.red) - tx.rx_inicio)
                # La red cuenta también lo ajeno: nunca llega al 100 % sola.
                actual = min(max(hechos, red), hechos + (total - hechos) * 0.95)
                salida.append(Proceso(base + ":descarga", f"{tx.titulo}: descarga", actual / total))
        if tx.instalando or (plan is not None and a_instalar and not sum(plan.values())):
            progreso = min(1.0, tx.instalados / a_instalar) if a_instalar else None
            salida.append(Proceso(base + ":instalacion", f"{tx.titulo}: instalación", progreso))
        return salida


def _opciones_pacman(conf: Path) -> dict[str, list[str]]:
    opciones: dict[str, list[str]] = {}
    try:
        lineas = conf.read_text(errors="replace").splitlines()
    except OSError:
        return opciones
    seccion = ""
    for linea in lineas:
        linea = linea.split("#", 1)[0].strip()
        if linea.startswith("["):
            seccion = linea.strip("[]")
        elif seccion == "options" and "=" in linea:
            clave, valor = (parte.strip() for parte in linea.split("=", 1))
            opciones.setdefault(clave, []).extend(valor.split())
    return opciones


@dataclass
class Pacman(_Gestor):
    sincro: Path = Path("/var/lib/pacman/sync")

    @classmethod
    def desde_sistema(cls, conf: Path = Path("/etc/pacman.conf")) -> "Pacman":
        opciones = _opciones_pacman(conf)
        caches = [Path(c) for c in opciones.get("CacheDir", [])] or [Path("/var/cache/pacman/pkg")]
        log = Path((opciones.get("LogFile") or ["/var/log/pacman.log"])[0])
        db = Path((opciones.get("DBPath") or ["/var/lib/pacman/"])[0])
        return cls({"pacman"}, "pacman", log, caches, sincro=db / "sync")

    def _orden(self, argv: list[str]) -> Orden | None:
        return orden_pacman(argv)

    def _leer_plan(self, salida: str) -> dict[str, int]:
        plan = {}
        for linea in salida.splitlines():
            encontrado = _PLAN_PACMAN.match(linea.strip())
            if encontrado:
                plan[encontrado.group(1)] = int(encontrado.group(2))
        return plan

    def _marca_plan(self) -> float:
        try:
            return max((p.stat().st_mtime for p in self.sincro.glob("*.db")), default=0.0)
        except OSError:
            return 0.0

    def _empieza_instalacion(self, linea: str) -> bool:
        return "[ALPM] transaction started" in linea or self._linea_instalada(linea)

    def _linea_instalada(self, linea: str) -> bool:
        return bool(_PACMAN_INSTALADO.search(linea))


@dataclass
class Apt(_Gestor):
    @classmethod
    def desde_sistema(cls) -> "Apt":
        return cls({"apt", "apt-get"}, "apt", Path("/var/log/dpkg.log"), [Path("/var/cache/apt/archives")])

    def _orden(self, argv: list[str]) -> Orden | None:
        return orden_apt(argv)

    def _leer_plan(self, salida: str) -> dict[str, int]:
        plan = {}
        for linea in salida.splitlines():
            encontrado = _PLAN_APT.match(linea.strip())
            if encontrado:
                plan[encontrado.group(1)] = int(encontrado.group(2))
        return plan

    def _contar(self, salida: str) -> int:
        return sum(1 for linea in salida.splitlines() if linea.startswith("Inst "))

    def _empieza_instalacion(self, linea: str) -> bool:
        return " startup " in linea or self._linea_instalada(linea)

    def _linea_instalada(self, linea: str) -> bool:
        return bool(_DPKG_INSTALADO.search(linea))


def gestores_del_sistema() -> list[_Gestor]:
    gestores: list[_Gestor] = []
    if Path("/etc/pacman.conf").exists():
        gestores.append(Pacman.desde_sistema())
    if Path("/var/lib/dpkg").is_dir():
        gestores.append(Apt.desde_sistema())
    return gestores
