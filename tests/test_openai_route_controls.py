"""Loopback controls for the opt-in model-backed intake route."""

from concurrent.futures import ThreadPoolExecutor
from email.message import Message
from io import BytesIO
import json
import sys
from pathlib import Path
from threading import BoundedSemaphore, Event, Lock
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from mechanic_intake import FIELDS
from recovery_witness.intake_receipt import issue_receipt
import serve_review


class OpenAIRouteControlTests(unittest.TestCase):
    def setUp(self):
        self.server = SimpleNamespace(
            server_port=8765, intake_model="fake-model", cases={}, bench=None,
            intake_receipts={}, budget_state_path=None,
            openai_draft_lock=Lock(), openai_call_lock=Lock(),
            openai_draft_count=0, openai_draft_limit=2,
            evaluation_slots=BoundedSemaphore(1), evaluation_budget_lock=Lock(),
            evaluation_count=0, evaluation_limit=10,
        )

    def post_draft(self, origin="same"):
        headers = Message()
        headers["Host"] = f"127.0.0.1:{self.server.server_port}"
        headers["Content-Type"] = "application/json"
        if origin == "same":
            headers["Origin"] = f"http://127.0.0.1:{self.server.server_port}"
        elif origin is not None:
            headers["Origin"] = origin
        body = json.dumps({"mode": "openai", "answers": {
            field: ("Intermittent timeout" if field == "symptom" else "")
            for field in FIELDS
        }}).encode()
        handler = serve_review.Workspace.__new__(serve_review.Workspace)
        handler.server = self.server
        handler.headers = headers
        handler.path = "/api/draft"
        handler.rfile = BytesIO(body)
        handler.wfile = BytesIO()
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        headers["Content-Length"] = str(len(body))
        handler.do_POST()
        return handler.send_response.call_args.args[0], handler.wfile.getvalue()

    def post_evaluation(self, confirmed=None, receipt_id="missing"):
        headers = Message()
        headers["Host"] = f"127.0.0.1:{self.server.server_port}"
        headers["Content-Type"] = "application/json"
        headers["Origin"] = f"http://127.0.0.1:{self.server.server_port}"
        if confirmed is None:
            confirmed = {
                field: ("Intermittent timeout" if field == "symptom" else "")
                for field in FIELDS
            }
        if receipt_id == "missing":
            receipt_id = issue_receipt(self.server.intake_receipts, "local", confirmed)
        body = json.dumps({
            "scenario": "message_loss", "confirmed": confirmed, "receipt_id": receipt_id,
        }).encode()
        handler = serve_review.Workspace.__new__(serve_review.Workspace)
        handler.server = self.server
        handler.headers = headers
        handler.path = "/api/evaluate"
        handler.rfile = BytesIO(body)
        handler.wfile = BytesIO()
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        headers["Content-Length"] = str(len(body))
        handler.do_POST()
        return handler.send_response.call_args.args[0]

    def test_model_route_rejects_missing_origin(self):
        with patch.object(serve_review, "openai_draft", return_value={}) as adapter:
            status, _ = self.post_draft(origin=None)

        self.assertEqual(status, 403)
        adapter.assert_not_called()

    def test_model_route_enforces_a_finite_thread_safe_request_budget(self):
        with patch.object(serve_review, "openai_draft", side_effect=lambda answers, model: answers) as adapter:
            with ThreadPoolExecutor(max_workers=8) as pool:
                responses = list(pool.map(lambda _: self.post_draft(), range(8)))

        statuses = [status for status, _ in responses]
        self.assertEqual(statuses.count(200), 2)
        self.assertEqual(statuses.count(429), 6)
        self.assertEqual(adapter.call_count, 2)

    def test_host_evaluation_budget_limits_bench_runs(self):
        self.server.cases = {"message_loss": None}
        self.server.evaluation_limit = 1
        with patch.object(serve_review, "evaluate", return_value=b"{}") as evaluator:
            statuses = [self.post_evaluation(), self.post_evaluation()]

        self.assertEqual(statuses, [200, 429])
        evaluator.assert_called_once()

    def test_invalid_host_evaluation_does_not_consume_budget(self):
        self.server.cases = {"message_loss": None}
        with patch.object(serve_review, "evaluate", return_value=b"{}") as evaluator:
            self.server.evaluation_limit = 1
            invalid_status = self.post_evaluation(confirmed={})
            valid_status = self.post_evaluation()

        self.assertEqual((invalid_status, valid_status), (422, 200))
        evaluator.assert_called_once()

    def test_evaluation_rejects_a_missing_or_unknown_receipt(self):
        self.server.cases = {"message_loss": None}
        with patch.object(serve_review, "evaluate", return_value=b"{}") as evaluator:
            missing_status = self.post_evaluation(receipt_id=None)
            unknown_status = self.post_evaluation(receipt_id="not-a-real-receipt")

        self.assertEqual((missing_status, unknown_status), (422, 422))
        evaluator.assert_not_called()

    def test_evaluation_sources_input_mode_from_the_server_issued_receipt_not_the_client(self):
        self.server.cases = {"message_loss": None}
        confirmed = {
            field: ("Intermittent timeout" if field == "symptom" else "")
            for field in FIELDS
        }
        receipt_id = issue_receipt(self.server.intake_receipts, "openai", confirmed)
        with patch.object(serve_review, "evaluate", return_value=b"{}") as evaluator:
            status = self.post_evaluation(confirmed=confirmed, receipt_id=receipt_id)

        self.assertEqual(status, 200)
        self.assertEqual(evaluator.call_args.kwargs["input_mode"], "openai")
        self.assertEqual(evaluator.call_args.kwargs["edited_fields"], [])
        self.assertNotIn(receipt_id, self.server.intake_receipts)

    def test_evaluation_reports_fields_the_mechanic_changed_from_the_draft(self):
        self.server.cases = {"message_loss": None}
        draft = {field: "" for field in FIELDS}
        draft["symptom"] = "Original drafted symptom"
        receipt_id = issue_receipt(self.server.intake_receipts, "openai", draft)
        confirmed = dict(draft)
        confirmed["symptom"] = "Mechanic's edited symptom"
        with patch.object(serve_review, "evaluate", return_value=b"{}") as evaluator:
            status = self.post_evaluation(confirmed=confirmed, receipt_id=receipt_id)

        self.assertEqual(status, 200)
        self.assertEqual(evaluator.call_args.kwargs["edited_fields"], ["symptom"])

    def test_failed_evaluation_does_not_burn_the_receipt_for_a_retry(self):
        self.server.cases = {"message_loss": None}
        receipt_id = issue_receipt(self.server.intake_receipts, "local", {})
        with patch.object(serve_review, "evaluate", return_value=b"{}"):
            first_status = self.post_evaluation(confirmed={}, receipt_id=receipt_id)
            second_status = self.post_evaluation(receipt_id=receipt_id)

        self.assertEqual(first_status, 422)
        self.assertEqual(second_status, 200)

    def test_host_evaluation_semaphore_rejects_concurrent_bench_runs(self):
        self.server.cases = {"message_loss": None}
        self.server.evaluation_limit = 5
        started, release = Event(), Event()

        def slow_evaluation(*args, **kwargs):
            started.set()
            release.wait(timeout=2)
            return b"{}"

        with patch.object(serve_review, "evaluate", side_effect=slow_evaluation) as evaluator:
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(self.post_evaluation)
                self.assertTrue(started.wait(timeout=2))
                second = pool.submit(self.post_evaluation)
                release.set()
                second_status = second.result(timeout=2)
                first_status = first.result(timeout=2)

        self.assertEqual((first_status, second_status), (200, 429))
        evaluator.assert_called_once()


if __name__ == "__main__":
    unittest.main()
