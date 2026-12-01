# Red-Team Review — Local Workspace HTTP and Case Flow

**Date:** 2026-12-01
**Target:** Host-side local review service and case workflow
**Base:** `main` at `3d9738c` (`docs: record host workspace manual review`)
**Method:** Abductive Engineering (A–D–I), Red-Team Auditing, bounded live HTTP probes, source review, and host test results.

## Executive summary

No new software vulnerability was confirmed in this round. Live loopback
requests confirmed that foreign `Host` and `Origin` values are rejected,
form-encoded requests do not reach the JSON handlers, and the eight-worker
limit rejects a ninth concurrent incomplete request with `503`. The eight
held requests timed out with `408`; a later request received `200`.

The live check also confirmed the existing local trust assumption: a request
without an `Origin` can review a submitted case. The server binds to loopback
and has no OS-user authentication. This is already tracked as
`RW4-05`/`RW4-06` in [`security-quarantine.md`](security-quarantine.md); it
remains a quarantined boundary for single-operator use, not a new finding.
OpenAI-backed intake was not enabled or called.

This is a bounded host-side review. It does not close quarantined findings,
verify external network reachability, or establish QNX behavior.

## Scope and threat model

### In scope

- HTTP route inventory and request admission in `tools/serve_review.py`.
- `Host`, `Origin`, content type, transfer encoding, content length, and
  request-body boundaries.
- Worker-slot acquisition, overload response, request timeout, and slot
  recovery using real loopback sockets.
- Case review, PDF rendering, host evaluation, mechanic follow-up, and
  optional OpenAI draft routes as source-level trust boundaries.
- Rechecking prior controls from red-team rounds 4–7 where they intersect
  these routes.

### Threat model

- **Caller can:** connect to the loopback service, submit caller-controlled
  headers and JSON, and recompute an unkeyed case digest. A same-host process
  can set an `Origin` header itself.
- **Caller cannot, for this round:** modify application code or the host
  kernel, access the QNX guest, or provide evidence from a real vehicle.
- **Trust boundaries:** HTTP request bytes enter route handlers; imported case
  JSON enters parsing and deterministic review; selected host scenarios can
  start a local bench process; opted-in OpenAI drafts can send bounded input to
  a provider.
- **Deployment assumption:** the intended service is a single-operator local
  workspace bound to `127.0.0.1`. The review did not establish isolation
  between separate OS users on the same host.

## Attack-surface inventory

Reachability labels describe the checked startup path, not a firewall test.

| Rank | Entry point | Reachability | Asset or operation | Plausibility basis | Falsifier / disposition |
|---:|---|---|---|---|---|
| 1 | `POST /api/followup` | Loopback; no OS-user authentication | Re-sealed case history and compatibility set | Caller supplies a parent envelope interpreted by a fixed clue mapping | Altered semantics, forged seal, unknown clue, and history limits are covered by verifier/route checks; no new bypass observed in the host suite |
| 2 | `POST /api/evaluate` | Loopback; no OS-user authentication | Local bench subprocess and per-process evaluation budget | Route can start host execution based on caller-supplied scenario | Source checks the scenario and mechanic record, then takes a concurrency slot and finite budget; real route-budget tests passed in the 117-test suite |
| 3 | `POST /api/draft` | Loopback; OpenAI path opt-in | Provider request and server-held API credential | Caller can request synthesis; `Origin` is not an identity credential | Not activated or called in this round; same-host access remains quarantined under RW4-05 |
| 4 | `POST /api/review`, `POST /api/pdf` | Loopback; case content caller-controlled | Case parser, recomputation, report/PDF renderer | Imported case reaches multiple consumers | 1 MiB cap, schema checks, recomputation, and PDF constraints are covered by source and existing tests; no new issue identified |
| 5 | `GET /api/demo/{scenario}` and static assets | Loopback; read-only | Public training fixtures and frontend code | Demo response is generated from case bytes while oracle files are separate | Hidden-oracle separation is covered by existing route tests; this round did not independently inspect every runtime artifact |

Ranking rule: prioritize lower caller cost to reach, then consequential
operations, then a mechanism specific to the live handler. All listed routes
are loopback-only in the inspected startup path; no external reachability is
inferred from that code fact.

## Method and evidence

### Firstness — observations

