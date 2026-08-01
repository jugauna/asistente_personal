"""Persistencia SQLite — usuarios, tareas, comentarios, reset, digest."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from src.auth import generate_reset_token, hash_password, hash_token, normalize_email
from src.models import TareaPriority, TareaStatus, coerce_priority, coerce_status
from src.pagination import clamp_limit, clamp_offset

DEFAULT_DB_URL = "sqlite:///./data/app.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def resolve_db_path(database_url: str | None = None) -> Path:
    url = database_url or os.getenv("DATABASE_URL", DEFAULT_DB_URL)
    if url.startswith("sqlite:///"):
        raw = url.removeprefix("sqlite:///")
        path = Path(raw)
        if not path.is_absolute():
            path = Path.cwd() / path
        return path
    raise ValueError(f"DATABASE_URL no soportada: {url}")


def init_db(database_url: str | None = None) -> Path:
    path = resolve_db_path(database_url)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_login_at TEXT
            );

            CREATE TABLE IF NOT EXISTS tareas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT NOT NULL,
                priority TEXT NOT NULL,
                due_date TEXT,
                tags TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS comentarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tarea_id INTEGER NOT NULL REFERENCES tareas(id) ON DELETE CASCADE,
                user_id INTEGER NOT NULL REFERENCES users(id),
                body TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                used_at TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS digest_log (
                day TEXT PRIMARY KEY,
                sent_at TEXT NOT NULL
            );
            """
        )
        # Migración tickets → tareas (MVP anterior)
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='tickets'"
        ).fetchone()
        tareas_count = conn.execute("SELECT COUNT(*) AS c FROM tareas").fetchone()[0]
        if row and tareas_count == 0:
            conn.execute(
                """
                INSERT INTO tareas (id, title, description, status, priority, due_date, tags, created_at, updated_at)
                SELECT id, title, description, status, priority, due_date, tags, created_at, updated_at FROM tickets
                """
            )
            conn.execute("DROP TABLE tickets")
        # Normaliza estados/prioridades legacy al set actual
        conn.execute("UPDATE tareas SET status = 'PENDING' WHERE status = 'BLOCKED'")
        conn.execute("UPDATE tareas SET priority = 'P3_LOW' WHERE priority = 'P2_MEDIUM'")
        conn.commit()
    ensure_seed_user(database_url)
    return path


def ensure_seed_user(database_url: str | None = None) -> dict[str, Any] | None:
    """Crea o sincroniza el admin seed con ADMIN_EMAIL / ADMIN_PASSWORD / ADMIN_NAME del .env.

    - Si existe el email → actualiza password y nombre.
    - Si el email cambió → migra el primer usuario (seed) al nuevo email + password.
    - Si no hay usuarios → crea uno.
    """
    email_raw = os.getenv("ADMIN_EMAIL", "admin@asistente.local").strip()
    password = os.getenv("ADMIN_PASSWORD", "admin-change-me").strip()
    if len(password) < 8:
        password = "admin-change-me"
    full_name = os.getenv("ADMIN_NAME", "Admin").strip() or "Admin"
    try:
        email = normalize_email(email_raw)
    except ValueError:
        email = "admin@asistente.local"

    existing = get_user_by_email(email, database_url=database_url)
    if existing:
        sync_user_credentials(
            existing["id"],
            email=email,
            password=password,
            full_name=full_name,
            database_url=database_url,
        )
        return get_user_by_id(existing["id"], database_url=database_url)

    first = get_first_user(database_url=database_url)
    if first is not None:
        sync_user_credentials(
            first["id"],
            email=email,
            password=password,
            full_name=full_name,
            database_url=database_url,
        )
        return get_user_by_id(first["id"], database_url=database_url)

    return create_user(
        email=email,
        password=password,
        full_name=full_name,
        database_url=database_url,
    )


def get_first_user(database_url: str | None = None) -> dict[str, Any] | None:
    with get_connection(database_url) as conn:
        row = conn.execute("SELECT * FROM users ORDER BY id ASC LIMIT 1").fetchone()
    return _row_user(row) if row else None


def sync_user_credentials(
    user_id: int,
    *,
    email: str,
    password: str,
    full_name: str,
    database_url: str | None = None,
) -> None:
    email_n = normalize_email(email)
    with get_connection(database_url) as conn:
        conn.execute(
            """
            UPDATE users
            SET email = ?, password_hash = ?, full_name = ?
            WHERE id = ?
            """,
            (email_n, hash_password(password), full_name, user_id),
        )


@contextmanager
def get_connection(database_url: str | None = None) -> Iterator[sqlite3.Connection]:
    path = resolve_db_path(database_url)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _row_user(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "email": row["email"],
        "password_hash": row["password_hash"],
        "full_name": row["full_name"],
        "is_active": bool(row["is_active"]),
        "created_at": row["created_at"],
        "last_login_at": row["last_login_at"],
    }


