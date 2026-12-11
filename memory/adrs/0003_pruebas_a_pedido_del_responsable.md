# ADR 0003: Las pruebas se escriben cuando el responsable las pide

* **Estado**: Aceptado (orden del responsable, 2026-12-11)
* **Fecha**: 2026-12-11
* **Decisores (roles)**: Responsable del proyecto
* **Reemplaza a**: Ninguno. Modifica la parte del protocolo 11 que exigía pruebas en componentes con lógica y 80 % de cobertura de lo cambiado.

---

## 1. Contexto y problema

El SDD pedía pruebas para los componentes con lógica y bloqueaba la integración si lo cambiado no llegaba al 80 % de cobertura (`diff-cover --fail-under=80`). Los asistentes de IA escribían pruebas por iniciativa propia en cada cambio. El responsable quiere decidir él cuándo se invierte tiempo en pruebas.

---

## 2. Opciones consideradas

1. **Pruebas obligatorias en todo componente, con barrera automática.** Más protección, pero cada entrega cuesta más, también en módulos que aún cambian mucho. Fue la primera lectura de la orden y se descartó porque no era lo que pidió el responsable.
2. **Mantener lo anterior (pruebas en lo que tiene lógica, 80 % de lo cambiado).** La cobertura bloquea entregas que el responsable no considera prioritarias.
3. **Pruebas a pedido del responsable (elegida).** Se construye sin pruebas nuevas; las existentes deben pasar; la cobertura solo se informa.

---

## 3. Decisión

Opción 3, escrita como **BP-27** en la normativa, en el protocolo 11, en la plantilla `changes_template/tasks.md` y en el `AGENTS.md` y `.cursorrules` que el generador copia a cada proyecto.

Se mantiene obligatorio: que las pruebas existentes pasen, `tsc`, `eslint`, `ruff` y `makemigrations --check --dry-run`. El generador no instala ningún gancho ni barrera que exija pruebas nuevas, y el script `npm test` usa `vitest run --passWithNoTests` para no fallar cuando un proyecto aún no tiene pruebas de frontend.

---

## 4. Consecuencias

### Positivas
* Entregas más cortas; el tiempo de pruebas se dedica donde el responsable lo decide.

### Negativas y costos asumidos
* **Lo que no tiene prueba no avisa cuando se rompe**: el error lo descubre un usuario, no el equipo antes de desplegar.
* Las pruebas escritas después cuestan más: el código no se pensó para probarse y quien lo escribió ya no recuerda los casos borde.

### Riesgos
* **Seguridad:** BP-24 (anti-enumeración) exigía pruebas de contrato del login; ahora son las primeras *recomendadas* cuando se pidan pruebas. Sin ellas, un cambio puede volver a revelar qué cuentas existen sin que nada lo detecte. Lo mismo con permisos (BP-19) y transacciones (BP-12).
* Los asistentes deben avisar cuando un cambio toca algo riesgoso y ofrecer la prueba; si el aviso se vuelve rutina, se ignora.

---

## 5. Cuándo revisar esta decisión

* Ante el primer error en producción que una prueba habría detectado (registrarlo en `memory/learnings/bug_lessons.md`).
* Cuando un módulo se estabilice o pase a ser crítico para la operación: buen momento para pedir sus pruebas.

---

## 6. Implicaciones para quien programa (incluidos agentes de IA)

* NO escribir pruebas nuevas ni tareas de prueba sin pedido del responsable.
* NO borrar, saltar ni marcar `skip` una prueba existente para que un cambio pase.
* NO proponer ganchos de pre-commit ni CI que exijan pruebas por componente o cobertura mínima.
