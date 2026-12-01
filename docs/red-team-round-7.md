# Red-Team Review — Recomputed Bench Plan Presentation

**Date:** 2026-11-30
**Target:** Uncommitted workspace and report presentation of the next simulated bench observation
**Baseline:** `main` at `cf28c5a` (`feat: add bounded mechanic follow-up rounds`)
**Disposition:** One integrity weakness was reproduced and corrected in the current worktree. This review does not authenticate case producers.

## Executive summary

The new presentation reads a next bench probe from a case file. The case seal
is an unkeyed SHA-256 digest, and the schema validator checks the shape of a
stored probe but does not prove that it follows from the public event
sequence. A correctly re-sealed case with a valid event chain could therefore
present a fabricated next event as the investigator's recommendation.

The workspace and text/PDF report now recompute the assessment from the
recorded public event sequence. The workspace receives that recomputed value
from the review route and flags a mismatch with the stored assessment. The
report uses the recomputed result and does not print the fabricated probe.
Both consumers also compare case hypothesis descriptions with the fixed
catalogue and warn when the IDs may have caller-supplied meanings.
Cases using historical event projections that cannot be replayed do not get a
recomputed probe displayed. The UI, README, and text/PDF report state that the
self-contained SHA-256 seal does not authenticate the case producer.

## Scope and threat model

### In scope

- Rendering of the next bench probe and per-hypothesis predictions in the web
  workspace.
- Rendering the same information in the text report used by PDF export.
- Recomputing the plan from public event records and identifying stored
  assessment mismatches.
- Empty, warning, and unavailable states for missing or non-replayable event
  data.
- Safe rendering of event and prediction strings as text.

### Threat model

- **Caller can:** modify a case payload and recompute its unkeyed SHA-256 seal.
  A caller can also recompute an event chain over modified event records.
- **Caller cannot, for this review:** modify the running application code,
  host, or kernel.
- **Trust boundary:** imported case content enters the review API and report
  renderer. A valid seal establishes consistency with the supplied digest; it
  does not establish who created or recorded the case.

## Method and evidence

### Firstness — observations

- The schema validator checks the structure of `next_bench_probe`, including
  its sequence type and prediction map, but does not bind it to the events.
- The case envelope uses an unkeyed digest.
- General case verification checks hypothesis field shape but does not require
  the fixed catalogue for every historical `case-file.v1` payload.
- The workspace previously rendered stored hypothesis descriptions beside
  predictions keyed by H0–H3.
- A payload with two valid chained public events was changed to contain a
  next-probe sequence of 99 and the prediction `forged_event`; the payload
  was re-sealed.
- The independent case verifier returned `case_seal_ok=true`,
  `case_schema_ok=true`, `event_integrity_ok=true`, and `valid=true` for that
  artifact.
- The review and report paths now derive the probe with
  `experiment.assess()` over validated public events. The report labels a
  mismatch and prints the derived result.
- Focused Python suites reported 8/8 consumer tests and 8/8 route tests
  passing. `node --check web/app.js`, Python byte-compilation of the changed
  server/report modules, and `git diff --check` passed.

### Secondness — expected behavior

The plan displayed as a result of the public event sequence must be
reproducible from that sequence. Stored assessment fields are claims inside
the case payload, not independent evidence that the assessment was derived
correctly. If stored and recomputed assessments differ, the consumer should
show the recomputed result and identify the inconsistency.

### Thirdness — inferred rule

Consumers must recompute consequential derived values from their validated
inputs instead of trusting aggregate assertions stored beside those inputs.
An unkeyed seal cannot establish producer authenticity or derivation
correctness.

### Abduction

The strongest candidate explanation was that a caller could change only the
stored assessment, recompute the outer digest, and retain an otherwise valid
case and event chain. The review UI would then show the forged recommendation
as if it followed from the trace.

### Deduction

If that explanation is correct, a correctly re-sealed artifact with a valid
event chain and an altered `next_bench_probe` should pass schema and envelope
checks. Recomputing from the events should return the real deterministic
probe, expose the mismatch, and omit the fabricated event from the report.

### Induction

The in-memory adversarial case produced the predicted verifier result:
`case_seal_ok=true`, `case_schema_ok=true`, `event_integrity_ok=true`, and
`valid=true`, while containing sequence 99 and `forged_event`. After the
consumer change, `test_report_recomputes_probe_instead_of_trusting_resealed_assessment`
asserted that the report displayed the derived sequence 3 and predictions,
reported the stored mismatch, and omitted `forged_event`.
`test_review_returns_recomputed_assessment_and_flags_stored_mismatch`
asserted the same derivation boundary in the review response. Both focused
Python test groups passed.

