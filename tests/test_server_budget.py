import tempfile
import unittest
from pathlib import Path

from recovery_witness.server_budget import load_budget_state, save_budget_state


class ServerBudgetTests(unittest.TestCase):
    def test_missing_file_loads_as_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            self.assertEqual(load_budget_state(path),
                              {"openai_draft_count": 0, "evaluation_count": 0})

    def test_round_trip_preserves_counters(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_budget_state(path, {"openai_draft_count": 3, "evaluation_count": 7})
            self.assertEqual(load_budget_state(path),
                              {"openai_draft_count": 3, "evaluation_count": 7})

    def test_corrupt_file_resets_to_zero_rather_than_raising(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            path.write_text("not json", encoding="utf-8")
            self.assertEqual(load_budget_state(path),
                              {"openai_draft_count": 0, "evaluation_count": 0})

    def test_unexpected_shape_resets_to_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            path.write_text('{"schema_version": "server-budget-state.v1", "openai_draft_count": 3}',
                             encoding="utf-8")
            self.assertEqual(load_budget_state(path),
                              {"openai_draft_count": 0, "evaluation_count": 0})

    def test_negative_or_float_counters_reset_to_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            path.write_text(
                '{"schema_version": "server-budget-state.v1", '
                '"openai_draft_count": -1, "evaluation_count": 0}',
                encoding="utf-8")
            self.assertEqual(load_budget_state(path),
                              {"openai_draft_count": 0, "evaluation_count": 0})
            path.write_text(
                '{"schema_version": "server-budget-state.v1", '
                '"openai_draft_count": 1.5, "evaluation_count": 0}',
                encoding="utf-8")
            self.assertEqual(load_budget_state(path),
                              {"openai_draft_count": 0, "evaluation_count": 0})

    def test_wrong_schema_version_resets_to_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            path.write_text(
                '{"schema_version": "server-budget-state.v2", '
                '"openai_draft_count": 9, "evaluation_count": 9}',
                encoding="utf-8")
            self.assertEqual(load_budget_state(path),
                              {"openai_draft_count": 0, "evaluation_count": 0})

    def test_save_creates_parent_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "state.json"
            save_budget_state(path, {"openai_draft_count": 1, "evaluation_count": 2})
            self.assertTrue(path.is_file())
            self.assertEqual(load_budget_state(path),
                              {"openai_draft_count": 1, "evaluation_count": 2})


if __name__ == "__main__":
    unittest.main()
