# Backend Python

- Python 3.11+; type hints en firmas públicas.
- Código de app en `src/`; tests en `tests/`; scripts operativos en `scripts/`.
- Preferí FastAPI + Pydantic cuando el proyecto sea API HTTP.
- No silenciar excepciones; mensajes de error accionables.
- Tests con pytest; fixtures compartidas en `tests/conftest.py` si aplica.
- **Listados API:** si el usuario confirma paginación → `limit`/`offset` (default 10, máx 200) + **`total`** en la respuesta. Ver `list-pagination`.
