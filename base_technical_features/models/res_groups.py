# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import models


class ResGroups(models.Model):
    _inherit = "res.groups"

    def _get_light_group_xmlids(self):
        return (
            *super()._get_light_group_xmlids(),
            "base_technical_features.group_technical_features",
        )
