from __future__ import annotations

from datetime import datetime

from shell.config import CLOCK_TIME_FORMAT


def test_clock_time_uses_12h_with_am_pm() -> None:
    assert datetime(2024, 1, 1, 13, 5).strftime(CLOCK_TIME_FORMAT) == "01:05 PM"
    assert datetime(2024, 1, 1, 0, 7).strftime(CLOCK_TIME_FORMAT) == "12:07 AM"
