"""The visualizer's callbacks run on GTK's thread: only its sampler deals with processes."""

from __future__ import annotations

import subprocess
import threading
import time
from types import SimpleNamespace as NS

import pytest

from shell.eventbus import EventBus
from shell.models import AudioSnapshot, MediaSnapshot, SystemVolumeState
from shell.servicios.audio import audio_visualizer
from shell.servicios.audio.audio_visualizer import AudioVisualizerService

SOUND = "while :; do printf '%512s' x; sleep 0.01; done"
STUBBORN = "trap '' TERM; " + SOUND


def _wait(condition, limit: float = 4.0) -> bool:
    end = time.monotonic() + limit
    while not condition():
        if time.monotonic() > end:
            return False
        time.sleep(0.005)
    return True


@pytest.fixture
def desk(monkeypatch):
    """A visualizer on a bus like the real one, with a shell script for ``pw-cat``."""
    monkeypatch.setattr("shell.config.AUDIO_VISUALIZER_ENABLED", True)
    state = NS(playing=False, sink="A", script=SOUND, processes=[], targets=[], asked=[], before_start=None)
    popen = subprocess.Popen

    def start(command, **options):
        if state.before_start is not None:
            state.before_start()
        process = popen(["sh", "-c", state.script], **options)
        state.processes.append(process)
        state.targets.append(command[command.index("--target") + 1])
        state.asked.append(threading.current_thread())
        return process

    def target(_media, _audio):
        state.asked.append(threading.current_thread())
        return state.sink

    monkeypatch.setattr(audio_visualizer.subprocess, "Popen", start)
    monkeypatch.setattr(audio_visualizer, "resolve_monitor_target", target)
    monkeypatch.setattr(audio_visualizer, "visualizer_should_sample", lambda _media: state.playing)
    monkeypatch.setattr("shell.servicios.audio.audio_levels.visualizer_should_sample", lambda _media: state.playing)
    bus = EventBus()
    state.bus = bus
    state.service = AudioVisualizerService(bus, NS(snapshot=MediaSnapshot.empty()), NS(snapshot=AudioSnapshot(())))
    state.seen = []
    bus.subscribe("audio_visualizer_changed", state.seen.append)

    def play(playing: bool) -> None:
        state.playing = playing
        bus.emit("media_changed", MediaSnapshot.empty())

    state.play = play
    state.audio = lambda: bus.emit("audio_changed", AudioSnapshot(()))
    state.alive = lambda: [process for process in state.processes if process.returncode is None]
    yield state
    state.service.close()
    for process in state.processes:
        if process.poll() is None:
            process.kill()
            process.wait()


def test_the_default_device_is_taken_from_what_the_audio_service_knows(monkeypatch):
    from shell.servicios.audio import pipewire_monitor

    monkeypatch.setattr(pipewire_monitor, "query_default_sink", lambda: "asked")
    known = AudioSnapshot((), system_volume=SystemVolumeState("speakers", "Speakers", 0.5, False))
    assert pipewire_monitor.resolve_monitor_target(MediaSnapshot.empty(), known) == "speakers"
    assert pipewire_monitor.resolve_monitor_target(MediaSnapshot.empty(), AudioSnapshot(())) == "asked"


def test_the_callbacks_touch_no_process(desk):
    desk.script = STUBBORN
    desk.play(True)
    assert _wait(lambda: desk.alive())
    time.sleep(0.05)  # the script has set its trap
    desk.sink = "B"
    start = time.perf_counter()
    desk.audio()       # another device
    desk.play(False)
    desk.play(True)
    desk.play(False)
    desk.service.pause(True)
    desk.service.pause(False)
    desk.service.request_levels(True)
    desk.service.request_levels(False)
    assert time.perf_counter() - start < 0.1  # waiting for this one takes 0.2 each time
    assert threading.current_thread() not in desk.asked
    assert _wait(lambda: not desk.alive())


def test_a_process_that_does_not_obey_is_killed_and_collected(desk):
    desk.script = STUBBORN
    desk.play(True)
    assert _wait(lambda: desk.alive())
    time.sleep(0.05)
    desk.play(False)
    assert _wait(lambda: not desk.alive())
    assert desk.processes[0].returncode == -9 and desk.processes[0].stdout.closed


def test_idle_it_says_nothing_and_does_nothing(desk):
    threads = threading.active_count()
    for _ in range(50):
        desk.audio()
        desk.play(False)
    assert desk.seen == [] and desk.asked == [] and threading.active_count() == threads


