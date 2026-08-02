# Spec: auth-v1 — Login, sesión y recuperar clave

## Objetivo

Acceso por email + contraseña (UX tipo Remifactura_demo) con cookie de sesión firmada y flujo de recuperación de clave.

## Alcance

- Login `/login` (email, password, ver/ocultar)
- Logout `/logout`
- Sesión cookie (`SESSION_SECRET`) — sin JWT en este MVP
- Hash de contraseña con **bcrypt**
- Usuario seed desde `.env`: `ADMIN_EMAIL`, `ADMIN_PASSWORD` (mín. 8 chars)
- **Sync en cada arranque:** `ensure_seed_user` actualiza email/password/nombre del admin seed según `.env` (si el email cambió, migra el primer usuario)
- Recuperar clave: `/recuperar-clave` → mail con link → `/restablecer-clave?token=...`
- Rutas de app y API (excepto health/login/recuperar/restablecer) requieren sesión

## Fuera de alcance

- Registro público multi-usuario
- OAuth / SSO
- JWT (Remifactura usa JWT; aquí cookie por stack Jinja)

## Entidades

### User
- `id`, `email` (unique), `password_hash`, `full_name`, `is_active`, `created_at`, `last_login_at`

### PasswordResetToken
- `id`, `user_id`, `token_hash`, `expires_at`, `used_at`, `created_at`
- TTL default 1 h (`PASSWORD_RESET_TTL_MINUTES`)

## Seguridad

- No revelar si el email existe en recuperar-clave (mensaje genérico)
- Tokens de reset de un solo uso
- `.env` nunca en git

## Trazabilidad

- CU: `login.md`, `recuperar-clave.md`
- TC: `tc-auth.md`
