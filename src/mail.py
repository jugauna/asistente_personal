"""Envío de correo SMTP (mockeable)."""

from __future__ import annotations

import logging
import os
import smtplib
import threading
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


def _smtp_password() -> str:
    """Gmail muestra app passwords con espacios; SMTP espera sin espacios."""
    return "".join(os.getenv("SMTP_PASSWORD", "").split())


def _deliver_smtp(*, to: str, subject: str, body: str) -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    if not host:
        return True

    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "").strip()
    password = _smtp_password()
    from_addr = os.getenv("SMTP_FROM", user or "noreply@localhost").strip()
    use_tls = os.getenv("SMTP_TLS", "true").strip().lower() not in {"0", "false", "no"}

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to
    msg.set_content(body)

    try:
        with smtplib.SMTP(host, port, timeout=12) as smtp:
            smtp.ehlo()
            if use_tls:
                smtp.starttls()
                smtp.ehlo()
            if user:
                smtp.login(user, password)
            smtp.send_message(msg)
        log.info("Mail enviado: %s → %s", subject, to)
        return True
    except (OSError, smtplib.SMTPException) as exc:
        log.exception("Fallo SMTP (%s): %s", type(exc).__name__, exc)
        return False


def send_email(*, to: str, subject: str, body: str, wait: bool = False) -> bool:
    """Encola en outbox y envía por SMTP.

    Por defecto el SMTP corre en background para no bloquear HTTP (crear tarea, etc.).
    Usá wait=True cuando el caller necesite el resultado real (p. ej. digest).
    """
    message = {"to": to, "subject": subject, "body": body}
    OUTBOX.append(message)

    if not mail_enabled():
        log.info("MAIL disabled — queued: %s → %s", subject, to)
        return True

    host = os.getenv("SMTP_HOST", "").strip()
    if not host:
        log.info("SMTP_HOST vacío — mail en outbox: %s → %s", subject, to)
        return True

    if wait:
        return _deliver_smtp(to=to, subject=subject, body=body)

    threading.Thread(
        target=_deliver_smtp,
        kwargs={"to": to, "subject": subject, "body": body},
        daemon=True,
        name="smtp-send",
    ).start()
    return True
