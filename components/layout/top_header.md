# Especificación UI: Barra superior (`TopHeader`)
## Ubicación SDD: `sdd/components/layout/top_header.md`

La **barra superior** (*top header*) es la cabecera fija de todas las vistas autenticadas. Contiene la marca, el título de la página, las acciones rápidas (descarga de la app, tema Noche/Día, notificaciones) y el menú del perfil. Usa los tokens de [`variables.css`](../variables.css).

Tiene dos variantes:

| Variante | Cuándo | Sección |
| :--- | :--- | :--- |
| **A. Con barra lateral** | La app tiene [barra lateral](./sidebar.md) (más de 6 destinos de primer nivel o pedido explícito). Es la del panel administrativo de Pandora. | §1 a §8 |
| **B. Sin barra lateral** | Apps con pocos módulos: la barra ocupa todo el ancho y no hay menú lateral. | §9 |

**Origen:** panel administrativo de Pandora (`frontend-admin/src/components/layout/`): `TopHeader.tsx` (contenedor y estado del menú), `TopHeaderPartes.tsx` (marca, acciones rápidas, botón y menú del perfil, control de tamaño del texto), `NotificacionesPopover.tsx`, `DescargaApkBoton.tsx`; estilos en `styles/top-header.css`, reglas de celular en `styles/modal-base.css` (≤ 768 px) y `styles/movil-ventas.css` (≤ 640 px), animación de entrada y salida en `styles/transicion-panel.css`. Se ensambla en `components/home/HomeViewContenido.tsx` (`EncabezadoHome`).

> **Convención:** «DEBE» es obligatorio para cumplir el patrón; «DEBERÍA» es recomendado y se puede desviar con pedido explícito del usuario o una decisión registrada (ADR).

---

## Reglas

1. **El título de la página va en la barra, a la izquierda, y es el `<h1>` de la página** (DEBE). No se repite como título grande dentro del cuerpo.
   - **Por qué:** ahorra espacio vertical y deja un único encabezado principal para lectores de pantalla.
2. **Con barra lateral, el bloque de marca mide exactamente lo mismo que la barra lateral** (DEBE): mismo ancho expandido, mismo ancho colapsado y sin animación mientras se arrastra el borde.
   - **Por qué:** el título del módulo arranca justo donde termina el menú; si los anchos difieren, la línea vertical del menú y la de la marca no coinciden y la cabecera se ve rota.
3. **Títulos en color neutro** (`--text-primary`) (DEBERÍA). El color de marca se reserva para estados y acentos.
   - **Por qué:** el color debe significar algo.
4. **El lado derecho es solo para controles de sesión y acciones globales** (DEBE): descarga de la app, tema, notificaciones y perfil. Las acciones de un módulo van en su propia barra de herramientas.
   - **Por qué:** lo que está en la barra se ve en todas las pantallas; una acción de un solo módulo allí confunde en los demás.
5. **Las acciones rápidas van agrupadas en un solo bloque** (`.header-btn-group`, como el *btn-group* de Bootstrap: un borde exterior, separadores internos y esquinas redondeadas solo en los extremos) (DEBERÍA).
   - **Por qué:** se leen como una unidad y ocupan menos que botones sueltos con borde cada uno.
6. **Sin migas de pan** (*breadcrumbs*) salvo pedido explícito (DEBERÍA).
   - **Por qué:** en apps de 1 o 2 niveles no aportan y ocupan espacio. **Excepción:** jerarquías de 3 o más niveles.
7. **Ningún dato de la persona se inventa** (DEBE): si falta el rol o el cargo, la fila se oculta; no se muestra un valor por defecto como «ADMIN».
   - **Por qué:** un rol falso en la cabecera hace creer a la persona que tiene permisos que no tiene.

---

## 1. Anatomía (variante A, con barra lateral)

```
+-------------------+--------------------------------------------------------------------------------------+
| [Logo] Joli Foods | Título del módulo                          [⬇ | ☀ | 🔔 3]   [(AP) Ana Pérez ▾]          |
+-------------------+--------------------------------------------------------------------------------------+
 ← ancho = barra lateral →
```

