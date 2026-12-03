{
    'name': 'Energy Device Database (EDDB)',
    'version': '20.0.3',
    'category': 'Custom',
    'summary': 'Odoo modul that deploys our NEXUS Energy Device Database.',
    'author': 'XINTEL',
    'license': 'AGPL-3',
    'depends': ['base', 'contacts', 'sale_management', 'mail'],
    'data': [
        'data/groups.xml',
        'security/ir.access.csv',
        'views/product_view.xml',
        'views/partner_view.xml',
        'views/compatibility_view.xml',
        'views/menu_view.xml',
    ],
    'installable': True,
    'application': True,
}
