"""Enums de dominio — tareas y recordatorios."""

from enum import StrEnum


class TareaKind(StrEnum):
    TASK = "TASK"
    REMINDER = "REMINDER"


class TareaStatus(StrEnum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"


class TareaPriority(StrEnum):
    P1_HIGH = "P1_HIGH"
    P3_LOW = "P3_LOW"


class Recurrence(StrEnum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


STATUS_LABELS: dict[str, str] = {
    TareaStatus.PENDING: "Pendiente",
    TareaStatus.IN_PROGRESS: "En curso",
    TareaStatus.DONE: "Realizada",
    "BLOCKED": "Pendiente",
}

PRIORITY_LABELS: dict[str, str] = {
    TareaPriority.P1_HIGH: "Alta",
    TareaPriority.P3_LOW: "Baja",
    "P2_MEDIUM": "Baja",
}

KIND_LABELS: dict[str, str] = {
    TareaKind.TASK: "Tarea",
    TareaKind.REMINDER: "Recordatorio",
}

RECURRENCE_LABELS: dict[str, str] = {
    Recurrence.DAILY: "Diario",
    Recurrence.WEEKLY: "Semanal",
    Recurrence.MONTHLY: "Mensual",
}

WEEKDAY_LABELS: dict[int, str] = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sábado",
    6: "Domingo",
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


def kind_label(value: str | TareaKind | None) -> str:
    if value is None:
        return ""
    key = str(value)
    return KIND_LABELS.get(key, key)


def recurrence_label(value: str | Recurrence | None) -> str:
    if value is None:
        return ""
    key = str(value)
    return RECURRENCE_LABELS.get(key, key)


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


def coerce_kind(value: str | None) -> TareaKind:
    try:
        return TareaKind(value or TareaKind.TASK.value)
    except ValueError:
        return TareaKind.TASK


def coerce_recurrence(value: str | None) -> Recurrence | None:
    if not value:
        return None
    try:
        return Recurrence(value)
    except ValueError:
        return None
