# CU: Listar tareas y recordatorios (paginado)

| Campo | Valor |
|-------|--------|
| **Nombre** | Listar ítems mixtos con paginación Remasa |
| **Actor** | Usuario autenticado |
| **Precondiciones** | Sesión válida |
| **Flujo** | 1. Abre `/` (o Inicio) → redirect/filtro Pendientes. 2. Ve cards con badge Tarea/Recordatorio, fecha de registro, vencimiento o próxima. 3. PaginationBar 10/25/50. 4. Puede filtrar Todas / En curso / Realizadas. |
| **Excepciones** | Sin resultados → “Sin tareas”. |
