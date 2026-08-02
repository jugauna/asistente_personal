# CU: Login

| Campo | Valor |
|-------|--------|
| **Nombre** | Iniciar sesión |
| **Actor** | Usuario |
| **Precondiciones** | Usuario activo con password |
| **Flujo** | 1. Abre `/login`. 2. Ingresa email y contraseña. 3. Sistema valida bcrypt y crea cookie de sesión. 4. Redirige a `/`. |
| **Excepciones** | Credenciales inválidas → mensaje de error, sin sesión. |
