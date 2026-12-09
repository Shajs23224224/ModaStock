# Evidencia académica y correspondencia con el informe

Referencia de origen: **Informe_Metodologia_ModaStock-1-1.pdf**, 13 páginas, 21 de noviembre de 2026, evidencia GA1-220501093-AA1-EV04. El informe fue consultado como insumo académico; no se redistribuye el documento original ni se simulan aprobaciones.

## Correspondencia con la lista de chequeo (Anexo A, página 13)
| Indicador | Evidencia del original | Complemento versionado | Situación |
|---|---|---|---|
| 1. Presentación de documentos escritos | Portada, secciones, referencias, paginación | Índice y ficha académica [README](README.md), identificación de evidencia | Documentado; ficha y evaluación por confirmar |
| 2. Justificación de metodología | §5 | [Scrum](01-scrum-plan-analisis.md) | Justificación documentada |
| 3. Contextualización del proyecto | §3 | [Actores y procesos](02-interesados-procesos.md) | Hipótesis y alcance documentados; negocio pendiente |
| 4. Contraste metodología/proyecto | §4–6 | [Scrum](01-scrum-plan-analisis.md), objetivos, artefactos y eventos | Documentado; ejecución formal no acreditada |
| 5. Mínimo cinco fuentes | §12 | Referencias abajo | Siete fuentes del original; evaluación por instructor |

## Cruce de numeraciones
Nunca identificar un requisito exclusivamente por su número sin indicar su catálogo.

| PDF (§8.2) | Capacidad | RF del repositorio |
|---|---|---|
| PDF-RF-01 | Autenticación y perfil | RF-01, RF-02, RF-03 |
| PDF-RF-02 | Catálogo | RF-04, RF-05, RF-19 |
| PDF-RF-03 | Tallas, colores, SKU | RF-06, RF-07 |
| PDF-RF-04 | Entradas | RF-09 |
| PDF-RF-05 | Salidas y ajustes | RF-10, RF-11, RF-12 |
| PDF-RF-06 | Consulta de existencias | RF-08, RF-18 |
| PDF-RF-07 | Historial | RF-13, RF-18, RF-20 |
| PDF-RF-08 | Alertas | RF-14, RF-15 |
| PDF-RF-09 | Reportes | RF-17 |

RF-16 (proveedores) amplía el alcance del informe (§3.3); RF-20 (auditoría administrativa) complementa el historial y permisos. Los 15 RNF del repositorio detallan la calidad planteada en §9–10. Existe discrepancia de metas: PDF p95 máximo 3 s frente a catálogo p95 menor a 2 s. Se conserva el catálogo como objetivo provisional más estricto, pendiente de acuerdo y medición con volumen y concurrencia definidos; no se afirma haber medido ninguna de las dos metas.

## Correspondencia de entregables de análisis (PDF §7, §11)
| Entregable esperado | Ubicación | Estado |
|---|---|---|
| Acta, Product Goal y plan | [01](01-scrum-plan-analisis.md) | Propuesta y acta documental, sin firma |
| Actores, glosario y AS-IS | [02](02-interesados-procesos.md) | Hipótesis, falta contrastar operación |
| TO-BE y casos de uso | [02](02-interesados-procesos.md), [ER](../fase-3/01-modelo-entidad-relacion.md) | Modelos disponibles |
| Product Backlog, fuentes, criterios | [03](03-backlog-trazabilidad.csv), [04](04-historias-aceptacion.md) | Orden propuesto, validación PO pendiente |
| Prototipo | Frontend implementado en fases 6, 11–13 | Código y build; recorrido de usuario pendiente |
| Trazabilidad e informe de riesgos | [03](03-backlog-trazabilidad.csv), [06](06-riesgos-decisiones-seguimiento.md) | Documentado |
| Aprobaciones reales | [07](07-validacion-actas-guia.md), [Issue #50](https://github.com/Shajs23224224/ModaStock/issues/50) | Pendiente |

## Referencias bibliográficas
Bibliografía del informe original (§12), conservada como fuente de apoyo; no constituye certificación de conformidad ISO ni nueva revisión de esas publicaciones.
1. Beck, K., et al. (2001). *Manifesto for Agile Software Development*. https://agilemanifesto.org/
2. International Organization for Standardization. (2019). *ISO 9241-210:2019. Human-centred design for interactive systems*. https://www.iso.org/standard/77520.html
3. International Organization for Standardization. (2023). *ISO/IEC 25010:2023. Product quality model*. https://www.iso.org/standard/78176.html
4. ISO, IEC e IEEE. (2018). *ISO/IEC/IEEE 29148:2018. Requirements engineering*. https://www.iso.org/standard/72089.html
5. Pressman, R. S., & Maxim, B. R. (2020). *Software engineering: A practitioner's approach* (9th ed.). McGraw-Hill Education.
6. Schwaber, K., & Sutherland, J. (2020). *La Guía Scrum* (versión español latinoamericano). https://scrumguides.org/docs/scrumguide/v2020/2020-Scrum-Guide-Spanish-Latin-South-American.pdf
7. SENA (s. f.). Instrumento de evaluación GA1-220501093-AA1-EV04 [material de formación citado en informe original].
