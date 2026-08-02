# CU: Recuperar y restablecer clave

| Campo | Valor |
|-------|--------|
| **Nombre** | Recuperar clave |
| **Actor** | Usuario |
| **Precondiciones** | Conoce su email |
| **Flujo** | 1. `/recuperar-clave` envía email. 2. Sistema crea token (si el user existe) y manda link (o no-op silencioso). 3. Usuario abre `/restablecer-clave?token=`. 4. Define nueva clave (≥8). 5. Token se marca usado; puede login. |
| **Excepciones** | Token inválido/expirado → error. Mensaje de solicitud siempre genérico. |
