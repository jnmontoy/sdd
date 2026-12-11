# Componente UI: Tarjetas de Indicadores KPI (KPI Cards)
## SDD Joli Foods — Spec-Driven Development

> **Origen:** patrón tomado de bi (módulo cartera). Aquí se describe de forma genérica.

Las **KPI Cards** (tarjetas de indicador clave) muestran indicadores operativos, financieros y de desempeño. Admiten **KPIs clicables** que funcionan como **filtros rápidos de la tabla asociada**, estados de carga con esqueleto (*skeleton*: silueta animada mientras llegan los datos), badge de filtro activo y cajas de icono por color. Los colores salen de [`variables.css`](../variables.css), por lo que funcionan en Modo Noche y Modo Día.

---

## 1. Características técnicas

1. **KPI clicable como filtro (`clickable-kpi-card`)**
   - Al activarlo (clic, `Enter` o `Espacio`) se activa o desactiva un filtro de la tabla asociada (ej. *"Ver solo registros con mora"* o *"Ver solo usuarios inactivos"*).
   - Un KPI clicable DEBE renderizarse como `<button>` con `aria-pressed` para que funcione con teclado y lector de pantalla.
   - Muestra el badge `joli-kpi-filter-badge` con el texto `FILTRO ACTIVO` y resalta borde y fondo.
2. **Cajas de icono por color (`joli-kpi-icon-box`)**:
   - `.icon-blue`: total general.
   - `.icon-amber`: vencimientos / advertencias.
   - `.icon-pink`: crítico (mora, bloqueados, errores).
   - `.icon-emerald`: completados, saludables.
   - `.icon-cyan`: en tránsito, en proceso.
   - `.icon-indigo`: categoría adicional.
   - El color NO DEBE ser el único portador del significado: la etiqueta del KPI debe decir qué mide.
3. **Estado esqueleto (`is-skeleton`)**: renderiza siluetas animadas (`joli-skeleton-bone`) mientras el backend responde, con `aria-busy="true"`.

---

## 2. Código React + TypeScript (`KPICards.tsx`)

```tsx
import React from 'react';

export type KPIIconColor = 'icon-blue' | 'icon-amber' | 'icon-pink' | 'icon-emerald' | 'icon-cyan' | 'icon-indigo';

export interface KPICardItem {
  id: string;
  label: string;
  value: string | number;
  subtext?: string;
  icon: React.ReactNode;
  iconColorClass: KPIIconColor;
  isClickable?: boolean;
  isActiveFilter?: boolean;
  onClick?: () => void;
}

export interface KPIRowProps {
  items: KPICardItem[];
  loading?: boolean;
  skeletonCount?: number;
}

const KPICardContent: React.FC<{ kpi: KPICardItem }> = ({ kpi }) => (
  <>
    <div className="joli-kpi-content">
      <div className="joli-kpi-label-row">
        <span className="joli-kpi-label">{kpi.label}</span>
        {kpi.isActiveFilter && <span className="joli-kpi-filter-badge">FILTRO ACTIVO</span>}
      </div>
      <div className="joli-kpi-value">{kpi.value}</div>
      {kpi.subtext && <span className="joli-kpi-subtext">{kpi.subtext}</span>}
    </div>
    <div className={`joli-kpi-icon-box ${kpi.iconColorClass}`} aria-hidden="true">
      {kpi.icon}
    </div>
  </>
);

export const KPIRow: React.FC<KPIRowProps> = ({ items, loading = false, skeletonCount = 4 }) => {
  if (loading) {
    return (
      <div className="joli-kpi-row" aria-busy="true" aria-label="Cargando indicadores">
        {Array.from({ length: skeletonCount }, (_, idx) => (
          <div key={`skeleton-${idx}`} className="joli-kpi-card is-skeleton">
            <div className="joli-kpi-content w-100">
              <div className="joli-skeleton-bone skeleton-title" />
              <div className="joli-skeleton-bone skeleton-value" />
              <div className="joli-skeleton-bone skeleton-sub" />
            </div>
            <div className="joli-skeleton-bone skeleton-icon" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className="joli-kpi-row">
      {items.map((kpi) =>
        kpi.isClickable ? (
          // KPI interactivo: <button> nativo => foco, Enter y Espacio sin código extra.
          <button
            key={kpi.id}
            type="button"
            className={`joli-kpi-card clickable-kpi-card ${kpi.isActiveFilter ? 'active-filter' : ''}`}
            onClick={kpi.onClick}
            aria-pressed={Boolean(kpi.isActiveFilter)}
            title={kpi.isActiveFilter ? 'Quitar filtro' : `Filtrar la tabla por: ${kpi.label}`}
          >
            <KPICardContent kpi={kpi} />
          </button>
        ) : (
          <div key={kpi.id} className="joli-kpi-card">
            <KPICardContent kpi={kpi} />
          </div>
        )
      )}
    </div>
  );
};
```

