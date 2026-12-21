"""Perfiles de energía: /sys, D-Bus y pkexec son falsos; nunca se toca el equipo."""
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell.qt.bridge.protocol import BridgeError, Message, encode_message
from shell.qt.host import power as power_host
from shell.qt.host.power import QtPowerMenu
from shell.servicios.energia import perfil
from shell.servicios.energia.perfil import EstadoPerfil, PerfilesEnergia, estado_ppd, leer_cpufreq
from shell.servicios.sistema.battery import BatteryStatus

ROOT = Path(__file__).parents[2]
HELPER = ROOT / 'shell/helpers/jugoo-perfil-helper'
TODOS = ('power-saver', 'balanced', 'performance')


def load_helper():
    loader = importlib.machinery.SourceFileLoader('perfil_helper', str(HELPER))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader('perfil_helper', loader))
    loader.exec_module(module)
    return module


def policy(root, name='policy0', **files):
    folder = root / name
    folder.mkdir(parents=True)
    values = dict(scaling_available_governors='conservative ondemand userspace powersave performance schedutil',
                  scaling_governor='schedutil', scaling_max_freq='2800000', cpuinfo_max_freq='2800000',
                  cpuinfo_min_freq='800000') | files
    for key, value in values.items():
        (folder / key).write_text(value + '\n')
    return folder


HWP = dict(scaling_available_governors='performance powersave', scaling_governor='powersave',
           energy_performance_available_preferences='default performance balance_performance balance_power power',
           energy_performance_preference='balance_performance')


@pytest.mark.parametrize('files', [{}, HWP])
def test_helper_writes_what_the_reader_understands_on_every_core(tmp_path, monkeypatch, files):
    helper = load_helper()
    folders = [policy(tmp_path, f'policy{i}', **files) for i in range(2)]
    monkeypatch.setattr(helper, 'CPUFREQ', tmp_path)
    monkeypatch.setattr(helper.os, 'geteuid', lambda: 0)
    assert leer_cpufreq(tmp_path) == EstadoPerfil(TODOS, 'balanced')
    for profile in ('performance', 'power-saver', 'balanced', 'power-saver', 'performance'):
        assert helper.main(['helper', profile]) == 0
        assert leer_cpufreq(tmp_path).activo == profile
        for key in ('scaling_governor', 'scaling_max_freq'):
            assert len({(folder / key).read_text().strip() for folder in folders}) == 1
    # Nunca clavar la CPU al mínimo para «ahorrar».
    helper.main(['helper', 'power-saver'])
    if not files:
        assert (folders[0] / 'scaling_governor').read_text() == 'schedutil'
        assert (folders[0] / 'scaling_max_freq').read_text() == '1680000'


def test_helper_only_takes_the_three_profiles(tmp_path, monkeypatch, capsys):
    helper = load_helper()
    monkeypatch.setattr(helper, 'CPUFREQ', tmp_path)
    monkeypatch.setattr(helper.os, 'geteuid', lambda: 0)
    for argv in ([], ['turbo'], ['install-helper', '/tmp/x', '/tmp/y'], ['balanced', '--extra']):
        assert helper.main(['helper', *argv]) == 2
    assert helper.main(['helper', 'balanced']) == 1  # sin cpufreq
    # Va sin contraseña: no puede saber instalar nada.
    source = HELPER.read_text()
    assert source.startswith('#!/usr/bin/python3 -I\n') and not re.search(r'shutil|subprocess|copy', source)


def test_cpus_without_choices_offer_nothing(tmp_path):
    assert leer_cpufreq(tmp_path) == EstadoPerfil()
    policy(tmp_path, scaling_available_governors='performance', scaling_governor='performance')
    assert leer_cpufreq(tmp_path) == EstadoPerfil()


def test_placeholder_daemon_is_not_trusted():
    fake = {'ActiveProfile': 'balanced', 'Profiles': [{'Profile': 'balanced', 'PlatformDriver': 'placeholder', 'Driver': 'placeholder'}]}
    assert estado_ppd(fake) == EstadoPerfil()
    real = {'ActiveProfile': 'performance', 'Profiles': [
        {'Profile': name, 'CpuDriver': 'intel_pstate', 'PlatformDriver': 'placeholder'} for name in ('performance', 'balanced')]}
    assert estado_ppd(real) == EstadoPerfil(('balanced', 'performance'), 'performance')


class Demonio:
    def __init__(self, state=EstadoPerfil()):
        self.state, self.calls = state, []

    def leer(self):
        return self.state

    def poner(self, profile):
        self.calls.append(profile)
        self.state = EstadoPerfil(self.state.disponibles, profile)
        return ''


@pytest.fixture
def setup(tmp_path, monkeypatch):
    system = tmp_path / 'system'
    system.mkdir()
    monkeypatch.setattr(perfil, 'SYSTEM_HELPER', system / 'helper')
    monkeypatch.setattr(perfil, 'SYSTEM_POLICY', system / 'policy')
    helper = load_helper()
    monkeypatch.setattr(helper, 'CPUFREQ', tmp_path / 'cpufreq')
    monkeypatch.setattr(helper.os, 'geteuid', lambda: 0)
    policy(tmp_path / 'cpufreq')
    calls = []

    def pkexec(argv):
        calls.append(argv)
        if argv[0] == '/bin/sh':
            if pkexec.cancel:
                return subprocess.CompletedProcess(argv, 126, '', 'Request dismissed')
            return subprocess.run(argv, capture_output=True, text=True)
        code = helper.main(argv)
        return subprocess.CompletedProcess(argv, code, json.dumps({'ok': code == 0, 'message': ''}), '')
    pkexec.cancel = False

    def make(demonio=None):
        return PerfilesEnergia(demonio=demonio or Demonio(), pkexec=pkexec, cpufreq=tmp_path / 'cpufreq',
                               path=tmp_path / 'data/perfil.json', run_async=lambda work: work())
    return SimpleNamespace(make=make, calls=calls, pkexec=pkexec, cpufreq=tmp_path / 'cpufreq')


