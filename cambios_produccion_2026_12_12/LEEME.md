# Cambios en producción (inmopolt) — 12/12/2026

> **BORRAR ESTA CARPETA A PARTIR DEL 12/02/2027.**
> Es documentación temporal para poder retomar o deshacer los cambios de este día.
> Si en esa fecha no ha habido incidencias, elimínala con un commit `[REM]`, como se hizo con `regularizacion_facturas_2026_12`.

- **Servidor:** el de producción de inmopolt. Los datos de acceso no se ponen aquí porque el repositorio es público.
- **Odoo:** configuración `odoo-inmopolt.conf`, servicio `odoo-inmopolt`.
- **Base de datos:** `inmopolt` (Odoo 19 Enterprise), web id 1, compañía id 1.

Los cambios 2 a 5 se hicieron **directamente en la base de datos de producción**. No están en el código de ningún módulo; esta carpeta es el único registro.
Las copias de seguridad están en `backups/` y también en `/root/` del servidor.

**Lo que queda por hacer está al principio, en [Pendiente](#pendiente).**

---

## Pendiente

Estado revisado el 14/12/2026, por orden de prioridad.

1. **Seguridad (urgente).** Hay un incidente de seguridad del 13–14/12 que no afecta a la base `inmopolt`. Los detalles y las acciones están en `PRIVADO_incidente_seguridad_2026_12_13.md`, junto a este fichero. Ese fichero no está en git (está en `.gitignore`) y solo existe en la copia local de quien lo creó.
2. **Repositorio público.** `antoniocanovas/addons-inmo` es público. Hay que decidir si se hace privado; el historial contiene datos de acceso al servidor que se quitaron de este fichero el 14/12.
3. **Acción 631 (apartado 2).** Todavía no se ha creado ningún recibo de propietario desde el cambio. Comprobar con el primero que la línea lleva el periodo del alquiler ("Cuota alquiler / 1 Mes … hasta …").
4. **PDF guardados (apartado 1).** 4.968 recibos de los diarios de inquilino y propietario tienen PDF guardado, que es el que se descarga en el portal. Los generados antes de quitar los títulos (commits de julio y agosto de 2026) pueden seguir mostrando "Factura". Decidir si se regeneran o se dejan.
5. **Pie de la web en inglés (apartado 3b).** Es entero el texto de ejemplo de Odoo. Traducirlo o quitar el inglés de la web.
6. **`server_action_mass_edit`.**
   - Comprobar que la edición masiva funciona con la versión de OCA (`server-ux`, 19.0.1.0.2), que sustituye a la 19.0.1.1.0 que había.
   - Borrar en el servidor la carpeta que queda en `addons-inmo/server_action_mass_edit/`: solo tiene `__pycache__` y no se usa.
7. **Formulario del ticket (apartado 4).** Abrir un ticket con un usuario y comprobar a la vista que aparecen Inmueble, Contrato, Ticket enlazado, Documentos y los botones de seguidores. La comprobación técnica ya está hecha.
8. **A futuro:**
   - Los datos de contacto de la web están escritos a mano (apartado 3b). Si cambian en la compañía, hay que cambiarlos también en la web.
   - El contador de tickets del inmueble usa `read_group`, que está obsoleto (apartado 4).
   - Odoo avisa de que `/xmlrpc` y `/jsonrpc` se eliminan en Odoo 22.
9. **12/02/2027:** borrar esta carpeta.

---

## 1. Informe de factura: títulos en el portal (código del repo, desplegado el 12/12)

**Problema.** El cambio anterior (commits `6452590` y `264e871`) quitaba "Factura", "Factura borrador", "Factura cancelada" y "Factura de proveedor" del PDF de los recibos de los diarios de propietario e inquilino (`company.pnt_journal_propietario_id` / `pnt_journal_inquilino_id`).
En el portal (`/my/invoices/<id>`), las facturas sin PDF generado (`invoice_pdf_report_id` vacío) se muestran en modo proforma (`proforma_invoice=True`), tanto en la vista previa como en la descarga. Ese modo usa otra rama de títulos ("Factura proforma"…) que no estaba cubierta.

**Cambio.** `custom_inmopolt/views/report_invoice_views.xml`, vista `report_invoice_document_hide_title_recibos`. Se añaden 4 xpaths con la misma condición de diario: `proforma_invoice_title`, `draft_proforma_invoice_title`, `cancelled_proforma_invoice_title` y `proforma_vendor_bill_title`.

La versión del módulo pasa a `19.0.1.0.2`.

**Desplegado** el 12/12 a las 11:33 (`git pull` + `-u custom_inmopolt`).
**Comprobado:** en modo normal y en proforma, RECIN/2026/003942 (inquilino, sin PDF guardado) y RECPR/2026/003566 (propietario) muestran solo el número. Una factura normal (FV1/26/002696) sigue mostrando "Factura" y "Factura proforma".

**Cambios del mismo commit:**
- Se borra del repositorio la copia de `server_action_mass_edit/`. En el servidor el módulo está instalado, pero Odoo lo carga desde `/opt/odoo/other-addons/server_action_mass_edit`, que va antes en `addons_path`, así que la copia de `addons-inmo` no se usaba.
- Se añade `.gitignore` para `__pycache__`.

**Limitación.** Si una factura ya tiene el PDF guardado (`invoice_pdf_report_id`), el portal descarga ese adjunto tal cual. Si se generó antes del cambio, seguirá mostrando "Factura" hasta que se borre el adjunto y se vuelva a generar.

---

## 2. Acción de servidor 631: descripción de la línea en el recibo de propietario

**Acción:** id 631, "=> Crear recibo de propietario desde el de inquilino" (`account.move`). Crea el `in_invoice` del propietario en el diario 9 a partir del recibo del inquilino.

**Problema.** Las líneas del recibo de propietario se creaban con `'name': li.product_id.name`. Se perdía la descripción de la línea de origen, que contiene el periodo del alquiler. Ejemplo: RECIN/2026/003941 tenía "Cuota alquiler / 1 Mes 11/12/2026 hasta 31/12/2026", y el recibo de propietario solo "Cuota alquiler".

**Cambio** (en los dos bloques, importes negativos y positivos). La línea original queda comentada:

```python
#          'name': li.product_id.name,
          'name': li.name or li.product_id.name,
```

- Se hizo con SQL (`replace` sobre `ir_act_server.code`).
- Se comprobó que el código resultante compila en Python.
- Solo afecta a los recibos que se creen a partir de ahora.

**Verificar** con el próximo recibo de propietario que se cree.

**Deshacer:** descomentar la línea original y borrar la nueva, en Ajustes > Técnico > Acciones de servidor > 631. El código completo anterior está en `backups/ir_act_server_631_backup_20261212.py`.

---

## 3. Web: teléfono genérico → teléfono de la compañía (+34 910 07 50 57)

**Problema.** Las plantillas de la web tenían teléfonos de ejemplo de Odoo escritos a mano. No se leen de `res.company.phone`.

**Cambios** (en todos los idiomas: `es_ES`, `en_US` y `_en_US`):

| Vista | Clave | Antes | Después |
|---|---|---|---|
| **5740 (nueva)** | `website.contactus`, específica de la web 1 | `+1 555-555-5556` | `+34 910 07 50 57` |
| 3872 | `website.footer_custom` (web 1) | es: `+34 607 98 71 71`; en: `+1 (650) 555-0111` | `+34 910 07 50 57` (`tel:+34910075057`) |
| 5736 | `website.header_text_element` (web 1) | en: `+1 555-555-5556` en la variante activa; es: solo en variantes no usadas | `+34 910 07 50 57` en todas las variantes |

- **Vista 5740.** Se creó como copia de la vista genérica 3561, con el mismo mecanismo que el editor web (`write` con `website_id=1`). Así no se pierde al actualizar `website`. La genérica 3561 no se ha tocado.
- **Script utilizado:** `cambio_telefono_web.py` y `cambio_telefono_cabecera.py`, ejecutados con `odoo-bin shell`.
- **Comprobado:** se renderizaron `/`, `/contactus`, `/en_US` y `/en_US/contactus`. Solo aparece el 910 07 50 57.
- **Copias:** `backups/ir_ui_view_telefono_web_backup_20261212.json` (3561 y 3872, antes del cambio) y `backups/ir_ui_view_5736_cabecera_backup_20261212.json`.

**Deshacer:**
- Contacto: borrar la vista 5740 (la web vuelve a usar la genérica 3561).
- Pie y cabecera: restaurar `arch_db` desde los JSON de `backups/`.
- Después, limpiar la caché de plantillas (`env.registry.clear_cache('templates')` + `signal_changes()`) o reiniciar Odoo.

### 3b. Web: nombre, dirección y correo de ejemplo → datos de la compañía

| Vista | Antes | Después |
|---|---|---|
| 5740 `website.contactus` (columna lateral) | "My Company" / "Mi Compañía", "3575 Fake Buena Vista Avenue", "info@yourcompany.example.com" / "info@sucompañía.example.com" | "INMOPOLT Gestión Inmobiliaria S.L.", "Avenida Juan Carlos I, 68, 30700 Torre Pacheco (Murcia)", "info@inmopolt.com" |
| 3872 `website.footer_custom` (solo `en_US`) | `info@yourcompany.example.com` (texto y `mailto:`) | `info@inmopolt.com` |
| 5736 `website.header_text_element` (todos los idiomas, variantes no usadas) | `info@yourcompany.example.com` / `info@sucompañía.example.com` | `info@inmopolt.com` |

- Los datos salen de la ficha de la compañía (`res.partner` de la compañía 1). Siguen escritos a mano en la plantilla: si cambian en la ficha, hay que cambiarlos aquí también.
- **Scripts utilizados:** `cambio_contacto_datos.py` y `cambio_correo_web.py`.
- **Copias:** `backups/ir_ui_view_5740_contacto_backup_20261212.json` y `backups/ir_ui_view_correo_web_backup_20261212.json` (3872 y 5736 después del cambio de teléfono y antes del de correo).
- **Comprobado:** en `/`, `/contactus`, `/en_US` y `/en_US/contactus` no queda ningún dato de ejemplo (teléfono, correo, dirección ni nombre).

**Pendiente de decidir.** El **pie en inglés** (`en_US` de la vista 3872) sigue siendo entero el texto de ejemplo de Odoo, nunca traducido: "We are a team of passionate people…" y enlaces "Products" / "Services" que no existen en la versión española. Hay que traducir al inglés el texto del pie en español, con el editor web en inglés, o quitar el inglés de los idiomas de la web si no se usa.

---

## 4. Helpdesk: campo Inmueble y botones en el formulario del ticket

**Problema.** La vista de Studio **2610** (`studio_customization.odoo_studio_helpdesk_59bf23b7-…`, hereda de `helpdesk.ticket.form`) quedó **desactivada** en la migración a v19 (13/06/2026). El formulario del ticket perdió:
- Inmueble (`x_inmueble_id`) y Contrato (`x_contrato_id`, filtrado por el inmueble);
- Ticket enlazado;
- Documentos Cloud y "Documentos Cloud del ticket relacionado";
- los botones "Cliente como seguidor" (acción 538) y "Propietario como seguidor" (acción 534).

Los datos no se perdieron: 4.371 de 4.451 tickets tienen inmueble. El botón **Tickets** de la ficha de inmueble (vista 2608, acción 527, contador `x_x_inmueble_id__helpdesk_ticket_count`) seguía funcionando.

**Causa.** Los botones se colocaban después de `//button[@name='action_get_attachment_tree_view']`, que ya no existe en v19. Además, un botón llamaba a `open_customer_tickets`, que tampoco existe (v19 ya trae el botón nativo `action_open_helpdesk_ticket`).

**Cambio en la vista 2610** (script `fix_helpdesk_2610.py`):
- Las dos xpaths de los botones de seguidores pasan a `//div[@name='button_box']` con `position="inside"`.
- Se elimina el bloque del botón `open_customer_tickets`.
- Los campos se quedan igual.
- Se activa la vista con un `write` del ORM, que la valida.

**Comprobado:** `get_view` del formulario contiene todos los campos y botones anteriores y el botón nativo de tickets del cliente.

**Deshacer:** restaurar `arch_db` y `active=False` desde `backups/ir_ui_view_2610_helpdesk_backup_20261212.json`, o simplemente archivar la vista 2610.

**Nota.** El contador del botón Tickets del inmueble usa `read_group`, que en v19 está obsoleto pero funciona. Si una versión futura lo elimina, habrá que cambiarlo por `_read_group`.

---

## 5. Errores del log al actualizar: filas huérfanas y etiquetas repetidas

Al actualizar `custom_inmopolt` (11:33) el log mostró estos errores, que venían de antes:

```
ERROR odoo.schema: column "x_contrato_id" of relation "x_drivedoc_contrato_rel" contains null values
ERROR odoo.schema: column "x_ticket_id" of relation "x_drivedoc_ticket_rel" contains null values
WARNING ir_model: Two fields (x_con_aseos_id, x_aseos_id) of crm.lead() have the same label: Aseos.
```

**5a. Filas huérfanas en las tablas que enlazan documentos de Drive con tickets y contratos.** Los campos `x_ticket_id` y `x_contrato_id` son obligatorios, pero había 6 filas vacías, restos de tickets o contratos borrados en 2022 y 2023 que no se veían en ningún sitio:
- en `x_drivedoc_ticket_rel`: ids 279 y 300;
- en `x_drivedoc_contrato_rel`: ids 266, 275, 278 y 295.

Se han borrado y se ha añadido el `NOT NULL` que Odoo intentaba crear. Desaparecen los dos errores y el aviso "Missing not-null constraint" de cada arranque. Los documentos (`x_drivedocs`) no se tocan.

**5b. Etiquetas repetidas en `crm.lead`.** Son 7 parejas de campos de Studio del formulario de oportunidad (vista 3504, pestaña Inmueble). Cada pareja tiene un campo en la columna "Requerimientos" (lo que pide el cliente) y otro en "Esta propuesta" (lo que ofrece el inmueble). Se renombran las etiquetas (`es_ES` y `en_US`):

| Requerimiento | Propuesta |
|---|---|
| `x_para_alquiler_id` → Alquiler (requerimiento) | `x_con_para_alquiler_id` → Alquiler (propuesta) |
| `x_aseos_id` → Aseos (requerimiento) | `x_con_aseos_id` → Aseos (propuesta) |
| `x_habitaciones_id` → Habitaciones (requerimiento) | `x_con_habitaciones_id` → Habitaciones (propuesta) |
| `x_tipo_inmueble_id` → Tipo de inmueble (requerimiento) | `x_con_tipo_inmueble_id` → Tipo de inmueble (propuesta) |
| `x_para_vacacional` → Vacacional (requerimiento) | `x_con_para_vacacional_id` → Vacacional (propuesta) |
| `x_para_comprar_id` → Venta (requerimiento) | `x_con_para_comprar_id` → Venta (propuesta) |
| `x_zona_id` → Zona (requerimiento) | `x_con_zona_id` → Zona (propuesta) |

`type` / `x_tipo`, que comparten la etiqueta "Tipo", no se tocan: son campos distintos, uno estándar y otro de Studio.

- **Script:** `limpieza_rel_y_etiquetas.py`.
- **Copia:** `backups/limpieza_rel_y_etiquetas_backup_20261212.json` (las 6 filas borradas y las etiquetas anteriores).
- **Comprobado:** en una shell nueva ya no aparecen los avisos de estas tablas. Las etiquetas salen bien, los formularios de CRM y del ticket cargan, y el servicio no registra errores.

**Deshacer:** volver a insertar las filas desde el JSON (antes hay que quitar el `NOT NULL`, porque las filas tienen el campo vacío) y restaurar `field_description` desde el JSON.

Sigue saliendo el aviso `Missing not-null constraint on sale.order.log.amount_signed`. Es del módulo estándar de suscripciones; no hay que hacer nada.

---

## Contenido de esta carpeta

| Fichero | Qué es |
|---|---|
| `LEEME.md` | Este documento |
| `cambio_telefono_web.py` | Script de shell de Odoo: página de Contacto (5740) y pie (3872) |
| `cambio_telefono_cabecera.py` | Script de shell de Odoo: cabecera (5736) |
| `cambio_contacto_datos.py` | Script de shell de Odoo: nombre, dirección y correo en Contacto (5740) |
| `cambio_correo_web.py` | Script de shell de Odoo: correo en el pie (3872) y la cabecera (5736) |
| `fix_helpdesk_2610.py` | Script de shell de Odoo: corrección y activación de la vista 2610 |
| `limpieza_rel_y_etiquetas.py` | Script de shell de Odoo: filas huérfanas de documentos y etiquetas de `crm.lead` |
| `backups/` | Estado anterior de la acción 631, de las vistas 3561, 3872, 5736, 5740 y 2610, de las 6 filas borradas y de las etiquetas de `crm.lead` (también en `/root/` del servidor) |

Los scripts ya se han ejecutado; **no volver a lanzarlos**. Para ejecutar uno:

```
sudo -u odoo /usr/bin/python3 /opt/odoo/odoo/odoo-bin shell -c /etc/odoo/odoo-inmopolt.conf --no-http --workers=0 --max-cron-threads=0 < script.py
```
