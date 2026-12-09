# Validación, registros de Scrum y guía funcional

## Guía rápida de uso (versión técnica fase 13)
1. Iniciar sesión con una cuenta activa. El registro público asigna STAFF; ADMIN asigna roles desde Usuarios y roles. Cerrar sesión elimina el token de la sesión local.
2. ADMIN/MANAGER: en Productos gestionar maestros y crear referencia; añadir variantes talla/color. No duplicar SKU ni combinación. Registrar saldo inicial como entrada.
3. Inventario: buscar una variante por SKU/referencia; registrar entrada o salida con cantidad positiva y motivo; entrada admite proveedor activo. Si se desconoce si la operación se confirmó, usar el reintento disponible sin cambiar datos.
4. Ajustes MANAGER/ADMIN: indicar conteo físico y motivo. Si hay conflicto de saldo, refrescar y comprobar físicamente antes de volver a confirmar. Conciliación identifica diferencias sin corregirlas automáticamente.
5. Movimientos: filtrar por tipo, responsable y periodo; consultar saldo anterior/posterior. No borrar registros; corregir con ajuste autorizado.
6. Alertas: revisar bajo stock/agotados, configurar mínimo con rol autorizado; leer notificación propia. Si cambia saldo o mínimo, reaparece sin leer.
7. Reportes: consultar stock, agotados y movimientos; elegir filtros y descargar CSV/PDF con rol MANAGER/ADMIN; si el resultado supera el límite, reducir periodo/filtros.
8. Proveedores: MANAGER/ADMIN crea, modifica o desactiva; el histórico se conserva. ADMIN consulta auditoría de operaciones administrativas.
9. Si la API no está disponible, revisar conectividad y avisar al responsable técnico. No compartir credenciales ni asumir que una operación fallida fue confirmada.

## Protocolo de validación real (pendiente)
Objetivo: comprobar necesidades, criterios de aceptación y errores con un usuario representativo. Obtener autorización para tomar notas y usar datos ficticios en entorno de pruebas. No registrar datos personales innecesarios. Participantes propuestos: propietario/encargado, operador, PO y aprendiz. Duración estimada 45–60 min.

| Escenario | Tarea y datos de prueba | Resultado esperado / evidencia a registrar |
|---|---|---|
| VA-01 | Iniciar sesión STAFF; intentar función ADMIN | Acceso válido y restricción; observar errores y claridad |
| VA-02 | Crear camisa con M/azul y L/azul, buscar ambas | SKU y saldos independientes; no duplicación |
| VA-03 | Entrada 10, salida 4; intentar salida 7 | Saldo 6 y rechazo sin cambios; historial verificable |
| VA-04 | Ajuste conteo a 3 con motivo; mínimo 4 | Ajuste trazable y alerta bajo stock |
| VA-05 | Revisar alertas, marcar leída y modificar saldo | Estado por usuario y actualización |
| VA-06 | Crear proveedor, entrada y desactivar proveedor | Origen histórico conservado; nuevo uso rechazado |
| VA-07 | Filtrar periodo, exportar, comparar totales | CSV/PDF y vista coinciden; STAFF no exporta |
| VA-08 | Administrar usuario y consultar auditoría | Evento con actor, entidad y fecha sin credenciales |
| VA-09 | Simular desconexión controlada y restablecer | Mensaje comprensible; verificar resultado antes de repetir |

Registrar por tarea: navegador/dispositivo, fecha, rol ficticio, criterio, resultado (aprobado/no aprobado/no ejecutado), errores, tiempo, observación del usuario, evidencia anonimizada y decisión PO. Preguntar por ubicaciones, soportes de entrada, límites de ajuste, categorías, mínimos, reportes y datos de proveedores. Revisar objetivos de rendimiento y recuperación. Actualizar catálogo, matriz, Issues y decisiones con hallazgos. Confirmar si quedan requisitos fuera del MVP.

## Plantillas de actas (no ejecutadas, sin firmas)
- **Inicio / elicitación:** fecha real, lugar/modalidad, participantes y responsabilidades, objetivo, técnicas realizadas, hallazgos, dudas, acuerdos, responsables y próxima revisión.
- **Planning:** Sprint, fecha, objetivo, participantes, elementos elegidos y capacidad, estimaciones acordadas, plan y dependencias.
- **Daily Scrum:** fecha, avance al objetivo, plan adaptado, impedimentos, acción.
- **Review:** fecha, versión y entorno mostrado, historias verificadas, observaciones de interesados, decisiones de alcance, acciones y responsables.
- **Retrospective:** fecha, participantes, prácticas que funcionaron, problemas observados, mejora prioritaria, responsable y fecha de revisión.
- **Aceptación:** fecha y versión, responsable autorizado por negocio, criterios/resultado por ID, incidencias, aceptación total/parcial/rechazo, condiciones, aprobación real y referencia de evidencia.

## Registro de ejecución disponible
| Evento | Evidencia disponible | Situación |
|---|---|---|
| Revisión documental | Informe metodológico, catálogo y Git | Ejecutada técnicamente al corte |
| Elicitación/observación de comercio | No aportada | Pendiente |
| Planning, Daily, Review, Retrospective formales | No aportada | Pendiente; no reconstruir ficticiamente |
| Aceptación de negocio | No aportada | Pendiente #50 |

Las plantillas no constituyen actas ejecutadas. La firma y ficha académica se completan únicamente con información auténtica.
