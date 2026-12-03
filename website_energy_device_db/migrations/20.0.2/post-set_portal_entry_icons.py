"""Give the EDDB portal cards the same icons as their closest standard apps.

- "Quote Requests"          -> sale's "Your Orders" icon (sale/static/src/img/bag.svg)
- "Incoming Quote Requests" -> purchase's RFQ icon (web/static/img/rfq.svg)

Portal entries are ``noupdate`` records, so editing ``data/portal_entry_data.xml``
alone does not refresh already-created records; this one-shot migration applies
the icons to existing databases.
"""

from odoo import SUPERUSER_ID, api
from odoo.tools import BinaryBytes, file_open

ENTRY_ICONS = {
    "website_energy_device_db.portal_entry_eddb_quotes": "sale/static/src/img/bag.svg",
    "website_energy_device_db.portal_entry_eddb_incoming": "web/static/img/rfq.svg",
}


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for xmlid, icon_path in ENTRY_ICONS.items():
        entry = env.ref(xmlid, raise_if_not_found=False)
        if entry and not entry.image:
            with file_open(icon_path, "rb", env=env) as icon:
                entry.image = BinaryBytes(icon.read())
