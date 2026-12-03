import secrets

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class EddbQuoteRequest(models.Model):
    """Inquiry cart header.

    One record per website visitor cart / inquiry. Instead of a ``sale.order``,
    a quote request is dispatched to the agents and suppliers linked to the
    devices it contains (see ``eddb.quote.request.recipient``).
    """

    _name = "eddb.quote.request"
    _description = "Energy Device Quote Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    # === FIELDS ===#

    name = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("answered", "Answered"),
            ("closed", "Closed"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        required=True,
        tracking=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Requester",
        required=True,
        index="btree_not_null",
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        index=True,
        default=lambda self: self.env.company,
    )
    website_id = fields.Many2one(
        "website",
        string="Website",
        readonly=True,
        help="Website through which this quote request was created.",
    )
    access_token = fields.Char(
        string="Access Token",
        copy=False,
        readonly=True,
        default=lambda self: self._default_access_token(),
    )
    date = fields.Datetime(
        string="Request Date",
        default=fields.Datetime.now,
        required=True,
    )
    note = fields.Text(string="Internal Note")
    line_ids = fields.One2many(
        "eddb.quote.request.line",
        "request_id",
        string="Devices",
        copy=True,
    )
    recipient_ids = fields.One2many(
        "eddb.quote.request.recipient",
        "request_id",
        string="Recipients",
        copy=True,
    )
    device_count = fields.Integer(string="Device Count", compute="_compute_counts")
    recipient_count = fields.Integer(string="Recipient Count", compute="_compute_counts")
    cart_quantity = fields.Integer(string="Total Quantity", compute="_compute_counts")

    # === DEFAULTS ===#

    def _default_access_token(self):
        return secrets.token_urlsafe(32)

    # === COMPUTE METHODS ===#

    @api.depends("line_ids", "line_ids.quantity", "recipient_ids")
    def _compute_counts(self):
        for request in self:
            request.device_count = len(request.line_ids)
            request.recipient_count = len(request.recipient_ids)
            request.cart_quantity = int(sum(request.line_ids.mapped("quantity")))

    # === CRUD METHODS ===#

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("eddb.quote.request") or _("New")
                )
        return super().create(vals_list)

    # === CART / BUSINESS METHODS ===#

    def _add_device(self, device, quantity=1.0, note=None):
        """Add a device to the inquiry, upserting the matching line.

        This is the frontend "add to cart" entry point. ``device`` is a
        ``product.template.eddb`` record; the delegated ``product.template`` /
        ``product.product`` are reachable through ``device.product_tmpl_id``.

        :param product.template.eddb device: the device to add.
        :param float quantity: quantity to add (increments an existing line).
        :param str note: optional per-line note.
        :return: the created or updated ``eddb.quote.request.line``.
        :rtype: eddb.quote.request.line
        """
        self.ensure_one()
        line = self.line_ids.filtered(lambda line: line.eddb_device_id == device)[:1]
        if line:
            line.quantity += quantity
            if note:
                line.note = "\n".join(filter(None, [line.note, note]))
            return line
        return self.env["eddb.quote.request.line"].create({
            "request_id": self.id,
            "eddb_device_id": device.id,
            "quantity": quantity,
            "note": note,
        })

    def _update_line_quantity(self, line, quantity):
        """Set the quantity of an existing line, deleting it when ``quantity <= 0``."""
        self.ensure_one()
        if quantity <= 0:
            line.unlink()
            return self.env["eddb.quote.request.line"]
        line.quantity = quantity
        return line

    def _get_recipient_candidates(self):
        """Return the ``res.partner.eddb`` records linked to the requested devices.

        Manufacturers, suppliers and agents of every device are gathered once,
        de-duplicated, as the default set of recipients.
        """
        self.ensure_one()
        candidates = self.env["res.partner.eddb"]
        for line in self.line_ids:
            device = line.eddb_device_id
            candidates |= device.eddb_partner_manufacturer_id
            candidates |= device.eddb_partner_supplier_ids
            candidates |= device.eddb_partner_agent_ids
        return candidates

    def _populate_recipients(self):
        """Create the missing recipient rows from the device partners."""
        self.ensure_one()
        Recipient = self.env["eddb.quote.request.recipient"]
        existing = self.recipient_ids.partner_id
        for partner in self._get_recipient_candidates() - existing:
            Recipient.create({
                "request_id": self.id,
                "partner_id": partner.id,
            })

    # === ACTIONS ===#

    def action_populate_recipients(self):
        """(Re)build the recipient list from the requested devices' partners."""
        self._populate_recipients()

    def action_submit(self):
        for request in self:
            if not request.line_ids:
                raise UserError(_("Add at least one device before submitting the request."))
            request._populate_recipients()
            request.recipient_ids.filtered(
                lambda recipient: recipient.state == "pending"
            ).action_mark_sent()
            request.state = "submitted"

    def action_mark_answered(self):
        self.filtered(lambda request: request.state == "submitted").state = "answered"

    def action_close(self):
        self.filtered(lambda request: request.state != "cancelled").state = "closed"

    def action_cancel(self):
        self.filtered(lambda request: request.state != "closed").state = "cancelled"

    def action_reset_draft(self):
        self.filtered(lambda request: request.state == "cancelled").state = "draft"
