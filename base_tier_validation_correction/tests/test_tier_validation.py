# Copyright 2018 ForgeFlow S.L.
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl.html).
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError

from odoo.addons.base_tier_validation.tests.common import CommonTierValidation


class TierTierValidation(CommonTierValidation):
    def setUp(self):
        super().setUp()

        from .tier_validation_tester import TierValidationTester

        self.loader.update_registry((TierValidationTester,))

        self.test_record.name = "test"

    def test_01_tier_correction(self):
        """With the document in validation,
        - User click on Change Reviewer to creat new correction
        - Change the reviewer to user 2, test that user 2 need_validation
        - Revert to user 1, test that now user 1 need validation
        - Click on Change Review link from the document again, then view the corrections
        """
        # User 2, request validation
        doc_user2 = self.test_record.with_user(self.test_user_2.id)
        doc_user2.request_validation()
        self.assertFalse(doc_user2.can_review)
        # User 1, is the reviewer as specified in the tier.definition
        doc_user1 = self.test_record.with_user(self.test_user_1.id)
        doc_user1.invalidate_recordset()
        self.assertTrue(doc_user1.can_review)
        # Change Reviewer from user 1 -> user 2
        ctx = {"active_id": doc_user1.id, "active_model": doc_user1._name}
        res = doc_user1.with_context(**ctx).view_tier_correction()
        self.assertFalse(res["domain"])  # No existing correction, create new
        correction = self.env["tier.correction"].create(
            {
                "name": res["context"].get("default_name"),
                "search_name": res["context"].get("default_search_name"),
                "model_id": res["context"].get("default_model_id"),
                "correction_type": res["context"].get("default_correction_type"),
                "new_reviewer_ids": [self.test_user_2.id],
                "old_reviewer_ids": [self.test_user_1.id],
            }
        )
        # Only on state = 'prepare', to allow correction
        with self.assertRaises(ValidationError):
            correction.do_correct()
        # Test cancel -> draft
        correction.action_cancel()
        self.assertEqual(correction.state, "cancel")
        correction.action_draft()
        self.assertEqual(correction.state, "draft")
        # Test view scheduled action
        action = correction.view_scheduled_action()
        self.assertEqual(action["name"], "Scheduled Actions")
        #  Continue
        correction.action_prepare()
        self.assertEqual(correction.state, "prepare")
        self.assertTrue(correction.reference)
        with self.assertRaises(ValidationError):
            correction.do_revert()
        item = correction.item_ids[0]
        self.assertEqual(item.resource_ref, self.test_record)
        self.assertEqual(item.new_reviewer_ids, correction.new_reviewer_ids)
        # View affected tier.reviews
        AffectedReview = self.env["affected.tier.reviews"]
        reviews = AffectedReview.with_context(active_id=item.id)._default_review_ids()
        self.assertTrue(reviews)
        # Make correction, now user 2 can review
        correction.action_done()
        doc_user2.invalidate_recordset()
        self.assertTrue(doc_user2.can_review)
        doc_user1.invalidate_recordset()
        self.assertFalse(doc_user1.can_review)
        # Make reversion, now user 1 can review
        correction.action_revert()
        doc_user1.invalidate_recordset()
        self.assertTrue(doc_user1.can_review)
        doc_user2.invalidate_recordset()
        self.assertFalse(doc_user2.can_review)
        # From the document, view tier correction once again
        res = doc_user1.with_context(**ctx).view_tier_correction()
        self.assertEqual(res["domain"][0][2], [correction.id])

    def test_01_tier_correction_by_scheduler(self):
        """With the document in validation,
        - User click on Change Reviewer to creat new correction
        - Setup Scheduled Correction Date and Scheduled Revert, test date constraints
        - Run scheduler which change reviewer to user 2, test user 2 need_validation
        - Run scheduler which revert to user 1, test user 1 need validation
        """
        # User 2, request validation
        doc_user2 = self.test_record.with_user(self.test_user_2.id)
        doc_user2.request_validation()
        self.assertFalse(doc_user2.can_review)
        # User 1, is the reviewer as specified in the tier.definition
        doc_user1 = self.test_record.with_user(self.test_user_1.id)
        doc_user1.invalidate_recordset()
        self.assertTrue(doc_user1.can_review)
        # Change Reviewer from user 1 -> user 2
        ctx = {"active_id": doc_user1.id, "active_model": doc_user1._name}
        res = doc_user1.with_context(**ctx).view_tier_correction()
        self.assertFalse(res["domain"])  # No existing correction, create new
        correction = self.env["tier.correction"].create(
            {
                "name": res["context"].get("default_name"),
                "search_name": res["context"].get("default_search_name"),
                "model_id": res["context"].get("default_model_id"),
                "correction_type": res["context"].get("default_correction_type"),
                "new_reviewer_ids": [self.test_user_2.id],
            }
        )
        # Run Schedulder, to correct
        correction.date_schedule_correct = fields.Datetime.now()
        scheduler = self.env.ref(
            "base_tier_validation_correction.tier_correction_scheduler"
        )
        correction.action_prepare()
        self.assertEqual(correction.state, "prepare")
        scheduler.method_direct_trigger()
        doc_user2.invalidate_recordset()
        self.assertTrue(doc_user2.can_review)
        doc_user1.invalidate_recordset()
        self.assertFalse(doc_user1.can_review)
        # Run Schedulder, to revert
        with self.assertRaises(ValidationError):
            correction.date_schedule_revert = fields.Datetime.now() - timedelta(days=1)
        correction.date_schedule_revert = fields.Datetime.now()
        scheduler = self.env.ref(
            "base_tier_validation_correction.tier_correction_scheduler"
        )
        self.assertEqual(correction.state, "done")
        scheduler.method_direct_trigger()
        doc_user2.invalidate_recordset()
        self.assertTrue(doc_user1.can_review)
        doc_user1.invalidate_recordset()
        self.assertFalse(doc_user2.can_review)

    def _prepare_ids(self, correction, search_name):
        correction.action_draft()
        correction.search_name = search_name
        correction.action_prepare()
        return sorted(correction.item_ids.mapped("res_id"))

    def test_02_tier_correction_search_name(self):
        """Documents are found by the Filter, i.e., ID, or by legacy plain name"""
        self.test_record.request_validation()
        other_record = self.test_record.copy({"name": "other"})
        other_record.request_validation()
        both = sorted([self.test_record.id, other_record.id])
        correction = self.env["tier.correction"].create(
            {
                "name": "Correction by filter",
                "model_id": self.tester_model.id,
                "new_reviewer_ids": [self.test_user_2.id],
                "old_reviewer_ids": [self.test_user_1.id],
            }
        )
        correction.action_prepare()
        self.assertEqual(sorted(correction.item_ids.mapped("res_id")), both)
        self.assertEqual(self._prepare_ids(correction, ""), both)
        self.assertEqual(self._prepare_ids(correction, "[]"), both)
        domain = f"[('id', '=', {other_record.id})]"
        self.assertEqual(self._prepare_ids(correction, domain), [other_record.id])
        domain = f"[('id', 'in', {both})]"
        self.assertEqual(self._prepare_ids(correction, domain), both)
        domain = f"[('id', '=', {other_record.id}), ('name', '=', 'test')]"
        self.assertEqual(self._prepare_ids(correction, domain), [])
        self.assertEqual(self._prepare_ids(correction, "[('id', '=', 0)]"), [])
        self.assertEqual(self._prepare_ids(correction, "other"), [other_record.id])
        self.assertEqual(self._prepare_ids(correction, "no such doc"), [])

    def test_03_tier_correction_search_name_invalid(self):
        self.test_record.request_validation()
        correction = self.env["tier.correction"].create(
            {
                "name": "Correction invalid filter",
                "model_id": self.tester_model.id,
                "new_reviewer_ids": [self.test_user_2.id],
            }
        )
        for search_name in (
            "[('no_such_field', '=', 1)]",
            "[('id', '=",
            "[('id', '=', unknown_name)]",
            "[1, 2]",
        ):
            with self.assertRaises(UserError, msg=search_name):
                self._prepare_ids(correction, search_name)

    def test_04_tier_correction_from_document(self):
        """Change Reviewer on a document finds only that document"""
        self.test_record.request_validation()
        other_record = self.test_record.copy({"name": "other"})
        other_record.request_validation()
        ctx = {"active_id": other_record.id, "active_model": other_record._name}
        res = other_record.with_context(**ctx).view_tier_correction()
        correction = self.env["tier.correction"].create(
            {
                "name": res["context"].get("default_name"),
                "search_name": res["context"].get("default_search_name"),
                "model_id": res["context"].get("default_model_id"),
                "new_reviewer_ids": [self.test_user_2.id],
            }
        )
        correction.action_prepare()
        self.assertEqual(correction.item_ids.mapped("res_id"), [other_record.id])