def test_first_change_installs_once_and_later_ones_do_not_ask(setup):
    service, done = setup.make(), []
    service.start()
    assert service.estado.activo == 'balanced' and service.pide_contrasena and setup.calls == []
    assert service.cambiar('performance', done.append)
    assert service.estado.activo == 'performance' and not service.pide_contrasena
    assert perfil.SYSTEM_HELPER.stat().st_mode & 0o777 == 0o755 and perfil.SYSTEM_POLICY.stat().st_mode & 0o777 == 0o644
    service.cambiar('power-saver', done.append)
    assert [call[0] == '/bin/sh' for call in setup.calls] == [True, False, False] and done == ['', '']


def test_cancelled_password_changes_nothing(setup):
    service, done = setup.make(), []
    service.start()
    setup.pkexec.cancel = True
    service.cambiar('performance', done.append)
    assert 'contraseña' in done[0] and service.estado.activo == 'balanced' and not service.ocupado
    assert len(setup.calls) == 1


def test_choice_returns_after_a_reboot_without_ever_asking(setup):
    service = setup.make()
    service.start()
    service.cambiar('performance')
    (setup.cpufreq / 'policy0/scaling_governor').write_text('schedutil')  # reinicio
    again = setup.make()
    again.start()
    assert again.estado.activo == 'performance'
    perfil.SYSTEM_HELPER.unlink()
    (setup.cpufreq / 'policy0/scaling_governor').write_text('schedutil')
    setup.calls.clear()
    third = setup.make()
    third.start()
    assert setup.calls == [] and third.estado.activo == 'balanced'


def test_working_daemon_needs_no_helper(setup):
    demonio = Demonio(EstadoPerfil(TODOS, 'balanced'))
    service = setup.make(demonio)
    service.start()
    assert not service.pide_contrasena and service.cambiar('power-saver')
    assert demonio.calls == ['power-saver'] and setup.calls == [] and service.estado.activo == 'power-saver'
    assert not service.cambiar('turbo')


# ── Panel ────────────────────────────────────────────────────────────────────
@pytest.fixture
def panel(setup, monkeypatch):
    monkeypatch.setattr(power_host, 'read_battery', lambda: BatteryStatus(46, 'Discharging', False, 81, 63))
    host = SimpleNamespace(_show_generation=3, is_visible=True, current_view='power', hide=Mock(),
                           _server=SimpleNamespace(broadcast=Mock()), _dispatch_main=lambda work: work())
    menu = QtPowerMenu(host, Mock())
    menu.profiles, menu.notify = setup.make(), Mock()
    menu.profiles.start()
    return menu


def test_panel_shows_battery_health_and_profiles(panel):
    energy = panel.snapshot()['energy']
    assert (energy['title'], energy['detail'], energy['health']) == ('46 % · Descargando', 'Quedan unos 1 h 20 min', '63 %')
    assert [(row['id'], row['active']) for row in energy['profiles']] == [('power-saver', False), ('balanced', True), ('performance', False)]
    assert energy['needs_password']


def test_desktop_shows_infinity_unless_the_supply_reports_health(panel, monkeypatch):
    monkeypatch.setattr(power_host, 'read_battery', lambda: None)
    monkeypatch.setattr(power_host, 'read_supply_health', lambda: None)
    assert panel.energy()['health'] == '∞' and len(panel.energy()['profiles']) == 3
    monkeypatch.setattr(power_host, 'read_supply_health', lambda: 'buena')
    assert panel.energy()['health'] == 'buena'


def test_panel_steps_aside_only_for_the_password(panel):
    event = dict(kind='profile', action='performance', session=3)
    assert panel.handle(event)['ok']
    panel.host.hide.assert_called_once_with(animate=False)
    assert 'Rendimiento' in panel.notify.call_args.args[0]
    panel.host.hide.reset_mock(); panel.notify.reset_mock()
    assert panel.handle(dict(event, action='balanced'))['ok']
    panel.host.hide.assert_not_called(); panel.notify.assert_not_called()
    assert not panel.handle(dict(event, session=1))['ok']


def test_refresh_only_publishes_changes_while_open(panel, monkeypatch):
    panel.publish()
    panel.refresh()
    assert panel.host._server.broadcast.call_count == 1
    monkeypatch.setattr(power_host, 'read_battery', lambda: BatteryStatus(45, 'Discharging', False))
    panel.refresh()
    assert panel.host._server.broadcast.call_count == 2
    panel.host.is_visible = False
    panel._source = 9
    assert panel._tick() is False and panel._source == 0


def test_protocol_rejects_unknown_profiles():
    encode_message(Message(op='power.event', payload=dict(kind='profile', action='balanced', session=1)))
    for action in ('turbo', 'shutdown', None):
        with pytest.raises(BridgeError):
            encode_message(Message(op='power.event', payload=dict(kind='profile', action=action, session=1)))


def test_forced_profiles_are_not_remembered_and_never_prompt(setup):
    service = setup.make()
    service.start()
    assert not service.forzar('performance') and setup.calls == []
    service.cambiar('power-saver')
    assert service.forzar('performance') and service.estado.activo == 'performance'
    assert service.elegido == 'power-saver' and setup.make().elegido == 'power-saver'
