"""API tareas/comentarios — TC-T01…T04, T12–T14."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_create_tarea(auth_client: TestClient) -> None:
    """TC-T01."""
    response = auth_client.post(
        "/api/v1/tareas",
        json={"title": "Revisar backups", "priority": "P1_HIGH", "tags": ["infra"]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Revisar backups"
    assert body["status"] == "PENDING"
    assert body["kind"] == "TASK"


def test_list_tareas_paginated(auth_client: TestClient) -> None:
    """TC-T02."""
    for i in range(12):
        auth_client.post("/api/v1/tareas", json={"title": f"Tarea {i:02d}"})
    response = auth_client.get("/api/v1/tareas", params={"limit": 10, "offset": 0})
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 10
    assert body["total"] == 12


def test_mark_tarea_done(auth_client: TestClient) -> None:
    """TC-T03."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Cerrar sprint"}).json()
    response = auth_client.patch(
        f"/api/v1/tareas/{created['id']}/status",
        json={"status": "DONE"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "DONE"


def test_add_and_list_comentarios(auth_client: TestClient) -> None:
    """TC-T04."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Con hilo"}).json()
    tid = created["id"]
    add = auth_client.post(
        f"/api/v1/tareas/{tid}/comentarios",
        json={"body": "Primer comentario"},
    )
    assert add.status_code == 201
    assert add.json()["body"] == "Primer comentario"
    listed = auth_client.get(f"/api/v1/tareas/{tid}/comentarios")
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_rename_tarea(auth_client: TestClient) -> None:
    """TC-T07."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Viejo nombre"}).json()
    response = auth_client.patch(
        f"/api/v1/tareas/{created['id']}",
        json={"title": "Nombre nuevo"},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Nombre nuevo"
    listed = auth_client.get("/api/v1/tareas")
    titles = [i["title"] for i in listed.json()["items"]]
    assert "Nombre nuevo" in titles


def test_list_includes_last_comment(auth_client: TestClient) -> None:
    """TC-T08."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Con comentarios"}).json()
    tid = created["id"]
    auth_client.post(f"/api/v1/tareas/{tid}/comentarios", json={"body": "Primero"})
    auth_client.post(f"/api/v1/tareas/{tid}/comentarios", json={"body": "Ultimo comentario visible"})
    listed = auth_client.get("/api/v1/tareas")
    item = next(i for i in listed.json()["items"] if i["id"] == tid)
    assert item["last_comment"] == "Ultimo comentario visible"


def test_create_recordatorio(auth_client: TestClient) -> None:
    """TC-T12."""
    response = auth_client.post(
        "/api/v1/tareas",
        json={
            "title": "Tomar vitaminas",
            "kind": "REMINDER",
            "recurrence": "DAILY",
            "priority": "P3_LOW",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["kind"] == "REMINDER"
    assert body["recurrence"] == "DAILY"
    assert body["status"] == "PENDING"
    assert body["next_due_at"] is not None


def test_completar_ocurrencia(auth_client: TestClient) -> None:
    """TC-T13."""
    created = auth_client.post(
        "/api/v1/tareas",
        json={"title": "Riego", "kind": "REMINDER", "recurrence": "DAILY"},
    ).json()
    before = created["next_due_at"]
    response = auth_client.post(f"/api/v1/tareas/{created['id']}/completar-ocurrencia")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["kind"] == "REMINDER"
    assert body["last_completed_at"] is not None
    assert body["next_due_at"] != before
    assert body["next_due_at"] > before


def test_cannot_comment_done_tarea(auth_client: TestClient) -> None:
    """TC-T14."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Sin más comentarios"}).json()
    tid = created["id"]
    auth_client.patch(f"/api/v1/tareas/{tid}/status", json={"status": "DONE"})
    response = auth_client.post(
        f"/api/v1/tareas/{tid}/comentarios",
        json={"body": "No debería"},
    )
    assert response.status_code == 422
