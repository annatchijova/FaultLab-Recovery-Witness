# Red-Team Review — Mechanic Follow-Up Round

**Date:** 2026-11-30
**Target:** Uncommitted Level 1 mechanic follow-up flow (`case-file.v2`)
**Baseline:** `main` at `785c872` (`security: cap review server workers and document red-team`)
**Disposition:** One trust-boundary weakness was identified and corrected before commit. No claim of producer authentication is made.

## Executive summary

The review tested whether a submitted parent case could alter the meaning of
the fixed hypothesis IDs and then use a mechanic-reported clue to produce a
misleading compatibility set. The initial follow-up implementation checked
the parent seal and candidate IDs, but the seal is an unkeyed digest. A caller
can change a case and recompute that digest. Because the verifier allowed a
case to carry changed hypothesis text, the follow-up route could have applied
the fixed H0–H3 clue mapping to IDs with different meanings.

The service and independent verifier now require the exact fixed hypothesis
catalogue before accepting a v2 follow-up. A negative-control test was run
with that guard disabled; the attack was accepted as predicted. With the guard
restored, the route rejects the altered catalogue. The change leaves the
decision at `ABSTAIN` and labels the result as compatibility with the fixed
reference catalogue.

## Scope and threat model

### In scope

- Parent envelope and payload checks at `/api/followup`.
- Exact meaning of H0–H3 where structured clues filter compatibility.
- Follow-up history, candidate transitions, round bound, and resealing.
- Independent `case-file.v2` verification and mechanic-facing UI labels.
- Preservation of ABSTAIN and the boundary between deterministic assessment
  and narrative output.

### Threat model

- **Caller can:** submit arbitrary JSON and recompute the unkeyed SHA-256 seal
  for a modified case. A digest demonstrates content integrity relative to
  that digest; it does not authenticate the producer.
- **Caller cannot, in this review:** modify the running server code, host, or
  kernel. The application is intended to bind to loopback; this pass did not
  verify real-socket exposure or same-host account isolation.
- **Trust boundary:** the submitted parent case enters the deterministic
  compatibility update. Follow-up reports remain mechanic-reported and are
  not treated as verified vehicle facts.

## Method and evidence

### Firstness — observations

- The parent case uses an unkeyed SHA-256 envelope.
- `verify_document` validated the parent seal and general hypothesis shape;
  before the correction, that did not require the exact fixed hypothesis
  wording.
- `apply_followup` mapped clues to H0–H3 by ID.
- The follow-up route validates the parent, applies one fixed clue, and seals
  the resulting v2 payload.
- The UI separately labels simulated-trace match and fixed-catalogue
  compatibility.
- The full Python suite reported 115 passing tests; CTest reported 3/3 passed.
- JavaScript syntax, Python byte compilation, and `git diff --check` passed.
- A direct deterministic check confirmed that the same parent and clue
  produce identical sealed envelopes and leave the parent unchanged.

### Secondness — expected behavior

A compatibility update can use hypothesis IDs only when their meanings match
the fixed catalogue used by the clue map. A valid unkeyed digest alone cannot
establish that condition. The independent verifier must enforce the same
catalogue contract so that downstream consumers do not accept a re-sealed
case with altered semantics.

### Thirdness — inferred rule

Whenever deterministic logic interprets stable identifiers using a built-in
mapping, validate the exact identifier-to-meaning contract at the trust
boundary. Content integrity is not semantic authenticity.

### Abduction

The most plausible failure was that an attacker or accidental editor could
change a hypothesis prediction, recompute the unkeyed digest, and retain the
same ID. The follow-up operation would then report compatibility against a
meaning that differed from the fixed clue map.

### Deduction

If this explanation is correct, a parent with modified hypothesis text and a
correctly recomputed seal would pass the original seal check and could be
accepted for follow-up. Requiring exact catalogue equality should make the
same parent fail both route admission and independent schema verification.

### Induction

The negative control disabled the exact-catalogue guard locally. The
`test_route_rejects_resealed_parent_with_changed_catalogue_meaning` test then
failed because the route returned HTTP 200 instead of 422, confirming the
prediction. The guard was restored. The focused route suite then passed,
including the altered-catalogue rejection. The complete suite passed 115/115
Python tests and 3/3 CTest tests.

## Refutation attempt

The strongest benign explanation was that the follow-up route could trust the
seal because all valid cases are produced by the local application. That is
insufficient: the envelope uses no signing key, and the route accepts a case
supplied in the request. A caller able to edit that JSON can recompute its
digest. The claim that the seal authenticates the catalogue is therefore
refuted. Exact catalogue validation addresses this specific semantic
substitution path; it does not authenticate who created a case.

