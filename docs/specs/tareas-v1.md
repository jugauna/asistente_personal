# Spec: tareas-v1 — Tareas, detalle y comentarios

Reemplaza el dominio “tickets” del MVP anterior. Recordatorio = tarea con `due_date`.

## Objetivo

Gestionar tareas personales: listado paginado, alta, detalle con comentarios, cambiar estado.

## Entidad Tarea

Igual que tickets-v1 (title, description, status, priority, due_date, tags, timestamps).

Etiquetas UI (valores internos en inglés):

| Valor | Español |
|-------|---------|
| PENDING | Pendiente |
| IN_PROGRESS | En curso |
| DONE | Realizada |
| P1_HIGH | Alta |
| P3_LOW | Baja |

- Prioridad solo **Alta/Baja**, se elige al **crear**; no se edita después.
- Estado se cambia en el **detalle** (Pendiente / En curso / Realizada).

## Comentario

| Campo | Tipo |
|-------|------|
| `id` | int |
| `tarea_id` | int FK |
| `user_id` | int FK |
| `body` | string 1–4000 |
| `created_at` | datetime |

## UI

- Lista `/` — card clickeable al detalle + badge de estado; PaginationBar
- **Editar nombre** en el detalle solo si status ≠ DONE
- Detalle `/tareas/{id}` — selector de estado + hilo de comentarios
- Prioridad visible (solo lectura) en detalle

## API

- `GET/POST /api/v1/tareas`
- `PATCH /api/v1/tareas/{id}` — renombrar (`title`); rechaza si DONE
- `PATCH /api/v1/tareas/{id}/status` — Pendiente / En curso / Realizada
- `GET/POST /api/v1/tareas/{id}/comentarios`
- Listado incluye `last_comment`

Paginación Remasa en listados de tareas (`docs/specs/list-pagination.md`).

## Trazabilidad

- CU: `docs/casos-de-uso/`
- TC: `docs/casos-de-prueba/tc-tareas.md`
