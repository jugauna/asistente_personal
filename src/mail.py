"""Envío de correo: Resend (HTTPS) o SMTP. Preferir Resend en Railway."""

from __future__ import annotations

import logging
import os
import smtplib
import socket
import ssl
import threading
from email.message import EmailMessage

import httpx

log = logging.getLogger(__name__)

# Buffer para tests / modo sin transport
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


def _resend_api_key() -> str:
    return os.getenv("RESEND_API_KEY", "").strip()


def _mail_from() -> str:
    return os.getenv(
        "SMTP_FROM",
        os.getenv("RESEND_FROM", "Asistente <onboarding@resend.dev>"),
    ).strip()


def _has_transport() -> bool:
    return bool(_resend_api_key() or os.getenv("SMTP_HOST", "").strip())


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


def _deliver_resend(*, to: str, subject: str, body: str) -> bool:
    """HTTPS api.resend.com — funciona en Railway (SMTP a Gmail suele timeout)."""
    api_key = _resend_api_key()
    from_addr = _mail_from()
    timeout = float(os.getenv("SMTP_TIMEOUT", "12"))
    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": from_addr,
                "to": [to],
                "subject": subject,
                "text": body,
            },
            timeout=timeout,
        )
        if response.status_code >= 400:
            log.error(
                "Fallo Resend HTTP %s: %s",
                response.status_code,
                response.text[:500],
            )
            return False
        log.info("Mail enviado (Resend): %s → %s", subject, to)
        return True
    except (httpx.HTTPError, OSError) as exc:
        log.exception("Fallo Resend (%s): %s", type(exc).__name__, exc)
        return False


def _deliver_smtp(*, to: str, subject: str, body: str) -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    if not host:
        return True

    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "").strip()
    password = _smtp_password()
    from_addr = _mail_from()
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
        log.info("Mail enviado (SMTP): %s → %s", subject, to)
        return True
    except (OSError, smtplib.SMTPException) as exc:
        log.exception("Fallo SMTP (%s): %s", type(exc).__name__, exc)
        return False


def _deliver(*, to: str, subject: str, body: str) -> bool:
    if _resend_api_key():
        return _deliver_resend(to=to, subject=subject, body=body)
    return _deliver_smtp(to=to, subject=subject, body=body)


def send_email(*, to: str, subject: str, body: str, wait: bool = False) -> bool:
    """Encola en outbox y envía (Resend HTTPS o SMTP).

    Por defecto el envío corre en background para no bloquear HTTP.
    Usá wait=True cuando el caller necesite el resultado real (p. ej. digest).
    """
    message = {"to": to, "subject": subject, "body": body}
    OUTBOX.append(message)

    if not mail_enabled():
        log.info("MAIL disabled — queued: %s → %s", subject, to)
        return True

    if not _has_transport():
        log.info("Sin RESEND_API_KEY ni SMTP_HOST — mail en outbox: %s → %s", subject, to)
        return True

    if wait:
        return _deliver(to=to, subject=subject, body=body)

    threading.Thread(
        target=_deliver,
        kwargs={"to": to, "subject": subject, "body": body},
        daemon=True,
        name="mail-send",
    ).start()
    return True
