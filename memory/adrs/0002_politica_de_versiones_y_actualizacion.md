# ADR 0002: Versiones exactas, últimas estables y compatibles, con revisión semanal

* **Estado**: Aceptado (política aprobada por el responsable del SDD el 2026-12-11)
* **Fecha**: 2026-12-11
* **Decisores (roles)**: Responsable del SDD, custodia del SDD
* **Reemplaza a**: Ninguno

---

## 1. Contexto y problema

Hasta el 2026-12-11 el SDD fijaba rangos abiertos con techo de versión mayor (`Django>=5.1,<6.0`, `"react": "^19.0.0"`) e imágenes por versión mayor (`python:3.12-slim`, `node:20-alpine`, `postgres:16-alpine`). Dos efectos:

* **Rezago.** Los rangos impedían pasar a versiones mayores ya estables (Django 6, Vite 8, react-router 8, PostgreSQL 19) y cada proyecto nuevo nacía atrasado.
* **Instalaciones no repetibles.** El mismo `requirements.txt` instalaba cosas distintas según el día.

Nadie revisaba el SDD con una cadencia fija, así que el atraso se acumulaba en saltos grandes.

---

## 2. Opciones consideradas

1. **Mantener rangos con techo de versión mayor.**
   * Ventajas: menos trabajo; reciben parches solos.
   * Desventajas: no reciben versiones mayores; la instalación no es repetible; un parche roto entra sin pruebas.
2. **Versiones exactas, actualizadas a mano cuando alguien se acuerde.**
   * Ventajas: instalación repetible.
   * Desventajas: el atraso vuelve; depende de la memoria de una persona.
3. **Versiones exactas + Dependabot semanal + procedimiento con pruebas (elegida).**
   * Ventajas: repetible, al día y con pasos pequeños; cada salto se prueba antes de entrar.
   * Desventajas: propuestas semanales que alguien debe revisar; Dependabot no cubre los CDN.

---

## 3. Decisión

Opción 3, escrita como **BP-26** en la normativa y como procedimiento en el [protocolo 12 §7](../../greenfield/12_protocolo_ciclo_de_vida_sdlc_y_mejora_continua.md#actualizacion-de-versiones). `.github/dependabot.yml` revisa pip, npm, Docker y Compose en `stack/` cada lunes.

### Excepciones de compatibilidad vigentes (revisadas 2026-12-11)

Donde la última versión publicada no es compatible con el resto, se usa la más reciente compatible:

| Pieza | Última publicada | Versión fijada | Motivo | Se revisa cuando |
| :--- | :--- | :--- | :--- | :--- |
| Django | 6.1.4 | **6.0.11** | django-cors-headers 4.9.0, django-redis 7.0.0 y pytest-django 4.14.0 declaran soporte hasta Django 6.0; SimpleJWT 5.5.1 declara hasta 5.2 y su rama principal prueba 6.0, no 6.1. | Esas cuatro librerías publiquen soporte para 6.1. Django 6.0 tiene soporte de seguridad hasta abril de 2027: si no lo publican antes, hay que decidir. |
| TypeScript | 7.0.2 | **6.0.3** | typescript-eslint 8.75.0 exige `typescript <6.1.0`. | typescript-eslint admita TypeScript 7. |
| ESLint y `@eslint/js` | 10.16.0 / 10.0.1 | **9.39.5** | eslint-plugin-jsx-a11y 6.10.2 (la última, de 2024) declara ESLint hasta 9. La revisión de accesibilidad pesa más que el salto de ESLint. | jsx-a11y publique soporte para ESLint 10. |
| Python (imagen) | 3.15.3 | **3.14.11** | Celery 5.7, kombu 5.7, django-cors-headers, pytest-django y weasyprint declaran hasta Python 3.14. | Esas librerías declaren 3.15. |
| Nginx (imagen) | 1.31.7 (*mainline*) | **1.30.6** | Se usa la rama *stable* de Nginx; la *mainline* es la de desarrollo. | Siempre la última de la rama estable. |
| Node (imagen) | 26.15.0 | **26.15.0** | Es la LTS vigente (Node 26 «Lithium»). `engines` del `package.json` exige `^22.22.2 \|\| ^24.15.0 \|\| >=26.0.0` porque jsdom y react-router lo piden. | — |

### Cambios de paquete por versión mayor

* `react-router-dom` → **`react-router`**: react-router 8 retiró `react-router-dom`. Los imports pasan a `'react-router'` (y `RouterProvider` a `'react-router/dom'`).
* `framer-motion` → **`motion`**: es el nombre actual del mismo proyecto; se importa desde `'motion/react'`.
* `celery` → **`celery[redis]`**: kombu 5.7 necesita `packaging` para el transporte Redis, que solo llega con el extra; sin él el worker no arranca.
* **`httpx2`** en `requirements-dev.txt`: Starlette 1.x lo pide para el `TestClient` (con `httpx` da aviso de obsoleto). El código de la aplicación sigue con `httpx`.
* **`@testing-library/dom`** se declara explícito: `@testing-library/jest-dom` 8 y `@testing-library/react` 16 lo piden como dependencia par.
* **PostgreSQL 18+**: la imagen guarda los datos en `/var/lib/postgresql/<versión>/docker`; el volumen se monta en `/var/lib/postgresql`.

---

## 4. Consecuencias

### Positivas
* Todo proyecto nuevo nace con las versiones vigentes y sin vulnerabilidades conocidas (verificado el 2026-12-11 con `pip-audit` y `npm audit`).
* Cada actualización es pequeña y llega probada.

### Negativas y costos asumidos
* Revisar propuestas cada semana (estimado: menos de una hora si se hace a tiempo).
* Los **proyectos ya creados no se actualizan solos**: cada uno debe aplicar el procedimiento a sus archivos. Un salto de versión mayor de PostgreSQL exige migrar los datos (`pg_upgrade` o volcado y restauración); no basta con cambiar la etiqueta.
* Redis 8 se distribuye con licencia triple (RSALv2, SSPLv1 o AGPLv3). Para uso interno no cambia nada; si algún día se ofreciera como servicio a terceros, revisar con el área legal o evaluar Valkey.

### Riesgos
* Dependabot no ve el tarball de SheetJS (`xlsx` desde `cdn.sheetjs.com`) ni las URLs de CDN de las maquetas HTML: se revisan a mano.
* Una librería puede declarar soporte tarde (las de la tabla): fijar la anterior compatible deja de recibir mejoras, pero no parches de seguridad de esa rama.

---

## 5. Cuándo revisar esta decisión

* Si las propuestas semanales se acumulan más de un mes sin revisar: la cadencia no es realista y hay que cambiarla (quincenal, o automatizar más pruebas en CI).
* Cuando cambie alguna de las excepciones de la tabla.

---

## 6. Implicaciones para quien programa (incluidos agentes de IA)

* NO proponer rangos (`>=`, `^`, `~`) ni etiquetas flotantes (`latest`, `lts`) en `stack/`.
* NO subir Django a 6.1, TypeScript a 7, ESLint a 10 ni Python a 3.15 mientras sigan las excepciones de la tabla, salvo que se verifique que ya no aplican y se actualice este ADR.
* Las versiones se consultan en la fuente (`pip index versions`, `npm view`, Docker Hub), nunca de memoria.
