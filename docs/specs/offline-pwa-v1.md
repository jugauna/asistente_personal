# Spec: offline-pwa-v1 — PWA, lectura offline y outbox (patrón Pescio)

## Objetivo

App instalable en el celular, lectura de la **última lista de tareas** vista online, y **escritura diferida** (crear / DONE / comentarios) vía outbox IndexedDB cuando no hay red.

## Alcance

### Fase 1–2 (shell + lectura)
- `manifest.webmanifest` + íconos + Service Worker
- Precache shell (`/`, estáticos, login)
- APIs `/api/` y mutaciones: **solo red** (no cachea el SW)
- IndexedDB: última página de lista (`html` + meta)
- Banner offline
- Offline: sin paginar / filtrar (deshabilitado)

### Fase 3 (outbox)
- Store `outbox` en IndexedDB (FIFO, auto-id)
- Offline se puede: **abrir detalle** (cache IndexedDB o resumen de lista), **crear**, **marcar DONE**, **comentar**
- Contador de pendientes con **resumen desplegable** (nueva / hecha / comentario)
- Al reconectar: `flushOutbox` → `POST/PATCH /api/v1/...` → reload lista
- Borradores locales de create aparecen al inicio de la lista cacheada (badge “Pendiente de sync”)
- DONE/comentario solo sobre tareas con **id de servidor** (no sobre borradores locales aún no sincronizados)
- Tras restaurar lista offline se llama `htmx.process` y hay click-delegation para “Marcar realizada”

## Fuera de alcance

- Cachear todas las páginas de lista
- Editar título offline
- Resolver conflictos 409 en UI (entrada permanece en outbox)
- Encadenar DONE sobre un create local en la misma sesión offline (requiere id servidor)

## Comportamiento

### Online
1. Al cargar `/` o tras HTMX de lista, guardar snapshot en IndexedDB.
2. SW cachea assets y navegación (network-first con fallback).
3. Mutaciones van por HTMX / forms como siempre.

### Offline
1. Banner: “Sin conexión — mostrando última lista…” + `N pendientes de sync` si hay outbox.
2. Mostrar snapshot de lista; crear/DONE/comentario se encolan.
3. Controles de filtros/paginación deshabilitados.

### Reconexión
1. `flushOutbox` en orden FIFO contra `/api/v1/tareas` (JSON, credentials).
2. Si una entrada falla, se detiene el flush; el resto permanece.
3. Tras flush OK (o outbox vacío), reload de la página.

## Trazabilidad

- CU: `docs/casos-de-uso/offline-lista.md`
- TC: `docs/casos-de-prueba/tc-offline-pwa.md`
- Ref. Pescio: `offline-ultima-pagina.md` / `@pescio/offline` (`enqueueOutbox` / `flushOutbox`)
