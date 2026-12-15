# Normativa de buenas prácticas de ingeniería (BP-01 a BP-33)

Esta es la **fuente única** de las buenas prácticas del SDD. Los demás documentos citan el código (por ejemplo, "BP-12") en lugar de copiar la regla.

> **Origen:** reúne los criterios que se revisaron en las auditorías de los proyectos internos (buenas prácticas, pruebas de penetración OWASP, endpoints, dependencias y contenedores Docker). Cada regla se justifica con la práctica de industria correspondiente, no con el proyecto donde se detectó.

## Cómo leer las reglas

| Palabra | Significado |
| :--- | :--- |
| **DEBE / NO DEBE** | Obligatorio. Incumplirlo es un hallazgo de auditoría. Se reserva para seguridad e integridad de datos. |
| **DEBERÍA / NO DEBERÍA** | Recomendado. Se puede desviar si la razón queda registrada en un ADR (`memory/adrs/`) o si el usuario lo pide expresamente. |
| **PUEDE** | Opcional. |

Cada regla trae su **por qué**. Si el por qué no aplica a su caso, documente la excepción en lugar de forzar la regla.

---

## 1. Resumen

| Código | Tema | Nivel |
| :--- | :--- | :--- |
| BP-01 | Secretos y `DEBUG` por ambiente | DEBE |
| BP-02 | Hosts permitidos explícitos | DEBE |
| BP-03 | CORS restringido | DEBE |
| BP-04 | Limitación de tasa | DEBE |
| BP-05 | Denegar por defecto | DEBE |
| BP-06 | Cabeceras HTTP y cookies seguras | DEBE |
| BP-07 | Sin rutas absolutas ni URLs fijas | DEBE |
| BP-08 | Carpeta `backend/media/` para archivos subidos | DEBERÍA |
| BP-09 | Registro centralizado de endpoints | DEBERÍA |
| BP-10 | Los prototipos (mock) no llevan pruebas automatizadas | — |
| BP-11 | Sin cruces cuadráticos ni consultas dentro de ciclos | DEBE / DEBERÍA |
| BP-12 | Transacciones atómicas | DEBE |
| BP-13 | Escrituras en lote | DEBERÍA |
| BP-14 | Código completo, sin truncar | DEBE |
| BP-15 | Dependencias aisladas en `.venv` | DEBE |
| BP-16 | Documentación del estado actual del sistema | DEBERÍA |
| BP-17 | Ubicación de las pruebas | DEBERÍA |
| BP-18 | Transporte y almacenamiento de tokens | DEBE |
| BP-19 | Roles y permisos en datos, no en código | DEBE / DEBERÍA |
| BP-20 | Vencimiento de sesión controlado | DEBE |
| BP-21 | Cambios de nivel 2 con propuesta y evidencia | DEBERÍA |
| BP-22 | Memoria de decisiones y errores conocidos | DEBERÍA |
| BP-23 | Archivos de tamaño manejable: desacoplar en componentes y funciones | DEBERÍA |
| BP-24 | Respuestas que no revelan cuentas ni recursos ajenos (anti-enumeración) | DEBE |
| BP-25 | Sin inyección: los datos externos nunca se ejecutan | DEBE |
| BP-26 | Dependencias e imágenes en su última versión estable, exacta y compatible | DEBE |
| BP-27 | Pruebas a pedido del responsable: se construye sin pruebas nuevas | DEBE |
| BP-28 | Autorización por objeto y sin asignación masiva | DEBE |
| BP-29 | Llamadas a sistemas externos seguras y acotadas | DEBE |
| BP-30 | Registro de eventos y datos personales protegidos | DEBE |
| BP-31 | La integridad la garantiza la base de datos; escrituras repetibles | DEBE |
| BP-32 | Ningún error se traga; tipos estrictos | DEBE |
| BP-33 | Diseño del código: reglas en un solo lugar, sin duplicados ni restos | DEBERÍA |

---

## 2. Seguridad y configuración (BP-01 a BP-09)

Implementación de referencia: [`stack/settings_security_template.py`](../stack/settings_security_template.py).

**BP-01. Secretos y `DEBUG`.** `DEBUG` NO DEBE estar activo en producción. Los secretos (`SECRET_KEY`, credenciales de BD, claves de API) NO DEBEN estar en el código ni en archivos versionados: se leen de variables de entorno. Con `DEBUG=False`, si falta `SECRET_KEY` la aplicación DEBE negarse a arrancar.
- **Variables del frontend.** Todo lo que empieza por `VITE_` (o el prefijo público del empaquetador) queda escrito en el JavaScript que descarga el navegador: NO DEBE llevar secretos, claves de API privadas ni credenciales. Lo que requiere secreto se resuelve en el backend.
*Por qué:* `DEBUG=True` muestra trazas con variables y configuración; un secreto en git queda en el historial aunque se borre después, y uno en el paquete del frontend lo lee cualquier visitante.

**BP-02. Hosts permitidos.** `ALLOWED_HOSTS` NO DEBE contener `'*'` en producción; se lee de la variable de entorno como lista explícita.
*Por qué:* evita ataques de cabecera `Host` (envenenamiento de enlaces de restablecimiento y de caché).

**BP-03. CORS.** `CORS_ALLOW_ALL_ORIGINS` NO DEBE ser `True`. Los orígenes se listan en `CORS_ALLOWED_ORIGINS`. Ese ajuste no acepta comodines: para subdominios se usa `CORS_ALLOWED_ORIGIN_REGEXES`. Con credenciales (`CORS_ALLOW_CREDENTIALS=True`) el origen nunca puede ser `*`, y esto aplica también a FastAPI.
*Por qué:* con CORS abierto y cookies, cualquier sitio puede hacer peticiones autenticadas en nombre del usuario.

**BP-04. Limitación de tasa.** El login, el restablecimiento de contraseña y las APIs DEBEN tener límites de peticiones respaldados en Redis, compartidos entre procesos, y responder `429` con `Retry-After`. Valores iniciales sugeridos y configurables: login 5/min, recuperación 3/min, anónimos 30/min, autenticados 120/min.
- **Cada API, no solo una.** Si el proyecto expone más de una capa (Django y FastAPI en la arquitectura híbrida), cada una DEBE tener su límite, con los mismos contadores en Redis. Una capa sin límite deja abierta la descarga masiva con un token robado.
- **IP real del cliente.** Detrás de un proxy, la IP DEBE tomarse de `X-Forwarded-For` **solo** cuando la petición viene del proxy de confianza (`--forwarded-allow-ips` en Uvicorn con la IP o red del proxy, `NUM_PROXIES` en DRF). Sin eso, todos los usuarios comparten el contador del proxy y el límite bloquea a todos; confiando en cualquier origen, la IP se falsifica y el límite no sirve.
- **En FastAPI, dentro de la autenticación.** El límite de las peticiones autenticadas DEBERÍA aplicarse dentro de la dependencia que identifica al usuario (`usuario_actual`), con el contador por usuario y no por IP. Esa misma dependencia carga los permisos (BP-19) en el mismo paso, para no sumar consultas ni saltos de hilo por petición.
- **Si Redis falla, se cierra.** Si el contador no se puede leer, la API DEBE responder `503`, no dejar pasar la petición sin límite.
*Por qué:* frena la fuerza bruta y el abuso. Si el contador vive en la memoria de un proceso, cada réplica tiene el suyo y el límite real se multiplica.

**BP-05. Denegar por defecto.** Todo endpoint DEBE requerir autenticación salvo que se declare público de forma explícita (login, refresh, restablecimiento, `/health/*`). En DRF: `IsAuthenticated` como permiso por defecto. En FastAPI: routers con `dependencies=[Depends(usuario_actual)]`.
- **Documentación de la API.** En producción, Swagger, ReDoc y el esquema OpenAPI (`docs_url`, `redoc_url`, `openapi_url` de FastAPI; vistas de esquema de DRF) DEBEN estar apagados o detrás de autenticación de administrador.
- **Panel de administración.** El admin de Django DEBERÍA ir en una ruta configurable por variable de entorno (no `admin/` fija) y solo para personal autorizado (BP-19, doble factor).
*Por qué:* un endpoint nuevo que se olvida de proteger queda cerrado, no abierto; y el mapa completo de la API no se le entrega a quien la quiera atacar.

