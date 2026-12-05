# addons-inmo (Odoo 19 Enterprise)

Módulos personalizados de la instancia de producción de Inmopolt.

| Módulo | Uso |
|---|---|
| `custom_inmopolt` | Personalizaciones: facturación nocturna de suscripciones, diarios de recibos, informes, automatizaciones. |
| `account_invoice_merge` | OCA: fusionar facturas en borrador del mismo cliente. |
| `account_invoice_merge_ee` | Adaptación de la fusión a `sale_subscription`: conserva suscripción y periodo de las líneas. |
| `auto_backup` | Copias de seguridad programadas. |

---

## Facturación de suscripciones

### Cómo funciona
- **Cron propio** (`custom_inmopolt.inmopolt_create_subscription_invoices_cron`, nombre *"=> Subscripciones: Generar recibos (confirmados) y facturas recurrentes (borrador)"*).
  - Se ejecuta **una vez al día, de madrugada**. La hora se fija a mano en *Ajustes → Técnico → Acciones planificadas*.
  - El XML **no define `nextcall`** a propósito: si lo definiera, cada actualización del módulo movería la hora de ejecución.
  - El cron usa la fecha UTC como "hoy". Una ejecución a la 01:00 hora peninsular ya factura lo que vence ese día.
  - **Si al guardar se pone una fecha ya pasada, el cron se ejecuta en ese mismo momento.**
- **Método** `sale.order.inmopolt_create_subscription_invoices()`:
  - **Qué suscripciones busca:** en curso, con `next_invoice_date <= hoy`, con líneas e importe mayor que 0.
  - **Cómo factura:** cada suscripción por separado, aunque esté activa la consolidación.
  - **Qué confirma:** solo las facturas del diario de inquilinos (`res.company.pnt_journal_inquilino_id`). El resto se deja en borrador.
  - **Cuándo se salta una suscripción:**
    - si tiene una factura en **borrador**, porque el estándar no puede calcular el periodo;
    - si tiene `end_date` anterior a la próxima fecha;
    - si ya tiene una factura **publicada sin periodo** (líneas sin `deferred_end_date`, por ejemplo una fusionada) con fecha igual o posterior a su próxima fecha. Esto evita volver a facturar el mismo mes.
  - **Errores:** cada suscripción se procesa en un savepoint, así que un error no revierte las demás.
  - **Progreso:** desde el cron se hace commit tras cada suscripción con `ir.cron._commit_progress`.
  - **Resumen:** al terminar escribe en el log una línea `Inmopolt: facturas creadas X (confirmadas Y), omitidas por borrador Z, omitidas por periodo ya facturado N, errores E`.
- **Acciones manuales** (menú *Acciones* de Suscripciones):
  - *"=> Actualizar todas las facturas de suscripciones…"*: ejecuta el mismo método que el cron.
  - *"=> Crear facturas en estado borrador de las suscripciones seleccionadas"*: llama al estándar `_create_recurring_invoice()`. Respeta el ajuste **Consolidar facturas de suscripciones** y agrupa por cliente.
- **Cron estándar** *"Sale Subscription: generate recurring invoices and payments"*: **desactivado**. No hay que activarlo a la vez que el propio.

### Cómo avanza la próxima fecha de factura (estándar v19)
Al **publicar** una factura, Odoo pone `next_invoice_date = máx(deferred_end_date de sus líneas) + 1 día`. Si la factura no tiene periodos válidos, la suscripción **no avanza** y se vuelve a facturar el mismo mes. Por eso:
- **No usar "Duplicar"** en facturas de suscripción. La copia conserva el periodo de la factura original y no queda vinculada al pedido, y ningún control automático puede detectarla.
- **No crear facturas manuales** de suscripciones. Facturar desde la suscripción.
- **Fusionar:** `account_invoice_merge_ee` copia `deferred_start_date` y `deferred_end_date` (corregido en la 19.0.1.0.2). Antes los perdía.
- **Borradores antiguos sin confirmar** bloquean la suscripción. Antes de borrarlos, comprobar la próxima fecha de factura; si no, el cron facturará meses atrasados.

---

## Configuración del servidor (importante)

- En el mismo servidor hay **varias instancias de Odoo** contra el mismo PostgreSQL: producción y demos.
- **Cada `.conf` debe tener `db_name`** con sus bases de datos.
  - En Odoo 19 los crons usan `db_name`. Si no está definido, recorren **todas** las bases de datos del servidor, porque **`dbfilter` no aplica a los crons** (`odoo/service/server.py → cron_database_list`).
  - Sin `db_name`, una instancia sin estos módulos ejecuta los crons de producción y fallan (`server action #… failed`), y ese día no se factura.
