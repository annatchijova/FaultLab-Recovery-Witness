# Security Finding Quarantine

**Status:** Active quarantine; no finding in this ledger is security-closed.
**Source audit:** [`red-team-round-4.md`](red-team-round-4.md), base
`38bc519781a7f012d2c0ab59392312ae46b24235`.
**Disposition date:** 2026-11-30.

The code changes below are remediation evidence only. A second, independent
cross-audit is required after the next development phase and before the QNX lab
or the local OpenAI intake is exposed outside the single-operator setup. The
cross-auditor must inspect the live tree, challenge each fix, and expand the
scope beyond the five reported findings. Until that review, all rows stay in
quarantine.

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
| RW4-05 | `PARTIALLY_MITIGATED_QUARANTINED` | With OpenAI intake enabled, `/api/draft` requires the exact loopback `Origin`; provider dispatch is serialized and capped at five attempted drafts per server process. Fake-adapter tests cover missing Origin, concurrent requests, and budget exhaustion. | `Origin` is caller-controlled by a local process, not authentication. The in-memory budget resets on restart. No real provider request was made. | Before multi-user or shared-host use, add an OS-backed access boundary or authenticated token flow and a durable/operator-visible spend limit; cross-audit same-host callers and restart behavior. |
| RW4-06 | `PARTIALLY_MITIGATED_QUARANTINED` | `/api/evaluate` now validates the confirmed record before taking a slot, permits one bench evaluation at a time, and caps ten bench evaluations per server process. Tests cover concurrent requests, budget exhaustion, and invalid input not consuming budget. | The threaded HTTP server itself has no global connection/thread cap; the evaluation counter resets on restart. | Cross-auditor must test slow/crashed child processes, restart, and other routes that spawn work. |
| RW4-07 | `REMEDIATED_QUARANTINED` | Case and sample CLI readers now stop at 1 MiB, reject non-regular files, and parse JSON with depth 64 and 100,000-value limits. Applied to verification, text/PDF reports, sample comparison, and probe replay. | Files produced internally by study/replay workflows have different trust assumptions. Future CLI readers may bypass this common boundary. | Cross-auditor must inventory all file inputs again, test byte/depth/node limits, symlink behavior, and memory use. |

## Additional candidates for the cross-audit

These were source-level candidates from the Round 4 audit. Their local
mitigations are recorded above; they remain quarantined until cross-audit:

- `tools/review_case.py` and `tools/export_report_pdf.py` previously read
  caller-selected files without a size limit. The new bounded reader has
  boundary tests, but the wider consumer inventory remains open.
- `POST /api/evaluate` previously allowed overlapping bench children. It now
  has a one-slot semaphore and finite process budget; the HTTP server still has
  no global request-thread cap.
- QNX qconn management operations, account-level oracle reads, Windows oracle
  ACLs, external reachability, and provider billing remain untested.

## Verification recorded for this disposition

- Python unit suite: 98 tests passed.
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
| RW4-06 | The threaded server exposed `/api/evaluate`, which could start a bench child for each valid scenario request; expected local work needs bounded concurrency and volume. | Repeated requests can overlap subprocess launches. A one-slot semaphore and finite process budget should bound bench child count. | Concurrent fake evaluation returned one success and one 429; repeated valid calls hit the ten-run budget, while malformed input consumed no slot. Other HTTP handler threads and restart reset remain outside this control. |
| RW4-07 | CLI consumers used `Path.read_bytes()` for caller-selected case/sample paths; expected import size is bounded at the same 1 MiB ceiling as the HTTP intake. | Reading whole files and recursively parsing attacker-selected JSON can exhaust memory or parser depth. A max-plus-one read and structural parser limits should reject oversized/deep input before verification. | Limit and limit-plus-one tests pass; parser accepts depth 64 and rejects 65 as `ValueError`. Node-count maximum and unusual filesystem objects remain for cross-audit. |

## Skills applied

`red-team-auditing`, `attack-surface-triage`, `hypothesis-driven-hunting`,
`abductive-engineering`, `claim-provenance-discipline`, `offensive-iot`,
`offensive-fuzzing`, `resource-exhaustion-review`, `validate-at-the-boundary`,
`falsifiable-testing`, `agent-trust-boundaries`, `secret-lifecycle-discipline`,
`offensive-reporting`, `audit-before-patch`, `surgical-patcher`,
`known-defect-disposition`, `debt-closure-discipline`, `beyond-the-fix`,
`secure-by-construction`, `git-discipline`, `versioned-schema-evolution`, and
`untrusted-sample-handling`.
