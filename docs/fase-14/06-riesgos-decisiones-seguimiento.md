# Riesgos, decisiones y seguimiento

Corte técnico 09/12/2026. Probabilidad e impacto son estimaciones cualitativas propuestas, no mediciones. Los responsables son funciones por asignar.

| Riesgo | Prob. / impacto | Tratamiento y señal de control | Responsable propuesto | Estado |
|---|---|---|---|---|
| R-01 Usuarios no disponibles | Media / alta | Acordar sesiones breves; no cerrar #50 sin evidencia | PO/SM | Abierto |
| R-02 Confusión SKU/referencia | Alta / alta | Glosario y casos reales; verificar duplicados | Developers/PO | Mitigación técnica |
| R-03 Cambios sin priorizar | Media / alta | Backlog único, solicitud de cambio y decisión PO | PO | Abierto |
| R-04 Saldos iniciales incompletos | Media / alta | Revisar datos, registrar entrada inicial y conciliar | Encargado/Developers | Pendiente |
| R-05 Movimientos duplicados o sin registro | Media / alta | Idempotencia, transacción, pruebas de concurrencia | Developers | Mitigación técnica |
| R-06 Capacidad insuficiente | Media / media | Refinar historias, estimar en Planning, limitar WIP | Developers/SM | Abierto |
| R-07 Respaldo o seguridad insuficiente | Media / alta | Política y restauración de prueba, verificar configuración | Responsable técnico | Pendiente |
| R-08 Rendimiento y compatibilidad sin medir | Media / alta | Protocolo reproducible p95, navegadores y dispositivos | Developers | Pendiente fase 15 |
| R-09 Aceptación confundida con CI | Alta / alta | Distinguir estado técnico y aprobación; no cerrar Issues automáticamente | PO/Developers | Abierto |

## Registro de decisiones
| ID | Decisión registrada a corte | Fundamento / evidencia | Validación |
|---|---|---|---|
| D-01 | Scrum como marco, prácticas de requisitos complementarias | PDF §5–7, [plan](01-scrum-plan-analisis.md) | Propuesta |
| D-02 | React/FastAPI/PostgreSQL | [Decisiones fase 2](../fase-2/02-decisiones-tecnologicas.md) | Implementado |
| D-03 | Inventario único y cantidades enteras | [Fase 1](../fase-1/01-especificacion-del-proyecto.md) y esquema | Confirmación negocio pendiente |
| D-04 | Impedir saldo negativo, conservar historial y desactivar lógicamente | [Fase 11](../fase-11/01-catalogo-administracion.md), [fase 12](../fase-12/01-inventario-trazabilidad.md) | Pruebas técnicas |
| D-05 | Mínimo cero deshabilita umbral, agotado sigue visible | [Fase 12](../fase-12/01-inventario-trazabilidad.md) | Pruebas técnicas |
| D-06 | Proveedores solo en entradas, exportaciones MANAGER/ADMIN, auditoría ADMIN | [Fase 13](../fase-13/01-reportes-gestion-avanzada.md) | Pruebas técnicas |
| D-07 | Numeraciones PDF y repositorio separadas; meta rendimiento más estricta provisional | [Cruce](05-evidencia-sena.md) | Acuerdo PO pendiente |
| D-08 | No declarar Sprints ejecutados ni aceptación no observada | Fuente Git y registros de prueba; #50 | Política documental |

## Indicadores al corte
- Cobertura documental: número de requisitos con fuente, historia, criterio, dependencia y evidencia / 35. La comprobación automatizada exige 35 de 35 filas completas; no mide aceptación.
- Requisitos validados por interesado: no hay actas disponibles; 0/35 acreditados documentalmente, no significa rechazo.
- Elementos reabiertos: sin registro confiable de reaperturas; no se infiere cero.
- Bloqueos: falta designación/participación real del PO y usuarios (#50), medición de calidad fase 15 y comprobación del tablero externo #51.
- Criterios cumplidos: se mantienen pruebas concretas y estados Parcial/Prueba técnica/Pendiente; no se calcula porcentaje de aceptación a partir de número de tests.
- Velocidad y burndown: no disponibles; requieren Sprint Backlog fechado con estimaciones reales.

## Formato de solicitud de cambio
ID y fecha; origen/interesado; necesidad/justificación; RF/RNF y criterios afectados; valor/urgencia; riesgo y dependencias; impacto sobre Sprint Goal; decisión PO (pendiente/aprobado/rechazado) y fecha; Issue/PR y pruebas; evidencia de validación. Ninguna solicitud se considera aprobada por aparecer aquí.