## Findings

| ID | Severity | Status | Result |
|---|---|---|---|
| RT6-01 | Moderate integrity weakness | Corrected before commit | Re-sealed parent cases could change hypothesis semantics while retaining H0–H3 IDs. Follow-up now requires exact catalogue equality; verifier independently enforces it. |

The severity describes the ability to misstate catalogue compatibility in a
submitted case. No vehicle diagnosis is produced, and the decision remains
ABSTAIN. No cryptographic producer authentication was added.

## Discarded or unverified vectors

| Vector | Result | Evidence / limit |
|---|---|---|
| Modify a hypothesis meaning and recompute the parent digest | Confirmed before correction; blocked after correction | Negative-control test demonstrated HTTP 200 with the guard disabled; regression test requires HTTP 422 with the guard present. |
| Submit a forged digest without changing the payload consistently | Blocked | Route test rejects the invalid parent seal. |
| Submit unknown free-text clue | Blocked | Route test rejects values outside the fixed clue enum. |
| Change hypothesis ID to a non-string value | Blocked | Route test rejects a correctly resealed malformed parent. |
| Add hidden oracle data to a parent | Blocked | Route rejects the parent and response does not disclose the canary. |
| Repeat identical clue from identical parent | Deterministic | Direct check yielded byte-equivalent envelope objects and unchanged parent. |
| Use conflicting structured clues | Bounded behavior | Candidate set can become empty; output remains ABSTAIN and says the fixed catalogue does not fit. |
| Reach the round limit | Bounded behavior | Tests confirm eight reports are accepted and the next is rejected. |
| Real-browser workflow, real HTTP socket saturation, and multi-user local access | Not exercised | Current route tests invoke the handler with mocked request streams; no browser automation or real-socket test was run. |

## Residual risks and cross-audit items

- SHA-256 seals do not authenticate the producer. A future custody requirement
  needs a signing key or another authenticated transport/storage boundary.
- A parent digest records a lineage reference, but verifying that lineage
  requires retaining the preceding envelope.
- The fixed clue-to-hypothesis mapping assumes mutually exclusive reference
  fixtures. It does not model combined faults, unmodeled faults, incomplete
  capture, or vehicle-to-fixture equivalence.
- Follow-up reports are mechanic-reported, not independently verified.
- Browser interaction and actual loopback socket behavior remain untested in
  this review.
- The QNX/SIFT parity check is deferred because the VM is not running; it does
  not block this host-side Level 1 flow.

## Claim audit

| Claim | Layer | Evidence pointer | Epistemic level |
|---|---|---|---|
| A valid digest does not authenticate the producer | Inference from envelope design | `python/recovery_witness/sealing.py`; envelope has no keyed signature | Code/design fact |
| Altered catalogue semantics were accepted before the guard | Induction | Negative-control run of `test_route_rejects_resealed_parent_with_changed_catalogue_meaning` | Confirmed in the in-progress code during review |
| Altered catalogue semantics are now rejected | Induction | `python/recovery_witness/followup.py`, `tools/verify_case.py`, route test | Confirmed by test suite |
| Vehicle decision remains ABSTAIN | Contract and test | Follow-up tests and v2 verifier | Confirmed for tested paths |
| No real-browser or real-socket end-to-end check was performed | Scope record | Verification commands above | Explicit limitation |

## Skills applied

- `red-team-auditing` — threat model, evidence limits, and findings disposition.
- `attack-surface-triage` — request boundary and caller-controlled parent case.
- `hypothesis-driven-hunting` — adversarial hypothesis and concrete prediction.
- `invariant-hunting` — stable hypothesis-ID semantics and ABSTAIN invariant.
- `abductive-engineering` — observation, expected behavior, inference, and refutation.
- `secure-by-construction` — explicit semantic trust boundary.
- `validate-at-the-boundary` — exact catalogue enforcement at route and verifier.
- `deterministic-core` — fixed clue mapping and repeatability check.
- `versioned-schema-evolution` — v2 verification while retaining v1 support.
- `client-side-trust-boundary` — UI labels distinguish simulated match from catalogue compatibility.
- `falsifiable-testing` — negative control and regression test for RT6-01.
- `daubert-defensible-writing` — separates code facts, inference, and untested scope.
- `offensive-reporting` — records impact, evidence, residual risk, and retest items.

---

This review records a corrected in-progress weakness. It does not claim that
the entire application has been audited or that quarantined findings from
earlier rounds are closed.
