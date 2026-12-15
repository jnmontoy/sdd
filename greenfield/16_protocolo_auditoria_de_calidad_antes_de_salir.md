# Protocolo 16: auditoría de calidad antes de salir

Cómo auditar una aplicación de forma independiente antes de que la usen personas reales (piloto, primer paso a producción o versión mayor), cómo registrar lo encontrado y cómo comprobar que quedó corregido.

Complementa al [protocolo 11](./11_protocolo_pruebas_automaticas_y_testing_e2e.md): el 11 define las pruebas que escribe quien construye; este define la revisión que hace alguien que no construyó. Plantillas: [`../qa_template/`](../qa_template/README.md).

Las palabras **DEBE / DEBERÍA / PUEDE** siguen la RFC 2119.

---

## 1. Problema que resuelve

Las pruebas automáticas confirman lo que el equipo pensó que debía pasar. Quedan por fuera:
1. **Lo que nadie imaginó**: textos peligrosos en un campo, un archivo malformado, doble clic en "Guardar", una exportación que abre fórmulas en Excel.
2. **Lo que depende del rol**: una pantalla que se oculta en el menú pero cuya API responde a cualquiera.
3. **Lo que depende del entorno**: sin señal, con el sistema externo lento o caído, con la sesión vencida a mitad de un formulario.
4. **Lo que está en el código pero no se ve en pantalla**: contraseñas iniciales previsibles, colas que se pierden al reiniciar, registros con datos personales.

**Por qué alguien independiente:** quien construyó prueba con la misma idea con la que programó. Una persona o una sesión de IA nueva, sin la conversación que produjo el código, encuentra lo que el autor da por obvio.

---

## 2. Cuándo se exige y con qué profundidad

La auditoría DEBE hacerse antes de un piloto, del primer paso a producción y de toda versión que cambie permisos, autenticación o integraciones con sistemas externos. La profundidad depende del riesgo, no del tamaño del proyecto.

| Nivel | Cuándo aplica (basta una condición) | Qué incluye |
| :--- | :--- | :--- |
| **A · ligera** | Herramienta interna, un solo rol, sin datos personales, sin dinero, sin integraciones | Inventario, permisos básicos, entradas de los formularios principales, fichas e informe corto |
| **B · estándar** | Varios roles, o datos personales, o cargas de archivos, o exportaciones | Todo lo de A más catálogo completo de casos (§4), suite automática repetible y bitácora de cambios |
| **C · completa** | Dinero, documentos que van a un sistema externo (ERP, facturación), app móvil o trabajo sin conexión, o usuarios fuera de la empresa | Todo lo de B más vigilancia del servidor, auditoría de código (§6) y reprueba por versión (§9) |

Si hay duda entre dos niveles, se toma el mayor. El nivel elegido y su motivo se anotan en el alcance (§3, fase 0).

**Por qué niveles:** una auditoría completa en una herramienta de un solo rol cuesta más de lo que protege y termina sin hacerse. Una ligera en un sistema que mueve dinero deja pasar lo grave.

---

## 3. Fases

| Fase | Qué se hace | Resultado |
| :--- | :--- | :--- |
| 0. Alcance | Documento de referencia (requisitos, roles y funciones), nivel, ambiente, fuera de alcance, criterio de "listo para salir" | `alcance.md` |
| 1. Inventario | Recorrido de todas las pantallas por rol, sin cambiar nada | `inventario.md` |
| 2. Casos | Catálogo de casos por familia (§4), con identificador y estado | `casos-de-prueba.md` |
| 3. Ejecución | Casos a mano y suite automática; cada cambio en la base va a la bitácora | `resultados-*.md`, `bitacora-cambios.md` |
| 4. Vigilancia | Rondas periódicas sobre el servidor mientras se prueba (nivel C) | `monitoreo-servidor.md` |
| 5. Código | Revisión del código por dimensiones (nivel C) | `codigo/` |
| 6. Hallazgos | Una ficha por hallazgo, duplicados unidos por causa | `hallazgos/`, `hallazgos-por-gravedad.md` |
| 7. Informe | Resumen para decidir y entrega consolidada | `informe-ejecutivo.md` |
| 8. Limpieza | Revertir o desactivar lo creado; anotar lo que no se pudo | `bitacora-cambios.md` (cierre) |
| 9. Reprueba | Volver a probar cada hallazgo en la versión corregida | `reprueba-<version>.md` |

