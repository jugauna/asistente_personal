# CU: Crear tarea o recordatorio

| Campo | Valor |
|-------|--------|
| **Nombre** | Alta de tarea o recordatorio |
| **Actor** | Usuario autenticado |
| **Precondiciones** | Sesión válida |
| **Flujo** | 1. Abre drawer Nueva. 2. Elige tipo Tarea o Recordatorio. 3. Completa título, prioridad y (si recordatorio) recurrencia. 4. Guarda → aparece en listado. |
| **Excepciones** | Título vacío → 422. Recordatorio sin recurrencia → 422. |
