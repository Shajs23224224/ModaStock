# Fase 13 — Reportes y gestión avanzada

## Alcance y trazabilidad
- PDF-RF-09 / RF-17 (reportes): indicadores reales de inventario, existencias, agotados, movimientos por periodo, visualización y exportaciones.
- RF-16 (gestión de proveedores): proveedores asociados opcionalmente a entradas; búsqueda, edición, activación/desactivación y paginación.
- PDF-RF-08 / RF-15 y RF-20 (alertas y auditoría): alertas por usuario y registro de acciones administrativas.
- Backlog: alertas, proveedores, reportes, filtros y auditoría (#29–#32, #34). La documentación Scrum y la validación final corresponden a fases 14 y 15.

## Roles
| Operación | STAFF | MANAGER | ADMIN |
|---|---|---|---|
| Dashboard, reportes JSON, notificaciones y reconocimiento de alertas propias | Sí | Sí | Sí |
| Exportación CSV/PDF | No | Sí | Sí |
| Selección de proveedor (ID y nombre) y asociación a entradas | Sí | Sí | Sí |
| Gestión y datos de contacto de proveedores | No | Sí | Sí |
| Lectura de auditoría | No | No | Sí |

## Servicios
- GET /api/v1/reports/dashboard: conteo completo de productos registrados/activos, variantes activas con saldo, existencias, bajos, agotados, movimientos totales, serie diaria UTC de 30 días (unidades por tipo/dirección), diez categorías con más unidades y cinco productos activos recientes.
- GET /api/v1/reports/{stock,out-of-stock,movements}: datos filtrados y métricas agregadas de todos los resultados, no solo de la página actual. Paginación offset/limit (máximo 100). Stock bajo: cantidad positiva y menor o igual al mínimo positivo. Agotado: cantidad cero. Los reportes de stock excluyen registros inactivos; el historial conserva operaciones anteriores.
- Filtros de stock: texto, estado, talla y color; de movimientos: texto, tipo, responsable, proveedor y periodo [inicio, fin), con zona horaria.
- format=csv o format=pdf: descarga de todos los resultados filtrados; CSV UTF-8 con BOM y texto neutralizado para evitar fórmulas no deseadas; PDF paginado. Límites 5.000 filas CSV y 1.000 PDF; cuando se exceden, HTTP 422 pide acotar filtros, sin truncar.
- GET/POST /api/v1/suppliers, PUT /api/v1/suppliers/{id}, GET /api/v1/suppliers/options: gestión lógica; desactivar no altera el historial. Solo las nuevas entradas admiten proveedor activo; reintentos idénticos conservan su operación original.
- GET /api/v1/notifications: alertas activas, total y no leídas, paginación y filtro de no leídas. POST /api/v1/notifications/{variant_id}/read reconoce la versión consultada, de forma individual. Cambios en saldo o mínimo generan una versión nueva; una alerta resuelta desaparece.
- GET /api/v1/admin/audit-events: acciones administrativas con actor, entidad, fecha y detalles operativos; no registra contraseñas, tokens ni datos de contacto. La escritura del evento participa en la transacción de negocio. No se ofrece edición ni borrado de eventos.

## Persistencia
Migración Alembic 20261209_0004: tabla stock_alert_reads e índices para informes por proveedor/fecha y auditoría. Los proveedores y eventos ya tenían tablas desde la fase de datos. Aplicar `alembic upgrade head` en PostgreSQL de pruebas antes de actualizar un entorno persistente; realizar copia de seguridad y confirmar el procedimiento operativo.

## Validación
Pruebas Pytest de métricas, filtros, CSV/PDF, autorización, trazabilidad de proveedores, auditoría y estado individual/versionado de alertas. Integración PostgreSQL para reportes y reconocimiento de alertas. Pruebas Vitest para filtros, exportación binaria, asociación de proveedor y reconocimiento. Compilación TypeScript/Vite y CI Docker/migraciones. La validación de aceptación con usuarios, E2E completa y despliegue sobre entorno persistente se mantienen para las siguientes fases.
