"""Mail — Resend HTTPS, SMTP IPv4 y background."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from src import mail


def test_smtp_password_strips_spaces(monkeypatch) -> None:
    monkeypatch.setenv("SMTP_PASSWORD", "abcd efgh ijkl mnop")
    assert mail._smtp_password() == "abcdefghijklmnop"


def test_send_email_background_does_not_block(monkeypatch) -> None:
    monkeypatch.setenv("MAIL_ENABLED", "true")
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_USER", "u@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    mail.clear_outbox()

    with patch.object(mail, "_deliver", return_value=True) as deliver:
        with patch("src.mail.threading.Thread") as thread_cls:
            ok = mail.send_email(to="a@b.c", subject="Hi", body="x", wait=False)
            assert ok is True
            assert len(mail.OUTBOX) == 1
            thread_cls.assert_called_once()
            deliver.assert_not_called()


def test_send_email_wait_calls_deliver(monkeypatch) -> None:
    monkeypatch.setenv("MAIL_ENABLED", "true")
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    mail.clear_outbox()

    with patch.object(mail, "_deliver", return_value=True) as deliver:
        ok = mail.send_email(to="a@b.c", subject="Hi", body="x", wait=True)
        assert ok is True
        deliver.assert_called_once()


def test_use_ssl_auto_on_465(monkeypatch) -> None:
    monkeypatch.delenv("SMTP_SSL", raising=False)
    assert mail._use_ssl(465) is True
    assert mail._use_ssl(587) is False
    monkeypatch.setenv("SMTP_SSL", "true")
    assert mail._use_ssl(587) is True


def test_connect_ipv4_uses_af_inet() -> None:
    fake_sock = MagicMock()
    with patch(
        "src.mail.socket.getaddrinfo",
        return_value=[(mail.socket.AF_INET, mail.socket.SOCK_STREAM, 6, "", ("1.2.3.4", 587))],
    ) as gai:
        with patch("src.mail.socket.socket", return_value=fake_sock) as sock_cls:
            result = mail._connect_ipv4("smtp.example.test", 587, 5.0)
            assert result is fake_sock
            gai.assert_called_once()
            assert gai.call_args[0][2] == mail.socket.AF_INET
            sock_cls.assert_called_once()
            fake_sock.connect.assert_called_once_with(("1.2.3.4", 587))


def test_deliver_prefers_resend(monkeypatch) -> None:
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    with patch.object(mail, "_deliver_resend", return_value=True) as resend:
        with patch.object(mail, "_deliver_smtp", return_value=True) as smtp:
            assert mail._deliver(to="a@b.c", subject="S", body="B") is True
            resend.assert_called_once()
            smtp.assert_not_called()


def test_deliver_resend_posts_https(monkeypatch) -> None:
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setenv("SMTP_FROM", "Asistente <onboarding@resend.dev>")

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = "{}"

    with patch("src.mail.httpx.post", return_value=mock_resp) as post:
        ok = mail._deliver_resend(to="jugauna@gmail.com", subject="Hola", body="cuerpo")
        assert ok is True
        post.assert_called_once()
        args, kwargs = post.call_args
        assert args[0] == "https://api.resend.com/emails"
        assert kwargs["headers"]["Authorization"] == "Bearer re_test"
        assert kwargs["json"]["to"] == ["jugauna@gmail.com"]
        assert kwargs["json"]["from"] == "Asistente <onboarding@resend.dev>"


def test_deliver_uses_ipv4_smtp(monkeypatch) -> None:
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "u@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setenv("SMTP_TLS", "true")
    monkeypatch.setenv("SMTP_FROM", "u@example.com")

    smtp = MagicMock()
    smtp.__enter__.return_value = smtp
    smtp.__exit__.return_value = False

    with patch.object(mail, "SMTPForceIPv4", return_value=smtp) as cls:
        with patch("src.mail.ssl.create_default_context"):
            ok = mail._deliver_smtp(to="a@b.c", subject="S", body="B")
            assert ok is True
            cls.assert_called_once()
            smtp.starttls.assert_called_once()
            smtp.login.assert_called_once_with("u@example.com", "secret")
            smtp.send_message.assert_called_once()
