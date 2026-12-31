from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import os
import subprocess
import time

from shell.models import (
    TASK_REPEAT_DAILY,
    TASK_REPEAT_NONE,
    TASK_STATUS_COMPLETED,
    ActiveWindow,
    TaskRecord,
    TaskSnapshot,
)
from shell.servicios.sistema.system import ComputeResources
from shell.servicios.tareas.proveedor import LocalTaskProvider
from shell.servicios.tareas.store import save_tasks
from shell.servicios.tareas.vigilancia.config import WatcherConfig
from shell.servicios.tareas.vigilancia.contexto import is_distraction_window
from shell.servicios.tareas.vigilancia.estado import ReminderState
from shell.servicios.tareas.vigilancia.ia import (
    LocalTextGenerator,
    validate_ai_output,
    _kill_process_group,
)
from shell.servicios.tareas.vigilancia.politica import (
    ActivitySnapshot,
    choose_reminder,
    due_datetime,
)
from shell.servicios.tareas.vigilancia.recursos import (
    ResourceMonitor,
    estimate_model_vram_bytes,
    evaluate_ai_viability,
)


def _config(**overrides) -> WatcherConfig:
    values = dict(
        enabled=True,
        poll_interval_sec=45,
        distraction_threshold_sec=20 * 60,
        urgent_window_sec=2 * 60 * 60,
        future_horizon_sec=8 * 60 * 60,
        reminder_cooldown_sec=60 * 60,
        max_reminders_per_occurrence=4,
        ai_enabled=True,
        resource_monitor_enabled=True,
        minimum_vram_margin_bytes=100,
        maximum_gpu_usage_percent=80.0,
        minimum_available_ram_bytes=1024,
        compute_overhead_bytes=50,
        ai_layer_count=32,
        ai_ngl=99,
        ai_timeout_sec=1,
        ai_context_size=1,
        ai_binary="llama-cli",
        ai_model_path="/tmp/missing-model.gguf",
    )
    values.update(overrides)
    return WatcherConfig(**values)


def _snapshot(
    *,
    ident: str = "task-1",
    title: str = "Terminar informe",
    status: str = "pending",
    due_date: str = "2026-09-05",
    period_key: str = "2026-09-05",
    repeat: str = TASK_REPEAT_NONE,
) -> TaskSnapshot:
    return TaskSnapshot(
        id=ident,
        title=title,
        notes="",
        repeat=repeat,
        due_date=due_date,
        month_day=1,
        status=status,
        period_key=period_key,
        missed_count=0,
        created_at="2026-09-01T10:00:00",
        occurrence_date="2026-09-05",
    )


def _now() -> datetime:
    return datetime(2026, 9, 5, 21, 30, 0)


def _urgent_now() -> datetime:
    return datetime(2026, 9, 5, 22, 30, 0)


def _activity(*, distracted: bool = False, seconds: float = 0.0) -> ActivitySnapshot:
    return ActivitySnapshot(
        distracted=distracted,
        distracted_for_sec=seconds,
        app_class="steam" if distracted else "kitty",
        title="Spelunky",
        label="user has been distracted in Steam for 35 minutes" if distracted else "desktop",
    )


def test_overdue_task_is_not_reminded() -> None:
    now = _now()
    snapshot = _snapshot(status="overdue", due_date="2026-09-01", period_key="2026-09-01")
    state = ReminderState()
    state.mark_notified(snapshot.id, snapshot.period_key, now.timestamp(), message="viejo")
    decision = choose_reminder((snapshot,), state, _activity(), now=now, config=_config())
    assert not decision.should_notify
    assert decision.reason == "past_due"
    assert snapshot.id not in state._items


def test_task_due_within_urgent_window() -> None:
    snapshot = _snapshot()
    now = datetime(2026, 9, 5, 22, 30, 0)
    decision = choose_reminder((snapshot,), ReminderState(), _activity(), now=now, config=_config())
    assert decision.should_notify
    assert decision.reason == "urgent"
    assert due_datetime(snapshot).hour == 23


