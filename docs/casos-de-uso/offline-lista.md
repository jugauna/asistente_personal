# CU: Lista offline + outbox

| Campo | Valor |
|-------|--------|
| **Nombre** | Consultar lista y escribir diferido sin conexión |
| **Actor** | Usuario personal |
| **Precondiciones** | App abierta online al menos una vez; SW registrado; snapshot en IndexedDB |
| **Flujo** | 1. Online: se cachea la lista y, al abrir detalle, el detalle. 2. Sin red: banner + lista. 3. Abrir tarea (detalle cacheado o resumen). 4. Crear / DONE / comentario → outbox. 5. Panel desplegable de pendientes. 6. Reconectar → flush → reload. |
| **Excepciones** | Sin snapshot → “Sin datos offline”. Flush fallido → entrada queda; contador > 0. Filtros/paginación bloqueados offline. DONE/comentario no aplica a borradores locales. |
