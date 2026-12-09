# Despliegue y operación — 0.15.0

## Topologías soportadas
- **Compose reproducible:** PostgreSQL 16, API Python 3.12, Nginx y React. Los contenedores no publican la BD; API solo interna. La interfaz se publica en el puerto WEB_PORT.
- **Publicación existente:** GitHub Pages en https://shajs23224224.github.io/ModaStock/ y backend configurado en https://modastock.onrender.com/api/v1. El workflow de Pages construye con npm ci y comprueba el frontend y las rutas /health/version y /health/ready del backend. Render es infraestructura separada: la publicación de Pages no prueba que Render haya actualizado su servicio.

## Actualización de entorno persistente
1. Revisar CI en la versión a publicar. Confirmar operador del servicio, dominio/TLS, CORS limitado a orígenes reales, credenciales seguras y configuración de DB. No reutilizar secretos de prueba ni dejar valores de ejemplo.
2. Acordar ventana de mantenimiento y backup; probar la restauración en una base aislada. Referencia [fase 10](../fase-10/01-despliegue-y-operacion.md).
3. Construir desde el commit aprobado. Iniciar BD, ejecutar migration explícita (alembic upgrade head), y arrancar API y frontend. La imagen API también ejecuta upgrade y semilla de roles idempotentes; no lanzar varias migraciones simultáneas. Seed de demo solo si existe una configuración deliberada para un entorno de demostración; no habilitarlo en el comercio real.
4. Verificar `/health`, `/health/ready`, `/health/version` (esperada 0.15.0). Readiness comprueba conectividad a base, no certifica migraciones ni integridad. Confirmar revisión Alembic con el operador.
5. Verificar publicación, acceso y operaciones con cuentas de validación autorizadas y datos aislados. El comprobador de producción del workflow realiza únicamente GET.
6. Registrar versión, fecha, responsable, métricas y resultado de aceptación. No cerrar la entrega real si la API está desactualizada.

## Recuperación
La CI crea un respaldo custom, restaura a una base **distinta** y contrasta tablas de negocio (producto, variante, movimiento, proveedor, alertas leídas y usuarios), unidades y revisión Alembic. Las pruebas y el downgrade se limitan a la BD efímera. En producción, no ejecutar downgrade o eliminación de volúmenes de forma automática. Mantener copias cifradas, verificar archivo y restauración en entorno aislado; definir RPO/RTO y retención con el comercio. Si es necesario revertir, decidir compatibilidad de esquema y restauración con autorización del responsable.

## Registro de publicación
- El workflow se dispara al integrar cambios en main o por ejecución manual.
- Si la comprobación de versión falla, el frontend puede estar publicado con un backend anterior o no disponible. No asumir que Render recibe actualizaciones automáticas ni modificar sus secretos desde el repositorio.
- El commit, resultado de cada job y los artefactos de Actions son evidencia técnica; documentar la aceptación real en las actas y mantener el seguimiento de incidencias.

### Publicación verificada el 09/12/2026
El PR [#56](https://github.com/Shajs23224224/ModaStock/pull/56) se integró en main (commit [783816e](https://github.com/Shajs23224224/ModaStock/commit/783816e93552315a462e580ae6f4d41f2c724c00)). El [workflow de despliegue](https://github.com/Shajs23224224/ModaStock/actions/runs/48344973333) completó build, deploy y verificación pública. El job 148449982271 confirmó: “Pages published and API version 0.15.0 ready.” Esto acredita publicación del frontend, versión compatible de API y conectividad a BD en ese instante (comprobaciones GET), no aprobación de usuarios, respaldo de datos persistentes ni prueba de escritura en producción.
