# Specs — Remasa (SDD)

Especificaciones de producto y contrato. Son la **fuente de verdad** del comportamiento antes/junto al código.

## Plantilla mínima

```markdown
# Spec: <nombre-kebab>

## Objetivo
…

## Alcance / Fuera de alcance
…

## Comportamiento
…

## Errores y bordes
…

## Trazabilidad
- Caso de uso: `docs/casos-de-uso/….md`
- Casos de prueba: TC-…
- Tests: `tests/…`
```

Agregá un archivo por capacidad. No uses nombres de categoría Remasa (`proto`, `demo`, `prod`, …) en el título de la spec.
