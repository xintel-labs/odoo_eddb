{
    "name": "Energy Device Database Frontend",
    "version": "20.0.2",
    "category": "Website/Website",
    "summary": "Public catalogue, comparison and quote-request cart for the Energy Device Database.",
    "author": "XINTEL",
    "license": "AGPL-3",
    "depends": [
        "website_sale",
        "nexus_energy_device_db",
        "mail",
    ],
    "data": [
        # Security
        "security/ir.access.csv",
        # Data
        "data/ir_sequence_data.xml",
        "data/portal_entry_data.xml",
        # Backend views
        "views/eddb_quote_request_views.xml",
        "views/menu_view.xml",
        # Website
        "views/website_menu.xml",
        "templates/website_eddb_catalogue.xml",
        "templates/website_eddb_device.xml",
        "templates/website_eddb_quote.xml",
        # Portal
        "templates/portal_eddb_quote.xml",
    ],
    "assets": {},
    "application": True,
    "installable": True,
}
