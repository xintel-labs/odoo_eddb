from odoo import models
from odoo.http import request

EDDB_QUOTE_SESSION_KEY = "eddb_quote_request_id"


class Website(models.Model):
    _inherit = "website"

    # === QUOTE REQUEST (frontend cart) ===#

    def _get_and_cache_eddb_quote(self):
        """Return the session's current draft quote request.

        The quote request is stored in the session (``eddb_quote_request_id``),
        which makes it a per-visitor cart independent of any login state. When
        the customer logs in, the cart is rebound to their partner so it can be
        traced back to them.

        Note: self.ensure_one()

        :return: the current draft quote request, or an empty recordset.
        :rtype: eddb.quote.request (sudoed)
        """
        self.ensure_one()

        QuoteSudo = self.env["eddb.quote.request"].sudo()
        quote_id = request.session.get(EDDB_QUOTE_SESSION_KEY)
        if not quote_id:
            return QuoteSudo

        quote_sudo = QuoteSudo.browse(int(quote_id)).exists()
        if not quote_sudo or quote_sudo.state != "draft" or quote_sudo.website_id != self:
            # Cart is gone, no longer editable, or belongs to another website.
            self.eddb_quote_reset()
            return QuoteSudo

        if (
            not self.env.user._is_public()
            and quote_sudo.partner_id != self.env.user.partner_id
        ):
            quote_sudo.partner_id = self.env.user.partner_id.id
        return quote_sudo

    def _create_eddb_quote(self):
        """Create a new draft quote request for the current visitor and cache it.

        Note: self.ensure_one()

        :return: the newly created quote request.
        :rtype: eddb.quote.request (sudoed)
        """
        self.ensure_one()

        quote_sudo = self.env["eddb.quote.request"].sudo().create({
            "partner_id": self.env.user.partner_id.id,
            "company_id": self.company_id.id,
            "website_id": self.id,
        })
        request.session[EDDB_QUOTE_SESSION_KEY] = quote_sudo.id
        request.eddb_cart = quote_sudo
        return quote_sudo

    def eddb_quote_reset(self):
        """Drop the current quote request from the session (e.g. after submit)."""
        request.session.pop(EDDB_QUOTE_SESSION_KEY, None)
