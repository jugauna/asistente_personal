# CLAUDE.md — Remasa

Instrucciones para Claude Code en repositorios Remasa.

1. Seguí **`AGENTS.md`** en la raíz (stack, Docker autocontenido, QA, seguridad).
2. Detalle por dominio en **`.ai/rules/`** (`core`, `backend-python`, `frontend-typescript`, `docker`, `docs-qa`, `list-pagination`).
3. Conventional Commits; no commits/PRs salvo pedido explícito del usuario.
4. Cambios mínimos al módulo tocado; sin refactors oportunistas.
5. No secrets ni `.env` en el repo; preferí flujos vía Docker Compose.
6. Naming: no `proto`/`demo`/`reusable`/`prod` (ni derivados) en código ni rutas internas; excepción solo taxonomía Remasa (ver `AGENTS.md` / `.ai/rules/core.md`).
7. **SDD:** especificar (`docs/specs/` y/o CU + TC) → implementar → tests. No inventar comportamiento sin spec.
8. **Listas:** preguntá si deben ser paginadas; si sí, modelo Remasa (`list-pagination`).
9. Si el proyecto tiene reglas de negocio propias en `AGENTS.md` o docs, prevalecen sobre lo genérico **sin** contradecir el estándar Remasa.

No dupliques normas largas aquí: este archivo es un índice de entrada.
