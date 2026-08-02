# Docker

- Imagen con deps instaladas en build; no depender de `pip`/`npm` solo en el host.
- Fijar versiones de paquetes y, idealmente, digest/tag de imagen base.
- `docker-compose.yml` para levantar el stack; overlay `*.dev.yml` para hot-reload.
- `.env.example` documenta variables; nunca commitear `.env`.
- Scripts/`Makefile` deben invocar compose (`up`, `test`, `down`) como camino feliz.
