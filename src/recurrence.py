"""Cálculo de próxima ocurrencia para recordatorios."""

from __future__ import annotations

import calendar
from datetime import datetime, timedelta, timezone

from src.models import Recurrence


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _add_months(dt: datetime, months: int) -> datetime:
    year = dt.year
    month = dt.month + months
    while month > 12:
        month -= 12
        year += 1
    while month < 1:
        month += 12
        year -= 1
    last = calendar.monthrange(year, month)[1]
    day = min(dt.day, last)
    return dt.replace(year=year, month=month, day=day)


def compute_next_due(
    *,
    recurrence: Recurrence,
    recurrence_day: int | None,
    after: datetime,
    reference: datetime | None = None,
) -> datetime:
    """Próxima ocurrencia estrictamente posterior a `after`."""
    after = _ensure_utc(after).replace(microsecond=0)
    ref = _ensure_utc(reference or after).replace(microsecond=0)
    hour, minute, second = ref.hour, ref.minute, ref.second

    if recurrence == Recurrence.DAILY:
        candidate = after + timedelta(days=1)
        return candidate.replace(hour=hour, minute=minute, second=second, microsecond=0)

    if recurrence == Recurrence.WEEKLY:
        target = recurrence_day if recurrence_day is not None else ref.weekday()
        target = int(target) % 7
        for delta in range(1, 8):
            candidate = after + timedelta(days=delta)
            if candidate.weekday() == target:
                return candidate.replace(hour=hour, minute=minute, second=second, microsecond=0)
        raise RuntimeError("No se pudo calcular próxima semana")

    if recurrence == Recurrence.MONTHLY:
        day = recurrence_day if recurrence_day is not None else ref.day
        day = max(1, min(int(day), 31))
        for months_ahead in range(0, 14):
            probe = _add_months(after.replace(day=1), months_ahead)
            last = calendar.monthrange(probe.year, probe.month)[1]
            clamped = min(day, last)
            candidate = datetime(
                probe.year, probe.month, clamped, hour, minute, second, tzinfo=timezone.utc
            )
            if candidate > after:
                return candidate
        raise RuntimeError("No se pudo calcular próximo mes")

    raise ValueError(f"Recurrencia no soportada: {recurrence}")


def initial_next_due(
    *,
    recurrence: Recurrence,
    recurrence_day: int | None,
    now: datetime | None = None,
    first_due: datetime | None = None,
) -> datetime:
    """Primera next_due_at: first_due futuro, o ahora alineado a la regla."""
    now = _ensure_utc(now or datetime.now(timezone.utc)).replace(microsecond=0)
    if first_due is not None:
        fd = _ensure_utc(first_due).replace(microsecond=0)
        if fd > now:
            return fd
        return compute_next_due(
            recurrence=recurrence,
            recurrence_day=recurrence_day,
            after=now,
            reference=fd,
        )

    if recurrence == Recurrence.WEEKLY and recurrence_day is not None:
        target = int(recurrence_day) % 7
        for delta in range(0, 7):
            candidate = now + timedelta(days=delta)
            if candidate.weekday() == target:
                return candidate.replace(microsecond=0)

    if recurrence == Recurrence.MONTHLY and recurrence_day is not None:
        day = max(1, min(int(recurrence_day), 31))
        last = calendar.monthrange(now.year, now.month)[1]
        clamped = min(day, last)
        candidate = now.replace(day=clamped, microsecond=0)
        if candidate >= now:
            return candidate
        return compute_next_due(
            recurrence=recurrence,
            recurrence_day=recurrence_day,
            after=now,
            reference=now,
        )

    # DAILY u otros: pendiente desde ahora
    return now