**BP-06. Cabeceras y cookies.** DEBE enviarse `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy` y HSTS en producción. Las cookies de sesión y de refresh DEBEN ser `HttpOnly`, `Secure` (en HTTPS) y `SameSite=Lax` o `Strict`. La cookie `csrftoken` NO es `HttpOnly`, porque la SPA debe leerla para enviar `X-CSRFToken`. `SECURE_BROWSER_XSS_FILTER` no se usa: Django lo retiró y los navegadores ignoran esa cabecera.
- **Política de contenido (CSP).** DEBE enviarse `Content-Security-Policy` sin `unsafe-inline` ni `unsafe-eval` para scripts, junto con `Permissions-Policy` (cámara, micrófono y ubicación apagados salvo que la app los use).
- **También en el servidor de archivos estáticos.** Las cabeceras de Django no cubren el `index.html` ni los `.js` que entrega Nginx: el servidor del frontend (o el proxy) DEBE enviar CSP, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, HSTS y `server_tokens off`.
*Por qué:* evita el clickjacking y la interpretación errónea de tipos de archivo, y que JavaScript lea las credenciales. La CSP es la barrera que queda si un script logra inyectarse: le impide cargar código ajeno y leer el token en memoria.

**BP-07. Rutas y URLs.** El código NO DEBE contener rutas absolutas de disco (`C:\...`, `/home/...`) ni URLs fijas de servidores. Backend: `BASE_DIR / "media"`. Frontend: base desde `VITE_API_URL` y rutas desde `ENDPOINTS`.
*Por qué:* el mismo código debe correr en cualquier equipo, contenedor y ambiente.

**BP-08. Archivos subidos.** Los archivos subidos DEBERÍAN guardarse bajo `MEDIA_ROOT = BASE_DIR / "media"` (`backend/media/` con `.gitkeep`) y montarse como volumen en Docker. Los archivos sensibles (firmas, documentos de identidad) NO DEBEN servirse por URL pública adivinable: se entregan por una vista que verifica permisos. Ver [`model/archivos/`](../model/archivos/spec_model_archivos_media.md).
- **Validación en el backend por contenido.** El tipo de archivo DEBE verificarse por su contenido (firma de bytes), no por la extensión ni por el tipo que declara el navegador, junto con un tamaño máximo. El nombre con que se guarda lo genera el servidor; el nombre original solo se muestra.
*Por qué:* la extensión y el tipo declarado los controla quien sube el archivo; un ejecutable o un HTML renombrado como imagen pasa cualquier validación que solo mire eso.

**BP-09. Endpoints centralizados.** Las vistas de React NO DEBERÍAN escribir rutas HTTP: las importan de `frontend/src/services/endpoints.ts`. Cada endpoint se declara también en `backend/config/endpoints_registry.json`, que usa el [validador](../stack/validate_endpoints.py).
*Por qué:* un cambio de ruta se hace en un solo lugar y la validación automática sabe qué probar.

---

## 3. Calidad del código (BP-10 a BP-17)

**BP-10. Prototipos.** Los prototipos en `mock/` (HTML/CSS/JS estático, sin servidor) no llevan pruebas automatizadas ni validación de endpoints. Las pruebas empiezan cuando el prototipo aprobado se implementa en `frontend/` y `backend/`.
*Por qué:* un prototipo es descartable y sirve para validar la pantalla y el contrato de datos con el negocio; probarlo no reduce ningún riesgo.

**BP-11. Cruces de colecciones y consultas en ciclos.**
- NO DEBE ejecutarse una consulta a la BD ni una llamada HTTP dentro de un ciclo que recorre datos (el problema N+1). DEBE precargarse en lote (`filter(id__in=...)`, `select_related`, `prefetch_related`).
- NO DEBERÍA cruzarse dos colecciones con ciclos anidados cuando su tamaño depende de los datos. Se indexa una en un diccionario (`dict`/`defaultdict`) y el costo baja de O(N×M) a O(N+M), o se resuelve en SQL (`JOIN`, `annotate`).
- NO DEBERÍA repetirse en una misma petición la misma consulta. El caso típico es la autorización: usuario, permisos y «es administrador» se resuelven en **una** consulta al autenticar, se guardan en el objeto de la petición (`request`, o el usuario del token en FastAPI) y las vistas los reutilizan. Pesa más en los endpoints que se consultan por sondeo cada pocos segundos.
- Las llamadas a otro sistema que se paginan (SAP Service Layer, APIs REST) DEBERÍAN pedir páginas grandes (100 a 500 registros, o las que el sistema permita) y no de a pocos; si la sincronización usa un candado con vencimiento, se renueva en cada lote para que no venza a mitad del proceso.
- *Excepción:* ciclos anidados sobre conjuntos pequeños y de tamaño fijo (por ejemplo 7 días × 3 turnos) son legibles y no tienen costo apreciable.
*Por qué:* con 1 000 clientes y 10 000 facturas, el cruce anidado hace 10 millones de comparaciones; el indexado, 11 000.

```python
from collections import defaultdict

facturas_por_cliente = defaultdict(list)
for f in facturas:                                # O(M)
    facturas_por_cliente[f.cliente_id].append(f)
resultado = [                                     # O(N)
    {"cliente": c.nombre, "facturas": facturas_por_cliente.get(c.id, [])}
    for c in clientes
]
# Mejor aún, si las relaciones están en el ORM:
clientes = Cliente.objects.filter(activo=True).prefetch_related("facturas")
```

Para N+1 en Django:
- `select_related()` para claves foráneas y uno a uno (un `JOIN`).
- `prefetch_related()` para muchos a muchos y relaciones inversas (una consulta adicional por relación, no por fila).
- `.only()` o `.values()` cuando se necesitan pocas columnas.
- En las pruebas, `django_assert_max_num_queries` fija el número máximo de consultas de cada listado.

**BP-12. Transacciones atómicas.** Una operación de negocio con dos o más escrituras dependientes DEBE ejecutarse dentro de `transaction.atomic()`.
*Por qué:* si falla un paso, se revierte todo y no quedan registros huérfanos ni a medias.

```python
from django.db import transaction

with transaction.atomic():
    orden = Orden.objects.create(cliente=cliente, total=total)
    DetalleOrden.objects.bulk_create(
        [DetalleOrden(orden=orden, producto=i.producto, cantidad=i.cantidad) for i in items],
        batch_size=500,
    )
```

**BP-13. Escrituras en lote.** Para insertar o actualizar colecciones DEBERÍA usarse `bulk_create`/`bulk_update` (con `batch_size`) en lugar de `.save()` dentro de un ciclo.
*Por qué:* una consulta por lote en vez de una por fila.
*Atención:* `bulk_create` y `bulk_update` no llaman a `save()`, no emiten señales (`pre_save`/`post_save`) y no ejecutan `full_clean()`. Si el modelo depende de eso, como auditoría por señales o campos calculados en `save()`, valide antes o use `save()` dentro de la transacción y justifíquelo.

**BP-14. Código completo.** Ningún cambio, humano o de IA, DEBE dejar código truncado ni marcadores como `// ... resto del código ...`.
*Por qué:* el código omitido se pierde al guardar el archivo.

**BP-15. Entorno virtual.** Las dependencias de Python NO DEBEN instalarse en el intérprete global: se instalan en `.venv` en la raíz del proyecto y se invocan con su ejecutable (`.\.venv\Scripts\python.exe -m pip ...` en Windows, `./.venv/bin/python -m pip ...` en Linux/macOS). El Python del sistema PUEDE usarse para crear el `.venv` o ejecutar scripts que solo usan la librería estándar, como `init_project.py`.
*Por qué:* las instalaciones globales mezclan versiones entre proyectos y hacen que "en mi equipo funciona" no se pueda reproducir.

