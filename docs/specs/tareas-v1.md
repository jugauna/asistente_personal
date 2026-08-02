# Spec: tareas-v1 — Tareas, recordatorios, detalle y comentarios

Reemplaza el dominio “tickets” del MVP anterior. Las tareas one-shot y los recordatorios recurrentes comparten listado y comentarios; se distinguen por `kind`.

## Objetivo

Gestionar ítems personales: listado paginado mixto (tareas + recordatorios), alta, detalle con comentarios, estado (tareas) y cumplimiento de ocurrencia (recordatorios).

## Entidad (tabla `tareas`)

| Campo | Tipo | Notas |
|-------|------|--------|
| `id` | int | PK |
| `title` | string 1–150 | |
| `description` | string? | |
| `kind` | `TASK` \| `REMINDER` | Default `TASK` |
| `status` | PENDING / IN_PROGRESS / DONE | Recordatorios permanecen `PENDING` |
| `priority` | P1_HIGH / P3_LOW | Solo Alta/Baja; fija al crear |
| `due_date` | datetime? | Solo **tareas**: vencimiento one-shot opcional |
| `recurrence` | DAILY / WEEKLY / MONTHLY? | Obligatorio si `REMINDER` |
| `recurrence_day` | int? | WEEKLY: 0=lun…6=dom; MONTHLY: día 1–31 |
| `next_due_at` | datetime? | Próxima ocurrencia del recordatorio |
| `last_completed_at` | datetime? | Última vez que se cumplió una ocurrencia |
| `tags` | list[str] | |
| `created_at` / `updated_at` | datetime | Fecha de registro visible en UI |

Etiquetas UI (valores internos en inglés):

| Valor | Español |
|-------|---------|
| PENDING | Pendiente |
| IN_PROGRESS | En curso |
| DONE | Realizada |
| TASK | Tarea |
| REMINDER | Recordatorio |
| DAILY | Diario |
| WEEKLY | Semanal |
| MONTHLY | Mensual |
| P1_HIGH | Alta |
| P3_LOW | Baja |

### Tarea (`kind=TASK`)

- Prioridad solo Alta/Baja al crear; no se edita después.
- Estado en detalle: Pendiente / En curso / Realizada.
- `due_date` opcional (vencimiento); **no** implica recordatorio.
- Editar nombre solo si status ≠ DONE.
- Comentarios: lectura siempre; alta **bloqueada** si DONE (API 422 + UI sin form).

### Recordatorio (`kind=REMINDER`)

- Recurrencia obligatoria: diario / semanal / mensual.
- Cumplir ocurrencia: actualiza `last_completed_at` y **regenera** `next_due_at` (no pasa a DONE).
- Comentarios iguales que tareas (siempre permitidos mientras no esté archivado; archivo fuera de alcance).
- Editar nombre permitido (no usan DONE).

## Comentario

| Campo | Tipo |
|-------|------|
| `id` | int |
| `tarea_id` | int FK |
| `user_id` | int FK |
| `body` | string 1–4000 |
| `created_at` | datetime |

## UI

- Lista `/` — default **Pendientes** (`status=PENDING`); redirect si falta el query.
- Cards mixtas con badge **Tarea** / **Recordatorio**; mostrar `created_at` (registro) y vencimiento o “próxima” + frecuencia.
- PaginationBar Remasa (`limit`/`offset`/`total`, pageSize 10/25/50, default 10).
- Detalle `/tareas/{id}` — datos, comentarios, estado (tarea) o “Cumplir” (recordatorio).
- Marcar tarea **Realizada desde detalle** → redirect a `/?status=PENDING`.
- Cumplir recordatorio desde detalle → misma redirect a inicio pendientes.
- Prioridad visible (solo lectura) en detalle.

## Filtro de estado (lista mixta)

| Filtro | Incluye |
|--------|---------|
| PENDING | Tareas PENDING + todos los recordatorios |
| IN_PROGRESS | Solo tareas IN_PROGRESS |
| DONE | Solo tareas DONE |
| (vacío / Todas) | Todo |

Orden: urgencia (`next_due_at` o `due_date` ASC, nulls last) → prioridad → `created_at` DESC.

## API

- `GET/POST /api/v1/tareas` — create acepta `kind` + campos de recurrencia
- `PATCH /api/v1/tareas/{id}` — renombrar; rechaza si TASK+DONE
- `PATCH /api/v1/tareas/{id}/status` — solo sentido para TASK
- `POST /api/v1/tareas/{id}/completar-ocurrencia` — solo REMINDER; regenera `next_due_at`
- `GET/POST /api/v1/tareas/{id}/comentarios` — POST rechaza si TASK+DONE
- Listado incluye `last_comment`, `kind`, recurrencia, `next_due_at`, `created_at`

## Fuera de alcance

- Convertir tarea ↔ recordatorio
- Migrar `due_date` históricos a recurrencia
- Pausar / archivar recordatorio
- Infinite scroll u otros page sizes

## Trazabilidad

- CU: `docs/casos-de-uso/`
- TC: `docs/casos-de-prueba/tc-tareas.md`
