from odoo import models, fields, api


class ProductCompatibility(models.Model):
    _name = 'product.compatibility'
    _description = 'Product Technical Compatibility'
    _order = 'source_product_id, device_type_id'

    source_product_id = fields.Many2one(
        'product.template.eddb',
        string='Inverter / Main Product',
        required=True,
        ondelete='cascade',
    )
    compatible_product_id = fields.Many2one(
        'product.template.eddb',
        string='Compatible Accessory',
        required=True,
        ondelete='cascade',
        domain="[('eddb_device_type_id', '=', device_type_id)]",
    )
    device_type_id = fields.Many2one(
        'product.template.eddb.device_type',
        string='Compatibility Type',
        required=True,
        help='Device type of the compatible product (e.g. Battery, Meter, Mount).',
    )
    notes = fields.Text(string='Technical Constraints / Notes')

    _unique_compatibility = models.Constraint(
        'UNIQUE (source_product_id, compatible_product_id)',
        'This compatibility relation already exists.',
    )

    # --- Symmetric relation: keep a reverse record in sync -------------------

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if not self.env.context.get('skip_compatibility_reverse'):
            self._create_reverse(records)
        return records

    def write(self, vals):
        if self.env.context.get('skip_compatibility_reverse'):
            return super().write(vals)
        relink = bool({'source_product_id', 'compatible_product_id'} & vals.keys())
        if relink:
            self._unlink_reverse()
        result = super().write(vals)
        if relink:
            self._create_reverse(self)
        elif 'notes' in vals:
            self._sync_reverse_notes()
        return result

    def unlink(self):
        if not self.env.context.get('skip_compatibility_reverse'):
            self._unlink_reverse()
        return super().unlink()

    def _create_reverse(self, records):
        reverse_vals = []
        for rec in records:
            if rec.source_product_id != rec.compatible_product_id:
                reverse_vals.append({
                    'source_product_id': rec.compatible_product_id.id,
                    'compatible_product_id': rec.source_product_id.id,
                    'device_type_id': rec.source_product_id.eddb_device_type_id.id,
                    'notes': rec.notes,
                })
        if reverse_vals:
            self.with_context(skip_compatibility_reverse=True).create(reverse_vals)

    def _unlink_reverse(self):
        for rec in self:
            reverse = self.search([
                ('source_product_id', '=', rec.compatible_product_id.id),
                ('compatible_product_id', '=', rec.source_product_id.id),
            ])
            if reverse:
                reverse.with_context(skip_compatibility_reverse=True).unlink()

    def _sync_reverse_notes(self):
        for rec in self:
            reverse = self.search([
                ('source_product_id', '=', rec.compatible_product_id.id),
                ('compatible_product_id', '=', rec.source_product_id.id),
            ])
            if reverse:
                reverse.with_context(skip_compatibility_reverse=True).write({'notes': rec.notes})
