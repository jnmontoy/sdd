# Protocolo 12: ciclo de vida del software y mejora continua

Fases del ciclo de vida de una aplicación (SDLC, *Software Development Life Cycle*) y cómo usar datos de uso real para decidir qué mejorar.

Las palabras **DEBE / DEBERÍA / PUEDE** siguen la RFC 2119.

> **Estado de implementación**: normativo. El componente [`platform_usage_dashboard.md`](../components/dashboard/platform_usage_dashboard.md) y el modelo [`model/telemetria/`](../model/telemetria/spec_model_telemetria.md) especifican la telemetría de uso; no hay instrumentación lista en `stack/`.

---

## 1. Principio: una aplicación no termina en el primer despliegue

Una aplicación en producción DEBERÍA revisarse periódicamente con datos de uso, porque las necesidades del negocio cambian y el uso real suele diferir de lo que se supuso al diseñarla.

```mermaid
graph TD
    F1[1. Descubrimiento] --> F2[2. Especificación y prototipo]
    F2 --> F3[3. Construcción y pruebas]
    F3 --> F4[4. Despliegue]
    F4 --> F5[5. Operación y telemetría]
    F5 --> F6[6. Análisis de uso y retroalimentación]
    F6 --> F7[7. Planeación de mejoras]
    F7 --> F1
```

---

## 2. Fases

| Fase | Objetivo | Entregables / controles | Referencia |
|---|---|---|---|
| 1. Descubrimiento | Entender el problema operativo sin presuponer la solución. Identificar a todas las áreas afectadas, no solo a quien pide. | Preguntas del paso 0, problema y valor esperado, áreas impactadas. | `SPEC_GUIDE.md` §1.1 |
| 2. Especificación y prototipo | Contratos de datos, modelos y prototipo navegable. | Aprobación de pantallas por usuarios operativos antes de programar el backend. | Protocolo 05, `mock/` |
| 3. Construcción y pruebas | Implementar con el stack del SDD. | BP-01 a BP-25 (normativa 00); pruebas del protocolo 11; validador de endpoints. | Protocolos 00, 11, 14 |
| 4. Despliegue | Poner en producción con riesgo controlado. | Imágenes Docker multi-etapa, migraciones del protocolo 08, puertas de calidad del 06. Liberación gradual (*canary* o *blue/green*) PUEDE usarse si la infraestructura lo permite. | Protocolos 06, 08 |
| 5. Operación | Medir estabilidad. | Sondas de salud, identificador de correlación, SLO. | Protocolo 07 |
| 6. Análisis de uso | Saber qué módulos se usan, cuáles se abandonan y qué confunde. | Telemetría de eventos y micro-encuestas. | §4 |
| 7. Planeación de mejoras | Convertir datos en backlog priorizado. | Priorización RICE. | §5 |

---

## 3. Roles

| Tema | Perfil técnico (desarrollo) | Perfil sénior (líder técnico / arquitectura) |
| :--- | :--- | :--- |
| Monitoreo | Revisa errores 4xx/5xx y endpoints lentos. | Analiza adopción (DAU/MAU: usuarios activos diarios / mensuales) y abandono por módulo. |
| Retroalimentación | Clasifica sugerencias y corrige fricciones reportadas. | Define las preguntas de las encuestas y el plan de mejoras. |
| Mejoras | Optimiza consultas (`select_related`), componentes y rendimiento. | Evalúa costo/beneficio, deuda técnica y coordina con las áreas de negocio. |
| Gobierno del SDD | Usa componentes y protocolos existentes. | Revisa la adopción y propone cambios al SDD con evidencia. |

---

## 4. Telemetría de uso y micro-encuestas

La telemetría de uso y las encuestas tratan datos de personas; por eso:
* DEBEN informarse al usuario (aviso de privacidad) y limitarse a la finalidad de mejorar la aplicación (Ley 1581 de 2012).
* DEBERÍAN analizarse de forma agregada; el identificador del usuario se guarda seudonimizado (p. ej. hash con sal) salvo que se necesite contactar a la persona y ella lo acepte.
* La encuesta DEBE ser opcional y descartable.

Contrato de referencia de una respuesta de encuesta:

```typescript
export interface UserFeedbackSurvey {
  respondentId: string;          // identificador seudonimizado, no el documento ni el correo
  userRole: string;              // rol o perfil, para analizar por tipo de usuario
  module: string;                // módulo desde donde se respondió
  mostUsedFeature: string;       // ej. "Filtros tipo Excel en la tabla de pedidos"
  leastUsedFeature?: string;     // ej. "Visor PDF"
  painPoints: string;            // ej. "La carga de evidencias tarda en redes móviles lentas"
  suggestedImprovement: string;  // ej. "Comprimir fotos antes de subirlas"
  satisfactionScore: 1 | 2 | 3 | 4 | 5;
  submittedAtIso: string;        // ISO 8601 en UTC
}
```

Preguntas sugeridas: "¿Qué función usas más en tu jornada?", "¿Qué proceso te toma demasiado tiempo o te confunde?", "¿Qué necesitarías para trabajar más rápido?".

