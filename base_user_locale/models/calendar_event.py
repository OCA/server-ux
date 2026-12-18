# Copyright 2019 Brainbean Apps (https://brainbeanapps.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import re

from odoo import api, models
from odoo.tools import babel_locale_parse, get_lang, posix_to_ldml


class CalendarEvent(models.Model):
    _inherit = "calendar.event"

    @api.model
    def get_formatted_date_and_time(self, datetime, date_format=None, time_format=None):
        user = self.env.user
        company = self.env.company
        user_date_format = user.date_format or company.date_format
        user_time_format = user.time_format or company.time_format
        if user_date_format or user_time_format:
            locale = babel_locale_parse(get_lang(self.env).code)
            if user_date_format and not date_format:
                date_format = posix_to_ldml(user_date_format, locale)
            if user_time_format and time_format in (None, False, "medium", "short"):
                if time_format == "short":
                    user_time_format = re.sub(r"[:.]?%S", "", user_time_format)
                time_format = posix_to_ldml(user_time_format, locale)
        return super().get_formatted_date_and_time(
            datetime, date_format=date_format, time_format=time_format
        )
