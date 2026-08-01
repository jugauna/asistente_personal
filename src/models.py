"""Enums de dominio — tareas."""

from enum import StrEnum


class TareaStatus(StrEnum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"


class TareaPriority(StrEnum):
    P1_HIGH = "P1_HIGH"
    P3_LOW = "P3_LOW"


STATUS_LABELS: dict[str, str] = {
    TareaStatus.PENDING: "Pendiente",
    TareaStatus.IN_PROGRESS: "En curso",
    TareaStatus.DONE: "Realizada",
    # legacy (post-migración no deberían aparecer)
    "BLOCKED": "Pendiente",
}

PRIORITY_LABELS: dict[str, str] = {
    TareaPriority.P1_HIGH: "Alta",
    TareaPriority.P3_LOW: "Baja",
    "P2_MEDIUM": "Baja",
}


def status_label(value: str | TareaStatus | None) -> str:
    if value is None:
        return ""
    key = str(value)
    return STATUS_LABELS.get(key, key)


def priority_label(value: str | TareaPriority | None) -> str:
    if value is None:
        return ""
    key = str(value)
    return PRIORITY_LABELS.get(key, key)


def coerce_status(value: str | None) -> TareaStatus:
    if value == "BLOCKED":
        return TareaStatus.PENDING
    try:
        return TareaStatus(value or TareaStatus.PENDING.value)
    except ValueError:
        return TareaStatus.PENDING


def coerce_priority(value: str | None) -> TareaPriority:
    if value == "P2_MEDIUM":
        return TareaPriority.P3_LOW
    try:
        return TareaPriority(value or TareaPriority.P3_LOW.value)
    except ValueError:
        return TareaPriority.P3_LOW
