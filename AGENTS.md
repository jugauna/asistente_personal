# Estándar Remasa — contexto para agentes

Estándares corporativos para repositorios bajo `remasa-ar`.

- **Detalle portable:** `.ai/rules/` (Cursor, Claude Code, VS Code)
- **Cursor (globs):** `.cursor/rules/*.mdc` (generados desde la landing)
- **Claude Code:** `CLAUDE.md` en la raíz

## Stack

- **Backend:** Python 3.11+ con type hints obligatorios
- **Frontend / Node:** TypeScript (no JavaScript suelto en código nuevo)
- **Estructura raíz:** `/src`, `/tests`, `/docs` (más `docker/` o compose en raíz según el stack)
- **Git:** [Conventional Commits](https://conventionalcommits.org) (`feat:`, `fix:`, `docs:`, `chore:`)
- **IA:** prompts de producto en `/.ai/prompts/` (templates ejecutables en `templates/` si hay LLM)

## Docker (camino canónico)

- Imágenes base **Alpine** (o slim pinneada) con **dependencias autocontenidas** en la imagen
- Versiones fijadas (`requirements.txt`, `package-lock` / lockfile, tags de imagen con digest cuando sea posible)
- Todo proyecto incluye `docker-compose.yml` funcional; desarrollo opcional con `docker-compose.*.yml` + volúmenes de código
- `.env.example` versionado; `.env` nunca en git
- El flujo documentado de `dev` / `test` debe poder correrse **vía contenedor**, no solo en el host

## Documentación y QA (SDD)

- **Flujo por defecto:** especificación → implementación → tests (Specification-Driven Development).
- Specs de producto/API: `docs/specs/` (contrato del cambio; crear/actualizar **antes** o en el mismo PR que el código).
- Casos de uso: `docs/casos-de-uso/` · kebab-case · Nombre | Actor | Precondiciones | Flujo | Excepciones
- Casos de prueba: `docs/casos-de-prueba/` · `TC-[ID]` · Dado / Cuando / Entonces · Prioridad
- Trazabilidad: feature → spec y/o CU → TC → test en `tests/`
- No implementar comportamiento visible sin spec o CU/TC alineados. Si el código es ambiguo, preguntá antes de asumir; priorizá edge cases y OWASP Top 10
- **Listas / grillas:** antes de implementar, **preguntá** si deben ser paginadas. Modelo Remasa: `PaginationBar`, `limit`/`offset`/`total`, pageSize 10/25/50. Ver `.ai/rules/list-pagination.md`, skill `list-pagination`, spec `docs/specs/list-pagination.md`

## Seguridad (genérico)

- No secrets, tokens ni `.env` en el repositorio
- No inventar autenticación ad-hoc si el proyecto ya define un perímetro (p. ej. Cloudflare Access)
- Validar entradas y roles según el dominio del repo (detalle en rules/docs del proyecto)

## Naming

- No uses `proto`, `demo`, `reusable`, `prod` (ni derivados) en código, paquetes, rutas internas o docs de producto.
- **Excepción:** carpetas/repos de taxonomía Remasa (`lab/prototipos`, `prod/…`, etc.). Detalle en `.ai/rules/core.md`.

## Overrides de proyecto

Este archivo es la base corporativa. Cada repo puede extender `AGENTS.md` con reglas de negocio propias y añadir rules/skills locales sin contradecir este estándar.

### Stack UI (este repo)

- **Jinja2 + HTMX + Tailwind CSS** (server-rendered, mobile-first). No aplica el default TypeScript/React para la UI de este MVP.
- Templates en `src/templates/`; estáticos en `src/static/` si hace falta.
- Rule local: `.cursor/rules/frontend-htmx.mdc`
- Dominio: **tareas** (`TASK`) y **recordatorios** (`REMINDER`, recurrencia) + comentarios — `docs/specs/tareas-v1.md`
- Auth: cookie de sesión + bcrypt — `docs/specs/auth-v1.md`
- Mails Resend (HTTPS) / SMTP + digest — `docs/specs/notificaciones-v1.md`
- UI móvil estilo Despegar (header violeta, cards, bottom nav) — templates Jinja + Tailwind
- PWA offline (lista + outbox crear/DONE/comentario) — `docs/specs/offline-pwa-v1.md` (patrón Pescio)
