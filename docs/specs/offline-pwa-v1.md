# Spec: offline-pwa-v1 — PWA e lectura offline (patrón Pescio)

## Objetivo

App instalable en el celular y lectura de la **última lista de tareas** vista online cuando no hay red.

## Alcance (v1)

- `manifest.webmanifest` + íconos + Service Worker
- Precache shell (`/`, estáticos, login)
- APIs `/api/` y mutaciones: **solo red** (no cachea el SW)
- IndexedDB: última página de lista (`items` + HTML del panel + meta)
- Banner offline tipo Pescio
- Offline: sin paginar / filtrar / crear (deshabilitado)

## Fuera de alcance (v1)

- Outbox de escritura (crear/DONE/comentarios) — Fase 3
- Cachear todas las páginas de lista
- Sync de detalle/comentarios offline

## Comportamiento

### Online
1. Al cargar `/` o tras HTMX de lista, guardar snapshot en IndexedDB.
2. SW cachea assets y navegación (network-first con fallback).

### Offline
1. Banner: “Sin conexión — mostrando última lista sincronizada…”
2. Mostrar snapshot de lista; links a detalle pueden fallar si no hay caché de página.
3. Controles de alta/filtros/paginación deshabilitados.

## Trazabilidad

- CU: `docs/casos-de-uso/offline-lista.md`
- TC: `docs/casos-de-prueba/tc-offline-pwa.md`
- Ref. Pescio: `offline-ultima-pagina.md` / `@pescio/offline`
