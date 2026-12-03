from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request


class EddbQuoteController(http.Controller):
    """Public frontend for the Energy Device Database quote-request cart."""

    # === CATALOGUE ===#

    @http.route("/eddb", type="http", auth="public", website=True, sitemap=True)
    def eddb_catalogue(self, device_type=None, manufacturer=None, **kwargs):
        """List the energy devices available for quotation, with optional filters."""
        try:
            device_type_id = int(device_type) if device_type else None
        except (TypeError, ValueError):
            device_type_id = None
        try:
            manufacturer_id = int(manufacturer) if manufacturer else None
        except (TypeError, ValueError):
            manufacturer_id = None

        # Only devices whose device type is published on the website.
        domain: list[tuple[str, str, object]] = [
            ("eddb_device_type_id.eddb_show_in_website", "=", True)
        ]
        if device_type_id:
            domain.append(("eddb_device_type_id", "=", device_type_id))
        if manufacturer_id:
            domain.append(("eddb_partner_manufacturer_id", "=", manufacturer_id))

        EddbDevice = request.env["product.template.eddb"].sudo()
        devices = EddbDevice.search(domain, order="name", limit=200)
        return request.render(
            "website_energy_device_db.eddb_catalogue",
            {
                "devices": devices,
                "device_types": request.env["product.template.eddb.device_type"]
                .sudo()
                .search([("eddb_show_in_website", "=", True)], order="name"),
                "manufacturers": request.env["res.partner.eddb"]
                .sudo()
                .search([("eddb_partner_type", "=", "manufacturer")], order="name"),
                "selected_device_type": device_type_id,
                "selected_manufacturer": manufacturer_id,
            },
        )

    @http.route(
        "/eddb/device/<int:device_id>",
        type="http",
        auth="public",
        website=True,
        sitemap=False,
    )
    def eddb_device(self, device_id, **kwargs):
        """Render the detail page of a single energy device."""
        device = (
            request.env["product.template.eddb"].sudo().browse(device_id).exists()
        )
        if not device:
            raise NotFound()
        return request.render(
            "website_energy_device_db.eddb_device_detail",
            {
                "device": device,
                "description": (
                    device.description_ecommerce
                    or device.description_sale
                    or device.description
                ),
            },
        )

    # === QUOTE REQUEST CART ===#

    @http.route("/eddb/quote", type="http", auth="public", website=True, sitemap=False)
    def eddb_quote(self, **kwargs):
        """Render the quote-request cart."""
        return request.render(
            "website_energy_device_db.eddb_quote_cart",
            {"quote": request.eddb_cart},
        )

    @http.route(
        "/eddb/quote/add",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        sitemap=False,
    )
    def eddb_quote_add(self, device_id=None, quantity=1, **kwargs):
        """Add a device to the cart, creating the cart on first use."""
        quote = request.eddb_cart or request.env.website._create_eddb_quote()
        device = (
            request.env["product.template.eddb"].sudo().browse(int(device_id)).exists()
            if device_id
            else request.env["product.template.eddb"]
        )
        if device:
            quote._add_device(device, quantity=float(quantity or 1))
        return request.redirect("/eddb/quote")

    @http.route(
        "/eddb/quote/update",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        sitemap=False,
    )
    def eddb_quote_update(self, line_id=None, quantity=0, **kwargs):
        """Update a line quantity (0 or less removes it)."""
        quote = request.eddb_cart
        if quote and line_id:
            line = quote.line_ids.filtered(lambda line: line.id == int(line_id))
            quote._update_line_quantity(line, float(quantity or 0))
        return request.redirect("/eddb/quote")

    @http.route(
        "/eddb/quote/submit",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        sitemap=False,
    )
    def eddb_quote_submit(self, **kwargs):
        """Submit the cart and dispatch it to the device partners."""
        quote = request.eddb_cart
        if not (quote and quote.line_ids):
            return request.redirect("/eddb/quote")
        quote.action_submit()
        reference = quote.name
        request.env.website.eddb_quote_reset()
        return request.redirect(f"/eddb/quote/thank-you?reference={reference}")

    @http.route(
        "/eddb/quote/thank-you",
        type="http",
        auth="public",
        website=True,
        sitemap=False,
    )
    def eddb_quote_thanks(self, reference=None, **kwargs):
        """Confirmation page after submitting a quote request."""
        return request.render(
            "website_energy_device_db.eddb_quote_thanks", {"reference": reference}
        )
