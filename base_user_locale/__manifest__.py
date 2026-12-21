# Copyright 2019 Brainbean Apps (https://brainbeanapps.com)
# Copyright 2022 CorporateHub (https://corporatehub.eu)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

{
    "name": "User Locale Settings",
    "version": "19.0.1.0.0",
    "author": "CorporateHub, Odoo Community Association (OCA)",
    "category": "Usability",
    "license": "AGPL-3",
    "depends": ["base_setup", "calendar"],
    "website": "https://github.com/OCA/server-ux",
    "data": ["views/res_config_settings.xml", "views/res_users.xml"],
    "assets": {
        "web.assets_backend": [
            "base_user_locale/static/src/**/*",
        ],
    },
    "installable": True,
}
