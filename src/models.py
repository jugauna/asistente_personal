"""Enums de dominio — tareas."""

from enum import StrEnum


class TareaStatus(StrEnum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    BLOCKED = "BLOCKED"
    DONE = "DONE"


class TareaPriority(StrEnum):
    P1_HIGH = "P1_HIGH"
    P2_MEDIUM = "P2_MEDIUM"
    P3_LOW = "P3_LOW"


STATUS_LABELS: dict[str, str] = {
    TareaStatus.PENDING: "Pendiente",
    TareaStatus.IN_PROGRESS: "En progreso",
    TareaStatus.BLOCKED: "Bloqueada",
    TareaStatus.DONE: "Realizada",
}

PRIORITY_LABELS: dict[str, str] = {
    TareaPriority.P1_HIGH: "Alta",
    TareaPriority.P2_MEDIUM: "Media",
    TareaPriority.P3_LOW: "Baja",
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
