# CU: Detalle de tarea/recordatorio y comentarios

| Campo | Valor |
|-------|--------|
| **Nombre** | Ver/agregar comentarios |
| **Actor** | Usuario autenticado |
| **Precondiciones** | Sesión válida; ítem existente |
| **Flujo** | 1. Desde la lista abre detalle. 2. Ve datos, fecha de registro y comentarios. 3. Envía comentario (si permitido). 4. Se persiste y mail. |
| **Excepciones** | Cuerpo vacío → 422. Tarea DONE → no form / POST 422. Sin sesión → redirect login. |
