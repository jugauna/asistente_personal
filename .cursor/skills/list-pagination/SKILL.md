---
name: list-pagination
description: >-
  Decide and implement list pagination for Remasa apps. Always ask the user
  whether a list/grid/table should be paginated before coding. When yes, follow
  the Remasa PaginationBar model (limit/offset + total, pageSize 10/25/50,
  0-based page). Use when adding or changing listados, tablas, grillas, feeds,
  or list API endpoints.
---

# List pagination (modelo Remasa)

## Gate (do this first)

Before writing list UI or list API changes:

1. **Ask the user:** ¿Esta lista debe ser paginada?
2. Wait for an explicit answer (`sí` / `no` / matices).
3. If **no** → document “lista completa / sin paginación” in the spec or CU.
4. If **sí** → Remasa model below (do not invent a different UX).

Do **not** silently ship `limit=50` without UI pager, infinite scroll, or an alternate pattern unless asked.

## Reference implementations

Prefer existing `PaginationBar` / helpers in the current repo. If missing, port from a sibling Remasa app that already has them (e.g. CRM or tickets under `lab/prototipos/`), adapting names and `localStorage` key to `remasa.<app>.pageSize`.

Typical paths:

- `frontend/src/components/ui/PaginationBar.tsx`
- `frontend/src/hooks/useClientPagination.ts`
- `frontend/src/utils/pagination.ts`

## Contract

### UI (`PaginationBar`)

- Meta: `{start}–{end} de {total} · {label}` or `Sin {label}` when empty
- Page size `<select>`: **10, 25, 50** (default **10**)
- Nav: first / prev / next / last (`aria-label` in Spanish)
- Page index **0-based**; display `{current+1} / {pageCount}`
- Disable at bounds; `clampPage` when total/pageSize changes

### Client-side

Full collection in memory (small catalogs):

- Hook pattern `useClientPagination(items)` → page, pageSize, setPage, handlePageSizeChange, pagedItems, total
- Persist `remasa.<app>.pageSize` in `localStorage`

### Server-side

Growing domain lists:

- Query: `limit`, `offset` (clamp `limit` 1…200, `offset` ≥ 0)
- JSON includes **`total`** plus page items
- UI: `pageOffset(page, pageSize)` → API `offset`; `clampPage` after fetch if total shrank

### Helpers

```ts
clampPage(page, total, pageSize) // 0 .. pageCount-1
pageOffset(page, pageSize)       // page * pageSize
```

## SDD checklist

- [ ] User answered whether pagination is required
- [ ] Spec/CU/TC mention pagination (or explicit “sin paginación”)
- [ ] API returns `total` when server-paginated
- [ ] UI uses Remasa-equivalent bar
- [ ] Tests cover clamp/offset and/or API total

## Out of scope unless asked

- Infinite scroll / cursor tokens / “load more” only
- Page sizes other than 10/25/50 without approval