---

## 3. Estilos CSS del componente

Los estilos consumen solo tokens de `variables.css`. Los fondos translúcidos se derivan con `color-mix()` en lugar de quemar `rgba()`.

```css
/* UNA SOLA FILA SIEMPRE: las tarjetas se reparten el ancho y se compactan, nunca saltan a una segunda fila.
   En pantallas angostas la fila se desplaza de lado. Cifras con clamp() para que encojan sin cortarse. */
.joli-kpi-row {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
  gap: var(--space-4);
  margin-bottom: var(--space-5);
}

@media (max-width: 1200px) {
  .joli-kpi-row { gap: var(--space-3); }
  .joli-kpi-row .joli-kpi-card { padding: var(--space-3) var(--space-3); }
}

@media (max-width: 768px) {
  .joli-kpi-row {
    grid-auto-columns: minmax(10rem, 1fr);
    overflow-x: auto;
    scroll-snap-type: x proximity;
  }
}

/* TARJETA KPI */
.joli-kpi-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  text-align: left;
  font: inherit;
  color: inherit;
  background-color: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-xl);
  padding: 1rem 1.25rem;
  box-shadow: var(--shadow-card);
  min-width: 0;
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
}

/* Sin transform: ninguna tarjeta se mueve al pasar el mouse (regla en card/corporate_card.md) */
.joli-kpi-card:hover {
  border-color: var(--border-strong);
  box-shadow: var(--shadow-popover);
}

/* KPI CLICABLE */
.joli-kpi-card.clickable-kpi-card {
  cursor: pointer;
  position: relative;
}

.joli-kpi-card.clickable-kpi-card:hover {
  border-color: var(--brand-primary);
  box-shadow: 0 6px 20px color-mix(in srgb, var(--brand-primary) 20%, transparent);
}

.joli-kpi-card.clickable-kpi-card:focus-visible {
  outline: none;
  box-shadow: var(--shadow-input-focus);
  border-color: var(--border-focus);
}

.joli-kpi-card.clickable-kpi-card.active-filter {
  border-color: var(--brand-primary);
  background: color-mix(in srgb, var(--brand-primary) 8%, var(--bg-card));
  box-shadow: 0 0 16px var(--brand-glow);
}

.joli-kpi-label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.joli-kpi-filter-badge {
  font-size: 9px;
  font-weight: var(--font-weight-extrabold);
  padding: 1px 6px;
  border-radius: var(--radius-sm);
  background: var(--status-success-bg);
  color: var(--status-success);
  border: 1px solid color-mix(in srgb, var(--status-success) 40%, transparent);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  animation: pulseFilter 2s infinite;
}

@keyframes pulseFilter {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}

@media (prefers-reduced-motion: reduce) {
  .joli-kpi-filter-badge, .joli-skeleton-bone { animation: none; }
}

.joli-kpi-content {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
}

.joli-kpi-label {
  font-size: var(--font-size-2xs);
  font-weight: var(--font-weight-bold);
  letter-spacing: 0.05em;
  color: var(--text-muted);
  text-transform: uppercase;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.joli-kpi-value {
  font-size: var(--font-size-2xl);
  font-weight: var(--font-weight-extrabold);
  color: var(--text-primary);
  line-height: var(--line-height-tight);
  margin: 0.2rem 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.joli-kpi-subtext {
  font-size: var(--font-size-2xs);
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* CAJA DE ICONO */
.joli-kpi-icon-box {
  --kpi-accent: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border-radius: var(--radius-lg);
  color: var(--kpi-accent);
  background: color-mix(in srgb, var(--kpi-accent) 8%, transparent);
  border: 1px solid color-mix(in srgb, var(--kpi-accent) 25%, transparent);
  flex-shrink: 0;
  margin-left: 0.5rem;
}

.joli-kpi-icon-box.icon-blue    { --kpi-accent: var(--accent-blue); }
.joli-kpi-icon-box.icon-amber   { --kpi-accent: var(--status-warning); }
.joli-kpi-icon-box.icon-pink    { --kpi-accent: var(--status-error); }
.joli-kpi-icon-box.icon-emerald { --kpi-accent: var(--status-success); }
.joli-kpi-icon-box.icon-cyan    { --kpi-accent: var(--accent-cyan); }
.joli-kpi-icon-box.icon-indigo  { --kpi-accent: var(--accent-indigo); }

/* ESQUELETOS DE CARGA */
.joli-kpi-card.is-skeleton {
  pointer-events: none;
}

.joli-skeleton-bone {
  background: linear-gradient(90deg, var(--border-subtle) 25%, var(--bg-hover) 50%, var(--border-subtle) 75%);
  background-size: 200% 100%;
  animation: joliSkeletonLoading 1.5s infinite;
  border-radius: var(--radius-sm);
}

.skeleton-title { width: 60%; height: 10px; margin-bottom: 8px; }
.skeleton-value { width: 80%; height: 24px; margin-bottom: 6px; }
.skeleton-sub { width: 45%; height: 10px; }
.skeleton-icon { width: 44px; height: 44px; border-radius: var(--radius-lg); flex-shrink: 0; }

@keyframes joliSkeletonLoading {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
```

