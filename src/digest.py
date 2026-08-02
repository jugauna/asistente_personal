"""Scheduler del digest matutino."""

from __future__ import annotations

import logging
import os
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from src.notifications import run_morning_digest

log = logging.getLogger(__name__)
_stop = threading.Event()
_thread: threading.Thread | None = None


def _digest_hour() -> int:
    try:
        return max(0, min(23, int(os.getenv("DIGEST_HOUR", "7"))))
    except ValueError:
        return 7


def _tz() -> ZoneInfo:
    name = os.getenv("DIGEST_TZ", "America/Argentina/Buenos_Aires")
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("UTC")


def _loop() -> None:
    """Chequea cada 60s si es la hora del digest y aún no se envió hoy."""
    hour = _digest_hour()
    tz = _tz()
    while not _stop.wait(60):
        now = datetime.now(tz)
        if now.hour != hour:
            continue
        try:
            if run_morning_digest():
                log.info("Digest matutino enviado")
        except Exception:
            log.exception("Error en digest matutino")


def start_digest_scheduler() -> None:
    global _thread
    if os.getenv("DIGEST_ENABLED", "true").strip().lower() in {"0", "false", "no"}:
        log.info("Digest scheduler deshabilitado")
        return
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_loop, name="digest-scheduler", daemon=True)
    _thread.start()
    log.info("Digest scheduler iniciado (hora local %s)", _digest_hour())


def stop_digest_scheduler() -> None:
    _stop.set()
