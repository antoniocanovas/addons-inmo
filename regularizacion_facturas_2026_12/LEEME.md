# Regularización facturas de suscripción – diciembre 2026

Datos extraídos de la BD `inmopolt` el 05/12/2026 (solo lectura). Contienen datos de clientes: **no subir al repositorio remoto**.

## borradores_21.csv
- **12 BORRAR**: duplicados.
  - 140202: borrador consolidado de LISCAL (12 suscripciones), duplicado de la FV1/26/002631 publicada.
  - 141169–141180: 11 borradores de ARCA creados por el cron, duplicados de la FV1/26/002683 publicada (factura fusionada sin periodo).
- **9 NO BORRAR**: son la factura de diciembre pendiente de revisar y confirmar; no hay otra publicada.

**Importante**: al borrar un duplicado, poner a mano la *próxima fecha de factura* de sus suscripciones (01/01/2027 si diciembre ya queda cobrado con la factura publicada). Si no, el cron las volverá a facturar: las facturas publicadas FV1/26/002631 y FV1/26/002683 no hicieron avanzar la fecha.

## suscripciones_58.csv
Columna `accion`:
- **DUPLICADO/SIN AVANZAR (23)**: LISCAL (12) y ARCA (11). Corregir la próxima fecha a mano. Tres de LISCAL tienen la próxima fecha en 01/03/2025: revisar el contrato.
- **ATRASADA (33)**: la próxima fecha está en el pasado (mayo–octubre 2026), sobre todo ANOA. No son duplicados, pero el cron facturará un periodo atrasado cada día hasta ponerse al día. Decidir si se facturan o se adelanta la fecha.
- **OK (2)**: noviembre facturado y diciembre pendiente. No hacer nada.

## Lo que el freno anti-duplicados no cubre
El nuevo control del cron (`custom_inmopolt`) solo detecta las facturas publicadas **sin periodo** (por ejemplo, las fusionadas). Las facturas creadas con **"Duplicar"** desde una factura anterior (como la FV1/26/002631, duplicada de la FV1/26/002422) conservan el periodo del mes original y no están ligadas al pedido. Ningún control automático puede distinguirlas de una factura antigua normal.
- Las 12 suscripciones de LISCAL hay que corregirlas **a mano**: borrar el borrador 140202 y poner la próxima fecha de factura.
- No usar "Duplicar" en facturas de suscripción. Para facturar una suscripción, usar la acción de facturar suscripciones.
