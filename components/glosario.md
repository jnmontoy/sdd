# Glosario de términos visibles (panel y APK)
## Spec-Driven Development (SDD)

### La regla

- **Regla:** cada concepto del negocio tiene **un solo nombre** en todo texto visible del panel administrativo y de la APK (títulos, columnas, etiquetas, botones, avisos, exportaciones a Excel). Los sinónimos de la columna «No usar» no se escriben en pantallas nuevas y se corrigen al tocar una pantalla que los tenga.
- **Por qué:** el mismo concepto con varios nombres hace creer al usuario que son cosas distintas («Asesor», «Vendedor SAP», «ATC»), confunde al comparar el panel con la APK y complica el soporte. Un nombre único también facilita buscar en el código.
- **Alcance:** solo textos que lee una persona. **No** se cambian claves, valores de enumeraciones, valores guardados, nombres de campos de la API ni textos que el servidor o la APK comparan (por ejemplo un `detail` que se interpreta). Tampoco los datos que llegan de SAP tal cual (cargos como «LIDER CCIAL.REGIONAL», nombres de clientes).
- **Origen:** hallazgo de auditoría H-DIS-005 (mismo concepto, varios nombres). Términos de Pandora; los proyectos que reusen el SDD pueden tomar la estructura y cambiar los términos.

---

## 1. Personas y roles

| Término | Qué es | No usar | Dónde aplica |
| :--- | :--- | :--- | :--- |
| **ATC** | Usuario de Pandora con rol de asesor comercial (toma pedidos y visitas en la APK). | «Asesor (ATC)», «Asesores» como grupo, «Vendedor» | Columnas, filtros, fichas, chat, aprobaciones, versiones por ATC. En una frase puede decirse «el ATC». |
| **Asesor en SAP** | Vendedor asignado al cliente en SAP (`vendedor_sap_*`). Puede no tener usuario en Pandora. | «Vendedor SAP», «Asesor SAP», «Asesor» a secas | Clientes, Usuarios (pestaña de asesores en SAP), exportaciones. |
| **Usuario** | Cualquier persona con cuenta en Pandora. | «Colaborador» en el CRUD de usuarios | Gestión de usuarios (títulos, botones, conteos). El cargo que llega de la organización se muestra tal cual. |
| **Líder** | Quien aprueba ajustes comerciales y cotizaciones de su zona. | — | Aprobaciones, documentos, Bonificaciones y descuentos. **Decisión pendiente:** si el nombre visible pasa a «Coordinador comercial de zona». Hasta decidirlo se queda «Líder». El cargo de SAP («LIDER CCIAL.REGIONAL») no se toca. |
| **TIC** | Superadministrador; lo que hace queda rotulado TIC. | — | Panel. |

## 2. Documentos de venta y sus números

| Término | Qué es | No usar | Dónde aplica |
| :--- | :--- | :--- | :--- |
| **Número Pandora** | Número de negocio del documento (`numero_pandora`, p. ej. PAN-0000001). Lo asigna el servidor y viaja a SAP. Es **el número principal**: el que va en títulos, tarjetas y primera columna. | «Código» como número principal | Panel (tablas, detalle) y APK (tarjetas, detalle). Si aún no tiene número Pandora, se muestra el código interno. |
| **Código interno** | Código de la API (`codigo`, PED-000001). En la cotización es igual al número Pandora y no se repite. | «Código» a secas, «Pedido» como encabezado del código | Solo en el detalle del documento y como columna opcional. |
| **Número SAP** | Número de la orden creada en SAP (`sap_orden`). Las órdenes aparte se llaman **Bonificación SAP** y **Muestra SAP**. | «Orden SAP», «DocNum» | Detalle del pedido, estado del servidor. |
| **Código SAP del cliente** | `codigo_sap` del cliente (CardCode). | «Código SAP» sin decir de qué | Fichas y detalles de envío. |
| **Pedido** / **Cotización** | Tipos de documento. La cotización funciona como prefactura. | «Orden», «Prefactura» como título | Todo. |

## 3. Cliente y sede

| Término | Qué es | No usar | Dónde aplica |
| :--- | :--- | :--- | :--- |
| **Cliente** | Socio de negocio en SAP (un código SAP). | «Sede» cuando se cuenta clientes | Conteos y títulos de clientes. |
| **Sede** | Dirección de despacho de un cliente; un cliente puede tener varias. La APK trabaja por sede. | «Cliente» cuando se cuentan sedes | Rutero, fichas de la APK, sede de despacho. |

| **Sin zona** | Texto cuando la zona del usuario o del documento está vacía. Un relleno escrito a mano («N/a», «NA», «-») se guarda vacío. | «Sin registrar», «N/a», «—» para la zona | Usuarios, ventas, versiones por ATC, perfil de la APK. La zona del **cliente** es el barrio: «Sin barrio». |

> Al mostrar totales se dice qué se cuenta: «4.883 sedes» no es lo mismo que «3.882 clientes». Un conteo sin unidad no se compara entre panel y APK.

## 4. Ajustes comerciales