- `main()` constructs `BoundedThreadingHTTPServer` on `127.0.0.1`.
- `allowed_host()` requires `Host` to equal the exact loopback address and
  configured port.
- `do_POST()` rejects a supplied non-matching `Origin`, non-JSON content
  types, transfer encoding, duplicate or malformed content lengths, and
  oversized request bodies before parsing JSON.
- The server admits at most eight request workers. `Workspace.setup()` sets a
  10-second socket timeout.
- A valid demo case submitted to `/api/review` without an `Origin` received
  HTTP `200`.
- The same review request with `Origin: http://attacker.invalid` received
  HTTP `403`.
- An `OPTIONS` preflight from that foreign origin received HTTP `501` with no
  `Access-Control-*` response headers.
- A request with `Host: attacker.invalid` received HTTP `403`.
- A form-encoded request received HTTP `415`.
- Eight loopback requests that declared one body byte but sent no body held
  the eight workers. A ninth request received HTTP `503 Service Unavailable`.
- Each held request then received HTTP `408 Request Timeout`. A subsequent
  request received HTTP `200 OK`.
- Before this audit, the host Python suite reported **117/117** passing and
  CTest reported **3/3** passing. The manual workflow and its separate limits
  are recorded in [`host-workspace-manual-review.md`](host-workspace-manual-review.md).
- The browser console was empty during the keyboard intake and follow-up
  workflow recorded in that manual review.

### Secondness — expected behavior

The local server should not accept cross-origin browser writes, should not
interpret form bodies as case JSON, and should refuse additional workers once
the configured pool is occupied. Timed-out clients should not retain worker
slots permanently. Case-derived plans and reports should be recomputed from
validated inputs, while follow-up compatibility must preserve the fixed
catalogue and `ABSTAIN` boundary.

The no-`Origin` `200` is consistent with a local API designed for a local
workspace client. It does not establish caller identity. That distinction is
material if the service is used on a shared host.

### Thirdness — inferred rules

- Loopback binding and browser-origin checks constrain browser reachability;
  they do not authenticate another process on the same host.
- Resource controls must cover both worker admission and route-specific work.
  Route budgets do not replace worker admission, and worker admission does not
  make process-local budgets durable across restarts.
- Hash-valid case content remains caller-supplied data unless an independent
  authenticated custody mechanism is added.

### Abduction and refutation

**Candidate A — cross-origin write through the browser.** If a foreign page
could invoke JSON POST routes, it could ask the local process to review or
evaluate a case. Prediction: a request carrying a foreign `Origin` would be
accepted, or a browser preflight would receive a permissive CORS response.
The live request returned `403`; preflight returned `501` without CORS
headers. The direct vector is falsified for the checked handler and request
shape. No browser-based exploit page or alternate browser matrix was tested.

**Candidate B — worker leak after incomplete bodies.** If timed-out reads did
not release their slots, eight incomplete requests would continue to block a
subsequent request after the timeout. Prediction: the ninth request would be
rejected while the slots were held, the eight requests would time out, and a
new request would still be rejected afterward. The first two predictions
held; the final prediction did not: the new request returned `200`. The worker
leak hypothesis is falsified for this path.

**Candidate C — local caller authentication.** If loopback and `Origin` were
an identity boundary, a no-`Origin` local request would be denied. The live
review request returned `200`, refuting that interpretation. This confirms
the already documented single-operator assumption; it does not create a new
finding under that declared deployment boundary.

## Findings

| ID | Severity | Epistemic level | Disposition |
|---|---|---|---|
| None new | — | — | No new software vulnerability was confirmed in this round. Earlier quarantined findings remain open. |

### Existing risk carried forward — RW4-05 / RW4-06

**Classification:** Threat-model assumption / known residual risk, not a new
finding in this round.

**Observation:** a valid local case review without an `Origin` returned `200`.
The route handler has no OS-user authentication. A local process can set an
`Origin` header, so the OpenAI route's header check is not authentication.

**Impact boundary:** another local principal could invoke routes available to
the process. Depending on startup flags and budgets, this may include host
bench work or opted-in provider calls. This round did not enable the provider,
call an external API, or test access from another OS account.

**Disposition:** keep RW4-05 and RW4-06 quarantined as recorded in
[`security-quarantine.md`](security-quarantine.md). Do not describe loopback
or `Origin` as a substitute for authenticated multi-user access.

