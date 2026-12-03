import re
import unicodedata

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# German umlauts expand to two letters (ADR-002 §2.1.2); every other accent is
# folded to its base letter by the NFKD pass in ``_vendor_slug``.
_TRANSLITERATIONS = {
    'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss',
    'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue',
}


def _vendor_slug(name):
    """Slugify a partner name into a stable vendor id.

    ``FoxESS`` -> ``fox-ess``, ``All in Power`` -> ``all-in-power``,
    ``Citroën`` -> ``citroen``.
    """
    text = name or ''
    for char, repl in _TRANSLITERATIONS.items():
        text = text.replace(char, repl)
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', text)
    text = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1-\2', text)
    text = re.sub(r'[^A-Za-z0-9]+', '-', text)
    return text.strip('-').lower()


class ResPartnerEddb(models.Model):
    _name = 'res.partner.eddb'
    _description = 'Energy Device Partner'
    _inherits = {'res.partner': 'partner_id'}
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Required link to the base partner
    partner_id = fields.Many2one(
        'res.partner',
        string='Partner Reference',
        required=True,
        ondelete='cascade',
    )

    eddb_partner_type = fields.Selection(
        selection=[
            ('manufacturer', 'Manufacturer'),
            ('provider', 'Provider'),
            ('supplier', 'Supplier'),
            ('agent', 'Agent'),
        ],
        string="Partner Type",
        required=True,
    )
    vendor_id = fields.Char(
        string='Vendor ID',
        compute='_compute_vendor_id',
        store=True,
        readonly=False,
        help='Stable, immutable slug used as the adapter folder segment '
             '(e.g. "fox-ess"). Computed from the name when empty; do not '
             'change once published.',
    )
    eddb_device_ids = fields.One2many(
        'product.template.eddb',
        'eddb_partner_manufacturer_id',
        string="Manufactured Devices",
    )
    eddb_supplier_partner_ids = fields.Many2many(
            'res.partner.eddb',
            'res_partner_eddb_supplier_rel',  # Unique custom relation table name
            'partner_id',
            'supplier_id',
            string="Suppliers",
            domain="[('eddb_partner_type', '=', 'supplier')]"
        )
    eddb_agent_partner_ids = fields.Many2many(
        'res.partner.eddb',
        'res_partner_eddb_agent_rel',    # Unique custom relation table name
        'partner_id',
        'agent_id',
        string="Agents",
        domain="[('eddb_partner_type', '=', 'agent')]"
    )

    @api.depends('name')
    def _compute_vendor_id(self):
        for partner in self:
            if not partner.vendor_id:
                partner.vendor_id = _vendor_slug(partner.name)

    @api.constrains('vendor_id')
    def _check_vendor_id(self):
        for partner in self:
            if partner.vendor_id and not re.match(
                r'^[a-z0-9][a-z0-9_-]*$', partner.vendor_id,
            ):
                raise ValidationError(_(
                    'Vendor ID must be a lowercase slug '
                    '(a-z, 0-9, "-", "_").'
                ))

    def unlink(self):
        """Delete the delegated ``res.partner`` records as well.

        ``_inherits`` only cascades from the parent to the child, so removing a
        ``res.partner.eddb`` would otherwise leave its ``res.partner`` behind as
        an orphan.
        """
        partners = self.mapped('partner_id')
        result = super().unlink()
        partners.unlink()
        return result
