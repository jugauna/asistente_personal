"""Esquemas Pydantic v2 — tareas, recordatorios y comentarios."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from src.models import Recurrence, TareaKind, TareaPriority, TareaStatus


class TareaCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    kind: TareaKind = TareaKind.TASK
    status: TareaStatus = TareaStatus.PENDING
    priority: TareaPriority = TareaPriority.P3_LOW
    due_date: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    recurrence: Recurrence | None = None
    recurrence_day: int | None = Field(default=None, ge=0, le=31)
    next_due_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def title_stripped(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title no puede estar vacío")
        return cleaned

    @model_validator(mode="after")
    def validate_kind_fields(self) -> TareaCreate:
        if self.kind == TareaKind.REMINDER:
            if self.recurrence is None:
                raise ValueError("recurrence es obligatorio para recordatorios")
            if self.recurrence == Recurrence.WEEKLY and self.recurrence_day is None:
                raise ValueError("recurrence_day (0=lun…6=dom) es obligatorio para semanal")
            if self.recurrence == Recurrence.MONTHLY and self.recurrence_day is None:
                # default día actual se aplica en capa de servicio; permitir None
                pass
            if self.due_date is not None:
                # due_date no aplica a recordatorios; se ignora o se usa como first due via next_due_at
                pass
        else:
            if self.recurrence is not None:
                raise ValueError("recurrence solo aplica a recordatorios")
        return self


class TareaStatusUpdate(BaseModel):
    status: TareaStatus


class TareaTitleUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=150)

    @field_validator("title")
    @classmethod
    def title_stripped(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title no puede estar vacío")
        return cleaned


class TareaOut(BaseModel):
    id: int
    title: str
    description: str | None
    kind: TareaKind = TareaKind.TASK
    status: TareaStatus
    priority: TareaPriority
    due_date: datetime | None
    tags: list[str]
    recurrence: Recurrence | None = None
    recurrence_day: int | None = None
    next_due_at: datetime | None = None
    last_completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    last_comment: str | None = None


class TareaListResponse(BaseModel):
    items: list[TareaOut]
    total: int
    limit: int
    offset: int


class ComentarioCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)

    @field_validator("body")
    @classmethod
    def body_stripped(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("body no puede estar vacío")
        return cleaned


class ComentarioOut(BaseModel):
    id: int
    tarea_id: int
    user_id: int
    body: str
    created_at: datetime
    author_email: str | None = None
