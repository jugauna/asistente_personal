# TC — Offline PWA

## TC-O01 Manifest y SW
- GET `/manifest.webmanifest` 200 · GET `/sw.js` 200
- `tests/test_offline_pwa.py::test_manifest_and_sw`

## TC-O02 Estáticos self-hosted
- GET `/static/js/htmx.min.js` 200 · GET `/static/js/offline.js` 200
- `tests/test_offline_pwa.py::test_static_offline_assets`

## TC-O03 Index registra SW
- GET `/` (auth) contiene `serviceWorker` / `offline.js`
- `tests/test_offline_pwa.py::test_index_registers_sw`

## TC-O04 Outbox en cliente
- `offline.js` define `outbox`, `flushOutbox` / enqueue, resumen desplegable y rutas `/api/v1/tareas`
- `tests/test_offline_pwa.py::test_offline_js_has_outbox`

## TC-O05 API mutaciones (flush target)
- POST `/api/v1/tareas` · PATCH status DONE · POST comentarios (auth)
- `tests/test_offline_pwa.py::test_api_mutations_for_outbox`