| Zona | Clase | Contenido |
| :--- | :--- | :--- |
| Contenedor | `header.top-header` (`role="banner"`) | Alto 50 px, fondo `--bg-card`, borde inferior y sombra suave |
| Izquierda | `.topheader-left` | Bloque de marca + sección del título |
| Marca | `.topheader-brand-block` (`.collapsed`, `.is-resizing`) | Logo (`.topheader-logo`, 34 px de alto) y nombre (`.topheader-brand-name`, se oculta al colapsar) |
| Título | `.topheader-module-section` > `h1.topheader-page-title#pageMainHeading` | Nombre del módulo abierto |
| Derecha | `.top-header-right` | Grupo de acciones + perfil |
| Acciones rápidas | `.header-btn-group` (`role="group"`) con `.icon-btn-header` | Descarga de la app, tema, campana ([`notification_popover.md`](../notification/notification_popover.md)) |
| Perfil | `.user-profile-menu-container` > `.user-profile-badge` + `.profile-dropdown-menu` | Píldora con avatar y nombre; menú con datos, tamaño del texto, «Mi perfil» y «Cerrar sesión» ([`user_profile_dropdown.md`](./user_profile_dropdown.md)) |

---

## 2. Contrato de propiedades

```ts
interface TopHeaderProps {
  user: UserProfileData            // nombre, correo, documento, rol, cargo, img_perfil
  isDark: boolean
  appName: string                  // nombre que acompaña al logo (p. ej. «Joli Foods»)
  logoSrc: string                  // logo sin márgenes transparentes
  pageTitle: string                // es el <h1> de la página
  // Sincronía con la barra lateral (variante A)
  isSidebarCollapsed: boolean
  sidebarWidth: number             // ancho actual en px (la persona lo arrastra)
  isSidebarResizing: boolean       // true mientras arrastra: se apaga la transición
  onToggleSidebar: () => void      // en celular, tocar la marca abre o cierra el menú
  // Sesión
  onToggleTheme: () => void
  onVerPerfil: () => void          // abre el cajón «Mi perfil» (solo lectura)
  onLogout: () => void             // DEBE abrir la confirmación; no cierra la sesión de inmediato
  escalaTexto: EscalaTexto         // tamaño del texto de toda la plataforma (§5)
  // Notificaciones
  conversaciones?: ConversacionChat[]
  onAbrirChat?: (conversacionId: number) => void
  onIrAMensajes?: () => void
  onCambioNotificaciones?: () => void
}
```

> En Pandora el logo, el nombre «Joli Foods» y el título por defecto están escritos dentro del componente. En una app nueva DEBEN llegar como propiedades (`logoSrc`, `appName`, `pageTitle` obligatorio) para reutilizar el componente sin editarlo.

---

## 3. División en piezas

El contenedor guarda solo el estado del menú del perfil (abierto o cerrado) y lo cierra con clic fuera. Cada zona es un componente propio:

| Pieza | Responsabilidad |
| :--- | :--- |
| `TopHeader` | Ensambla las zonas; estado `isDropdownOpen`; cierre por clic fuera (`mousedown` en `document`) y con `Escape` |
| `MarcaTopHeader` | Bloque de marca con el ancho de la barra lateral |
| `AccionesRapidasHeader` | Grupo de botones: descarga, tema, campana |
| `BotonPerfilHeader` | Píldora con avatar, nombre y flecha |
| `MenuPerfilHeader` | Panel flotante del perfil |
| `ControlTamanoTexto` | Botones − / + y campo editable del porcentaje |
| `AvatarContenido` | Foto de perfil o, sin foto, las iniciales |

### 3.1 Contenedor (`TopHeader.tsx`)

