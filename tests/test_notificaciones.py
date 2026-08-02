"""Notificaciones — TC-N01…N04 (mail mockeado vía outbox)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src import db, mail
from src.notifications import run_morning_digest


def test_mail_on_create(auth_client: TestClient) -> None:
    """TC-N01."""
    mail.clear_outbox()
    auth_client.post("/api/v1/tareas", json={"title": "Mail create"})
    assert any("Nueva tarea" in m["subject"] for m in mail.OUTBOX)


def test_mail_on_comment(auth_client: TestClient) -> None:
    """TC-N02."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Mail comment"}).json()
    mail.clear_outbox()
    auth_client.post(
        f"/api/v1/tareas/{created['id']}/comentarios",
        json={"body": "Nota"},
    )
    assert any("Comentario" in m["subject"] for m in mail.OUTBOX)


def test_mail_on_done(auth_client: TestClient) -> None:
    """TC-N03."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Mail done"}).json()
    mail.clear_outbox()
    auth_client.patch(f"/api/v1/tareas/{created['id']}/status", json={"status": "DONE"})
    assert any("finalizada" in m["subject"].lower() for m in mail.OUTBOX)


def test_digest_idempotent(auth_client: TestClient) -> None:
    """TC-N04."""
    auth_client.post("/api/v1/tareas", json={"title": "Pendiente digest"})
    mail.clear_outbox()
    assert run_morning_digest(force=True) is True
    assert any("Digest" in m["subject"] for m in mail.OUTBOX)
    mail.clear_outbox()
    assert run_morning_digest(force=False) is False
    assert mail.OUTBOX == []
    # force again same day still blocked by digest_log unless force bypasses — force=True skips day check
    assert run_morning_digest(force=True) is True
