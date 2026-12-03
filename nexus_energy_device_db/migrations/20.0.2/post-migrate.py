"""Backfill ``res.partner.eddb.vendor_id`` from the partner name.

The field is computed on new records; this one-shot migration fills the
existing partners so the adapter export has a stable folder segment.
"""

import re

from odoo import SUPERUSER_ID, api


def _vendor_slug(name):
    text = re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', name or '')
    text = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1-\2', text)
    text = re.sub(r'[^A-Za-z0-9]+', '-', text)
    return text.strip('-').lower()


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    partners = env['res.partner.eddb'].search([('vendor_id', '=', False)])
    for partner in partners:
        vendor_id = _vendor_slug(partner.name)
        if vendor_id:
            partner.vendor_id = vendor_id
