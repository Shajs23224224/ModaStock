# Fase 12 — Inventario y trazabilidad

## Alcance y reglas
- Panel de existencias paginado y buscable por nombre, referencia o SKU; filtros por talla, color y estado. El API también acepta product_id.
- Saldo y catálogo activo: los registros de productos/variantes inactivos no se muestran como inventario operacional. El historial mantiene los registros inactivos.
- STAFF, MANAGER y ADMIN registran entradas y salidas. MANAGER y ADMIN registran ajustes positivos/negativos, configuran mínimos, consultan conciliación y registran conteos físicos.
- Cantidad entera positiva, motivo obligatorio no vacío, referencia opcional. El API valida que el saldo final no sea negativo ni exceda el rango de INTEGER.
- El servidor exige Idempotency-Key en POST de movimientos. El cliente crea una clave por operación, conserva la solicitud en sessionStorage del usuario mientras espera confirmación y reintenta con el mismo cuerpo/clave si falla la comunicación. No se confunde una petición sin confirmar con una operación fallida.
- Un conteo físico compara saldo consultado con cantidad contada; si difieren, genera un ajuste cuyo expected_stock se comprueba dentro de la transacción, después de adquirir el bloqueo. Si el saldo cambió, se rechaza y se solicita revisión. Si coinciden, se informa que no se escribió un movimiento.
- Umbral cero significa no configurado. El agotamiento (cantidad = 0) tiene su propia alerta para todas las variantes activas; stock bajo no agotado significa 0 < cantidad <= mínimo positivo. La compatibilidad low_stock_only de API devuelve las variantes que alcanzaron un mínimo positivo, incluidas las agotadas con mínimo positivo.
- Historial de solo lectura con fecha local en UI, tipo, actor, producto, talla/color, SKU, cantidad, motivo, referencia y saldo anterior/posterior. Los filtros de fecha se traducen a instantes ISO con zona horaria, inicio inclusivo y fin exclusivo.
- Conciliación lectora: compara saldo persistido con la suma neta de (stock_after - stock_before) de todos los movimientos desde cero. Señala saldos faltantes o diferencias, incluidas variantes inactivas. No hace correcciones silenciosas ni sustituye la auditoría de una cadena histórica completa. Los conteos físicos se realizan explícitamente con ajustes, no modificando el saldo directamente.

## Contratos API (prefijo /api/v1)
| Método | Ruta | Cambios |
|---|---|---|
| GET | /inventory/stock | q, product_id, size_id, color_id, stock_status=all/available/low/out/alert, limit, offset |
| GET | /inventory/summary | Totales activos de variantes, unidades, bajo stock, agotadas y número de movimientos históricos |
| GET | /inventory/movements | variant_id, product_id, user_id, q, user_q, movement_type, start_at, end_at, limit, offset; identidad y datos de variante incluidos |
| POST | /inventory/movements | Idempotency-Key obligatoria; ADJUSTMENT restringido a MANAGER/ADMIN; expected_stock opcional solo para ajustes |
| PATCH | /variants/{id}/minimum-stock | Configurar mínimo no negativo; requiere producto y variante activos |
| GET | /inventory/reconciliation | q, discrepancies_only, limit, offset; solo MANAGER/ADMIN |

## Migración y despliegue
Revisión Alembic 20261209_0003 agrega índices de fecha, variante/fecha y usuario/fecha para historial. No modifica ni elimina registros. El workflow de contenedores prueba upgrade/downgrade en PostgreSQL efímero. Aplicar según el procedimiento de despliegue existente. El producto no requiere migrar umbrales: los ceros existentes representan ausencia de umbral.

## Trazabilidad académica
PDF RF-04 a RF-08; HU-01, HU-02, HU-03; RN-03, RN-04, RN-05, RN-07.
Issues del catálogo: #22, #23, #24, #25, #26, #27, #28, #29, #32 (filtros de movimientos), #37, #38 y #45. Validación formal de reglas con usuarios representativos sigue pendiente (#50).
El desarrollo de informes y exportaciones, proveedores y eventos administrativos corresponde a fase 13.

## Verificación
Pytest: filtros, estados, alertas, permisos, idempotencia obligatoria, reintentos, conflicto por saldo desactualizado, cantidad inválida, lectura de historial y comparación de saldo neto; integración PostgreSQL de salidas concurrentes y reintentos concurrentes de un mismo conteo. Vitest: contratos HTTP, cálculo de ajustes, límites, fechas y persistencia serializable de la solicitud. TypeScript y Vite: compilación. La validación de interfaces en navegadores y con usuarios queda para la fase 15.
