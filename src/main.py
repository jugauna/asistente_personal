"""App FastAPI — auth, tareas, comentarios, mails."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from src import db, notifications
from src.auth import (
    current_user,
    login_redirect,
    require_user,
    session_secret,
    verify_password,
)
from src.digest import start_digest_scheduler, stop_digest_scheduler
from src.models import (
    Recurrence,
    TareaKind,
    TareaPriority,
    TareaStatus,
    kind_label,
    priority_label,
    recurrence_label,
    status_label,
)
from src.pagination import PAGE_SIZES, page_meta
from src.schemas import (
    ComentarioCreate,
    ComentarioOut,
    TareaCreate,
    TareaListResponse,
    TareaOut,
    TareaStatusUpdate,
    TareaTitleUpdate,
)

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

PUBLIC_PATHS = {
    "/health",
    "/login",
    "/logout",
    "/recuperar-clave",
    "/restablecer-clave",
    "/sw.js",
    "/manifest.webmanifest",
}


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    db.init_db()
    start_digest_scheduler()
    yield
    stop_digest_scheduler()


app = FastAPI(title="Asistente personal", version="0.2.0", lifespan=lifespan)
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.filters["estado"] = status_label
templates.env.filters["prioridad"] = priority_label
templates.env.filters["tipo"] = kind_label
templates.env.filters["recurrencia"] = recurrence_label

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/sw.js")
def service_worker() -> Response:
    path = STATIC_DIR / "js" / "sw.js"
    return Response(
        path.read_text(encoding="utf-8"),
        media_type="application/javascript; charset=utf-8",
        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"},
    )


@app.get("/manifest.webmanifest")
def web_manifest() -> Response:
    path = STATIC_DIR / "manifest.webmanifest"
    return Response(
        path.read_text(encoding="utf-8"),
        media_type="application/manifest+json; charset=utf-8",
    )


@app.get("/favicon.ico")
def favicon() -> RedirectResponse:
    return RedirectResponse(url="/static/icons/icon-192.png", status_code=302)


@app.middleware("http")
async def auth_gate(request: Request, call_next: Callable) -> Response:
    path = request.url.path
    if (
        path in PUBLIC_PATHS
        or path.startswith("/static")
        or path == "/favicon.ico"
    ):
        return await call_next(request)
    user = current_user(request)
    if user is None:
        if path.startswith("/api/"):
            return Response(
                '{"detail":"No autenticado"}',
                status_code=401,
                media_type="application/json",
            )
        return login_redirect(request)
    return await call_next(request)


# SessionMiddleware debe quedar por fuera del auth_gate (último add = outermost)
app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret(),
    session_cookie="asistente_session",
)


def _tarea_out(data: dict[str, Any]) -> TareaOut:
    return TareaOut.model_validate(data)


def _parse_tags(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [t.strip() for t in raw.split(",") if t.strip()]


def _list_context(
    *,
    limit: int,
    offset: int,
    status: str | None,
    priority: str | None,
    q: str | None,
) -> dict[str, Any]:
    items, total, limit, offset = db.list_tareas(
        limit=limit,
        offset=offset,
        status=status or None,
        priority=priority or None,
        q=q or None,
    )
    meta = page_meta(total, limit, offset)
    return {
        "tareas": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "status": status or "",
        "priority": priority or "",
        "q": q or "",
        "meta": meta,
        "page_sizes": PAGE_SIZES,
        "statuses": list(TareaStatus),
        "priorities": list(TareaPriority),
        "kinds": list(TareaKind),
        "recurrences": list(Recurrence),
        "weekdays": list(range(7)),
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# ——— Auth UI ———


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next: str = "/") -> Response:
    if current_user(request):
        return RedirectResponse(url=next or "/", status_code=303)
    return templates.TemplateResponse(
        request,
        "login.html",
        {"request": request, "error": None, "next": next, "email": ""},
    )


@app.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    next: Annotated[str, Form()] = "/",
) -> Response:
    user = db.get_user_by_email(email)
    if user is None or not user["is_active"] or not verify_password(password, user["password_hash"]):
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "request": request,
                "error": "Email o contraseña incorrectos",
                "next": next,
                "email": email,
            },
            status_code=401,
        )
    db.touch_last_login(user["id"])
    request.session["user"] = {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
    }
    dest = next if next.startswith("/") else "/"
    return RedirectResponse(url=dest, status_code=303)


@app.get("/logout")
@app.post("/logout")
def logout(request: Request) -> Response:
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


@app.get("/recuperar-clave", response_class=HTMLResponse)
def recuperar_page(request: Request) -> Response:
    return templates.TemplateResponse(
        request,
        "recuperar_clave.html",
        {"request": request, "message": None, "error": None},
    )


@app.post("/recuperar-clave", response_class=HTMLResponse)
def recuperar_submit(
    request: Request,
    email: Annotated[str, Form()],
) -> Response:
    msg = "Si el email existe, enviamos un enlace para restablecer la contraseña."
    user = db.get_user_by_email(email)
    if user and user["is_active"]:
        token = db.create_password_reset(user["id"])
        notifications.notify_password_reset(user["email"], token)
    return templates.TemplateResponse(
        request,
        "recuperar_clave.html",
        {"request": request, "message": msg, "error": None},
    )


@app.get("/restablecer-clave", response_class=HTMLResponse)
def restablecer_page(request: Request, token: str = "") -> Response:
    return templates.TemplateResponse(
        request,
        "restablecer_clave.html",
        {"request": request, "token": token, "error": None},
    )


@app.post("/restablecer-clave", response_class=HTMLResponse)
def restablecer_submit(
    request: Request,
    token: Annotated[str, Form()],
    password: Annotated[str, Form()],
    password_confirm: Annotated[str, Form()],
) -> Response:
    if len(password) < 8:
        return templates.TemplateResponse(
            request,
            "restablecer_clave.html",
            {"request": request, "token": token, "error": "La contraseña debe tener al menos 8 caracteres"},
            status_code=422,
        )
    if password != password_confirm:
        return templates.TemplateResponse(
            request,
            "restablecer_clave.html",
            {"request": request, "token": token, "error": "Las contraseñas no coinciden"},
            status_code=422,
        )
    user_id = db.consume_password_reset(token)
    if user_id is None:
        return templates.TemplateResponse(
            request,
            "restablecer_clave.html",
            {"request": request, "token": token, "error": "Enlace inválido o expirado"},
            status_code=400,
        )
    db.update_user_password(user_id, password)
    return RedirectResponse(url="/login", status_code=303)


# ——— API ———


@app.get("/api/v1/tareas", response_model=TareaListResponse)
def api_list_tareas(
    request: Request,
    limit: Annotated[int, Query(ge=1)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: str | None = None,
    priority: str | None = None,
    q: str | None = None,
) -> TareaListResponse:
    require_user(request)
    items, total, limit, offset = db.list_tareas(
        limit=limit, offset=offset, status=status, priority=priority, q=q
    )
    return TareaListResponse(
        items=[_tarea_out(i) for i in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.post("/api/v1/tareas", response_model=TareaOut, status_code=201)
def api_create_tarea(request: Request, payload: TareaCreate) -> TareaOut:
    user = require_user(request)
    try:
        created = db.create_tarea(
            title=payload.title,
            description=payload.description,
            kind=payload.kind,
            status=payload.status,
            priority=payload.priority,
            due_date=payload.due_date,
            tags=payload.tags,
            recurrence=payload.recurrence,
            recurrence_day=payload.recurrence_day,
            next_due_at=payload.next_due_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    notifications.notify_tarea_creada(created, to=user["email"])
    return _tarea_out(created)


@app.patch("/api/v1/tareas/{tarea_id}/status", response_model=TareaOut)
def api_update_status(
    request: Request, tarea_id: int, payload: TareaStatusUpdate
) -> TareaOut:
    user = require_user(request)
    try:
        updated = db.update_tarea_status(tarea_id, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    if payload.status == TareaStatus.DONE:
        notifications.notify_tarea_finalizada(updated, to=user["email"])
    return _tarea_out(updated)


@app.post("/api/v1/tareas/{tarea_id}/completar-ocurrencia", response_model=TareaOut)
def api_completar_ocurrencia(request: Request, tarea_id: int) -> TareaOut:
    require_user(request)
    try:
        updated = db.completar_ocurrencia(tarea_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return _tarea_out(updated)


@app.patch("/api/v1/tareas/{tarea_id}", response_model=TareaOut)
def api_update_tarea(
    request: Request, tarea_id: int, payload: TareaTitleUpdate
) -> TareaOut:
    require_user(request)
    try:
        updated = db.update_tarea_title(tarea_id, payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return _tarea_out(updated)


@app.get("/api/v1/tareas/{tarea_id}/comentarios", response_model=list[ComentarioOut])
def api_list_comentarios(request: Request, tarea_id: int) -> list[ComentarioOut]:
    require_user(request)
    if db.get_tarea(tarea_id) is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return [ComentarioOut.model_validate(c) for c in db.list_comentarios(tarea_id)]


@app.post(
    "/api/v1/tareas/{tarea_id}/comentarios",
    response_model=ComentarioOut,
    status_code=201,
)
def api_add_comentario(
    request: Request, tarea_id: int, payload: ComentarioCreate
) -> ComentarioOut:
    user = require_user(request)
    tarea = db.get_tarea(tarea_id)
    if tarea is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    try:
        created = db.add_comentario(tarea_id=tarea_id, user_id=user["id"], body=payload.body)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    notifications.notify_comentario_nuevo(tarea, created, to=user["email"])
    return ComentarioOut.model_validate(created)


# ——— UI ———


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    limit: Annotated[int, Query(ge=1)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: Annotated[str | None, Query()] = None,
    priority: str = "",
    q: str = "",
) -> Response:
    if status is None:
        params = request.query_params.multi_items()
        qs = "&".join(f"{k}={v}" for k, v in params if k != "status")
        dest = "/?status=PENDING" + (f"&{qs}" if qs else "")
        return RedirectResponse(url=dest, status_code=303)
    ctx = _list_context(
        limit=limit, offset=offset, status=status or None, priority=priority or None, q=q or None
    )
    return templates.TemplateResponse(
        request,
        "index.html",
        {"request": request, "user": current_user(request), **ctx},
    )


@app.get("/partials/tareas", response_class=HTMLResponse)
def partial_tareas(
    request: Request,
    limit: Annotated[int, Query(ge=1)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: str = "",
    priority: str = "",
    q: str = "",
) -> Response:
    ctx = _list_context(
        limit=limit, offset=offset, status=status or None, priority=priority or None, q=q or None
    )
    return templates.TemplateResponse(
        request,
        "partials/tarea_panel.html",
        {"request": request, **ctx},
    )


@app.post("/tareas", response_class=HTMLResponse)
def ui_create_tarea(
    request: Request,
    title: Annotated[str, Form()],
    description: Annotated[str, Form()] = "",
    kind: Annotated[str, Form()] = TareaKind.TASK.value,
    priority: Annotated[str, Form()] = TareaPriority.P3_LOW.value,
    due_date: Annotated[str, Form()] = "",
    tags: Annotated[str, Form()] = "",
    recurrence: Annotated[str, Form()] = "",
    recurrence_day: Annotated[str, Form()] = "",
    next_due_at: Annotated[str, Form()] = "",
    limit: Annotated[int, Form()] = 10,
    offset: Annotated[int, Form()] = 0,
    status_filter: Annotated[str, Form()] = "",
    priority_filter: Annotated[str, Form()] = "",
    q: Annotated[str, Form()] = "",
) -> Response:
    user = require_user(request)
    cleaned = title.strip()
    if not cleaned or len(cleaned) > 150:
        raise HTTPException(status_code=422, detail="Título inválido")
    due = None
    if due_date.strip():
        due = datetime.fromisoformat(due_date.strip())
    first_due = None
    if next_due_at.strip():
        first_due = datetime.fromisoformat(next_due_at.strip())
    try:
        prio = TareaPriority(priority)
    except ValueError:
        prio = TareaPriority.P3_LOW
    try:
        item_kind = TareaKind(kind)
    except ValueError:
        item_kind = TareaKind.TASK
    rec: Recurrence | None = None
    rec_day: int | None = None
    if item_kind == TareaKind.REMINDER:
        try:
            rec = Recurrence(recurrence)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Recurrencia inválida") from exc
        if recurrence_day.strip():
            rec_day = int(recurrence_day)
    try:
        created = db.create_tarea(
            title=cleaned,
            description=description.strip() or None,
            kind=item_kind,
            priority=prio,
            due_date=due if item_kind == TareaKind.TASK else None,
            tags=_parse_tags(tags),
            recurrence=rec,
            recurrence_day=rec_day,
            next_due_at=first_due,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    notifications.notify_tarea_creada(created, to=user["email"])
    if request.headers.get("hx-request"):
        ctx = _list_context(
            limit=limit,
            offset=0,
            status=status_filter or None,
            priority=priority_filter or None,
            q=q or None,
        )
        return templates.TemplateResponse(
            request,
            "partials/tarea_panel.html",
            {"request": request, **ctx},
        )
    return RedirectResponse(url="/?status=PENDING", status_code=303)


@app.post("/tareas/{tarea_id}/titulo", response_class=HTMLResponse)
def ui_rename_tarea(
    request: Request,
    tarea_id: int,
    title: Annotated[str, Form()],
) -> Response:
    require_user(request)
    try:
        updated = db.update_tarea_title(tarea_id, title)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return RedirectResponse(url=f"/tareas/{tarea_id}", status_code=303)


@app.post("/tareas/{tarea_id}/status", response_class=HTMLResponse)
def ui_update_status(
    request: Request,
    tarea_id: int,
    status: Annotated[str, Form()],
) -> Response:
    user = require_user(request)
    try:
        new_status = TareaStatus(status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Estado inválido") from exc
    try:
        updated = db.update_tarea_status(tarea_id, new_status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    if new_status == TareaStatus.DONE:
        notifications.notify_tarea_finalizada(updated, to=user["email"])
        return RedirectResponse(url="/?status=PENDING", status_code=303)
    return RedirectResponse(url=f"/tareas/{tarea_id}", status_code=303)


@app.post("/tareas/{tarea_id}/completar", response_class=HTMLResponse)
def ui_completar_ocurrencia(request: Request, tarea_id: int) -> Response:
    require_user(request)
    try:
        updated = db.completar_ocurrencia(tarea_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return RedirectResponse(url="/?status=PENDING", status_code=303)


@app.post("/tareas/{tarea_id}/done", response_class=HTMLResponse)
def ui_mark_done(
    request: Request,
    tarea_id: int,
    limit: Annotated[int, Query(ge=1)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: str = "",
    priority: str = "",
    q: str = "",
) -> Response:
    """Compat: marca DONE (detalle usa /status)."""
    user = require_user(request)
    try:
        updated = db.update_tarea_status(tarea_id, TareaStatus.DONE)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    notifications.notify_tarea_finalizada(updated, to=user["email"])
    if request.headers.get("hx-request"):
        referer = request.headers.get("referer", "")
        if f"/tareas/{tarea_id}" in referer:
            return RedirectResponse(url="/?status=PENDING", status_code=303)
        ctx = _list_context(
            limit=limit, offset=offset, status=status or None, priority=priority or None, q=q or None
        )
        return templates.TemplateResponse(
            request,
            "partials/tarea_panel.html",
            {"request": request, **ctx},
        )
    return RedirectResponse(url="/?status=PENDING", status_code=303)


@app.get("/tareas/{tarea_id}", response_class=HTMLResponse)
def tarea_detalle(request: Request, tarea_id: int) -> Response:
    tarea = db.get_tarea(tarea_id)
    if tarea is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    comentarios = db.list_comentarios(tarea_id)
    return templates.TemplateResponse(
        request,
        "tarea_detalle.html",
        {
            "request": request,
            "user": current_user(request),
            "tarea": tarea,
            "comentarios": comentarios,
            "error": None,
            "edit_title": False,
            "statuses": list(TareaStatus),
        },
    )


@app.post("/tareas/{tarea_id}/comentarios", response_class=HTMLResponse)
def ui_add_comentario(
    request: Request,
    tarea_id: int,
    body: Annotated[str, Form()],
) -> Response:
    user = require_user(request)
    tarea = db.get_tarea(tarea_id)
    if tarea is None:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    cleaned = body.strip()
    if not cleaned:
        comentarios = db.list_comentarios(tarea_id)
        return templates.TemplateResponse(
            request,
            "tarea_detalle.html",
            {
                "request": request,
                "user": user,
                "tarea": tarea,
                "comentarios": comentarios,
                "error": "El comentario no puede estar vacío",
                "edit_title": False,
                "statuses": list(TareaStatus),
            },
            status_code=422,
        )
    try:
        created = db.add_comentario(tarea_id=tarea_id, user_id=user["id"], body=cleaned)
    except ValueError as exc:
        comentarios = db.list_comentarios(tarea_id)
        return templates.TemplateResponse(
            request,
            "tarea_detalle.html",
            {
                "request": request,
                "user": user,
                "tarea": tarea,
                "comentarios": comentarios,
                "error": str(exc),
                "edit_title": False,
                "statuses": list(TareaStatus),
            },
            status_code=422,
        )
    notifications.notify_comentario_nuevo(tarea, created, to=user["email"])
    return RedirectResponse(url=f"/tareas/{tarea_id}", status_code=303)


def main() -> None:
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("src.main:app", host=host, port=port, reload=os.getenv("ENV") == "development")


if __name__ == "__main__":
    main()
