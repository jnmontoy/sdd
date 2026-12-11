# ADR 0004: El SDD adopta la paleta corporativa Joli y Arvo para títulos

* **Estado**: Aceptado (orden del responsable, 2026-12-11)
* **Fecha**: 2026-12-11
* **Decisores (roles)**: Responsable del proyecto
* **Reemplaza a**: la paleta verde esmeralda anterior de `components/variables.css` y la nota «pendiente de decisión» de `memory/learnings/conventions.md`.

---

## 1. Contexto y problema

`variables.css` usaba un verde esmeralda (`#10b981`) como color de marca, distinto de la identidad de Joli Foods (morado, amarillo, naranja y azul). Pandora ya había llevado la marca a su frontend; los proyectos nuevos del SDD seguían naciendo en verde. La nota de `variables.md` daba además valores desactualizados (morado `#4b3878`, amarillo `#eebf31`).

---

## 2. Decisión

* **Fuente oficial de los valores:** Pandora, `frontend-admin/src/variables.css` (solo lectura).
* **Paleta Joli** en la sección 1 de `variables.css`, como «paleta base» con nombre de la que salen todos los colores:

  | Token | Valor | Uso |
  | :--- | :--- | :--- |
  | `--joli-morado` | `#463577` | Principal (modo Día; rellenos con texto blanco, `--brand-solid`) |
  | `--joli-lavanda` | `#9b87d9` | Marca en modo Noche (el morado no se lee sobre fondo oscuro) |
  | `--joli-morado-noche` | `#16162a` | Texto sobre la lavanda y sobre el amarillo |
  | `--joli-amarillo` / `--joli-amarillo-brillo` | `#e9c20c` / `#fec700` | Acento (`--brand-accent`, advertencias) |
  | `--joli-naranja` | `#d4652c` | Secundario (`--accent-orange`, series de gráficas) |
  | `--joli-azul` | `#67b6d9` | Secundario (`--accent-blue`, series de gráficas) |

  Más las variantes (`--joli-morado-oscuro`, `-profundo`, `-medio`, `--joli-lavanda-claro`, `-fuerte`, `-50` a `-200`, `--joli-indigo-noche`, `--joli-niebla`) y los fondos de Noche de Pandora (`--noche-*`).
* **Contraste:** ambos temas cumplen WCAG AA (4,5:1 texto, 3:1 bordes y foco); la tabla medida está en `components/variables.md` §4 regla 6. Para corregir fallas ya existentes se agregó `--status-error-solid` (rojo `#b91c1c`, 6,5:1 con blanco), y se subió el contraste del borde de los campos y del texto atenuado en Día.
* **Tipografía:** títulos (`h1`–`h3`, `.joli-titulo`) en **Arvo** con `--font-family-heading`, instalada con el paquete `@fontsource/arvo` en versión exacta (sin CDN). El cuerpo sigue con `--font-family`. **Gotham no se usa** (decisión del responsable; requiere licencia).
* **Regla:** normativa 6.11, los componentes usan la marca solo por tokens.

---

## 3. Consecuencias

### Positivas
* Todo proyecto generado nace con la marca, en Día y en Noche, sin tocar componentes.
* Un ajuste futuro de la paleta se hace en un solo archivo.

### Negativas y costos asumidos
* **Dos colores de marca según el tema** (morado en Día, lavanda en Noche): quien diseñe debe usar `--brand-primary` y su pareja `--text-on-brand`, no el morado fijo. El morado sobre la tarjeta de Noche da 1,8:1.
* Los proyectos ya creados con la paleta verde no cambian solos: deben copiar el nuevo `variables.css` y revisar sus colores propios.
* Las plantillas que no entienden CSS (correo) llevan copia de los valores y deben actualizarse a mano si la paleta cambia.
