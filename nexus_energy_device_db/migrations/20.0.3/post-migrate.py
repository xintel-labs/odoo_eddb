"""Repair ``res.partner.eddb.vendor_id`` after the transliteration fix.

``_vendor_slug`` used to turn accented characters into ``-`` (``Citroën`` ->
``citro-n``). It now folds them to their base letter (``citroen``). This one-shot
migration re-slugs the vendor ids that were produced by the old slug, leaving
manually edited values untouched.
"""

import re
import unicodedata

from odoo import SUPERUSER_ID, api

_TRANSLITERATIONS = {
    'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss',
    'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue',
}


def _old_slug(name):
    text = re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', name or '')
    text = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1-\2', text)
    text = re.sub(r'[^A-Za-z0-9]+', '-', text)
    return text.strip('-').lower()


def _new_slug(name):
    text = name or ''
    for char, repl in _TRANSLITERATIONS.items():
        text = text.replace(char, repl)
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', text)
    text = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1-\2', text)
    text = re.sub(r'[^A-Za-z0-9]+', '-', text)
    return text.strip('-').lower()


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for partner in env['res.partner.eddb'].search([('vendor_id', '!=', False)]):
        old = _old_slug(partner.name)
        new = _new_slug(partner.name)
        if partner.vendor_id == old and old != new:
            partner.vendor_id = new
