import secrets

from odoo import fields, models


class EddbQuoteRequestRecipient(models.Model):
    """Dispatch of a quote request to a single agent / supplier.

    Created (typically automatically on submit) for every ``res.partner.eddb``
    linked to the requested devices, so each recipient can be tracked
    independently from pending to answered or declined.
    """

    _name = "eddb.quote.request.recipient"
    _description = "Energy Device Quote Request Recipient"
    _order = "request_id, id"

    request_id = fields.Many2one(
        "eddb.quote.request",
        string="Quote Request",
        required=True,
        ondelete="cascade",
        index=True,
    )
    partner_id = fields.Many2one(
        "res.partner.eddb",
        string="Agent / Supplier",
        required=True,
        ondelete="cascade",
    )
    partner_type = fields.Selection(
        string="Type",
        related="partner_id.eddb_partner_type",
        store=True,
        readonly=True,
    )
    state = fields.Selection(
        selection=[
            ("pending", "Pending"),
            ("sent", "Sent"),
            ("answered", "Answered"),
            ("declined", "Declined"),
        ],
        default="pending",
        required=True,
    )
    sent_date = fields.Datetime(string="Sent On", readonly=True)
    response_date = fields.Datetime(string="Responded On", readonly=True)
    response_note = fields.Text(string="Response Note")
    access_token = fields.Char(
        string="Access Token",
        copy=False,
        readonly=True,
        default=lambda self: self._default_access_token(),
    )

    _request_partner_unique = models.Constraint(
        "unique(request_id, partner_id)",
        "This agent/supplier is already a recipient of this quote request.",
    )

    def _default_access_token(self):
        return secrets.token_urlsafe(32)

    # === ACTIONS ===#

    def action_mark_sent(self):
        self.filtered(lambda recipient: recipient.state == "pending").write({
            "state": "sent",
            "sent_date": fields.Datetime.now(),
        })

    def action_mark_answered(self):
        self.filtered(lambda recipient: recipient.state == "sent").write({
            "state": "answered",
            "response_date": fields.Datetime.now(),
        })

    def action_decline(self):
        self.filtered(lambda recipient: recipient.state == "sent").write({
            "state": "declined",
            "response_date": fields.Datetime.now(),
        })
