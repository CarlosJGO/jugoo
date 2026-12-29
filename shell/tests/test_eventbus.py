"""The bus as the shell uses it: callbacks queued in GLib from any thread."""

from __future__ import annotations

import threading
import time

import pytest
from gi.repository import GLib

from shell import eventbus
from shell.eventbus import EventBus


def _drain() -> None:
    context = GLib.MainContext.default()
    while context.iteration(False):
        pass


@pytest.fixture
def removed(monkeypatch):
    """Ids that the bus asks GLib to cancel."""
    ids: list[int] = []
    real = GLib.source_remove
    monkeypatch.setattr(eventbus.GLib, "source_remove", lambda source: ids.append(source) or real(source))
    return ids


# —— deferred delivery ——
def test_main_delivery_waits_for_the_loop_and_keeps_the_order() -> None:
    bus = EventBus(dispatch_on_main=True)
    seen: list[tuple[str, int]] = []
    bus.subscribe("x", lambda value: seen.append(("a", value)))
    bus.subscribe("x", lambda value: seen.append(("b", value)))
    bus.emit("x", 1)
    bus.emit("x", 2)
    assert seen == []
    assert len(bus._pending_source_ids) == 4
    _drain()
    assert seen == [("a", 1), ("b", 1), ("a", 2), ("b", 2)]
    assert bus._pending_source_ids == set()


def test_direct_delivery_runs_on_the_thread_that_emits() -> None:
    bus = EventBus(dispatch_on_main=True)
    seen: list[threading.Thread] = []
    bus.subscribe("x", lambda _value: seen.append(threading.current_thread()), on_main=False)
    thread = threading.Thread(target=bus.emit, args=("x",))
    thread.start()
    thread.join()
    assert seen == [thread]
    assert bus._pending_source_ids == set()


# —— the race: GTK runs the callback before idle_add returns ——
def test_a_callback_that_runs_at_once_leaves_no_id(monkeypatch, removed) -> None:
    bus = EventBus(dispatch_on_main=True)
    seen: list[int] = []
    bus.subscribe("x", seen.append)
    loops: list[threading.Thread] = []

    def idle_add(run) -> int:
        loop = threading.Thread(target=run)
        loop.start()
        loop.join(timeout=0.2)  # time enough to finish, if nothing holds it
        loops.append(loop)
        return 4321

    monkeypatch.setattr(eventbus.GLib, "idle_add", idle_add)
    bus.emit("x", 7)
    loops[0].join(timeout=2)
    assert not loops[0].is_alive()
    assert seen == [7]
    assert bus._pending_source_ids == set()
    bus.close()
    assert removed == []


def test_many_threads_lose_nothing_repeat_nothing_and_leave_no_id(removed) -> None:
    bus = EventBus(dispatch_on_main=True)
    seen: list[tuple[int, int]] = []
    bus.subscribe("x", seen.append)
    threads, each = 4, 1500

    def emit(who: int) -> None:
        for number in range(each):
            bus.emit("x", (who, number))
            if number % 25 == 0:
                time.sleep(0.0005)

    workers = [threading.Thread(target=emit, args=(who,)) for who in range(threads)]
    loop = GLib.MainLoop()  # asleep between events, as GTK: that is when it races

    def finish() -> None:
        for worker in workers:
            worker.join()
        GLib.idle_add(loop.quit)  # behind everything that was queued

    for worker in (*workers, threading.Thread(target=finish)):
        worker.start()
    watchdog = GLib.timeout_add_seconds(30, loop.quit)
    loop.run()
    GLib.source_remove(watchdog)
    assert len(seen) == threads * each
    for who in range(threads):
        assert [number for thread, number in seen if thread == who] == list(range(each))
    assert bus._pending_source_ids == set()
    removed.clear()  # those of this test's own loop
    bus.close()
    assert removed == []


# —— clean up ——
def test_close_cancels_what_is_queued(removed) -> None:
    bus = EventBus(dispatch_on_main=True)
    seen: list[int] = []
    bus.subscribe("x", seen.append)
    bus.emit("x", 1)
    bus.emit("x", 2)
    queued = set(bus._pending_source_ids)
    bus.close()
    _drain()
    assert seen == []
    assert set(removed) == queued and len(removed) == 2
    assert bus._pending_source_ids == set()
    bus.emit("x", 3)
    bus.subscribe("x", seen.append)
    bus.emit("x", 4)
    bus.close()
    _drain()
    assert seen == []


