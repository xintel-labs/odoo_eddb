from odoo import models, fields


class ProductTemplateEddbChangeDeviceType(models.TransientModel):
    _name = 'product.template.eddb.change.device.type'
    _description = 'Change Device Type'

    eddb_device_type_id = fields.Many2one(
        'product.template.eddb.device_type',
        string="New Device Type",
        required=True,
    )

    def action_apply(self):
        """Set the chosen device type on every marked record."""
        self.ensure_one()
        devices = self.env['product.template.eddb'].browse(
            self.env.context.get('active_ids', [])
        )
        devices.write({'eddb_device_type_id': self.eddb_device_type_id.id})
        return {'type': 'ir.actions.act_window_close'}
