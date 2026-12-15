"""Vercel entrypoint for the public, read-only demo deployment.

This is the *real* Case Workspace frontend (web/index.html, app.js,
style.css, served byte-for-byte) backed by the same tools/serve_review.py
code used locally -- imported, not reimplemented. The only two things
deliberately different from the local workspace:

1. The six fixed scenarios are preloaded from api/_fixtures/*.json (real
   output of serve_review.demo_cases() against the native bench, generated
   once at build time) instead of generated per-request, so this function
   never needs to invoke the C++ bench or carry its process-lifetime
   resource budgets into a stateless serverless environment.
2. /api/evaluate (fresh mechanic observations evaluated against a live
   bench run) is disabled with an honest 503: that path needs the native
   bench binary and is exactly the feature meant to run locally, per the
   project's own real-mechanic-trial-protocol.

Everything else -- viewing a case, the intake form and local draft,
structured follow-up rounds, PDF export -- runs the same pure-Python code
the local tool runs, because it is the same imported module.
"""

import sys
from pathlib import Path
from threading import BoundedSemaphore, Lock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "python"))

import serve_review  # noqa: E402  (path must be set up first)
from case_studies import load_case_studies  # noqa: E402

FIXTURES_DIR = Path(__file__).resolve().parent / "_fixtures"
PRELOADED_CASES = {p.stem: p.read_bytes() for p in sorted(FIXTURES_DIR.glob("*.json"))}
CASE_STUDIES = load_case_studies(ROOT)

EVALUATE_DISABLED_MESSAGE = (
    "Live evaluation against the simulated bench needs the local workspace "
    "-- it runs the native C++ bench as a subprocess, which this public "
    "demo deliberately does not do. This page serves the six precomputed "
    "scenarios instead. See \"Run the host vertical slice\" in the "
    "repository README to run a live evaluation yourself."
)


class handler(serve_review.Workspace):
    """Reuses serve_review.Workspace unmodified; only configures it for a
    public, stateless deployment and disables the one route that needs a
    live native-bench subprocess."""

    def do_GET(self):
        # The only pixel difference from the local tool: a marker telling
        # app.js to show the "public read-only demo" badge instead of
        # "local workspace" (STRINGS.badge_public in app.js). Set as a plain
        # HTML attribute (not an inline <script>, which the parser executes
        # at a timing this handler should not need to reason about) at serve
        # time, not in web/index.html, so the local workspace's own copy
        # never drifts.
        if self.path == "/":
            if not self.allowed_host():
                return
            content = (serve_review.ROOT / "web" / "index.html").read_bytes()
            content = content.replace(
                b'<html lang="en">',
                b'<html lang="en" data-public-demo="true">',
            )
            self.respond(200, content, "text/html; charset=utf-8")
            return
        super().do_GET()

    def __init__(self, request, client_address, server):
        server.cases = PRELOADED_CASES
        server.case_studies = CASE_STUDIES
        server.bench = None
        server.intake_model = None
        server.intake_receipts = {}
        # Stateless serverless invocation: nothing survives between requests
        # here anyway, so there is nothing to persist. See server_budget.py.
        server.budget_state_path = None
        server.openai_call_lock = Lock()
        server.openai_draft_lock = Lock()
        server.openai_draft_count = 0
        server.openai_draft_limit = 0
        server.evaluation_slots = BoundedSemaphore(1)
        server.evaluation_budget_lock = Lock()
        server.evaluation_count = 0
        server.evaluation_limit = 0
        # Opt-in overrides read by the parameterized checks in
        # serve_review.Workspace.allowed_host / do_POST: None means "accept
        # any", appropriate for a deliberately public page. The local CLI
        # tool never sets these, so its 127.0.0.1-only behavior is unchanged.
        server.expected_host = None
        server.expected_origin = None
        super().__init__(request, client_address, server)

    def do_POST(self):
        if self.path == "/api/evaluate":
            self.json(503, {"error": EVALUATE_DISABLED_MESSAGE})
            return
        super().do_POST()
