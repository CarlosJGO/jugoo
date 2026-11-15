"""Exercise UFW setup without modifying the host firewall."""

from pathlib import Path
import runpy
import subprocess
from unittest import mock


HELPER = runpy.run_path(str(Path(__file__).resolve().parents[2] / "packaging/network/jugoo-hotspot-firewall"))
ARGV = ["jugoo-hotspot-firewall", "--interface", "wlan0", "--upstream", "enp42s0"]


def test_active_ufw_limits_rules_to_ap_and_ipv4() -> None:
    with mock.patch("sys.argv", ARGV), mock.patch("pathlib.Path.exists", return_value=True), mock.patch(
        "shutil.which", return_value="/usr/bin/ufw",
    ), mock.patch("os.geteuid", return_value=0), mock.patch(
        "subprocess.run", return_value=subprocess.CompletedProcess([], 0, "Status: active\n"),
    ) as run:
        assert HELPER["main"]() == 0
    commands = [call.args[0] for call in run.call_args_list[1:]]
    assert len(commands) == 4
    assert all("wlan0" in command and "0.0.0.0/0" in command for command in commands)
    assert [command[-1] for command in commands[:3]] == ["67", "53", "53"]
    assert "enp42s0" in commands[3]
    assert not any("enable" in command or "disable" in command or "reset" in command for command in commands)


def test_inactive_ufw_is_left_unchanged() -> None:
    with mock.patch("sys.argv", ARGV), mock.patch("pathlib.Path.exists", return_value=True), mock.patch(
        "shutil.which", return_value="/usr/bin/ufw",
    ), mock.patch("os.geteuid", return_value=0), mock.patch(
        "subprocess.run", return_value=subprocess.CompletedProcess([], 0, "Status: inactive\n"),
    ) as run:
        assert HELPER["main"]() == 0
    assert run.call_count == 1


def test_dry_run_never_runs_ufw() -> None:
    with mock.patch("sys.argv", [*ARGV, "--dry-run"]), mock.patch("pathlib.Path.exists", return_value=True), mock.patch(
        "shutil.which", return_value="/usr/bin/ufw",
    ), mock.patch("subprocess.run") as run:
        assert HELPER["main"]() == 0
    run.assert_not_called()


def test_invalid_interface_is_rejected_before_running_commands() -> None:
    with mock.patch("sys.argv", ["helper", "--interface", "../wlan0", "--upstream", "enp42s0"]), mock.patch(
        "subprocess.run",
    ) as run:
        try:
            HELPER["main"]()
        except SystemExit as exc:
            assert exc.code == 2
        else:
            raise AssertionError("Invalid interface accepted")
    run.assert_not_called()