```tsx
export const TopHeader: React.FC<TopHeaderProps> = (props) => {
  const { user, pageTitle, escalaTexto, onVerPerfil, onLogout } = props
  const [abierto, setAbierto] = useState(false)
  const contenedorRef = useRef<HTMLDivElement>(null)
  const botonRef = useRef<HTMLButtonElement>(null)
  const initials = getUserInitials(user.nombre, '?')

  useEffect(() => {
    if (!abierto) return
    const alClicFuera = (e: MouseEvent) => {
      if (contenedorRef.current && !contenedorRef.current.contains(e.target as Node)) setAbierto(false)
    }
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setAbierto(false)
        botonRef.current?.focus()
      }
    }
    document.addEventListener('mousedown', alClicFuera)
    document.addEventListener('keydown', alTeclear)
    return () => {
      document.removeEventListener('mousedown', alClicFuera)
      document.removeEventListener('keydown', alTeclear)
    }
  }, [abierto])

  const cerrarY = (accion: () => void) => () => {
    setAbierto(false)
    accion()
  }

  return (
    <header className="top-header" role="banner">
      <div className="topheader-left">
        <MarcaTopHeader {...props} />
        <div className="topheader-module-section">
          <h1 className="topheader-page-title" id="pageMainHeading">{pageTitle}</h1>
        </div>
      </div>

      <div className="top-header-right">
        <AccionesRapidasHeader {...props} />
        <div className="user-profile-menu-container" ref={contenedorRef}>
          <BotonPerfilHeader ref={botonRef} user={user} initials={initials} abierto={abierto}
            onClick={() => setAbierto((v) => !v)} />
          {abierto && (
            <MenuPerfilHeader user={user} initials={initials} escalaTexto={escalaTexto}
              onVerPerfil={cerrarY(onVerPerfil)} onLogout={cerrarY(onLogout)} />
          )}
        </div>
      </div>
    </header>
  )
}
```

### 3.2 Marca sincronizada con la barra lateral

```tsx
export const MarcaTopHeader: React.FC<MarcaProps> = ({
  appName, logoSrc, isSidebarCollapsed, isSidebarResizing, sidebarWidth, onToggleSidebar,
}) => {
  const clases = ['topheader-brand-block', isSidebarCollapsed && 'collapsed', isSidebarResizing && 'is-resizing']
    .filter(Boolean).join(' ')
  // Ancho en línea solo expandida: así sigue el arrastre píxel a píxel. Colapsada manda el CSS (54 px).
  const estilo = isSidebarCollapsed ? undefined : { width: sidebarWidth, minWidth: sidebarWidth, maxWidth: sidebarWidth }
  const contenido = (
    <>
      <img src={logoSrc} alt={appName} className="topheader-logo" />
      {!isSidebarCollapsed && <span className="topheader-brand-name" title={appName}>{appName}</span>}
    </>
  )
  // Solo en celular la marca es un botón (abre o cierra el menú lateral). En escritorio es un bloque sin rol.
  return useEsCelular() ? (
    <button type="button" className={clases} style={estilo} onClick={onToggleSidebar}
      aria-label="Abrir o cerrar el menú">{contenido}</button>
  ) : (
    <div className={clases} style={estilo}>{contenido}</div>
  )
}
```

> **Diferencia con Pandora:** en Pandora el bloque tiene `role="button"` y `tabIndex={0}` en todos los tamaños, pero solo actúa si la ventana mide 768 px o menos. En escritorio el teclado se detiene en un botón que no hace nada. La forma de arriba lo corrige.

### 3.3 Acciones rápidas

```tsx
<div className="header-btn-group" role="group" aria-label="Acciones rápidas">
  <DescargaApkBoton />                       {/* <a> si hay enlace; <button disabled> con el motivo en el título si no */}
  <button type="button" className="icon-btn-header" onClick={onToggleTheme}
    aria-label={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
    title={isDark ? 'Modo claro' : 'Modo oscuro'}>
    {isDark ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
  </button>
  <NotificacionesPopover {...} />            {/* notification_popover.md */}
</div>
```

- Un botón sin destino válido (p. ej. la descarga de la app sin enlace configurado) se muestra **deshabilitado con el motivo en el título**, no se oculta ni lleva a una descarga rota.
- Los enlaces dentro del grupo usan la misma clase `.icon-btn-header` que los botones.

### 3.4 Botón y menú del perfil

