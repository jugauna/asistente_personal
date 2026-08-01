# Asistente-personal

> Proyecto Remasa — scaffold desde [remasa-landing](https://github.com/remasa-ar/remasa-landing)

MVP: **tareas** + comentarios + login + mails. Specs en `docs/specs/`.

## Desarrollo

```bash
cp .env.example .env
docker compose up --build app
```

http://localhost:8000 — login seed: `ADMIN_EMAIL` / `ADMIN_PASSWORD` (default `admin@asistente.local` / `admin-change-me`).

Tests: `make test` o `docker compose run --rm test`
