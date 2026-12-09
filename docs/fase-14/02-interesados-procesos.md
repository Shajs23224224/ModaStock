# Interesados, glosario y procesos

## Mapa de interesados propuesto
| Actor | Interés / influencia estimados | Necesidad | Técnica para confirmar |
|---|---|---|---|
| Propietario/gerente | Alto / alto | Visibilidad y control de permisos | Entrevista y Review |
| Encargado de inventario | Alto / alto | Exactitud de variante, ajustes y reposición | Observación contextual y recorrido |
| Vendedor/operador | Alto / medio | Consulta y movimientos rápidos | Prueba observada de tareas |
| Proveedor/compras | Medio / medio | Datos y soporte de entradas | Revisión de formatos |
| Instructor SENA | Alto / alto académico | Evidencia de método, trazabilidad y fuentes | Revisión de entrega |
| Developers | Alto / alto técnico | Reglas, pruebas y mantenibilidad | Refinamiento |

La disponibilidad y características del comercio no se han confirmado. ADMIN administra cuentas, auditoría y catálogo; MANAGER gestiona catálogo, proveedores, ajustes y exportaciones; STAFF consulta y registra entradas/salidas. El consultor de solo lectura de la propuesta inicial no tiene rol independiente implementado. El acceso del proveedor es indirecto.

## Glosario
| Término | Significado aplicado |
|---|---|
| Producto / referencia | Modelo comercial de prenda; referencia del modelo identifica producto |
| Variante | Combinación de producto, talla y color |
| SKU | Código único de variante; distinto de referencia del producto |
| Existencia | Cantidad entera disponible de una variante |
| Entrada / salida | Movimiento que incrementa / disminuye el saldo |
| Ajuste | Corrección justificada por diferencias de conteo |
| Stock mínimo | Umbral por variante; cero deshabilita alerta por umbral |
| Agotado | Saldo cero; estado independiente del mínimo |
| Idempotencia | Reintento idéntico no duplica un movimiento |
| Proveedor | Origen opcional de entrada, desactivable sin borrar historial |
| Conciliación | Comparación del saldo con el historial; no modifica datos |
| Ubicación | Tienda/bodega; múltiples ubicaciones están fuera del MVP |

## AS-IS: hipótesis de trabajo, no observación realizada
Se supone que un comercio puede trabajar con listados manuales o archivos, registrar por referencia, confirmar físicamente la disponibilidad y consolidar reportes separados. Esto puede confundir tallas y colores. Validar mediante entrevista, observación y revisión de formatos.

```mermaid
flowchart TD
 A["Recepción o venta"] --> B["Consultar registro existente"]
 B --> C["Contar prendas"]
 C --> D["Actualizar registro manual"]
 D --> E["Consolidar inventario"]
```

## TO-BE: movimiento en ModaStock
```mermaid
flowchart TD
 A["Seleccionar variante y movimiento"] --> B{"Rol y datos válidos"}
 B -->|No| C["Rechazar sin modificar saldo"]
 B -->|Sí| D["Consultar saldo y clave de operación"]
 D --> E{"Operación nueva y saldo válido"}
 E -->|Reintento idéntico| F["Devolver movimiento original"]
 E -->|Inválido| C
 E -->|Sí| G["Confirmar saldo e historial"]
 G --> H["Actualizar consultas y alertas"]
```

## Casos de uso
| Caso | Actor | Precondición / éxito / excepción |
|---|---|---|
| CU-01 Autenticación | Todos | Cuenta activa; sesión válida; credenciales inválidas rechazadas |
| CU-02 Catálogo | MANAGER/ADMIN | Maestros activos; alta y variantes únicas; duplicado rechazado |
| CU-03 Consulta | Todos | Sesión; filtros y saldos; sin coincidencias se informa |
| CU-04 Entrada/salida | Todos | Variante activa, unidades positivas y clave; saldo e historial; salida insuficiente rechazada |
| CU-05 Ajuste/conciliación | MANAGER/ADMIN | Motivo y conteo vigente; ajuste trazable; conflicto requiere actualizar |
| CU-06 Alertas y reportes | Todos; exportación MANAGER/ADMIN | Mínimo configurado o agotado; filtros; permiso para descarga |
| CU-07 Proveedores | MANAGER/ADMIN; selección STAFF | Alta y entrada vinculada; inactivo no seleccionable para nuevas entradas |
| CU-08 Administración | ADMIN | Alta/edición de cuentas; auditoría consultable; STAFF denegado |

## Cruce de reglas del PDF con las reglas del repositorio
| PDF §8.4 | Reglas de Fase 1 | Política técnica observada |
|---|---|---|
| RN-01, RN-02 | RN-01, RN-02 | SKU y combinación producto/talla/color únicos, incluidos registros inactivos |
| RN-03 | RN-04, RN-06, RN-10 | Registro de responsable, motivo, fecha y saldo anterior/posterior, atómico |
| RN-04 | RN-05 | Cantidad entera positiva y dirección de ajuste explícita |
| RN-05 | RN-03 | Se rechaza saldo negativo; decisión por confirmar con negocio |
| RN-06 | RN-06, RN-08 | Desactivación lógica, sin perder movimientos; saldo debe regularizarse primero |
| RN-07 | RN-09 | Permisos en servidor según roles técnicos |

Complementos: mínimo cero no dispara alerta por umbral, pero saldo cero siempre aparece como agotado (RN-07 del repositorio); reintentos idempotentes y saldo esperado en ajustes. Modelo de datos: [ER](../fase-3/01-modelo-entidad-relacion.md). Arquitectura: [fase 2](../fase-2/01-arquitectura-del-software.md).
