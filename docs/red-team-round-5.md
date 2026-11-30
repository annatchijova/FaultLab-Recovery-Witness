# Red-Team Review — Bounded HTTP Worker Pool

**Date:** 2026-11-30
**Target:** Local review workspace HTTP server and the uncommitted worker-cap change
**Baseline:** `main` at `0b66011` (`security: mitigate quarantined red-team findings`)
**Disposition:** No new findings identified in this review. RW4-06 remains partially mitigated and quarantined.

## Executive summary

This review examined whether the new global HTTP worker limit is acquired and released on the correct paths, whether overload is rejected without starting another worker, and whether the live application starts the bounded server. The reviewer found no additional finding requiring a code change in this pass.

This is a scoped source and test review, not a claim of complete denial-of-service resistance. The focused tests use mocked sockets and thread mixin behavior; they do not exercise kernel backlog or real network saturation. Slow clients can occupy all eight workers until the existing 10-second socket timeout. The listen backlog and process-local route budgets remain separate controls and are retained for the later cross-audit.

## Scope and threat model

### In scope

- `BoundedThreadingHTTPServer` admission and worker-slot lifecycle.
- Saturation response and request-socket shutdown.
- Startup use of the bounded server in `main()`.
- Interaction with the separately bounded `/api/evaluate` and `/api/draft` routes.
- The claims recorded for RW4-06 in `docs/security-quarantine.md` and `docs/red-team-round-4.md`.

### Threat model

- **Attacker can:** send concurrent connections to the local review server and hold connections open or incomplete while permitted by the socket timeout.
- **Attacker cannot, for this review:** modify the source, alter the host kernel, or access a remotely exposed service; the application binds to `127.0.0.1` in the reviewed startup path.
- **Trust boundary:** request admission into the server's thread-per-request execution path and, on applicable routes, into local bench or provider work.

This scope does not assess host-level resource limits, local account isolation, or external network reachability.

## Method and evidence

The review followed an abductive, falsifiable sequence and attempted to refute the worker-cap rationale before accepting it.

### Firstness — observations

- `main()` constructs `BoundedThreadingHTTPServer`.
- The server attempts a non-blocking semaphore acquisition before delegating to `ThreadingHTTPServer.process_request()`.
- A saturated request is sent a JSON `503 Service Unavailable` response with `Connection: close`, then the request is shut down without starting a worker.
- `process_request_thread()` releases its slot in `finally`.
- The thread-start exception path releases the acquired slot and shuts down the request.
- The focused worker-cap tests cover admission and overload, response headers/body, normal release, handler failure, and thread-start failure using mocked sockets and `ThreadingMixIn` behavior.
- The route-budget tests separately cover OpenAI draft and host evaluation limits.
- The local Python runtime reported `request_queue_size=5`, `daemon_threads=True`, and `block_on_close=True`. `Workspace.setup()` sets a 10-second socket timeout.

### Secondness — expected behavior

The request-worker count should be bounded, overload should not create a worker, and every acquired slot should be returned after completion or startup failure. The separate evaluation semaphore and per-process request budgets bound route-specific work; they do not themselves bound all HTTP workers. The listen backlog is a separate queue from the application worker pool.

### Thirdness — inferred rule

The admission token must be acquired before worker creation, and its ownership must be transferred to exactly one worker-release path. Every path that fails before worker completion must either release the token itself or avoid acquiring one. Saturation must reject and close without taking a token.

### Abduction

Without a global worker budget, concurrent loopback clients can cause the thread-per-request server to create an unbounded number of request threads, including on routes that do not start a bench evaluation.

### Deduction

With eight slots, the first eight admitted requests should occupy the pool. A subsequent request should receive a 503 response and a closed connection without a worker being created. A slot should become reusable after a normal handler return, a handler exception, or a thread-start exception.

### Induction

The four focused worker-cap tests exercised those slot and rejection paths. The five route-budget tests exercised the separate OpenAI and evaluation controls. The independent reviewer inspected the live `ThreadingMixIn` path and confirmed that normal startup uses the bounded subclass. The Python suite had passed 102/102 tests, and CTest had passed 3/3 in the preceding verification run. `git diff --check` passed during the review.

