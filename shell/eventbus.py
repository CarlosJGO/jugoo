"""Thread-safe event delivery with an optional main-context dispatcher."""

from __future__ import annotations

from collections import defaultdict
from threading import RLock
import traceback
from typing import Any, Callable, DefaultDict

try:
    from gi.repository import GLib
except (ImportError, ValueError):  # Keep non-GTK service tests usable.
    GLib = None  # type: ignore[assignment]


EventCallback = Callable[[Any], None]


class EventBus:
    """Thread-safe event fan-out. Each subscription has one of two deliveries.

    **On the main loop** (``on_main=True``, and the default of the application,
    whose bus is created with ``dispatch_on_main=True``):

    - ``emit`` only queues the callback with ``GLib.idle_add`` and returns, also
      when it is called from the main thread. The callback always runs later, on
      the main thread, and in the order of the emissions.
    - The callback may touch widgets as it is. Another ``GLib.idle_add`` inside
      only delays it one more turn.
    - Nothing is merged: ten emissions are ten calls. Who needs less, groups them.
    - It must not block: it would freeze the interface.

    **Direct** (``on_main=False``, and the default of a plain ``EventBus()``, so
    that services and tests need no running loop):

    - The callback runs inside ``emit``, on whichever thread emits. It is *not* a
      background thread: many events are emitted from the main thread, and there a slow
      callback freezes the interface. Slow work needs a thread of its own.
    - It holds up the emitter and the subscribers after it until it returns.
    - Several threads may run it at once: it must protect its own state.
    - It must not touch what lives in the main thread. For that it goes through ``GLib.idle_add``, and only
      here is that call needed.

    In both, the payload is the same object for everybody (do not modify it), and
    an exception is printed without reaching the emitter or the other subscribers.
    """

    def __init__(self, *, dispatch_on_main: bool = False) -> None:
        self._subscribers: DefaultDict[str, list[EventCallback]] = defaultdict(list)
        self._lock = RLock()
        self._dispatch_on_main = dispatch_on_main
        self._closed = False
        self._pending_source_ids: set[int] = set()
        self._callback_dispatch: dict[tuple[str, EventCallback], bool] = {}

    def subscribe(
        self,
        event_name: str,
        callback: EventCallback,
        *,
        on_main: bool | None = None,
    ) -> None:
        """Call ``callback(payload)`` on every ``event_name`` until it is unsubscribed.

        ``on_main`` chooses the delivery (see the class); ``None`` takes the one of
        the bus. Subscribing the same callback again does not call it twice: it
        only changes its delivery.
        """
        if on_main is None:
            on_main = self._dispatch_on_main
        with self._lock:
            if self._closed:
                return
            self._callback_dispatch[(event_name, callback)] = on_main
            if callback not in self._subscribers[event_name]:
                self._subscribers[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback: EventCallback) -> None:
        """Stop new deliveries. What was already emitted may still arrive once:
        only ``close`` cancels what is queued."""
        with self._lock:
            callbacks = self._subscribers.get(event_name)
            if callbacks is None:
                return
            try:
                callbacks.remove(callback)
            except ValueError:
                return
            self._callback_dispatch.pop((event_name, callback), None)
            if not callbacks:
                del self._subscribers[event_name]

    def emit(self, event_name: str, payload: Any = None) -> None:
        # Copy before dispatch so subscribers can safely alter subscriptions in callbacks.
        with self._lock:
            if self._closed:
                return
            callbacks = tuple(self._subscribers.get(event_name, ()))
        for callback in callbacks:
            if self._callback_dispatch.get((event_name, callback), self._dispatch_on_main):
                self._dispatch_main(event_name, callback, payload)
            else:
                self._invoke(event_name, callback, payload)

    def close(self) -> None:
        """Stop delivery and cancel callbacks queued for the main loop."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            source_ids = tuple(self._pending_source_ids)
            self._pending_source_ids.clear()
            self._subscribers.clear()
            self._callback_dispatch.clear()
        if GLib is not None:
            for source_id in source_ids:
                GLib.source_remove(source_id)

    def _dispatch_main(self, event_name: str, callback: EventCallback, payload: Any) -> None:
        if GLib is None:
            self._invoke(event_name, callback, payload)
            return

        source_id = 0

        def run() -> bool:
            with self._lock:
                self._pending_source_ids.discard(source_id)
                if self._closed:
                    return False
            self._invoke(event_name, callback, payload)
            return False

        # The main loop may start ``run`` before ``idle_add`` returns here. The lock makes
        # it wait until its id is noted, so that it always finds it to discard.
        with self._lock:
            if self._closed:
                return
            source_id = GLib.idle_add(run)
            self._pending_source_ids.add(source_id)

    @staticmethod
    def _invoke(event_name: str, callback: EventCallback, payload: Any) -> None:
        try:
            callback(payload)
        except Exception:
            # One unhealthy optional module must not take down a service thread
            # or the main loop.
            name = getattr(callback, "__qualname__", None)
            who = f"{getattr(callback, '__module__', None)}.{name}" if name else repr(callback)
            print(f"shell: event {event_name!r} failed in {who}:\n{traceback.format_exc()}", end="")
