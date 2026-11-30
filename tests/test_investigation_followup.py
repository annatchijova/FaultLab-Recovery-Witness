import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "tools"))

from recovery_witness.followup import MAX_FOLLOWUP_ROUNDS, apply_followup
from recovery_witness.harness import build_case_file
from recovery_witness.investigator import InvestigationInput, investigate
from recovery_witness.narrator import build_narration_summary, render_prompt
from verify_case import verify_document
from review_case import report


def initial_case():
    payload = investigate(InvestigationInput(
        case_id="FOLLOWUP-CASE",
        mechanic_observations=("Intermittent communication loss during startup.",),
        bench_observations=(),
    ))
    return build_case_file(payload)


class InvestigationFollowupTests(unittest.TestCase):
    def test_reported_clue_creates_sealed_v2_and_narrows_only_catalogue_compatibility(self):
        parent = initial_case()
        payload = apply_followup(parent, "module_initialization_recorded")
        case_file = build_case_file(payload)

        self.assertEqual(payload["schema_version"], "case-file.v2")
        self.assertEqual(payload["decision"], "ABSTAIN")
        self.assertEqual(payload["model_compatible_hypotheses"], ["H1"])
        self.assertEqual(payload["reported_followups"][0]["parent_case_sha256"], parent["sha256"])
        self.assertEqual(payload["bench_assessment"], parent["payload"]["bench_assessment"])
        self.assertTrue(verify_document(case_file)["case_schema_ok"])
        self.assertTrue(verify_document(case_file)["case_seal_ok"])
        self.assertIn("Mechanic-reported follow-up", report(json.dumps(case_file).encode()))
        prompt = render_prompt(build_narration_summary(case_file))
        self.assertIn("BEGIN MECHANIC-REPORTED FOLLOW-UP", prompt)
        self.assertIn("Do not interpret the compatibility set as a vehicle diagnosis.", prompt)

    def test_no_discriminating_record_preserves_current_candidates(self):
        parent = initial_case()
        payload = apply_followup(parent, "no_discriminating_record")

        self.assertEqual(payload["model_compatible_hypotheses"], ["H0", "H1", "H2", "H3"])
        self.assertEqual(payload["decision"], "ABSTAIN")

    def test_conflicting_catalogue_clues_produce_empty_set_without_diagnosis(self):
        parent = build_case_file(apply_followup(
            initial_case(), "module_initialization_recorded"))
        payload = apply_followup(parent, "communication_recovered_with_continuing_uptime")

        self.assertEqual(payload["model_compatible_hypotheses"], [])
        self.assertEqual(payload["decision"], "ABSTAIN")
        self.assertIn("No fixed reference hypothesis", payload["next_observation"])

    def test_followup_history_is_bounded_and_versioned(self):
        case_file = initial_case()
        for _ in range(MAX_FOLLOWUP_ROUNDS):
            case_file = build_case_file(apply_followup(case_file, "no_discriminating_record"))

        self.assertEqual(len(case_file["payload"]["reported_followups"]), MAX_FOLLOWUP_ROUNDS)
        self.assertTrue(verify_document(case_file)["case_schema_ok"])
        with self.assertRaisesRegex(ValueError, "maximum"):
            apply_followup(case_file, "no_discriminating_record")

    def test_invalid_clue_and_parent_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "supported"):
            apply_followup(initial_case(), "free text is not an enum")
        with self.assertRaisesRegex(ValueError, "version"):
            apply_followup({"payload": {"schema_version": "case-file.v9"},
                            "sha256": "0" * 64}, "no_discriminating_record")
        with self.assertRaisesRegex(ValueError, "supported case-file schema"):
            build_case_file({"schema_version": [], "case_id": "invalid"})

    def test_malformed_version_two_schema_is_rejected_without_internal_type_errors(self):
        payload = apply_followup(initial_case(), "module_initialization_recorded")
        payload["reported_followups"][0]["clue_code"] = []
        malformed_clue = build_case_file(payload)
        self.assertFalse(verify_document(malformed_clue)["case_schema_ok"])

        payload = apply_followup(initial_case(), "module_initialization_recorded")
        payload["hypotheses"][0]["id"] = []
        malformed_id = build_case_file(payload)
        self.assertFalse(verify_document(malformed_id)["case_schema_ok"])

        payload = apply_followup(initial_case(), "module_initialization_recorded")
        payload["hypotheses"][1]["prediction"] = "A different mechanism is predicted."
        malformed_catalogue = build_case_file(payload)
        self.assertFalse(verify_document(malformed_catalogue)["case_schema_ok"])

        payload = apply_followup(initial_case(), "module_initialization_recorded")
        payload["reported_followups"][0]["model_compatible_hypotheses"] = ["H2"]
        inconsistent_candidates = build_case_file(payload)
        self.assertFalse(verify_document(inconsistent_candidates)["case_schema_ok"])


if __name__ == "__main__":
    unittest.main()