> `--kpi-accent` es una variable local del componente (no un color nuevo): solo apunta a un token de `variables.css` según la clase.

---

## 4. Tarjetas a la medida de cada persona (solo panel, 10-dic-2026)

Cada persona acomoda a su gusto las tarjetas del panel: las mueve de sitio y cambia su tamaño. Aplica a **toda fila de
KPI encima de una tabla** (`KPIRow`, 20 pantallas) y a **toda tarjeta de los Resúmenes** (`TarjetaGrafica` dentro de
`RejillaTablero`: Resumen de pedidos, de Cartera y de metas). La APK no cambia.

### 4.1 Mover con clic sostenido (sin chocar con el filtro)

Los KPI son además filtros, así que mover y filtrar se distinguen por el tiempo que se sostiene el clic:

| Gesto | Resultado |
|---|---|
| Clic corto | Aplica el filtro del KPI, como siempre |
| Clic sostenido 450 ms (`ESPERA_MOVER_MS`) sin mover el puntero más de 10 px (`TOLERANCIA_PX`) | La tarjeta se levanta y se puede mover |
| Mover el puntero más de 10 px antes de los 450 ms | Nada: no era un clic sostenido |
| Escape mientras se mueve | Cancela y deja el orden como estaba |

- **Mientras se mueve**, la tarjeta sigue al puntero semitransparente (opacidad 0,55), por encima de las demás, con
  borde y sombra en `--brand-primary`. Al pasar sobre otra tarjeta le toma el lugar; al soltar queda ahí.
