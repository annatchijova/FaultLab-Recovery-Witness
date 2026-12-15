"""Serve the local Recovery Witness case workspace."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from threading import BoundedSemaphore, Lock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from export_report_pdf import build_pdf
from review_case import matches_fixed_hypothesis_catalogue, recompute_bench_assessment, report
from verify_case import MAX_CASE_FILE_BYTES, parse_document, verify_document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from mechanic_intake import answers, confirmed_record, evaluate, openai_draft
from recovery_witness.narrator_openai import DEFAULT_MODEL
from recovery_witness.followup import CLUES, MAX_FOLLOWUP_ROUNDS, apply_followup
from recovery_witness.harness import build_case_file
from recovery_witness.intake_receipt import discard_receipt, issue_receipt, read_receipt
from recovery_witness.server_budget import load_budget_state, save_budget_state
from case_studies import case_study_metadata, load_case_studies, review_case_study

MAX_CASE = MAX_CASE_FILE_BYTES
MAX_OPENAI_DRAFTS = 5
MAX_HOST_EVALUATIONS = 10
MAX_CONCURRENT_HOST_EVALUATIONS = 1
MAX_HTTP_WORKERS = 8
MAX_FOLLOWUP_BODY_BYTES = MAX_CASE_FILE_BYTES + 4_096
MAX_BODY_RECEIVE_SECONDS = 30
SCENARIOS = ("power_drop", "message_loss", "recovery_incomplete",
             "nominal_exchange", "partial_capture", "divergent_trace")
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
DOWNLOADS = {
    "/downloads/recovery-witness-qnx-global-hackathon.pdf": (
        ROOT / "Recovery Witness · QNX Global Hackathon.pdf",
        "application/pdf",
        "Recovery-Witness-QNX-Global-Hackathon.pdf",
    ),
}


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """Reject excess connections instead of creating unbounded request threads."""

    def __init__(self, server_address, request_handler):
        self._worker_slots = BoundedSemaphore(MAX_HTTP_WORKERS)
        super().__init__(server_address, request_handler)

    def process_request(self, request, client_address):
        if not self._worker_slots.acquire(blocking=False):
            body = b'{"error":"Workspace is busy."}'
            response = (
                b"HTTP/1.1 503 Service Unavailable\r\n"
                b"Connection: close\r\n"
                b"Content-Type: application/json\r\n"
                + f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
                + body
            )
            try:
                request.sendall(response)
            except OSError:
                pass
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._worker_slots.release()
            try:
                self.shutdown_request(request)
            except OSError:
                pass
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._worker_slots.release()


def demo_cases(bench):
    cases = {}
    with tempfile.TemporaryDirectory(prefix="recovery-witness-") as directory:
        for scenario in SCENARIOS:
            path = Path(directory) / f"{scenario}.json"
            subprocess.run([
                sys.executable, "-m", "recovery_witness.cli", "--bench", str(bench),
                "--fault", scenario, "--case-id", f"HOST-{scenario.replace('_', '-')}",
                "--mechanic-observation", "Training example: intermittent diagnostic communication.",
                "--dtc", "U0100", "--output", str(path),
                "--oracle-file", str(path.with_suffix(".oracle.json")),
            ], env={**os.environ, "PYTHONPATH": str(ROOT / "python")},
                stdout=subprocess.DEVNULL, timeout=30, check=True)
            cases[scenario] = path.read_bytes()
    return cases


def review(data):
    document = parse_document(data)
    if document.get("schema_version") == "sealed-case-study.v1":
        return review_case_study(data)
    verification = verify_document(document)
    if not verification["readable"]:
        raise ValueError(" / ".join(verification["issues"]))
    # The text consumer also checks the fields it needs for review and export.
    report(data)
    payload = document["payload"]
    if "mechanic_record" in payload:
        record = payload["mechanic_record"]
        if not isinstance(record["dtcs"], list):
            raise ValueError("Reported DTCs must be a list.")
        if record.get("freeze_frame"):
            record["freeze_frame"] = json.dumps(record["freeze_frame"], indent=2, ensure_ascii=True)
        for measurement in record["measurements"]:
            measurement["value"] = str(measurement["value"])
    derived_assessment = recompute_bench_assessment(payload)
    return {"payload": payload, "sha256": document["sha256"], "verification": verification,
            "derived_bench_assessment": derived_assessment,
            "hypothesis_catalogue_matches": matches_fixed_hypothesis_catalogue(payload),
            "bench_assessment_matches_events": (
                derived_assessment == payload.get("bench_assessment")
                if derived_assessment is not None else None)}


class Workspace(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(10)
        super().setup()

    def respond(self, status, data, media_type, *, attachment=False, download_name=None):
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        if attachment:
            name = download_name or "case-report.pdf"
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        self.wfile.write(data)

    def json(self, status, data):
        self.respond(status, json.dumps(data, ensure_ascii=True).encode(), "application/json")

    def read_body_with_deadline(self, length):
        """Read a bounded request body with both idle and absolute deadlines."""
        deadline = time.monotonic() + MAX_BODY_RECEIVE_SECONDS
        chunks = []
        remaining = length
        while remaining:
            seconds_left = deadline - time.monotonic()
            if seconds_left <= 0:
                raise TimeoutError("request body deadline exceeded")
            connection = getattr(self, "connection", None)
            if connection is not None:
                connection.settimeout(min(10, seconds_left))
            chunk = self.rfile.read(min(8192, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def allowed_host(self):
        # expected_host is an opt-in override (unset by the local CLI workspace,
        # so getattr's default below reproduces the original 127.0.0.1-only
        # behavior exactly); a deliberately public deployment sets it to None.
        expected = getattr(self.server, "expected_host", f"127.0.0.1:{self.server.server_port}")
        if expected is None or self.headers.get("Host") == expected:
            return True
        self.json(403, {"error": "Open the workspace using its 127.0.0.1 address."})
        return False

    def do_GET(self):
        if not self.allowed_host():
            return
        if self.path in ASSETS:
            name, media_type = ASSETS[self.path]
            self.respond(200, (ROOT / "web" / name).read_bytes(), media_type)
        elif self.path in DOWNLOADS:
            path, media_type, download_name = DOWNLOADS[self.path]
            self.respond(200, path.read_bytes(), media_type, attachment=True,
                         download_name=download_name)
        elif self.path == "/favicon.ico":
            self.respond(204, b"", "image/x-icon")
        elif self.path == "/api/intake-options":
            self.json(200, {"openai": self.server.intake_model is not None,
                            "scenarios": list(self.server.cases),
                            "case_studies": case_study_metadata(getattr(self.server, "case_studies", {})),
                            "followups": [{"code": code, "label": definition["label"]}
                                          for code, definition in CLUES.items()],
                            "followup_round_limit": MAX_FOLLOWUP_ROUNDS})
        elif self.path == "/api/demos":
            self.json(200, list(self.server.cases))
        elif self.path.startswith("/api/demo/") and self.path[10:] in self.server.cases:
            self.respond(200, self.server.cases[self.path[10:]], "application/json")
        elif (self.path.startswith("/api/case-study/")
              and self.path[16:] in getattr(self.server, "case_studies", {})):
            self.respond(200, self.server.case_studies[self.path[16:]], "application/json")
        else:
            self.json(404, {"error": "Workspace route not found."})

    def do_POST(self):
        if not self.allowed_host():
            return
        origin = self.headers.get("Origin")
        # expected_origin follows the same opt-in override pattern as
        # expected_host above.
        expected_origin = getattr(self.server, "expected_origin", f"http://127.0.0.1:{self.server.server_port}")
        if expected_origin is not None and origin is not None and origin != expected_origin:
            self.json(403, {"error": "Open cases from the local workspace."})
            return
        if (self.path == "/api/draft" and self.server.intake_model is not None
                and origin is None):
            self.json(403, {"error": "Open the workspace before requesting an OpenAI draft."})
            return
        if self.path not in ("/api/review", "/api/pdf", "/api/draft", "/api/evaluate",
                             "/api/followup"):
            self.json(404, {"error": "Workspace route not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json(415, {"error": "Select a sealed case JSON file."})
            return
        raw_length = self.headers.get("Content-Length", "")
        if (self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1
                or not raw_length.isascii() or not raw_length.isdecimal() or len(raw_length) > 10):
            self.json(400, {"error": "Invalid case length."})
            return
        length = int(raw_length)
        max_length = MAX_FOLLOWUP_BODY_BYTES if self.path == "/api/followup" else MAX_CASE
        if length > max_length:
            self.json(413, {"error": "Select a case file of 1 MiB or smaller."})
            return
        try:
            data = self.read_body_with_deadline(length)
        except TimeoutError:
            self.json(408, {"error": "Timed out while receiving the case body."})
            return
        if len(data) != length:
            self.json(400, {"error": "The case file was incomplete."})
            return
        try:
            if self.path == "/api/draft":
                return self.handle_draft(parse_document(data))
            if self.path == "/api/evaluate":
                return self.handle_evaluation(parse_document(data))
            if self.path == "/api/followup":
                return self.handle_followup(parse_document(data))
            if self.path == "/api/review":
                result = review(data)
            else:
                result = build_pdf(report(data))
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
            self.json(422, {"error": f"Cannot open case. {error}"})
            return
        except (RuntimeError, OSError) as error:
            self.json(503, {"error": str(error) if self.path == "/api/draft"
                            else "The host bench could not complete this run."})
            return
        if self.path == "/api/review":
            self.json(200, result)
        else:
            self.respond(200, result, "application/pdf", attachment=True)

    def persist_budget(self):
        """Save the in-memory call budgets so a restart cannot reset them (RW4-05/06)."""
        path = getattr(self.server, "budget_state_path", None)
        if path is not None:
            save_budget_state(path, {
                "openai_draft_count": self.server.openai_draft_count,
                "evaluation_count": self.server.evaluation_count,
            })

    def handle_draft(self, data):
        if not isinstance(data, dict) or set(data) != {"answers", "mode"}:
            raise ValueError("Invalid intake request.")
        original = answers(data["answers"])
        mode = data["mode"]
        if mode == "local":
            draft = original
        elif mode == "openai" and self.server.intake_model is not None:
            with self.server.openai_call_lock:
                with self.server.openai_draft_lock:
                    if self.server.openai_draft_count >= self.server.openai_draft_limit:
                        self.json(429, {"error": "The OpenAI draft limit for this server has been reached."})
                        return
                    self.server.openai_draft_count += 1
                    self.persist_budget()
                draft = openai_draft(original, self.server.intake_model)
        else:
            raise ValueError("This synthesis mode is unavailable.")
        receipt_id = issue_receipt(self.server.intake_receipts, mode, draft)
        self.json(200, {"draft": draft, "mode": mode, "receipt_id": receipt_id})

    def handle_evaluation(self, data):
        if not isinstance(data, dict) or set(data) != {"confirmed", "scenario", "receipt_id"}:
            raise ValueError("Confirm the mechanic record and select an evaluation.")
        scenario = data["scenario"]
        if not isinstance(scenario, str) or (scenario and scenario not in self.server.cases):
            raise ValueError("Select an available host scenario.")
        receipt_id = data["receipt_id"]
        input_mode, edited_fields = read_receipt(
            self.server.intake_receipts, receipt_id, data["confirmed"])
        confirmed_record(data["confirmed"], input_mode=input_mode, edited_fields=edited_fields)
        if scenario:
            if not self.server.evaluation_slots.acquire(blocking=False):
                self.json(429, {"error": "A host evaluation is already running."})
                return
            try:
                with self.server.evaluation_budget_lock:
                    if self.server.evaluation_count >= self.server.evaluation_limit:
                        self.json(429, {"error": "The host evaluation limit for this server has been reached."})
                        return
                    self.server.evaluation_count += 1
                    self.persist_budget()
                result = evaluate(data["confirmed"], scenario, self.server.bench,
                                   input_mode=input_mode, edited_fields=edited_fields)
            finally:
                self.server.evaluation_slots.release()
        else:
            result = evaluate(data["confirmed"], scenario, self.server.bench,
                               input_mode=input_mode, edited_fields=edited_fields)
        discard_receipt(self.server.intake_receipts, receipt_id)
        self.respond(200, result, "application/json")

    def handle_followup(self, data):
        if not isinstance(data, dict) or set(data) != {"parent", "clue_code"}:
            raise ValueError("Select a case and one structured follow-up observation.")
        parent = data["parent"]
        if not isinstance(parent, dict):
            raise ValueError("The parent case must be an object.")
        verification = verify_document(parent)
        if not verification["readable"] or not verification["case_seal_ok"]:
            raise ValueError("The parent case is not readable or its seal is invalid.")
        payload = apply_followup(parent, data["clue_code"])
        case_file = build_case_file(payload)
        result = json.dumps(case_file, ensure_ascii=True, sort_keys=True, indent=2).encode("utf-8")
        if len(result) > MAX_CASE_FILE_BYTES:
            self.json(413, {"error": "The updated case would exceed the 1 MiB case limit."})
            return
        self.respond(200, result, "application/json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--bench", type=Path, help="Generate the simulated host demos at startup.")
    parser.add_argument("--openai-intake", action="store_true",
                        help="Enable opted-in OpenAI synthesis of mechanic answers.")
    parser.add_argument("--intake-model", default=DEFAULT_MODEL)
    parser.add_argument("--budget-state-file", type=Path, default=ROOT / ".state" / "server-budget.json",
                        help="Where the OpenAI-draft/host-evaluation call counts persist across restarts.")
    parser.add_argument("--reset-budget", action="store_true",
                        help="Zero the persisted call budgets before starting.")
    args = parser.parse_args()
    cases = {}
    case_studies = load_case_studies(ROOT)
    if args.bench is not None:
        try:
            cases = demo_cases(args.bench.resolve())
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Host demos unavailable. Case import is available. {error}", file=sys.stderr)
    budget_state_path = args.budget_state_file
    budget_state = ({name: 0 for name in ("openai_draft_count", "evaluation_count")}
                     if args.reset_budget else load_budget_state(budget_state_path))
    with BoundedThreadingHTTPServer(("127.0.0.1", args.port), Workspace) as server:
        server.cases = cases
        server.case_studies = case_studies
        server.bench = args.bench.resolve() if cases else None
        server.intake_model = args.intake_model if args.openai_intake else None
        server.intake_receipts = {}
        server.budget_state_path = budget_state_path
        server.openai_call_lock = Lock()
        server.openai_draft_lock = Lock()
        server.openai_draft_count = budget_state["openai_draft_count"]
        server.openai_draft_limit = MAX_OPENAI_DRAFTS
        server.evaluation_slots = BoundedSemaphore(MAX_CONCURRENT_HOST_EVALUATIONS)
        server.evaluation_budget_lock = Lock()
        server.evaluation_count = budget_state["evaluation_count"]
        server.evaluation_limit = MAX_HOST_EVALUATIONS
        if args.reset_budget:
            save_budget_state(budget_state_path, budget_state)
        print(f"Recovery Witness at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
