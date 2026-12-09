# Historias de usuario y criterios de aceptación

HU-01 a HU-03 conservan la intención del PDF (§8.3); HU-04 a HU-12 amplían el catálogo. Los requisitos relacionados, prioridad y pruebas concretas están en [backlog-trazabilidad](03-backlog-trazabilidad.csv). Son condiciones esperadas, no actas de aceptación.

## HU-01 — Consultar variantes
Como encargado de inventario, quiero buscar por referencia, talla y color para conocer disponibilidad real.
- Dado un catálogo con varias variantes, cuando busco una referencia y filtro talla/color, entonces veo SKU, talla, color y saldo de cada coincidencia.
- Dado que nada coincide, cuando consulto, entonces veo un estado vacío y no se modifica ningún saldo.

## HU-02 — Registrar entrada
Como encargado, quiero registrar entradas para actualizar existencias y conservar su evidencia.
- Dada una variante activa y cantidad positiva, cuando confirmo una entrada justificada, entonces aumenta el saldo exactamente esa cantidad y se registra usuario, fecha, tipo y motivo.
- Dado un reintento de la misma petición, cuando confirmo con su misma clave, entonces se devuelve el movimiento original sin duplicar unidades.
- Dada una cantidad inválida, entonces la entrada se rechaza sin alterar saldo.

## HU-03 — Controlar salida
Como operador autorizado, quiero registrar salidas para mantener el saldo actualizado.
- Dado un saldo de 5, cuando registro salida de 2 con motivo, entonces el saldo queda en 3 y el movimiento figura en historial.
- Dado saldo 3, cuando solicito salida 4, entonces se rechaza sin cambios; dos salidas simultáneas no pueden crear saldo negativo.

## HU-04 — Autenticación
Como usuario, quiero iniciar y cerrar sesión para acceder con mi identidad.
- Dada cuenta activa y credenciales válidas, cuando ingreso, entonces obtengo acceso y veo mi perfil.
- Dadas credenciales erróneas o token inválido, entonces el acceso se rechaza.
- Cuando cierro sesión, entonces se elimina la sesión local y regresa la pantalla de acceso; no implica revocación instantánea del JWT.

## HU-05 — Roles y administración
Como ADMIN, quiero gestionar cuentas y sus permisos.
- Dado un administrador, cuando crea un usuario y asigna rol válido, entonces los datos se guardan sin contraseña en texto plano.
- Dado STAFF, cuando solicita crear usuarios o ajustar existencias, entonces recibe 403.
- Cuando desactivo una cuenta, entonces no debe acceder a operaciones protegidas.

## HU-06 — Catálogo y variantes
Como MANAGER, quiero administrar referencias, categorías, marcas, tallas y colores.
- Dado maestros activos, cuando creo producto y combinación única, entonces queda variante con saldo inicial cero y SKU único.
- Cuando intento duplicar referencia, SKU o combinación, entonces se rechaza.
- Dado producto sin saldo, cuando lo desactivo, entonces su historial permanece y no admite nuevos movimientos; con saldo, regularizar antes.

## HU-07 — Ajustes y conciliación
Como encargado autorizado, quiero corregir diferencias de conteo sin perder trazabilidad.
- Dado saldo 10 y conteo 7, cuando confirmo ajuste con motivo y saldo esperado, entonces se registra disminución 3 y saldo 7.
- Cuando el saldo cambia antes de confirmar, entonces se informa conflicto y debe revisarse el conteo.
- Al conciliar, se comparan saldo e historial sin modificar datos.

## HU-08 — Historial
Como responsable, quiero inspeccionar entradas, salidas y ajustes por periodo.
- Dado historial, cuando filtro por SKU, responsable, tipo y fechas, entonces solo aparecen coincidencias con fecha, motivo y saldos anterior/posterior.
- Dado un producto inactivo, cuando consulto movimientos anteriores, entonces permanecen visibles.

## HU-09 — Alertas
Como encargado, quiero detectar faltantes y reconocer alertas.
- Dado mínimo 5 y saldo 4, cuando consulto alertas, entonces aparece stock bajo; saldo cero aparece agotado incluso si mínimo es cero.
- Cuando reconozco una alerta, entonces queda leída solo para mi usuario; un cambio de saldo o mínimo genera otra versión.
- Si el saldo se recupera por encima del mínimo, entonces se elimina la alerta activa.

## HU-10 — Proveedores
Como MANAGER, quiero gestionar proveedores y vincularlos a compras.
- Cuando creo o edito proveedor, entonces puedo buscarlo y asociar un proveedor activo en una entrada.
- Dado proveedor inactivo, entonces no se admite en nuevas entradas pero se conserva el historial.
- Dado STAFF, entonces solo consulta ID y nombre en el selector, sin datos de contacto.

## HU-11 — Dashboard y reportes
Como gerente, quiero visualizar indicadores y descargar informes filtrados.
- Dado conjunto conocido de existencias y movimientos, cuando abro dashboard o reportes paginados, entonces los totales abarcan todos los resultados filtrados.
- Cuando exporto como MANAGER/ADMIN, entonces PDF y CSV contienen el resultado filtrado completo dentro de los límites documentados; STAFF no puede exportar.
- Si el volumen supera el límite, entonces debe solicitarse acotar filtros en lugar de truncar el archivo.

## HU-12 — Auditoría
Como ADMIN, quiero consultar acciones administrativas para conocer quién realizó cambios.
- Dado un cambio administrativo confirmado, entonces el evento registra entidad, actor, acción y fecha sin contraseñas, tokens ni contactos.
- Dado STAFF o MANAGER, cuando intenta acceder a la auditoría, entonces recibe 403; no hay operaciones de edición/borrado de auditoría en la API.

## Calidad transversal
Los RNF requieren evidencia técnica y, según corresponda, mediciones, prueba observada o revisión con responsables. La matriz no confunde la existencia de un módulo con la totalidad de criterios de calidad cumplidos.