def test_future_task_outside_horizon_is_quiet() -> None:
    snapshot = _snapshot(due_date="2026-09-12", period_key="2026-09-12")
    now = datetime(2026, 9, 5, 10, 0, 0)
    decision = choose_reminder((snapshot,), ReminderState(), _activity(), now=now, config=_config())
    assert not decision.should_notify
    assert decision.reason == "future"


def test_distraction_raises_relevance_inside_horizon() -> None:
    snapshot = _snapshot()
    now = datetime(2026, 9, 5, 18, 0, 0)
    quiet = choose_reminder((snapshot,), ReminderState(), _activity(), now=now, config=_config())
    assert not quiet.should_notify
    busy = choose_reminder(
        (snapshot,),
        ReminderState(),
        _activity(distracted=True, seconds=35 * 60),
        now=now,
        config=_config(),
    )
    assert busy.should_notify
    assert busy.reason == "distracted"


def test_cooldown_blocks_repeat_spam() -> None:
    snapshot = _snapshot(status="pending", due_date="2026-09-05", period_key="2026-09-05")
    state = ReminderState()
    now = datetime(2026, 9, 5, 22, 30, 0)
    first = choose_reminder((snapshot,), state, _activity(), now=now, config=_config())
    assert first.should_notify
    state.mark_notified(snapshot.id, snapshot.period_key, now.timestamp())
    again = choose_reminder((snapshot,), state, _activity(), now=now + timedelta(minutes=10), config=_config())
    assert not again.should_notify
    assert again.reason == "cooldown"


def test_snooze_is_respected() -> None:
    snapshot = _snapshot(status="pending", due_date="2026-09-05", period_key="2026-09-05")
    state = ReminderState()
    now = datetime(2026, 9, 5, 22, 30, 0)
    state.snooze(snapshot.id, now.timestamp() + 15 * 60)
    decision = choose_reminder((snapshot,), state, _activity(), now=now, config=_config())
    assert not decision.should_notify
    assert decision.reason == "snooze"


def test_completed_task_is_forgotten() -> None:
    snapshot = _snapshot(status=TASK_STATUS_COMPLETED)
    state = ReminderState()
    state.mark_notified(snapshot.id, snapshot.period_key, _now().timestamp())
    decision = choose_reminder((snapshot,), state, _activity(), now=_now(), config=_config())
    assert not decision.should_notify
    assert snapshot.id not in state._items


def test_daily_period_change_resets_reminder_count() -> None:
    snapshot = _snapshot(
        repeat=TASK_REPEAT_DAILY,
        due_date=None,
        period_key="2026-09-05",
        status="pending",
    )
    state = ReminderState()
    state.mark_notified(snapshot.id, "2026-09-04", _now().timestamp())
    memory = state.align_period(snapshot.id, snapshot.period_key)
    assert memory.reminder_count == 0
    assert memory.last_notified_at == 0.0


def test_local_provider_reloads_only_when_mtime_changes(tmp_path: Path) -> None:
    path = tmp_path / "tasks.json"
    save_tasks(
        path,
        (
            TaskRecord(
                id="abc",
                title="Leer",
                due_date="2026-09-05",
                created_at="2026-09-05T08:00:00",
                period_cursor="2026-09-05",
            ),
        ),
    )
    provider = LocalTaskProvider(path)
    assert provider.reload_if_changed() is False
    later = path.stat().st_mtime_ns + 1
    save_tasks(
        path,
        (
            TaskRecord(
                id="abc",
                title="Leer más",
                due_date="2026-09-05",
                created_at="2026-09-05T08:00:00",
                period_cursor="2026-09-05",
            ),
        ),
    )
    os.utime(path, ns=(later, later))
    assert provider.reload_if_changed() is True
    assert provider.records()[0].title == "Leer más"


