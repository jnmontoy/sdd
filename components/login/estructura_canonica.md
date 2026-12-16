# Login — Estructura Canónica (modelo obligatorio)

> **Norma:** este documento define **cómo deben construirse todos los login de ahora en adelante**.
> Toma como referencia la implementación real y auditada de Citas. No reemplaza los contratos de
> negocio/seguridad (`../../greenfield/pages/login/01…10`): define la **estructura de la pantalla y su
> comportamiento**, y prevalece sobre cualquier maquetación ad-hoc.
>
> **Implementación de referencia:** `frontend/src/pages/LoginPage.tsx`,
> `components/layout/AuthSplitLayout.tsx`, `schemas/auth.schema.ts`, `pages/LoginPage.css`.

## 1. Esqueleto: dos paneles a todo el ancho (`AuthSplitLayout`)
- Contenedor reutilizable para **toda pantalla sin sesión** (login y restablecimiento).
- `<main class="joli-login-split">` con dos `<section>`:
  - **Bienvenida** (izquierda): logo (versión Noche y Día), título y texto de bienvenida; orbes decorativos `aria-hidden`.
  - **Panel del formulario** (derecha): botón de modo Noche/Día (de `AuthContext`) y `joli-login-panel-inner` con el contenido.
- 100 % del ancho; se centra solo el contenido del panel. Modo Noche/Día con tokens `--brand-panel-*` de [`../variables.css`](../variables.css).
- La sección del formulario lleva `aria-labelledby` apuntando al `id` del título.

## 2. Anatomía del formulario
1. **Encabezado**: marca/ícono + `<h1>` "Iniciar Sesión" + subtítulo "Ingresa tus credenciales para acceder".
2. **Campo documento (NIT)** — siempre visible.
3. **Campo contraseña** — **revelado progresivamente** (ver §3).
4. **Opciones**: "Recordarme" (checkbox) + enlace "¿Olvidaste tu contraseña?".
5. **Botón de envío** con estados (ver §5).

## 3. Revelado progresivo (regla clave anti-enumeración, BP-24)
- La contraseña **aparece solo cuando el documento tiene formato válido** (`NIT_REGEX = /^[0-9]{5,10}$/`),
  **sin consultar al servidor si la cuenta existe**.
- El foco pasa a la contraseña al completar el máximo de dígitos; si hay documento recordado, el foco
  arranca en la contraseña.

## 4. Reglas de los campos
- **Documento**: `inputMode="numeric"`, `autocomplete="username"`, `maxLength=10`; al escribir **y al pegar**
  se eliminan los no dígitos y se corta a 10. Placeholder explícito ("Sin dígito de verificación. Ej. 900123456").
- **Contraseña**: etiqueta flotante, `autocomplete="current-password"`, botón mostrar/ocultar
  (`aria-pressed`), aviso de **Bloq Mayús** en vivo (`aria-live="polite"`) mientras tiene foco.
- Ambos usan el campo con **etiqueta flotante** de [`../form/floating_field.md`](../form/floating_field.md)
  (`campo-flotante`, `has-icon`) con ícono a la izquierda. Detalle en [`input_field.md`](./input_field.md).

## 5. Estados del botón de envío
- Normal: "Ingresar".
- Enviando: spinner + "Ingresando…" (deshabilitado).
- Bloqueado (429): "Reintentar en N s / N m" con cuenta regresiva; deshabilitado hasta que termine.
- Detalle visual en [`button_primary.md`](./button_primary.md).

## 6. Validación y errores
- `react-hook-form` + `zod` (`zodResolver`). **Esquema único** por pantalla (p. ej. `schemas/auth.schema.ts`):
  `numero_documento` regex 5–10, `password` min 1, `rememberMe` bool.
- Los mensajes de error se muestran **dentro de la etiqueta flotante** del campo, y además un **toast** para
  campos requeridos. Regla: **un error de formulario nunca vive solo en un toast**
  (ver [`feedback_alerts.md`](./feedback_alerts.md) y `../toast/`).
- `noValidate` en el `<form>`: la validación la maneja la app, no el navegador.

## 7. Seguridad y UX (no revelar cuentas)
- **401/400** → mismo mensaje genérico ("El NIT o la contraseña son incorrectos"). Nunca el detalle del servidor.
- **429** → bloqueo temporal con `retry_after_seconds`, cuenta regresiva y toast de aviso (duraciones de
  [`feedback_alerts.md`](./feedback_alerts.md)).
- **403** (cuenta inactiva) → solo llega con la clave correcta; se muestra el mensaje del servidor.
- Otro/red → "Error de conexión".
- **Open redirect**: la redirección post-login solo acepta rutas internas.
- Cortinilla única desde "Ingresar" hasta que pinta el destino; se oculta si hay error.

## 8. Accesibilidad (objetivo WCAG 2.1 AA, obligatoria)
- `label` + `htmlFor` en cada campo; `aria-invalid` según error; `aria-describedby` para el aviso de Bloq Mayús.
- Sección con `aria-labelledby`; íconos decorativos `aria-hidden`; textos de estado con `aria-live`.

## 9. Stack y tokens (reutilizar, no reinventar)
- `react-hook-form`, `@hookform/resolvers/zod`, `zod`.
- Íconos `lucide-react`.
- Campo con etiqueta flotante del SDD ([`../form/floating_field.md`](../form/floating_field.md)) y tokens de
  [`../variables.css`](../variables.css); **sin colores fijos** ni paleta paralela `--login-*`.
- `AuthContext` (tema Noche/Día + `login`) y almacenamiento seguro para "Recordarme".
- Contrato de API y máquina de estados: [`../../greenfield/pages/login/02_arquitectura_y_maquina_estados.md`](../../greenfield/pages/login/02_arquitectura_y_maquina_estados.md)
  y [`../../greenfield/pages/login/03_contrato_api_y_modelos_datos.md`](../../greenfield/pages/login/03_contrato_api_y_modelos_datos.md).

## 10. Checklist para un login nuevo
- [ ] Usa `AuthSplitLayout` (dos paneles, Noche/Día, 100 % ancho).
- [ ] Encabezado con marca + título + subtítulo.
- [ ] Documento siempre visible; contraseña con revelado progresivo sin consultar existencia.
- [ ] Saneo de entrada (solo dígitos, máx. 10, también al pegar) y foco guiado.
- [ ] Mostrar/ocultar contraseña + aviso de Bloq Mayús.
- [ ] "Recordarme" + "¿Olvidaste tu contraseña?".
- [ ] Botón con estados (normal / enviando / bloqueo con cuenta regresiva).
- [ ] Validación `rhf` + `zod`; error en la etiqueta del campo **y** toast; `noValidate`.
- [ ] Errores genéricos (sin enumerar cuentas), 429 con `retry_after`, open-redirect bloqueado.
- [ ] Accesibilidad completa (labels, `aria-*`, `aria-live`).
- [ ] Campo flotante y tokens del SDD; sin CSS inventado ni colores fijos.
