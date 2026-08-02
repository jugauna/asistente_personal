"""Auth: bcrypt + helpers de sesión."""

from __future__ import annotations

import hashlib
import os
import secrets
from typing import Any

import bcrypt
from fastapi import HTTPException, Request, status
from starlette.responses import RedirectResponse


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if "@" not in email:
        raise ValueError("Email inválido")
    local, domain = email.split("@", 1)
    if not local or "." not in domain:
        raise ValueError("Email inválido")
    return email


def session_secret() -> str:
    secret = os.getenv("SESSION_SECRET", "").strip()
    if not secret:
        secret = os.getenv("SECRET_KEY", "dev-session-secret-change-me").strip()
    return secret or "dev-session-secret-change-me"


def generate_reset_token() -> tuple[str, str]:
    """Returns (raw_token, sha256_hex)."""
    raw = secrets.token_urlsafe(32)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return raw, digest


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def current_user(request: Request) -> dict[str, Any] | None:
    user = request.session.get("user")
    if not isinstance(user, dict) or "id" not in user:
        return None
    return user


def require_user(request: Request) -> dict[str, Any]:
    user = current_user(request)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No autenticado")
    return user


def login_redirect(request: Request) -> RedirectResponse:
    next_url = request.url.path
    if request.url.query:
        next_url = f"{next_url}?{request.url.query}"
    return RedirectResponse(url=f"/login?next={next_url}", status_code=303)


def require_user_html(request: Request) -> dict[str, Any] | RedirectResponse:
    user = current_user(request)
    if user is None:
        return login_redirect(request)
    return user
