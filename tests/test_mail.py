"""Mail SMTP helpers — password Gmail y envío background."""

from __future__ import annotations

import os
from unittest.mock import patch

from src import mail


def test_smtp_password_strips_spaces(monkeypatch) -> None:
    monkeypatch.setenv("SMTP_PASSWORD", "abcd efgh ijkl mnop")
    assert mail._smtp_password() == "abcdefghijklmnop"


def test_send_email_background_does_not_block(monkeypatch) -> None:
    monkeypatch.setenv("MAIL_ENABLED", "true")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_USER", "u@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    mail.clear_outbox()

    with patch.object(mail, "_deliver_smtp", return_value=True) as deliver:
        with patch("src.mail.threading.Thread") as thread_cls:
            ok = mail.send_email(to="a@b.c", subject="Hi", body="x", wait=False)
            assert ok is True
            assert len(mail.OUTBOX) == 1
            thread_cls.assert_called_once()
            deliver.assert_not_called()


def test_send_email_wait_calls_smtp(monkeypatch) -> None:
    monkeypatch.setenv("MAIL_ENABLED", "true")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    mail.clear_outbox()

    with patch.object(mail, "_deliver_smtp", return_value=True) as deliver:
        ok = mail.send_email(to="a@b.c", subject="Hi", body="x", wait=True)
        assert ok is True
        deliver.assert_called_once()