def test_local_provider_complete_writes_same_store(tmp_path: Path) -> None:
    path = tmp_path / "tasks.json"
    today = datetime.now().date()
    save_tasks(
        path,
        (
            TaskRecord(
                id="bill",
                title="Pagar luz",
                due_date=today.isoformat(),
                created_at=today.isoformat() + "T08:00:00",
                period_cursor=today.isoformat(),
            ),
        ),
    )
    provider = LocalTaskProvider(path)
    assert provider.complete("bill", today=today) is True
    assert provider.complete("bill", today=today) is False
    board = provider.board(today)
    assert board[0].status == TASK_STATUS_COMPLETED


def test_ai_viability_ok_when_resources_are_free(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"x" * 1000)
    resources = ComputeResources(
        vram_used_bytes=1_000,
        vram_total_bytes=10_000_000,
        gpu_usage_percent=12.0,
        ram_available_bytes=8_000_000,
        ram_total_bytes=16_000_000,
    )
    result = evaluate_ai_viability(resources, config=_config(ai_model_path=str(model)))
    assert result.viable
    assert result.reason == "ok"


def test_ai_fallback_when_vram_is_tight(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"x" * 8_000)
    resources = ComputeResources(
        vram_used_bytes=7_000,
        vram_total_bytes=8_000,
        gpu_usage_percent=10.0,
        ram_available_bytes=8_000,
        ram_total_bytes=16_000,
    )
    result = evaluate_ai_viability(resources, config=_config(ai_model_path=str(model)))
    assert not result.viable
    assert result.reason == "vram"


def test_ai_fallback_when_gpu_is_busy(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"x" * 100)
    resources = ComputeResources(
        vram_used_bytes=100,
        vram_total_bytes=10_000_000,
        gpu_usage_percent=97.0,
        ram_available_bytes=8_000_000,
        ram_total_bytes=16_000_000,
    )
    result = evaluate_ai_viability(resources, config=_config(ai_model_path=str(model)))
    assert not result.viable
    assert result.reason == "gpu_busy"


def test_ai_fallback_when_ram_is_low(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"x" * 100)
    resources = ComputeResources(
        vram_used_bytes=100,
        vram_total_bytes=10_000_000,
        gpu_usage_percent=10.0,
        ram_available_bytes=10,
        ram_total_bytes=16_000,
    )
    result = evaluate_ai_viability(resources, config=_config(ai_model_path=str(model)))
    assert not result.viable
    assert result.reason == "ram"


def test_ai_fallback_when_monitor_fails(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"x" * 100)

    def boom() -> ComputeResources:
        raise RuntimeError("drm missing")

    monitor = ResourceMonitor(reader=boom)
    result = monitor.viability(_config(ai_model_path=str(model)))
    assert not result.viable
    assert result.reason == "unreliable"


def test_ai_fallback_when_vram_unknown(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"x" * 100)
    resources = ComputeResources(gpu_usage_percent=5.0, ram_available_bytes=8_000)
    result = evaluate_ai_viability(resources, config=_config(ai_model_path=str(model)))
    assert not result.viable
    assert result.reason == "unreliable"


def test_estimate_does_not_use_raw_file_size_alone(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"x" * 1000)
    estimated = estimate_model_vram_bytes(
        model,
        context_size=1024,
        ngl=99,
        layer_count=32,
        overhead_bytes=200,
    )
    assert estimated is not None
    assert estimated > 1000


def test_validate_accepts_short_spanish_phrase() -> None:
    assert validate_ai_output('Ey, acuérdate del informe, vence esta noche 👀\n') == (
        "Ey, acuérdate del informe, vence esta noche 👀"
    )


def test_validate_rejects_empty_json_and_meta() -> None:
    assert validate_ai_output("") is None
    assert validate_ai_output('{"reminder":"hi"}') is None
    assert validate_ai_output("Sure, here is a reminder for you.") is None
    assert validate_ai_output("uno\n\ndos\n\ntres") is None
    assert validate_ai_output("palabra " * 40) is None


def test_llama_missing_binary_returns_none(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"gguf")
    generator = LocalTextGenerator(
        _config(ai_model_path=str(model), ai_binary="llama-cli"),
        which=lambda _name: None,
    )
    assert generator.generate("hola") is None