**BP-16. Documentación.** `README.md` y `docs/` DEBERÍAN describir el **estado actual** del sistema: qué hace cada módulo, su alcance, cómo se ejecuta y hacia dónde va la plataforma. El historial de cambios vive en git y en un `CHANGELOG.md` por versión (ver [protocolo 06](./06_protocolo_devops_cicd_y_calidad.md)), no en la documentación funcional.
*Por qué:* una documentación hecha de bitácoras ("se agregó el campo X") obliga a reconstruir el estado leyendo la historia.

**BP-17. Ubicación de las pruebas.** Cuándo se escriben lo dice BP-27 (solo cuando el responsable las pide); cuando se escriben, van aquí:
- Backend: `pruebas/unitarias/`, `pruebas/integracion/` y `pruebas/e2e/` en la raíz del proyecto, con `pytest.ini` (`testpaths = pruebas`, `pythonpath = backend`). NO DEBERÍAN crearse pruebas dentro de `backend/`.
- Frontend: las pruebas de componentes y hooks van junto al archivo (`X.test.tsx`), según la convención de Vite/Vitest.
*Por qué:* la imagen de producción del backend se construye solo con `backend/` y queda sin código de pruebas, y todas las pruebas de Python se ejecutan con un solo `pytest` desde la raíz. Detalle en el [protocolo 11](./11_protocolo_pruebas_automaticas_y_testing_e2e.md).

---

## 4. Sesión, permisos, proceso y diseño del código (BP-18 a BP-33)

**BP-18. Tokens.**
- El **access token** (JWT, de vida corta) DEBE vivir solo en memoria (estado del `AuthContext` o del cliente HTTP) y enviarse en `Authorization: Bearer <token>`.
- El **refresh token** DEBE viajar en una cookie `HttpOnly; Secure; SameSite=Lax` limitada a `/api/v1/auth/`. Se rota en cada uso y el anterior va a una lista negra.
- Ningún token DEBE guardarse en `localStorage` ni en `sessionStorage`, ni viajar en la URL (`?token=`).
- Al cargar la página, la app llama a `/api/v1/auth/refresh/` para recuperar la sesión.
- *Excepciones auditadas:* (1) el retorno de SSO OAuth2 puede traer un código o token en la URL; el frontend DEBE canjearlo de inmediato y limpiar la URL con `history.replaceState`. (2) Las descargas que el navegador abre directamente o los conectores externos (por ejemplo Power BI) PUEDEN usar un token de un solo uso, de vida muy corta y con alcance limitado a ese recurso.
*Por qué:* cualquier script inyectado (XSS) puede leer `localStorage`, pero no puede leer una cookie `HttpOnly`. Los tokens en la URL quedan en el historial, en los logs del servidor y en la cabecera `Referer`.

> **Origen de las excepciones:** conectores de reportes y SSO con Microsoft 365 usados en proyectos internos.

**BP-19. Roles y permisos.**
- Las decisiones de acceso NO DEBEN depender de nombres de rol escritos en el código (`if rol == "Admin"`); DEBEN depender de claves de permiso (`ventas.ver`, `usuarios.editar`).
- Los roles DEBERÍAN estar en una tabla propia (`Rol`, con sus permisos) relacionada con usuarios por muchos a muchos. El backend expone los permisos efectivos en `GET /api/v1/mis-permisos/` y el frontend protege rutas y botones por clave de permiso.
- Las claves DEBERÍAN declararse una sola vez en un catálogo del backend (por ejemplo, `permisos.py`, con una dependencia o clase `RequierePermiso("clave")` para las vistas y una función `tiene_permiso(usuario, "clave")` para el resto), con su espejo en el frontend (`config/permisos.ts`). Ninguna vista escribe la clave como texto suelto. Las claves nuevas se crean con una migración de datos reversible.
- Un cambio de permisos DEBERÍA reflejarse sin obligar a cerrar sesión: el `AuthContext` vuelve a consultar los permisos.
- Los roles con privilegios (administración de usuarios, permisos, panel de Django) DEBERÍAN exigir doble factor (MFA), idealmente por el inicio de sesión único (SSO) corporativo. Un login de administrador con contraseña local sin segundo factor se registra como excepción en un ADR.
- Revisión: buscar en el código nombres de rol literales (`"ADMIN"`, `"Admin"`, `ADMIN_ROLES`) en el backend y en el frontend; cada coincidencia que decida un acceso es un hallazgo.
- Modelo: [`model/roles/`](../model/roles/spec_model_roles_permisos.md).
*Por qué:* agregar un rol o mover un permiso se vuelve un cambio de datos, no de código.

**BP-20. Vencimiento de sesión.** Ante un token vencido o una respuesta 401, la app NO DEBE quedar en blanco ni entrar en un bucle de redirecciones. Lo que sí debe hacer:
- Reactiva: el interceptor HTTP intenta **un** refresh (las peticiones simultáneas esperan ese mismo intento) y, si falla, emite el evento `session-expired`.
- Proactiva: el cliente lee el `exp` del access token en memoria y renueva antes de que venza.
- Muestra el `SessionExpirationModal` bloqueante, limpia el estado de sesión y redirige al login conservando la ruta de regreso.

Componentes: [`context/auth_context.md`](../components/context/auth_context.md), [`services/api_client.md`](../components/services/api_client.md), [`modal/session_expiration_modal.md`](../components/modal/session_expiration_modal.md).

**BP-21. Cambios de nivel 2.** Una funcionalidad incremental o un refactor (nivel 2) DEBERÍA tener su carpeta `specs/changes/AAAA-MM-DD-nombre/` con `proposal.md`, `design.md`, `tasks.md` y `evidence.md`. No se da por terminado sin la salida real de las pruebas en `evidence.md`. Ver [protocolo 14](./14_protocolo_cambios_atomicos_y_especificaciones_vivas.md).
*Por qué:* queda escrito qué se decidió, qué quedó fuera y con qué evidencia se cerró.

**BP-22. Memoria del proyecto.** Antes de un cambio relevante DEBERÍAN revisarse `memory/adrs/` (decisiones vigentes) y `memory/learnings/` (convenciones y errores ya resueltos). Un error difícil de diagnosticar se registra en `memory/learnings/bug_lessons.md`. Ver [protocolo 15](./15_protocolo_memoria_persistente_y_aprendizaje_agentes.md).

**BP-23. Archivos de tamaño manejable.** Ningún archivo DEBERÍA crecer hasta volverse inmanejable. Cuando se acerca al límite, se desacopla: en el frontend, en componentes, hooks y hojas de estilo por componente; en el backend, en funciones y módulos por responsabilidad.

| Tipo de archivo | Aviso (planear la división) | Límite (dividir antes de agregar más) |
| :--- | :--- | :--- |
| Componente o vista React (`.tsx`) | 300 líneas | 500 líneas |
| Hook, servicio o utilidad (`.ts`) | 300 líneas | 500 líneas |
| Hoja de estilos (`.css`) | 500 líneas | 800 líneas |
| Módulo Python (router, servicio, esquemas, modelos) | 400 líneas | 600 líneas |
| Función o método | 50 líneas | 80 líneas |

Cómo se aplica:
- **Antes de agregar código** a un archivo que ya pasó el límite, primero se extrae una parte (la que se va a tocar, como mínimo). No se suman líneas a un archivo que ya está por encima.
- **Frontend.** Una vista se divide en componentes hijos con su propio archivo (`Usuarios/TablaUsuarios.tsx`, `Usuarios/FiltrosUsuarios.tsx`); la lógica con estado sale a hooks (`useUsuarios.ts`); los estilos van junto al componente (`TablaUsuarios.css`) o en hojas por área importadas desde un índice, nunca en una sola hoja global gigante. Un servicio de API se divide por dominio (`services/api/usuarios.ts`, `services/api/clientes.ts`) con un índice que reexporta, para no romper importaciones.
- **Backend.** Un router grande pasa a ser un paquete por dominio (`routers/mensajes/__init__.py`, `conversaciones.py`, `adjuntos.py`); la lógica de negocio sale de los endpoints a funciones de servicio (`servicios/mensajes.py`) que se pueden probar solas; los esquemas y modelos se agrupan por dominio en módulos que el `__init__.py` reexporta.
- **Sin cambio de comportamiento.** Dividir es un refactor: las rutas, los nombres exportados, las clases CSS y los contratos quedan iguales, y las pruebas existentes DEBEN pasar antes y después.
- **Excepciones**: archivos generados (tipos de OpenAPI, migraciones, registros JSON), datos estáticos y archivos de terceros no cuentan.

