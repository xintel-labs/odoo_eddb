from odoo import fields, models


class EddbQuoteRequestLine(models.Model):
    """A single device requested inside an ``eddb.quote.request``."""

    _name = "eddb.quote.request.line"
    _description = "Energy Device Quote Request Line"
    _order = "request_id, sequence, id"

    request_id = fields.Many2one(
        "eddb.quote.request",
        string="Quote Request",
        required=True,
        ondelete="cascade",
        index=True,
    )
    sequence = fields.Integer(default=10)
    eddb_device_id = fields.Many2one(
        "product.template.eddb",
        string="Device",
        required=True,
        ondelete="restrict",
    )
    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Product Template",
        related="eddb_device_id.product_tmpl_id",
        store=True,
        readonly=True,
    )
    name = fields.Char(
        string="Description",
        related="eddb_device_id.name",
        readonly=True,
    )
    quantity = fields.Float(
        string="Quantity",
        default=1.0,
        required=True,
        digits="Product Unit of Measure",
    )
    note = fields.Text(string="Note")
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="request_id.company_id",
        store=True,
        index=True,
    )

    _quantity_positive = models.Constraint(
        "CHECK(quantity > 0)",
        "The device quantity must be greater than zero.",
    )
