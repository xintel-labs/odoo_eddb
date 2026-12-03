from odoo import models

QUOTES_ENTRY_XMLID = "website_energy_device_db.portal_entry_eddb_quotes"
INCOMING_ENTRY_XMLID = "website_energy_device_db.portal_entry_eddb_incoming"
SUPPLIERS_AGENTS_GROUP = "nexus_energy_device_db.group_eddb_suppliers_agents"


class PortalEntry(models.Model):
    _inherit = "portal.entry"

    def _filter_visible_portal_cards(self):
        """Control which quote-request cards show on the portal home (/my).

        - The customer "Quote Requests" card is shown to every signed-in user.
        - The "Incoming Quote Requests" card is only shown to agents/suppliers.
        """
        visible_entries = super()._filter_visible_portal_cards()

        quotes_entry = self.env.ref(QUOTES_ENTRY_XMLID, raise_if_not_found=False)
        if quotes_entry and quotes_entry in self:
            visible_entries |= quotes_entry

        incoming_entry = self.env.ref(INCOMING_ENTRY_XMLID, raise_if_not_found=False)
        if (
            incoming_entry
            and incoming_entry in self
            and self.env.user.has_group(SUPPLIERS_AGENTS_GROUP)
        ):
            visible_entries |= incoming_entry

        return visible_entries
