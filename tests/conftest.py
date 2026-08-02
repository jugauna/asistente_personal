"""Fixtures — DB temporal, auth seed, mail outbox."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("DIGEST_ENABLED", "false")
    monkeypatch.setenv("MAIL_ENABLED", "true")
    monkeypatch.setenv("SMTP_HOST", "")
    monkeypatch.setenv("ADMIN_EMAIL", "admin@asistente.local")
    monkeypatch.setenv("ADMIN_PASSWORD", "admin-change-me")
    monkeypatch.setenv("SESSION_SECRET", "test-session-secret")
    monkeypatch.setenv("APP_BASE_URL", "http://testserver")

    from src import db, mail
    from src.main import app

    mail.clear_outbox()
    db.init_db()
    with TestClient(app) as test_client:
        yield test_client
    mail.clear_outbox()


@pytest.fixture()
def auth_client(client: TestClient) -> TestClient:
    response = client.post(
        "/login",
        data={
            "email": "admin@asistente.local",
            "password": "admin-change-me",
            "next": "/",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    return client
