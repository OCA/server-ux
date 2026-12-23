# Copyright 2024 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import Mock, patch

from lxml import html

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase
from odoo.tools import is_html_empty, mute_logger

from odoo.addons.template_content_swapper.models.ir_qweb import ARTICLE_XPATH


class TestTemplateStringSwapper(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.view_obj = cls.env["ir.ui.view"]
        cls.main_company = cls.env.company
        cls.report = cls.env.ref("web.action_report_externalpreview")
        cls.template = cls.report.report_name
        ja = (
            cls.env["res.lang"]
            .with_context(active_test=False)
            .search([("code", "=", "ja_JP")])
        )
        cls.env["base.language.install"].create({"lang_ids": ja.ids}).lang_install()

    def _render_report_html(self, company=None, lang=None):
        company = company or self.env.company
        view_obj = self.view_obj
        if company:
            view_obj = view_obj.with_company(company)
        if lang:
            view_obj = view_obj.with_context(lang=lang)
        view = view_obj._get_template_view(self.template).sudo()
        values = {
            "company": company,
            "report_type": "pdf",
            "o": view,
            "is_html_empty": is_html_empty,
        }
        return view_obj._render_template(self.template, values)

    def _create_mapping(self, content_from, content_to, lang, domain=None):
        vals = {
            "report_id": self.report.id,
            "content_from": content_from,
            "content_to": content_to,
            "lang": lang,
        }
        if domain:
            vals["domain"] = domain
        return self.env["template.content.mapping"].create(vals)

    def test_template_string_swapper(self):
        result = self._render_report_html(lang="en_US")
        self.assertTrue("Page" in str(result))
        self._create_mapping(
            content_from="Page",
            content_to="Slide",
            lang="en_US",
        )
        result = self._render_report_html(lang="en_US")
        self.assertFalse("Page" in str(result))
        self.assertTrue("Slide" in str(result))
        # JA
        result = self._render_report_html(lang="ja_JP")
        self.assertTrue("ページ" in str(result))
        self._create_mapping(
            content_from="ページ",
            content_to="スライド",
            lang="ja_JP",
        )
        result = self._render_report_html(lang="ja_JP")
        self.assertFalse("ページ" in str(result))
        self.assertTrue("スライド" in str(result))

    def test_apply_article_mappings_multi_record(self):
        # Multi-record render path: a domain mapping must be applied only to
        # the article block(s) whose record matches the domain, leaving the
        # other records untouched.
        mapping = self._create_mapping(
            domain="[('id', '=', 1)]",
            content_from="Page",
            content_to="Slide",
            lang="en_US",
        )
        html_str = (
            "<html><body>"
            '<div class="article" data-oe-model="res.company" data-oe-id="1">'
            "<p>Page one</p></div>"
            '<div class="article" data-oe-model="res.company" data-oe-id="2">'
            "<p>Page two</p></div>"
            "</body></html>"
        )
        root = html.fromstring(html_str)
        articles = root.xpath(ARTICLE_XPATH)
        self.assertEqual(len(articles), 2)
        # Only record 1 matches the domain.
        match_map = {mapping.id: {1}}
        self.env["ir.qweb"]._apply_article_mappings(articles, mapping, match_map)
        result = html.tostring(root, encoding="unicode")
        self.assertIn("Slide one", result)
        self.assertNotIn("Page one", result)
        # Record 2 does not match → left as-is.
        self.assertIn("Page two", result)
        self.assertNotIn("Slide two", result)

    def test_template_string_swapper_with_domain(self):
        test_company = self.env["res.company"].create({"name": "Test Company"})
        domain = f"[('id', '=', {test_company.id})]"
        # EN for test_company
        result = self._render_report_html(company=test_company, lang="en_US")
        self.assertTrue("Page" in str(result))
        self._create_mapping(
            domain=domain,
            content_from="Page",
            content_to="Slide",
            lang="en_US",
        )
        result = self._render_report_html(company=test_company, lang="en_US")
        self.assertFalse("Page" in str(result))
        self.assertTrue("Slide" in str(result))
        # Ensure it doesn't apply to main company
        result = self._render_report_html(company=self.main_company, lang="en_US")
        self.assertFalse("Slide" in str(result))
        # JA for test_company
        result = self._render_report_html(company=test_company, lang="ja_JP")
        self.assertTrue("ページ" in str(result))
        self._create_mapping(
            domain=domain,
            content_from="ページ",
            content_to="スライド",
            lang="ja_JP",
        )
        result = self._render_report_html(company=test_company, lang="ja_JP")
        self.assertTrue("スライド" in str(result))
        # Ensure it doesn't apply to main company (JA)
        result = self._render_report_html(company=self.main_company, lang="ja_JP")
        self.assertFalse("スライド" in str(result))

    @mute_logger("odoo.addons.template_content_swapper.models.ir_qweb")
    def test_get_match_map_skips_and_handles_invalid_domain(self):
        qweb = self.env["ir.qweb"]
        view = self.view_obj.create(
            {
                "name": "tcs frontend",
                "type": "qweb",
                "arch": "<t>test</t>",
                "key": "template_content_swapper.test_frontend_key",
            }
        )
        no_model = self.env["template.content.mapping"].create(
            {
                "template_id": view.id,
                "content_from": "x",
                "content_to": "y",
            }
        )
        self.assertFalse(no_model.report_model)
        self.assertEqual(qweb._get_match_map([no_model]), {})
        good = self._create_mapping(
            domain=f"[('id', '=', {self.main_company.id})]",
            content_from="a",
            content_to="b",
            lang="en_US",
        )
        match_map = qweb._get_match_map([good])
        self.assertIn(self.main_company.id, match_map[good.id])
        with patch(
            "odoo.addons.template_content_swapper.models.ir_qweb.safe_eval",
            side_effect=SyntaxError("bad"),
        ):
            self.assertNotIn(good.id, qweb._get_match_map([good]))

    def test_render_domain_mapping_without_articles(self):
        template_key = "template_content_swapper.test_no_article"
        view = self.view_obj.create(
            {
                "name": "tcs no article",
                "type": "qweb",
                "arch": "<t>Page only</t>",
                "key": template_key,
            }
        )
        self.env["ir.actions.report"].create(
            {
                "name": "TCS no article report",
                "model": "res.company",
                "report_type": "qweb-html",
                "report_name": template_key,
            }
        )
        self.env["template.content.mapping"].create(
            {
                "template_id": view.id,
                "content_from": "Page",
                "content_to": "Slide",
                "domain": f"[('id', '=', {self.main_company.id})]",
                "lang": "en_US",
            }
        )
        result = str(self.env["ir.qweb"]._render(template_key, values={}))
        self.assertIn("Page only", result)

    @mute_logger("odoo.addons.template_content_swapper.models.ir_qweb")
    def test_apply_article_mappings_replace_failure(self):
        mapping = self._create_mapping(
            domain="[('id', '=', 1)]",
            content_from="Page",
            content_to="Slide",
            lang="en_US",
        )
        html_str = (
            '<div class="article" data-oe-model="res.company" data-oe-id="1">'
            "<p>Page</p></div>"
        )
        root = html.fromstring(html_str)
        articles = root.xpath(ARTICLE_XPATH)
        match_map = {mapping.id: {1}}
        with patch(
            "odoo.addons.template_content_swapper.models.ir_qweb.html.fromstring",
            side_effect=ValueError("bad fragment"),
        ):
            self.env["ir.qweb"]._apply_article_mappings(articles, [mapping], match_map)
        self.assertIn("Page", html.tostring(root, encoding="unicode"))

    def test_mapping_computes_and_open_action(self):
        mapping = self._create_mapping(
            content_from="From",
            content_to="To",
            lang="en_US",
        )
        self.assertEqual(mapping.name, "From -> To")
        self.assertEqual(mapping.report_model, "res.company")
        mapping.content_to = False
        mapping._compute_name()
        self.assertEqual(mapping.name, "From -> ")
        action = self.env["template.content.mapping"].open_template_mapping()
        self.assertEqual(action["res_model"], "template.content.mapping")
        self.assertEqual(action["view_mode"], "list")
        self.assertIn("multi_lang", action["context"])

    def test_mapping_report_model_from_template_key(self):
        template_view = self.view_obj._get_template_view(self.template)
        mapping = self.env["template.content.mapping"].create(
            {
                "template_id": template_view.id,
                "content_from": "x",
                "content_to": "y",
            }
        )
        self.assertEqual(mapping.report_model, "res.company")

    def test_check_domain_on_non_report_template(self):
        view = self.view_obj.create(
            {
                "name": "tcs frontend domain",
                "type": "qweb",
                "arch": "<t/>",
                "key": "template_content_swapper.test_domain_frontend",
            }
        )
        with self.assertRaises(ValidationError):
            self.env["template.content.mapping"].create(
                {
                    "template_id": view.id,
                    "content_from": "x",
                    "domain": "[('id', '=', 1)]",
                }
            )

    def test_check_domain_invalid_format(self):
        with self.assertRaises(ValidationError):
            self._create_mapping(
                domain="(+invalid",
                content_from="Page",
                content_to="Slide",
                lang="en_US",
            )

    def test_compute_template_from_report(self):
        mapping = self.env["template.content.mapping"].create(
            {"report_id": self.report.id, "content_from": "a", "content_to": "b"}
        )
        self.assertEqual(
            mapping.template_id,
            self.view_obj._get_template_view(self.template).sudo(),
        )

    def test_render_multi_article_report(self):
        template_key = "template_content_swapper.test_multi_article"
        arch = """
            <t t-foreach="docs" t-as="doc">
                <div class="article"
                     t-att-data-oe-model="doc._name"
                     t-att-data-oe-id="doc.id">
                    <p>Page <t t-out="doc.name"/></p>
                </div>
            </t>
        """
        view = self.view_obj.create(
            {
                "name": "tcs multi article",
                "type": "qweb",
                "arch": arch,
                "key": template_key,
            }
        )
        self.env["ir.actions.report"].create(
            {
                "name": "TCS multi article report",
                "model": "res.company",
                "report_type": "qweb-html",
                "report_name": template_key,
            }
        )
        other = self.env["res.company"].create({"name": "Other Co"})
        self.env["template.content.mapping"].create(
            {
                "template_id": view.id,
                "content_from": "Page",
                "content_to": "Sheet",
                "domain": f"[('id', '=', {self.main_company.id})]",
                "lang": "en_US",
            }
        )
        result = str(
            self.env["ir.qweb"]._render(
                template_key,
                values={"docs": self.main_company + other, "lang": "en_US"},
            )
        )
        self.assertIn("Sheet", result)
        self.assertIn(f"Sheet {self.main_company.name}", result)
        self.assertIn(f"Page {other.name}", result)

    def _create_plain_mapping(self, **values):
        view = self.view_obj.create(
            {
                "name": "tcs plain",
                "type": "qweb",
                "arch": "<t>Hello</t>",
                "key": "template_content_swapper.test_plain",
            }
        )
        self.env["template.content.mapping"].create(
            dict(template_id=view.id, content_from="Hello", **values)
        )
        return view

    def test_render_by_id_is_not_swapped(self):
        view = self._create_plain_mapping(content_to="Bye")
        self.assertIn("Hello", str(self.env["ir.qweb"]._render(view.id)))

    def test_render_uses_request_lang(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        view = self._create_plain_mapping(content_to="Bonjour", lang="fr_FR")
        request = Mock()
        request.env.lang = "fr_FR"
        result = self.env["ir.qweb"]._render(view.key, {"request": request})
        self.assertIn("Bonjour", str(result))

    @mute_logger("odoo.addons.template_content_swapper.models.ir_qweb")
    def test_render_parse_failure_skips_domain_mappings(self):
        self._create_mapping(
            domain=f"[('id', '=', {self.main_company.id})]",
            content_from="Page",
            content_to="Slide",
            lang="en_US",
        )
        with patch(
            "odoo.addons.template_content_swapper.models.ir_qweb.html.fromstring",
            side_effect=ValueError("parse error"),
        ):
            result = self._render_report_html(lang="en_US")
        self.assertIn("Page", str(result))