def create_user(
    *,
    email: str,
    password: str,
    full_name: str = "",
    database_url: str | None = None,
) -> dict[str, Any]:
    now = _utc_now()
    email_n = normalize_email(email)
    with get_connection(database_url) as conn:
        cur = conn.execute(
            """
            INSERT INTO users (email, password_hash, full_name, is_active, created_at)
            VALUES (?, ?, ?, 1, ?)
            """,
            (email_n, hash_password(password), full_name, now),
        )
        uid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    return _row_user(row)


def get_user_by_email(email: str, database_url: str | None = None) -> dict[str, Any] | None:
    try:
        email_n = normalize_email(email)
    except ValueError:
        return None
    with get_connection(database_url) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email_n,)).fetchone()
    return _row_user(row) if row else None


def get_user_by_id(user_id: int, database_url: str | None = None) -> dict[str, Any] | None:
    with get_connection(database_url) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _row_user(row) if row else None


def touch_last_login(user_id: int, database_url: str | None = None) -> None:
    with get_connection(database_url) as conn:
        conn.execute(
            "UPDATE users SET last_login_at = ? WHERE id = ?",
            (_utc_now(), user_id),
        )


def update_user_password(user_id: int, password: str, database_url: str | None = None) -> None:
    with get_connection(database_url) as conn:
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(password), user_id),
        )


def create_password_reset(
    user_id: int,
    *,
    ttl_minutes: int | None = None,
    database_url: str | None = None,
) -> str:
    ttl = ttl_minutes or int(os.getenv("PASSWORD_RESET_TTL_MINUTES", "60"))
    raw, digest = generate_reset_token()
    now = datetime.now(timezone.utc)
    expires = (now + timedelta(minutes=ttl)).replace(microsecond=0).isoformat()
    with get_connection(database_url) as conn:
        conn.execute(
            """
            INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, digest, expires, now.replace(microsecond=0).isoformat()),
        )
    return raw


def consume_password_reset(raw_token: str, database_url: str | None = None) -> int | None:
    digest = hash_token(raw_token)
    now = _utc_now()
    with get_connection(database_url) as conn:
        row = conn.execute(
            """
            SELECT * FROM password_reset_tokens
            WHERE token_hash = ? AND used_at IS NULL
            """,
            (digest,),
        ).fetchone()
        if row is None:
            return None
        if row["expires_at"] < now:
            return None
        conn.execute(
            "UPDATE password_reset_tokens SET used_at = ? WHERE id = ?",
            (now, row["id"]),
        )
        return int(row["user_id"])


def _row_tarea(row: sqlite3.Row) -> dict[str, Any]:
    keys = set(row.keys())
    data: dict[str, Any] = {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "status": coerce_status(row["status"]).value,
        "priority": coerce_priority(row["priority"]).value,
        "due_date": row["due_date"],
        "tags": json.loads(row["tags"] or "[]"),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "last_comment": None,
    }
    if "last_comment_body" in keys and row["last_comment_body"]:
        data["last_comment"] = row["last_comment_body"]
    return data


def create_tarea(
    *,
    title: str,
    description: str | None = None,
    status: TareaStatus = TareaStatus.PENDING,
    priority: TareaPriority = TareaPriority.P3_LOW,
    due_date: datetime | None = None,
    tags: list[str] | None = None,
    database_url: str | None = None,
) -> dict[str, Any]:
    now = _utc_now()
    due = None
    if due_date is not None:
        if due_date.tzinfo is None:
            due = due_date.replace(microsecond=0).isoformat()
        else:
            due = due_date.astimezone(timezone.utc).replace(microsecond=0).isoformat()
    with get_connection(database_url) as conn:
        cur = conn.execute(
            """
            INSERT INTO tareas (title, description, status, priority, due_date, tags, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                description,
                status.value,
                priority.value,
                due,
                json.dumps(tags or []),
                now,
                now,
            ),
        )
        tid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM tareas WHERE id = ?", (tid,)).fetchone()
    return _row_tarea(row)


