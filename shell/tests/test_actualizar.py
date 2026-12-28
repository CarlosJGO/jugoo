"""«Actualizar» en el menú del gato: qué orden se ejecuta y en qué terminal. Nunca actualiza de verdad."""
import os
import pty
import shutil
import subprocess
import time
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from shell.app import ShellApplication
from shell.servicios.sistema.actualizar import SCRIPT, Actualizador, orden_terminal


@pytest.fixture
def sistema(tmp_path):
    """PATH cerrado: solo lo básico y los gestores falsos que pida cada prueba."""
    bin_dir, home = tmp_path / 'bin', tmp_path / 'home'
    bin_dir.mkdir()
    (home / '.config/fish/functions').mkdir(parents=True)
    for name in ('sh', 'id', 'cut', 'getent', 'bash', 'fish'):
        if shutil.which(name):
            (bin_dir / name).symlink_to(shutil.which(name))

    def falso(name, code=0):
        path = bin_dir / name
        path.write_text(f'#!/bin/sh\necho "EJECUTADO {name} $*"\nexit {code}\n')
        path.chmod(0o755)

    def ejecutar(shell='/bin/sh'):
        env = {'PATH': str(bin_dir), 'HOME': str(home), 'XDG_CONFIG_HOME': str(home / '.config'),
               'JUGOO_SHELL': shell, 'TERM': 'xterm', 'LANG': 'C.UTF-8'}
        pid, fd = pty.fork()  # una terminal de verdad: fish y bash cambian el grupo en primer plano
        if pid == 0:
            os.execve(SCRIPT, [str(SCRIPT)], env)
        out, sent, limit = b'', False, time.monotonic() + 15
        while time.monotonic() < limit:
            try:
                out += os.read(fd, 4096)
            except OSError:
                break
            if not sent and b'Pulsa Enter' in out:
                sent = True
                os.write(fd, b'\n')
        _, status = os.waitpid(pid, 0)
        os.close(fd)
        assert sent, out
        return out.decode(errors='replace'), os.waitstatus_to_exitcode(status)
    return NS(falso=falso, ejecutar=ejecutar, home=home)


def test_order_is_yay_then_pacman_then_apt(sistema):
    text, code = sistema.ejecutar()
    assert 'No sé actualizar' in text and code == 1
    sistema.falso('sudo')
    sistema.falso('apt')
    text, code = sistema.ejecutar()
    assert 'EJECUTADO sudo apt update' in text and 'EJECUTADO sudo apt upgrade' in text and code == 0
    sistema.falso('pacman')
    assert 'EJECUTADO sudo pacman -Syu' in sistema.ejecutar()[0]
    sistema.falso('yay')
    text, _ = sistema.ejecutar()
    assert 'EJECUTADO yay -Syu' in text and 'sudo' not in text and 'Actualización terminada' in text


@pytest.mark.skipif(not shutil.which('fish'), reason='sin fish')
def test_fish_function_wins(sistema):
    sistema.falso('yay')
    (sistema.home / '.config/fish/functions/act.fish').write_text('function act\n echo MI FUNCION; read -P "seguir? " x </dev/null\nend\n')
    text, _ = sistema.ejecutar(shutil.which('fish'))
    assert 'MI FUNCION' in text and 'EJECUTADO yay' not in text


def test_bash_function_and_alias_win(sistema):
    sistema.falso('yay')
    for line in ('act() { echo MI FUNCION; }', "alias act='echo MI FUNCION'"):
        (sistema.home / '.bashrc').write_text(line + '\n')
        text, _ = sistema.ejecutar('/bin/bash')
        assert 'MI FUNCION' in text and 'EJECUTADO yay' not in text


@pytest.mark.parametrize('shell', ['bash', 'fish'])
def test_a_program_called_act_is_not_yours(sistema, shell):
    if not shutil.which(shell):
        pytest.skip(shell)
    sistema.falso('act')
    sistema.falso('yay')
    text, _ = sistema.ejecutar(shutil.which(shell))
    assert 'EJECUTADO yay -Syu' in text and 'EJECUTADO act' not in text


def test_failure_is_said(sistema):
    sistema.falso('yay', 3)
    text, code = sistema.ejecutar()
    assert 'no terminó bien (código 3)' in text and code == 3


def test_terminal_choice(monkeypatch):
    monkeypatch.delenv('TERMINAL', raising=False)
    assert orden_terminal({'kitty': 'x', 'foot': 'x'}.get) == ['kitty', str(SCRIPT)]
    assert orden_terminal({'gnome-terminal': 'x'}.get) == ['gnome-terminal', '--wait', '--', str(SCRIPT)]
    assert orden_terminal({}.get) is None
    monkeypatch.setenv('TERMINAL', '/usr/bin/alacritty')
    assert orden_terminal({'kitty': 'x', 'alacritty': 'x'}.get)[0] == 'alacritty'


def test_one_terminal_at_a_time():
    process = Mock(pid=77, poll=Mock(return_value=None))
    popen, focus, notify = Mock(return_value=process), Mock(), Mock()
    updater = Actualizador(focus, notify, orden=lambda: ['kitty', 'x'], popen=popen)
    updater.lanzar()
    updater.lanzar()
    popen.assert_called_once()
    focus.assert_called_once_with(77)
    process.poll.return_value = 0
    updater.lanzar()
    assert popen.call_count == 2 and not notify.called


def test_missing_terminal_is_notified():
    notify = Mock()
    Actualizador(Mock(), notify, orden=lambda: None).lanzar()
    Actualizador(Mock(), notify, orden=lambda: ['x'], popen=Mock(side_effect=OSError('nada'))).lanzar()
    assert notify.call_count == 2


def test_focus_finds_the_terminal_window_by_pid():
    window = NS(pid=77, address='0xabc')
    shell = NS(event_bus=Mock(), hyprland=NS(snapshot=NS(workspaces=(NS(windows=(NS(pid=1, address='0x1'), window)),))))
    ShellApplication._focus_process(shell, 77)
    shell.event_bus.emit.assert_called_once_with('window_focus_requested', '0xabc')
