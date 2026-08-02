# CU: Marcar tarea DONE

| Campo | Valor |
|-------|--------|
| **Nombre** | Finalizar tarea |
| **Actor** | Usuario autenticado |
| **Flujo** | Acción Realizada → status DONE → mail `tarea_finalizada`. Si el click fue en el detalle → redirect a `/?status=PENDING`. |
| **Excepciones** | id inexistente → 404. No aplica a recordatorios (usar cumplir ocurrencia). |
