"""PWA / offline assets — TC-O01…O05."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_manifest_and_sw(client: TestClient) -> None:
    """TC-O01."""
    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert "Asistente" in manifest.text
    assert "application/manifest+json" in manifest.headers.get("content-type", "")

    sw = client.get("/sw.js")
    assert sw.status_code == 200
    assert "asistente-shell" in sw.text
    assert sw.headers.get("service-worker-allowed") == "/"


def test_static_offline_assets(client: TestClient) -> None:
    """TC-O02."""
    htmx = client.get("/static/js/htmx.min.js")
    assert htmx.status_code == 200
    assert len(htmx.content) > 1000

    offline = client.get("/static/js/offline.js")
    assert offline.status_code == 200
    assert "indexedDB" in offline.text

    icon = client.get("/static/icons/icon-192.png")
    assert icon.status_code == 200
    assert icon.content[:4] == b"\x89PNG"


def test_index_registers_sw(auth_client: TestClient) -> None:
    """TC-O03."""
    response = auth_client.get("/")
    assert response.status_code == 200
    assert 'rel="manifest"' in response.text
    assert "/static/js/offline.js" in response.text
    assert "offline-banner" in response.text
    assert "outbox-panel" in response.text
    assert "bottom-nav" in response.text
    assert "Asistente" in response.text


def test_offline_js_has_outbox(client: TestClient) -> None:
    """TC-O04."""
    offline = client.get("/static/js/offline.js")
    assert offline.status_code == 200
    text = offline.text
    assert 'OUTBOX = "outbox"' in text or 'OUTBOX="outbox"' in text
    assert "flushOutbox" in text
    assert "enqueueOutbox" in text
    assert "summarizeOutboxEntry" in text
    assert "openTareaOffline" in text
    assert "htmx.process" in text or "reprocessHtmx" in text
    assert "/api/v1/tareas" in text
    assert '"DONE"' in text or "status: \"DONE\"" in text or 'status: "DONE"' in text


def test_api_mutations_for_outbox(auth_client: TestClient) -> None:
    """TC-O05 — endpoints que consume el flush del outbox."""
    created = auth_client.post(
        "/api/v1/tareas",
        json={"title": "Outbox create target", "priority": "P3_LOW"},
    )
    assert created.status_code == 201
    tid = created.json()["id"]

    done = auth_client.patch(f"/api/v1/tareas/{tid}/status", json={"status": "DONE"})
    assert done.status_code == 200
    assert done.json()["status"] == "DONE"

    other = auth_client.post("/api/v1/tareas", json={"title": "Outbox comment target"}).json()
    comment = auth_client.post(
        f"/api/v1/tareas/{other['id']}/comentarios",
        json={"body": "Desde outbox flush"},
    )
    assert comment.status_code == 201
    assert comment.json()["body"] == "Desde outbox flush"
