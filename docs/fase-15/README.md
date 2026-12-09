# Fase 15 — Calidad, validación integral y despliegue

Candidato a entrega **0.15.0**. Este cierre técnico mantiene separadas las pruebas automatizadas, la publicación del frontend y la aceptación formal del negocio. No se declara aprobado un entorno persistente sin observaciones verificables.

## Entregables
- [Pruebas, métricas y aceptación](01-validacion-calidad.md).
- [Despliegue, recuperación y operación](02-despliegue-operacion.md).
- [Matriz académica de fase 14](../fase-14/03-backlog-trazabilidad.csv), con 35 requisitos.
- [Scripts de calidad HTTP](../../scripts/qa_phase15.py) y [navegador real](../../scripts/e2e_phase15.py).
- [Container CI](../../.github/workflows/container-ci.yml) ejecuta las comprobaciones con datos ficticios y PostgreSQL efímero.
- [Publicación Pages](../../.github/workflows/deploy-pages.yml) verifica la publicación y la versión del backend sin registrar movimientos en producción.

## Criterio de salida
1. CI backend, frontend, contenedores y documentación en verde.
2. Pruebas de navegador y restauración sobre entorno desechable ejecutadas.
3. Publicación de Pages y servicio backend compatible comprobados (si la infraestructura externa permite el despliegue).
4. Validación con usuarios e instructor registrada por sus responsables, Issue #50. Tablero GitHub Projects nativo pendiente #51, distinto del tablero documental.
5. Configuración, respaldo real, HTTPS, permisos y monitoreo del entorno persistente verificados por su operador.

La fase entrega mecanismos reproducibles y evidencias de CI, no una certificación ISO, de accesibilidad, seguridad o alta disponibilidad. No se publica ningún dato de prueba en producción.