- **El clic que llega al soltar se descarta** (captura en `window`), para que mover un KPI no aplique su filtro.
- **Solo con mouse o lápiz:** en pantalla táctil el toque sostenido sigue siendo para desplazarse.
- El orden visual se aplica con `order` de CSS, sin volver a montar las tarjetas.

### 4.2 Cambiar el tamaño

**KPI (solo horizontal):**
- Asa en el borde derecho: reparte el ancho con la tarjeta vecina (pesos `fr` entre `PESO_MIN` 0,35 y `PESO_MAX` 4);
  las demás no cambian. Siguen todas en una sola fila.
- El alto no se cambia (se quitó el asa vertical: las filas de KPI deben quedar parejas).
- Doble clic en el asa: todos los anchos iguales.

**Tarjetas del Resumen (rejilla):**
- Tres asas: borde derecho (columnas, 1 a 4 = `COLUMNAS_MAX`, nunca más de las que caben en pantalla), borde inferior
  (filas, 1 a 3 = `FILAS_MAX`) y esquina (ambas).
- Mientras se arrastra, la tarjeta toma el tamaño del puntero en vivo, semitransparente y encima de las demás; al
  soltar se ajusta a columnas y filas enteras (`data-col` / `data-fila`).
- Doble clic en un asa: tamaño de fábrica de esa tarjeta (`ancho` de `TarjetaGrafica`).

Las asas solo se ven al pasar el mouse y no aplican el filtro.

### 4.3 Volver a la vista original

En la barra de cada Resumen (`BarraDashboard`), **a la derecha** (los filtros de mes quedan a la izquierda), el botón
**«Vista original»** (`RotateCcw`, `btn btn--secondary`, alto 36 px) devuelve el orden y el tamaño de fábrica de las
tarjetas **y** de los KPI de ese Resumen. Busca dentro del Resumen todo lo que tenga `data-disposicion`, borra lo guardado
(`restablecerDisposicion(clave)`) y avisa con el evento `pandora-disposicion-restablecida` para que cada fila o rejilla
se redibuje sin recargar la página.

### 4.4 Dónde se guarda

En el navegador (localStorage), por fila o rejilla:

| Qué | Clave |
|---|---|
| Fila de KPI | `pandora_kpi_<ids de los KPI>` (o la `clave` que reciba `KPIRow`) |
| Rejilla del Resumen | `pandora_resumen_<bandeja>` |

Se guarda `{ orden?, pesos?, tam? }`. Al leerlo se ignoran ids que ya no existen y se agregan al final los nuevos, así que
un KPI nuevo no rompe la disposición guardada. No viaja entre equipos ni navegadores: es una preferencia de pantalla, no
de la cuenta.

### 4.5 Dónde está el código

| Archivo (`frontend-admin/src/components/ui/personalizacion/`) | Qué hace |
|---|---|
| `disposicion.ts` | Tipos, límites, ordenar por preferencia, mover, repartir pesos, leer/guardar y restablecer |
| `arrastre.ts` | Seguir el puntero, tarjeta fantasma, tarjeta bajo el puntero, descartar el clic al soltar, `restablecerDentro` |
| `useMoverConClicSostenido.ts` | Clic sostenido → mover; clic corto → filtro; Escape |
| `useDisposicion.ts` | Estado guardado por clave; escucha «Vista original» |
| `useFilaKpi.ts` | Fila de KPI: orden y anchos |
| `RejillaTablero.tsx`, `contextoRejilla.ts` | Rejilla del Resumen y `useCeldaTablero(id, anchoDefecto)` para cada tarjeta |
| `AsaTamano.tsx` | Asas `ancho`, `derecha`, `abajo` y `esquina` |
| `disposicion.test.ts` | Pruebas de la lógica pura |

Estilos en `styles/tarjetas-a-la-medida.css`. Regla que se mantiene: **ninguna tarjeta lleva borde izquierdo de color**
(el resaltado al mover es borde completo y sombra).
