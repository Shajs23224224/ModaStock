# Informe y protocolo de validación

## Resultados locales reproducibles (09/12/2026)
- Backend: 35 pruebas superadas; 4 de PostgreSQL omitidas por falta de servicio local. GitHub Backend CI dispone de PostgreSQL 16.
- Frontend: ejecutar Vitest y build TypeScript con el lockfile publicado.
- HTTP real, SQLite desechable, servidor Uvicorn, catálogo de demostración (4 productos, 5 variantes), 50 consultas medidas, cuatro trabajadores, 10 muestras por ruta. Método: percentil 95 por rango más cercano; con 10 muestras p95 coincide con el máximo.

| Consulta | p95 local (ms) | Meta provisional (ms) |
|---|---:|---:|
| Dashboard | 30,45 | < 2000 |
| Reporte stock | 32,92 | < 2000 |
| Reporte movimientos | 31,09 | < 2000 |
| Inventario stock | 26,61 | < 2000 |
| Notificaciones | 17,48 | < 2000 |

Resultados ilustran carga pequeña local; no prueban rendimiento de producción ni concurrencia con un inventario masivo. El informe original propone 3 segundos; el catálogo mantiene 2 segundos provisionalmente. Medir con volumen representativo acordado con negocio antes de cerrar RNF-05.

## Escenarios en CI
| ID | Escenario | Evidencia prevista |
|---|---|---|
| Q-01 | API, permisos, idempotencia, saldos y concurrencia | Pytest, PostgreSQL 16 |
| Q-02 | Contratos del cliente y build | Vitest, TypeScript, lockfile npm |
| Q-03 | Navegador de escritorio: login, entrada, salida, rechazo, conteo e historial | Playwright Chromium en Compose |
| Q-04 | Notificación por usuario, proveedor y descargas PDF/CSV | Playwright Chromium y pruebas API |
| Q-05 | Guía, cierre de sesión, registro STAFF, menú móvil | Playwright Chromium en 390×844 |
| Q-06 | HTTP de lectura y p95 con datos de prueba | qa_phase15.py, JSON de resultados |
| Q-07 | Upgrade, arranque completo, respaldo y restauración a segunda BD, downgrade | Container CI; compara conteos, saldo total y revisión |
| Q-08 | Trazabilidad y enlaces | Documentation CI |
| Q-09 | Publicación Pages, versión y readiness API | Deploy workflow, solo lecturas |

Los scripts de escritura tienen guardia de destino loopback y están diseñados exclusivamente para bases desechables con fixtures sintéticos. Un resultado de browser E2E no acredita entrevista o aceptación. Chromium escritorio y emulación de tamaño móvil no equivalen a validación en Safari, Firefox o dispositivo físico.

## Ejecución
Desde una copia del repositorio y un entorno desechable, con secretos de prueba y catálogo demo:
- `cd backend && python -m pytest -ra`
- `cd frontend && npm ci && npm run test -- --run && npm run build`
- `python scripts/verify_phase14.py`
- Con Compose arrancado y seed demo de CI: `python scripts/qa_phase15.py`.
- Con Playwright instalado y su Chromium: `python scripts/e2e_phase15.py`.

CI publica los JSON sin credenciales como artefacto modastock-phase15-qa, cuando las ejecuciones los producen. No publica el dump ni registros de usuarios.

## Pendientes explícitos de aceptación
Revisar [protocolo de negocio](../fase-14/07-validacion-actas-guia.md): sesiones reales, calidad con volumen representativo, teclado/lectores de pantalla y navegadores acordados, política de backups/retención, logs/monitoreo y restauración de producción. No se inventan actas ni resultados. Las pruebas de auditoría y autorización se limitan a los límites funcionales definidos de la aplicación. Mantener #50 y #51 abiertos hasta cumplir su criterio de cierre.

## Primera ejecución de integración PostgreSQL en GitHub Actions
Arranque completo y benchmark HTTP aprobados en la primera ejecución del PR #56: p95 de 28,51 ms (inventario), 28,83 ms (notificaciones), 41,41 ms (reporte stock), 45,65 ms (movimientos) y 58,04 ms (dashboard), con 50 consultas y cuatro trabajadores. La instalación del navegador se detuvo por incompatibilidad de Playwright 1.58 con Ubuntu 26.04; se fijó el runner Ubuntu 24.04 para repetir todas las verificaciones. Este resultado no se considera una prueba E2E completada.

## Ejecución final aprobada
GitHub Actions del PR [#56](https://github.com/Shajs23224224/ModaStock/pull/56), commit 54ab501:
- [Backend CI](https://github.com/Shajs23224224/ModaStock/actions/runs/48344485812): pruebas SQLite y PostgreSQL aprobadas.
- [Frontend CI](https://github.com/Shajs23224224/ModaStock/actions/runs/48344485829): Vitest y build aprobados.
- [Documentation CI](https://github.com/Shajs23224224/ModaStock/actions/runs/48344485923): trazabilidad aprobada.
- [Container CI](https://github.com/Shajs23224224/ModaStock/actions/runs/48344486043): stack completo, 50 consultas (p95 máximo 64,44 ms), 10 escenarios E2E Chromium de escritorio/móvil, restauración en base separada, upgrade/downgrade y limpieza del entorno efímero aprobados.
- [Artefacto de métricas y escenarios](https://github.com/Shajs23224224/ModaStock/actions/runs/48344486043/artifacts/16305361687) (sujeto a retención de GitHub).

La evidencia no corresponde a pruebas con inventario real, otros navegadores físicos ni aprobación del negocio.
