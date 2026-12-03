import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplateEddbDeviceType(models.Model):
    _name = 'product.template.eddb.device_type'
    _description = 'Energy Device Type'
    _order = 'name'
    eddb_device_category_id = fields.Many2one(
        'product.template.eddb.device_category',
        string="Device Category",
        required=False,
    )
    name = fields.Char(string="Device Type Name", required=True)
    description = fields.Char(string="Description")
    eddb_show_in_website = fields.Boolean(
        string="Show Device Type in Website",
        default=True,
        help="Uncheck to hide devices of this type from the website EDDB database.",
    )
    capability_ids = fields.Many2many(
        'product.template.eddb.device_capability',
        'product_tmpl_eddb_devtype_capability_rel',
        'device_type_id',
        'capability_id',
        string="Capabilities",
        help="Capabilities supported by this device type (e.g. EVCC template features).",
    )

class ProductTemplateEddbDeviceCapability(models.Model):
    _name = 'product.template.eddb.device_capability'
    _description = 'Energy Device Capability'
    _order = 'name'

    name = fields.Char(string="Device Capability Name", required=True, help="Capabilities as in EVCC templates")
    description = fields.Char(string="Description")

class ProductTemplateEddbDeviceCategory(models.Model):
    _name = 'product.template.eddb.device_category'
    _description = 'Energy Device Category'
    _order = 'name'

    name = fields.Char(string="Device Category Name", required=True)
    description = fields.Char(string="Description")


class ProductTemplateEddb(models.Model):
    _name = 'product.template.eddb'
    _description = 'Energy Device Product'
    _order = 'name'

    # Delegation inheritance: creates a separate table and delegates
    # fields from product.template via product_tmpl_id
    _inherits = {'product.template': 'product_tmpl_id'}
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Required link to the base product template
    product_tmpl_id = fields.Many2one(
        'product.template',
        string='Product Template Reference',
        required=True,
        ondelete='cascade',
    )

    # EDDB-Specific Fields
    eddb_partner_manufacturer_id = fields.Many2one(
        'res.partner.eddb',
        string="Manufacturer",
        required=True,
        domain="[('eddb_partner_type', 'in', ['manufacturer', 'provider'])]",
    )
    eddb_partner_supplier_ids = fields.Many2many(
        'res.partner.eddb',
        'product_supplier_rel',
        'product_id',
        'supplier_id',
        string="Suppliers",
        domain="[('eddb_partner_type', '=', 'supplier')]",
    )
    eddb_partner_agent_ids = fields.Many2many(
        'res.partner.eddb',
        'product_agent_rel',
        'product_id',
        'agent_id',
        string="Agents",
        domain="[('eddb_partner_type', '=', 'agent')]",
    )
    eddb_device_power_min = fields.Float(string="Power from (kW/h)")
    eddb_device_power_max = fields.Float(string="Power to (kW/h)")


    eddb_device_type_id = fields.Many2one(
        'product.template.eddb.device_type',
        string="Device Type",
        required=True,
    )
    compatible_product_ids = fields.One2many(
        'product.compatibility',
        'source_product_id',
        string='Compatible Products',
    )
    eddb_capability_ids = fields.Many2many(
        'product.template.eddb.device_capability',
        'product_tmpl_eddb_capability_rel',
        'product_id',
        'capability_id',
        string="Capabilities",
        help="Capabilities supported by this product (e.g. EVCC template features).",
    )
    product_id = fields.Char(
        string='Product ID',
        compute='_compute_product_id',
        store=True,
        readonly=False,
        copy=False,
        help='Stable, immutable slug used as the adapter folder segment '
             '(e.g. "h3"). Computed from the name when empty; do not change '
             'once published.',
    )

    _unique_product_id = models.Constraint(
        'UNIQUE (product_id)',
        'A product slug must be unique.',
    )

    @api.depends('name')
    def _compute_product_id(self):
        for record in self:
            if not record.product_id:
                record.product_id = re.sub(
                    r'[^a-z0-9]+', '-', (record.name or '').lower(),
                ).strip('-')

    @api.constrains('product_id')
    def _check_product_id_slug(self):
        pattern = re.compile(r'^[a-z0-9][a-z0-9_-]*$')
        for record in self:
            if record.product_id and not pattern.match(record.product_id):
                raise ValidationError(_(
                    'Product ID must be a lowercase slug '
                    '(a-z, 0-9, "-", "_").'
                ))

    def action_duplicate_product(self):
        """Duplicate this product with a unique ``product_id``.

        ``product_id`` carries a ``UNIQUE`` constraint and ``copy=False``, so a
        plain duplicate would either collide (the compute re-derives the same
        slug from the copied name) or leave the field empty. This appends
        ``_copy`` (``_copy2``, …) to the source slug and opens the copy.
        """
        self.ensure_one()
        base = self.product_id or re.sub(
            r'[^a-z0-9]+', '-', (self.name or '').lower(),
        ).strip('-')
        candidate = f'{base}_copy'
        counter = 2
        while self.search_count([('product_id', '=', candidate)]):
            candidate = f'{base}_copy{counter}'
            counter += 1
        new = self.copy({
            'name': _('%s (copy)', self.name),
            'product_id': candidate,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'product.template.eddb',
            'res_id': new.id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.readonly
    def action_open_documents(self):
        """Open documents attached to the delegated product template.

        Delegation inheritance (``_inherits``) exposes ``product.template``
        fields (e.g. ``product_document_count``) but not its methods, so the
        base ``action_open_documents`` is re-exposed here against the linked
        template record.
        """
        return self.product_tmpl_id.action_open_documents()

    def unlink(self):
        """Delete the delegated ``product.template`` records as well.

        ``_inherits`` only cascades from the parent to the child, so removing a
        ``product.template.eddb`` would otherwise leave its ``product.template``
        behind as an orphan.
        """
        templates = self.mapped('product_tmpl_id')
        result = super().unlink()
        templates.unlink()
        return result
