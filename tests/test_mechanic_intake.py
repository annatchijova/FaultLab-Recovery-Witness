import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

from mechanic_intake import FIELDS, confirmed_record, evaluate, openai_draft
from verify_case import parse_document, verify_document

BENCH = TOOLS.parent / "build" / "ecu_bench"


def sample_answers(**updates):
    return {**dict.fromkeys(FIELDS, ""), "symptom": "El módulo dejó de responder.", **updates}


class MechanicIntakeTests(unittest.TestCase):
    def test_draft_uses_structured_response_and_preserves_exact_fields(self):
        original = sample_answers(dtcs="U0100", measurement_value="12.6")
        returned = sample_answers(symptom="Se perdió comunicación con el módulo.",
                                  conditions="Inferred condition", dtcs="P0300", measurement_value="13")
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{"message": {"content": json.dumps(returned)}}],
        }).encode()
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}), patch(
            "mechanic_intake.urllib.request.urlopen", return_value=response
        ) as call:
            draft = openai_draft(original, "test-model")
        self.assertEqual(draft["symptom"], returned["symptom"])
        self.assertEqual(draft["conditions"], "")
        self.assertEqual(draft["dtcs"], "U0100")
        self.assertEqual(draft["measurement_value"], "12.6")
        body = json.loads(call.call_args.args[0].data)
        self.assertEqual(body["response_format"], {"type": "json_object"})

    def test_confirmed_record_validates_measurements_and_codes(self):
        with self.assertRaisesRegex(ValueError, "both"):
            confirmed_record(sample_answers(measurement_value="12.6"))
        with self.assertRaisesRegex(ValueError, "OBD-II"):
            confirmed_record(sample_answers(dtcs="unknown"))
        _, record = confirmed_record(sample_answers(dtcs="u0100, p0562",
                                                     freeze_frame="RPM 850",
                                                     measurement_name="Voltage",
                                                     measurement_value="12.6", measurement_unit="V"))
        self.assertEqual(record.dtcs, ("U0100", "P0562"))
        self.assertEqual(record.freeze_frame, {"reported_snapshot": "RPM 850"})
        self.assertEqual(record.measurements[0]["value"], "12.6")

    def test_intake_without_bench_retains_report_with_warning(self):
        document = parse_document(evaluate(sample_answers(), "", None))
        result = verify_document(document)
        self.assertTrue(result["readable"])
        self.assertFalse(result["valid"])
        self.assertEqual(result["bench_event_count"], 0)
        self.assertEqual(document["payload"]["observations"][0]["text"], sample_answers()["symptom"])

    @unittest.skipUnless(BENCH.is_file(), "requires the native host bench")
    def test_confirmed_intake_evaluates_distinct_host_traces(self):
        for scenario, matched, candidates in (
            ("nominal_exchange", "H0", ["H0"]),
            ("power_drop", "H1", ["H1"]),
            ("message_loss", "H2", ["H2"]),
            ("recovery_incomplete", "H3", ["H3"]),
            ("partial_capture", None, ["H1", "H2"]),
            ("divergent_trace", None, []),
        ):
            with self.subTest(scenario=scenario):
                document = parse_document(evaluate(sample_answers(), scenario, BENCH))
                self.assertTrue(verify_document(document)["valid"])
                payload = document["payload"]
                self.assertEqual(payload["decision"], "ABSTAIN")
                self.assertEqual(payload["bench_assessment"]["matched_hypothesis"], matched)
                self.assertEqual(payload["bench_assessment"]["candidate_prefixes"], candidates)
