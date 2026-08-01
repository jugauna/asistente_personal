# TC — Notificaciones

## TC-N01 Crear dispara mail
- Mock `send_email` · Crear tarea · Entonces 1 llamada con asunto de creación
- `tests/test_notificaciones.py::test_mail_on_create`

## TC-N02 Comentario dispara mail
- `tests/test_notificaciones.py::test_mail_on_comment`

## TC-N03 DONE dispara mail
- `tests/test_notificaciones.py::test_mail_on_done`

## TC-N04 Digest solo si hay pendientes
- Con tareas no DONE · `run_morning_digest` · mail enviado; segunda vez mismo día no reenvía
- `tests/test_notificaciones.py::test_digest_idempotent`