```tsx
<button type="button" className="user-profile-badge" onClick={onClick}
  aria-haspopup="menu" aria-expanded={abierto}>
  <div className="user-avatar-circle"><AvatarContenido user={user} initials={initials} /></div>
  <span className="user-profile-name">{user.nombre}</span>
  <ChevronDown size={14} aria-hidden="true" className="user-profile-chevron" />
</button>
```

Contenido del menú, en este orden y separado por `.dropdown-divider`:

1. **Cabecera:** avatar grande (40 px), nombre, correo y rol (`.dropdown-user-role-badge`). Sin rol, la insignia no se muestra.
2. **Datos:** documento y cargo, cada uno con su icono (`.dropdown-info-row`). Sin cargo, la fila no se muestra.
3. **Tamaño del texto** (§5).
4. **Acciones:** «Mi perfil» (`.dropdown-item`) y «Cerrar sesión» (`.dropdown-item.dropdown-logout-btn`, en rojo). «Cerrar sesión» abre la confirmación ([`ConfirmModal`](../modal/confirm_modal.md)).

**Avatar:** si la foto no carga, DEBE volver a mostrar las iniciales, no dejar el círculo vacío:

```tsx
const AvatarContenido = ({ user, initials }) => {
  const [fallo, setFallo] = useState(false)
  return user.img_perfil && !fallo
    ? <img src={user.img_perfil} alt="" className="user-avatar-image" onError={() => setFallo(true)} />
    : <>{initials}</>
}
```

> **Diferencia con Pandora:** en Pandora, si la foto falla, se oculta la imagen con `display: none` y el círculo queda vacío.

---

## 4. Estilos CSS

```css
/* Contenedor */
.top-header {
  position: relative;
  z-index: 150;                       /* sobre el contenido; por debajo de modales y cajones */
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 50px;
  padding: 0 1.25rem 0 0;             /* sin relleno a la izquierda: la marca toca el borde como la barra lateral */
  background-color: var(--bg-card);
  border-bottom: 1px solid var(--border-subtle);
  box-shadow: 0 1px 3px color-mix(in srgb, var(--negro) 5%, transparent);
}

.topheader-left {
  display: flex;
  align-items: center;
  height: 100%;
}

/* Marca: el ancho expandido llega en línea desde la barra lateral; estos son los valores de respaldo */
.topheader-brand-block {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-shrink: 0;
  box-sizing: border-box;
  width: 250px;
  min-width: 250px;
  height: 100%;
  padding: 0 1.25rem;
  overflow: hidden;
  border-right: 1px solid var(--border-subtle);
  background: transparent;
  color: inherit;
  font: inherit;
  transition: width 0.25s cubic-bezier(0.16, 1, 0.3, 1), min-width 0.25s cubic-bezier(0.16, 1, 0.3, 1),
    max-width 0.25s cubic-bezier(0.16, 1, 0.3, 1), padding 0.25s ease;
}

.topheader-brand-block.is-resizing {
  transition: none;                   /* durante el arrastre sigue al mouse sin retraso */
}

.topheader-brand-block.collapsed {
  width: 54px;
  min-width: 54px;
  max-width: 54px;
  padding: 0;
  justify-content: center;
}

/* Logo sin márgenes transparentes: manda el alto y el ancho sigue la proporción */
.topheader-logo {
  flex-shrink: 0;
  width: auto;
  height: 34px;
  object-fit: contain;
  border-radius: 6px;
}

.topheader-brand-name {
  min-width: 0;
  overflow: hidden;
  font-size: 0.95rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  white-space: nowrap;
  text-overflow: ellipsis;
  color: var(--text-primary);
}

/* Título: arranca donde termina la barra lateral */
.topheader-module-section {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  height: 100%;
  padding-left: 1.25rem;
}

.topheader-page-title {
  margin: 0;
  font-size: 0.95rem;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--text-primary);
}

/* Derecha */
.top-header-right {
  display: flex;
  align-items: center;
  gap: 0.875rem;
}

.icon-btn-header {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  color: var(--text-secondary);
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}

.icon-btn-header:hover {
  background-color: var(--bg-hover);
  color: var(--text-primary);
  border-color: var(--border-subtle);
}

.icon-btn-header:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: -2px;
}

/* Grupo de acciones (tipo btn-group): un borde, separadores y esquinas solo en los extremos.
   Sin overflow: hidden, para que el popover y la insignia de la campana se vean. */
.header-btn-group {
  display: inline-flex;
  align-items: stretch;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.header-btn-group .icon-btn-header {
  border: none;
  border-radius: 0;
  text-decoration: none;
}

/* Separador entre botones (después de border: none para ganarle) */
.header-btn-group > :not(:first-child) {
  border-left: 1px solid var(--border-subtle);
}

.header-btn-group > :first-child,
.header-btn-group > :first-child .icon-btn-header {
  border-top-left-radius: calc(var(--radius-md) - 1px);
  border-bottom-left-radius: calc(var(--radius-md) - 1px);
}

.header-btn-group > :last-child,
.header-btn-group > :last-child .icon-btn-header {
  border-top-right-radius: calc(var(--radius-md) - 1px);
  border-bottom-right-radius: calc(var(--radius-md) - 1px);
}

.header-btn-group .icon-btn-header:disabled {
  opacity: 0.45;
  cursor: not-allowed;
  background: transparent;
  color: var(--text-secondary);
}

/* Perfil */
.user-profile-menu-container { position: relative; }

.user-profile-badge {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  padding: 4px 10px 4px 4px;
  font: inherit;
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--text-primary);
  background: var(--bg-hover);
  border: 1px solid var(--border-subtle);
  border-radius: 999px;
  cursor: pointer;
  transition: border-color 0.15s ease;
}

.user-profile-badge:hover { border-color: var(--brand-primary); }

.user-avatar-circle {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  overflow: hidden;
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--blanco);
  background: linear-gradient(135deg, var(--brand-solid) 0%, var(--brand-solid-hover) 100%);
  border-radius: 50%;
}

.user-profile-name {
  max-width: 140px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.user-profile-chevron { opacity: 0.7; }

.profile-dropdown-menu {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  z-index: 200;
  width: 260px;
  padding: 0.75rem;
  background-color: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: 0 10px 25px -5px color-mix(in srgb, var(--negro) 25%, transparent),
    0 8px 10px -6px color-mix(in srgb, var(--negro) 15%, transparent);
  animation: toastSlideIn 0.18s ease-out;
}
```

