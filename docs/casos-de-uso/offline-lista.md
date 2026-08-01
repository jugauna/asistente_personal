# CU: Lista offline (última sincronizada)

| Campo | Valor |
|-------|--------|
| **Nombre** | Consultar lista de tareas sin conexión |
| **Actor** | Usuario personal |
| **Precondiciones** | App abierta online al menos una vez; SW registrado; snapshot en IndexedDB |
| **Flujo** | 1. Online: se cachea la lista actual. 2. Sin red: banner + lista desde IndexedDB. 3. Sin crear/paginar hasta reconectar. |
| **Excepciones** | Sin snapshot previo → mensaje “Sin datos offline”. |
