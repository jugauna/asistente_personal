# Spec: notificaciones-v1 — Mail (Resend HTTPS / SMTP)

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

## Transportes

### 1) Resend (recomendado en Railway)

Railway / muchos PaaS **no alcanzan** SMTP de Gmail (`587`/`465` → timeout). Usar HTTPS:

```
RESEND_API_KEY=re_...
SMTP_FROM=Asistente <onboarding@resend.dev>
# o un from de dominio verificado en Resend
MAIL_ENABLED=true
APP_BASE_URL=https://tu-app.up.railway.app
```

Prioridad: si hay `RESEND_API_KEY`, se usa Resend y se ignora SMTP.

### 2) SMTP (local / redes que permiten salida SMTP)

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=
SMTP_TLS=true
MAIL_ENABLED=true
```

- `SMTP_PASSWORD`: se normalizan espacios (app passwords de Gmail).
- Conexión SMTP **solo IPv4**.
- Puerto `465` o `SMTP_SSL=true` → SSL implícito.

### Común

- Sin `RESEND_API_KEY` ni `SMTP_HOST` → solo outbox/log.
- Eventos de UI: envío en **background**. Digest: síncrono (`wait=True`).
- `APP_BASE_URL` = URL pública para links de reset y mails.
- Tests: outbox en memoria / mock (no red real).

## Digest

- Job diario a `DIGEST_HOUR` (hora local `DIGEST_TZ`)
- Solo si existe ≥1 tarea con status ≠ DONE
- Idempotencia: no reenviar el mismo día (`digest_log`)

## Trazabilidad

- TC: `tc-notificaciones.md`
