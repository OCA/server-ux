# Copyright 2019 Brainbean Apps (https://brainbeanapps.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import json

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import HttpCase, TransactionCase
from odoo.tools import mute_logger


class TestBaseUserLocale(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.ResCompany = cls.env["res.company"]
        cls.ResUsers = cls.env["res.users"]
        cls.CalendarEvent = cls.env["calendar.event"]

        cls.code = "en_US"
        if not cls.env["res.lang"]._lang_get(cls.code):
            cls.env["res.lang"]._activate_lang(cls.code)

        cls.company = cls.ResCompany.create({"name": "Company"})
        cls.company.partner_id.lang = cls.code

        cls.user = cls.ResUsers.with_context(no_reset_password=True).create(
            {
                "name": "User",
                "login": "user",
                "email": "user@example.com",
                "company_id": cls.company.id,
                "company_ids": [(4, cls.company.id)],
                "lang": cls.code,
            }
        )

    def test_date_format(self):
        user = self.user

        self.assertEqual(
            self.CalendarEvent.with_user(self.user)._get_date_formats()[0], "%m/%d/%Y"
        )
        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {})

        self.company.date_format = "%d %b %Y"
        self.assertEqual(
            self.CalendarEvent.with_user(self.user)._get_date_formats()[0], "%d %b %Y"
        )
        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {"date_format": "%d %b %Y"})

        self.user.date_format = "%d/%b/%Y"
        self.assertEqual(
            self.CalendarEvent.with_user(self.user)._get_date_formats()[0], "%d/%b/%Y"
        )
        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {"date_format": "%d/%b/%Y"})

    def test_time_format(self):
        user = self.user

        self.assertEqual(
            self.CalendarEvent.with_user(self.user)._get_date_formats()[1],
            "%I:%M:%S %p",
        )
        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {})

        self.company.time_format = "%H.%M.%S"
        self.assertEqual(
            self.CalendarEvent.with_user(self.user)._get_date_formats()[1], "%H.%M.%S"
        )
        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {"time_format": "%H.%M.%S"})

        self.user.time_format = "%I:%M%p"
        self.assertEqual(
            self.CalendarEvent.with_user(self.user)._get_date_formats()[1], "%I:%M%p"
        )
        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {"time_format": "%I:%M%p"})

    def test_week_start(self):
        user = self.user

        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {})

        self.company.week_start = "4"
        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {"week_start": 4})

        self.user.week_start = "2"
        lang_parameters = user._get_lang_parameters_overrides()
        self.assertEqual(lang_parameters, {"week_start": 2})

    def test_lang_parameters_overrides(self):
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
        self.assertEqual(self.user._get_lang_parameters_overrides(), company_params)
        with self.subTest(msg="the company of the user is used, not the current one"):
            other_company = self.ResCompany.create(
                {"name": "Other", "date_format": "%m/%d/%Y", "time_format": "%H:%M"}
            )
            self.user.company_ids += other_company
            user = self.user.with_company(other_company)
            self.assertEqual(user._get_lang_parameters_overrides(), company_params)
            self.assertEqual(
                self.CalendarEvent.with_user(user)
                .with_company(other_company)
                ._get_date_formats(),
                ("%d %b %Y", "%H.%M.%S"),
            )
        self.user.write(
            {"date_format": "%d/%b/%Y", "week_start": "2", "thousands_sep": " "}
        )
        self.assertEqual(
            self.user._get_lang_parameters_overrides(),
            {
                **company_params,
                "date_format": "%d/%b/%Y",
                "week_start": 2,
                "thousands_sep": " ",
            },
        )

    def test_invalid_format(self):
        for record in (self.user, self.company):
            for fname in ("date_format", "time_format"):
                with (
                    self.subTest(model=record._name, field=fname),
                    self.assertRaises(ValidationError),
                ):
                    record[fname] = "%T"

    @mute_logger("odoo.addons.base.models.ir_model")
    def test_user_can_write_own_fields(self):
        vals = {
            "date_format": "%d/%b/%Y",
            "time_format": "%H.%M.%S",
            "week_start": "1",
            "decimal_point": ".",
            "thousands_sep": ",",
        }

        self.user.with_user(self.user.id).write(vals)

        admin_with_user = self.env.ref("base.user_admin").with_user(self.user.id)
        for field, value in vals.items():
            with self.assertRaises(AccessError, msg=f"failed for field {field}"):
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