Fuera de alcance DEBE quedar escrito. Un módulo en desarrollo no se evalúa, y una ficha no puede sostenerse solo con ejemplos de ese módulo.

---

## 4. Catálogo de casos por familia

Cada caso tiene un identificador (`A01`, `B07`…), qué se prueba, con qué rol, resultado esperado y estado (pendiente, pasó, falló, bloqueado, no aplica).

| Familia | Qué cubre | Ejemplos |
| :--- | :--- | :--- |
| **A · Permisos** | Matriz rol × acción, por pantalla **y por API** | Un rol sin permiso llama la API directamente; un jefe actúa sobre personas fuera de su equipo |
| **B · Flujos completos** | Procesos de punta a punta, incluido el sistema externo | Crear, aprobar y enviar un documento; rechazarlo y reintentarlo |
| **C · Reglas de negocio** | Lo que el documento de referencia dice que debe cumplirse | Una sola visita abierta a la vez; topes, fechas válidas, festivos |
| **D · Fallas y sin conexión** | Sin señal, sistema externo lento o caído, reinicio del servidor | Documento creado sin señal que se envía al volver; cola que sobrevive a un reinicio |
| **E · Sesión y operación** | Vencimiento, cierre, varias pestañas, tiempos de carga | Sesión vencida a mitad de un formulario; pantalla que tarda más del umbral |
| **F · Diseño y datos** | Textos, estados vacíos, consistencia de cifras entre pantallas | El total de una pantalla no coincide con el detalle |
| **G · Entradas y saneamiento** | Cada campo: longitud, HTML y script, inyección en buscadores y filtros, unicode, números y fechas fuera de rango, archivos raros, doble envío, manipulación por API | `<script>` en un nombre; Excel vacío o malformado; SVG con código |
| **H · Exportaciones** | Cada descarga: fórmulas peligrosas, datos personales, totales | Una celda que empieza por `=` se ejecuta al abrir |

En nivel A basta con A, B y G sobre las pantallas principales.

---

## 5. Reglas de seguridad de la auditoría (DEBE)

1. **Solo en ambiente de pruebas.** Nunca contra producción ni contra el sistema externo real. Si un flujo exige el sistema externo, se usa su ambiente de pruebas o el caso queda bloqueado.
2. **Cuentas de prueba por rol con prefijo** (`QA-AAMM` más el rol). Todo lo que la auditoría crea lleva ese prefijo para encontrarlo y limpiarlo.
3. **Ninguna contraseña en archivos.** Las sesiones se usan ya iniciadas o desde un archivo de sesión temporal fuera del repositorio, que se borra al terminar.
4. **Trazas y reportes de herramientas guardan la sesión.** Se borran o se desactivan antes de compartir la carpeta.
5. **Acciones prohibidas para la suite:** borrados masivos, vaciar historiales o registros, sincronizar con el sistema externo, revertir versiones y aprobar o rechazar documentos de personas reales. Si un parámetro de configuración acepta un valor inválido, se restaura el original de inmediato.
6. **Toda escritura va a la bitácora** con lo revertido y lo que no se pudo revertir.
7. **La carpeta se marca "Confidencial – uso interno"** si contiene datos de clientes, precios o fotos con datos personales, y no se comparte fuera del equipo auditor y del equipo del sistema.

**Por qué:** una auditoría que deja datos basura, publica una sesión o dispara un envío real causa el daño que buscaba prevenir.

---

## 6. Auditoría de código (nivel C)

Se revisa el código por dimensiones, cada una con su prefijo de hallazgo:

| Prefijo | Dimensión |
| :--- | :--- |
| `AUT` | Autenticación, contraseñas iniciales, bloqueo por intentos, toma de cuentas |
| `BD` | Consultas, conexiones, cargas masivas, consultas repetidas |
| `INT` | Integraciones: duplicados, colas, reintentos, orden de envío |
| `SEG` | Registros con datos personales, límites de tamaño, archivos malformados |
| `ROB` | Reglas que se pueden saltar, dependencias caídas, límites de uso |
| `INF` | Respaldos, rotación de registros, reinicios |
| `FE` | Sesión en el navegador, datos sin cifrar en el celular, actualizaciones |
| `MAN` | Mantenibilidad: acciones sin confirmación con el sistema externo, código duplicado |

