"""Schema, integrity and observation guarantees for independent case consumers."""

import json
from pathlib import Path
import sys
import unittest

from recovery_witness.harness import build_case_file
from recovery_witness.investigator import InvestigationInput, investigate
from recovery_witness.mechanic_record import MechanicRecord
from recovery_witness.sealing import chain_events

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from review_case import report
from verify_case import host_events, parse_document, verify_document


class CaseConsumerTests(unittest.TestCase):
    def test_report_recomputes_probe_instead_of_trusting_resealed_assessment(self):
        events = chain_events([
            dict(schema_version="event.v1", case_id="case", run_id="run", sequence=1,
                 event_type="diagnostic_request", source="bench", clock_domain="simulated",
                 observed=True),
            dict(schema_version="event.v1", case_id="case", run_id="run", sequence=2,
                 event_type="response_timeout", source="bench", clock_domain="simulated",
                 observed=True),
        ])
        payload = investigate(InvestigationInput(
            "case", ("Intermittent timeout",), tuple(events)))
        payload["hypotheses"][1]["mechanism"] = "caller_supplied_label"
        payload["bench_assessment"]["next_bench_probe"] = {
            "sequence": 99,
            "predictions": {"H1": "forged_event"},
        }
        document = build_case_file(payload)

        rendered = report(json.dumps(document).encode())

        self.assertIn("Next simulated bench observation: sequence 3", rendered)
        self.assertIn('H1 predicts "module_restart"', rendered)
        self.assertIn('H2 predicts "transport_recovered"', rendered)
        self.assertIn("differs from stored assessment; recomputed output is shown", rendered)
        self.assertIn("hypothesis descriptions differ from the fixed reference catalogue", rendered)
        self.assertNotIn("forged_event", rendered)
        self.assertIn("not vehicle observations", rendered)
        self.assertIn("does not authenticate the producer", rendered)

    def test_mechanic_only_case_is_reviewable_without_bench_attestation(self):
        payload = investigate(InvestigationInput("case", ("Intermittent timeout",), ()))
        document = build_case_file(payload)
        result = verify_document(document)
        self.assertFalse(result["valid"])
        self.assertTrue(result["readable"])
        self.assertEqual(result["bench_event_count"], 0)
        self.assertIsNone(result["event_integrity_ok"])
        self.assertIn("No observations recorded", report(json.dumps(document).encode()))
        self.assertIn("Next simulated bench observation: sequence 2", report(json.dumps(document).encode()))
        with self.assertRaisesRegex(ValueError, "No host events"):
            host_events(payload)

    def test_unsupported_observation_fails_schema_despite_correct_seal(self):
        document = build_case_file({"schema_version": "case-file.v1", "case_id": "case",
                                    "observations": [{"source": "unrecognized"}]})
        result = verify_document(document)
        self.assertTrue(result["case_seal_ok"])
        self.assertFalse(result["case_schema_ok"])
        self.assertFalse(result["valid"])

    def test_historical_projected_events_retain_seal_without_chain(self):
        payload = {"schema_version": "case-file.v1", "case_id": "historic", "observations": [
            {"source": "bench", "event_type": "diagnostic_request", "sequence": 1}
        ], "hypotheses": [
            {"mechanism": "first", "prediction": "one"},
            {"mechanism": "second", "prediction": "two"},
        ], "bench_assessment": {
            "schema_version": "host-signature-assessment.v1",
            "scope": "Ordered public events from one simulated host fixture",
            "requested_experiment": "Capture an ordered diagnostic exchange.",
            "reason": "The reference signatures differ.", "steps": [],
            "matched_hypothesis": None, "candidate_prefixes": [],
            "next_bench_probe": None,
        }, "next_observation": "Collect another event.", "decision": "ABSTAIN",
            "decision_scope": "A lab plan does not establish vehicle truth."}
        result = verify_document(build_case_file(payload))
        self.assertTrue(result["readable"])
        self.assertTrue(result["case_seal_ok"])
        self.assertIsNone(result["event_linkage_ok"])
        self.assertFalse(result["valid"])

    def test_malformed_payload_and_duplicate_fields(self):
        for document in (None, [], {"payload": []}):
            self.assertFalse(verify_document(document)["valid"])
        with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
            parse_document(b'{"nested":{"status":true,"status":false}}')

    def test_capture_consumers_require_consistent_typed_metadata(self):
        event = dict(schema_version="event.v1", case_id="case", run_id="run", source="bench",
                     clock_domain="simulated", observed=True, event_type="module_restart", sequence=1)
        for bad_event in (dict(event, sequence=True), dict(event, case_id="other"),
                          dict(event, clock_domain="unknown"), dict(event, observed=False),
                          dict(event, run_id="ré"), dict(event, run_id="r" * 129)):
            with self.subTest(event=bad_event), self.assertRaisesRegex(ValueError, "Invalid host event"):
                host_events({"case_id": "case", "observations": [bad_event]})

    def test_verifier_rejects_malformed_known_mechanic_record_before_rendering(self):
        payload = investigate(InvestigationInput(
            "case", ("Intermittent timeout",), (),
            mechanic_record=MechanicRecord(dtcs=("U0100",)),
        ))
        payload["mechanic_record"] = {"schema_version": "mechanic-record.v1"}
        document = build_case_file(payload)

        result = verify_document(document)

        self.assertTrue(result["case_seal_ok"])
        self.assertFalse(result["case_schema_ok"])
        self.assertFalse(result["valid"])
        with self.assertRaises(ValueError):
            report(json.dumps(document).encode())

    def test_verifier_accepts_a_mechanic_record_with_provenance_fields(self):
        payload = investigate(InvestigationInput(
            "case", ("Intermittent timeout",), (),
            mechanic_record=MechanicRecord(
                dtcs=("U0100",), input_mode="openai", edited_fields=("symptom",)),
        ))
        document = build_case_file(payload)

        result = verify_document(document)

        self.assertTrue(result["case_schema_ok"])

    def test_verifier_rejects_an_unknown_input_mode(self):
        payload = investigate(InvestigationInput(
            "case", ("Intermittent timeout",), (),
            mechanic_record=MechanicRecord(dtcs=("U0100",)),
        ))
        payload["mechanic_record"]["input_mode"] = "human"
        document = build_case_file(payload)

        result = verify_document(document)

        self.assertFalse(result["case_schema_ok"])

    def test_verifier_rejects_malformed_current_consumer_fields(self):
        for field, value in (("hypotheses", [{"mechanism": "missing prediction"}]),
                             ("bench_assessment", "not an object"),
                             ("decision", None)):
            payload = investigate(InvestigationInput("case", ("Timeout",), ()))
            payload[field] = value
            result = verify_document(build_case_file(payload))
            with self.subTest(field=field):
                self.assertFalse(result["case_schema_ok"])
                self.assertFalse(result["valid"])

        payload = investigate(InvestigationInput("case", ("Timeout",), ()))
        del payload["decision"]
        result = verify_document(build_case_file(payload))
        self.assertFalse(result["case_schema_ok"])
        self.assertFalse(result["readable"])
