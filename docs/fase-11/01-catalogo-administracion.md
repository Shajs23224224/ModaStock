# Fase 11 — Catálogo y administración

## Alcance
Completar la gestión de productos, variantes, categorías, marcas, tallas, colores y usuarios sin eliminar datos históricos. Esta fase no implementa los módulos de reportes ni el historial visual de inventario (fases 12–13).

## Funcionalidades y permisos
- **STAFF:** consulta de productos activos con búsqueda y paginación; sin permisos de escritura al catálogo ni de administración de cuentas.
- **MANAGER y ADMIN:** crear, editar y desactivar productos, variantes y maestros de catálogo; consultar registros activos e inactivos. SKU manual o generado automáticamente con unicidad en persistencia.
- **ADMIN:** crear, consultar, editar, desactivar usuarios y asignar roles predefinidos (ADMIN, MANAGER, STAFF). No se permite desactivar ni degradar la propia cuenta. No se exponen hashes de contraseñas. La creación pública de cuentas sigue siendo STAFF.
- La edición y desactivación usan PUT con la representación del formulario. Las contraseñas iniciales se almacenan mediante el esquema Argon2 existente.
- Las existencias positivas deben regularizarse mediante movimientos válidos antes de desactivar un producto o variante. Las variantes con historial conservan su identidad (talla/color/SKU). No hay borrado físico. Los maestros referenciados por variantes activas no pueden desactivar tallas o colores.

## API
Todas las rutas tienen prefijo /api/v1.
| Método | Ruta | Propósito |
|---|---|---|
| GET | /products | Consulta activa, q, categoría, marca, limit/offset |
| GET | /admin/products | Consulta administrativa, filtros de estado, búsqueda, categoría, marca y paginación |
| POST | /products | Crear producto con categoría/marca opcional |
| PUT | /admin/products/{id} | Editar y activar/desactivar |
| GET | /admin/products/{id}/variants | Consultar variantes del producto |
| POST | /products/{id}/variants | Crear variante y saldo inicial cero |
| PUT | /admin/variants/{id} | Editar/desactivar variante |
| GET/POST | /admin/masters/{kind} | Consultar/crear categorías, marcas, tallas, colores |
| PUT | /admin/masters/{kind}/{id} | Editar/desactivar maestro |
| GET | /admin/roles | Roles disponibles |
| GET/POST | /admin/users | Consulta paginada y creación de usuarios |
| PUT | /admin/users/{id} | Cambiar datos, rol y estado |

## Migración
La revisión Alembic 20261209_0002 crea la tabla brands y el campo nullable products.brand_id con FK e índice. Debe aplicarse en un entorno controlado antes de publicar el código nuevo. Los productos anteriores conservan su información y quedan sin marca asignada. No se aplicó a ninguna BD persistente. La reversión elimina el nuevo campo y la tabla de marcas; requiere respaldo si contienen datos.

## Trazabilidad
Referencias del PDF: RF-01 a RF-03, RN-01, RN-02, RN-06 y RN-07.
Issues vinculados: #16 (administración usuarios), #17 (roles), #18 (registro/consulta productos), #19 (categorías), #20 (variantes), #21 (duplicados), #32 (filtros; parte de productos), #33 (desactivación). Validación de negocio pendiente de #50; no se declara aceptación por parte de usuarios reales.
## Verificación
Pruebas API SQLite: maestros, permisos, filtros, creación automática SKU, edición y desactivación, preservación del historial, administración de cuentas y roles. Las pruebas de PostgreSQL existentes requieren TEST_DATABASE_URL. El workflow Container CI valida las migraciones en PostgreSQL efímero. El cliente frontend cuenta con pruebas de contrato y compilación TypeScript/Vite. Las pruebas de navegador y validación con usuarios se reservan para fase 15.
