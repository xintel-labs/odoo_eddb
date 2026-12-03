from odoo import http
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal


class EddbQuotePortal(CustomerPortal):
    """Portal pages for customers and for agents/suppliers."""

    # === CUSTOMER ===#

    @http.route(["/my/eddb_quotes"], type="http", auth="user", website=True)
    def portal_my_eddb_quotes(self, **kwargs):
        """List the quote requests submitted by the current customer."""
        partner = request.env.user.partner_id
        quote_requests = (
            request.env["eddb.quote.request"]
            .sudo()
            .search(
                [("partner_id", "child_of", partner.commercial_partner_id.id)],
                order="date desc, id desc",
                limit=80,
            )
        )
        values = self._prepare_portal_layout_values()
        values.update({
            "page_name": "eddb_quotes",
            "quote_requests": quote_requests,
        })
        return request.render(
            "website_energy_device_db.portal_my_eddb_quotes", values
        )

    # === AGENT / SUPPLIER ===#

    @http.route(["/my/eddb_incoming"], type="http", auth="user", website=True)
    def portal_my_eddb_incoming(self, **kwargs):
        """List the quote requests addressed to the current agent/supplier."""
        partner = request.env.user.partner_id
        recipients = (
            request.env["eddb.quote.request.recipient"]
            .sudo()
            .search(
                [("partner_id.partner_id", "=", partner.id)],
                order="create_date desc, id desc",
                limit=80,
            )
        )
        values = self._prepare_portal_layout_values()
        values.update({
            "page_name": "eddb_incoming",
            "recipients": recipients,
        })
        return request.render(
            "website_energy_device_db.portal_my_eddb_incoming", values
        )