*Por qué:* un archivo de miles de líneas no cabe en la cabeza de una persona ni en el contexto de un asistente de IA. Cada cambio obliga a leer de más, los conflictos de git se multiplican, los estilos y funciones se pisan sin que se note y los errores se esconden. Dividir cuando el archivo crece es barato; dividirlo cuando ya tiene miles de líneas es un proyecto en sí mismo.

**BP-24. Respuestas que no revelan cuentas ni recursos ajenos (anti-enumeración).** La *enumeración* es averiguar qué usuarios o registros existen comparando las respuestas del sistema: un mensaje distinto, otro código HTTP o una respuesta más rápida bastan para saber que una cédula, un correo o un id existen. Ninguna respuesta DEBE permitirlo.
- **Inicio de sesión.** Usuario inexistente y contraseña incorrecta DEBEN responder igual: mismo código (`401`) y mismo mensaje (por ejemplo, «El documento o la contraseña no son correctos.»). El estado de la cuenta (inactiva, bloqueada, cambio de clave obligatorio) solo se informa **después** de validar la contraseña.
- **Mismo tiempo de respuesta.** Si el usuario no existe, el backend DEBE verificar la contraseña contra un hash ficticio del mismo algoritmo y costo (en Django, uno generado una vez con `make_password` y guardado en memoria). Responder al instante cuando el usuario no existe delata lo mismo que el mensaje.
- **Cuentas bloqueadas.** Si el bloqueo por intentos se guarda en la base de datos (además de Redis), la respuesta para una cuenta bloqueada DEBE calcular igual el hash y ser indistinguible de la de un documento inexistente que también acumula intentos. Si no, al vaciarse Redis solo las cuentas reales siguen bloqueadas y eso delata cuáles existen. Aplica a **cada** entrada con contraseña, incluido el login del panel de administración de Django, no solo al de la API.
- **Recuperación de contraseña y formularios públicos.** DEBEN responder siempre el mismo mensaje («Si los datos están registrados, recibirás un correo con las instrucciones.»), exista o no la cuenta. El envío del correo va en segundo plano, para que el tiempo tampoco cambie. Un formulario público de registro NO DEBE decir «ese correo ya está registrado»: se avisa por correo al dueño de la cuenta.
- **Recursos ajenos.** Pedir un recurso que existe pero no es del usuario (una conversación, un pedido, un archivo) DEBE responder `404`, igual que uno inexistente, no `403`. El `403` se reserva para lo que el usuario ya sabe que existe, como una sección del panel que su rol no tiene.
- **Usuarios desactivados.** NO DEBEN aparecer a otros usuarios en contactos, buscadores ni listados, y lo compartido con ellos (conversaciones, por ejemplo) deja de mostrarse y responde `404`. Los datos se conservan: si lo reactivan, vuelve a verse.
- **El detalle va al log.** La causa real (usuario inexistente, cuenta inactiva, recurso ajeno) se registra en el log del servidor con el identificador de correlación (5.1), nunca en la respuesta.
- **Pruebas.** Cuando el responsable pida pruebas del login o de recursos protegidos (BP-27), las primeras DEBERÍAN ser las de contrato que comparan las respuestas: usuario inexistente frente a contraseña incorrecta (mismo código y mismo cuerpo), y recurso ajeno frente a inexistente (los dos `404`).

Complementa BP-04: el límite de tasa frena los intentos en masa, pero no evita que cada intento revele algo; BP-24 evita que lo revele.
*Por qué:* con una lista de cuentas válidas, el atacante concentra los intentos de contraseña (fuerza bruta y relleno de credenciales filtradas de otros sitios) y arma correos de suplantación creíbles. Es un hallazgo estándar de las guías de autenticación de OWASP (*Authentication Cheat Sheet*, ASVS V2).

> **Origen:** un cambio de producto que mostraba «documento no registrado» y «contraseña incorrecta» por separado; se revirtió al mensaje único, con tiempo igualado.

**BP-25. Sin inyección: los datos externos nunca se ejecutan.** La *inyección* ocurre cuando un dato que viene de afuera (un formulario, un parámetro de la URL, una vista de otro sistema, un archivo) termina interpretado como código: SQL, HTML o un comando del sistema. Ningún dato externo DEBE armarse dentro de código que se ejecuta.
- **SQL parametrizado.** Toda consulta escrita a mano (`cursor.execute`, conexiones a PostgreSQL externas como DataHub, `.raw()` de Django) DEBE pasar los valores como parámetros (`%s` y una tupla o lista aparte). NO DEBE armarse con f-strings, `.format()`, `%` ni concatenación (`"... WHERE id = " + x`). El ORM ya parametriza; `.extra()` NO DEBERÍA usarse.
- **Nombres de tabla o columna.** No se pueden parametrizar: si dependen de una opción del usuario (por ejemplo, el orden de una tabla), DEBEN salir de una lista cerrada en el código (`ORDEN = {"nombre": "u.nombre", "fecha": "u.creado"}`), nunca del texto recibido.
- **HTML.** El frontend NO DEBE insertar texto externo como HTML (`dangerouslySetInnerHTML`, `innerHTML`, `v-html`). Si un contenido enriquecido lo exige, se limpia antes con DOMPurify. React escapa el texto por defecto: basta con no saltarse esa protección.
- **Comandos y código.** NO DEBEN usarse `eval`, `exec`, `new Function` ni `subprocess` con `shell=True` sobre datos externos; los comandos van como lista de argumentos.
- **Exportaciones a CSV o Excel.** Una celda que empieza por `=`, `+`, `-`, `@`, tabulador o retorno de carro se ejecuta como fórmula al abrir el archivo. Toda exportación con datos que escriben los usuarios DEBE anteponer `'` a esos valores, con **una sola** función compartida (`utils/csv.ts` o su equivalente en Python), nunca copiada en cada pantalla. Los números simples (`-5`, `+3,2`) se dejan tal cual, para que la hoja de cálculo los siga tratando como números.
- **Revisión.** Antes de entregar se busca en el código: `execute(f"`, `.format(` cerca de `SELECT`, `dangerouslySetInnerHTML`, `innerHTML`, `eval(`, `shell=True`, y las funciones que arman CSV. Cada coincidencia se corrige o se justifica en la revisión.

*Por qué:* es la vulnerabilidad clásica de OWASP (A03, *Injection*): con un solo campo mal armado, un usuario lee o borra tablas completas, roba la sesión de otro (XSS) o ejecuta comandos en el servidor. Parametrizar no cuesta nada; corregirlo después de una fuga sí.

> **Origen:** auditoría de seguridad por stack (TypeScript, Python, Docker y PostgreSQL) compartida entre equipos de TIC. En Pandora se verificó: las consultas a DataHub y Vibra usan parámetros y no hay `innerHTML`.

