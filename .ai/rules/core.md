# Core Remasa

- Seguí `AGENTS.md` de la raíz del repo.
- Conventional Commits; no crear commit/PR salvo pedido explícito del usuario.
- Preferí cambios mínimos en el módulo tocado; sin refactors oportunistas.
- No secrets en código ni en prompts; respetá `.gitignore` / `.env.example`.
- Dependencias y runtime: preferí Docker autocontenido (ver rule `docker`).
- Docs QA: casos de uso y TC en `docs/` cuando el comportamiento visible cambia.
- Detalle por área: `.ai/rules/` (portable) · Cursor también usa `.cursor/rules/`.
- **SDD by default:** spec (`docs/specs/` / CU) → TC → código → `tests/`. Ver rule `docs-qa`.
- **Listas:** preguntá si paginan; modelo Remasa en rule/skill `list-pagination`.

## Naming (anti-categorías)

No uses en **código ni artefactos internos** las palabras `proto`, `demo`, `reusable`, `prod` ni derivados (`prototype`, `prototipo`, `production`, `sandbox` como nombre de módulo, etc.):

- Identificadores, paquetes, módulos, clases, variables
- Rutas internas de API/UI, tags de imagen, nombres de schema/tabla “de categoría”
- Docs de producto / ayuda orientadas al usuario final

**Excepción:** taxonomía Remasa en disco y nombre de repositorio (`lab/prototipos`, `lab/demos`, `prod/…`, `reusable/`, `sandbox/<user>/`, prefijo de repo asignado por `nuevo_proyecto.sh`). Preferí nombres de dominio (`crm`, `billing`, `client-acme`).
