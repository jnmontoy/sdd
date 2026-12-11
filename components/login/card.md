# Componente: Cards y Contenedores de Login (`UI-COMP-LOGIN-CARD`)
## Ubicación SDD: `.sdd/components/login/card.md`

Este documento detalla las estructuras de contenedor autorizadas para la página de login utilizando **CSS puro**, implementando efectos de vidrio esmerilado (*Frosted Glass*) sin depender de librerías externas.

---

## 1. Estructura Canónica: Centered Glass Card

Contenedor flotante centralizado en la pantalla con efecto `backdrop-filter: blur()`, acento superior en el color de marca y sombras volumétricas.

> El centrado es una excepción explícita a la regla de layout horizontal ([`layout_rules.md`](../layout/layout_rules.md)): solo aplica a la tarjeta de inicio de sesión y a los modales.

### 1.1. Estructura HTML / JSX
```html
<main class="joli-login-viewport">
  <!-- Halos de luz de fondo generados con gradientes radiales -->
  <div class="joli-login-orb joli-login-orb-top" aria-hidden="true"></div>
  <div class="joli-login-orb joli-login-orb-bottom" aria-hidden="true"></div>

  <!-- Tarjeta Glassmorphic Centrada -->
  <section class="joli-login-card" aria-label="Formulario de inicio de sesión">
    <div class="joli-login-card-inner">
      <!-- Slot de contenido (Logo, Formulario, Botones) -->
    </div>
  </section>
</main>
```

### 1.2. Hoja de Estilos en CSS Puro (`card_centered.css`)
```css
/* ==========================================================================
   ESTRUCTURA: CENTERED GLASS CARD (CSS PURO)
   ========================================================================== */

.joli-login-viewport {
  position: relative;
  min-height: 100vh;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--bg-viewport);
  padding: 1.5rem;
  box-sizing: border-box;
  overflow: hidden;
}

/* Halos decorativos en segundo plano */
.joli-login-orb {
  position: absolute;
  border-radius: var(--radius-full);
  filter: blur(100px);
  pointer-events: none;
}

.joli-login-orb-top {
  width: 420px;
  height: 420px;
  background: radial-gradient(circle, var(--orb-color-primary) 0%, transparent 70%);
  top: -10%;
  right: -5%;
}

.joli-login-orb-bottom {
  width: 380px;
  height: 380px;
  background: radial-gradient(circle, var(--orb-color-secondary) 0%, transparent 70%);
  bottom: -10%;
  left: -5%;
}

/* Contenedor Glassmorphic */
.joli-login-card {
  position: relative;
  z-index: var(--z-card);
  width: 100%;
  max-width: 440px;
  background-color: var(--glass-bg);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border);
  border-top: 1px solid var(--border-card-accent);
  border-radius: var(--radius-2xl);
  box-shadow: var(--glass-shadow);
  color: var(--text-primary);
  transition: border-color 0.3s ease, box-shadow 0.3s ease;
  box-sizing: border-box;
}

.joli-login-card:hover {
  border-top-color: var(--brand-primary-light);
}

.joli-login-card-inner {
  padding: 2.5rem 2rem;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
}

/* Adaptabilidad para pantallas móviles pequeñas */
@media (max-width: 480px) {
  .joli-login-viewport {
    padding: 1rem;
  }
  
  .joli-login-card-inner {
    padding: 2rem 1.25rem;
  }
}
```

---

## 2. Estructura Alternativa: Split-Screen Hero Card

Utilizada en pantallas panorámicas dividiendo la interfaz en un panel artístico institucional (50%) y el panel de autenticación (50%).

### 2.1. Estructura HTML / JSX
```html
<main class="joli-login-split-root">
  <!-- Panel de Marca (Solo visible en pantallas de más de 1024px) -->
  <aside class="joli-login-split-hero" aria-label="Presentación de la plataforma">
    <div class="joli-login-split-hero-overlay" aria-hidden="true"></div>
    <div class="joli-login-split-hero-content">
      <span class="joli-login-split-tag">Ecosistema Digital</span>
      <h2 class="joli-login-split-title">Innovación y Seguridad Corporativa</h2>
      <p class="joli-login-split-desc">Plataforma centralizada de autenticación y servicios institucionales.</p>
    </div>
  </aside>

  <!-- Panel de Formulario -->
  <section class="joli-login-split-form-panel">
    <div class="joli-login-split-form-container">
      <!-- Slot de formulario -->
    </div>
  </section>
</main>
```

### 2.2. Hoja de Estilos en CSS Puro (`card_split.css`)
```css
/* ==========================================================================
   ESTRUCTURA: SPLIT-SCREEN HERO (CSS PURO)
   ========================================================================== */

.joli-login-split-root {
  display: flex;
  min-height: 100vh;
  width: 100%;
  background-color: var(--bg-viewport);
  box-sizing: border-box;
}

.joli-login-split-hero {
  display: none;
  flex: 1;
  position: relative;
  /* Panel de marca: tonos derivados de los tokens para respetar el tema activo */
  background: linear-gradient(135deg, color-mix(in srgb, var(--brand-primary) 30%, var(--bg-viewport)) 0%, var(--bg-viewport) 100%);
  align-items: flex-end;
  padding: 4rem;
  overflow: hidden;
  box-sizing: border-box;
}

@media (min-width: 1024px) {
  .joli-login-split-hero {
    display: flex;
  }
}

.joli-login-split-hero-overlay {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at 30% 30%, var(--orb-color-primary), transparent 60%);
  pointer-events: none;
}

.joli-login-split-hero-content {
  position: relative;
  z-index: 2;
  max-width: 480px;
}

.joli-login-split-tag {
  display: inline-block;
  padding: 0.35rem 0.85rem;
  background-color: var(--status-success-bg);
  border: 1px solid var(--border-card-accent);
  border-radius: var(--radius-full);
  color: var(--brand-primary);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 1.25rem;
}

.joli-login-split-title {
  color: var(--text-primary);
  font-size: var(--font-size-4xl);
  font-weight: 800;
  line-height: 1.2;
  margin: 0 0 1rem 0;
}

.joli-login-split-desc {
  color: var(--text-secondary);
  font-size: var(--font-size-base);
  line-height: 1.6;
  margin: 0;
}

.joli-login-split-form-panel {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2rem;
  box-sizing: border-box;
}

.joli-login-split-form-container {
  width: 100%;
  max-width: 420px;
}
```
