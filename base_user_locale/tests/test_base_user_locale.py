# Copyright 2019 Brainbean Apps (https://brainbeanapps.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import datetime
import json

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests.common import HttpCase
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


class TestBaseUserLocale(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.CalendarEvent = cls.env["calendar.event"]
        cls.lang_code = "en_US"
        cls.env["res.lang"]._activate_lang(cls.lang_code)
        cls.company = cls.env["res.company"].create({"name": "Company"})
        cls.company.partner_id.lang = cls.lang_code
        cls.user = cls.env["res.users"].create(
            {
                "name": "User",
                "login": "user",
                "email": "user@example.com",
                "company_id": cls.company.id,
                "company_ids": [Command.link(cls.company.id)],
                "lang": cls.lang_code,
            }
        )
        cls.moment = fields.Datetime.to_datetime("2026-12-07 15:04:05")

    def _format(self, **kwargs):
        return self.CalendarEvent.with_user(self.user).get_formatted_date_and_time(
            self.moment, **kwargs
        )

    def test_calendar_formats(self):
        self.assertEqual(self._format(), ("12/07/2026", "03:04:05 PM"))
        self.company.write({"date_format": "%d %b %Y", "time_format": "%H.%M.%S"})
        self.assertEqual(self._format(), ("07 Dec 2026", "15.04.05"))
        self.user.write({"date_format": "%d/%b/%Y", "time_format": "%I:%M%p"})
        self.assertEqual(self._format(), ("07/Dec/2026", "03:04PM"))
        with self.subTest(msg="explicit formats of the caller win"):
            self.assertEqual(self._format(date_format="d MMMM")[0], "7 December")
            self.assertEqual(self._format(time_format="HH")[1], "15")
        with self.subTest(msg="short time format drops the seconds"):
            self.company.time_format = "%H.%M.%S"
            self.user.time_format = False
            self.assertEqual(self._format(time_format="short")[1], "15.04")

    def test_calendar_display_time(self):
        self.user.write({"date_format": "%d/%m/%Y", "time_format": "%H:%M"})
        event = self.CalendarEvent.with_user(self.user).create(
            {
                "name": "Event",
                "start": self.moment,
                "stop": self.moment + datetime.timedelta(hours=1),
            }
        )
        self.assertIn("07/12/2026 at (15:04 To 16:04)", event.display_time)

    def test_lang_parameters_overrides(self):
        user = self.user
        self.assertEqual(user._get_lang_parameters_overrides(), {})
        self.company.write(
            {
                "date_format": "%d %b %Y",
                "time_format": "%H.%M.%S",
                "week_start": "4",
                "decimal_point": ",",
                "thousands_sep": ".",
            }
        )
        company_params = {
            "date_format": "%d %b %Y",
            "time_format": "%H.%M.%S",
            "week_start": 4,
            "decimal_point": ",",
            "thousands_sep": ".",
        }
        self.assertEqual(user._get_lang_parameters_overrides(), company_params)
        with self.subTest(msg="the company of the user is used, not the current one"):
            other_company = self.env["res.company"].create({"name": "Other"})
            self.assertEqual(
                user.with_company(other_company)._get_lang_parameters_overrides(),
                company_params,
            )
        user.write({"date_format": "%d/%b/%Y", "week_start": "2", "thousands_sep": " "})
        self.assertEqual(
            user._get_lang_parameters_overrides(),
            {
                **company_params,
                "date_format": "%d/%b/%Y",
                "week_start": 2,
                "thousands_sep": " ",
            },
        )

    @mute_logger("odoo.addons.base.models.ir_model")
    def test_user_can_write_own_fields(self):
        vals = {
            "date_format": "%d/%b/%Y",
            "time_format": "%H.%M.%S",
            "week_start": "1",
            "decimal_point": ".",
            "thousands_sep": ",",
        }
        self.user.with_user(self.user).write(vals)
        self.assertEqual(self.user.date_format, "%d/%b/%Y")
        admin_with_user = self.env.ref("base.user_admin").with_user(self.user)
        for field, value in vals.items():
            with (
                self.subTest(field=field),
                self.assertRaises(AccessError, msg=f"failed for field {field}"),
            ):
                admin_with_user.write({field: value})


class TestBaseUserLocaleHttp(HttpCase):
    def test_session_info(self):
        user = self.env["res.users"].create(
            {
                "name": "Locale user",
                "login": "locale_user",
                "password": "locale_user",
                "group_ids": [Command.link(self.env.ref("base.group_user").id)],
                "date_format": "%d.%m.%Y",
                "week_start": "3",
            }
        )
        self.authenticate(user.login, user.login)
        response = self.url_open(
            "/web/session/get_session_info",
            data=json.dumps({"jsonrpc": "2.0", "method": "call", "params": {}}),
            headers={"Content-Type": "application/json"},
        )
        overrides = response.json()["result"]["lang_parameters_overrides"]
        self.assertEqual(overrides, {"date_format": "%d.%m.%Y", "week_start": 3})
