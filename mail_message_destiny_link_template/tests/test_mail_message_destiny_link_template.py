# Copyright 2024 Moduon Team S.L. <info@moduon.team>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo.tests.common import TransactionCase


class TestMailMessageDestinyLinkTemplate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Partner = cls.env["res.partner"]
        cls.source = cls.Partner.create({"name": "MDL Origin"})
        cls.destiny_a = cls.Partner.create({"name": "MDL Destiny A"})
        cls.destiny_b = cls.Partner.create({"name": "MDL Destiny B"})

    def _post(self, destiny, edit):
        self.source.message_post_with_source(
            "mail_message_destiny_link_template.message_destiny_link",
            render_values={"self": self.source, "destiny": destiny, "edit": edit},
            subtype_xmlid="mail.mt_note",
        )
        return self.source.message_ids[0]

    def test_destiny_link_created(self):
        message = self._post(self.destiny_a + self.destiny_b, edit=False)
        body = str(message.body)
        self.assertIn("has created", body)
        self.assertIn("MDL Destiny A", body)
        self.assertIn("MDL Destiny B", body)
        self.assertIn('data-oe-model="res.partner"', body)
        self.assertIn(f'data-oe-id="{self.destiny_a.id}"', body)
        self.assertIn(f'data-oe-id="{self.destiny_b.id}"', body)

    def test_destiny_link_modified(self):
        message = self._post(self.destiny_a, edit=True)
        body = str(message.body)
        self.assertIn("has modified", body)
        self.assertIn("MDL Destiny A", body)
