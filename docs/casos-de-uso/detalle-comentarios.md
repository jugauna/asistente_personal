# CU: Detalle de tarea y comentarios

| Campo | Valor |
|-------|--------|
| **Nombre** | Ver/agregar comentarios en tarea |
| **Actor** | Usuario autenticado |
| **Precondiciones** | Sesión válida; tarea existente |
| **Flujo** | 1. Desde la lista abre detalle. 2. Ve datos y comentarios ordenados. 3. Envía comentario. 4. Se persiste, se refresca hilo y se dispara mail. |
| **Excepciones** | Cuerpo vacío → 422. Sin sesión → redirect login. |
