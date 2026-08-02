# Spec: list-pagination

Contrato corporativo Remasa para listas/grillas paginadas.

## Gate (este proyecto)

La lista de tickets **sí es paginada**. Aplicar este contrato en API y UI (`PaginationBar`).

## Comportamiento UI

| Aspecto | Contrato |
|---------|----------|
| pageSize | `10 \| 25 \| 50` (default `10`) |
| Persistencia | `localStorage` key `remasa.asistente-personal.pageSize` |
| Índice | 0-based en estado; display 1-based `actual / totalPáginas` |
| Controles | Primera / anterior / siguiente / última + selector “Por página” |
| Meta | `{start}–{end} de {total} · tareas` o `Sin tareas` si vacío |

## Comportamiento API

| Aspecto | Contrato |
|---------|----------|
| Query | `limit`, `offset` |
| Defaults | `limit=10`, `offset=0` |
| Clamp | `1 ≤ limit ≤ 200`, `offset ≥ 0` |
| Respuesta | `items` + `total` + `limit` + `offset` |

## Trazabilidad

- Feature: `docs/specs/tickets-v1.md`
- Rule: `.ai/rules/list-pagination.md`
- Skill: `.cursor/skills/list-pagination/`
