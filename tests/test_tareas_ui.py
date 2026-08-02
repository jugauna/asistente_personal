"""UI tareas — TC-T05 / TC-T06 / T09–T11 / T14–T16."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_index_renders_tareas(auth_client: TestClient) -> None:
    """TC-T05."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Visible en UI"}).json()
    auth_client.post(
        f"/api/v1/tareas/{created['id']}/comentarios",
        json={"body": "Comentario en lista"},
    )
    response = auth_client.get("/?status=PENDING")
    assert response.status_code == 200
    assert "bottom-nav" in response.text
    assert "¿Qué estás buscando?" in response.text
    assert "tarea-card" in response.text
    assert "statuspending" in response.text or "bg-statuspending" in response.text or "Pendiente" in response.text
    assert "Abrir detalle" not in response.text
    assert "Visible en UI" in response.text
    assert "Comentario en lista" in response.text
    assert f'/tareas/{created["id"]}' in response.text
    assert "Editar nombre" not in response.text
    assert "kind-badge" in response.text
    assert "Tarea" in response.text


def test_index_defaults_to_pending(auth_client: TestClient) -> None:
    """TC-T05 — home redirige a pendientes."""
    response = auth_client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert "status=PENDING" in response.headers["location"]


def test_detalle_con_comentarios(auth_client: TestClient) -> None:
    """TC-T06."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Detalle"}).json()
    tid = created["id"]
    auth_client.post(f"/api/v1/tareas/{tid}/comentarios", json={"body": "Hola hilo"})
    response = auth_client.get(f"/tareas/{tid}")
    assert response.status_code == 200
    assert "Detalle" in response.text
    assert "Hola hilo" in response.text
    assert "comentarios" in response.text.lower()
    assert "Editar nombre" in response.text
    assert "Pendiente" in response.text
    assert "status-changer" in response.text
    assert "En curso" in response.text
    assert "Realizada" in response.text
    assert "Bloqueada" not in response.text
    assert "Media" not in response.text
    assert ">PENDING<" not in response.text
    assert "data-status=\"PENDING\"" in response.text
    assert "Registro" in response.text


def test_rename_from_detalle(auth_client: TestClient) -> None:
    """Renombrar desde el detalle (no desde el listado)."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Antes"}).json()
    tid = created["id"]
    response = auth_client.post(
        f"/tareas/{tid}/titulo",
        data={"title": "Después"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == f"/tareas/{tid}"
    detail = auth_client.get(f"/tareas/{tid}")
    assert "Después" in detail.text


def test_done_hides_edit_title(auth_client: TestClient) -> None:
    """Tarea hecha: sin botón editar nombre."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Cerrar"}).json()
    tid = created["id"]
    auth_client.patch(f"/api/v1/tareas/{tid}/status", json={"status": "DONE"})
    detail = auth_client.get(f"/tareas/{tid}")
    assert detail.status_code == 200
    assert "Editar nombre" not in detail.text
    assert "status-changer" in detail.text


def test_cannot_rename_done_tarea(auth_client: TestClient) -> None:
    created = auth_client.post("/api/v1/tareas", json={"title": "Hecha"}).json()
    tid = created["id"]
    auth_client.patch(f"/api/v1/tareas/{tid}/status", json={"status": "DONE"})
    api = auth_client.patch(f"/api/v1/tareas/{tid}", json={"title": "Nuevo"})
    assert api.status_code == 422
    ui = auth_client.post(f"/tareas/{tid}/titulo", data={"title": "Nuevo"})
    assert ui.status_code == 422


def test_ui_change_status(auth_client: TestClient) -> None:
    created = auth_client.post(
        "/api/v1/tareas", json={"title": "Cambiar estado", "priority": "P1_HIGH"}
    ).json()
    tid = created["id"]
    response = auth_client.post(
        f"/tareas/{tid}/status",
        data={"status": "IN_PROGRESS"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    detail = auth_client.get(f"/tareas/{tid}")
    assert "En curso" in detail.text


def test_reject_legacy_priority(auth_client: TestClient) -> None:
    response = auth_client.post(
        "/api/v1/tareas",
        json={"title": "Sin media", "priority": "P2_MEDIUM"},
    )
    assert response.status_code == 422


def test_done_hides_comentario_form(auth_client: TestClient) -> None:
    """TC-T14 UI."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Cerrada"}).json()
    tid = created["id"]
    auth_client.patch(f"/api/v1/tareas/{tid}/status", json={"status": "DONE"})
    detail = auth_client.get(f"/tareas/{tid}")
    assert "comentario-form" not in detail.text
    assert "comentarios-cerrados" in detail.text


def test_done_from_detalle_goes_home(auth_client: TestClient) -> None:
    """TC-T15."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Ir a inicio"}).json()
    tid = created["id"]
    response = auth_client.post(
        f"/tareas/{tid}/status",
        data={"status": "DONE"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/?status=PENDING"


def test_shows_created_at(auth_client: TestClient) -> None:
    """TC-T16."""
    created = auth_client.post("/api/v1/tareas", json={"title": "Con fecha"}).json()
    listed = auth_client.get("/?status=PENDING")
    assert "created-at" in listed.text
    assert "Registro" in listed.text
    detail = auth_client.get(f"/tareas/{created['id']}")
    assert "created-at" in detail.text
    assert "Registro" in detail.text


def test_ui_recordatorio_en_lista(auth_client: TestClient) -> None:
    auth_client.post(
        "/api/v1/tareas",
        json={"title": "Diario agua", "kind": "REMINDER", "recurrence": "DAILY"},
    )
    response = auth_client.get("/?status=PENDING")
    assert response.status_code == 200
    assert "Recordatorio" in response.text
    assert "Diario" in response.text
