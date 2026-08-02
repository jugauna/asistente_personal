# Listas y paginación

## Obligatorio (preguntar antes)

Antes de implementar o ampliar una **lista / grilla / tabla / feed** en UI o API:

1. **Preguntá al usuario** si esa lista debe ser **paginada**.
2. No asumas “sin paginación” ni inventes un patrón distinto sin confirmación.
3. Si confirma paginación, usá el **modelo Remasa** (abajo). Si dice que no, documentalo en la spec/CU (fuera de alcance o “lista completa”).

Excepción: bugfix trivial en una lista ya paginada (no cambia el contrato).

## Modelo Remasa

Referencia de UI/helpers (oráculo de implementación):

| Pieza | Ubicación típica |
|-------|------------------|
| Barra UI | `frontend/src/components/ui/PaginationBar.tsx` |
| Paginación cliente | `frontend/src/hooks/useClientPagination.ts` |
| Utils | `frontend/src/utils/pagination.ts` (o `dashboardPagination.ts`) |

Contrato:

- Página **0-based** en estado; UI muestra `página actual / total de páginas` (1-based).
- `pageSize` configurable: **`10 | 25 | 50`** (default **10**); persistir en `localStorage` como `remasa.<app>.pageSize`.
- Controles: primera / anterior / siguiente / última + selector “Por página”.
- Meta: `inicio–fin de total · {label}` (o “Sin {label}” si `total === 0`).
- Helpers: `clampPage(page, total, pageSize)`, `pageOffset(page, pageSize)`.
- **Servidor:** query `limit` + `offset`; respuesta con **`total`** además de los ítems. Clamp `limit` 1…**200**, `offset` ≥ 0.
- **Cliente:** solo si el dataset ya está completo en memoria (catálogos chicos); mismos helpers + `PaginationBar`.

Fuera de alcance salvo pedido explícito: infinite scroll, cursor tokens, “load more” solo, otros page sizes.

## SDD

Reflejar la decisión de paginación en `docs/specs/` y/o CU/TC **antes** (o en el mismo cambio) que el código. Spec corporativa: `docs/specs/list-pagination.md` (landing) / plantilla en proyectos nuevos.

## Skill

Detalle operativo: `.cursor/skills/list-pagination/SKILL.md`.
