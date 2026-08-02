# Documentación QA — SDD by default

## Flujo obligatorio

1. **Especificar** — `docs/specs/` y/o caso de uso en `docs/casos-de-uso/`
2. **Criterios** — caso(s) de prueba `TC-[ID]` en `docs/casos-de-prueba/` (Dado / Cuando / Entonces)
3. **Implementar** — código en `src/` (y frontend si aplica) según la spec
4. **Verificar** — tests automatizados en `tests/` trazables al TC

No agregues comportamiento visible al usuario sin paso 1–2 en el mismo cambio/PR (salvo bugfix trivial documentado en el commit).

## Specs (`docs/specs/`)

- Una spec por capacidad o contrato (API, flujo, dato). Nombre kebab-case.
- Incluí: objetivo, alcance, fuera de alcance, comportamiento esperado, errores, referencias a CU/TC.
- OpenAPI / schemas del repo cuentan como spec técnica; linkealos desde el markdown de `docs/specs/` si aplica.

## Casos de uso (`docs/casos-de-uso/`)

- Nombre | Actor | Precondiciones | Flujo básico | Excepciones; kebab-case.

## Casos de prueba (`docs/casos-de-prueba/`)

- `TC-[ID]: Título` · Dado / Cuando / Entonces · Prioridad.
- Preferí vincular el archivo de test: `tests/test_….py` (o equivalente).

## Índice

Mantener un índice o guía corta del sistema si el repo crece (`docs/README.md` / guía del sistema).

## Listas / paginación

Antes de especificar o implementar un listado/grilla/tabla/feed: **preguntá** si debe ser paginado.  
Si sí → contrato Remasa (`PaginationBar`, `limit`/`offset`/`total`, pageSize 10/25/50).  
Ver rule `list-pagination`, skill `list-pagination`, spec `docs/specs/list-pagination.md`.
