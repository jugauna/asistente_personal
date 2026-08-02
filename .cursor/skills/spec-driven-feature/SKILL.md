---
name: spec-driven-feature
description: >-
  Implements a feature using Specification-Driven Development for Remasa:
  docs/specs and/or caso de uso, TC Given/When/Then, then code and tests.
  Use when adding a feature, changing visible behavior, or when the user asks
  for SDD / spec-first / especificación primero.
---

# Spec-driven feature (SDD)

## Checklist

- [ ] Spec en `docs/specs/<kebab>.md` y/o caso de uso en `docs/casos-de-uso/`
- [ ] TC en `docs/casos-de-prueba/` (Dado / Cuando / Entonces · Prioridad)
- [ ] Si hay **lista/grilla/tabla**: preguntar si debe ser **paginada**; si sí, skill `list-pagination`
- [ ] Implementación alineada a la spec (sin inventar comportamiento)
- [ ] Test automatizado en `tests/` referenciado desde el TC
- [ ] Actualizar índices (`docs/README.md` / guía) si aplica

## Orden

1. Escribir o actualizar la **especificación**
2. Definir **criterios de aceptación** (TC)
3. Si aplica listado: **confirmar paginación** con el usuario (skill `list-pagination`)
4. Implementar
5. Verificar con tests

## Naming

No uses `proto` / `demo` / `reusable` / `prod` en nombres de spec, módulos o rutas internas (excepción: taxonomía Remasa). Ver `AGENTS.md` y `.ai/rules/core.md`.
