"""Auth — TC-A01…A04."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src import db, mail


def test_login_ok(client: TestClient) -> None:
    """TC-A01."""
    response = client.post(
        "/login",
        data={"email": "admin@asistente.local", "password": "admin-change-me", "next": "/"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert client.cookies.get("asistente_session")


def test_login_invalid(client: TestClient) -> None:
    """TC-A02."""
    response = client.post(
        "/login",
        data={"email": "admin@asistente.local", "password": "wrong-password", "next": "/"},
        follow_redirects=False,
    )
    assert response.status_code == 401
    assert "incorrectos" in response.text.lower() or "incorrectos" in response.text


def test_requires_login(client: TestClient) -> None:
    """TC-A03."""
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert "/login" in response.headers["location"]
    api = client.get("/api/v1/tareas")
    assert api.status_code == 401


def test_password_reset_flow(client: TestClient) -> None:
    """TC-A04."""
    mail.clear_outbox()
    response = client.post("/recuperar-clave", data={"email": "admin@asistente.local"})
    assert response.status_code == 200
    assert mail.OUTBOX, "debe encolar mail de reset"
    body = mail.OUTBOX[-1]["body"]
    assert "restablecer-clave?token=" in body
    token = body.split("token=")[1].split()[0].strip()

    reset = client.post(
        "/restablecer-clave",
        data={
            "token": token,
            "password": "nueva-clave-99",
            "password_confirm": "nueva-clave-99",
        },
        follow_redirects=False,
    )
    assert reset.status_code == 303

    bad = client.post(
        "/login",
        data={"email": "admin@asistente.local", "password": "admin-change-me", "next": "/"},
        follow_redirects=False,
    )
    assert bad.status_code == 401

    ok = client.post(
        "/login",
        data={"email": "admin@asistente.local", "password": "nueva-clave-99", "next": "/"},
        follow_redirects=False,
    )
    assert ok.status_code == 303
    # sanity DB
    user = db.get_user_by_email("admin@asistente.local")
    assert user is not None


def test_seed_syncs_env_credentials(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """ADMIN_* del .env se aplican aunque el usuario seed ya exista."""
    monkeypatch.setenv("ADMIN_EMAIL", "admin@juan.local")
    monkeypatch.setenv("ADMIN_PASSWORD", "12345678")
    monkeypatch.setenv("ADMIN_NAME", "Juan")
    synced = db.ensure_seed_user()
    assert synced is not None
    assert synced["email"] == "admin@juan.local"
    assert synced["full_name"] == "Juan"
    assert db.get_user_by_email("admin@asistente.local") is None

    ok = client.post(
        "/login",
        data={"email": "admin@juan.local", "password": "12345678", "next": "/"},
        follow_redirects=False,
    )
    assert ok.status_code == 303

    bad = client.post(
        "/login",
        data={"email": "admin@asistente.local", "password": "admin-change-me", "next": "/"},
        follow_redirects=False,
    )
    assert bad.status_code == 401