The test evidence is limited to mocked sockets and thread creation. No real-socket saturation experiment was run, so kernel-level behavior is not confirmed by this review.

## Refutation attempt

The strongest benign explanation was that the existing one-at-a-time evaluation limit and finite evaluation budget already bounded server resource use. That explanation does not cover unrelated HTTP routes or clients that occupy request threads without entering the evaluation path. The global worker cap is therefore supported as a separate mitigation. This conclusion does not establish protection against every local denial-of-service pattern.

## Findings

| ID | Severity | Epistemic level | Result |
|---|---|---|---|
| RT5-01 | Informational | Code fact + tests in scope | No new finding identified in the worker-cap lifecycle or documented startup path. This is a bounded review result, not a clean bill of health. |

No new vulnerability finding was confirmed in this review. Existing RW4-06 stays `PARTIALLY_MITIGATED_QUARANTINED` pending cross-audit.

## Discarded or unverified vectors

| Vector | Result | Evidence / reason |
|---|---|---|
| A ninth request starts an additional worker after all eight slots are held | Falsified by focused mocked tests | The saturation path returns 503 and closes the request without delegating to thread creation. Real-socket behavior was not exercised. |
| Worker slot leaks after handler completion or exception | Falsified by focused mocked tests | The worker path releases in `finally`; tests cover normal return and handler exception. |
| Worker slot leaks when thread startup fails | Falsified by focused mocked test | The startup exception path releases and shuts down. |
| Slow or incomplete clients can exhaust the eight slots temporarily | Plausible hypothesis; not tested with real sockets | The existing 10-second socket timeout bounds the observed handler socket wait in the reviewed path, but timing and saturation were not measured end to end. Carry forward to cross-audit. |
| Kernel listen backlog saturation behavior | Not tested | Runtime setting is `request_queue_size=5`; kernel-level queue behavior was outside the mock-based tests. |
| Route budget reset after process restart | Known design limitation; not tested in this pass | Budgets are process-local and reset with server restart. |

## Residual risks and cross-audit plan

- Exercise slow and incomplete clients against a real loopback socket and measure worker recovery after timeout.
- Verify overload response and shutdown behavior under actual socket saturation.
- Inspect listen backlog behavior separately from the worker semaphore.
- Test process restart and budget reset for evaluation and provider routes.
- Recheck route inventory for future handlers that create subprocesses or provider work.
- Review behavior after crashed or unusually long-running bench child processes.

## Claim audit

| Claim | Layer | Evidence pointer | Epistemic level |
|---|---|---|---|
| Startup uses the bounded HTTP server | Observation | `tools/serve_review.py`, `main()` | Code fact |
| Saturated requests do not start a worker in the exercised path | Observation | `tests/test_bounded_http_server.py` | Confirmed by mocked test induction; real sockets untested |
| Worker slots release on normal completion, handler exception, and startup failure | Observation | `tests/test_bounded_http_server.py` | Confirmed by mocked test induction |
| The server is not fully protected from denial of service | Bounded assessment | Worker cap, 10-second socket timeout, separate backlog, missing real-socket saturation run | Scope limitation; full resistance not established |
| No new finding was identified | Review disposition | Scope and evidence above | Scoped reviewer conclusion, not a claim that no other defect exists |

## Skills applied

- `red-team-auditing` — threat model, epistemic levels, explicit refutation, and discarded vectors.
- `concurrency-reasoning` — semaphore ownership, admission ordering, completion and failure paths.
- `abductive-engineering` — observation, expected context, inferred rule, and abduction/deduction/induction.
- `daubert-defensible-writing` — separated observations from assessment and recorded bounds and falsifiers.
- `offensive-reporting` — scoped assessment, evidence pointers, residual risks, and retest plan.
- `surgical-patcher` — applied in the preceding review when correcting the live quarantine document; this new report is a new file.
- `git-discipline` — restore-point and final repository-state procedure; the configured `.git` mount rejected tag creation as read-only, so that limitation is recorded for the maintainer.

---

This report records one review pass and its evidence. It does not close the quarantined findings or replace the planned cross-audit.