Los estilos internos del menú (cabecera, `.dropdown-info-row`, `.dropdown-item`, `.dropdown-logout-btn`, `.dropdown-divider`) están en [`user_profile_dropdown.md`](./user_profile_dropdown.md); los del control de tamaño del texto, en §5.

---

## 5. Control de tamaño del texto (menú del perfil)

Permite a cada persona agrandar o reducir **todo el texto de la plataforma**. Se guarda en el navegador (`localStorage`) y se conserva entre sesiones.

- **Funcionamiento:** el hook `useEscalaTexto` cambia `--font-size-root` en el `<html>`; todos los tokens `--font-size-*` están en `rem`, así que escalan juntos.
- **Límites:** de 70 % a 150 %, en pasos de 5 %; 100 % = 16 px.
- **Controles:** caja de una pieza con botón «−», etiqueta «Tamaño del texto» y campo editable con el `%` dentro, y botón «+». Los botones se deshabilitan en los límites.
- **Campo editable:** acepta solo dígitos (máximo 3). El valor se aplica al salir del campo o con Enter; si queda vacío o fuera de rango, se ajusta al límite más cercano y se muestra el valor aplicado.
- **Accesibilidad:** el grupo tiene `role="group"` y `aria-label="Tamaño del texto"`; cada botón tiene `aria-label`; el campo usa `inputMode="numeric"` y explica los límites en su título.

