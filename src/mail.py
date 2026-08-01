"""Envío de correo SMTP (mockeable)."""

from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage

log = logging.getLogger(__name__)

# Buffer para tests / modo sin SMTP
OUTBOX: list[dict[str, str]] = []


def mail_enabled() -> bool:
    if os.getenv("MAIL_ENABLED", "true").strip().lower() in {"0", "false", "no"}:
        return False
    return True


def clear_outbox() -> None:
    OUTBOX.clear()


def send_email(*, to: str, subject: str, body: str) -> bool:
    """Envía mail. Sin SMTP_HOST: solo outbox + log. Retorna True si 'enviado' (o simulado)."""
    message = {"to": to, "subject": subject, "body": body}
    OUTBOX.append(message)

    if not mail_enabled():
        log.info("MAIL disabled — queued: %s → %s", subject, to)
        return True

    host = os.getenv("SMTP_HOST", "").strip()
    if not host:
        log.info("SMTP_HOST vacío — mail en outbox: %s → %s", subject, to)
        return True

    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    from_addr = os.getenv("SMTP_FROM", user or "noreply@localhost").strip()
    use_tls = os.getenv("SMTP_TLS", "true").strip().lower() not in {"0", "false", "no"}

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to
    msg.set_content(body)

    try:
        with smtplib.SMTP(host, port, timeout=20) as smtp:
            if use_tls:
                smtp.starttls()
            if user:
                smtp.login(user, password)
            smtp.send_message(msg)
        log.info("Mail enviado: %s → %s", subject, to)
        return True
    except OSError as exc:
        log.exception("Fallo SMTP: %s", exc)
        return False
