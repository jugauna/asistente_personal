"""Envío de correo SMTP (mockeable)."""

from __future__ import annotations

import logging
import os
import smtplib
import socket
import ssl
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


def _connect_ipv4(host: str, port: int, timeout: float) -> socket.socket:
    """Conecta solo por IPv4 (evita Errno 101 Network unreachable en PaaS/Railway)."""
    last_err: OSError | None = None
    infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
    if not infos:
        raise OSError(f"Sin dirección IPv4 para {host}:{port}")
    for family, socktype, proto, _canon, sockaddr in infos:
        sock: socket.socket | None = None
        try:
            sock = socket.socket(family, socktype, proto)
            sock.settimeout(timeout)
            sock.connect(sockaddr)
            return sock
        except OSError as exc:
            last_err = exc
            if sock is not None:
                sock.close()
    raise last_err or OSError(f"No se pudo conectar a {host}:{port} (IPv4)")


class SMTPForceIPv4(smtplib.SMTP):
    def _get_socket(self, host: str, port: int, timeout: float):  # type: ignore[override]
        return _connect_ipv4(host, port, timeout)


class SMTP_SSLForceIPv4(smtplib.SMTP_SSL):
    def _get_socket(self, host: str, port: int, timeout: float):  # type: ignore[override]
        sock = _connect_ipv4(host, port, timeout)
        context = self.context if self.context else ssl.create_default_context()
        return context.wrap_socket(sock, server_hostname=host)


def _use_ssl(port: int) -> bool:
    flag = os.getenv("SMTP_SSL", "").strip().lower()
    if flag in {"1", "true", "yes"}:
        return True
    if flag in {"0", "false", "no"}:
        return False
    return port == 465


def _deliver_smtp(*, to: str, subject: str, body: str) -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    if not host:
        return True

    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "").strip()
    password = _smtp_password()
    from_addr = os.getenv("SMTP_FROM", user or "noreply@localhost").strip()
    use_tls = os.getenv("SMTP_TLS", "true").strip().lower() not in {"0", "false", "no"}
    use_ssl = _use_ssl(port)
    timeout = float(os.getenv("SMTP_TIMEOUT", "12"))

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to
    msg.set_content(body)

    try:
        if use_ssl:
            with SMTP_SSLForceIPv4(host, port, timeout=timeout) as smtp:
                if user:
                    smtp.login(user, password)
                smtp.send_message(msg)
        else:
            with SMTPForceIPv4(host, port, timeout=timeout) as smtp:
                smtp.ehlo()
                if use_tls:
                    smtp.starttls(context=ssl.create_default_context())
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
