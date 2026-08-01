# CU: Lista offline + outbox

| Campo | Valor |
|-------|--------|
| **Nombre** | Consultar lista y escribir diferido sin conexión |
| **Actor** | Usuario personal |
| **Precondiciones** | App abierta online al menos una vez; SW registrado; snapshot en IndexedDB |
| **Flujo** | 1. Online: se cachea la lista. 2. Sin red: banner + lista desde IndexedDB. 3. Crear / DONE / comentario → outbox + UI optimista. 4. Panel desplegable con resumen breve de cada pendiente. 5. Reconectar → flush FIFO `/api/v1` → reload. |
| **Excepciones** | Sin snapshot → “Sin datos offline”. Flush fallido → entrada queda; contador > 0. Filtros/paginación bloqueados offline. DONE/comentario no aplica a borradores locales. |
