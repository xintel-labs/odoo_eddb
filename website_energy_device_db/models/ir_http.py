from odoo import models
from odoo.http import request
from odoo.tools import lazy


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _frontend_pre_dispatch(cls):
        super()._frontend_pre_dispatch()
        # Lazy so the query only runs when a component actually reads the cart.
        website = request.env.website
        request.eddb_cart = lazy(website._get_and_cache_eddb_quote)
