from email.message import Message
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "python"))

import serve_review
from recovery_witness.harness import build_case_file
from recovery_witness.investigator import InvestigationInput, investigate
from recovery_witness.sealing import CANONICALIZE_VERSION, chain_events, seal
from verify_case import parse_document, verify_document


class FollowupRouteTests(unittest.TestCase):
    def get_intake_options(self):
        headers = Message()
        headers["Host"] = "127.0.0.1:8765"
        handler = serve_review.Workspace.__new__(serve_review.Workspace)
        handler.server = SimpleNamespace(server_port=8765, intake_model=None, cases={})
        handler.headers = headers
        handler.path = "/api/intake-options"
        handler.wfile = BytesIO()
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        handler.do_GET()
        return handler.send_response.call_args.args[0], json.loads(handler.wfile.getvalue())

    def post(self, parent, clue_code="module_initialization_recorded"):
        body = json.dumps({"parent": parent, "clue_code": clue_code}).encode()
        headers = Message()
        headers["Host"] = "127.0.0.1:8765"
        headers["Content-Type"] = "application/json"
        headers["Content-Length"] = str(len(body))
        handler = serve_review.Workspace.__new__(serve_review.Workspace)
        handler.server = SimpleNamespace(server_port=8765)
        handler.headers = headers
        handler.path = "/api/followup"
        handler.rfile = BytesIO(body)
        handler.wfile = BytesIO()
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        handler.do_POST()
        return handler.send_response.call_args.args[0], handler.wfile.getvalue()

    def initial_case(self):
        payload = investigate(InvestigationInput(
            "FOLLOWUP-HTTP", ("Intermittent timeout",), ()))
        return build_case_file(payload)

    def test_workspace_publishes_bounded_followup_catalogue(self):
        status, options = self.get_intake_options()

        self.assertEqual(status, 200)
        self.assertEqual(options["followup_round_limit"], 8)
        self.assertIn("module_initialization_recorded",
                      [item["code"] for item in options["followups"]])

    def test_route_seals_followup_and_keeps_vehicle_decision_abstaining(self):
        status, body = self.post(self.initial_case())
        result = parse_document(body)

        self.assertEqual(status, 200)
        self.assertTrue(verify_document(result)["case_schema_ok"])
        self.assertEqual(result["payload"]["schema_version"], "case-file.v2")
        self.assertEqual(result["payload"]["decision"], "ABSTAIN")
        self.assertEqual(result["payload"]["model_compatible_hypotheses"], ["H1"])

    def test_review_returns_recomputed_assessment_and_flags_stored_mismatch(self):
        events = chain_events([
            dict(schema_version="event.v1", case_id="REVIEW-HTTP", run_id="run", sequence=1,
                 event_type="diagnostic_request", source="bench", clock_domain="simulated",
                 observed=True),
            dict(schema_version="event.v1", case_id="REVIEW-HTTP", run_id="run", sequence=2,
                 event_type="response_timeout", source="bench", clock_domain="simulated",
                 observed=True),
        ])
        payload = investigate(InvestigationInput(
            "REVIEW-HTTP", ("Intermittent timeout",), tuple(events)))
        payload["hypotheses"][1]["mechanism"] = "caller_supplied_label"
        payload["bench_assessment"]["next_bench_probe"] = {
            "sequence": 99, "predictions": {"H1": "forged_event"},
        }
        document = build_case_file(payload)

        result = serve_review.review(json.dumps(document).encode())

        self.assertEqual(result["derived_bench_assessment"]["next_bench_probe"]["sequence"], 3)
        self.assertFalse(result["bench_assessment_matches_events"])
        self.assertFalse(result["hypothesis_catalogue_matches"])

    def test_route_rejects_forged_parent_seal(self):
        parent = self.initial_case()
        parent["payload"]["decision"] = "DIAGNOSE"
        status, body = self.post(parent)

        self.assertEqual(status, 422)
        self.assertIn(b"parent case", body.lower())

    def test_route_rejects_unknown_clue_without_sealing_it(self):
        status, body = self.post(self.initial_case(), "free_text")

        self.assertEqual(status, 422)
        self.assertIn(b"supported follow-up", body.lower())

    def test_route_rejects_resealed_parent_with_wrong_hypothesis_id_type(self):
        payload = self.initial_case()["payload"]
        payload["hypotheses"][0]["id"] = []
        parent = build_case_file(payload)
        status, _ = self.post(parent)

        self.assertEqual(status, 422)

    def test_route_rejects_resealed_parent_with_changed_catalogue_meaning(self):
        payload = self.initial_case()["payload"]
        payload["hypotheses"][1]["prediction"] = "A different mechanism is predicted."
        parent = build_case_file(payload)
        status, body = self.post(parent)

        self.assertEqual(status, 422)
        self.assertIn(b"fixed hypothesis catalogue", body.lower())

    def test_route_does_not_copy_hidden_oracle_data_from_parent(self):
        payload = dict(self.initial_case()["payload"])
        payload["oracle_truth"] = {"fault": "PRIVATE-ORACLE-CANARY"}
        parent = {
            "schema_version": "sealed-case-file.v1",
            "canonicalize_version": CANONICALIZE_VERSION,
            "payload": payload,
            "sha256": seal(payload),
        }

        status, body = self.post(parent)

        self.assertEqual(status, 422)
        self.assertNotIn(b"PRIVATE-ORACLE-CANARY", body)


if __name__ == "__main__":
    unittest.main()
