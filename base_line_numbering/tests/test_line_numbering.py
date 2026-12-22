# Copyright 2026 Camptocamp SA
# @author Simone Orsi <simone.orsi@camptocamp.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)
from unittest.mock import patch

from odoo.fields import Command
from odoo.orm.model_classes import add_to_registry
from odoo.tests import TransactionCase


class TestLineNumbering(TransactionCase):
    @classmethod
    def setUpClass(cls):
        """Load the fake order and line models."""
        super().setUpClass()
        from .fake_models import LineNumberingTestLine, LineNumberingTestOrder

        fake_models = (LineNumberingTestOrder, LineNumberingTestLine)
        model_names = [model._name for model in fake_models]
        for model in fake_models:
            add_to_registry(cls.registry, model)
        cls.registry._setup_models__(cls.env.cr, model_names)
        cls.registry.init_models(cls.env.cr, model_names, {"models_to_check": True})
        for model_name in model_names:
            cls.addClassCleanup(cls.registry.__delitem__, model_name)
        cls.order_model = cls.env["line.numbering.test.order"]

    def _create_order(self, *names, **kw):
        """Create an order with one line per name."""
        return self.order_model.create(
            {
                "name": "Test",
                "line_ids": [Command.create({"name": name}) for name in names],
                **kw,
            }
        )

    def _positions(self, order):
        """Positions of the order's lines, in their order."""
        return order.line_ids.mapped("position")

    def test_create_numbers_lines(self):
        """Lines get positions 1, 2, 3 when the order is created."""
        order = self._create_order("A", "B", "C")
        self.assertEqual(self._positions(order), [1, 2, 3])

    def test_write_add_line_renumbers(self):
        """A line added through the lines field is numbered after the others."""
        order = self._create_order("A")
        order.write({"line_ids": [Command.create({"name": "B"})]})
        self.assertEqual(self._positions(order), [1, 2])

    def test_write_remove_line_renumbers(self):
        """Removing a line closes the gap in the positions."""
        order = self._create_order("A", "B", "C")
        order.write({"line_ids": [Command.delete(order.line_ids[0].id)]})
        self.assertEqual(self._positions(order), [1, 2])

    def test_positions_follow_line_order(self):
        """Positions follow the lines' model order, not their creation order."""
        order = self._create_order("A", "B")
        line_a, line_b = order.line_ids
        line_b.sequence = 1
        order.renumber_lines_positions()
        self.assertEqual(line_b.position, 1)
        self.assertEqual(line_a.position, 2)

    def test_write_other_field_does_not_renumber(self):
        """Writing a field other than the lines leaves positions untouched."""
        order = self._create_order("A", "B")
        order.line_ids[0].position = 99
        order.write({"name": "Renamed"})
        self.assertEqual(self._positions(order), [99, 2])

    def test_skip_context_key(self):
        """The skip context key disables only the automatic numbering."""
        order = self._create_order("A", "B").with_context(skip_line_auto_renumber=True)
        order.write({"line_ids": [Command.create({"name": "C"})]})
        self.assertEqual(self._positions(order), [1, 2, 0])
        order.renumber_lines_positions()
        self.assertEqual(self._positions(order), [1, 2, 3])

    def test_step(self):
        """Positions are multiples of the numbering step."""
        with patch.object(type(self.order_model), "_line_numbering_step", 10):
            order = self._create_order("A", "B", "C")
        self.assertEqual(self._positions(order), [10, 20, 30])

    def test_char_position_field(self):
        """A char position field gets the positions as strings."""
        order_class = type(self.order_model)
        with (
            patch.object(
                order_class, "_line_numbering_position_field", "position_char"
            ),
            patch.object(order_class, "_line_numbering_step", 10),
        ):
            order = self._create_order("A", "B")
            line_a = order.line_ids[0]
            with self.assertQueryCount(0):
                # Unchanged positions are not written again
                order.renumber_lines_positions()
        self.assertEqual(order.line_ids.mapped("position_char"), ["10", "20"])
        self.assertEqual(line_a.position_char, "10")
        self.assertEqual(self._positions(order), [0, 0])

    def test_line_renumber_needed_default(self):
        """Automatic renumbering is enabled unless opted out."""
        order = self._create_order("A")
        self.assertTrue(order._line_renumber_needed())

    def test_line_renumber_trigger_fields_default(self):
        """The lines field is the default write() trigger."""
        self.assertEqual(self.order_model._line_renumber_trigger_fields(), ["line_ids"])

    def test_line_renumber_needed_opt_out(self):
        """Overriding _line_renumber_needed skips only automatic renumbering."""
        order_class = type(self.order_model)
        with patch.object(order_class, "_line_renumber_needed", return_value=False):
            order = self._create_order("A", "B")
        self.assertEqual(self._positions(order), [0, 0])
        order.renumber_lines_positions()
        self.assertEqual(self._positions(order), [1, 2])

    def test_create_skip_context(self):
        """The skip context key also disables numbering on create."""
        order = self.order_model.with_context(skip_line_auto_renumber=True).create(
            {
                "name": "Test",
                "line_ids": [Command.create({"name": n}) for n in ("A", "B")],
            }
        )
        self.assertEqual(self._positions(order), [0, 0])

    def test_create_multi_records(self):
        """Each record gets its lines numbered on a batch create."""
        orders = self.order_model.create(
            [
                {
                    "name": "One",
                    "line_ids": [Command.create({"name": "A"})],
                },
                {
                    "name": "Two",
                    "line_ids": [
                        Command.create({"name": "B"}),
                        Command.create({"name": "C"}),
                    ],
                },
            ]
        )
        self.assertEqual(orders[0].line_ids.mapped("position"), [1])
        self.assertEqual(orders[1].line_ids.mapped("position"), [1, 2])

    def test_custom_trigger_fields(self):
        """A custom trigger field list renumbers on unrelated write keys."""
        order_class = type(self.order_model)
        order = self._create_order("A", "B")
        order.line_ids[0].position = 99
        with patch.object(
            order_class, "_line_renumber_trigger_fields", return_value=["name"]
        ):
            order.write({"name": "Renamed"})
        self.assertEqual(self._positions(order), [1, 2])

    def test_custom_get_lines(self):
        """Only lines returned by _line_renumber_get_lines are numbered."""
        order = self._create_order("A", "B", "C")
        order.line_ids.write({"position": 0})
        line_a = order.line_ids[0]
        order_class = type(self.order_model)
        with patch.object(
            order_class,
            "_line_renumber_get_lines",
            return_value=order.line_ids.filtered(lambda line: line == line_a),
        ):
            order.renumber_lines_positions()
        self.assertEqual(line_a.position, 1)
        self.assertEqual(order.line_ids[1].position, 0)
        self.assertEqual(order.line_ids[2].position, 0)
