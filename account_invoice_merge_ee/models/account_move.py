# Copyright 2024 Puntsistemes S.L.U

from odoo import api, models


class AccountMove(models.Model):
    _inherit = "account.move"

    def _get_invoice_line_key_cols(self):
        fields = super(AccountMove, self)._get_invoice_line_key_cols()
        # En Odoo 19 el periodo facturado vive en deferred_start_date/deferred_end_date
        # (subscription_start_date/end_date ya no existen). Si no se copian, al publicar
        # la factura fusionada la suscripcion no avanza su proxima fecha de factura y el
        # cron vuelve a facturar el mismo periodo.
        subscription_fields = (
            "subscription_id",
            "subscription_mrr",
            "deferred_start_date",
            "deferred_end_date",
        )
        aml_fields = self.env["account.move.line"]._fields
        fields.extend(f for f in subscription_fields if f in aml_fields)
        return fields
