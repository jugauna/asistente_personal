# Frontend / TypeScript

- TypeScript estricto en código nuevo; evitar `any` sin justificación.
- Componentes y páginas alineados al design system del repo (no reinventar UI).
- Manejo visible de errores de red/API; no fallos silenciosos.
- Tests de utils/hooks cuando el repo ya use Vitest/Jest.
- **Listas / grillas:** preguntá si deben ser paginadas. Si sí → `PaginationBar`, pageSize 10/25/50, `limit`/`offset`/`total`. Ver `list-pagination`.
