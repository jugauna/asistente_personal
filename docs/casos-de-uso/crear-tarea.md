# CU: Crear tarea

| Campo | Valor |
|-------|--------|
| **Nombre** | Crear tarea / recordatorio |
| **Actor** | Usuario autenticado |
| **Precondiciones** | Sesión válida |
| **Flujo** | 1. Abre drawer. 2. Completa título (+ opcionales, due_date = recordatorio). 3. Guarda. 4. Lista se actualiza y se envía mail `tarea_creada`. |
| **Excepciones** | Título inválido → 422. |