Cada hallazgo de código DEBERÍA intentar comprobarse en el ambiente de pruebas. Si no se puede, queda como sospecha (§7).

---

## 7. Clasificación de cada hallazgo

**Gravedad**

| Gravedad | Criterio |
| :--- | :--- |
| Crítica | Permite tomar cuentas, ver o cambiar datos ajenos, o pierde o duplica dinero o documentos |
| Alta | Rompe un flujo principal o expone datos personales a quien no debe verlos |
| Media | Falla con un rodeo posible, o es un riesgo que exige una condición poco común |
| Baja | Texto, diseño o detalle que no cambia el resultado |

**Certeza.** Cada ficha DEBE decir cuál de estas tres es:
- **Hecho comprobado**: se reprodujo, hay pasos y evidencia.
- **Estimación**: el hecho está comprobado pero su impacto o volumen se calcula.
- **Sospecha**: se ve en el código o en un indicio, pero no se pudo reproducir.

**Bloquea la salida:** sí o no, con el motivo. Toda crítica bloquea, salvo que el responsable del sistema la acepte por escrito.

**Por qué separar certeza y gravedad:** una sospecha grave y un hecho grave piden decisiones distintas. Mezclarlas lleva a frenar sin evidencia o a soltar con un riesgo real.

---

## 8. Informe y entrega

1. **Informe ejecutivo** de dos páginas como máximo: qué se probó, resultado por familia, hallazgos que bloquean y recomendación (salir, salir con condiciones o no salir).
2. **Tabla por gravedad** con todas las fichas, duplicados y si bloquean.
3. **Anexos técnicos** para el equipo que corrige.
4. **Entrega consolidada:** se entrega una sola vez, al final, no hallazgo por hallazgo. Cada hallazgo pasa a una tarea con responsable en la herramienta de seguimiento del proyecto, con un solo aviso índice.
5. El informe dice qué quedó **fuera de alcance** y qué casos quedaron **bloqueados**, con su motivo.

---

## 9. Reprueba por versión (nivel C; DEBERÍA en B)

1. Cada versión corregida se prueba en el mismo ambiente, o en una copia local que lo reproduzca, siguiendo una guía escrita de cómo levantarla y sembrar datos.
2. Se llena un cuadro hallazgo × versión con uno de estos estados: **corregido**, **parcial**, **sigue**, **no reproducible**.
3. Un hallazgo se cierra solo con reprueba. "Ya quedó" del equipo que corrige no lo cierra.
4. La suite automática de la auditoría se conserva y se vuelve a correr en cada versión.

---

## 10. Relación con otros protocolos

- **[11](./11_protocolo_pruebas_automaticas_y_testing_e2e.md):** la puerta "E2E de humo" no reemplaza esta auditoría. Se agrega la puerta: **sin hallazgos críticos abiertos** antes del paso a producción (niveles B y C).
- **[14](./14_protocolo_cambios_atomicos_y_especificaciones_vivas.md):** cada corrección de un hallazgo es un cambio con su propia evidencia.
- **[10](./10_protocolo_incidentes_sre_y_postmortem.md):** un hallazgo crítico encontrado ya en producción se trata como incidente.
- **[15](./15_protocolo_memoria_persistente_y_aprendizaje_agentes.md):** los patrones repetidos se pasan a `memory/learnings/` para que no vuelvan a aparecer.

---

## 11. Lista de verificación

* [ ] Nivel elegido y motivo escritos en `alcance.md`.
* [ ] Fuera de alcance escrito.
* [ ] Cuentas de prueba por rol con prefijo; ninguna contraseña en la carpeta.
* [ ] Inventario completo por rol.
* [ ] Catálogo de casos con estado final de cada uno.
* [ ] Permisos probados por API, no solo por pantalla.
* [ ] Cada ficha con gravedad, certeza, pasos, esperado, obtenido y evidencia.
* [ ] Bitácora de cambios cerrada: limpiado o pendiente con motivo.
* [ ] Trazas y archivos de sesión borrados.
* [ ] Informe ejecutivo con recomendación y casos bloqueados.
* [ ] Hallazgos convertidos en tareas con responsable.
* [ ] Reprueba programada para la versión corregida.
