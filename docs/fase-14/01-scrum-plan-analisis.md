# Aplicación de Scrum y plan de actividades

## Acta de inicio documental (no es acta firmada)
- Proyecto formativo: Construcción de software integrador de tecnologías orientadas a servicios.
- Resultado de aprendizaje: 220501093-01, planear actividades de análisis.
- Actividad GA1-220501093-AA1; evidencia GA1-220501093-AA1-EV04.
- Fecha del informe base: 21/11/2026; corte de revisión técnica: 09/12/2026.
- Programa: Análisis y Desarrollo de Software, SENA. Ficha, responsables nominales y firmas: por confirmar con el aprendiz y el negocio.
- Alcance: inventario de ropa en una tienda, catálogo, talla/color, saldo, movimientos, alertas, informes, roles y proveedores. Excluye POS, pagos, facturación, contabilidad, multiubicación y aplicación nativa hasta aprobación.
- Resultado esperado: especificación trazable y un incremento utilizable; el código existente es evidencia técnica, no sustituye una revisión con interesados.

## Product Goal
Ofrecer una solución confiable y sencilla que permita a comercios de ropa registrar y consultar existencias por variante, preservar la trazabilidad de movimientos y disponer de información oportuna para gestionar reposiciones.

## Selección del marco
Scrum es un marco ligero de trabajo, no una receta completa. Su inspección y adaptación permiten resolver incertidumbres de SKU, inventario y permisos en ciclos acotados. Cascada facilita planificación secuencial con requisitos estables, pero encarece cambios tardíos. Kanban permite flujo continuo y control visual del trabajo; Scrum añade objetivos de Sprint y revisión periódica. XP aporta prácticas técnicas (pruebas, integración continua) complementarias. Se mantiene Scrum con ingeniería de requisitos y modelado complementarios, acorde a las secciones 4–6 del PDF.

## Responsabilidades y artefactos
| Responsabilidad | Propuesta | Evidencia esperada |
|---|---|---|
| Product Owner | Representante autorizado del comercio, por designar | Product Goal, orden del backlog y decisiones de aceptación |
| Scrum Master | Facilitador, por designar | Impedimentos, facilitación y acciones de mejora |
| Developers | Aprendiz/equipo de desarrollo | Modelo, código, pruebas, Sprint Backlog e incremento |
| Interesados | Propietario, encargado, operador y otros por validar | Necesidades, observaciones y evaluación de tareas |

El rol técnico ADMIN no equivale al Product Owner. En contexto académico una persona puede asumir varias tareas; no hay evidencia de las asignaciones formales. Product Backlog → Product Goal; Sprint Backlog → Sprint Goal (por qué, qué y cómo); Increment → Definition of Done. Una colección de documentos no validados no constituye por sí sola un incremento del producto.

## Cadencia propuesta: tres Sprints de dos semanas
Las fechas se expresan relativas al inicio acordado, no como reuniones realizadas en el pasado. Cada Sprint incluye Planning, Daily Scrum de 15 minutos para Developers, Review con interesados y Retrospective. Refinamiento continuo, no evento obligatorio. Capacidad y estimaciones se acuerdan en Planning; no se imputan puntos o horas ficticias.

| Sprint | Días laborables relativos | Sprint Goal | Selección / plan | Condición de cierre |
|---|---|---|---|---|
| S1 | 1–10 | Comprender contexto y acordar visión | A1 acta y objetivo; A2 mapa; A3 entrevistas/observación y glosario | Contexto, AS-IS y visión revisados por representante |
| S2 | 11–20 | Especificar necesidades y reglas | A4 elicitación; A5 modelado TO-BE y prototipo; A6 requisitos; A7 criterios y orden inicial | Historias prioritarias revisables, fuentes y supuestos identificados |
| S3 | 21–30 | Validar, priorizar y consolidar | A8 recorrido prototipo y validación; ajustes A7; revisión de riesgos, dependencias y trazabilidad | PO confirma prioridades y entregables críticos cumplen DoD |

Sprint Backlog propuesto:
- S1: revisar PDF y especificación, identificar responsables, solicitar disponibilidad, inducir ejemplos de inventario, registrar hipótesis. Entregables: acta documental, [interesados y procesos](02-interesados-procesos.md), objetivo y glosario.
- S2: descomponer necesidades, modelar variantes y movimientos, formular casos Given/When/Then y calidad, revisar contratos y prototipo actual. Entregables: [historias](04-historias-aceptacion.md), [matriz](03-backlog-trazabilidad.csv), [modelo de datos](../fase-3/01-modelo-entidad-relacion.md).
- S3: invitar y ejecutar revisión real, acordar criterios y prioridades, resolver discrepancias, documentar resultados y volver a comprobar trazabilidad. Entregables: matriz actualizada, registro de decisiones, actas y aceptación. **La ejecución con usuarios permanece pendiente** (#50).

| Evento | Momento sugerido | Registro mínimo |
|---|---|---|
| Planning | Inicio de cada Sprint | Objetivo, elementos seleccionados, plan y capacidad |
| Daily Scrum | Cada día laborable | Avance al objetivo, adaptación e impedimentos |
| Review | Cerca del cierre | Incremento mostrado, asistentes reales, observaciones y decisiones |
| Retrospective | Cierre | Qué funcionó, qué mejorar, acción y responsable |

## Definition of Done
Análisis: identificador, fuente, redacción verificable, prioridad, dependencias, criterios, reglas y supuestos; trazabilidad a procesos/modelos/pruebas; revisión registrada por responsable y observaciones atendidas. Desarrollo: cambios integrados, criterios automatizables verificados, permisos y consistencia respetados, migraciones revisadas cuando aplican, documentación y revisión técnica; no hay defectos bloqueantes conocidos para ese alcance. Aceptación del negocio: sesión real, resultado y decisión documentada. Una historia técnicamente probada pero no aceptada permanece en revisión.

## Control del cambio
Registrar solicitud, origen, razón, valor, impacto, dependencias y decisión del PO. Refinar y reordenar sin comprometer Sprint Goal. Cambios a requisitos se reflejan en catálogo, CSV, Issue y pruebas; los cambios de alcance se registran en [decisiones](06-riesgos-decisiones-seguimiento.md).
