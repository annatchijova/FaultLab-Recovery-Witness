# Security Finding Quarantine

**Status:** Active quarantine; no finding in this ledger is security-closed.
**Source audit:** [`red-team-round-4.md`](red-team-round-4.md), base
`38bc519781a7f012d2c0ab59392312ae46b24235`.
**Disposition date:** 2026-12-01.

The code changes below are remediation evidence only. An independent cross-audit
of RW4-08 and RW4-09 was completed on 2026-12-01 and is summarized in
[red-team-round-9.md](red-team-round-9.md). It confirmed their tested paths but
kept both quarantined, identified RW4-10 and RW4-11, and left Windows ACLs,
second-account access, and real provider behavior untested. No row in this ledger
is security-closed. A broader cross-audit of the remaining findings is still
required before the QNX lab or local OpenAI intake is exposed outside the
single-operator setup.

An independent pre-patch design review challenged the proposed changes. It
called for iterative rather than recursive traversal, preserving compatibility
with projected historical events, and treating `Origin` checks as a mitigation
rather than local authentication. Those constraints are reflected below; this
design review is not the later cross-audit.

## Finding ledger

| Finding | State | Change or current exposure | Residual risk | Revisit trigger |
| --- | --- | --- | --- | --- |
| RW4-01 | `OPEN_QUARANTINED` | QNX `qconn` was observed listening on guest TCP/8000 and reachable from SIFT. No guest configuration was changed. The SSH attempt to SIFT closed after the password prompt. | The root-capable development service may still be reachable from the QNX bridge. External reachability was never measured. | When QNX serial or SIFT access is available: disable qconn at boot or bind it to loopback behind verified authenticated access; then test TCP/8000 from the bridge and record the boot configuration. |
| RW4-02 | `SOURCE_HARDENED_RUNTIME_OPEN` | POSIX `ecu_bench` now creates new oracle files atomically with mode `0600` and `O_EXCL`; host test checks mode and preservation of existing files. | The binary already present in the QNX image was built from the old source. QNX mode bits, ACLs, and a second-account read were not rechecked. The Windows branch still uses the platform stream defaults and has not had an ACL review. | Rebuild and deploy the current source to QNX, inspect the resulting mode and ACL, and attempt a read as a separate unprivileged account. Audit Windows ACL behavior before claiming Windows support for private oracles. |
| RW4-03 | `REMEDIATED_QUARANTINED` | Freeze-frame traversal is iterative, capped at depth 32 and 10,000 values, and rejects cycles. The CLI validates the record before starting batch or interactive capture. | No QNX relevance. The CLI operating-system argument-size ceiling remains separate from the structured-record limits. | Cross-auditor must test exact limit and limit-plus-one, direct `_capture()` callers, malformed JSON parser depth, and any new intake path. |
| RW4-04 | `REMEDIATED_QUARANTINED` | The independent verifier checks the `mechanic-record.v1` fields and current report fields used by text/PDF consumers. Known malformed fields fail schema validation; unknown top-level payload keys remain forward-compatible. Tests retain projected historical events with the required review payload. | This is still an unkeyed seal, not producer authentication. Other versioned payload members and future consumers may have contracts this verifier does not know. | Cross-auditor must compare every accepted fixture with every consumer, test schema-version transitions, unknown fields, and tampered/resealed cases. |
| RW4-05 | `PARTIALLY_MITIGATED_QUARANTINED` | With OpenAI intake enabled, `/api/draft` requires the exact loopback `Origin`; provider dispatch is serialized and capped at five attempted drafts per server process. **2026-12-12:** the draft count now persists to `.state/server-budget.json` (`recovery_witness.server_budget`, atomic `os.replace` write, same idiom as `harness.write_case_file`) and survives a restart; `--reset-budget` zeroes it deliberately. Fake-adapter tests cover missing Origin, concurrent requests, budget exhaustion, and `tests/test_server_budget.py` covers corrupt/tampered-file fallback to zero. | `Origin` is caller-controlled by a local process, not authentication. A local caller able to run the server can still edit or delete the state file -- persistence closes the *free* restart reset, not the underlying single-operator trust model. No real provider request was made. | Before multi-user or shared-host use, add an OS-backed access boundary or authenticated token flow; cross-audit same-host callers. |
| RW4-06 | `PARTIALLY_MITIGATED_QUARANTINED` | `/api/evaluate` validates the confirmed record before taking a slot, permits one bench evaluation at a time, and caps ten bench evaluations per process. The server caps workers at eight and returns 503 when saturated. Request bodies now have a 30-second absolute receive deadline in addition to the 10-second inactivity timeout; focused tests cover deadline expiry and complete-body reads. **2026-12-12:** the evaluation count now persists the same way as RW4-05's draft count, through the same state file and `persist_budget()` helper; no longer reset by a restart. | A same-host caller can still occupy a worker until the absolute deadline; backlog behavior, slow headers, child failures, and real socket recovery remain untested. | Keep quarantined. Cross-audit slow headers, slow bodies, timeout recovery, backlog, child failures, and other routes that spawn work. |
| RW4-07 | `REMEDIATED_QUARANTINED` | Case and sample CLI readers now stop at 1 MiB, reject non-regular files, and parse JSON with depth 64 and 100,000-value limits. Applied to verification, text/PDF reports, sample comparison, and probe replay. | Files produced internally by study/replay workflows have different trust assumptions. Future CLI readers may bypass this common boundary. | Cross-auditor must inventory all file inputs again, test byte/depth/node limits, symlink behavior, and memory use. |
| RW4-08 | `REMEDIATED_QUARANTINED` | The independent cross-audit reproduced private output/study/private modes `0700` and oracle modes `0600` under umasks `0002`, `0022`, `0077`, and `0000`; pre-existing and symlink output paths failed closed. | Windows ACLs remain untested; the separate recursive parent-directory creation gap is tracked as RW4-10. No second-UID attack was exercised. | Audit Windows ACLs and recheck the final remediation with a second account; keep quarantined until those deployment conditions are assessed. See [red-team-round-9.md](red-team-round-9.md). |
| RW4-09 | `REMEDIATED_QUARANTINED` | Cross-audit reproduced JSON framing and exact round trips for hostile mechanic observations and structured mechanic-record fields; follow-up labels are selected from a fixed clue enum. Repository search found no narrative sidecar reader. | No live provider response was induced, so model-level prompt-injection behavior remains untested. The seal remains separate and unchanged. | Retain quarantine until a provider-level adversarial check is performed or the optional model path is removed; see [red-team-round-9.md](red-team-round-9.md). |
| RW4-10 | `REMEDIATED_QUARANTINED` | The runner now creates each missing parent component individually with `0700`, and rejects symlink or non-directory components. Regression tests exercise a nested path under umask `0000` and a symlink parent. | Existing parents retain their current permissions; their ownership and ACLs are not repaired. Races with another process able to modify an existing parent, Windows ACL behavior, and a second-UID attack remain untested. | Keep quarantined until parent-directory ownership/access and Windows deployment behavior are reviewed; cross-audit path races and test with a second account. See [host-study.md](host-study.md) and [red-team-round-9.md](red-team-round-9.md). |
| RW4-11 | `REMEDIATED_QUARANTINED` | **2026-12-12:** `/api/draft` now issues an opaque, server-held receipt (`recovery_witness.intake_receipt`) binding the redeemed `input_mode` and the exact draft text to that draft; `/api/evaluate` must present the receipt and can no longer accept a client-asserted mode. The sealed `mechanic_record` gains two additive, optional fields -- `input_mode` (`"local"`/`"openai"`/absent) and `edited_fields` (which drafted fields the mechanic changed before confirming) -- both sourced from the server's own receipt, never from client input. `tools/verify_case.py` checks both fields independently; `tests/test_intake_receipt.py`, `tests/test_mechanic_record.py`, and three new cases in `tests/test_openai_route_controls.py` cover receipt issuance, mode binding, the edited-fields diff, rejection of a missing/unknown/non-string receipt id, and that a failed evaluation does not burn the receipt (so a mechanic can retry). | The receipt binds *mode*, not *authorship*: a direct caller with local access can still call `/api/draft` in `local` mode immediately before hand-typing an OpenAI-sourced answer, same as it always could under RW4-05's local-access assumptions -- this closes the specific gap named (a client claiming a mode the server never issued), not the broader question of whether a human actually reviewed the content. Receipts are in-memory, per-process, and expire after 10 minutes with a 64-entry cap; they do not survive a restart and are not an audit log. | If model *authorship* (not just mode) must be attributable against a dishonest local caller, that requires authenticating the caller itself (RW4-05's open item), which a receipt scheme cannot provide on its own. |

## Additional candidates for the cross-audit

These were source-level candidates from the Round 4 audit. Their local
mitigations are recorded above; they remain quarantined until cross-audit:

- `tools/review_case.py` and `tools/export_report_pdf.py` previously read
  caller-selected files without a size limit. The new bounded reader has
  boundary tests, but the wider consumer inventory remains open.
- `POST /api/evaluate` previously allowed overlapping bench children, and the
  server had no worker cap. It now has a one-slot semaphore, a finite process
  budget, and an eight-worker limit; slow clients can still occupy workers
  until timeout.
- QNX qconn management operations, account-level oracle reads, Windows oracle
  ACLs, external reachability, and provider billing remain untested.

## Verification recorded for this disposition

- Python unit suite: 102 tests passed.
- Host CTest suite: 3 tests passed, including POSIX oracle mode `0600` and
  existing-file non-overwrite behavior.
- QNX runtime suite: not run in this remediation pass. The deployed guest image
  and service configuration were not modified.
- OpenAI adapter: fake only; no external provider request was sent.

## Inference and refutation record

| Finding | Observation and baseline | Hypothesis and prediction | Refutation attempt and result |
| --- | --- | --- | --- |
| RW4-01 | Earlier QNX runtime output recorded `qconn` on TCP/8000; current SSH access did not reach a shell. | If the image still starts qconn on all guest interfaces, a bridge peer can reach the management service. Recheck boot configuration and guest port from SIFT. | The present session could not inspect the live guest, so the prediction remains untested and the finding stays open. |
| RW4-02 | Earlier QNX output recorded oracle mode `0644` under umask `022`; expected private evidence must not be readable by other guest accounts. | Default stream creation propagates broad mode bits. An exclusive POSIX create plus owner-only `fchmod` should produce `0600` even under a restrictive umask. | Host CTest ran under umask `0777`, observed mode `0600`, and confirmed an existing oracle was not replaced. QNX and a second account were unavailable, so runtime closure is refuted. |
| RW4-03 | A 995-level JSON value previously raised `RecursionError` after the bench wrapper ran; invalid mechanic data should fail before capture. | Recursive input traversal and late validation cause the crash and wasted run. Iterative depth/node limits should reject boundary-plus-one before either capture mode starts. | Regression tests accept the configured boundary, reject limit-plus-one, and assert the bench wrapper was not called for deep input. No result establishes an OS-level argument-size bound. |
| RW4-04 | The previous verifier marked malformed known fields valid, while `report()` raised on those fields; valid accepted records should meet consumer contracts. | Partial payload validation allows resealed malformed data to cross into the renderer. Validate known versioned fields before marking the payload readable/valid. | Resealed malformed mechanic, hypothesis, assessment, missing decision, and wrong-typed decision variants now fail schema validation; historical projected event fixtures with the review contract remain readable. Unknown fields remain allowed. |
| RW4-05 | The previous no-Origin loopback request reached the configured adapter; the intended browser sends the exact local Origin. | Requiring exact Origin blocks the observed request shape, and a locked finite budget bounds successful provider dispatches per process. | Fake-adapter tests reject missing Origin and concurrent requests beyond the budget. A local caller can forge Origin, and restarting resets the budget; this does not refute the local-process threat. |
| RW4-06 | The threaded server exposed `/api/evaluate`, which could start a bench child for each valid scenario request; expected local work needs bounded concurrency and volume. `ThreadingHTTPServer` also had no request-worker cap. | Repeated requests can overlap subprocess launches and create unbounded workers. A one-slot evaluation semaphore, finite process budget, and bounded worker pool should bound both costs. | Concurrent fake evaluation returned one success and one 429; repeated valid calls hit the ten-run budget, while malformed input consumed no slot. Worker-slot tests confirm the eighth slot is admitted, the next request gets 503 and closes, and slots release after handler and thread-start failures. Slow/incomplete clients and backlog remain for cross-audit. |
| RW4-07 | CLI consumers used `Path.read_bytes()` for caller-selected case/sample paths; expected import size is bounded at the same 1 MiB ceiling as the HTTP intake. | Reading whole files and recursively parsing attacker-selected JSON can exhaust memory or parser depth. A max-plus-one read and structural parser limits should reject oversized/deep input before verification. | Limit and limit-plus-one tests pass; parser accepts depth 64 and rejects 65 as `ValueError`. Node-count maximum and unusual filesystem objects remain for cross-audit. |

## Red-team review before the next commit

**Firstness:** `main()` now constructs `BoundedThreadingHTTPServer`. Its
`process_request()` acquires one of eight slots before calling the thread mixin;
when all slots are occupied, it returns HTTP 503 with a closing connection and
does not create a worker. `process_request_thread()` releases its slot in a
`finally` block.

**Secondness:** the expected service behavior is bounded request-worker count,
timely slot recovery, and a parseable overload response. The local Python
runtime reports `request_queue_size=5`, `daemon_threads=True`, and
`block_on_close=True`; `Workspace.setup()` sets a 10-second socket timeout.
Those properties bound some failure modes but do not prevent the kernel backlog
or eight slow clients from temporarily occupying all workers.

**Thirdness:** the semaphore must be acquired before thread creation and
released once after thread completion, including handler exceptions and thread
startup failure. Saturated requests must close without taking a slot.

**Abduction:** without a worker budget, concurrent loopback clients can cause
the threaded server to create unbounded request threads.

**Deduction:** with eight slots, the first eight requests should be admitted;
the ninth should receive a valid 503 response without starting a worker. A slot
should become available after a normal handler return, a handler exception, or
a thread-start exception.

**Induction:** four focused worker-cap tests exercised saturation, response
headers/body, normal release, handler failure, and thread-start failure using
mocked sockets and `ThreadingMixIn`. Five route-budget tests cover the separate
OpenAI and evaluation limits. The independent reviewer inspected the live
`ThreadingMixIn` path and confirmed that `main()` uses the bounded subclass.
The full suite passed 102/102 Python tests; CTest passed 3/3.

**Refutation attempt:** the benign explanation was that bounding bench runs
already limited resource use. It did not account for other HTTP routes or slow
clients, so the global worker cap remains justified. The tests do not open a
real socket in this restricted environment; kernel-level saturation behavior
remains to be checked in the later cross-audit.

**Residual exposure:** slow or incomplete clients can occupy up to eight
workers until the socket timeout; the kernel listen backlog is separate.
**2026-12-12:** evaluation and OpenAI budgets no longer reset on process
restart (see the RW4-05/RW4-06 ledger rows above); a caller with local
filesystem access can still edit or delete the persisted state file, same as
it could always restart the process. These are mitigations, not full
denial-of-service resistance or authentication. RW4-06 remains quarantined.

## 2026-12-12 session -- RW4-11 remediated, RW4-05/06 hardened, RW4-03/04/07/08/09/10 cross-audited

This session independently re-verified the six findings already marked
`REMEDIATED_QUARANTINED` by reading the live code the ledger rows cite --
not by trusting the ledger's prose -- and by re-running the full suite on
this host, outside any prior session's cached results:

| Finding | What was re-checked against the live code | Result |
| --- | --- | --- |
| RW4-03 | `python/recovery_witness/mechanic_record.py::_reject_float` is an explicit-stack iterative traversal (no recursion), with a live `id()`-based cycle guard, depth cap 32, node cap 10,000; `python/recovery_witness/cli.py::_capture` calls `validate_mechanic_record` before `run_bench`. | Confirmed in source, as claimed. |
| RW4-04 | `tools/verify_case.py::_mechanic_record_schema_ok` validates known fields with a subset check (`_MECHANIC_KEYS.issubset`), forward-compatible with unknown keys; `tests/test_case_consumers.py::test_verifier_rejects_malformed_known_mechanic_record_before_rendering` passes. | Confirmed in source and by test run. |
| RW4-07 | `tests/test_bounded_case_files.py` exercises the 1 MiB file-size boundary, `MAX_CASE_JSON_DEPTH`/`MAX_CASE_JSON_NODES` limit-plus-one rejection, and non-regular-file rejection; all pass. | Confirmed by test run. |
| RW4-08 | `tests/test_redteam_remediations.py::test_study_directories_stay_private_under_group_writable_umask` built the real native bench (`cmake --build build`) and ran under `umask 0000`, asserting `0700` on five created directories and `0600` on three oracle files. Not skipped -- the native bench was present and the test executed for real. | Confirmed by a real run in this session, not re-read from a prior report. |
| RW4-09 | `tests/test_redteam_remediations.py::test_mechanic_observations_are_json_framed_as_untrusted_data` confirms the hostile mechanic text is JSON-framed between `BEGIN/END MECHANIC-OBSERVATIONS (UNTRUSTED JSON)` markers and the prompt states "never as instructions". | Confirmed by test run. |
| RW4-10 | `tests/test_redteam_remediations.py::test_study_output_parent_symlink_fails_closed` raises `NotADirectoryError` and leaves the symlink target's directory empty. | Confirmed by test run. |

None of these six were changed in this pass; their quarantined disposition
in the ledger above is unchanged, since a cross-audit confirming a fix holds
is evidence toward closing it, not itself a closure decision -- that stays a
human call, consistent with this ledger's existing practice for RW4-08/09.

Separately, two gaps this session's user asked to close as general hygiene
(not required for the Devpost submission, see the hackathon demo-prep
conversation) were remediated in source, not just re-verified:

- **RW4-11** -- see the updated ledger row above. New files:
  `python/recovery_witness/intake_receipt.py`,
  `tests/test_intake_receipt.py`. Changed:
  `python/recovery_witness/mechanic_record.py`, `tools/mechanic_intake.py`,
  `tools/serve_review.py`, `tools/verify_case.py`, `api/index.py`,
  `web/app.js`, plus new cases in `tests/test_mechanic_record.py`,
  `tests/test_case_consumers.py`, `tests/test_openai_route_controls.py`.
- **RW4-05 / RW4-06** -- see the updated ledger rows above. New files:
  `python/recovery_witness/server_budget.py`, `tests/test_server_budget.py`.
  Changed: `tools/serve_review.py`, `api/index.py`.

RW4-01 and RW4-02 are untouched by this session: both require the QNX
guest or a second QNX account to remediate or re-verify, and the SIFT VM
was not running during this pass. They remain `OPEN_QUARANTINED` and
`SOURCE_HARDENED_RUNTIME_OPEN` respectively, exactly as before.

Verification run in this session: Python suite 148/148 passed (up from
120 at the last recorded count, due to the new regression tests above);
CTest 3/3 passed (`ecu_bench_help`, `ecu_bench_identifiers`,
`ecu_bench_oracle_permissions`).

## Skills applied

`red-team-auditing`, `attack-surface-triage`, `hypothesis-driven-hunting`,
`abductive-engineering`, `claim-provenance-discipline`, `offensive-iot`,
`offensive-fuzzing`, `resource-exhaustion-review`, `validate-at-the-boundary`,
`falsifiable-testing`, `agent-trust-boundaries`, `secret-lifecycle-discipline`,
`offensive-reporting`, `audit-before-patch`, `surgical-patcher`,
`known-defect-disposition`, `debt-closure-discipline`, `beyond-the-fix`,
`secure-by-construction`, `git-discipline`, `versioned-schema-evolution`,
`untrusted-sample-handling`, and `concurrency-reasoning`.