- Producción: `db_name = <bd_producción>` y `dbfilter` como expresión regular anclada (`^<bd>$`). Sin anclar, `inmopolt` también encaja con `inmopolt_pruebas`.
- Los logs de Odoo van a journald (`journalctl -u <servicio>`), en hora UTC.

## Despliegue
1. En el servidor: `git pull` en el directorio de addons.
2. Actualizar los módulos tocados, por ejemplo `-u custom_inmopolt,account_invoice_merge_ee`, y reiniciar el servicio.
3. Revisar que la hora del cron propio sigue siendo la nocturna (no debería cambiar).

---

## Diagnóstico de incidencias

### ¿Se ejecutó el cron y qué hizo?
```bash
journalctl -u <servicio-produccion> --since "YYYY-MM-DD" | grep -E "\(53\)|Inmopolt:"
# Comprobar que NINGUNA otra instancia ejecuta crons sobre la BD de producción:
journalctl -u <otro-servicio> --since "YYYY-MM-DD" | grep " <bd_producción> " | grep ir_cron
```
`53` es el id del cron propio en producción; compruébalo con la primera consulta de abajo.

### Consultas SQL (solo lectura)
```sql
-- Estado del cron
select id, active, nextcall, lastcall, failure_count from ir_cron
 where id = (select res_id from ir_model_data
             where module='custom_inmopolt' and name='inmopolt_create_subscription_invoices_cron');

-- Facturas de suscripción creadas por hora, usuario, estado y diario (detectar ejecuciones manuales/dobles)
select date_trunc('hour', m.create_date), m.create_uid, m.state, m.journal_id, count(distinct m.id)
  from account_move m join account_move_line l on l.move_id = m.id
 where l.subscription_id is not null and m.create_date >= 'YYYY-MM-DD'
 group by 1,2,3,4 order by 1;

-- Suscripciones en curso que no avanzaron: próxima fecha <= hoy pero con factura publicada reciente
select so.id, so.name, so.next_invoice_date, string_agg(distinct m.name, ', ')
  from sale_order so join account_move_line l on l.subscription_id = so.id
  join account_move m on m.id = l.move_id
 where so.is_subscription and so.subscription_state = '3_progress'
   and so.next_invoice_date <= current_date and m.state = 'posted'
   and m.move_type = 'out_invoice' and m.create_date >= 'YYYY-MM-DD'
 group by 1,2,3;

-- Facturas publicadas con líneas de suscripción sin periodo (fusionadas/duplicadas/manuales)
select m.id, m.name, m.invoice_date, count(*) from account_move m
  join account_move_line l on l.move_id = m.id
 where l.subscription_id is not null and l.display_type = 'product'
   and l.deferred_end_date is null and m.state = 'posted' and m.move_type = 'out_invoice'
 group by 1,2,3 order by m.invoice_date desc;

-- Facturas creadas con "Duplicar"
select res_id, date from mail_message
 where model = 'account.move' and body ilike '%duplicado a partir de%' order by date desc;
```

---

## Historial de incidencias

### Diciembre 2026: facturas del día 1 no generadas y duplicados
- **Causas:**
  - El cron se ejecutaba por la tarde, porque cada actualización del módulo le cambiaba la hora.
  - Una instancia demo sin `db_name` ejecutaba los crons de producción y fallaban.
  - Al lanzar la acción manual se facturó todo. Después hubo consolidaciones hechas con "Duplicar" y con fusiones que perdían el periodo, así que las suscripciones no avanzaron y se generaron duplicados.
- **Correcciones:**
  - `db_name` en todos los `.conf`.
  - Cron sin `nextcall` y a una hora nocturna.
  - Control anti-duplicados y procesamiento por savepoint en `custom_inmopolt` (19.0.1.0.1).
  - Fusión con periodo en `account_invoice_merge_ee` (19.0.1.0.2).
  - La regularización de datos se hizo a mano; el informe está fuera del repositorio.

### Pendiente / mejoras propuestas
- Que el cron propio **agrupe por cliente** las facturas que no son de inquilinos, igual que la consolidación estándar. Así no haría falta fusionar a mano y se podrían desinstalar `account_invoice_merge` y `account_invoice_merge_ee`, tras comprobar que no se usan para otras facturas, como las de proveedor.
- Odoo 19 estándar **no fusiona facturas ya creadas**. Solo consolida al crearlas: casilla *Facturación consolidada* al facturar pedidos y ajuste *Consolidar facturas de suscripciones*.
- Revisar recursos: dos instancias con 4 workers cada una, `limit_memory_hard` de 5 GB por worker, unos 8 GB de RAM y sin swap. Conviene bajar `limit_memory_hard` o reducir los workers de las demos.
