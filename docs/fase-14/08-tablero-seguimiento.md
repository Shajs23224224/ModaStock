# Tablero versionado de seguimiento

Vista de trabajo basada en los 35 Issues existentes (#15–#49), verificados abiertos al 09/12/2026. El CSV es la fuente del orden y estado técnico; los Issues son la fuente de conversación y seguimiento individual. No se declara Sprint activo ni se cierran requisitos sin aprobación.

| Estado | Cantidad | Interpretación |
|---|---:|---|
| Prueba técnica | 23 | Prueba relacionada existente y CI de fase 13 en verde; falta aceptación. |
| Parcial | 9 | Existe implementación o evidencia parcial; cobertura/medición pendiente. |
| Pendiente | 3 | Falta validación específica. |

## Vista por estado

| Product Backlog / pendiente | En revisión y pruebas / parcial | En revisión y pruebas / prueba técnica |
|---|---|---|
| [RNF-05](https://github.com/Shajs23224224/ModaStock/issues/39) | [RF-01](https://github.com/Shajs23224224/ModaStock/issues/15) | [RF-03](https://github.com/Shajs23224224/ModaStock/issues/17) |
| [RNF-12](https://github.com/Shajs23224224/ModaStock/issues/46) | [RNF-06](https://github.com/Shajs23224224/ModaStock/issues/40) | [RNF-01](https://github.com/Shajs23224224/ModaStock/issues/35) |
| [RNF-13](https://github.com/Shajs23224224/ModaStock/issues/47) | [RNF-07](https://github.com/Shajs23224224/ModaStock/issues/41) | [RNF-02](https://github.com/Shajs23224224/ModaStock/issues/36) |
| — | [RNF-09](https://github.com/Shajs23224224/ModaStock/issues/43) | [RF-02](https://github.com/Shajs23224224/ModaStock/issues/16) |
| — | [RNF-10](https://github.com/Shajs23224224/ModaStock/issues/44) | [RF-04](https://github.com/Shajs23224224/ModaStock/issues/18) |
| — | [RNF-14](https://github.com/Shajs23224224/ModaStock/issues/48) | [RF-05](https://github.com/Shajs23224224/ModaStock/issues/19) |
| — | [RF-20](https://github.com/Shajs23224224/ModaStock/issues/34) | [RF-06](https://github.com/Shajs23224224/ModaStock/issues/20) |
| — | [RNF-08](https://github.com/Shajs23224224/ModaStock/issues/42) | [RF-07](https://github.com/Shajs23224224/ModaStock/issues/21) |
| — | [RNF-15](https://github.com/Shajs23224224/ModaStock/issues/49) | [RNF-04](https://github.com/Shajs23224224/ModaStock/issues/38) |
| — | — | [RF-08](https://github.com/Shajs23224224/ModaStock/issues/22) |
| — | — | [RF-09](https://github.com/Shajs23224224/ModaStock/issues/23) |
| — | — | [RF-10](https://github.com/Shajs23224224/ModaStock/issues/24) |
| — | — | [RF-11](https://github.com/Shajs23224224/ModaStock/issues/25) |
| — | — | [RNF-03](https://github.com/Shajs23224224/ModaStock/issues/37) |
| — | — | [RF-12](https://github.com/Shajs23224224/ModaStock/issues/26) |
| — | — | [RF-13](https://github.com/Shajs23224224/ModaStock/issues/27) |
| — | — | [RNF-11](https://github.com/Shajs23224224/ModaStock/issues/45) |
| — | — | [RF-14](https://github.com/Shajs23224224/ModaStock/issues/28) |
| — | — | [RF-15](https://github.com/Shajs23224224/ModaStock/issues/29) |
| — | — | [RF-19](https://github.com/Shajs23224224/ModaStock/issues/33) |
| — | — | [RF-17](https://github.com/Shajs23224224/ModaStock/issues/31) |
| — | — | [RF-16](https://github.com/Shajs23224224/ModaStock/issues/30) |
| — | — | [RF-18](https://github.com/Shajs23224224/ModaStock/issues/32) |

- Sprint Backlog / En desarrollo: sin selección formal acreditada.
- Hecho: 0 requisitos con aceptación del negocio documentada.
- [Backlog ordenado y criterios](03-backlog-trazabilidad.csv).
- [Issues de requisitos](https://github.com/Shajs23224224/ModaStock/issues).
- [Issue #50: validación con usuario](https://github.com/Shajs23224224/ModaStock/issues/50).
- [Issue #51: tablero Projects V2](https://github.com/Shajs23224224/ModaStock/issues/51).

Esta vista Markdown es un tablero documental en GitHub, no un objeto GitHub Projects V2. El conector no ofrece operaciones Projects V2. La consulta de [Projects del repositorio](https://github.com/Shajs23224224/ModaStock/projects) el 09/12/2026, sin sesión iniciada en el navegador, mostró «No projects found» (ningún proyecto vinculado visible). La creación/configuración de un tablero externo permanece pendiente hasta contar con acceso autenticado y verificar las 35 tarjetas.

## Evidencia técnica retrospectiva

| Entrega | PR y commit de integración | Evidencia |
|---|---|---|
| Fase 11 | [#52](https://github.com/Shajs23224224/ModaStock/pull/52), fdd38ab | Catálogo y administración |
| Fase 12 | [#53](https://github.com/Shajs23224224/ModaStock/pull/53), 328c896 | Inventario y trazabilidad |
| Fase 13 | [#54](https://github.com/Shajs23224224/ModaStock/pull/54), 3e7672f | Reportes y gestión avanzada; CI backend, frontend y contenedores aprobada |

Estas entregas son incrementos técnicos del roadmap, no actas de Scrum ni Sprints evaluados. Fase 15: aceptación real, calidad integral y despliegue.
