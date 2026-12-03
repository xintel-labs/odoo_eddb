from odoo import models


class ProductTemplateEddb(models.Model):
    """Frontend cart helpers for energy devices."""

    _inherit = "product.template.eddb"

    def _prepare_quote_line_values(self, quantity=1.0):
        """Return the values needed to create an ``eddb.quote.request.line``.

        Bridges the EDDB device to the quote-request cart so frontend
        controllers never have to know about the underlying ``product.template``
        delegation.
        """
        self.ensure_one()
        return {
            "eddb_device_id": self.id,
            "quantity": quantity,
            "name": self.name,
        }
