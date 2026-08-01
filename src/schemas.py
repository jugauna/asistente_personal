"""Esquemas Pydantic v2 — tareas y comentarios."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from src.models import TareaPriority, TareaStatus


class TareaCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    status: TareaStatus = TareaStatus.PENDING
    priority: TareaPriority = TareaPriority.P2_MEDIUM
    due_date: datetime | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def title_stripped(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title no puede estar vacío")
        return cleaned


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
    status: TareaStatus
    priority: TareaPriority
    due_date: datetime | None
    tags: list[str]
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