```tsx
<div className="text-size-controls" role="group" aria-label="Tamaño del texto">
  <button type="button" className="text-size-btn" onClick={escala.reducir} disabled={!escala.puedeReducir}
    aria-label="Reducir el tamaño del texto"><Minus size={14} aria-hidden="true" /></button>
  <label className="text-size-field">
    <span className="text-size-field-label">Tamaño del texto</span>
    <input key={escala.porcentaje} type="text" inputMode="numeric" className="text-size-input"
      defaultValue={escala.porcentaje} onBlur={aplicar} onKeyDown={(e) => e.key === 'Enter' && e.currentTarget.blur()}
      aria-label="Tamaño del texto en porcentaje" title="Entre 70 % y 150 %" />
    <span className="text-size-suffix" aria-hidden="true">%</span>
  </label>
  <button type="button" className="text-size-btn" onClick={escala.aumentar} disabled={!escala.puedeAumentar}
    aria-label="Aumentar el tamaño del texto"><Plus size={14} aria-hidden="true" /></button>
</div>
```

> El `key={escala.porcentaje}` vuelve a montar el campo cuando el valor cambia con los botones, para que muestre el nuevo porcentaje sin convertirlo en campo controlado.

---

## 6. Celular

| Ancho | Cambio |
| :--- | :--- |
| ≤ 768 px | Alto 50 px; relleno derecho 0.5 rem. Marca fija en 54 px (igual a la barra lateral colapsada), solo el logo, y tocarla abre o cierra el menú lateral. Título a 0.85 rem en una línea con puntos suspensivos. Se oculta el nombre en la píldora del perfil (solo avatar). Separación de 0.35 rem a la derecha. |
| ≤ 640 px | El título pasa a **hasta dos líneas** (`line-clamp: 2`, 0.8 rem) en vez de cortarse: en pantallas angostas los nombres de módulo largos dejaban de entenderse. |

La barra lateral arranca colapsada si la ventana mide 768 px o menos.

---

## 7. Entrada y salida del panel

- **Al entrar** (después del login), la barra baja desde arriba (`translateY(-100%)` → 0, 0.55 s), junto con la entrada de la barra lateral y del contenido.
- **Al cerrar sesión** (después de confirmar), la barra sube y sale (0.38 s) antes de volver al login.
- La entrada usa `animation-fill-mode: backwards` para no dejar fijo el `transform` al terminar. Es una transición corta y única, por eso corre también con los efectos de animación desactivados en el perfil.

---

## 8. Accesibilidad

- `header` con `role="banner"`; el título es el único `<h1>` de la página y tiene `id` para enlazarlo.
- Botones solo con icono: `aria-label` y `title`; iconos con `aria-hidden="true"`.
- Botón del perfil: `aria-haspopup="menu"` y `aria-expanded`. El menú se cierra con clic fuera y con `Escape`, y el foco vuelve al botón.
- La marca solo es interactiva (y enfocable) donde hace algo: en celular.
- Foco visible en todos los controles (`--border-focus`).

---

## 9. Variante B: sin barra lateral

Para apps con pocos módulos. La barra ocupa el 100 % del ancho y no hay bloque de marca sincronizado.

```
+------------------------------------------------------------------------------------------------+
| [Logo]  /  [Título de la página] [INSIGNIA]               (espacio)    [☀ | 🔔 3]  [(AP) Ana ▾] |
+------------------------------------------------------------------------------------------------+
```

- **Izquierda:** logo, divisor `/` (`.topheader-brand-divider`), caja del título (`.topheader-title-box`) con el `<h1>` y una insignia de contexto opcional (`.topheader-page-badge`, p. ej. «PRODUCCIÓN»).
- **Derecha:** igual que la variante A (§3.3 y §3.4).
- La barra es `position: sticky; top: 0`, con alto `var(--topbar-height)` y fondo translúcido (`--glass-bg`, `--glass-blur`).

```tsx
<header className="top-header top-header--sin-lateral" role="banner">
  <div className="topheader-left">
    <img src={logoSrc} alt={appName} className="topheader-logo" />
    <span className="topheader-brand-divider" aria-hidden="true">/</span>
    <div className="topheader-title-box">
      <h1 className="topheader-page-title">{pageTitle}</h1>
      {pageBadge && <span className="topheader-page-badge">{pageBadge}</span>}
    </div>
  </div>
  <div className="top-header-right">{/* acciones rápidas + perfil */}</div>
</header>
```

