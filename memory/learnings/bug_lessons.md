# Lecciones aprendidas de errores (catálogo para no repetirlos)

> **Propósito**: registrar cada error que costó más de un intento corregir, con su causa raíz y la regla que evita que vuelva a ocurrir.
> Las entradas BUG-001 a BUG-013 son **lecciones genéricas del stack del SDD** (Django + FastAPI + React) que sirven de ejemplo y punto de partida. Cada proyecto agrega las suyas a continuación.

**Formato de cada entrada**: síntoma (lo que se ve), causa raíz (por qué pasa), solución, regla preventiva (DEBE / DEBERÍA) y, si aplica, la buena práctica relacionada de la normativa 00.

---

## Índice
* [BUG-001: Conexiones a PostgreSQL agotadas en rutas FastAPI](#bug-001)
* [BUG-002: Consultas N+1 en serializadores o bucles](#bug-002)
* [BUG-003: Pantallas centradas y angostas por contenedores con ancho máximo](#bug-003)
* [BUG-004: `.save()` dentro de bucles masivos](#bug-004)
* [BUG-005: Rutas absolutas del sistema operativo en el código](#bug-005)
* [BUG-006: ORM de Django llamado desde `async def`](#bug-006)
* [BUG-007: Formularios CRUD en modal centrado en lugar del drawer](#bug-007)
* [BUG-008: Barra final en la ruta: la redirección 307 pierde la sesión detrás de un proxy](#bug-008)
* [BUG-009: Recarga automática de uvicorn colgada por WebSockets abiertos](#bug-009)
* [BUG-010: `text-overflow: ellipsis` no aparece en elementos `flex`](#bug-010)
* [BUG-011: Salud de un servicio remoto medida con el costo de conectar](#bug-011)
* [BUG-012: Avisos (sonner) de distinto tamaño al apilarse](#bug-012)
* [BUG-013: La URL conserva la última sección después de cerrar sesión](#bug-013)
* [BUG-014: Guardar sin conexión que igual espera la red (app móvil)](#bug-014)
* [BUG-015: Con señal débil la app «carga» aunque tenga los datos guardados](#bug-015)
* [BUG-016: Guardado doble por llamar a la API dentro de setState(prev => …)](#bug-016)
* [BUG-019: En FastAPI reciente, app.routes no lista las rutas de los routers incluidos](#bug-019)
* [BUG-020: Menú que muestra todo cuando la consulta de permisos falla](#bug-020)
* [BUG-021: WebSocket cerrado antes de que la conexión se establezca](#bug-021)

---

### <a id="bug-001"></a> BUG-001: Conexiones a PostgreSQL agotadas en rutas FastAPI
* **Síntoma**: tras horas de uso, las rutas `/fast/` fallan con `OperationalError: remaining connection slots are reserved` o con conexiones cerradas por el servidor.
* **Causa raíz**: Django recicla conexiones al recibir las señales `request_started` / `request_finished`. Las rutas de FastAPI montadas en el mismo proceso ASGI no disparan esas señales, y FastAPI ejecuta las funciones `def` en un pool de hilos; cada hilo conserva su propia conexión.
* **Solución**: dependencia (o middleware) de FastAPI que llame a `django.db.close_old_connections()` antes y después de cada petición, y `CONN_MAX_AGE` acotado.
* **Regla**: todo router de FastAPI que use el ORM de Django DEBE incluir esa dependencia.

---

### <a id="bug-002"></a> BUG-002: Consultas N+1 en serializadores o bucles
* **Síntoma**: una tabla de 500 filas ejecuta 501 consultas SQL y tarda segundos.
* **Causa raíz**: acceder a una relación (`registro.usuario.nombre`) dentro de un bucle o serializador sin haberla precargado: 1 consulta para la lista + 1 por fila.
* **Solución**: `select_related()` para ForeignKey/OneToOne, `prefetch_related()` para relaciones múltiples, o `.values('id', 'nombre', 'usuario__nombre')`.
* **Regla (BP-11)**: NO DEBEN ejecutarse consultas dentro de bucles; las relaciones se precargan. Verificar con `django-debug-toolbar` en desarrollo o con `assertNumQueries` en pruebas.

---

### <a id="bug-003"></a> BUG-003: Pantallas centradas y angostas por contenedores con ancho máximo
* **Síntoma**: la vista se dibuja como una columna estrecha en el centro, con grandes márgenes vacíos en monitores anchos.
* **Causa raíz**: contenedores con `max-width` pequeño y `margin: auto` (p. ej. `max-w-xl mx-auto`) en vistas de datos.
* **Solución**: contenedor principal de ancho completo (`width: 100%`), dejando el límite de ancho solo para modales y la tarjeta de inicio de sesión.
* **Regla**: convención de diseño (DEBERÍA). Ver [`components/layout/layout_rules.md`](../../components/layout/layout_rules.md).

---

### <a id="bug-004"></a> BUG-004: `.save()` dentro de bucles masivos
* **Síntoma**: importar 2.000 registros tarda decenas de segundos.
* **Causa raíz**: `obj.save()` en cada iteración: 2.000 viajes a la base de datos (y 2.000 transacciones si no hay una envolvente).
* **Solución**: acumular instancias y usar `bulk_create(objs, batch_size=500)` dentro de `transaction.atomic()`. Tener en cuenta que `bulk_create` no llama a `save()` ni emite señales `pre_save`/`post_save`.
* **Regla (BP-13)**: las colecciones DEBERÍAN escribirse en bloque.

---

### <a id="bug-005"></a> BUG-005: Rutas absolutas del sistema operativo en el código
* **Síntoma**: funciona en el equipo de quien lo escribió (`C:\Users\...`) y falla en Docker (`/app/...`) o en CI con `FileNotFoundError`.
* **Causa raíz**: rutas absolutas escritas a mano.
* **Solución**: resolver desde `BASE_DIR = Path(__file__).resolve().parent.parent` o desde variables de entorno.
* **Regla (BP-07)**: NO DEBEN escribirse rutas absolutas en el código.

---

### <a id="bug-006"></a> BUG-006: ORM de Django llamado desde `async def`
* **Síntoma**: `django.core.exceptions.SynchronousOnlyOperation: You cannot call this from an async context`.
* **Causa raíz**: el ORM de Django es síncrono; se invocó desde una ruta FastAPI declarada con `async def`.
* **Solución**: declarar la ruta con `def` (FastAPI la ejecuta en un hilo) o envolver la consulta con `asgiref.sync.sync_to_async`. Desde Django 4.1 existen métodos asíncronos del ORM para casos simples (`aget()`, `acreate()`, `acount()` e iteración de querysets con `async for`); las transacciones siguen sin soporte asíncrono.
* **Regla**: NO DEBE llamarse el ORM síncrono dentro de `async def` sin `sync_to_async`.

---

### <a id="bug-007"></a> BUG-007: Formularios CRUD en modal centrado en lugar del drawer
* **Síntoma**: en un módulo administrativo, "Agregar" o "Editar" abre un modal flotante en el centro que tapa la tabla; el usuario pierde de vista el registro y la lista de la que partió.
* **Causa raíz**: se creó un modal genérico sin consultar el componente de drawer del catálogo.
* **Solución**: usar el panel lateral derecho ([`components/drawer/drawer.md`](../../components/drawer/drawer.md), `.joli-drawer-container`), que mantiene la vista principal visible y tiene cabecera, cuerpo con scroll y pie de acciones fijos.
* **Regla**: convención de diseño (DEBERÍA, normativa 00 §6.4). Los modales quedan para confirmaciones, firmas, escáneres y sesión vencida.

---

### <a id="bug-008"></a> BUG-008: Barra final en la ruta: la redirección 307 pierde la sesión detrás de un proxy
* **Síntoma**: el usuario inicia sesión y el panel lo saca de inmediato. En el log aparece `GET /api/v1/auth/me/ - 307`, luego `OPTIONS` y `GET /api/v1/auth/me - 401` como «Invitado».
* **Causa raíz**: la ruta existe sin barra final; FastAPI responde 307 con una URL **absoluta** hacia el backend (`http://127.0.0.1:8001/...`). Detrás del proxy de Vite eso es otro origen: el navegador sigue la redirección como petición CORS y, por seguridad, **quita la cabecera `Authorization`**.
* **Solución**: en el middleware HTTP, normalizar las rutas `/api/...` que terminan en `/` (quitar la barra en `request.scope["path"]` y `raw_path`) antes de que el router las busque; así no hay redirección.
* **Regla**: las rutas de la API NO DEBEN depender de redirecciones por barra final. El cliente DEBE llamar las rutas exactas y el backend DEBERÍA normalizarlas en lugar de redirigir.

---

### <a id="bug-009"></a> BUG-009: Recarga automática de uvicorn colgada por WebSockets abiertos
* **Síntoma**: tras editar el backend, los endpoints nuevos responden 404 («Recurso no encontrado») y el log sigue con el formato viejo: el servidor sirve el código anterior.
* **Causa raíz**: con `reload=True`, uvicorn espera a que se cierren las conexiones abiertas antes de cambiar de proceso. Los WebSocket (chat, notificaciones) no se cierran solos, y la recarga queda esperando indefinidamente.
* **Solución**: `uvicorn.run(..., reload=True, timeout_graceful_shutdown=5)`: tras 5 s corta las conexiones; los clientes se reconectan solos. Aplica después de reiniciar el proceso una vez.
* **Regla**: todo backend con WebSockets DEBE fijar `timeout_graceful_shutdown`. Si un endpoint nuevo da 404, verificar primero que el proceso en ejecución cargó el código (`/openapi.json`).

---

### <a id="bug-010"></a> BUG-010: `text-overflow: ellipsis` no aparece en elementos `flex`
* **Síntoma**: un texto largo en una insignia o etiqueta (`.trigger-badge`) se corta en seco, sin «...».
* **Causa raíz**: con `display: flex` o `inline-flex`, el texto queda en una caja anónima de flex y `text-overflow` del contenedor no se aplica.
* **Solución**: `display: inline-block` (o `block`) con `overflow: hidden; white-space: nowrap; text-overflow: ellipsis; min-width: 0`, y el texto completo en `title`.
* **Regla**: todo contenedor que deba cortar texto con «...» DEBE ser `block` o `inline-block`, no `flex`.

---

### <a id="bug-011"></a> BUG-011: Salud de un servicio remoto medida con el costo de conectar
* **Síntoma**: el tablero de estado marca un servicio externo (p. ej. una base PostgreSQL remota) como «lento» (~1,5 s), aunque sus consultas responden en ~150 ms.
* **Causa raíz**: la revisión abría una conexión nueva en cada chequeo: red remota (~140 ms por ida y vuelta) + SSL + autenticación ≈ 7 idas y vueltas ≈ 1 s. Se medía conectar, no consultar.
* **Solución**: reutilizar una conexión de solo lectura (`autocommit=True`, `SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY`), medir `SELECT 1` sobre ella, reconectar si se cae y mostrar aparte el costo de la última conexión nueva. Ejecutar la revisión en un hilo (`asyncio.to_thread`) para no bloquear FastAPI.
* **Regla**: un indicador de salud DEBE medir la operación que importa (la consulta), con umbrales propios del servicio, y separar el costo de conexión.

---

### <a id="bug-012"></a> BUG-012: Avisos (sonner) de distinto tamaño al apilarse
* **Síntoma**: al aparecer dos avisos seguidos, el de atrás se ve más alto o más ancho que el de adelante.
* **Causa raíz**: con `toastOptions={{ unstyled: true }}`, sonner da al aviso de atrás la altura del de adelante pero **no oculta su contenido** (eso solo lo hace con sus estilos propios), y el ancho del contenedor (`--width`, 356 px por defecto) no coincide con el de la tarjeta.
* **Solución**: `style={{ '--width': '<ancho de la tarjeta>' }}` en el `Toaster`, tarjeta con `width: 100%`, y para los avisos apilados detrás: `overflow: hidden` en el contenedor, `height: 100%` en la tarjeta y `opacity: 0` en su contenido (ver [`components/toast/toast_notification.md`](../../components/toast/toast_notification.md)).
* **Regla**: con avisos sin estilo propio DEBEN declararse el ancho y el apilado; si no, los tamaños no coinciden.
* **Recaída (Pandora, 2026-11-08)**: aun con `--width` y la tarjeta en `width: 100%`, los avisos con poco texto salían más angostos. Sonner solo pone `width: var(--width)` al `li` de sus avisos con estilo propio (`[data-styled='true']`); el `li` sin estilo va en `position: absolute` sin ancho y se encoge al contenido, así que el `100%` de la tarjeta no sirve. Hay que fijar `width: var(--width)` en la clase del `li` (`toastOptions.className`, p. ej. `.joli-toaster-container`). En pantallas de 600 px o menos manda la regla de sonner.
* **Recaída 2 (Pandora, 2026-11-08)**: con varios avisos, el más viejo quedaba encima del nuevo y el de atrás se salía por debajo. Dos causas: (1) `z-index: 99999 !important` en la clase del `li` pisaba el `--z-index` que sonner da a cada aviso; (2) sonner envuelve el contenido personalizado en `[data-content] > [data-title]`, así que `li > .joli-toast` nunca coincidía. **Regla**: no poner `z-index` en la clase del aviso (el `ol` de sonner ya trae 999999999) y apuntar a la tarjeta con selector descendiente, dando `height: 100%` también a las dos capas de sonner.

---

### <a id="bug-013"></a> BUG-013: La URL conserva la última sección después de cerrar sesión
* **Síntoma**: tras salir, la barra del navegador sigue en la sección anterior (`/rutero/programacion`); el siguiente usuario entra a la ruta del anterior, y «Atrás» vuelve a secciones privadas sobre el login.
* **Causa raíz**: la app sincroniza módulo ↔ URL con `pushState`, pero al perder la sesión solo cambia la vista, no la dirección.
* **Solución**: sin sesión (salir, sesión vencida o sin permisos), `history.replaceState(null, '', '/')` y un `popstate` que repite la limpieza mientras no haya sesión.
* **Regla**: al terminar una sesión, la app DEBE devolver la URL al inicio, sin parámetros.

---

## Lecciones del proyecto
> Agregar aquí las entradas propias (BUG-014 en adelante), sin datos personales ni secretos.

### <a id="bug-014"></a> BUG-014: Guardar sin conexión que igual espera la red (app móvil)
* **Síntoma**: con señal débil (hay red pero responde muy lento), al guardar la pantalla se queda «guardando» 30-60 s o más, aunque la app «trabaja sin conexión». Sin red funciona bien.
* **Causa raíz**: el dato se guardaba en el celular, pero la pantalla hacía `await` de la subida de toda la cola, y las peticiones de escritura no tenían tiempo máximo: el sistema operativo tardaba en cortarlas. La red «conectada» hacía que sí se intentara.
* **Solución**: guardar local y liberar la pantalla (espera máxima corta, p. ej. 3 s, para confirmar con buena red; la subida sigue en segundo plano sin cancelarse). Tiempo máximo por petición (15 s datos; archivos: cancelar si no avanzan en 45 s). Reintentos espaciados con jitter y «modo red débil» que deja de insistir. Carriles separados para datos y archivos.
* **Regla preventiva**: una app local-first NO DEBE hacer `await` de la red en la acción del usuario; toda escritura en cola DEBE tener tiempo máximo y una llave de idempotencia (id de operación único que el servidor reconoce) para reintentar sin duplicar.

### <a id="bug-015"></a> BUG-015: Con señal débil la app «carga» aunque tenga los datos guardados
* **Síntoma**: con red lenta, abrir una pantalla muestra el esqueleto de carga varios segundos aunque el celular tenga la copia; las fotos tardan minutos en subir y las descargas de fondo frenan lo que guarda el usuario.
* **Causa raíz**: lectura *network-first* (se espera al servidor y solo si falla se usa la copia), respuestas JSON sin comprimir, descargas completas aunque nada cambió y fotos de cámara a tamaño completo.
* **Solución**: *stale-while-revalidate* (pintar la copia y actualizar en silencio); gzip en el servidor; ETag con `If-None-Match` → 304; aplazar descargas de fondo con red débil; reducir fotos a ~1600 px y JPEG ~70 % antes de subir.
* **Regla preventiva**: en apps móviles, toda pantalla con copia local DEBE pintarla primero; las respuestas grandes DEBEN ir comprimidas y, si cambian poco, con ETag; las imágenes DEBEN reducirse en el dispositivo antes de subirlas.

### <a id="bug-016"></a> BUG-016: Guardado doble por llamar a la API dentro de setState(prev => …)
* **Síntoma**: cada clic en una casilla envía dos guardados iguales al servidor (se ve en el log en desarrollo); a veces un sondeo periódico «devuelve» un cambio recién hecho.
* **Causa raíz**: la petición se lanzaba dentro de la función de actualización de `setState(prev => { …; guardar(next); return next })`. React puede ejecutar esa función más de una vez (en `StrictMode` siempre la ejecuta dos veces): debe ser pura. Además, un sondeo cada pocos segundos reemplazaba el estado local mientras el guardado seguía en curso.
* **Solución**: calcular el nuevo estado, ponerlo con `setState(next)` y llamar a la API fuera; en pantallas de configuración, editar en local y guardar con un botón (con aviso de «cambios sin guardar»), sin sondeo que pise lo editado.
* **Regla preventiva**: las funciones de actualización de `setState` NO DEBEN tener efectos (peticiones, eventos, toasts). Un sondeo NO DEBE sobrescribir un estado con cambios locales sin guardar.

### <a id="bug-017"></a> BUG-017: Botón de recargar como ícono suelto y que gira al revés
* **Síntoma**: el botón de recargar de una tabla se ve como un ícono flotando (no parece botón) y, al cargar, la flecha gira en sentido contrario al que apunta.
* **Causa raíz**: se usó `btn-icon-compact` sin su contenedor `compact-action-box` (que le da fondo, borde y sombra), y el ícono `RotateCcw` (flecha antihoraria) usaba la clase `spin`, que gira en sentido horario.
* **Solución**: poner los botones de ícono de la barra dentro de `<div className="compact-action-box" role="toolbar">`; con `RotateCcw` usar `spin-antihorario` (la misma animación en `reverse`); con `RefreshCw` (flecha horaria), `spin`.
* **Regla preventiva**: un botón solo-ícono de barra DEBE ir dentro de su grupo visual (ver [`icon_action_group.md`](../../components/button/icon_action_group.md)); la animación de giro DEBE seguir el sentido de la flecha del ícono.

### <a id="bug-018"></a> BUG-018: Variable CSS que se referencia a sí misma al centralizar colores
* **Síntoma**: tras pasar los colores a una paleta de variables, el color de «leído» del chat desaparece (el ícono toma el color heredado) sin ningún error en consola.
* **Causa raíz**: la paleta base creó `--chat-leido: #3b9ae1` en `:root`, y el componente ya tenía `.chat-layout { --chat-leido: … }`; el reemplazo automático dejó `--chat-leido: var(--chat-leido)`. Una variable que se usa a sí misma es un ciclo: el navegador la marca como inválida en silencio.
* **Solución**: nombrar la paleta por el color (`--azul-leido`) y dejar los nombres por uso (`--chat-leido`) solo como tokens semánticos en `variables.css`; mover los tokens del componente a `variables.css`.
* **Regla preventiva**: los nombres de la paleta base describen el color (`--slate-800`, `--azul-leido`), nunca el uso; antes de un reemplazo masivo, buscar `--x: var(--x)` y nombres repetidos entre la paleta y las variables de los componentes.

---

### <a id="bug-019"></a> BUG-019: En FastAPI reciente, app.routes no lista las rutas de los routers incluidos
* **Síntoma**: una prueba o un script que recorre `app.routes` para revisar todos los endpoints (deny-by-default, registro de endpoints) solo encuentra la ruta raíz y pasa sin revisar nada.
* **Causa raíz**: desde FastAPI 0.14x, `include_router` agrega un objeto `_IncludedRouter` en vez de copiar cada ruta; las rutas reales quedan en `ruta.original_router.routes`.
* **Solución**: recorrer de forma recursiva: si la ruta tiene `original_router`, bajar a sus `routes`; si no, usar la ruta (`APIRoute` o `APIWebSocketRoute`).
* **Regla preventiva**: una prueba que recorre rutas DEBE comprobar también que encontró las que esperaba (p. ej. que la lista de públicas sea exactamente la declarada), para que una lista vacía no la haga pasar en falso.

---

### <a id="bug-020"></a> BUG-020: Menú que muestra todo cuando la consulta de permisos falla
* **Síntoma**: los usuarios de un rol restringido ven todas las secciones del panel.
* **Causa raíz**: la barra lateral pedía los permisos del rol a un endpoint reservado al superadministrador. Para los demás respondía 403, el estado de permisos quedaba en `null` y el menú interpretaba `null` como «sin filtro». Además, el backend solo verificaba que fuera administrador, no la sección.
* **Solución**: endpoint propio `GET /api/v1/mis-permisos` (BP-19) para el menú, y validación de la sección en el backend con una dependencia por endpoint (`requiere_seccion(...)`).
* **Regla preventiva**: los permisos DEBEN fallar cerrados (si no se pudieron leer, no se muestra nada restringido) y el backend DEBE exigir el mismo permiso que el menú; ocultar una opción no protege el endpoint. Una prueba que recorra las rutas del panel debe exigir que cada una declare su permiso.

---

### <a id="bug-021"></a> BUG-021: WebSocket cerrado antes de que la conexión se establezca
* **Síntoma**: en la consola del navegador aparece `WebSocket connection to 'ws://...' failed: WebSocket is closed before the connection is established.` y el chat en tiempo real no recibe eventos.
* **Causa raíz**: el `cleanup` del `useEffect` llama `socket.close()` mientras el socket todavía está en estado `CONNECTING` (montaje doble de `StrictMode` en desarrollo, o salida de la vista antes de que el handshake terminara). El navegador aborta el handshake y lo reporta como error de conexión. Bugs asociados: si el socket viejo se cierra tarde, su `onclose` borra el `ping` del socket nuevo (queda sin ping y el servidor lo revale), y el `onclose` de un socket cerrado a propósito programa un reintento que duplica conexiones.
* **Solución**: al cerrar, marcar el socket como `cerrado` (para que su `onclose` no reintente) y, si está en `CONNECTING`, esperar a `onopen` para cerrarlo ahí. Cada socket guarda su propio intervalo de ping.
* **Regla preventiva**: todo WebSocket DEBE distinguir el cierre intencional de la caída (marca propia) y NO DEBE cerrarse en estado `CONNECTING`; los timers que dependen del socket (ping) DEBEN vivir con el socket, no en variables globales.

---

## Archivos monolíticos que se vuelven inmanejables (2026-11-08)
- Síntoma: en un proyecto real, una hoja `index.css` llegó a ~7.100 líneas, una vista React a ~2.200 y routers de FastAPI a más de 1.000. Cada ajuste de diseño rompía otra pantalla y los asistentes de IA tenían que leer miles de líneas para un cambio pequeño.
- Causa: se agregaba código al archivo existente en cada pedido, sin un límite que obligara a dividir.
- Regla: BP-23 (límites por tipo de archivo y dividir antes de agregar a un archivo que ya los superó).
- Cómo dividir sin romper (comprobado en un proyecto real con BP-23):
  - **CSS (Vite):** partir en hojas por área y dejar `index.css` como índice de `@import` en el orden original produce un bundle idéntico byte a byte. Se comprueba guardando el CSS de `dist/` antes y comparando con `cmp` después.
  - **Servicio TS con estado compartido:** cada variable `let` vive en un solo módulo; el `index.ts` de la carpeta reexporta solo lo que antes era público, así ningún import cambia. Verificar comparando la lista de exportaciones antes/después con el compilador.
  - **Router FastAPI en paquete:** un solo `router` compartido por los submódulos; el orden de import en `__init__.py` es el orden de registro de rutas (importa con rutas fijas vs. con parámetros). Los `patch("paquete.X")` de las pruebas deben apuntar al submódulo donde se usa `X`. Si un registro de endpoints usa el nombre del módulo, tomarlo del paquete.
  - **Modelos Django en paquete:** `models/__init__.py` importa todos los modelos; `makemigrations --check` debe decir «No changes detected».
  - **Esquemas Pydantic en paquete:** el `__init__` reexporta todos los modelos; el contrato OpenAPI generado debe quedar idéntico.

  - **Componentes React / React Native (2026-11-09, 17 archivos de un proyecto real):** el archivo original queda como componente de entrada con el mismo nombre exportado y las mismas props (ningún import cambia; si otros módulos importaban tipos o constantes de él, reexportarlos). Las piezas van en una subcarpeta junto a él: `estilos.ts` (el `StyleSheet.create` copiado tal cual), `use*.ts` (estado y efectos), `*Config.ts` / `utilidades.ts` (constantes y funciones puras) y subcomponentes. Las funciones que devolvían JSX (`celda()`, `filtro()`) pasan a ser componentes; el DOM queda igual. Verificar con `tsc`, lint y pruebas; los cambios visuales solo se confirman abriendo la pantalla.
  - **Constantes con iconos en un `.ts` de configuración:** si llevan JSX, el archivo tiene que ser `.tsx` y el lint marca `only-export-components`; usar `createElement(Icono, { size })` permite dejarlo en `.ts`.

## Vite responde 404 a un módulo que se convirtió en carpeta (2026-11-09)
- Síntoma: tras reemplazar `src/services/api.ts` por la carpeta `src/services/api/` (con `index.ts`), el navegador pedía `/src/services/api.ts?t=...` y recibía 404; el panel no cargaba.
- Causa: el servidor de desarrollo de Vite, iniciado antes del cambio, conservaba en su grafo de módulos la ruta del archivo viejo.
- Regla: al convertir un archivo en carpeta (o mover módulos importados por muchos), reiniciar `vite` antes de diagnosticar. No es un error del código si `tsc` pasa.

## `Animated.Value` en `useRef` rompe el lint de React (2026-11-09)
- Síntoma: `npx expo lint` falla con `react-hooks/refs` («Cannot access refs during render») en `style={{ opacity: progreso }}` cuando `progreso = useRef(new Animated.Value(0)).current`.
- Regla: crear el valor animado con `const [progreso] = useState(() => new Animated.Value(0))`: es estable entre renders y el lint lo acepta.

## Coordenadas opcionales en rutas y mapas (2026-11-09)
- Riesgo: al volver opcionales `lat`/`lon` de una parada, `haversine(null…)` da `NaN` y contamina toda la suma de km; un `Marker` con coordenadas nulas cierra la app en Android.
- Regla: un solo guardián de tipo (`tieneCoordenadas(p): p is T & Punto`) y filtrar con él antes de medir, ordenar, trazar, encuadrar o pintar marcadores. Las paradas sin coordenadas van al final en su orden, sin distancia, y los enlaces de Google Maps usan la dirección escrita (dirección, barrio, ciudad, país) en su lugar.
- Contrato: un campo que pasa de obligatorio a `Optional` rompe a los clientes viejos que lo dan por hecho; revisar qué hace la versión instalada antes de publicar.

## Defectos copiados en todas las pantallas de tabla (2026-11-09)
- Síntoma: al revisar la pantalla de referencia (Usuarios) aparecieron fallas de accesibilidad y persistencia (ordenar desde un `span`, botones sin `aria-pressed`, anchos de columna guardados en cada movimiento del mouse y sin `try/catch`). Las mismas fallas estaban en las otras 5 pantallas de tabla.
- Causa: la barra de herramientas y el encabezado de la tabla se copiaban de pantalla en pantalla en vez de ser componentes.
- Regla: cuando una pieza de interfaz aparece en 3 o más pantallas, se extrae a un componente compartido y se corrige ahí (en Pandora: `ui/tabla/`, ver `components/data_table/admin_table_screen.md` §11). Una pantalla nueva usa el componente, nunca copia el marcado.
- Al migrar, un control que no es 1 a 1 con el componente (p. ej. un filtro de fecha con flechas) se deja propio en vez de forzarlo.

## React Native: texto en negrilla cortado en Android (2026-11-09)
- Síntoma: en el login con huella de la APK, el enlace «Ingresar con contraseña» se veía como «Ingresar con» junto al ícono de llave: la última palabra desaparecía.
- Causa: un `Text` con `fontWeight: "700"` dentro de una fila (`flexDirection: "row"`) en un contenedor con `alignItems: "center"`. En algunos Android (letra del sistema agrandada, fuentes del fabricante) el texto se mide más angosto de lo que se dibuja y lo que sobra se recorta.
- Regla: en botones y enlaces de una línea con ícono, dar ancho al contenedor (`alignSelf: "stretch"`), `flexShrink: 1` y `textAlign: "center"` al `Text`, y `textBreakStrategy="simple"`. Así el texto baja de línea en vez de cortarse. Probar con la letra del sistema en el tamaño máximo.
- Ampliación (2026-11-18, pie del catálogo y botones de la visita): también corta el texto (1) `numberOfLines={1}` en etiquetas que compiten con un control a su lado, y (2) un `lineHeight` fijo (p. ej. 19) con `fontSize` escalado por la letra del sistema: el alto de línea debe salir del mismo tamaño (`Math.round(tamaño * 1.3)`). En insignias, `flexShrink: 0` y relleno lateral propio; el vecino es el que cede.


## oxlint: `react(set-state-in-effect)` con una función async llamada desde el efecto (2026-11-09)
- Síntoma: `useEffect(() => { void revisar() }, [revisar])`, con `revisar = useCallback(async () => { … setX(…) })`, da el aviso «Calling setState synchronously within an effect».
- Regla: en el efecto de carga inicial, llamar al servicio con `.then(...)` directamente dentro del efecto y una bandera `activo` para no actualizar tras desmontar; la función reutilizable (recargar tras guardar) queda aparte y se usa solo desde eventos.

## oxlint: `react(refs)` cuando un hook devuelve un ref dentro de un objeto (2026-11-09)
- Síntoma: `const carga = useHook()` con `carga.inputRef` y `onClick={carga.abrirSelector}` en el JSX da «Cannot access refs during render».
- Regla: el `useRef` del `<input type="file">` oculto vive en el componente que lo pinta (`onClick={() => ref.current?.click()}`); el hook solo maneja el estado y el `onChange`.

## Botones con estado de carga: cambiar el ícono por el loader (2026-11-09, preferencia del usuario)
- Mientras un botón revisa, sube o descarga, su ícono se reemplaza por `Loader2` con la clase `spin` (no se hace girar el ícono propio, salvo el de «Actualizar», que ya es circular); al terminar vuelve el ícono original.

- **Cargador encima de un modal (2026-11-09, Pandora, carga de reglas):** `PageLoader variant="overlay"` y el modal comparten `z-index: var(--z-modal)` y ambos van a `document.body`; para que el cargador quede encima y bloquee el modal, se monta con `createPortal` **después** del modal (mismo z-index: gana el que va después en el DOM). El modal además pasa `isLoading` para que Escape no lo cierre a mitad de la operación.

## ConfirmModal: el contenido toma el ancho de su texto (2026-11-09)
- Síntoma: al quitar un texto largo del mensaje, las tarjetas o grillas internas se encogen (`.joli-confirm-modal-content` no ocupa todo el ancho porque el contenedor centra con `align-items: center`).
- Regla: un mensaje con grilla o tarjetas fija `width: 100%` en `.joli-confirm-modal-content:has(.su-clase)` y quita el tope de 220 px de `.joli-confirm-modal-message` si lo necesita.

## Subidas largas con avance en el botón (2026-11-09)
- Una operación que tarda (p. ej. la carga masiva de reglas) responde en NDJSON (`{tipo:'avance',porcentaje}` … `{tipo:'fin',…}` / `{tipo:'error',detail}`) y el panel la lee con `sincronizarConAvance` (acepta `cuerpo`, p. ej. un `FormData`). El botón de confirmar muestra `loadingText="Subiendo… N %"` y `loadingProgress`; no se tapa el modal con el `PageLoader` overlay. Los errores de validación previos (413) se lanzan antes de abrir el flujo.

## Login: el tiempo de respuesta también delata si la cuenta existe (2026-11-10)
- Síntoma: aun con un mensaje único para «usuario inexistente» y «contraseña incorrecta», el usuario inexistente respondía al instante y el existente tardaba lo del hash (PBKDF2, cerca de 1 s): midiendo el tiempo se sabía qué cédulas tenían cuenta.
- Arreglo: si el usuario no existe, verificar la contraseña contra un hash ficticio del mismo costo (`make_password` una sola vez, con `functools.cache`) y devolver el mismo 401. El estado de la cuenta (inactiva) solo después de validar la contraseña.
- Regla: BP-24. Pruebas que comparen código y cuerpo de ambos casos.

## Hooks de Claude Code en Windows: probarlos con rutas de Windows (2026-11-10)
- Síntoma: al probar un hook de Node desde Git Bash con `$(pwd)`, la ruta llega como `/c/Users/...`; Node en Windows no la encuentra (`existsSync` da `false`) y el hook parece no funcionar.
- Causa: Claude Code le entrega al hook rutas `C:\...`; la de Git Bash es solo de la prueba.
- Regla: probar los hooks con el JSON real (`{"tool_input":{"file_path":"C:\..."}}`) desde PowerShell, o con `cygpath -w`. Un hook DEBE terminar en silencio ante cualquier error para no interrumpir el trabajo.

## Un campo que se despliega no debe forzar el salto de línea (2026-11-10)
- Síntoma: al abrir el buscador de la botonera (ancho fijo 230/340 px) en una cabecera con `flex-wrap: wrap`, los filtros, Exportar o el paginador saltaban a otra línea.
- Causa: el salto de línea de flexbox usa el ancho intrínseco de cada elemento; al crecer el campo, crece el de su contenedor.
- Arreglo: el campo desplegado lleva `contain: inline-size` + `flex: 1 1 0` y sin padding propio (no aporta ancho intrínseco), y su contenedor abierto crece con `flex-grow` hasta un `max-width` tope; así toma solo el espacio libre de su línea. Los ancestros (`.toolbar-left`) necesitan `flex: 1 1 auto; min-width: 0`. Detalle en `admin_table_screen.md` §2.1.

## Un porcentaje redondeado no puede decir «100 %» si falta algo (2026-11-10)
- Síntoma: el modal de carga de reglas mostraba «100 % se puede subir» con 2.219 de 2.220 filas válidas, y el tramo rojo de la barra (0,05 %) no se veía.
- Causa: `Math.round(ok / total * 100)` lleva 99,95 a 100; el ancho proporcional de una fila entre miles queda en menos de 1 px.
- Arreglo: truncar (no redondear) a dos decimales con formato `es-CO` («99,95 %»), «100 %» solo si son todas (`porcentajeSubible` en `cargaReglasTexto.ts`), y `min-width` al tramo de error para que siempre se vea.
- Regla: todo porcentaje de avance o completitud se trunca, nunca se redondea hacia arriba; una parte no vacía de una barra lleva ancho mínimo visible.

## react-native-maps en Android: pin con `View`/`Text` sale sin el texto (2026-11-11)
- Síntoma: en la APK los marcadores de la ruta se veían como círculos de color, pero sin el número de la visita; en el select de ruta sí aparecía.
- Causa: `tracksViewChanges={false}` fija la imagen del marcador en cuanto se monta; en Android la vista se rasteriza antes de que el `Text` esté medido y el número queda fuera.
- Regla: no desactivar `tracksViewChanges` de entrada en un marcador con hijos nativos. Se deja activo y se apaga tras un pequeño retraso (≈800 ms) con estado local (`PinVisita` en `mapaUbicacion/PiezasMapa.tsx`); la `key` debe cambiar al cambiar el estado/color para forzar el redibujo.

## El aviso de un cambio sale cuando el dato ya está en pantalla (2026-11-11)
- Síntoma: al cambiar un valor (p. ej. el asesor de un cliente), el aviso (sonner) salía al instante pero el campo seguía con el valor viejo; el usuario lo cambiaba otra vez y parecía que «el sistema lo devolvía». Un aviso que confirma un cambio debe ir con el loader del control que lo dispara, no antes.
- Causa raíz: el aviso se emitía apenas respondía el `PUT`, y el valor visible solo se actualizaba cuando llegaba la lista recargada (una segunda petición). Además, el aviso no decía nada mientras el control seguía ocupado.
- Solución: el control que dispara el cambio expone una **promesa** que resuelve cuando la lista ya trae el dato nuevo (`recargar()` → `Promise` que resuelve al aplicar la respuesta); el aviso se emite **después** de ese `await`, y el control muestra un loader (`Loader2` + `spin`, `aria-busy`) mientras guarda.
- Regla preventiva: un cambio DEBE tener tres estados visibles — *intentado* (loader en el control), *confirmado* (el valor ya en pantalla) y *avisado* (el aviso). El aviso nunca antes que la pantalla. Para que eso sea posible, la función que recarga la lista DEBE devolver una promesa.

## Una caché ETag compartida ignora las respuestas que llegan fuera de orden (2026-11-11)
- Síntoma: un cambio hecho en la pantalla «se perdía»: el valor volvía al anterior a los pocos segundos.
- Causa raíz: la caché ETag en memoria (módulo compartido por varias pantallas) la escribía **cualquier** respuesta 200, incluso de una petición **anterior** que se había lanzado antes y llegó tarde (con el dato viejo). El sondeo periódico (30 s) también podía aplicar una respuesta vieja.
- Solución: numerar las peticiones; **solo la petición más reciente iniciada escribe en la caché**, y una respuesta vieja devuelve la copia más reciente conocida. En el consumidor, una respuesta se descarta si su versión no es la vigente (`signal.aborted` o versión distinta).
- Regla preventiva: toda caché HTTP compartida (ETag/304) DEBE llevar un número de secuencia por petición; sin él, dos respuestas fuera de orden se pisan y el usuario ve el dato viejo.

## N+1: las FK que se leen dentro de un bucle van en `select_related` (2026-11-11)
- Síntoma: un endpoint que recorre todas las filas leía una relación por fila (1 consulta extra por fila).
- Causa raíz: `select_related("cliente")` no trae `cliente.atc`; leerlo dentro del bucle abre una consulta por fila.
- Regla preventiva: al recorrer filas leyendo una FK (o su FK), incluirla en `select_related` (`select_related("cliente__atc")`); si la relación se lee por un campo de la ruta (p. ej. la ruta de cada día de una regla), traer **todas** las filas de esa relación de una vez (una consulta con `fecha__in`) y no una por iteración.
- Nota: `codigo` de visitas/rutas es `UNIQUE NOT NULL`; no se puede crear en lote con el código vacío (dos filas con `''` chocan) — el código depende del pk, así que el alta en lote necesita un código provisional único.

## Encabezado sticky de tabla con filtro activo deja traslucir las filas al hacer scroll (2026-11-13)
- Síntoma: en todas las tablas con `EncabezadoColumna` + `ChecklistPopover`, al activar un filtro en una columna y desplazarse verticalmente por la tabla, el texto de las filas del `tbody` se superpone visualmente sobre el encabezado filtrado (`th.th-filtered`).
- Causa raíz: `.joli-data-table th.th-filtered` en `frontend-admin/src/styles/columnas-filtro-excel.css` usaba un fondo translúcido (`rgba(var(--brand-primary-rgb), 0.12)`), anulando el fondo opaco `var(--bg-elevated)` de `.joli-data-table th`; además `.resizable-th` declaraba `position: relative` junto a `position: sticky` de `th`.
- Solución: usar un color 100 % opaco mezclado sobre el fondo del encabezado (`color-mix(in srgb, var(--bg-elevated) 88%, var(--brand-primary))`), elevar el `z-index` de `.joli-data-table th` a `20` (`30` cuando tiene `.th-filter-popover-container` abierto) y quitar `position: relative` de `.resizable-th`.
- Regla preventiva: todo encabezado `sticky` de tabla (`th`, `thead`) DEBE tener un `background-color` 100 % opaco en todos sus estados (`normal`, `:hover`, `.th-filtered`), nunca `rgba(...)` sin base sólida.


## PostgreSQL: `select_for_update()` con `select_related` de una FK anulable (2026-11-15)
- Síntoma: en SQLite funciona, pero en PostgreSQL la misma consulta falla con `FOR UPDATE cannot be applied to the nullable side of an outer join` (`NotSupportedError`).
- Causa: `select_related` de una FK `null=True` arma un `LEFT OUTER JOIN`; sin `of`, Django pide bloquear todas las tablas de la consulta, también el lado anulable. SQLite ignora `FOR UPDATE`, así que el error no aparece en desarrollo.
- Regla: todo `select_for_update()` sobre un queryset con `select_related` (o joins) DEBE indicar qué bloquear: `select_for_update(of=("self",))`. Revisarlo al pasar de SQLite a PostgreSQL buscando `select_for_update(` sin `of=`.

## Reintento de un PUT con control de versión: 409 falso (2026-11-15)
- Síntoma: una edición enviada desde la cola de una app sin conexión se aplica, la respuesta se pierde y el reintento recibe 409 («cambió mientras lo veías»), aunque el cambio que «se adelantó» es el mismo reintento.
- Regla: los PUT que se reintentan desde una cola llevan un `id_operacion` opcional; el servidor guarda el último aplicado en el registro y, si llega repetido, responde 200 con el estado actual sin reaplicar (antes de comparar la versión).

## Una lectura externa en el hilo compartido congela toda la plataforma (2026-11-18)
- Síntoma: mientras se actualizaba el catálogo (70 s), pantallas sin relación (`mis-permisos`, Actualizaciones) tardaron lo mismo y terminaron en el mismo segundo que la actualización.
- Causa raíz: `sync_to_async` usa por defecto `thread_sensitive=True`, **un solo hilo** compartido por todo lo que toca la base. La lectura de SAP (DataHub) iba dentro de esa función, así que ninguna otra petición podía leer la base mientras SAP respondía.
- Solución: la lectura externa va en su propio hilo (`sync_to_async(leer, thread_sensitive=False)`) y solo el guardado usa el hilo de la base. Se mide por separado cuánto tarda cada parte en el log.
- Regla preventiva: toda llamada a un sistema externo (bodega de datos, sistema de nómina, festivos, mapas, correo) DEBE ir con `thread_sensitive=False` y fuera de la función que guarda en la base; nunca leer un sistema externo dentro de una transacción.

## Una vista que graba al abrirse frena a todos (2026-11-18)
- Síntoma: abrir una pantalla lanzaba un POST que recalculaba y grababa en una transacción de 4-6 s; con tres aperturas seguidas, las demás consultas pasaron de 0,1 s a 6 s (SQLite solo permite una escritura a la vez).
- Regla preventiva: al abrir una vista solo se **consulta** (GET); se graba únicamente si la consulta dice que hay cambios o si el usuario lo pide. Todo POST largo que recalcula en bloque lleva un candado que responde 409 si ya hay otro en curso.

## Una bitácora solo-inserción bloquea el borrado total del documento (2026-11-18)
- Síntoma: «Eliminar pedido» (SA) respondía 500 con `PermissionError: La bitácora de aprobaciones es solo-inserción`.
- Causa: el queryset de la bitácora bloquea `delete()` (bien para el día a día) y la eliminación total la llamaba.
- Regla: si una acción explícita y auditada debe borrar filas de una bitácora, se hace con un método con nombre propio
  en el queryset (`purgar()`/`vaciar()` con `_raw_delete`) usado solo en ese flujo, y se deja el log de quién y por qué.

## `tsc -p .` en el panel no revisa nada (2026-11-18)
- Síntoma: `npx tsc --noEmit -p .` en `frontend-admin/` terminaba sin errores, pero había un error de tipos real en
  `exportarVentas.ts`.
- Causa: el `tsconfig.json` raíz del panel solo tiene `references` (proyecto Vite); sin `-b` no compila ningún archivo.
- Regla: verificar el panel con `npx tsc --noEmit -p tsconfig.app.json` (o `tsc -b`). En la APK basta `npx tsc --noEmit`.

## Sacar una operación de la cola mientras la cola envía (2026-11-18)
- Riesgo: la cola lee la lista de pendientes al empezar y las marca `enviando` una a una con `UPDATE … WHERE id = ?`;
  si el usuario anula una (la borra de la cola) mientras se envían las anteriores, el UPDATE no cambia nada pero la
  operación se envía igual con los datos en memoria.
- Regla: tomar cada operación con `UPDATE … WHERE id = ? AND estado = 'pendiente'` y saltarla si `changes === 0`; quitar
  de la cola solo con `DELETE … AND estado = 'pendiente'` (lo que ya está `enviando` se anula en el servidor).

## Botones lentos en la APK por descargas de fondo que reescriben tablas locales (2026-11-19)
- Síntoma: en Clientes y Catálogo los toques (filtros, abrir una tarjeta) tardaban en responder, sobre todo al entrar.
- Causa: el catálogo de productos se descargaba completo cada minuto sin ETag y reescribía su tabla SQLite con un
  `await` por fila (miles de viajes JavaScript ↔ SQLite que ocupan el hilo de JS); al terminar avisaba siempre «cambió»
  y la lista se volvía a consultar y pintar entera. Además las listas pintaban cada tarjeta con una función nueva en
  cada render y el panel lateral armaba la ficha completa antes de empezar a deslizarse.
- Regla: toda descarga periódica a una tabla local va con ETag (304 = no tocar la tabla ni avisar a la pantalla); el
  reemplazo de tablas se hace por lotes (`insertarPorLotes`, ~200 filas por INSERT); las tarjetas de listas largas van
  en un componente `memo` con props simples y `renderItem`/`onPress` con `useCallback`; los paneles montan su contenido
  un cuadro después de arrancar la animación nativa; los buscadores consultan con rebote (`useValorConEspera`).

## Variable reasignada dentro de una función anidada rompe el filtro (UnboundLocalError)
- **Síntoma:** el catálogo de clientes de la APK seguía mostrando todos los clientes aunque el servidor ya filtraba por ATC.
- **Causa:** dentro de `obtener()` (función anidada que corre en `sync_to_async`) se usaba el `perfil` del endpoint para filtrar y, más abajo, se reasignaba `perfil = ...` para el ATC de cada fila. Python vuelve local la variable en toda la función: el filtro lanzaba `UnboundLocalError`, el endpoint respondía 500 y el celular conservaba la tabla vieja completa.
- **Regla:** en funciones anidadas no reasignar nombres del ámbito de afuera; usar otro nombre (`perfil_atc`). Tras cambiar un endpoint de sincronización, llamarlo una vez con un usuario real y comparar cifras: el celular oculta los errores porque sigue mostrando su copia local.

## La APK se marca «Fuera de línea» cada vez que corre una actualización desde SAP (2026-11-19)
- Síntoma: cada 30 min (refresco automático de clientes) todas las peticiones tardaban 20-66 s; la consulta de sesión
  de la APK (espera 8 s) fallaba y el encabezado pasaba a «Fuera de línea».
- Causa: el guardado largo iba en `sync_to_async(fn)` con `thread_sensitive=True` (el valor por defecto), el único hilo
  que comparten todos los endpoints de Django: cada petición hacía fila detrás del guardado. SQLite sin WAL lo agravaba.
- Regla: todo trabajo largo de base de datos dentro de un endpoint o tarea async va en hilo propio
  (`sincronizaciones.en_hilo_propio(fn)`, que cierra su conexión al terminar); SQLite va con WAL, `timeout` 30 y
  `transaction_mode` IMMEDIATE (`core/settings.py`). Verificar en `backend.log` los tiempos de `auth/me` durante la corrida.
- Segunda causa (misma fecha): `get_current_user` guardaba la actividad del usuario (escritura) en el hilo compartido.
  Con la actualización teniendo el candado de escritura de SQLite (~40 s), esa escritura esperaba hasta el `timeout` y
  con ella todas las peticiones (auth/me 15 s, mis-visitas «database is locked»). Regla: en el camino de cada petición
  no se escribe en el hilo compartido; lo informativo (actividad, contadores) va en segundo plano y en hilo propio
  (`sesion._registrar_actividad`). Escrituras reales de la APK durante una actualización aún pueden esperar.

## APK: un bloque fijo arriba de una lista con scroll tapa la pantalla y no deja deslizar (2026-11-19)
- Síntoma: en Recaudo, con varias facturas por recaudar, no se podía bajar; la pantalla quedaba quieta.
- Causa: `ListaDocumentosCliente` pintaba `arribaDeNuevo` (cupo y facturas pendientes) fijo, fuera del `ScrollView`;
  solo la lista de documentos se desplazaba. Con contenido largo, lo fijo ocupaba todo el alto.
- Regla: todo contenido de alto variable (listas que vienen de datos) va dentro de un `ScrollView`. Si debe quedar
  arriba de otra zona desplazable, va en su propio `ScrollView` con `flexGrow: 0, flexShrink: 1` para que se encoja y
  deslice sin quitarle a la de abajo su alto mínimo. Probar con un cliente de muchas facturas.

## Lentitud por consultas periódicas de la APK (2026-11-20)

- **Síntoma:** la APK revisa inventario, productos y clientes cada minuto; con varios asesores el servidor se ponía lento aunque cada endpoint, solo, respondía rápido.
- **Causa:** cada 304 reconstruía la respuesta completa (consulta + serialización + hash) en el hilo compartido del ORM, y las peticiones se encolaban detrás. Además, la actualización de sedes desde SAP reescribía todas las filas cada hora y sostenía el bloqueo de escritura de SQLite (hipótesis; se mide con el log `⏱️ Guardado`).
- **Regla:** las respuestas que la APK consulta en ciclo se guardan en memoria con vencimiento corto (`etag.respuesta_en_memoria`) y se descartan al terminar cada actualización desde SAP. Serializar y calcular la huella fuera del hilo compartido. En sincronizaciones, escribir solo lo que cambió.

## APK: FlashList v2 recicla celdas y necesita un padre con alto real (2026-11-20)
- **Síntoma esperado si no se cuida:** en una hoja inferior con solo `maxHeight` la lista queda en 0 de alto (FlashList
  usa `flex: 1`); en el chat, el reproductor de una nota de voz o la foto de otro mensaje aparecen en la fila reciclada.
- **Regla:** FlashList solo en contenedores con alto definido (pantallas, `flex: 1`); listas cortas dentro de hojas que
  se ajustan al contenido se quedan en FlatList. Filas con estado interno (audio, reproductor) llevan `key` propia para
  montarse por elemento; las imágenes dentro de FlashList llevan `recyclingKey` (expo-image). Sin `estimatedItemSize`
  ni `getItemLayout`, y el chat invertido con `maintainVisibleContentPosition={{ disabled: true }}`.
- **Prettier:** la APK no tiene archivo de configuración; el código va a 120 columnas. Nunca correr `prettier --write`
  sin `--print-width 120` (a 80 reformatea el archivo entero).

## Tiempo real con Redis/Celery: avisos que no llegan y memoria por proceso (2026-11-23)
- **Síntoma:** con el sondeo apagado mientras el WebSocket está abierto, los cambios del panel no llegaban a la APK y la
  APK recibía 304 con datos viejos justo después del aviso.
- **Causa:** el mapa de avisos por prefijo de ruta usaba `/api/v1/rutero`, `/catalogo`... pero el panel escribe en
  `/api/v1/admin/...`. La memoria de respuestas (`etag`) y el candado de actualizaciones vivían en cada proceso: una
  actualización en Celery no los tocaba en la API.
- **Regla:** sacar los prefijos de `backend/openapi.json`, no de memoria; excluir los POST que solo consultan (trazado).
  Todo estado que deban compartir la API y Celery (candado, cancelación, descarte de memoria) va por Redis. Los avisos
  llevan `origen` y la APK ignora los de otra APK. Nunca apagar del todo el sondeo: espaciarlo (respaldo de 5 min)
  y que vuelva solo si el WebSocket se cae.

## Panel en celular: el pie del sidebar (cerrar sesión) queda oculto bajo la barra del navegador (2026-11-23)
- **Síntoma:** en el navegador del celular el pie del menú lateral (tema, usuario, cerrar sesión) no quedaba fijo abajo:
  se cortaba o había que desplazar la página para verlo.
- **Causa:** `100vh` en móvil mide la pantalla con la barra de direcciones escondida, así que el contenedor
  (`.admin-app-layout`, `.admin-body-layout`, con `overflow: hidden`) quedaba más alto que lo visible.
- **Regla:** todo alto ligado a la pantalla va con `100vh` de respaldo seguido de `100dvh` (alto visible real), p. ej.
  `height: calc(100vh - 50px); height: calc(100dvh - 50px);`. Aplica a layout, drawers y modales.

## FastAPI + ORM de Django: conexiones muertas tras reiniciar PostgreSQL (2026-11-23)
- **Síntoma:** después de reiniciar el contenedor de la base, todo endpoint (login incluido) responde 500 con
  `OperationalError: the connection is closed` hasta reiniciar la API.
- **Causa:** Django solo renueva conexiones con las señales `request_started/finished`, que FastAPI nunca dispara; cada
  hilo del threadpool conserva su conexión para siempre. `CONN_HEALTH_CHECKS` solo no basta (revisa una vez por
  conexión).
- **Regla:** usar el backend `core.bd_postgres` (descarta antes de cada cursor la conexión que psycopg marca cerrada,
  la que tiene el aviso de cierre del servidor pendiente en el socket —`pgconn.consume_input()`, sin consulta— o la
  que lleva >30 s quieta y falla un `SELECT 1`). Probarlo reiniciando `db` y pidiendo un endpoint: debe dar 200 de una.

## APK en Docker: cada compilación volvía a bajar el NDK y el SDK (2026-11-23)
- **Síntoma:** el `apk-builder` tardaba cerca de una hora en cada versión.
- **Causa:** contenedor `--rm` sin cachés: Gradle bajaba NDK, plataforma y build-tools (>1 GB), npm y las dependencias
  de Gradle en cada corrida; además compilaba 4 arquitecturas y corría el lint del release.
- **Regla:** volúmenes para `/opt/android-sdk`, `/root/.gradle`, `/root/.npm` y `node_modules` (ahí quedan también las
  `.cxx` de las librerías nativas); solo `arm64-v8a` (desde el 2026-11-27 también `armeabi-v7a` para celulares de 32 bits); `--build-cache --parallel`; lint del release apagado por plugin.

## APK: el mapa cerraba la app (Google Maps sin clave) y MapLibre cierra Expo Go (2026-11-23)
- **Síntoma:** la APK propia se cerraba al abrir el mapa; en Expo Go funcionaba.
- **Causa:** en Android, `react-native-maps` usa Google Maps, que exige `com.google.android.geo.API_KEY` (Expo Go trae
  la clave de Expo, que solo vale para Expo Go). Al cambiar a MapLibre: sus módulos usan
  `TurboModuleRegistry.getEnforcing`, así que solo importarlo en Expo Go (que no lo trae) cierra la app.
- **Regla:** mapa con `@maplibre/maplibre-react-native` + estilo sin clave (OpenFreeMap) y plugin en app.json; el
  componente que lo importa se carga con `require` solo si `!isRunningInExpoGo()` y en Expo Go se muestra un aviso.

## APK: cierres al salir del mapa y al navegar tras recrear la pantalla (2026-11-23)
- **Síntoma 1:** SIGSEGV en `libmaplibre.so` justo después de `surfaceDestroyed` al salir de la pantalla del mapa
  (MapLibre RN v11, que usa GLSurfaceView por defecto). **Regla:** `<Map androidView="texture">` en Android.
- **Síntoma 2:** «The imperative router is unavailable before the first render has finished» desde
  `continueAfterLogin`. Android recreó MainActivity por `CONFIG_DENSITY`/`CONFIG_SCREEN_LAYOUT` (zoom o letra del
  celular, que la plantilla de Expo no declara) y la navegación con huella cayó entre la superficie vieja y la nueva.
  **Regla:** plugin `frontend/plugins/cambiosPantalla.js` agrega `density|fontScale|…` a `configChanges`, y
  `router.replace` imperativo va por un ayudante que reintenta si el router aún no está listo.
- **Cómo diagnosticar:** `adb logcat -d -b crash` (cierres JS y nativos) y en el buffer principal buscar
  `Checking to restart <actividad>: changed={...}` para ver qué cambio recreó la pantalla.

## APK: notificación del servicio de ubicación con fondo de color (2026-11-23)
- **Síntoma:** la notificación fija de «Registrando tu ubicación» salía con todo el fondo morado.
- **Causa:** en `expo-location`, pasar `foregroundService.notificationColor` activa `setColorized(true)` en Android.
- **Regla:** no pasar `notificationColor`. Como las opciones quedan guardadas mientras la tarea siga registrada,
  versionar las opciones (clave en SecureStore) y reiniciar la tarea una vez cuando cambien.

## Django y Expo: tropiezos al montar las actualizaciones por aire (2026-11-23)
- **`--version` propio en un comando de `manage.py`:** choca con el `--version` de Django y el comando se cae al
  arrancar (`argparse.ArgumentError: conflicting option string`). `suppressed_base_arguments` no lo evita.
  **Regla:** sobrescribir `create_parser` con `kwargs.setdefault("conflict_handler", "resolve")`.
- **`npx expo export` en Windows** escribe en `dist/metadata.json` las rutas con `\`. **Regla:** pasarlas a `/`
  antes de armar URL.
- **Heredocs de shell con `\r\n` o tildes** dañan el texto que se escribe en archivos fuente. **Regla:** editar con
  la herramienta de edición, no con heredocs, cuando el texto lleva escapes o caracteres no ASCII.

## Django + psycopg 3: revisión de salud propia que rompe las conexiones nuevas (2026-11-23)
- **Síntoma:** `transaction.atomic()` (y la primera consulta de cada hilo) respondía 500 con `can't change
  'autocommit' now: connection in transaction status INTRANS`.
- **Causa:** Django llama `close_if_health_check_failed()` dentro de `connect()`, al pasar la conexión nueva a
  autocommit. En ese momento la conexión todavía no está en autocommit, y un `SELECT 1` de revisión abre una
  transacción que impide el cambio.
- **Regla:** en un backend que sobrescribe esa revisión, tratar como sana la conexión recién abierta y correr consultas
  de revisión solo si `connection.autocommit` está activo.

## MapLibre React Native (Android): cierre nativo al destruir el mapa mientras carga (2026-11-24)
- **Síntoma:** la APK se cerraba sin error de JavaScript al elegir un rutero en el mapa y pasar enseguida a otra vista
  (SIGSEGV en `libmaplibre.so`, visto solo con `adb logcat`).
- **Causa:** desmontar `<Map>` mientras aún descarga teselas o anima la cámara deja al hilo nativo con referencias nulas.
- **Regla:** no desmontar el mapa al cambiar de vista. Montarlo la primera vez y luego ocultarlo con `display: none`,
  pausando el GPS y la ubicación del usuario mientras está oculto. Los cierres nativos no los ve JavaScript: se
  detectan con una marca «en uso» que se borra al pasar a segundo plano y se reportan al abrir de nuevo.

## Docker: volumen de medios con dueño root tras pasar la imagen a usuario sin privilegios (2026-11-24)
- **Síntoma:** desde la APK construida, subir la foto de perfil devolvía 500 (`PermissionError: [Errno 13] Permission
  denied: '/app/media/profile/...'`). Las imágenes del chat y del catálogo tenían el mismo riesgo.
- **Causa:** las carpetas del volumen `media` (`profile`, `mensajes`, `catalogo`, `plantilla`) se crearon cuando el
  contenedor corría como root. Un volumen con nombre conserva los dueños viejos: el `chown` del Dockerfile no lo
  toca, y la API ahora corre como `pandora` (uid 10001), sin la capacidad de cambiar dueños.
- **Regla:** después de pasar una imagen a un usuario sin privilegios, revisar los volumenes que ya existen con
  `find /app/media /app/privado \! -user pandora`. Si hay archivos de otro dueño, corregirlos con un contenedor
  temporal: `docker run --rm -u root -v <volumen>:/m --entrypoint chown <imagen> -R 10001:10001 /m`. Las cargas
  con `tar` dentro del volumen se hacen con `exec` como el usuario de la app, nunca como root.

## psycopg[binary]: `sslrootcert=system` falla con `certificate verify failed` en Debian (2026-11-24)
- **Síntoma:** en el VPS, la conexión a pg1 (`sslmode=verify-full`, `sslrootcert=system`) fallaba con
  `SSL error: certificate verify failed`, aunque el certificado de pg1 (Let's Encrypt) era válido: `openssl s_client
  -starttls postgres` daba `Verify return code: 0 (ok)`.
- **Causa:** la libpq que trae la rueda `psycopg[binary]` usa su propio OpenSSL, que con «system» no busca los
  certificados raíz en la ruta de Debian (`/etc/ssl/certs`).
- **Regla:** en imágenes `python:*-slim` con `psycopg[binary]`, apuntar `sslrootcert` a
  `/etc/ssl/certs/ca-certificates.crt` en lugar de «system». Para diagnosticar, separar la red (si el error es de
  SSL, la conexión ya llegó) del certificado (`openssl s_client`) y de la ruta de los certificados raíz.

## Capa oscura pegada al cerrar una hoja (React Native Modal, Android)
- **Síntoma:** a veces, al cerrar una hoja que sube desde abajo, la pantalla quedaba oscura y sin responder.
- **Causa:** el Modal solo se desmontaba si `Animated.timing(...).start(({ finished }) => …)` llegaba con
  `finished: true`; si la animación se interrumpía o la app pasaba a segundo plano, quedaba montado con el fondo
  oscuro. Además, cerrar una hoja y abrir otra en el mismo instante (menú → confirmación) superponía dos Modal
  nativos.
- **Regla:** desmontar al terminar la animación sin depender de `finished` (revisando la visibilidad vigente en un
  ref) y con un temporizador de respaldo; animar la opacidad del fondo junto con la hoja; y que una hoja nueva
  espere a que termine de cerrarse la anterior (`frontend/src/components/modals/hojasAbiertas.ts`).

## Inclinar la cámara sin moverla (MapLibre React Native v11)
- **Síntoma:** `camaraRef.current.easeTo({ pitch })` no compila: en v11 `easeTo`, `flyTo` y `jumpTo` exigen `center`.
- **Regla:** para cambiar solo la inclinación, el giro o el zoom sin mover el centro, usar
  `camaraRef.current.setStop({ pitch, duration })`; y pasar `pitch` también en `fitBounds`, que si no endereza la
  vista al encuadrar.

## Mapa sin nombres de calles sin señal (MapLibre, offline)
- **Síntoma:** sin conexión o con señal lenta, el mapa mostraba las calles pero no sus nombres ni los números de las casas.
- **Causa:** la caché automática de MapLibre solo guarda lo que ya se miró; los nombres necesitan además las letras (glyphs `.pbf`), que se piden aparte, y los números de las casas vienen en las teselas del zoom 14. Sin eso no se dibuja el texto.
- **Solución:** descargar con red un paquete sin conexión (`OfflineManager.createPack`) de la zona de trabajo (zoom 8–14, que trae teselas, letras e íconos). `mapStyle` debe ser la **dirección** del estilo, no el JSON; si el mapa usa un estilo armado en JSON, sirve igual siempre que apunte a las mismas direcciones de teselas, letras e íconos (la caché va por dirección). Respetar los límites del proveedor de teselas (OpenFreeMap: menos de 3.000 teselas por zona).
- **Relacionado:** sin red, la ruta desde la ubicación del usuario no tiene tramo guardado; en vez de una línea recta se busca un camino por la red que forman los tramos ya guardados (Dijkstra sobre sus geometrías).

## Logger hijo sin su archivo tras arrancar Django (logging dictConfig)
- **Síntoma:** `apk.log` quedaba vacío aunque el endpoint respondía 200; los reportes aparecían en `backend.log`.
- **Causa:** el router le ponía su handler a `pandora.apk` al importarse, y `django.setup()` corre después. `dictConfig`
  configura el logger `pandora` y a sus hijos ya creados les borra los handlers y les pone `propagate=True`
  (aunque `disable_existing_loggers` sea `False`).
- **Regla:** todo logger con archivo propio va en `LOGGING` de `core/settings.py` (handler + logger con
  `propagate: False`), nunca con `addHandler` al importar un módulo.

## Android cierra la app al dar permisos y no queda registro
- **Síntoma:** al dar permisos la app «se cierra» y vuelve al login; el registro de cierres no reporta nada.
- **Causa:** la ventana del permiso y los Ajustes dejan la app en segundo plano (se borra la marca «en uso»), y
  Android mata el proceso al quitar o bajar un permiso, o por memoria. El desbloqueo vive en memoria: al reabrir pide login.
- **Regla:** pedir permisos con `pedirPermiso` (`frontend/src/services/colaPermisos.ts`): van en fila y dejan una
  marca que, si la app se cierra en medio, se reporta como cierre al abrirla de nuevo.

## El punto de ubicación salta y la ruta sale de otra zona (mapa de la APK)
- **Síntoma:** el punto azul brincaba cientos de metros y el recorrido empezaba lejos del usuario.
- **Causa:** `getLastKnownPositionAsync` sin límites devolvía posiciones de horas atrás o de antenas, y el punto
  nativo del mapa (`NativeUserLocation`) dibuja cada lectura cruda, sin filtrar.
- **Regla:** última ubicación solo con `maxAge` y `requiredAccuracy`; el punto del usuario se dibuja con un
  marcador propio alimentado por lecturas filtradas (descartar precisión > 50 m y saltos imposibles, suavizar
  según la precisión). Ver `frontend/src/utils/gpsFiltro.ts`.

## Un `require` perezoso dentro de try/catch igual cierra la app (Expo / Metro)
- **Síntoma:** cierre inesperado «Tried to register two views with the same name MLRNCamera» al guardar el mapa
  sin conexión, aunque el `require("…")` del módulo nativo estaba en un try/catch.
- **Causa:** el `require` de Metro (`guardedLoadModule`) reporta como error fatal la falla al evaluar un módulo,
  antes de que el catch la vea; y una segunda carga de un paquete nativo que registra vistas (MapLibre) choca con
  la primera.
- **Regla:** un paquete nativo con vistas se carga una sola vez, con `import`, en el componente que lo usa; los
  servicios que necesiten algo de él (p. ej. `OfflineManager`) lo reciben registrado desde ese componente
  (`frontend/src/services/mapLibreCargado.ts`), nunca con un `require` en plena ejecución.

## Un `zIndex` en una vista hija se cuela por encima de un panel lateral (React Native, nueva arquitectura)
- **Síntoma:** en Mis documentos, los selectores de mes y año se veían encima del panel lateral del documento.
- **Causa:** el contenedor de los selectores tenía `zIndex: 50` y su padre solo tenía estilos de diseño (`padding`,
  `gap`). Fabric aplana ese padre, así que el contenedor queda como hermano del panel (`zIndex: 20`) y se pinta
  encima.
- **Regla:** no pongas `zIndex` en contenidos de una pantalla para que se vean los menús desplegables; muestra las
  listas en un `Modal` o en una capa propia. El `zIndex` alto solo va en las capas de panel.

## Reintentos en cola que saturan el Service Layer de SAP (Celery + Service Layer)
- **Síntoma:** con varios pedidos y recaudos por subir, el Service Layer quedó bloqueado para los demás usuarios
  mientras Celery seguía reintentando.
- **Causa:** cada intento abría dos sesiones (revisar el número y enviar), varios workers entraban a la vez sin
  límite, y un inicio de sesión que se vencía por tiempo podía dejar abierta en SAP una sesión que nadie cerraba. Con
  el Service Layer lento, más reintentos hacían más sesiones y lo volvían más lento.
- **Regla:** un solo Login por intento, con Logout siempre y corto; un turno único (candado en Redis con
  vencimiento) para que solo una sesión de la app esté en el Service Layer; y un freno que pausa el envío tras
  varios intentos seguidos sin respuesta, en vez de seguir reintentando (`backend/api/ventas/sap_guardia.py`).
- **Mejor aún:** reutilizar una sola sesión (cookies B1SESSION/ROUTEID en Redis con vencimiento menor al de SAP;
  ante 401 se entra de nuevo una vez) y cerrarla tras unos minutos sin uso; con un Login por envío, cada Login que
  vence por tiempo deja una sesión huérfana (`backend/api/sap_sesion_compartida.py`). Esperar el turno poco y
  devolver la tarea a la cola, sin gastar los reintentos de fallo ni retener el proceso de Celery. La pausa
  automática se quita sola con una sola consulta de prueba y espera creciente; la manual nunca.
- **Ojo al diagnosticar:** contar intentos solo cuando el Login sale bien esconde los Login fallidos; contar las
  entradas al Service Layer aparte (correctas y fallidas) y dejarlas en el log persistente.
- **Sin candado de la base mientras se espera a la API externa:** `select_for_update` alrededor de llamadas HTTP de
  hasta 30 s retiene la fila y la conexión. Reclamar el documento con un UPDATE condicional (`sap_enviando_en` libre o
  vencido), llamar fuera de transacción, guardar con un UPDATE corto y soltar en un `finally`
  (`backend/api/ventas/sap_reclamo.py`). Las tareas de la API externa van en su propia cola de Celery con un solo
  proceso, para que su lentitud no frene las demás tareas.

## MapLibre 11: el toque de un Marker llega también al onPress del Map
- **Síntoma:** al tocar un `Marker` (o una capa de un `GeoJSONSource` con `onPress`) no pasa nada visible si el
  `Map` tiene un `onPress` que limpia la selección: los dos manejadores corren en el mismo toque y React deja el
  último estado (vacío).
- **Causa:** en `@maplibre/maplibre-react-native` 11 los eventos de toque de Marker y de las fuentes son
  «burbujeantes» y suben al `onPress` del `Map`.
- **Arreglo:** llamar `e.stopPropagation()` en el `onPress` del Marker o de la fuente
  (`frontend/src/components/map/mapaUbicacion/CapasRuta.tsx`).

## expo-updates no envía la llave de sesión
- **Síntoma:** si el manifiesto OTA (o su descarga) exige sesión, las APK dejan de recibir actualizaciones por aire.
- **Causa:** la URL de `updates.url` queda fija en la APK al compilar y el cliente nativo la pide sin `Authorization`.
- **Regla:** el manifiesto OTA es público; los paquetes no deben llevar secretos (la protección es la firma del
  código, no la sesión).

## Filtros `__date` sobre DateTimeField no usan el índice
- **Síntoma:** filtros por día lentos en tablas grandes (historial, documentos).
- **Causa:** `campo__date__gte` aplica una función de fecha sobre la columna y la base no puede usar su índice.
- **Arreglo:** rango de fecha y hora con la medianoche en la zona del proyecto: `campo__gte=inicio` y
  `campo__lt=inicio_del_dia_siguiente` (`backend/api/routers/rutero/panel.py`, `_inicio_del_dia`).

## Cachés de permisos: invalidar al guardar y tope corto
- **Regla:** lo que se revisa en cada petición (secciones del rol, contrato aceptado) puede ir en la caché compartida
  con 60 s de vida, siempre que el guardado desde la app la borre en `transaction.on_commit` (o cambie una
  generación) y que un error de Redis caiga a la consulta de la base. Solo se guarda el estado «sin restricción»
  cuando el cambio contrario debe verse al instante (`backend/api/permisos.py`, `users/models/usuarios.py`).

## Copia local editada con ETag guardado queda congelada (2026-11-26)
- **Síntoma:** una cotización editada sin señal seguía con su vigencia local aunque el servidor descartara la edición.
- **Causa:** la APK reescribía la copia de «Mis documentos» y conservaba el ETag; el servidor, sin cambios, respondía
  304 y la app daba por buena la copia modificada.
- **Regla:** quien modifica en el celular una copia con ETag DEBE borrar su ETag; una respuesta 200 sin ETag también
  lo borra (`frontend/src/services/sincronizacion/ventas.ts`).

## Íconos de Expo: importar por familia (2026-11-26)
- **Causa:** `import { Ionicons } from "@expo/vector-icons"` arrastra el índice con todas las familias de íconos.
- **Regla:** importar solo la familia usada: `import Ionicons from "@expo/vector-icons/Ionicons"` (y en tipos,
  `import type Ionicons from ...`). El proyecto no tiene configuración de Prettier: no formatear archivos con el
  ancho por defecto (80); el código usa líneas de hasta 120.

## Sesión de la APK: nunca sacar al usuario al volver la señal (2026-11-26)
- Síntoma: el ATC entraba sin conexión (sin token) y al volver la señal la app lo mandaba al login en plena venta.
- Causa: `validateSession` trataba «entró sin conexión y ya hay red» como sesión vencida a propósito.
- Regla: un 401 o la falta de token con red primero renuevan en silencio (credencial de la huella o clave en
  memoria). Solo un rechazo real de la credencial (401/403 al renovar) lleva al login; sin red, error 5xx o portal
  Wi-Fi, la sesión queda «por confirmar» y se sigue trabajando con lo local. Un 5xx nunca desactiva la huella.

## Detener un docker compose run en segundo plano (2026-11-27)
- Síntoma: se detuvo la tarea de la compilación de la APK y el contenedor siguió compilando 10 minutos más.
- Causa: detener la tarea mata el cliente `docker compose run`, no el contenedor que lanzó.
- Regla: después de detenerla, revisar `docker ps` y hacer `docker stop <contenedor>` (nunca borrar volúmenes).
- Pantalla de arranque de Android 12+ (expo-splash-screen): lienzo de 288 dp con la imagen a `imageWidth` dp en el
  centro y solo un círculo de 192 dp visible. Si la app sigue con una animación en JS, calcular su tamaño con ese
  `imageWidth` para que el primer cuadro coincida con la imagen nativa.

## Texto con máscara e imágenes en animaciones de la APK (2026-11-27)
- Texto dentro de una máscara de alto fijo (`overflow: "hidden"`): ponerle `allowFontScaling={false}`. Con la letra
  grande del sistema (común en Redmi) el `lineHeight` crece y la máscara recorta las letras.
- `Image` de Android aplica un fundido de 300 ms a todo lo que no sea recurso compilado en la APK (en desarrollo y
  con OTA las imágenes son http/file://). En animaciones que deben empatar con la pantalla nativa: `fadeDuration={0}`
  y retener la pantalla nativa (`SplashScreen.preventAutoHideAsync`) hasta el `onLoad`, con tiempo máximo de respaldo.

## Rechazo de SAP tomado como «sin respuesta» (2026-11-27)
- Una consulta a Service Layer que responde 4xx (p. ej. 400/201 «Property 'U_joli_pandoraID' is invalid») no es
  falta de respuesta: reintentarla no la arregla. Debe quedar como error visible con el mensaje de SAP y no sumar
  para la pausa automática. Solo 0, 408, 429 y 5xx se reintentan.
- Un campo de usuario (UDF) puede aparecer en `UserFieldsMD` y aun así Service Layer rechazarlo en las consultas:
  Service Layer no lo carga hasta reiniciar el servicio completo. Probar con un `GET` filtrando por el campo.
- Registrar el mensaje de error de SAP (corto), no solo el código: el código 201 solo no dice qué rechazó.

## Constante redefinida más abajo en el mismo módulo (Python)
- **Síntoma:** una regla de edición dejaba editar pedidos ya aprobados o en error de SAP.
- **Causa:** el módulo definía `ESTADOS_PENDIENTES` dos veces con contenidos distintos; la segunda, al final del
  archivo, pisaba a la primera en tiempo de importación y las funciones de arriba usaban la lista larga.
- **Regla:** cada constante de módulo se define una sola vez y con nombre que diga para qué es (`ESTADOS_EN_APROBACION`,
  `ESTADOS_EN_CURSO`). Al revisar, `grep -n "^NOMBRE ="` debe dar una sola línea.

## Dos KeyboardAvoidingView activos: botones que suben y se mueven solos (APK, 2026-11-28)
- **Síntoma:** en el pedido, al volver del paso 5 al 4 (o al abrir el teclado) los botones del pie fijo subían de
  más y se reacomodaban tarde.
- **Causa:** la pantalla de inicio ya tenía una `ZonaTeclado` (KeyboardAvoidingView de react-native-keyboard-controller)
  y el panel de venta, una capa absoluta dentro de una vista que esa zona acorta, tenía otra marcada `capa`. Las dos
  sumaban espacio y cada una lo recalculaba con su propia medida (`automaticOffset`, asíncrona) al cambiar el paso.
  Venía de cuando el panel pasó de Modal a capa en la pantalla y se dejó la marca `capa`.
- **Regla:** una sola zona de teclado activa por ventana. Las capas absolutas dentro de la pantalla no se marcan
  `capa`: las acorta la zona de afuera. Solo un `Modal` (ventana aparte) lleva su propia zona activa.

## Animación de entrada cortada por un cambio de diseño del contenedor (Reanimated, Android)
- Síntoma: al pasar de un paso a otro, el contenido y los botones del pie quedan corridos y a media opacidad (se ven inhabilitados) y los toques no les caen; se destraba al ir a otro paso.
- Causa: el paso nuevo entra con `entering` (FadeInRight) mientras el panel de afuera muestra u oculta su encabezado en el mismo cambio (Catálogo → paso siguiente); la animación se corta y la vista queda en sus valores intermedios.
- Regla: no animar la entrada de un paso cuando en el mismo cambio se mueve el diseño de afuera (`TransicionPaso pasosQuietos`), y dejar los botones del pie fuera de la vista animada. Un solo camino para cambiar de paso (puntos, flechas y botones), y si espera el teclado, solo vale el último destino tocado.

## Cola con «otra vuelta»: quien encola debe esperar la vuelta siguiente, no la que ya corre
- Síntoma: con buena red la APK decía «conexión lenta» al guardar (deshacer inicio) y el punto del encabezado quedaba «Fuera de línea» con todo subido.
- Causa: `correrCarril` devolvía la vuelta en curso cuando el carril estaba ocupado; la operación nueva salía en la vuelta siguiente y el plazo de confirmación (3 s) leía «pendiente». Además, volver «en línea» desde la cola no pasaba por el camino que confirma la sesión, y un «internet no alcanzable» momentáneo de Android marcaba sin conexión.
- Regla: al pedir una vuelta con el carril ocupado, devolver `enCurso.then(() => enCurso)` (la siguiente). Toda respuesta 2xx con el token restaura el estado «en línea» del encabezado. Marcar sin red solo si el sistema lo confirma dos veces. Al anular una entidad, quitar de la cola sus operaciones pendientes que ya no aplican.

## Copia sin conexión con una petición por cliente (N+1 entre la APK y el servidor, 2026-11-29)
- Síntoma: la copia del día hacía una petición HTTP por sede para precios, cartera (dos por sede) y fecha de entrega, más una escritura SQLite por respuesta, y el servidor repetía las mismas consultas en cada una.
- Regla: las descargas masivas van por un endpoint de lote (`POST .../precios-lote`, `cartera-lote`, `fecha-entrega-lote`, máx. 100 sedes) que carga todo con un número fijo de consultas (`__in`, `Window` para «últimos N por cliente») y devuelve sedes ajenas en `omitidos`. La APK arma con esa respuesta las mismas copias por cliente y con las mismas claves (los lectores no cambian) y guarda cada tanda en una transacción (`guardarCaches`); para leer muchas claves, `leerCaches` (IN). Si el endpoint de lote responde 404 (la OTA llegó antes que el servidor), se vuelve a pedir sede por sede.

## MapLibre GL JS en Vite: el worker no se empaqueta solo (2026-11-29)
- Síntoma posible: el mapa del panel queda en blanco en el compilado (en desarrollo funciona) porque MapLibre ≥ 5 busca `maplibre-gl-worker.mjs` junto a su propio módulo (`new URL('./…', import.meta.url)`) y Vite no copia ese archivo.
- Regla: importar el worker con `?url` y fijarlo antes de crear el mapa (`setWorkerUrl((await import('maplibre-gl/dist/maplibre-gl-worker.mjs?url')).default)`). Cargar `maplibre-gl` y su CSS con `import()` para dejar el ~1 MB fuera del paquete inicial. En la CSP: `worker-src 'self' blob:` y el dominio de las teselas en `connect-src` (estilos, teselas, sprites y fuentes van por `fetch`) e `img-src`. Ver `frontend-admin/src/components/ui/mapa/MapaPandora.tsx`.

## Pruebas que no ven la caché ni el minuto del reloj (2026-11-29)
- Síntoma: 104 fallas «DID NOT RAISE HTTPException» en la prueba de secciones del panel y 429 que no llegaban en las pruebas de límites (solo en la corrida completa).
- Causa: `secciones_del_rol` guarda las secciones del rol en caché 60 s y la prueba cambiaba los permisos sin olvidarla; los contadores de límites van por minuto de reloj y una prueba lenta que cruza el cambio de minuto vuelve a cero.
- Regla: toda caché nueva sobre datos que las pruebas modifican necesita su invalidación también en la prueba (`olvidar_secciones_del_rol` tras tocar `permisos_rutas`). Las pruebas de límites fijan el reloj del limitador (fixture `ventana_fija`). En pruebas, `PASSWORD_HASHERS` con MD5 (PBKDF2 hacía la corrida de ~27 min).

## Pesos enteros de la APK contra saldos con centavos (2026-11-30)
- Síntoma: «A la factura 840248 le quedan $2.397.325 por pagar; no le puedes aplicar $2.397.325» y «El total de la cotización es $120.488 y el recaudo es de $120.488: deben ser iguales». El mensaje muestra cifras iguales porque `f"{v:,.0f}"` redondea.
- Causa 1 (facturas): la APK cobra en pesos enteros (`Math.round`) y el saldo de SAP trae centavos (2.397.324,62); el servidor comparaba exacto.
- Causa 2 (cotización de la visita): el total sale de `calcularTotales` del celular, que no redondeaba como `precios.py` (precio final, subtotal e impuesto de cada línea a centavos). Con muchas unidades la diferencia llegaba a 5 pesos; en una simulación de 5.000 cotizaciones, 2.245 se rechazaban. El arreglo del 25-nov (redondear los dos lados) no lo cubría.
- Regla: todo cálculo de dinero que el servidor recalcula debe tener en el celular los mismos redondeos y en el mismo orden (`aCentavos` en `totalesVenta.ts`); al cambiar `precios.py`, cambiar también `totalesVenta.ts`.
- Regla en el servidor: tolerar menos de un peso de diferencia (`abs(a - b) < 1`). Si el valor va a SAP aplicado a una factura, aplicar el saldo exacto (no pasarlo: SAP y `facturas_del_abono` lo rechazan) y dejar el valor del recaudo igual a la suma aplicada. Ver `validar_saldos` en `backend/api/ventas/cartera_consulta.py`.

## Rechazo en segundo plano archivado tras un aviso pasajero: el documento «desaparece» (H-APP-009, 2026-11-30)
- Síntoma: recaudos guardados sin señal no aparecían en Mis documentos, ni en «Sin enviar», ni en Configuración; la visita volvía a «en curso» tras finalizarla.
- Causa: el servidor rechazó el recaudo (400 de saldo con centavos). La cola lo dejó en `conflicto` y, al terminar la vuelta, `marcarConflictosVistos` lo pasó a `conflicto_visto` justo después de un toast. Las listas solo leían `pendiente`/`enviando`. En cascada, la visita se cerró sin causa porque «había venta sin enviar», y el servidor rechazó ese cierre.
- Regla: un documento nuevo (recaudo, pedido, cotización, gestión) rechazado sin pantalla esperando queda en un estado propio (`rechazada_sin_revisar`) visible con su motivo hasta que la persona lo revise; un toast nunca cuenta como «visto». Todo estado nuevo de la cola debe aparecer en el conteo de Configuración y en las listas de la pantalla, y una condición derivada de la cola (por ejemplo, «tiene venta sin enviar») debe dejar de cumplirse cuando el servidor rechaza.

## Pydantic guarda `true` como 1 en un campo numérico (H-WEB-012, 2026-11-30)
- Síntoma: `PUT .../parametros-politica/pedido_minimo` con `{"valor_decimal": true}` respondió 200 y dejó el pedido mínimo en $1.
- Causa: en Python `bool` es subclase de `int`, y Pydantic v2 en modo flexible convierte `True` en `1.0` para un campo `float`. Las validaciones de rango (`ge=0`) lo dejan pasar.
- Regla: los campos numéricos que deciden reglas de negocio llevan `Field(..., strict=True)` (rechaza booleanos y textos; sigue aceptando enteros y decimales). Los textos que se muestran en el panel rechazan `<` y `>` en el servidor, no solo en la pantalla.

## Mensajes 422 en inglés o con «Value error,» (H-WEB-001 a 006, 014 y 015, 2026-11-30)
- Síntoma: un campo más largo que su columna respondía 500 (`value too long for type character varying`); con `Field(max_length=…)` responde 422, pero en inglés («String should have at most 30 characters»), y un `ValueError` propio llega al panel como «Value error, …».
- Regla: validar en el esquema antes de la base, con `field_validator(..., mode="before")` que lance `pydantic_core.PydanticCustomError(tipo, mensaje)`: el `msg` llega tal cual y el panel lo muestra (`extractBackendDetail`). Dejar también `max_length` en el `Field` para el OpenAPI. Los topes salen de las columnas del modelo y el panel usa los mismos (ver `backend/api/schemas/validacion_usuario.py` y `usuariosConfig.ts`). El mensaje de `PydanticCustomError` es una plantilla: no debe llevar llaves.

## Texto blanco sobre el lavanda del modo noche (H-DIS-003, 2026-11-30)
- Síntoma: botones con fondo de acento y texto blanco quedaban en 3,1:1 en modo noche; grises `slate500` sobre tarjeta oscura en 3,9:1 y `slate400` sobre blanco en 2,6:1.
- Causa: el acento del modo noche es lavanda claro (#9B87D9) para leerse como texto sobre fondo oscuro; ningún tono único sirve a la vez como texto sobre negro y como fondo de texto blanco.
- Regla: el texto sobre un relleno de acento nunca se fija en blanco. En la APK se usa `textoSobre(fondo)` (blanco o `noche970` según WCAG) o el token `onAccent`; en el panel, `--text-on-primary` sobre `--brand-primary`. Los grises de dato vacío o campo bloqueado salen de `textMuted`/`textoApagado(isDark)` (APK) y `--text-tertiary` (panel), ambos ≥ 4,5:1. Calcular el contraste de cada par token/fondo en los dos modos antes de crear un token nuevo.

## Indicador de impuesto ignorado en SAP B1 por Service Layer (PAN-0000004, 2026-12-01)
- Síntoma: Pandora mandó la línea de bonificación con `"VatGroup": "IVABON"` y SAP la guardó con IVAG19, el impuesto del artículo. Se atribuyó a una regla de SAP y no lo era.
- Causa: en la compañía JOLI, SAP toma el indicador de impuesto de la línea del campo `TaxCode`. Sin `TaxCode`, pone el del artículo aunque `VatGroup` traiga otro.
- Regla: para forzar un impuesto en una línea (IVABON, IVAMU) se manda `TaxCode`, no `VatGroup`. Antes de atribuirle a SAP un valor «cambiado», se compara con un documento del mismo tipo que ya entra bien (EasyNet), solo con lectura. Después de crear el documento, se lee de vuelta el campo que importa y se deja un aviso si no quedó como se mandó (`verificar_obsequio` en `backend/api/sap_ordenes.py`).

## Renovar la sesión en silencio anula el cierre por inactividad del servidor (2026-12-02)
- Síntoma: la APK nunca cerraba la sesión tras 60 minutos sin uso.
- Causa: desde la 1.32.1 la app renueva en silencio (llave del celular, huella o clave en memoria) el 401 con que el servidor cierra la sesión inactiva. El comentario decía que el celular bloqueaba por su cuenta, pero no había ningún contador local.
- Regla: si el cliente renueva la sesión sin preguntar, el cierre por inactividad lo tiene que llevar el cliente: guarda la hora del último toque, revísala antes de cada consulta y al volver a primer plano (antes de contar el regreso como uso) y bloquea aunque no haya señal.
