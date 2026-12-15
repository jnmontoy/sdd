# Plantilla de auditoría de calidad antes de salir

Formatos para auditar una aplicación de forma independiente antes de un piloto, del primer paso a producción o de una versión mayor, y para comprobar después que lo encontrado quedó corregido.

Protocolo que la rige: [`greenfield/16_protocolo_auditoria_de_calidad_antes_de_salir.md`](../greenfield/16_protocolo_auditoria_de_calidad_antes_de_salir.md).

---

## Estructura de una auditoría

```text
auditoria-AAAA-MM-DD/
├── alcance.md                 (plantilla: alcance.md)
├── inventario.md              recorrido de pantallas por rol, sin cambios
├── casos-de-prueba.md         (plantilla: casos-de-prueba.md)
├── resultados-<tema>.md       salida de cada bloque de casos o de la suite
├── bitacora-cambios.md        (plantilla: bitacora-cambios.md)
├── monitoreo-servidor.md      nivel C
├── codigo/                    nivel C
├── hallazgos/                 una ficha por archivo: H-<FAMILIA>-NNN.md (plantilla: ficha-hallazgo.md)
├── hallazgos-por-gravedad.md  (plantilla: hallazgos-por-gravedad.md)
├── informe-ejecutivo.md       (plantilla: informe-ejecutivo.md)
└── reprueba-<version>.md      nivel C (plantilla: reprueba.md)
```

## Orden

1. Llenar `alcance.md` y elegir el nivel (protocolo 16, §2).
2. Inventario y catálogo de casos.
3. Ejecutar; cada escritura en la base va a la bitácora.
4. Una ficha por hallazgo, con gravedad y certeza.
5. Tabla por gravedad e informe ejecutivo; entrega consolidada.
6. Limpieza y cierre de la bitácora.
7. Reprueba en cada versión corregida.

**Regla:** ningún archivo de la auditoría guarda contraseñas, llaves de sesión ni trazas de herramientas que las contengan.
