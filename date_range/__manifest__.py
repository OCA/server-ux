# Copyright 2016 ACSONE SA/NV (<http://acsone.eu>)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
{
    "name": "Date Range",
    "summary": "Manage all kind of date range",
    "version": "18.0.5.0.3",
    "category": "Uncategorized",
    "website": "https://github.com/OCA/server-ux",
    "author": "ACSONE SA/NV, Odoo Community Association (OCA)",
    "license": "LGPL-3",
    "installable": True,
    "depends": ["web"],
    "data": [
        "data/ir_cron_data.xml",
        "data/date_range_type_data.xml",
        "security/ir.model.access.csv",
        "security/date_range_security.xml",
        "views/res_config_settings_views.xml",
        "views/date_range_view.xml",
        "wizard/date_range_generator.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "date_range/static/src/js/*",
        ],
        "web.assets_unit_tests": [
            "date_range/static/tests/**/*",
        ],
    },
    "development_status": "Mature",
    "maintainers": ["lmignon"],
}
