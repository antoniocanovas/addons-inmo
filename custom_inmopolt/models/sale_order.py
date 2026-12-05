import logging
from datetime import date

from odoo import api, models

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    @api.onchange('client_order_ref')
    def _onchange_client_order_ref(self):
        """
        Cada vez que el usuario cambie la referencia en la pantalla,
        el nombre se actualizará automáticamente en tiempo real.
        """
        for order in self:
            if not order.name:
                continue

            # 1. Limpiamos cualquier referencia vieja que ya estuviera en el nombre
            nombre_base = order.name
            if " - " in nombre_base:
                # Separamos por el primer " - " para recuperar el código original (ej: SO001)
                nombre_base = nombre_base.split(" - ", 1)[0]

            # 2. Si hay una nueva referencia, la pegamos. Si la borraron, dejamos el nombre base limpio.
            if order.client_order_ref:
                order.name = f"{nombre_base} - {order.client_order_ref}"
            else:
                order.name = nombre_base

    def _inmopolt_period_already_invoiced(self):
        """ Devuelve True si la suscripción tiene una factura publicada que cubre el periodo
        de next_invoice_date pero no ha hecho avanzar la fecha: líneas recurrentes sin
        deferred_end_date (p. ej. facturas fusionadas) con fecha >= next_invoice_date.
        Las líneas con periodo ya las tiene en cuenta el estándar al publicar.
        """
        self.ensure_one()
        lines = self.env['account.move.line'].search([
            ('subscription_id', '=', self.id),
            ('parent_state', '=', 'posted'),
            ('move_type', '=', 'out_invoice'),
            ('display_type', '=', 'product'),
            ('deferred_end_date', '=', False),
            ('date', '>=', self.next_invoice_date),
        ])
        lines = lines.filtered(
            lambda l: l.move_id.payment_state != 'reversed'
            and l.sale_line_ids.filtered('recurring_invoice')
        )
        return bool(lines)

    def inmopolt_create_subscription_invoices(self):
        # Crear y confirmar recibos de inquilinos hasta fecha hoy y los de otros diarios dejar en borrador.
        # Se factura cada suscripción por separado (no consolida), aunque esté activa la consolidación.
        diarioinquilinos = self.env.company.pnt_journal_inquilino_id
        in_cron = bool(self.env.context.get('ir_cron_progress_id'))
        IrCron = self.env['ir.cron']

        # Suscripciones con líneas, en vigor, con renovación de hoy o anterior de cualquier diario:
        subscriptions = self.env['sale.order'].search([
            ('is_subscription', '=', True),
            ('state', '=', 'sale'),
            ('subscription_state', '=', '3_progress'),
            ('next_invoice_date', '!=', False),
            ('next_invoice_date', '<=', date.today()),
            ('order_line', '!=', False),
            ('amount_untaxed', '>', 0),
        ])

        # Suscripciones con facturas en borrador: el estándar corta si existen ya que no puede calcular el periodo.
        subs_with_draft = self.env['account.move.line'].search([
            ('subscription_id', 'in', subscriptions.ids),
            ('parent_state', '=', 'draft'),
        ]).subscription_id
        subscriptions -= subs_with_draft

        if in_cron:
            IrCron._commit_progress(remaining=len(subscriptions))

        created = self.env['account.move']
        skipped_invoiced = self.env['sale.order']
        errors = self.env['sale.order']
        for sub in subscriptions:
            try:
                with self.env.cr.savepoint():
                    # Para resolver incidencia 04/11/24 de un contrato con fecha de fin pero en vigor, corta el proceso:
                    if sub.end_date and sub.end_date < sub.next_invoice_date:
                        pass
                    elif sub._inmopolt_period_already_invoiced():
                        # Evita duplicar: hay una factura publicada del periodo que no movió la fecha.
                        skipped_invoiced |= sub
                    else:
                        sub.order_line._reset_subscription_qty_to_invoice()
                        invoices = sub._create_invoices(final=True)
                        # En Odoo 19 los diarios de tipo cash/bank generan out_receipt en vez de out_invoice:
                        invoices.filtered(lambda m: m.move_type == 'out_receipt').write({'move_type': 'out_invoice'})
                        # Confirmar solo las facturas del diario de inquilinos; el resto quedan en borrador:
                        for invoice in invoices.filtered(lambda m: m.journal_id == diarioinquilinos and m.invoice_line_ids):
                            invoice.action_post()
                        created |= invoices
            except Exception:
                _logger.exception("Inmopolt: error facturando la suscripción %s (id %s)", sub.name, sub.id)
                errors |= sub
            if in_cron:
                # Confirma cada suscripción para no perder el trabajo hecho si algo falla después.
                IrCron._commit_progress(processed=1)

        if skipped_invoiced:
            _logger.warning(
                "Inmopolt: %s suscripciones no facturadas porque ya tienen una factura publicada sin periodo "
                "para su próxima fecha (revisar y corregir manualmente la próxima fecha de factura): %s",
                len(skipped_invoiced), ", ".join(f"{s.name} (id {s.id})" for s in skipped_invoiced))
        if errors:
            _logger.warning("Inmopolt: %s suscripciones con error al facturar: %s",
                            len(errors), ", ".join(str(i) for i in errors.ids))
        _logger.info("Inmopolt: facturas creadas %s (confirmadas %s), omitidas por borrador %s, "
                     "omitidas por periodo ya facturado %s, errores %s",
                     len(created), len(created.filtered(lambda m: m.state == 'posted')),
                     len(subs_with_draft), len(skipped_invoiced), len(errors))
        return created
