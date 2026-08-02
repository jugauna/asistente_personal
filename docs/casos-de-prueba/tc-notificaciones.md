# TC — Notificaciones

## TC-N01 Crear dispara mail
- Mock `send_email` · Crear tarea · Entonces 1 llamada con asunto de creación
- `tests/test_notificaciones.py::test_mail_on_create`

## TC-N02 Comentario dispara mail
- `tests/test_notificaciones.py::test_mail_on_comment`

## TC-N03 DONE dispara mail
- `tests/test_notificaciones.py::test_mail_on_done`

## TC-N05 Resend HTTPS (Railway)
- Con `RESEND_API_KEY`, `_deliver` usa Resend y no SMTP
- `tests/test_mail.py::test_deliver_prefers_resend`
- `tests/test_mail.py::test_deliver_resend_posts_https`