@pytest.mark.parametrize("enabled", [True, False])
def test_the_same_state_is_told_once(desk, monkeypatch, enabled):
    desk.play(True)
    assert _wait(lambda: desk.service.snapshot.visible)
    monkeypatch.setattr("shell.config.AUDIO_VISUALIZER_ENABLED", enabled)
    desk.play(False)
    assert _wait(lambda: not desk.service.snapshot.visible and desk.service._sampler_thread is None)
    told = len(desk.seen)
    for _ in range(20):
        desk.audio()
    assert len(desk.seen) == told
    assert all(before != after for before, after in zip(desk.seen, desk.seen[1:]))
    monkeypatch.setattr("shell.config.AUDIO_VISUALIZER_ENABLED", True)
    desk.play(True)
    assert _wait(lambda: len(desk.seen) > told and desk.seen[-1].visible)


def test_another_device_changes_the_capture_and_the_same_one_does_not(desk):
    desk.play(True)
    assert _wait(lambda: desk.targets == ["A"])
    for _ in range(5):  # volume, mute...
        desk.audio()
    time.sleep(0.1)
    assert desk.targets == ["A"]
    desk.sink = "B"
    desk.audio()
    assert _wait(lambda: desk.targets == ["A", "B"] and len(desk.alive()) == 1)
    assert desk.alive() == [desk.processes[1]]


def test_a_device_changed_while_paused_is_the_one_heard_later(desk):
    desk.play(True)
    assert _wait(lambda: desk.targets == ["A"])
    desk.play(False)
    assert _wait(lambda: not desk.alive() and desk.service._sampler_thread is None)
    desk.sink = "B"
    desk.audio()
    desk.play(True)
    assert _wait(lambda: desk.targets == ["A", "B"])


@pytest.mark.parametrize("ending", ["pause", "off", "close"])
def test_stopping_while_it_starts_leaves_no_orphan(desk, monkeypatch, ending):
    starting, go_on = threading.Event(), threading.Event()
    desk.before_start = lambda: (starting.set(), go_on.wait(2))
    desk.play(True)
    assert starting.wait(2)
    if ending == "pause":
        desk.play(False)
    elif ending == "off":
        monkeypatch.setattr("shell.config.AUDIO_VISUALIZER_ENABLED", False)
        desk.audio()
    else:
        threading.Timer(0.05, go_on.set).start()
        desk.service.close()
    go_on.set()
    assert _wait(lambda: len(desk.processes) == 1 and not desk.alive())
    assert _wait(lambda: desk.service._sampler_thread is None)
    assert not any(desk.service.snapshot.bars)


def test_a_device_changed_while_it_starts_is_not_missed(desk):
    starting, go_on = threading.Event(), threading.Event()
    desk.before_start = lambda: (starting.set(), go_on.wait(2))
    desk.play(True)
    assert starting.wait(2)
    desk.sink = "B"
    desk.audio()
    go_on.set()
    assert _wait(lambda: desk.targets == ["A", "B"] and desk.alive() == [desk.processes[1]])


def test_closing_ends_the_capture_before_going_on(desk):
    desk.play(True)
    assert _wait(lambda: desk.alive())
    desk.service.close()
    assert not desk.alive()
    desk.play(True)
    assert desk.service._sampler_thread is None


def test_play_and_pause_very_quickly_ends_as_the_last_one(desk):
    for last in (True, False):
        threads = [
            threading.Thread(target=lambda: [(desk.play(n % 2 == 0), time.sleep(0.003 * (n % 4))) for n in range(40)]),
            threading.Thread(target=lambda: [(desk.audio(), time.sleep(0.004)) for _ in range(40)]),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        desk.play(last)
        assert _wait(lambda: len(desk.alive()) == int(last) and desk.service.snapshot.visible is last)
        assert sum(t.name == "audio-visualizer-sampler" for t in threading.enumerate()) <= 1
    assert _wait(lambda: desk.service._sampler_thread is None)


def test_the_sound_moves_the_bars_and_the_pause_folds_them(desk):
    desk.script = "while :; do head -c 1024 /dev/urandom; sleep 0.01; done"
    desk.play(True)
    assert _wait(lambda: any(desk.service.snapshot.bars))
    desk.service.pause(True)  # nobody sees the bar: the last frame stays
    assert _wait(lambda: desk.service._sampler_thread is None and not desk.alive())
    frame = desk.service.snapshot
    assert any(frame.bars)
    desk.audio()
    assert desk.service.snapshot is frame
    desk.service.pause(False)
    assert _wait(lambda: desk.service.snapshot is not frame and desk.alive())
    told = len(desk.seen)
    desk.play(False)
    assert _wait(lambda: desk.service._sampler_thread is None)
    folding = [sum(snapshot.bars) for snapshot in desk.seen[told + 1:]]
    assert len(folding) > 2 and folding == sorted(folding, reverse=True) and folding[-1] == 0
    assert not desk.service.snapshot.visible
