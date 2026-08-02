"""Recurrencia — unit tests."""

from __future__ import annotations

from datetime import datetime, timezone

from src.models import Recurrence
from src.recurrence import compute_next_due, initial_next_due


def test_daily_next() -> None:
    after = datetime(2026, 8, 2, 10, 0, tzinfo=timezone.utc)
    nxt = compute_next_due(recurrence=Recurrence.DAILY, recurrence_day=None, after=after)
    assert nxt == datetime(2026, 8, 3, 10, 0, tzinfo=timezone.utc)


def test_weekly_next() -> None:
    # Sunday 2026-08-02
    after = datetime(2026, 8, 2, 9, 0, tzinfo=timezone.utc)
    nxt = compute_next_due(recurrence=Recurrence.WEEKLY, recurrence_day=0, after=after)  # Monday
    assert nxt.weekday() == 0
    assert nxt > after


def test_initial_daily_is_now() -> None:
    now = datetime(2026, 8, 2, 12, 0, tzinfo=timezone.utc)
    nxt = initial_next_due(recurrence=Recurrence.DAILY, recurrence_day=None, now=now)
    assert nxt == now