| Término | Qué es | No usar | Dónde aplica |
| :--- | :--- | :--- | :--- |
| **Ajuste comercial** | Nombre del grupo: todo lo que se aparta de la lista de precios y requiere aprobación del líder. | «Excepción» | Bonificaciones y descuentos, documentos. |
| **Precio especial** | Precio de línea menor al de la lista. | «Precio negociado» | Líneas del documento. |
| **Descuento especial** | Descuento de línea mayor al permitido. | — | Líneas del documento. |
| **Descuento a pie de factura** | Descuento sobre el total del documento. Si supera el de SAP, es ajuste. | «Pie de factura» solo, «Descuento pie» | Totales, seguimiento, filtros de ajustes. |
| **Bonificación** | Producto sin costo por compra. | «Obsequio», «Regalo» | Líneas y órdenes SAP. |
| **Muestra** | Producto sin costo para prueba. | «Obsequio» | Líneas y órdenes SAP. |
| **Bonificaciones y muestras** | Las dos juntas (lo que se entrega sin costo). | «Bonificaciones» para las dos | KPI y grupos de ajustes. |
| **Deducción** | Valor en pesos que el ajuste le quita a la venta. | «Diferencia», «Valor regalado» | Columnas de ajustes comerciales. |

## 5. Cartera

| Término | Qué es | No usar | Dónde aplica |
| :--- | :--- | :--- | :--- |
| **Al día** | Sin facturas vencidas. | — | Etiquetas de cartera. |
| **Vencida** | Facturas vencidas hasta `mora_dias_minimos` días (parámetro, 5 por defecto) o que no llegan a `mora_valor_minimo`. Amarillo. Puede tomar pedido. | «En mora» para este caso | APK y panel. |
| **En mora** | Alguna factura con más de `mora_dias_minimos` días y saldo de `mora_valor_minimo` o más. Rojo. Solo cotiza o recauda. | «Vencida» para este caso, «Moroso» | APK y panel; filtro «En mora» de clientes. |
| **Sin cartera** | Sin datos de cartera. | — | Etiquetas. |

> «Vencida» y «En mora» son **dos estados distintos**, no sinónimos: no se unifican. Donde se muestre el estado, se acompaña de una leyenda con los parámetros vigentes (en la APK, `leyendaCartera` en `carteraApk.ts`).

## 6. Sincronización (APK)

| Término | Qué es | No usar | Dónde aplica |
| :--- | :--- | :--- | :--- |
| **Sincronizar** | Acción de enviar y recibir datos con el servidor. | «Actualizar», «Subir» como nombre de la acción | Encabezado e inicio de la APK. |
| **Cambios por subir** | Registros guardados en el celular que aún no llegan al servidor. | «Pendientes» sin decir de qué | Inicio de la APK. |

> Pendiente: los textos de sincronización de la APK se revisan en el cambio de inicio y sincronización; esta tabla fija el término al que deben llegar.

## 7. Unidad de negocio

| Término | Qué es | No usar | Dónde aplica |
| :--- | :--- | :--- | :--- |
| **Unidad de negocio** | Campo del cliente en SAP. Se muestra con el nombre completo: **Repostería y Panadería**, **Industria de Alimentos**, **Salud y Bienestar**. | El valor de SAP en mayúsculas («REPOSTERIA & PANADERIA»), «UN», «Unidad» sola | Panel: `nombreUnidadNegocio` en `frontend-admin/src/utils/unidadNegocio.ts`. Solo cambia la vista; filtros y datos siguen con el valor de SAP. |

> Las marcas (Colorisa, Inali) no son unidades de negocio en este campo: si se quieren mostrar, es una decisión aparte.

## 8. Mayúsculas

- **Regla:** títulos, botones, etiquetas, columnas, pestañas y avisos van en **mayúscula de oración**: solo la primera palabra y los nombres propios con mayúscula («Cerrar sesión», «Cambiar contraseña», «Error de conexión con el servidor»).
- **Por qué:** la mayúscula en cada palabra («Cerrar Sesión») es una convención del inglés; en español se lee como error y vuelve inconsistente la interfaz.
- **Excepciones:** nombres propios y marcas (Joli Foods, Pandora, SAP, DataHub), siglas (ATC, TIC, PQRS, IVA, ICUI, SLA), nombres de áreas usados como tales («Cartera», «Servicio al Cliente» si es el nombre del área) y nombres de secciones o permisos ya registrados, que se cambian solo con decisión del usuario porque son claves de permisos.

## 9. Nombres vigentes por decisión del usuario

| Término | Antes |
| :--- | :--- |
| **Programación de rutas** | Reglas del rutero |
| **Rutas programadas** | — |

---

## 10. Cómo aplicar el glosario

1. Antes de escribir un texto visible, buscar el concepto en este glosario.
2. Si el concepto no está, usar el término del CRUD o del documento de negocio y agregarlo aquí.
3. Al cambiar un texto, confirmar con una búsqueda que no se compara en código (`=== 'Texto'`, `detail`, claves de permisos). Si se compara, cambiar primero la comparación por una constante o dejarlo.
4. Un cambio de término visible que viene del servidor y altera el contrato obliga a regenerar `backend/scripts/exportar_openapi.py` y `backend/scripts/registro_endpoints.py`.