---

## 5. Priorización RICE

Para ordenar el backlog de mejoras se PUEDE usar RICE (método de Intercom):

$$\text{Puntaje} = \frac{\text{Alcance} \times \text{Impacto} \times \text{Confianza}}{\text{Esfuerzo}}$$

* **Alcance** (*Reach*): usuarios o transacciones afectadas por periodo.
* **Impacto**: escala acordada (p. ej. 0,25 – 3).
* **Confianza**: qué tan seguros estamos de las estimaciones (%).
* **Esfuerzo**: persona-semanas.

RICE ordena, no decide: las mejoras que afectan a varias áreas o tienen riesgo regulatorio se discuten con esas áreas aunque su puntaje sea bajo.

---

## 6. Cadencia sugerida

1. **Revisión mensual** de métricas de uso y errores.
2. **Funcionalidades poco usadas**: lo que tenga uso muy bajo (referencia: < 2 % de los usuarios activos en 90 días) DEBERÍA revisarse para simplificar, rediseñar o retirar. Antes de retirar, confirmar con el área dueña: una función poco usada puede ser crítica (p. ej. un cierre anual).
3. **Capacidad para mejoras**: reservar una parte de cada ciclo (p. ej. 1 de cada 4 sprints o un porcentaje fijo) para usabilidad, rendimiento y deuda técnica.

---

<a id="actualizacion-de-versiones"></a>
## 7. Actualización de versiones del SDD y de los proyectos

Aplica [BP-26](./00_normativa_buenas_practicas_y_auditoria.md): dependencias e imágenes en su última versión estable, exacta y compatible. Decisión y versiones vigentes: [ADR 0002](../memory/adrs/0002_politica_de_versiones_y_actualizacion.md).

**Cuándo.** Cada semana, al llegar las propuestas de Dependabot (`.github/dependabot.yml`: pip, npm y Docker sobre `stack/`); de inmediato ante un aviso de seguridad; y antes de crear un proyecto si el SDD lleva más de un mes sin revisar.

**Dónde mirar (siempre en la fuente, nunca de memoria).**

| Qué | Cómo consultar la última estable |
| :--- | :--- |
| Python (`stack/requirements*.txt`) | `.\.venv\Scripts\python.exe -m pip index versions <paquete>`; compatibilidad en `https://pypi.org/pypi/<paquete>/json` (`requires_python`, clasificadores `Framework :: Django`, `requires_dist`). |
| npm (`stack/package.json`) | `npm view <paquete> version` y `npm view <paquete>@<versión> peerDependencies engines`. |
| Imágenes (`stack/Dockerfile.*`, `stack/docker-compose.yml`) | Etiquetas oficiales en Docker Hub; se resuelve el alias (`stable`, `lts`) a la etiqueta exacta con el mismo *digest*. |
| CDN de maquetas (`*.html`) | `npm view bootstrap version`, `npm view lucide version`; la URL nueva debe responder 200. |

**Cómo actualizar.**
1. Rama propia (`actualizacion-versiones-AAAA-MM`); nunca directo en `main`.
2. Versión exacta (`==`, sin `^` ni `~`, etiqueta de imagen con parche). Nunca beta, RC ni `latest`.
3. Si la última no es compatible con otra pieza, se usa la más reciente compatible y el motivo va como comentario junto a la versión y en el ADR 0002.
4. En versiones mayores se leen las notas de versión y se ajustan las plantillas (`settings_security_template.py`, `asgi_template.py`, `healthcheck.py`, `init_project.py`, Dockerfiles, compose) y los fragmentos de código de los `.md` que usen API retiradas.
5. Se actualiza la fecha «Revisado» de `stack/requirements.txt`.

**Cómo probar (todo debe pasar antes de unir a `main`).**
1. `.\.venv\Scripts\python.exe -m pytest pruebas` en la raíz del SDD.
2. Proyecto de prueba en una carpeta temporal fuera del repo: `.\.venv\Scripts\python.exe stack\init_project.py "Prueba" --destino <temporal>`; en él, `pip check`, `pytest`, `pip-audit` y, en `frontend/`, `npm install` y `npm audit --omit=dev`: 0 hallazgos altos o críticos.
3. Con Docker: `docker compose up -d --build db redis backend celery-worker`; `GET /health/ready` responde 200 y el worker de Celery queda `ready`. Si los puertos 5432/6379 están ocupados por otro proyecto, se usa un archivo de anulación con `ports: !reset []`, sin detener los contenedores ajenos.
4. Se borra la carpeta temporal y se bajan sus contenedores y volúmenes (`docker compose down -v`).

**Qué documentar.** En el commit y en la propuesta: tabla dependencia · versión anterior · versión nueva · nota de compatibilidad; plantillas que cambiaron por API nueva; qué se probó y qué no se pudo verificar. Las decisiones de compatibilidad (quedarse en una versión anterior) van al ADR 0002. Los proyectos ya creados no se actualizan solos: cada uno aplica este mismo procedimiento sobre sus archivos.
