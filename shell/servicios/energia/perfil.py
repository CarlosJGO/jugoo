"""Perfil de energía: ahorro, equilibrado o rendimiento.

Primero power-profiles-daemon (o tuned-ppd) por D-Bus, si de verdad controla el
equipo: en CPUs que no conoce ofrece perfiles «placeholder» que no hacen nada. En
esas se cambia cpufreq con ``shell/helpers/jugoo-perfil-helper``, que pide la
contraseña una sola vez, al instalarse.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import threading
from typing import Callable

from ...identity import project_root
from ...runtime_paths import power_profile_path
from ..sddm.service import _default_pkexec, _parse_helper_json

AHORRO, EQUILIBRADO, RENDIMIENTO = 'power-saver', 'balanced', 'performance'
PERFILES = ((AHORRO, 'Ahorro'), (EQUILIBRADO, 'Equilibrado'), (RENDIMIENTO, 'Rendimiento'))
CPUFREQ = Path('/sys/devices/system/cpu/cpufreq')
SYSTEM_HELPER = Path('/usr/lib/jugoo/jugoo-perfil-helper')
SYSTEM_POLICY = Path('/usr/share/polkit-1/actions/com.jugoo.perfil.policy')
_INSTALL = 'install -Dm755 -- "$1" "$2" && install -Dm644 -- "$3" "$4"'
_DYNAMIC_GOVERNORS = {'schedutil', 'ondemand', 'conservative'}
_BUSES = (('org.freedesktop.UPower.PowerProfiles', '/org/freedesktop/UPower/PowerProfiles'),
          ('net.hadess.PowerProfiles', '/net/hadess/PowerProfiles'))
_DBUS_TIMEOUT_MS = 3000


@dataclass(frozen=True)
class EstadoPerfil:
    disponibles: tuple[str, ...] = ()
    activo: str = ''


def _read(path: Path) -> str:
    try:
        return path.read_text().strip()
    except OSError:
        return ''


def leer_cpufreq(root: Path = CPUFREQ) -> EstadoPerfil:
    policy = root / 'policy0'
    governors = set(_read(policy / 'scaling_available_governors').split())
    governor = _read(policy / 'scaling_governor')
    if _read(policy / 'energy_performance_available_preferences'):
        preference = _read(policy / 'energy_performance_preference')
        active = (RENDIMIENTO if 'performance' in (governor, preference)
                  else AHORRO if preference in ('power', 'balance_power') else EQUILIBRADO)
        return EstadoPerfil((AHORRO, EQUILIBRADO, RENDIMIENTO), active)
    available = (AHORRO, EQUILIBRADO) if governors & _DYNAMIC_GOVERNORS else ()
    if 'performance' in governors:
        available += (RENDIMIENTO,)
    if len(available) < 2:
        return EstadoPerfil()
    if governor == 'performance':
        return EstadoPerfil(available, RENDIMIENTO)
    try:
        capped = int(_read(policy / 'scaling_max_freq')) < 0.9 * int(_read(policy / 'cpuinfo_max_freq'))
    except ValueError:
        capped = False
    return EstadoPerfil(available, AHORRO if capped else EQUILIBRADO)


def estado_ppd(properties: dict) -> EstadoPerfil:
    """Estado del demonio, o vacío si sus perfiles no cambian nada en este equipo."""
    names, real = set(), False
    for profile in properties.get('Profiles') or ():
        names.add(profile.get('Profile'))
        real |= any(profile.get(key, 'placeholder') != 'placeholder' for key in ('Driver', 'CpuDriver', 'PlatformDriver'))
    if not real:
        return EstadoPerfil()
    return EstadoPerfil(tuple(name for name, _ in PERFILES if name in names), str(properties.get('ActiveProfile') or ''))


class _Demonio:
    """power-profiles-daemon por D-Bus. Llamadas bloqueantes: nunca en el hilo principal."""

    def __init__(self) -> None:
        self._target: tuple[str, str] | None = None

    def _call(self, name: str, path: str, method: str, signature: str, *args):
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        return bus.call_sync(name, path, 'org.freedesktop.DBus.Properties', method, GLib.Variant(signature, args),
                             None, Gio.DBusCallFlags.NONE, _DBUS_TIMEOUT_MS, None).unpack()

    def leer(self) -> EstadoPerfil:
        from gi.repository import GLib
        for name, path in (self._target,) if self._target else _BUSES:
            try:
                state = estado_ppd(self._call(name, path, 'GetAll', '(s)', name)[0])
            except GLib.Error:
                continue
            self._target = name, path
            return state
        return EstadoPerfil()

    def poner(self, profile: str) -> str:
        from gi.repository import GLib
        name, path = self._target
        try:
            self._call(name, path, 'Set', '(ssv)', name, 'ActiveProfile', GLib.Variant('s', profile))
        except GLib.Error as error:
            return error.message
        return ''


def _thread(work: Callable[[], None]) -> None:
    threading.Thread(target=work, name='jugoo-perfil', daemon=True).start()


class PerfilesEnergia:
    """``on_change()`` y ``on_done(error)`` llegan desde otro hilo."""

    def __init__(self, *, on_change: Callable[[], None] = lambda: None, demonio=None, pkexec=_default_pkexec,
                 cpufreq: Path = CPUFREQ, path: Path | None = None, run_async=_thread) -> None:
        self._on_change, self._demonio, self._pkexec = on_change, demonio or _Demonio(), pkexec
        self._cpufreq, self._path, self._run_async = cpufreq, path or power_profile_path(), run_async
        root = project_root()
        self._sources = (root / 'shell/helpers/jugoo-perfil-helper', root / 'packaging/polkit/com.jugoo.perfil.policy')
        self._lock = threading.Lock()
        self._por_demonio = False
        self._ultimo: str | None = None
        self.estado = EstadoPerfil()
        self.ocupado = False

    @property
    def pide_contrasena(self) -> bool:
        return bool(self.estado.disponibles) and not self._por_demonio and not self._helper_listo()

    def start(self) -> None:
        """Lee el estado y repone el perfil elegido: cpufreq lo olvida al apagar."""
        def work() -> None:
            self._leer()
            chosen = self.elegido
            if (not self._por_demonio and chosen in self.estado.disponibles and chosen != self.estado.activo
                    and self._helper_listo()):  # al arrancar nunca se pide la contraseña
                error = self._aplicar(chosen)
                if error:
                    print(f'shell: energía: no pude reponer el perfil: {error}')
                self._leer()
            self._on_change()
        self._run_async(work)

    def actualizar(self) -> None:
        """Relee por si otro programa cambió el perfil."""
        def work() -> None:
            before = self.estado
            self._leer()
            if self.estado != before:
                self._on_change()
        self._run_async(work)

    @property
    def elegido(self) -> str:
        """El último que eligió el usuario, no el que pueda haber puesto el automático."""
        if self._ultimo is None:
            self._ultimo = self._elegido()
        return self._ultimo

    def forzar(self, profile: str, on_done: Callable[[str], None] = lambda _error: None) -> bool:
        """Cambio automático: ni se recuerda ni pide nunca la contraseña."""
        return not self.pide_contrasena and self.cambiar(profile, on_done, guardar=False)

    def cambiar(self, profile: str, on_done: Callable[[str], None] = lambda _error: None, *, guardar: bool = True) -> bool:
        if profile not in self.estado.disponibles:
            return False
        with self._lock:
            if self.ocupado:
                return False
            self.ocupado = True

        def work() -> None:
            try:
                error = self._aplicar(profile)
                if not error and guardar:
                    self._guardar(profile)
                self._leer()
            except Exception as failure:  # noqa: BLE001 - el panel no puede quedarse ocupado
                error = str(failure)
            self.ocupado = False
            self._on_change()
            on_done(error)
        self._run_async(work)
        return True

    def _leer(self) -> None:
        state = self._demonio.leer()
        self._por_demonio = bool(state.disponibles)
        self.estado = state if self._por_demonio else leer_cpufreq(self._cpufreq)

    def _aplicar(self, profile: str) -> str:
        if self._por_demonio:
            return self._demonio.poner(profile)
        if not self._helper_listo():
            helper, policy = map(str, self._sources)
            result = self._pkexec(['/bin/sh', '-c', _INSTALL, 'sh', helper, str(SYSTEM_HELPER), policy, str(SYSTEM_POLICY)])
            if result.returncode != 0:
                return 'No se instaló el ayudante de energía: se canceló o falló la contraseña.'
        result = self._pkexec([str(SYSTEM_HELPER), profile])
        payload = _parse_helper_json(result.stdout)
        if payload and payload.get('ok'):
            return ''
        return str((payload or {}).get('message') or result.stderr.strip() or 'El sistema no permitió cambiar el perfil.')

    def _helper_listo(self) -> bool:
        try:
            return all(source.read_bytes() == target.read_bytes()
                       for source, target in zip(self._sources, (SYSTEM_HELPER, SYSTEM_POLICY)))
        except OSError:
            return False

    def _elegido(self) -> str:
        try:
            return str(json.loads(self._path.read_text())['perfil'])
        except (OSError, ValueError, KeyError, TypeError):
            return ''

    def _guardar(self, profile: str) -> None:
        self._ultimo = profile
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps({'perfil': profile}))
        except OSError as error:
            print(f'shell: energía: no pude guardar el perfil: {error}')
