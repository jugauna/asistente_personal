"""PWA / offline assets — TC-O01…O03."""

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
    assert "/static/js/htmx.min.js" in response.text
    assert "offline-banner" in response.text