def test_a_callback_may_emit_and_close(removed) -> None:
    bus = EventBus(dispatch_on_main=True)
    seen: list[str] = []
    bus.subscribe("first", lambda _value: (seen.append("first"), bus.emit("second")))
    bus.subscribe("second", lambda _value: (seen.append("second"), bus.close()))
    bus.emit("first")
    _drain()
    assert seen == ["first", "second"]
    assert bus._pending_source_ids == set()
    assert removed == []


# —— subscriptions ——
def test_subscribing_twice_delivers_once() -> None:
    bus = EventBus()
    seen: list[int] = []
    bus.subscribe("x", seen.append)
    bus.subscribe("x", seen.append)
    bus.emit("x", 1)
    assert seen == [1]


def test_unsubscribe_only_removes_that_callback_from_that_event() -> None:
    bus = EventBus()
    seen: list[str] = []
    one, two = lambda _value: seen.append("one"), lambda _value: seen.append("two")
    for event in ("x", "y"):
        bus.subscribe(event, one)
        bus.subscribe(event, two)
    bus.unsubscribe("x", one)
    bus.unsubscribe("x", one)
    bus.unsubscribe("nobody", one)
    bus.emit("x")
    assert seen == ["two"]
    bus.emit("y")
    assert seen == ["two", "one", "two"]


def test_a_callback_may_change_the_subscriptions() -> None:
    bus = EventBus()
    seen: list[str] = []

    def once(_value: object) -> None:
        seen.append("once")
        bus.unsubscribe("x", once)
        bus.subscribe("x", later)

    def later(_value: object) -> None:
        seen.append("later")

    bus.subscribe("x", once)
    bus.emit("x")
    assert seen == ["once"]
    bus.emit("x")
    assert seen == ["once", "later"]


# —— errors ——
class _Panel:
    def broken(self, _value: object) -> None:
        raise ValueError("no such window")


@pytest.mark.parametrize("on_main", [False, True])
def test_an_error_says_which_event_which_callback_and_where(capsys, on_main) -> None:
    bus = EventBus(dispatch_on_main=on_main)
    seen: list[int] = []
    bus.subscribe("window_opened", _Panel().broken)
    bus.subscribe("window_opened", seen.append)
    bus.emit("window_opened", 1)
    _drain()
    said = capsys.readouterr().out
    assert "'window_opened'" in said
    assert f"{__name__}._Panel.broken" in said
    assert "Traceback" in said and "test_eventbus.py" in said
    assert "ValueError: no such window" in said
    assert seen == [1]  # the others still hear it
    assert bus._pending_source_ids == set()


def test_an_error_in_a_callback_without_a_name_is_told_too(capsys) -> None:
    from functools import partial

    bus = EventBus()
    bus.subscribe("x", partial(_Panel.broken, None))
    bus.emit("x")
    said = capsys.readouterr().out
    assert "partial" in said and "ValueError: no such window" in said


# —— what the documentation promises ——
def test_direct_delivery_ends_before_emit_returns_also_on_gtk() -> None:
    bus = EventBus(dispatch_on_main=True)
    order: list[object] = []
    bus.subscribe("x", lambda _value: order.append(threading.current_thread()), on_main=False)
    bus.subscribe("x", lambda _value: order.append("queued"))
    bus.emit("x")
    order.append("returned")
    _drain()
    assert order == [threading.main_thread(), "returned", "queued"]


def test_subscribing_again_changes_the_delivery() -> None:
    bus = EventBus(dispatch_on_main=True)
    seen: list[int] = []
    bus.subscribe("x", seen.append)
    bus.subscribe("x", seen.append, on_main=False)
    bus.emit("x", 1)
    assert seen == [1]
    _drain()
    assert seen == [1]


def test_unsubscribing_does_not_cancel_what_is_queued() -> None:
    bus = EventBus(dispatch_on_main=True)
    seen: list[int] = []
    bus.subscribe("x", seen.append)
    bus.emit("x", 1)
    bus.unsubscribe("x", seen.append)
    bus.emit("x", 2)
    _drain()
    assert seen == [1]
