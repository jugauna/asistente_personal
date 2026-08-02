# TC — Auth

## TC-A01 Login OK
- Dado usuario seed · Cuando POST login válido · Entonces cookie de sesión y redirect `/`
- `tests/test_auth.py::test_login_ok`

## TC-A02 Login inválido
- Cuando credenciales malas · Entonces 401/form error sin sesión
- `tests/test_auth.py::test_login_invalid`

## TC-A03 Ruta protegida
- Sin sesión GET `/` · Entonces redirect `/login`
- `tests/test_auth.py::test_requires_login`

## TC-A05 Seed sync desde .env
- Cambiar ADMIN_EMAIL/PASSWORD · `ensure_seed_user` · Login con nuevas credenciales OK; viejas fallan
- `tests/test_auth.py::test_seed_syncs_env_credentials`
