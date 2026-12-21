# Copyright 2019 Brainbean Apps (https://brainbeanapps.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResUsers(models.Model):
    _inherit = "res.users"

    date_format = fields.Char(
        help="See Settings > Translations > Languages and then "
        "click on any language to see the Legends for "
        "supported Date and Time Formats and some examples",
    )
    time_format = fields.Char(
        help="See Settings > Translations > Languages and then "
        "click on any language to see the Legends for "
        "supported Date and Time Formats and some examples",
    )
    week_start = fields.Selection(
        selection=[
            ("1", "Monday"),
            ("2", "Tuesday"),
            ("3", "Wednesday"),
            ("4", "Thursday"),
            ("5", "Friday"),
            ("6", "Saturday"),
            ("7", "Sunday"),
        ],
    )
    decimal_point = fields.Char(
        string="Decimal Separator",
        trim=False,
        help="See Settings > Translations > Languages and then "
        "click on any language to see the Legends for "
        "supported Date and Time Formats and some examples",
    )
    thousands_sep = fields.Char(
        string="Thousands Separator",
        trim=False,
        help="See Settings > Translations > Languages and then "
        "click on any language to see the Legends for "
        "supported Date and Time Formats and some examples",
    )

    @api.constrains("date_format", "time_format")
    def _check_locale_format(self):
        patterns = self.env["res.lang"]._disallowed_datetime_patterns
        for rec in self:
            formats = [fmt for fmt in (rec.date_format, rec.time_format) if fmt]
            if any(pattern in fmt for fmt in formats for pattern in patterns):
                raise ValidationError(
                    self.env._(
                        "Invalid date/time format directive specified. "
                        "Please refer to the list of allowed directives, "
                        "displayed when you edit a language."
                    )
                )

    @property
    def SELF_READABLE_FIELDS(self):
        base_user_locale_readable_fields = [
            "date_format",
            "time_format",
            "week_start",
            "decimal_point",
            "thousands_sep",
        ]
        return super().SELF_READABLE_FIELDS + base_user_locale_readable_fields

    @property
    def SELF_WRITEABLE_FIELDS(self):
        base_user_locale_writeable_fields = [
            "date_format",
            "time_format",
            "week_start",
            "decimal_point",
            "thousands_sep",
        ]
        return super().SELF_WRITEABLE_FIELDS + base_user_locale_writeable_fields

    def _get_lang_parameters_overrides(self):
        """Locale parameters of the user, falling back to its company."""
        self.ensure_one()
        company = self.company_id
        res = {}
        for fname in ("date_format", "time_format", "decimal_point", "thousands_sep"):
            if value := self[fname] or company[fname]:
                res[fname] = value
        if week_start := self.week_start or company.week_start:
            res["week_start"] = int(week_start)  # NOTE: the web client needs an int
        return res

    def preference_save(self):
        super().preference_save()
        # Do a "full" reload instead of just a context_reload to apply locale
        # user specific settings.
        return {
            "type": "ir.actions.client",
            "tag": "reload",
        }