def test_llama_timeout_kills_child() -> None:
    started: list[subprocess.Popen] = []

    def fake_popen(*_args, **_kwargs):
        proc = subprocess.Popen(
            ["sleep", "30"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        started.append(proc)
        return proc

    generator = LocalTextGenerator(
        _config(ai_timeout_sec=0.2, ai_model_path="/etc/hostname"),
        which=lambda _name: "/usr/bin/true",
        popen=fake_popen,
    )
    assert generator.generate("hola") is None
    assert started
    time.sleep(0.1)
    assert started[0].poll() is not None


def test_llama_valid_and_invalid_output(tmp_path: Path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"gguf")

    class _Proc:
        def __init__(self, stdout: str, code: int = 0) -> None:
            self._stdout = stdout
            self.returncode = code
            self.pid = 0

        def communicate(self, timeout=None):
            return self._stdout, ""

        def poll(self):
            return self.returncode

        def terminate(self):
            return None

        def kill(self):
            return None

        def wait(self, timeout=None):
            return self.returncode

    def good(*_args, **_kwargs):
        return _Proc("Ey, no te olvides del informe.\n")

    def bad(*_args, **_kwargs):
        return _Proc('{"ok": true}')

    ok = LocalTextGenerator(_config(ai_model_path=str(model)), which=lambda _n: "llama-cli", popen=good)
    fail = LocalTextGenerator(_config(ai_model_path=str(model)), which=lambda _n: "llama-cli", popen=bad)
    assert ok.generate("x") == "Ey, no te olvides del informe."
    assert fail.generate("x") is None


def test_kill_process_group_reaps_sleep() -> None:
    proc = subprocess.Popen(
        ["sleep", "30"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    _kill_process_group(proc)
    assert proc.poll() is not None


def test_firefox_is_not_always_a_distraction() -> None:
    plain = ActiveWindow("0x1", "firefox", "Firefox", "Gmail — Mozilla Firefox", "firefox")
    video = ActiveWindow("0x2", "firefox", "Firefox", "YouTube — Mozilla Firefox", "firefox")
    steam = ActiveWindow("0x3", "steam", "Steam", "Spelunky", "steam")
    assert is_distraction_window(plain) is False
    assert is_distraction_window(video) is True
    assert is_distraction_window(steam) is True


def test_reminder_state_persists_across_reload(tmp_path: Path) -> None:
    path = tmp_path / "reminder_state.json"
    state = ReminderState(path)
    now = datetime.now().timestamp()
    state.mark_notified(
        "task-1",
        "2026-09-05",
        now,
        message="Sigue pendiente el informe.",
        cooldown_sec=3600,
    )
    reloaded = ReminderState(path)
    memory = reloaded.memory("task-1")
    assert memory.times_mentioned_today == 1
    assert memory.last_message == "Sigue pendiente el informe."
    assert memory.cooldown_until > now
    assert memory.reminder_count == 1


def test_choose_reminder_returns_multiple_candidates() -> None:
    now = _urgent_now()
    first = _snapshot(
        ident="a",
        title="Pendiente A",
        status="pending",
        due_date="2026-09-05",
        period_key="2026-09-05",
    )
    second = _snapshot(
        ident="b",
        title="Pendiente B",
        status="pending",
        due_date="2026-09-05",
        period_key="2026-09-05",
    )
    decision = choose_reminder(
        (first, second),
        ReminderState(),
        _activity(),
        now=now,
        config=_config(),
    )
    assert decision.should_notify
    assert len(decision.candidates) == 2


if __name__ == "__main__":
    from pathlib import Path as _Path
    import inspect
    import tempfile

    namespace = {name: value for name, value in globals().items() if name.startswith("test_")}
    for name, test in sorted(namespace.items()):
        parameters = inspect.signature(test).parameters
        if "tmp_path" in parameters:
            with tempfile.TemporaryDirectory() as folder:
                test(_Path(folder))
        else:
            test()
        print(f"ok {name}")
    print("task watcher tests OK")