**BP-26. Versiones al día: última estable, exacta y compatible.** Las dependencias de Python y npm y las imágenes de Docker del SDD (`stack/`) y de cada proyecto DEBEN estar en su **última versión estable** publicada, escrita **exacta** (`Django==6.0.11`, `"react": "19.3.1"`, `python:3.14.11-slim`) y **compatible** con el resto del stack.
- **Estable.** NO DEBEN usarse versiones beta, RC, alfa, `dev` ni etiquetas flotantes (`latest`, `lts`, `stable`, `^`, `~`, `>=`): la misma plantilla debe instalar lo mismo hoy y en seis meses.
- **Compatible.** Si la última versión de un paquete no la soportan otros (por ejemplo, DRF, SimpleJWT, Celery o django-cors-headers frente a Django; Vite, ESLint o sus complementos frente a React o TypeScript), se usa la más reciente compatible y el motivo queda escrito junto a la versión y en un ADR. Se revisa de nuevo en cada actualización.
- **Al crear un proyecto.** Quien lo crea DEBE verificar primero que el SDD esté al día (fecha «Revisado» de `stack/requirements.txt` del último mes y sin propuestas de Dependabot pendientes); si no, se actualiza el SDD antes de generar.
- **Con pruebas.** Cada actualización DEBE ir con las pruebas del SDD en verde (`pytest` sobre `pruebas/`, por `.venv`) y con un proyecto generado de prueba que pase `pip-audit` y `npm audit --omit=dev` sin hallazgos altos ni críticos. Procedimiento: [protocolo 12 §Actualización de versiones](./12_protocolo_ciclo_de_vida_sdlc_y_mejora_continua.md#actualizacion-de-versiones).
- **Automatización.** `.github/dependabot.yml` revisa cada semana pip, npm y Docker en `stack/` y abre una propuesta por actualización; la propuesta se acepta solo tras el procedimiento anterior.

*Por qué:* una plantilla rezagada hereda a todos los proyectos nuevos vulnerabilidades ya corregidas, y cada salto acumulado de versión mayor se vuelve más caro y riesgoso. Fijar la versión exacta hace la instalación repetible; mantenerla al día con revisión semanal reparte el costo en pasos pequeños.

> **Origen:** revisión del 2026-12-11: el SDD fijaba Django 5.1, Python 3.12, Node 20 y PostgreSQL 16 con rangos abiertos, mientras ya existían versiones mayores estables (ADR 0002).

**BP-27. Pruebas a pedido del responsable.** Los componentes, páginas, hooks, endpoints y modelos se construyen **sin escribir pruebas nuevas**. Las pruebas se escriben después, **solo cuando el responsable del proyecto las pide**, y entonces van donde dice BP-17 y siguen el [protocolo 11](./11_protocolo_pruebas_automaticas_y_testing_e2e.md).
- **Asistentes de IA.** NO DEBEN agregar archivos de prueba (`X.test.tsx`, `pruebas/**/test_*.py`) ni tareas de prueba por iniciativa propia. Si un cambio toca algo riesgoso (permisos, dinero, datos de otros sistemas, migraciones), lo dicen y ofrecen escribir la prueba; no la escriben sin el sí.
- **Lo que no cambia.** Las pruebas que ya existen DEBEN seguir pasando: un cambio que rompe una prueba existente se corrige (o se avisa si la prueba quedó desactualizada), nunca se borra la prueba ni se salta con `--no-verify` o `skip`. También siguen obligatorios `tsc`, `eslint`, `ruff` y `makemigrations --check`.
- **Cobertura.** Se informa (el reporte de `--cov` y `diff-cover`), no bloquea.
- **Ninguna barrera exige pruebas nuevas.** El generador y los ganchos de los proyectos NO DEBEN rechazar un commit ni avisar porque un componente no tenga prueba.

*Por qué:* el responsable decide cuándo invertir tiempo en pruebas, según la etapa y el valor de cada módulo; escribirlas por defecto alarga cada entrega aunque el módulo todavía cambie mucho.
*Riesgo asumido:* lo que no tiene prueba no avisa cuando se rompe; el error lo descubre un usuario. Es más grave en autenticación y anti-enumeración (BP-24), permisos (BP-19) y transacciones (BP-12): son los primeros candidatos cuando se pidan pruebas. Decisión y riesgos en el [ADR 0003](../memory/adrs/0003_pruebas_a_pedido_del_responsable.md).

> **Origen:** orden del responsable del 2026-12-11.

**BP-28. Autorización por objeto y sin asignación masiva.** Estar autenticado (BP-05) y tener el permiso del módulo (BP-19) no basta: cada registro que se lee, edita o borra DEBE pertenecer al usuario o estar dentro de lo que su permiso alcanza.
- **El filtro va en la consulta.** La consulta misma DEBE filtrar por dueño, sede o alcance (`get_queryset()` en DRF; la función de servicio en FastAPI), no un `if` después de traer el registro. Lo ajeno responde `404` (BP-24).
- **Campos explícitos.** Los serializadores y esquemas de entrada DEBEN listar sus campos; NO DEBE usarse `fields = "__all__"` ni `exclude` en datos que escribe el usuario. Dueño, rol, estado, montos aprobados y fechas de auditoría van como solo lectura y los asigna el servidor.
- **Un solo mensaje por error de validación.** En DRF, un `RegexField` que también lleva `max_length` muestra el error dos veces cuando el valor es largo. Si la expresión ya limita la longitud, NO DEBERÍA ponerse `max_length`.
- **IDs de la URL.** Un id recibido en la URL o en el cuerpo se trata como no confiable: se busca dentro del alcance del usuario, nunca con `Modelo.objects.get(pk=id)` a secas.
*Por qué:* el acceso indebido a registros ajenos (OWASP A01, *Broken Access Control*) es el riesgo más frecuente de las aplicaciones web: basta cambiar un número en la URL. La asignación masiva permite que alguien se dé un rol o apruebe su propio registro enviando un campo que el formulario no muestra.

**BP-29. Llamadas a sistemas externos seguras y acotadas.** Toda llamada saliente (SAP, DataHub, APIs de terceros, correo, almacenamiento) DEBE:
- **Verificar el certificado.** NO DEBE usarse `verify=False` (ni `rejectUnauthorized: false`). Si el sistema usa un certificado propio, se instala su CA y se pasa con `verify="/ruta/ca.pem"` desde la configuración.
- **Tener tiempo máximo.** Toda petición HTTP lleva `timeout` explícito (conexión y lectura); una llamada sin tiempo máximo puede dejar colgado un proceso indefinidamente.
- **Ir solo a destinos conocidos.** La URL base sale de la configuración; NO DEBE construirse con un dato que envía el usuario (*SSRF*: que el servidor haga peticiones a donde el atacante indique, incluida la red interna). Si un caso exige una URL variable, se valida contra una lista cerrada de dominios.
- **Reintentar con espera creciente y tope.** Los reintentos van con espera exponencial y un máximo; con un sistema lento, reintentar sin freno lo vuelve más lento (ver `memory/learnings/bug_lessons.md`).
*Por qué:* desactivar la verificación «para que funcione» permite que cualquiera en la red lea o altere lo que se envía, credenciales incluidas.

**BP-30. Registro de eventos y datos personales protegidos.**
- **Nada sensible en los logs.** Los logs NO DEBEN contener contraseñas, tokens, cookies, cabeceras `Authorization` ni el cuerpo completo de peticiones de login o de restablecimiento. Documentos, correos y teléfonos se enmascaran (`103••••282`, `jo•••@dominio`).
- **Eventos de seguridad siempre registrados.** Inicio y fallo de sesión, bloqueo, cambio de contraseña, cambio de roles o permisos, exportaciones de datos y borrados en lote DEBEN quedar en la bitácora ([`model/auditoria/`](../model/auditoria/spec_model_bitacora.md)) con quién, cuándo, desde dónde y el identificador de correlación (5.1).
- **Datos personales (Ley 1581 de 2012).** Se recoge solo lo necesario para la finalidad declarada; la app DEBE contar con la autorización del titular cuando la ley la exige, definir cuánto tiempo conserva cada dato y enmascarar los datos personales en pantallas y exportaciones que no los necesitan completos. Los datos sensibles (biometría, salud) requieren autorización expresa.
*Por qué:* un log con contraseñas o tokens se vuelve una copia de las credenciales que lee cualquiera con acceso al servidor; sin bitácora de eventos de seguridad no se puede investigar un incidente (OWASP A09). La ley de protección de datos aplica a toda app que trate datos de personas.

**BP-31. La integridad la garantiza la base de datos; escrituras repetibles.**
- **Restricciones en la base.** Lo que no puede repetirse o no puede quedar sin pareja DEBE expresarse como restricción (`UniqueConstraint`, `CheckConstraint`, claves foráneas con `on_delete` explícito), no solo con validación en el código.
- **Nada de «consultar y luego crear».** `if not Modelo.objects.filter(...).exists(): Modelo.objects.create(...)` permite duplicados con dos peticiones simultáneas. Se usa la restricción y se maneja el `IntegrityError`, o `get_or_create`/`update_or_create` sobre campos con restricción única, o `select_for_update` dentro de `transaction.atomic()`.
- **Escrituras repetibles.** Las operaciones que el usuario o una cola pueden reenviar (doble clic, reintento por red, tareas de Celery) DEBERÍAN diseñarse para que repetirlas deje el mismo resultado (*idempotencia*), con una clave única de operación cuando haga falta. La protección del frontend contra el doble clic (6.12) ayuda, pero no reemplaza esta.
*Por qué:* la validación en el código tiene una ventana entre la consulta y la escritura; la restricción de la base no.

**BP-32. Ningún error se traga; tipos estrictos.**
- **Errores visibles.** NO DEBEN existir `except Exception: pass`, `except: ...` sin volver a lanzar ni registrar, ni `catch {}` vacío (salvo el acceso a `localStorage`, 6.8). Todo error se registra con su identificador de correlación o se muestra al usuario de forma útil (6.10).
- **Promesas con dueño.** Toda promesa se espera (`await`) o tiene su `.catch`; NO DEBE dejarse una promesa suelta (`void fn()` sin manejo). En React, un error de carga se convierte en un estado de error con «Reintentar» (6.12).
- **Tipos estrictos.** TypeScript en modo `strict`, sin `any` y sin conversiones `as unknown as` salvo un comentario que lo justifique. Las funciones de servicio de Python llevan anotaciones de tipo.
- **Verificación automática.** Ruff con las familias `E`, `F`, `I`, `B`, `S`, `BLE`, `C90`, `PLR` y `UP`; ESLint con `@typescript-eslint/no-explicit-any`, `@typescript-eslint/no-floating-promises` y `react-hooks/exhaustive-deps` como errores. Configuración de referencia en el [protocolo 06](./06_protocolo_devops_cicd_y_calidad.md).
*Por qué:* un error tragado se convierte en datos incompletos sin aviso; un nombre no definido (Ruff `F821`) o una promesa sin manejo llegan a producción como un `500` o una pantalla congelada que una herramienta habría detectado al guardar.

**BP-33. Diseño del código: reglas en un solo lugar, sin duplicados ni restos.**
- **Capas.** Las vistas y endpoints DEBERÍAN ser delgados: reciben, validan y responden. Las reglas de negocio viven en funciones de servicio del backend (`servicios/`), una sola vez. El frontend NO DEBERÍA reimplementarlas: usa las banderas que entrega el contrato (`editable`, `borrable`, `puede_aprobar`) para mostrar u ocultar acciones.
- **A la tercera copia, se extrae.** Cuando la misma lógica aparece en tres lugares (extracción del mensaje de error, clic fuera, exportación, carga con sondeo), se mueve a `utils/`, a un hook o a un componente compartido. Un solo paginador, un solo hook de sondeo, un solo cliente HTTP por proyecto.
- **Sin números mágicos.** Tamaños de lote, tiempos de vida, intervalos de sondeo y reintentos van en una constante con nombre o en la configuración, no escritos en medio del código.
- **Sin código de demostración en producción.** Los tutoriales y datos de ejemplo se resuelven con un servicio simulado inyectado o un contexto de tutorial; NO DEBERÍA haber `if (id === -1)` ni datos de ejemplo dentro de los componentes reales.
- **Sin restos.** El código muerto se borra (git lo conserva). Un archivo heredado (`*_old*`) lleva en su cabecera la fecha prevista de retiro. `!important` en CSS solo con un comentario que diga por qué.
- **Complejidad acotada.** Complejidad ciclomática máxima de 10 por función (Ruff `C90`), además del límite de líneas de BP-23.
*Por qué:* una regla repetida en el frontend y el backend termina diciendo cosas distintas; una utilidad copiada en catorce archivos se corrige en trece. El costo de extraer a tiempo es mínimo frente al de unificar después.

> **Origen de BP-28 a BP-33 y de las precisiones del 2026-12-14 a BP-01, BP-04 a BP-06, BP-08, BP-11, BP-19, BP-24 y BP-25:** revisión de seguridad y QA de un proyecto interno contra este SDD y revisión del propio SDD frente a OWASP Top 10 y ASVS.

---

## 5. Backend: prácticas complementarias

### 5.1. Errores sin fugas de información
Las respuestas de error NO DEBEN incluir trazas, SQL, nombres de tablas ni rutas internas. Se responde con un contrato estable y un identificador de correlación que permite buscar el detalle en los logs:

```json
{
  "status": "error",
  "error_code": "ERR_DATABASE_UNAVAILABLE",
  "message": "En este momento no es posible procesar la solicitud. Intente nuevamente en unos minutos.",
  "correlation_id": "c8b417ef-5769-42b8-935a-4933a30c5e7b"
}
```

### 5.2. Django y FastAPI
La división de responsabilidades (Django para seguridad y escrituras, FastAPI para lecturas de alto volumen), con sus costos, está en [`stack/asgi_hybrid_architecture.md`](../stack/asgi_hybrid_architecture.md) y en el [ADR 0001](../memory/adrs/0001_arquitectura_hibrida_fastapi_django.md). Conexiones persistentes a PostgreSQL: `CONN_MAX_AGE` con `CONN_HEALTH_CHECKS = True`.

---

## 6. Frontend: convenciones de interfaz

Estas reglas dan consistencia entre aplicaciones. Son **DEBERÍA**: se pueden desviar con una razón registrada o a pedido del usuario.

> **Origen:** patrones de las aplicaciones internas de gestión, centradas en tablas y uso diario en monitores de escritorio.

**6.1. Tokens de diseño.** Los colores, espaciados, radios y fuentes DEBERÍAN venir de [`variables.css`](../components/variables.css) (`var(--...)`). NO DEBERÍAN escribirse colores hexadecimales en los componentes.
*Por qué:* el modo noche/día y un cambio de marca se resuelven en un solo archivo.

**6.2. Reutilizar componentes.** Antes de crear estilos o componentes nuevos se DEBERÍA usar el [catálogo](../components/README.md): tablas (`data_table.md`), barras de acciones (`icon_action_group.md`), filtros (`expandable_filter_group.md`), drawer (`drawer.md`), modales (`confirm_modal.md`), selectores (`select_filter.md`) y campos de formulario (`floating_field.md`). Si hace falta un estilo nuevo, se escribe con tokens y, si sirve a más de un proyecto, se propone para el catálogo.
*Por qué:* cada CSS ad-hoc crea otra variante que se debe mantener, probar en ambos temas y revisar en accesibilidad.

**6.3. Pantallas a todo el ancho.** Las vistas de trabajo (tablas, tableros, módulos) DEBERÍAN ocupar el ancho disponible, sin contenedores angostos centrados (`max-width` de lectura más `margin: auto`). Se centran los modales y la tarjeta de login. Los textos largos de lectura PUEDEN limitar su ancho de línea dentro del layout completo.
*Por qué:* las tablas con muchas columnas son el uso principal; un contenedor angosto obliga a desplazarse en horizontal y deja espacio vacío.

**6.4. CRUD en drawer.** Crear y editar registros DEBERÍA hacerse en el panel lateral derecho ([`drawer.md`](../components/drawer/drawer.md), 560 px o 720 px para formularios largos). Los modales se reservan para confirmaciones, firmas, escáneres y sesión vencida. Un formulario de muchos pasos o de pantalla completa PUEDE ir en una página propia, registrando la razón.
*Por qué:* la tabla sigue visible como contexto y el usuario no pierde su lugar.

**6.5. Acciones de fila agrupadas.** Dos o más botones en una fila DEBERÍAN ir en un grupo con `role="group"` y `aria-label` (en el panel: `div.row-actions-group` con botones `action-btn` de 30 × 28, ver [`admin_table_screen.md`](../components/data_table/admin_table_screen.md) §4.7), con altura uniforme de 26 a 28 px. Los botones de solo ícono DEBEN tener `aria-label` y `title`. Con más de tres acciones secundarias, se agrupan en un menú desplegable.

**6.6. Paginador arriba y al pie.** El paginador DEBERÍA ir en la barra superior de la tabla (solo botones, junto a las acciones) y, completo, al pie de la tarjeta (selector de registros por página, resumen "Mostrando 1 a 10 de 150" y botones). Ver [`admin_table_screen.md`](../components/data_table/admin_table_screen.md) §3.
*Por qué:* el usuario ve cuántos registros hay y navega sin bajar hasta el final de la tabla.

**6.7. Rendimiento en React.** `useMemo` y `useCallback` se usan cuando una medición o una lista grande lo justifican, no por defecto. Los efectos con temporizadores, suscripciones o peticiones DEBEN limpiarse (`return () => ...` y `AbortController`). Los formularios DEBERÍAN validar con errores en línea (`aria-invalid` + mensaje bajo el campo); React Hook Form + Zod es la opción recomendada en proyectos nuevos. *(Referencia: `validarUsuario()` + `p.drawer-field-error` en el drawer de usuario de Pandora, ver [`drawer.md`](../components/drawer/drawer.md) §1.2.)*

**6.8. Almacenamiento del navegador.** `localStorage` solo guarda preferencias no sensibles (tema, anchos y visibilidad de columnas, documento recordado si el usuario lo marcó), con claves que llevan el slug de la app (`<app>:theme`, o `<app>_<modulo>_...` en las preferencias de tablas y drawers, ver [`admin_table_screen.md`](../components/data_table/admin_table_screen.md) §7) y acceso envuelto en `try/catch`.

**6.9. Campos de captura con etiqueta flotante; filtros y buscadores sin ella.** Todo formulario donde el usuario captura datos (login, recuperar o cambiar contraseña, crear o editar registros) DEBERÍA usar el campo con etiqueta flotante de [`floating_field.md`](../components/form/floating_field.md) en sus inputs, selects (nativos y propios) y textareas, en web y en apps React Native: la etiqueta hace de placeholder y, con foco o valor, sube animada (220 ms) al borde superior y lo corta. Los **buscadores, filtros de tablas, barras de herramientas, cuadros de chat y campos de solo consulta NO DEBERÍAN usarlo**: conservan su estilo. Las etiquetas van con mayúscula inicial solamente y siguen siendo una `<label>` real (o `accessibilityLabel` en React Native), nunca solo un placeholder.
*Por qué:* da presencia y orden a los formularios sin ocupar una fila extra por etiqueta; en filtros y buscadores, que se usan a cada rato, sería intrusivo. Un solo componente evita que cada pantalla invente su propio campo.

**6.10. Principios de usabilidad.** Antes de entregar una pantalla, web o móvil, DEBERÍA cumplir estos puntos. Salen de leyes de usabilidad conocidas (entre paréntesis, por si se quieren consultar):
- **Respuesta inmediata** (umbral de Doherty): toda acción muestra algo en menos de 400 ms, aunque el resultado tarde más. Mientras llegan los datos se muestra un esqueleto con la forma y, si se conoce, la cantidad de lo que va a aparecer, nunca una pantalla vacía.
- **Una acción principal por pantalla** (ley de Hick: más opciones, más tiempo para decidir). Las demás acciones van como secundarias o en un menú; los filtros y opciones avanzadas se esconden hasta que se piden.
- **Blancos táctiles grandes** (ley de Fitts): en móvil, todo lo que se toca mide al menos 44 × 44 px (iOS) o 48 × 48 dp (Android), aunque el ícono sea más pequeño; las acciones frecuentes van en la mitad inferior, al alcance del pulgar. Nada depende solo de pasar el cursor por encima.
- **Errores que dicen qué pasó y qué hacer** («La fecha final debe ser posterior a la inicial»), no «Error» o «Datos inválidos». Excepción: el login y los recursos ajenos, donde manda BP-24.
- **Estados vacíos útiles**: ícono, una frase que explique por qué no hay datos y, si aplica, la acción para crearlos ([`empty_state`](../components/empty_state/)).
- **Contraste suficiente**: texto sobre fondo con contraste de al menos 4,5:1 (WCAG AA) en los dos temas; el color nunca es la única señal (se acompaña de ícono o texto).
- **Cercanía de lo relacionado** (Gestalt, proximidad): lo que va junto se agrupa y lo distinto se separa con espacio, en múltiplos de los espaciados de `variables.css`.
- **Teclado correcto en móvil**: cada campo abre el teclado de su dato (numérico para documento y cantidades, correo, teléfono).

*Por qué:* son las fallas que más se repiten en las pruebas con usuarios y casi no cuestan si se tienen en cuenta al diseñar. La lista sirve de revisión rápida; el detalle de cada componente sigue en el catálogo.

**6.11. Marca Joli solo por tokens.** Los colores corporativos (morado, amarillo, naranja y azul Joli) y la tipografía de títulos (Arvo) DEBEN usarse únicamente por los tokens de [`variables.css`](../components/variables.css): `--brand-primary`, `--brand-solid`, `--brand-accent`, `--accent-orange`, `--accent-blue`, `--font-family-heading` y la paleta `--joli-*`. Un componente NO DEBE escribir el valor de un color de marca (`#463577`, `#e9c20c`…) ni cargar fuentes desde un CDN; Arvo se instala con el paquete `@fontsource/arvo` en su versión exacta. El texto sobre un relleno de marca usa su token pareja (`--text-on-brand`, `--text-on-solid`, `--text-on-accent`), que ya cumple 4,5:1 en ambos temas. Única excepción: lo que no entiende CSS (plantillas de correo, SVG de marcas ajenas), que copia el valor del token y lo anota. Ver el [ADR 0004](../memory/adrs/0004_paleta_corporativa_joli.md).
*Por qué:* la marca vive en un solo archivo; si un componente copia el valor, queda fuera del cambio de tema (en modo Noche el morado no se lee y se usa lavanda) y de cualquier ajuste futuro de la paleta.

**6.12. Concurrencia y estado de las peticiones.** Una pantalla que carga datos DEBERÍA cumplir:
- **La respuesta vieja no pisa a la nueva.** Cada carga cancela la anterior (`AbortController`, pasando el `signal` al servicio) o descarta su resultado con una bandera de vigencia. Al cambiar de registro (otro id, mes, filtro o página) el estado del anterior se limpia antes de cargar, para no mostrar ni operar sobre datos que no corresponden.
- **Un solo hook de consulta y uno de sondeo** por proyecto. El sondeo no lanza una petición si la anterior no terminó, se pausa con la pestaña oculta, es silencioso ante errores (el aviso sale solo en la primera carga o tras varios fallos seguidos) y compara antes de actualizar el estado, para no repintar sin cambios.
- **Sin efectos dentro de `setState(prev => …)`.** Esa función debe ser pura: React la ejecuta dos veces en `StrictMode`. Las peticiones y avisos se disparan fuera.
- **Protección contra doble envío en el componente.** Los botones de confirmar y enviar (`ConfirmModal`, pie del drawer) se deshabilitan mientras la acción está en curso desde el propio componente, no confiando en que cada uso pase `isLoading`.
- **Bloqueo de scroll con contador.** Los drawers y modales apilados bloquean el scroll del `body` con un contador global: se bloquea al pasar de 0 a 1 y se restaura al volver a 0. Guardar y restaurar el `overflow` en cada panel deja la página sin scroll al cerrar dos a la vez.
- **Error de carga distinto de «sin resultados».** Si la carga falla se muestra un estado de error con «Reintentar»; el estado vacío (6.10) es solo para cuando la consulta respondió bien sin datos.
- **Listados que crecen se paginan en el servidor.** Una lista sin tope (informes, bitácoras, usuarios) NO DEBERÍA descargarse completa y paginarse en el navegador, menos aún en cada ciclo de sondeo.
- **Una sola vía para abrir archivos.** `window.open(url, '_blank', 'noopener')` siempre devuelve `null`: no se usa ese valor para decidir un respaldo, o el archivo se abre dos veces.

*Por qué:* son errores que no se ven al probar con calma y aparecen con uso real (clics rápidos, red lenta, varias pestañas): datos de otro registro en pantalla, eliminaciones duplicadas y páginas congeladas.

---

## 7. Contenedores e infraestructura

Plantillas: [`stack/`](../stack/README.md).

1. Las imágenes de producción DEBEN ejecutarse con un usuario sin privilegios, no `root`.
2. Las imágenes base DEBERÍAN ser ligeras y DEBEN estar fijadas a su última versión estable exacta (BP-26): `python:3.14.11-slim`, `node:26.15.0-alpine`, `postgres:19.0-alpine`.
3. `.dockerignore` DEBE excluir `.git`, `.env`, `node_modules`, `.venv`, `__pycache__` y los logs.
4. `db`, `redis` y `backend` DEBERÍAN tener `healthcheck`. El backend expone `GET /health/live` y `GET /health/ready`.
5. Los datos DEBEN vivir en volúmenes con nombre (`postgres_data`, `redis_data`, `media_volume`).
6. En producción, PostgreSQL y Redis NO DEBEN publicar puertos hacia fuera de la red de contenedores.
7. En desarrollo, todo puerto publicado DEBE ir atado a `127.0.0.1` (`"127.0.0.1:8000:8000"`), incluidos el backend y el servidor de Vite. Con `DEBUG=true`, un puerto abierto a la red expone las trazas de error a cualquiera de la oficina.
8. Producción usa su **propio** archivo de orquestación (`docker-compose.prod.yml`) y un proxy con TLS; NO DEBE desplegarse con el de desarrollo (recarga en caliente, código montado, `SEED_ON_START=true`, contraseña del administrador inicial en `.env`).
9. Redis DEBERÍA exigir contraseña o ACL (`requirepass`, `REDIS_URL` con credenciales). La aplicación DEBERÍA conectarse a PostgreSQL con un usuario sin privilegios de dueño (lectura y escritura de datos); las migraciones usan otro usuario con permisos sobre el esquema.
10. Los servicios DEBERÍAN correr con `security_opt: ["no-new-privileges:true"]`, `cap_drop: [ALL]` (agregando solo la capacidad que falte) y límites de memoria y CPU.
11. El build de producción del frontend DEBE usar `npm ci` con `package-lock.json` versionado; sin archivo de bloqueo, el build instala versiones distintas a las probadas. Las imágenes construidas DEBERÍAN escanearse (Trivy o equivalente) en CI, bloqueando hallazgos críticos.

---

## 8. Lista de verificación antes de entregar

- [ ] `.env` está en `.gitignore` y existe `.env.example` sin secretos (BP-01).
- [ ] `ALLOWED_HOSTS` y CORS son listas explícitas (BP-02, BP-03).
- [ ] Ninguna variable `VITE_` lleva secretos (BP-01).
- [ ] El login, la recuperación y **cada** API (Django y FastAPI) tienen límite de tasa, con la IP real tomada solo del proxy de confianza (BP-04).
- [ ] Todo endpoint nuevo es privado salvo declaración explícita y figura en el registro y en `endpoints.ts`; Swagger y OpenAPI apagados en producción (BP-05, BP-09).
- [ ] Las cabeceras de seguridad, incluida la CSP, están activas en el backend **y** en el servidor del frontend, y las cookies de sesión/refresh son `HttpOnly` (BP-06).
- [ ] Los archivos subidos se validan en el backend por contenido y tamaño (BP-08).
- [ ] Cada consulta de un registro filtra por el alcance del usuario y los serializadores listan sus campos, sin `__all__` (BP-28).
- [ ] Las llamadas externas verifican el certificado, tienen `timeout` y van a URLs de la configuración (BP-29).
- [ ] Los logs no tienen contraseñas, tokens ni datos personales completos, y los eventos de seguridad quedan en la bitácora (BP-30).
- [ ] No hay rutas absolutas ni URLs fijas (BP-07).
- [ ] No hay consultas dentro de ciclos; los listados tienen un máximo de consultas probado (BP-11).
- [ ] Las escrituras dependientes van en `transaction.atomic()` (BP-12).
- [ ] Lo que no puede repetirse tiene restricción en la base de datos; no hay «consultar y luego crear» (BP-31).
- [ ] No hay errores tragados ni promesas sin manejo; Ruff y ESLint pasan con las reglas de BP-32, sin `any` (BP-32).
- [ ] Las reglas de negocio están solo en el backend; no hay lógica copiada tres veces, números mágicos ni datos de demostración en componentes reales (BP-33).
- [ ] Ningún token está en `localStorage`, `sessionStorage` ni en la URL (BP-18).
- [ ] Los permisos se validan por clave, no por nombre de rol; los roles con privilegios usan doble factor o SSO (BP-19).
- [ ] Un 401 termina en el modal de sesión vencida, sin bucles (BP-20).
- [ ] El login, la recuperación y los recursos ajenos no revelan qué cuentas o registros existen: mismo mensaje, mismo código y mismo tiempo, con pruebas que lo comparan (BP-24).
- [ ] Ninguna consulta SQL se arma con texto, ni hay `dangerouslySetInnerHTML`, `innerHTML`, `eval` o `shell=True` con datos externos; las exportaciones a CSV neutralizan fórmulas (BP-25).
- [ ] Las cargas cancelan la anterior, los botones de confirmar se protegen del doble clic y un error de carga se ve distinto de «sin resultados» (6.12).
- [ ] En desarrollo los puertos están atados a `127.0.0.1`; producción tiene su propio compose, Redis con contraseña y la app sin usuario dueño en PostgreSQL (sección 7).
- [ ] Las pruebas que existen pasan: `pytest`, `npm test`, `npm run typecheck`, y `pruebas/validate_endpoints.py` con la app levantada. La cobertura se informa, no se exige (BP-27).
- [ ] No se escribieron pruebas nuevas que el responsable no pidió; si las pidió, están donde dice BP-17 (BP-27).
- [ ] `pip-audit` y `npm audit --audit-level=high` sin hallazgos altos ni críticos.
- [ ] Dependencias e imágenes en su última versión estable, exacta y compatible; sin propuestas de Dependabot pendientes (BP-26).
- [ ] La interfaz usa tokens y componentes del catálogo, y es accesible por teclado (sección 6).
- [ ] Los formularios de captura usan la etiqueta flotante y los filtros y buscadores no (6.9).
- [ ] Los colores de marca y la tipografía de títulos salen solo de tokens de `variables.css`; ningún componente escribe `#463577` u otro valor de la paleta (6.11).
- [ ] La pantalla responde en menos de 400 ms (o muestra esqueleto), tiene una acción principal, blancos táctiles de 44 px en móvil y errores que dicen cómo corregir (6.10).
- [ ] `README.md` y `docs/` describen el estado actual (BP-16).
- [ ] Ningún archivo tocado supera el límite de líneas de su tipo; si ya lo superaba, se extrajo al menos la parte modificada (BP-23).

---

## 9. Reglas para asistentes de IA

Las reglas operativas para agentes (Claude Code, Cursor, Copilot) están resumidas en [`stack/agent_harness/AGENTS.md`](../stack/agent_harness/AGENTS.md), que `init_project.py` copia a cada proyecto. Ese archivo cita estos códigos BP y no los redefine. La más reciente: el asistente construye componentes, páginas, hooks y endpoints **sin escribir pruebas nuevas**, salvo que el responsable las pida (BP-27); sí corre las que ya existen.
