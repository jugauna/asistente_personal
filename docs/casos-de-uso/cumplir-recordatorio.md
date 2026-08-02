# CU: Cumplir ocurrencia de recordatorio

| Campo | Valor |
|-------|--------|
| **Nombre** | Cumplir ocurrencia y regenerar próxima |
| **Actor** | Usuario autenticado |
| **Precondiciones** | Ítem `kind=REMINDER` |
| **Flujo** | 1. Desde detalle (o API) marca cumplido. 2. Se guarda `last_completed_at` y se calcula nuevo `next_due_at` según recurrencia. 3. El recordatorio sigue pendiente. 4. Desde detalle → redirect a inicio pendientes. |
| **Excepciones** | Si es TASK → 422. id inexistente → 404. |