def list_tareas(
    *,
    limit: int = 10,
    offset: int = 0,
    status: str | None = None,
    priority: str | None = None,
    q: str | None = None,
    exclude_done: bool = False,
    database_url: str | None = None,
) -> tuple[list[dict[str, Any]], int, int, int]:
    limit = clamp_limit(limit)
    offset = clamp_offset(offset)
    clauses: list[str] = []
    params: list[Any] = []
    if status:
        clauses.append("t.status = ?")
        params.append(status)
    if priority:
        clauses.append("t.priority = ?")
        params.append(priority)
    if q:
        clauses.append("t.title LIKE ?")
        params.append(f"%{q}%")
    if exclude_done:
        clauses.append("t.status != ?")
        params.append(TareaStatus.DONE.value)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_connection(database_url) as conn:
        total = int(
            conn.execute(
                f"SELECT COUNT(*) AS c FROM tareas t {where}", params
            ).fetchone()["c"]
        )
        rows = conn.execute(
            f"""
            SELECT
              t.*,
              (
                SELECT c.body FROM comentarios c
                WHERE c.tarea_id = t.id
                ORDER BY c.created_at DESC, c.id DESC
                LIMIT 1
              ) AS last_comment_body
            FROM tareas t
            {where}
            ORDER BY
              CASE t.priority
                WHEN 'P1_HIGH' THEN 1
                WHEN 'P3_LOW' THEN 2
                ELSE 3
              END,
              t.created_at DESC
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()
    return [_row_tarea(r) for r in rows], total, limit, offset


def list_open_tareas(database_url: str | None = None) -> list[dict[str, Any]]:
    items, _, _, _ = list_tareas(limit=200, offset=0, exclude_done=True, database_url=database_url)
    return items


def get_tarea(tarea_id: int, database_url: str | None = None) -> dict[str, Any] | None:
    with get_connection(database_url) as conn:
        row = conn.execute("SELECT * FROM tareas WHERE id = ?", (tarea_id,)).fetchone()
    return _row_tarea(row) if row else None


def update_tarea_status(
    tarea_id: int,
    status: TareaStatus,
    database_url: str | None = None,
) -> dict[str, Any] | None:
    now = _utc_now()
    with get_connection(database_url) as conn:
        cur = conn.execute(
            "UPDATE tareas SET status = ?, updated_at = ? WHERE id = ?",
            (status.value, now, tarea_id),
        )
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM tareas WHERE id = ?", (tarea_id,)).fetchone()
    return _row_tarea(row)


def update_tarea_title(
    tarea_id: int,
    title: str,
    database_url: str | None = None,
) -> dict[str, Any] | None:
    cleaned = title.strip()
    if not cleaned or len(cleaned) > 150:
        raise ValueError("Título inválido")
    now = _utc_now()
    with get_connection(database_url) as conn:
        current = conn.execute("SELECT status FROM tareas WHERE id = ?", (tarea_id,)).fetchone()
        if current is None:
            return None
        if current["status"] == TareaStatus.DONE.value:
            raise ValueError("No se puede editar el nombre de una tarea hecha")
        cur = conn.execute(
            "UPDATE tareas SET title = ?, updated_at = ? WHERE id = ?",
            (cleaned, now, tarea_id),
        )
        if cur.rowcount == 0:
            return None
        row = conn.execute(
            """
            SELECT
              t.*,
              (
                SELECT c.body FROM comentarios c
                WHERE c.tarea_id = t.id
                ORDER BY c.created_at DESC, c.id DESC
                LIMIT 1
              ) AS last_comment_body
            FROM tareas t
            WHERE t.id = ?
            """,
            (tarea_id,),
        ).fetchone()
    return _row_tarea(row)


def add_comentario(
    *,
    tarea_id: int,
    user_id: int,
    body: str,
    database_url: str | None = None,
) -> dict[str, Any]:
    now = _utc_now()
    with get_connection(database_url) as conn:
        cur = conn.execute(
            """
            INSERT INTO comentarios (tarea_id, user_id, body, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (tarea_id, user_id, body, now),
        )
        cid = int(cur.lastrowid)
        row = conn.execute(
            """
            SELECT c.*, u.email AS author_email
            FROM comentarios c
            JOIN users u ON u.id = c.user_id
            WHERE c.id = ?
            """,
            (cid,),
        ).fetchone()
        conn.execute(
            "UPDATE tareas SET updated_at = ? WHERE id = ?",
            (now, tarea_id),
        )
    return {
        "id": row["id"],
        "tarea_id": row["tarea_id"],
        "user_id": row["user_id"],
        "body": row["body"],
        "created_at": row["created_at"],
        "author_email": row["author_email"],
    }


def list_comentarios(tarea_id: int, database_url: str | None = None) -> list[dict[str, Any]]:
    with get_connection(database_url) as conn:
        rows = conn.execute(
            """
            SELECT c.*, u.email AS author_email
            FROM comentarios c
            JOIN users u ON u.id = c.user_id
            WHERE c.tarea_id = ?
            ORDER BY c.created_at ASC
            """,
            (tarea_id,),
        ).fetchall()
    return [
        {
            "id": r["id"],
            "tarea_id": r["tarea_id"],
            "user_id": r["user_id"],
            "body": r["body"],
            "created_at": r["created_at"],
            "author_email": r["author_email"],
        }
        for r in rows
    ]


def digest_already_sent(day: str, database_url: str | None = None) -> bool:
    with get_connection(database_url) as conn:
        row = conn.execute("SELECT day FROM digest_log WHERE day = ?", (day,)).fetchone()
    return row is not None


def mark_digest_sent(day: str, database_url: str | None = None) -> None:
    with get_connection(database_url) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO digest_log (day, sent_at) VALUES (?, ?)",
            (day, _utc_now()),
        )


def first_active_user_email(database_url: str | None = None) -> str | None:
    with get_connection(database_url) as conn:
        row = conn.execute(
            "SELECT email FROM users WHERE is_active = 1 ORDER BY id ASC LIMIT 1"
        ).fetchone()
    return row["email"] if row else None
