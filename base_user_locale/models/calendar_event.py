# Copyright 2019 Brainbean Apps (https://brainbeanapps.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, models


class CalendarEvent(models.Model):
    _inherit = "calendar.event"

    @api.model
    def _get_date_formats(self):
        format_date, format_time = super()._get_date_formats()
        overrides = self.env.user._get_lang_parameters_overrides()
        return (
            overrides.get("date_format", format_date),
            overrides.get("time_format", format_time),
        )
