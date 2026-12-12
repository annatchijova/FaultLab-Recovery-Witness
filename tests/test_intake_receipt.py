import unittest

from recovery_witness.intake_receipt import (
    MAX_PENDING_RECEIPTS,
    discard_receipt,
    issue_receipt,
    read_receipt,
)


class IntakeReceiptTests(unittest.TestCase):
    def test_read_receipt_returns_the_issued_mode(self):
        receipts = {}
        receipt_id = issue_receipt(receipts, "openai", {"symptom": "a"})

        mode, edited = read_receipt(receipts, receipt_id, {"symptom": "a"})

        self.assertEqual(mode, "openai")
        self.assertEqual(edited, [])

    def test_read_receipt_reports_fields_that_changed_from_the_draft(self):
        receipts = {}
        receipt_id = issue_receipt(receipts, "local", {"symptom": "a", "scanner": ""})

        _, edited = read_receipt(receipts, receipt_id, {"symptom": "b", "scanner": ""})

        self.assertEqual(edited, ["symptom"])

    def test_read_receipt_rejects_unknown_id(self):
        with self.assertRaises(ValueError):
            read_receipt({}, "nonexistent", {})

    def test_read_receipt_rejects_non_string_id(self):
        with self.assertRaises(ValueError):
            read_receipt({}, None, {})

    def test_read_receipt_does_not_consume_it(self):
        receipts = {}
        receipt_id = issue_receipt(receipts, "local", {"symptom": "a"})

        read_receipt(receipts, receipt_id, {"symptom": "a"})
        read_receipt(receipts, receipt_id, {"symptom": "a"})

        self.assertIn(receipt_id, receipts)

    def test_discard_receipt_removes_it(self):
        receipts = {}
        receipt_id = issue_receipt(receipts, "local", {"symptom": "a"})

        discard_receipt(receipts, receipt_id)

        with self.assertRaises(ValueError):
            read_receipt(receipts, receipt_id, {"symptom": "a"})

    def test_discard_receipt_tolerates_an_unknown_or_non_string_id(self):
        discard_receipt({}, "nonexistent")
        discard_receipt({}, None)

    def test_a_client_supplied_mode_cannot_override_the_issued_one(self):
        """RW4-11: the server is the only source of truth for input_mode."""
        receipts = {}
        receipt_id = issue_receipt(receipts, "local", {"symptom": "a"})

        mode, _ = read_receipt(receipts, receipt_id, {"symptom": "a", "mode": "openai"})

        self.assertEqual(mode, "local")

    def test_non_dict_confirmed_treats_every_drafted_field_as_edited(self):
        receipts = {}
        receipt_id = issue_receipt(receipts, "local", {"symptom": "a", "scanner": "b"})

        _, edited = read_receipt(receipts, receipt_id, "not-a-dict")

        self.assertEqual(edited, ["scanner", "symptom"])

    def test_receipt_store_is_bounded(self):
        receipts = {}
        for index in range(MAX_PENDING_RECEIPTS + 10):
            issue_receipt(receipts, "local", {"symptom": str(index)})

        self.assertLessEqual(len(receipts), MAX_PENDING_RECEIPTS)


if __name__ == "__main__":
    unittest.main()
