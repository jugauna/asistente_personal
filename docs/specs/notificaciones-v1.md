# Spec: notificaciones-v1 — Mail SMTP

## Objetivo

Avisar por email eventos de tareas y un digest matutino.

## Eventos

| Evento | Cuándo | Contenido |
|--------|--------|-----------|
| `tarea_creada` | Tras crear tarea | Título, prioridad, due_date |
| `comentario_nuevo` | Tras agregar comentario | Título tarea + excerpt comentario |
| `tarea_finalizada` | Status → DONE | Título |
| `digest_matutino` | Cron diario si hay tareas no DONE | Listado título/prioridad/due |

Destinatario MVP: email del usuario autenticado / admin seed.

## SMTP (`.env`)

```
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=
SMTP_TLS=true
MAIL_ENABLED=true
DIGEST_HOUR=7
DIGEST_TZ=America/Argentina/Buenos_Aires
APP_BASE_URL=http://localhost:8000
```

- Si `MAIL_ENABLED=false` o `SMTP_HOST` vacío → **no envía**; registra en log / buffer de prueba.
- `SMTP_PASSWORD`: se normalizan espacios (Gmail muestra app passwords como `xxxx xxxx xxxx xxxx`).
- Conexión SMTP **solo IPv4** (evita `Network unreachable` / errno 101 en Railway y otros PaaS).
- Puerto `465` o `SMTP_SSL=true` → `SMTP_SSL`; `587` + `SMTP_TLS=true` → STARTTLS.
- SMTP de eventos de UI va en **background** (no bloquea crear/DONE/comentario). Digest usa envío síncrono.
- `APP_BASE_URL` debe ser la URL pública (Railway) para links de reset y mails.
- Tests: outbox en memoria / mockear `src.mail.send_email` (no SMTP real).

## Digest

- Job diario a `DIGEST_HOUR` (hora local `DIGEST_TZ`)
- Solo si existe ≥1 tarea con status ≠ DONE
- Idempotencia: no reenviar el mismo día (`digest_log`)

## Trazabilidad

- TC: `tc-notificaciones.md`