```css
.top-header--sin-lateral {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  gap: 1rem;
  height: var(--topbar-height);
  padding: 0 1.5rem;
  background: var(--glass-bg);
  border-bottom: 1px solid var(--glass-border);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
}

.top-header--sin-lateral .topheader-left { gap: 0.75rem; min-width: 0; }
.top-header--sin-lateral .topheader-logo { height: 30px; }

.topheader-brand-divider {
  color: var(--text-muted);
  font-weight: var(--font-weight-regular);
  user-select: none;
}

.topheader-title-box {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  min-width: 0;
  padding: 0.35rem 0.75rem;
  background: var(--bg-hover);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.top-header--sin-lateral .topheader-page-title {
  overflow: hidden;
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-bold);
  white-space: nowrap;
  text-overflow: ellipsis;
}

.topheader-page-badge {
  padding: 2px 7px;
  font-size: var(--font-size-2xs);
  font-weight: var(--font-weight-bold);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  white-space: nowrap;
  color: var(--text-primary);
  background: var(--status-success-bg);
  border: 1px solid var(--border-card-accent);
  border-radius: var(--radius-full);
}

@media (max-width: 640px) {
  .top-header--sin-lateral { padding: 0 0.75rem; }
  .topheader-brand-divider,
  .topheader-page-badge { display: none; }
}
```

En prototipos HTML se usa la misma estructura con `<i data-lucide="...">` y un nombre de ejemplo ficticio (p. ej. «Ana Pérez», `usuario@ejemplo.com`).

---

## 10. Errores que se deben evitar

| Error | Consecuencia | Cómo se evita |
| :--- | :--- | :--- |
| Reglas de `.top-header` en dos hojas de estilo (p. ej. una vieja en `layout.css` con `position: fixed; height: 64px` y la vigente en `top-header.css`) | El resultado depende del orden de importación; quedan propiedades sueltas de la regla vieja y nadie sabe cuál manda | Una sola hoja por componente; borrar la regla vieja al reemplazarla |
| Valores por defecto inventados («ADMIN», «Ingeniero TIC») cuando falta el dato | La persona ve un rol o un cargo que no tiene | Ocultar la fila o la insignia |
| Ancho de la marca distinto al de la barra lateral | Las dos líneas verticales no coinciden | Pasar `sidebarWidth`, `isSidebarCollapsed` e `isSidebarResizing` desde el mismo estado que usa la barra lateral |
| Transición activa mientras se arrastra el borde de la barra lateral | La marca va detrás del mouse | Clase `.is-resizing` con `transition: none` |
| `overflow: hidden` en `.header-btn-group` | Se recortan el popover y la insignia de la campana | Redondear las esquinas en los hijos extremos, no recortar |
| `!important` en las reglas de celular | Cualquier ajuste posterior tiene que pelear con ellas | Media queries en la hoja del componente, después de las reglas base |

---

## 11. Lista de verificación

- [ ] El título es el `<h1>` y no se repite en el cuerpo.
- [ ] Con barra lateral: la marca mide lo mismo que la barra lateral expandida, colapsada y durante el arrastre.
- [ ] Logo, nombre de la app y título llegan como propiedades.
- [ ] Acciones rápidas agrupadas; un botón sin destino queda deshabilitado con el motivo en el título.
- [ ] El menú del perfil se cierra con clic fuera y con `Escape`, y el foco vuelve al botón.
- [ ] «Cerrar sesión» pide confirmación.
- [ ] Sin foto, o si la foto falla, se ven las iniciales.
- [ ] Sin rol o sin cargo, no se muestra nada inventado.
- [ ] Tamaño del texto entre 70 % y 150 %, guardado en el navegador.
- [ ] En ≤ 768 px: marca de 54 px que abre el menú, sin nombre en la píldora; en ≤ 640 px, título en dos líneas.
- [ ] Una sola hoja de estilos define `.top-header`.
- [ ] Funciona en Modo Noche y Modo Día sin colores fijos.