## Discarded or unverified vectors

| Vector | Result | Evidence / limit |
|---|---|---|
| Foreign `Origin` JSON POST | Falsified for the tested local request | HTTP `403` from the live server |
| Foreign-origin browser preflight | Falsified for the tested request | HTTP `501`; no CORS response headers |
| Foreign `Host` / DNS-rebinding-style host value | Falsified at the handler boundary | HTTP `403`; external DNS/network reachability was not tested |
| Form-encoded cross-site submission | Rejected | HTTP `415` before JSON route handling |
| Ninth request creates another worker | Falsified in the real-socket saturation experiment | HTTP `503` while eight workers were occupied |
| Worker slots remain occupied after body timeout | Falsified in the real-socket experiment | Eight `408` responses followed by a new request with `200` |
| Stored assessment or altered catalogue semantics override recomputation | Previously corrected; not re-induced in this round | See red-team rounds 6 and 7 and their regression tests; the full host suite passed before this round |
| Hidden oracle returned by demo routes | Existing test coverage; not independently re-fetched and searched in this round | `tests/test_followup_route.py` and prior case-separation checks |
| OpenAI cost or credential exposure | Not tested | Provider route was not enabled or called; retain RW4-05 |
| Same-host access by a separate OS account | Not tested | The local machine's account boundary was not exercised |
| External interface exposure, kernel backlog, QNX behavior, and vehicle evidence | Not tested | Outside this host-only round |

## Recommendations — not implemented

- Keep the single-operator boundary explicit in startup documentation. Before
  shared-host or multi-user deployment, add a real OS or authenticated API
  boundary; a caller-controlled `Origin` is not sufficient.
- Preserve the distinction between loopback-only code and measured network
  isolation. Verify the host firewall and separate-user reachability before
  claiming either.
- Keep RW4-05/RW4-06 quarantined until an independent cross-audit covers
  same-host callers, restart-reset budgets, slow clients, and provider work.
- When the QNX VM is available, continue the separately scoped QNX runtime
  and parity checks. No finding in this round establishes QNX behavior.

## Claim audit

| Claim | Layer | Evidence pointer | Epistemic level |
|---|---|---|---|
| Server startup binds the reviewed app to `127.0.0.1` | Observation | `tools/serve_review.py`, `main()` | Code fact |
| Foreign `Host` and `Origin` requests were rejected | Observation | Live HTTP probes against `127.0.0.1:18766` | Confirmed by induction for those exact requests |
| Worker cap rejected request nine and workers recovered after timeout | Observation | Live eight-socket experiment | Confirmed by induction for this scenario |
| The service authenticates local users | Claim not made | No authentication check in reviewed route layer; only local review request tested | Not established |
| No other security issue exists | Claim not made | Scope and coverage limits above | Not established |

**Falsifiers:** reopen the origin result if a supported browser can make a
cross-origin state-changing request that reaches a handler; reopen the worker
result if a supported client pattern retains a slot beyond the configured
timeout; reopen the local trust assumption before any multi-user deployment
or evidence of another local principal reaching the service.

## Skills applied

- `red-team-auditing` — explicit threat model, A–D–I hypotheses, induction
  labels, refutation attempts, and discarded vectors.
- `attack-surface-triage` — route inventory with reachability, asset, basis,
  and falsifier.
- `authorization-surface-mapping` — local caller versus authenticated
  principal boundary and untested OS-user cell.
- `resource-exhaustion-review` — real worker saturation and slot recovery.
- `validate-at-the-boundary` — HTTP headers, body shape, and request limits.
- `tamper-evident-audit-chain` — distinction between a valid digest and
  producer/custody authenticity.
- `offensive-api-security` — route and protocol boundary probes.
- `offensive-business-logic` — intake, follow-up, and evaluation state
  transitions.
- `offensive-reporting` — evidence pointers, scope, limitations, and retest
  plan.
- `daubert-defensible-writing` — separates observation, inference, and
  untested claims.
- `claim-provenance-discipline` — carries scope and epistemic level into the
  summary.
- `git-discipline` — restore point, forward-only commit, and repository-state
  verification.

---

This review does not close the security quarantine or replace the planned
independent cross-audit.
