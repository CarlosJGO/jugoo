"""Modo juego y perfil automático con reloj, CPU, batería y perfiles simulados."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell import config
from shell.eventbus import EventBus
from shell.qt.bridge.protocol import BridgeError, Message, encode_message
from shell.qt.host import power as power_host
from shell.qt.host.power import QtPowerMenu
from shell.servicios.energia import automatico
from shell.servicios.energia.automatico import PerfilAutomatico, UsoCpu
from shell.servicios.energia.perfil import EstadoPerfil
from shell.servicios.sistema.battery import BatteryStatus

AHORRO, EQUILIBRADO, RENDIMIENTO = TODOS = ('power-saver', 'balanced', 'performance')


class Perfiles:
    def __init__(self):
        self.estado, self.elegido = EstadoPerfil(TODOS, EQUILIBRADO), EQUILIBRADO
        self.pide_contrasena, self.error, self.puestos, self.ocupado = False, '', [], False

    def forzar(self, profile, on_done):
        self.puestos.append(profile)
        if not self.error:
            self.estado = EstadoPerfil(TODOS, profile)
        on_done(self.error)
        return True

    def cambiar(self, profile, on_done=lambda _error: None):
        self.elegido, self.estado = profile, EstadoPerfil(TODOS, profile)
        on_done('')
        return True


class Escena:
    def __init__(self, monkeypatch, *, auto=False, juego=True):
        monkeypatch.setattr(config, 'POWER_AUTO_ENABLED', auto)
        monkeypatch.setattr(config, 'POWER_GAME_MODE_ENABLED', juego)
        self.glib = SimpleNamespace(idle_add=lambda fn, *a: fn(*a), source_remove=lambda _id: None,
                                    timeout_add_seconds=Mock(return_value=1), timeout_add=lambda _ms, fn: fn() and 0 or 0)
        monkeypatch.setattr(automatico, 'GLib', self.glib)
        self.now, self.uso, self.bateria = 1000.0, 20.0, None
        self.bus, self.perfiles = EventBus(), Perfiles()
        self.hypr = SimpleNamespace(snapshot=None, visible_workspace_names=frozenset())

        def ajustar(key, value):
            monkeypatch.setattr(config, 'POWER_AUTO_ENABLED' if key == automatico.AJUSTE_AUTO else 'POWER_GAME_MODE_ENABLED', value)
            self.bus.emit('settings_changed', {'key': key, 'value': value})
        self.ajustar = ajustar
        self.auto = PerfilAutomatico(self.bus, self.perfiles, self.hypr, ajustar, leer_uso=lambda: self.uso,
                                     leer_bateria=lambda: self.bateria, clock=lambda: self.now)
        self.escritorio(0, 'uno', emit=False)
        self.auto.start()

    def escritorio(self, juegos, *visibles, emit=True):
        self.hypr.snapshot = SimpleNamespace(workspaces=(
            SimpleNamespace(name='1', windows=('x',)), SimpleNamespace(name='gaming', windows=('j',) * juegos)))
        self.hypr.visible_workspace_names = frozenset(visibles)
        if emit:
            self.bus.emit('workspace_changed', None)
        return self.perfiles.estado.activo

    def pasar(self, segundos, uso=None):
        self.uso = self.uso if uso is None else uso
        for _ in range(segundos // 5):
            self.now += 5
            self.auto._tick()
        return self.perfiles.estado.activo


def test_game_mode_follows_the_gaming_workspace(monkeypatch):
    s = Escena(monkeypatch)
    assert s.escritorio(0, 'gaming') == EQUILIBRADO  # vacío
    assert s.escritorio(1, 'gaming') == RENDIMIENTO and s.auto.motivo == 'Juego abierto'
    assert s.escritorio(1, '2') == RENDIMIENTO  # un vistazo a otro workspace no cambia nada
    assert s.pasar(5) == EQUILIBRADO
    assert s.escritorio(1, '2', 'gaming') == RENDIMIENTO  # visible en el otro monitor
    assert s.escritorio(0, 'gaming') == EQUILIBRADO  # al cerrarlo, sin espera
    assert s.perfiles.puestos == [RENDIMIENTO, EQUILIBRADO, RENDIMIENTO, EQUILIBRADO]
    assert s.auto._tick() is False  # sin juego ni automático no queda nada en marcha


def test_after_the_game_your_profile_comes_back(monkeypatch):
    s = Escena(monkeypatch)
    s.perfiles.cambiar(AHORRO)
    assert s.escritorio(1, 'gaming') == RENDIMIENTO
    assert s.escritorio(0, '1') == AHORRO and s.perfiles.elegido == AHORRO


def test_restart_in_the_middle_of_a_game_still_goes_back(monkeypatch):
    s = Escena(monkeypatch)
    s.perfiles.estado = EstadoPerfil(TODOS, RENDIMIENTO)  # lo dejó puesto el Jugoo anterior
    s.escritorio(1, 'gaming')
    assert s.perfiles.puestos == []
    assert s.escritorio(0, '1') == EQUILIBRADO


def test_profiles_changed_by_other_programs_are_left_alone(monkeypatch):
    s = Escena(monkeypatch)
    s.perfiles.estado = EstadoPerfil(TODOS, AHORRO)
    assert s.escritorio(0, '3') == AHORRO and s.perfiles.puestos == []


def test_manual_choice_wins_until_the_game_closes(monkeypatch):
    s = Escena(monkeypatch, auto=True)
    s.escritorio(1, 'gaming')
    s.auto.a_mano()
    s.perfiles.cambiar(AHORRO)
    assert not s.auto.activado and s.auto.motivo == ''
    assert s.escritorio(1, '2') == AHORRO and s.escritorio(1, 'gaming') == AHORRO and s.pasar(60) == AHORRO
    s.escritorio(0, '1')
    assert s.escritorio(1, 'gaming') == RENDIMIENTO


def test_game_mode_can_be_disabled(monkeypatch):
    s = Escena(monkeypatch, juego=False)
    assert s.escritorio(1, 'gaming') == EQUILIBRADO
    s.ajustar(automatico.AJUSTE_JUEGO, True)
    assert s.perfiles.estado.activo == RENDIMIENTO
    s.ajustar(automatico.AJUSTE_JUEGO, False)
    assert s.perfiles.estado.activo == EQUILIBRADO


def test_game_features_off_means_no_game_mode(monkeypatch):
    s = Escena(monkeypatch)
    monkeypatch.setattr(config, 'GAMING_FEATURES_ENABLED', False)
    assert s.escritorio(1, 'gaming') == EQUILIBRADO
    monkeypatch.setattr(config, 'GAMING_FEATURES_ENABLED', True)
    s.bus.emit('settings_changed', {'key': automatico.AJUSTE_FUNCIONES_JUEGO, 'value': True})
    assert s.perfiles.estado.activo == RENDIMIENTO


def test_auto_needs_sustained_load_and_sustained_calm(monkeypatch):
    s = Escena(monkeypatch, auto=True)
    assert s.pasar(60, uso=40) == EQUILIBRADO  # un vídeo
    assert s.pasar(10, uso=95) == EQUILIBRADO  # un pico
    assert s.pasar(5, uso=30) == EQUILIBRADO
    assert s.pasar(30, uso=95) == RENDIMIENTO and s.auto.motivo == 'Mucha carga'
    assert s.pasar(120, uso=60) == RENDIMIENTO  # entre umbrales no se mueve
    s.pasar(60, uso=95)
    assert s.pasar(10, uso=20) == RENDIMIENTO  # una pausa corta
    for uso in (43, 47, 53, 41, 44, 47, 43, 42):  # calma con altibajos
        s.pasar(5, uso=uso)
    assert s.perfiles.estado.activo == EQUILIBRADO
    assert s.perfiles.puestos == [RENDIMIENTO, EQUILIBRADO]


def test_low_battery_saves_unless_you_are_playing(monkeypatch):
    s = Escena(monkeypatch, auto=True)
    s.bateria = BatteryStatus(18, 'Discharging', False)
    assert s.pasar(30, uso=95) == AHORRO and s.auto.motivo == 'Batería baja'
    assert s.escritorio(1, 'gaming') == RENDIMIENTO
    s.escritorio(0, '1')
    s.bateria = BatteryStatus(18, 'Charging', True)
    assert s.pasar(5, uso=20) != AHORRO


def test_turning_auto_off_returns_your_profile(monkeypatch):
    s = Escena(monkeypatch, auto=True)
    s.pasar(30, uso=95)
    s.auto.activar(False)
    assert s.perfiles.estado.activo == EQUILIBRADO and s.auto.motivo == ''


def test_never_asks_for_the_password_and_does_not_insist_on_errors(monkeypatch):
    s = Escena(monkeypatch)
    s.perfiles.pide_contrasena = True
    s.escritorio(1, 'gaming')
    assert s.perfiles.puestos == []
    s.perfiles.pide_contrasena, s.perfiles.error = False, 'no se puede'
    s.pasar(60)
    assert s.perfiles.puestos == [RENDIMIENTO]


def test_cpu_use_is_relative_to_the_top_speed(tmp_path):
    stat, policy = tmp_path / 'stat', tmp_path / 'cpufreq/policy0'
    policy.mkdir(parents=True)
    (policy / 'cpuinfo_max_freq').write_text('2800000')
    (policy / 'scaling_cur_freq').write_text('1400000')
    uso = UsoCpu(stat, tmp_path / 'cpufreq')
    assert uso() is None  # sin fichero
    stat.write_text('cpu 100 0 0 100 0 0 0 0 0 0\n')
    assert uso() is None
    stat.write_text('cpu 180 0 0 120 0 0 0 0 0 0\n')  # 80 % ocupada a media velocidad
    assert round(uso()) == 40
    (policy / 'scaling_cur_freq').write_text('2800000')
    stat.write_text('cpu 260 0 0 140 0 0 0 0 0 0\n')
    assert round(uso()) == 80


# ── Panel ────────────────────────────────────────────────────────────────────
@pytest.fixture
def panel(monkeypatch):
    monkeypatch.setattr(power_host, 'read_battery', lambda: None)
    s = Escena(monkeypatch, auto=True)
    host = SimpleNamespace(_show_generation=3, is_visible=True, current_view='power', hide=Mock(),
                           _server=SimpleNamespace(broadcast=Mock()), _dispatch_main=lambda work: work())
    menu = QtPowerMenu(host, Mock())
    menu.profiles, menu.auto = s.perfiles, s.auto
    return SimpleNamespace(menu=menu, escena=s)


def test_panel_switch_and_manual_profile(panel):
    menu, s = panel.menu, panel.escena
    assert menu.energy()['auto'] == {'enabled': True, 'reason': 'Carga normal'}
    assert menu.handle(dict(kind='profile', action='power-saver', session=3))['ok']
    assert s.perfiles.elegido == AHORRO and not menu.energy()['auto']['enabled']
    s.escritorio(1, 'gaming')
    assert 'Juego abierto' in menu.energy()['auto']['reason']
    assert menu.handle(dict(kind='auto', action='on', session=3))['ok']
    assert menu.energy()['auto']['enabled']


def test_enabling_auto_installs_the_helper_if_missing(panel):
    panel.escena.perfiles.pide_contrasena = True
    panel.menu.handle(dict(kind='auto', action='on', session=3))
    panel.menu.host.hide.assert_called_once_with(animate=False)
    assert panel.menu.energy()['auto']['enabled'] and panel.escena.perfiles.elegido == EQUILIBRADO


def test_protocol_accepts_only_on_and_off():
    encode_message(Message(op='power.event', payload=dict(kind='auto', action='on', session=1)))
    with pytest.raises(BridgeError):
        encode_message(Message(op='power.event', payload=dict(kind='auto', action='quizas', session=1)))