## Refutation attempt

The strongest benign explanation was that case files are produced by the
local application, so their stored assessment can be trusted after checking
the seal. That does not cover imported JSON: its caller can edit the payload
and recompute an unkeyed digest. The observed valid verifier result refuted
the claim that schema and seal checks bind the assessment to its events.
Recomputation corrects this internal consistency gap; it does not prove that
the recorded events came from a particular vehicle, bench, or producer.

## Findings

| ID | Severity | Status | Result |
|---|---|---|---|
| RT7-01 | Moderate integrity weakness | Corrected in the current worktree | A re-sealed case with a valid event chain could carry an unrelated stored bench probe or relabel H0–H3 descriptions. Review and report paths now recompute the plan and flag assessment or catalogue mismatches. |

The impact is a false laboratory recommendation inside a submitted case
artifact. The correction establishes consistency between the displayed plan
and the submitted public event sequence in the supported current event
format. It does not authenticate the origin of either the artifact or its
events.

## Discarded or unverified vectors

| Vector | Result | Evidence / limit |
|---|---|---|
| Change only the stored probe and recompute the case seal | Confirmed before correction; corrected in report and review response | Adversarial input passed the verifier. Focused regression tests assert recomputed sequence 3 and absence of `forged_event`. |
| Change hypothesis text while retaining IDs | Corrected in the current worktree | The review API reports catalogue mismatch; report and workspace warn instead of treating case-supplied descriptions as fixed meanings. Regression tests include a caller-supplied mechanism label. |
| Change public event records and recompute both event and case digests | Not preventable by an unkeyed self-contained artifact | Recomputed assessment will match the supplied events; source authenticity requires a signature or trusted custody channel. |
| Historical projected events without current event metadata | Not replayable by the current host-event validator | The consumer returns no derived assessment and does not render a stored probe as recomputed output. |
| Browser interaction with a real browser and assistive technology | Not exercised | Semantic HTML and text-node rendering were inspected; keyboard and screen-reader behavior were not manually tested. |

## Residual risks and cross-audit items

- The seal and event chain establish internal consistency, not producer or
  source authenticity. Signing/custody design remains a separate requirement.
- A caller able to replace the public event records and recompute their chain
  can produce a self-consistent alternate artifact. The UI exposes this
  boundary and does not make a vehicle claim.
- Historical projected events may not support a current deterministic replay;
  those cases need an explicit unavailable state.
- Manual browser, keyboard, screen-reader, and PDF visual checks remain open.
- The integrated Python and CTest suites were not rerun for this change; only
  the two focused Python groups plus syntax/compile/diff checks were run.

## Claim audit

| Claim | Layer | Evidence pointer | Epistemic level |
|---|---|---|---|
| A re-sealed altered assessment passed the verifier | Observation | Recorded in-memory adversarial check with valid chained events | Confirmed in the reviewed worktree |
| Current report output uses a recomputed assessment | Observation | `tools/review_case.py`; `test_report_recomputes_probe_instead_of_trusting_resealed_assessment` | Confirmed by focused test |
| Review API exposes a recomputed assessment and mismatch flag | Observation | `tools/serve_review.py`; `test_review_returns_recomputed_assessment_and_flags_stored_mismatch` | Confirmed by focused test |
| A self-contained digest does not authenticate a producer | Design inference | SHA-256 envelope has no signing key or authenticated identity | Bounded design fact |
| Full producer authenticity is not provided | Scope limitation | No signature or authenticated custody path in this change | Explicit limitation |

## Skills applied

- `red-team-auditing` — threat model, falsifiable attack, and bounded finding.
- `attack-surface-triage` — imported case and consumer trust boundary.
- `hypothesis-driven-hunting` — predicted verification result for re-sealed data.
- `client-side-trust-boundary` — stored case fields treated as untrusted in the browser.
- `frontend-accessibility-by-construction` — semantic section and list output using native HTML.
- `resilient-ui-states` — explicit no-trace, warning, and unavailable states.
- `deterministic-core` — recomputes displayed plan from validated public events.
- `daubert-defensible-writing` — separates observed verifier behavior from source-authenticity limits.
- `destination-driven-construction` — carries the evidence boundary into the Level 1 review output.
- `falsifiable-testing` — regression checks exercise the forged stored assessment.

---

This review is scoped to bench-plan presentation and recomputation. It does
not close earlier quarantined findings or constitute a full application
audit.
