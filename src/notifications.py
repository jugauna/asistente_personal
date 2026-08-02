"""Notificaciones de dominio vía mail."""

from __future__ import annotations

import os
from typing import Any

from src import db
from src.mail import send_email
from src.models import priority_label, status_label


def _base_url() -> str:
    return os.getenv("APP_BASE_URL", "http://localhost:8000").rstrip("/")


def _notify_to(user_email: str | None = None) -> str | None:
    return user_email or db.first_active_user_email()


def notify_tarea_creada(tarea: dict[str, Any], *, to: str | None = None) -> bool:
    dest = _notify_to(to)
    if not dest:
        return False
    due = tarea.get("due_date") or "—"
    body = (
        f"Se creó la tarea #{tarea['id']}: {tarea['title']}\n"
        f"Prioridad: {priority_label(tarea['priority'])}\n"
        f"Estado: {status_label(tarea['status'])}\n"
        f"Vencimiento: {due}\n"
        f"Ver: {_base_url()}/tareas/{tarea['id']}\n"
    )
    return send_email(to=dest, subject=f"[Asistente] Nueva tarea: {tarea['title']}", body=body)


def notify_comentario_nuevo(
    tarea: dict[str, Any],
    comentario: dict[str, Any],
    *,
    to: str | None = None,
) -> bool:
    dest = _notify_to(to)
    if not dest:
        return False
    excerpt = comentario["body"][:200]
    body = (
        f"Nuevo comentario en tarea #{tarea['id']}: {tarea['title']}\n"
        f"De: {comentario.get('author_email') or 'usuario'}\n\n"
        f"{excerpt}\n\n"
        f"Ver: {_base_url()}/tareas/{tarea['id']}\n"
    )
    return send_email(
        to=dest,
        subject=f"[Asistente] Comentario en: {tarea['title']}",
        body=body,
    )


def notify_tarea_finalizada(tarea: dict[str, Any], *, to: str | None = None) -> bool:
    dest = _notify_to(to)
    if not dest:
        return False
    body = (
        f"La tarea #{tarea['id']} fue marcada como DONE.\n"
        f"Título: {tarea['title']}\n"
        f"Ver: {_base_url()}/tareas/{tarea['id']}\n"
    )
    return send_email(
        to=dest,
        subject=f"[Asistente] Tarea finalizada: {tarea['title']}",
        body=body,
    )


def notify_password_reset(email: str, raw_token: str) -> bool:
    link = f"{_base_url()}/restablecer-clave?token={raw_token}"
    body = (
        "Recibimos una solicitud para restablecer tu contraseña.\n\n"
        f"Abrí este enlace (válido por tiempo limitado):\n{link}\n\n"
        "Si no fuiste vos, ignorá este mensaje.\n"
    )
    return send_email(to=email, subject="[Asistente] Restablecer contraseña", body=body)


def run_morning_digest(*, force: bool = False) -> bool:
    """Envía listado de tareas abiertas una vez por día local."""
    from zoneinfo import ZoneInfo

    tz_name = os.getenv("DIGEST_TZ", "America/Argentina/Buenos_Aires")
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("UTC")
    today = datetime_today(tz)
    if not force and db.digest_already_sent(today):
        return False
    open_items = db.list_open_tareas()
    if not open_items:
        return False
    dest = _notify_to()
    if not dest:
        return False
    lines = [
        f"- [{priority_label(t['priority'])}] #{t['id']} {t['title']} ({status_label(t['status'])})"
        for t in open_items
    ]
    body = (
        f"Digest matutino — {today}\n"
        f"Tareas abiertas ({len(open_items)}):\n\n"
        + "\n".join(lines)
        + f"\n\nAbrí el asistente: {_base_url()}/\n"
    )
    ok = send_email(
        to=dest,
        subject=f"[Asistente] Digest matutino ({len(open_items)} tareas)",
        body=body,
        wait=True,
    )
    if ok:
        db.mark_digest_sent(today)
    return ok


def datetime_today(tz: Any) -> str:
    from datetime import datetime

    return datetime.now(tz).date().isoformat()
