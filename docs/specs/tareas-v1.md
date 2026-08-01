# Spec: tareas-v1 — Tareas, detalle y comentarios

Reemplaza el dominio “tickets” del MVP anterior. Recordatorio = tarea con `due_date`.

## Objetivo

Gestionar tareas personales: listado paginado, alta, detalle con comentarios, marcar DONE.

## Entidad Tarea

Igual que tickets-v1 (title, description, status, priority, due_date, tags, timestamps).

Etiquetas UI (valores internos en inglés):

| Valor | Español |
|-------|---------|
| PENDING | Pendiente |
| IN_PROGRESS | En progreso |
| BLOCKED | Bloqueada |
| DONE | Realizada |
| P1_HIGH | Alta |
| P2_MEDIUM | Media |
| P3_LOW | Baja |

## Comentario

| Campo | Tipo |
|-------|------|
| `id` | int |
| `tarea_id` | int FK |
| `user_id` | int FK |
| `body` | string 1–4000 |
| `created_at` | datetime |

## UI

- Lista `/` — título (link al detalle) + último comentario; PaginationBar
- **Editar nombre** en el detalle: botón “Editar nombre” solo si status ≠ DONE; `POST /tareas/{id}/titulo` / `PATCH /api/v1/tareas/{id}` rechazan tareas hechas
- Detalle `/tareas/{id}` — datos + hilo de comentarios + form agregar
- Acción “Marcar realizada” en el detalle (lista: card clickeable)

## API

- `GET/POST /api/v1/tareas`
- `PATCH /api/v1/tareas/{id}` — renombrar (`title`)
- `PATCH /api/v1/tareas/{id}/status`
- `GET/POST /api/v1/tareas/{id}/comentarios`
- Listado incluye `last_comment` (texto del comentario más reciente o `null`)

Paginación Remasa en listados de tareas (`docs/specs/list-pagination.md`).

## Notificaciones (ver `notificaciones-v1.md`)

Al crear, al comentar, al finalizar → mail al usuario dueño/admin.

## Trazabilidad

- CU: crear/listar/detalle-comentarios/marcar-done
- TC: `tc-tareas.md`
- Deprecada: `docs/specs/tickets-v1.md` (redirigir a esta)
