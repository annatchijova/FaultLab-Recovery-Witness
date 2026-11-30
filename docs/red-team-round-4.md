# Recovery Witness — Red Team Round 4

**Date:** 2026-11-30

**Base:** `main` @ `38bc519781a7f012d2c0ab59392312ae46b24235`

**Method:** source review, bounded host fuzzing, QNX 8 x86-64 runtime checks, and explicit A–D–I hypotheses.

**Status:** Remediations are recorded in quarantine pending a later independent
cross-audit. RW4-01 remains open pending access to the QNX runtime; RW4-02 is
source-hardened but the QNX image has not been rebuilt or retested.

## Scope and authorization

The tested assets were this repository, its host `ecu_bench`, and the maintainer's
SIFT/QNX QEMU lab documented in `docs/qnx-environment.md`. Active checks were
limited to that lab and ephemeral loopback tests with the OpenAI adapter replaced
by a fake. No external provider request, public network scan, vehicle interface,
or production device was used.

The SIFT VM was reached through its documented VirtualBox loopback forward on
`127.0.0.1:2222`. QNX was booted with QEMU `-snapshot`; its temporary disk changes
were discarded when QEMU was stopped. The SIFT `br0` had only `tap0` attached.
The QNX guest was reachable from SIFT at `172.31.1.136`; reachability from other
machines was not tested and is not claimed.

### Threat model

- An attacker may supply mechanic JSON to the local CLI, submit HTTP requests
  from a process on the same host, or have network access to the isolated QNX
  bridge.
- The attacker does not control repository code or the host kernel.
- The OpenAI intake route is present only when the operator explicitly starts
  the server with `--openai-intake` and provides `OPENAI_API_KEY`.
- The case digest and event chain are unkeyed hashes. This round makes no claim
  that they authenticate an author or recorder.
- External reachability, a production QNX image, and a real vehicle were not in
  scope.

### Epistemic labels

`CODE FACT` is directly visible in source. `CONFIRMED BY INDUCTION` means the
stated prediction was executed. `PLAUSIBLE HYPOTHESIS` means the mechanism is
supported but the predicted effect was not executed. `FALSIFIED` records a
prediction that did not hold.

## Executive summary

| ID | Classification | Epistemic level | Result |
|---|---|---|---|
| RW4-01 | QNX configuration / threat-model risk | Confirmed reachability; impact documented by QNX, direct command execution not attempted | `qconn` listens on all guest interfaces at TCP/8000 and accepts a connection from SIFT. QNX documents that it permits any caller to run applications as superuser and must not ship in deployed systems. The current bridge is isolated to SIFT's `tap0`; external reachability is unknown. **Disposition:** open, quarantined; runtime remediation could not be verified because the SIFT SSH session closed after authentication was attempted. |
| RW4-02 | Evidence confidentiality defect | CODE FACT, runtime permissions confirmed | QNX oracle files were mode `0644` in a `0755` directory. The POSIX source now creates new oracle files with mode `0600` and refuses to overwrite an existing path. **Disposition:** source-hardened, quarantined; the QNX binary and second-account read check remain unverified. |
| RW4-03 | Local input exhaustion / validation-order defect | CONFIRMED BY INDUCTION | A roughly 2 KiB, deeply nested freeze-frame reached `RecursionError`; the CLI invoked the bench first. The CLI now bounds depth and node count and validates before launching the bench. **Disposition:** remediated in source, quarantined pending cross-audit. |
| RW4-04 | Case-consumer contract gap | CONFIRMED BY INDUCTION | The independent verifier reported malformed payload members as `valid: true`; the text renderer then failed. The verifier now checks known mechanic and review fields before accepting the schema while retaining projected historical event support. **Disposition:** remediated in source, quarantined pending cross-audit. |
| RW4-05 | Local confused-deputy candidate | Route dispatch confirmed; provider cost not exercised | With OpenAI intake enabled, a local HTTP request with no `Origin` or authorization header reached the configured model adapter. The route now requires the exact local `Origin` and has a thread-safe five-request server-lifetime budget. **Disposition:** partially mitigated, quarantined; local processes can forge headers and the per-process budget resets on restart. |

No public-network exploitability claim is made. RW4-01 is the highest-priority
configuration risk if this QNX image or its bridge is ever shared beyond the
current lab.

## Attack-surface triage

Ranking rule: order first by the least privileged access needed within this
scope (`bridge peer` before `local CLI caller` before `local process`); break
ties by higher impact to execution authority or evidence confidentiality; then
by the most concrete mechanism observed. All network reachability below is
`INTERNAL-ONLY` as observed from the SIFT/QNX lab; broader reachability is
`UNKNOWN`.

| Rank | Candidate / entry point | Reachability | Asset | Plausibility basis | Falsifier | Level |
|---:|---|---|---|---|---|---|
| 1 | QNX `qconn`, `172.31.1.136:8000` | `INTERNAL-ONLY`; SIFT peer confirmed | Guest execution authority | Listener reachable; QNX documents superuser app execution | A QNX client request is authenticated or cannot launch a benign application under the current image | CANDIDATE for remote execution; reachability confirmed |
| 2 | QNX oracle files under `/data` | `INTERNAL-ONLY` guest process | Hidden injected fault and outcome | Directory `0755`, oracle `0644`, guest has several named accounts | ACL/security policy denies reads to non-owner accounts | CANDIDATE for cross-account read |
| 3 | CLI `--freeze-frame` | Local caller | Availability and wasted bench execution | Recursive validator without a depth ceiling; input reaches it after bench start | A boundary rejects nesting before the bench is invoked | CONFIRMED finding RW4-03 |
| 4 | `POST /api/draft` with `mode=openai` | Local process, opt-in feature | Operator's API credential and usage budget | No application auth; fake-adapter test reached configured model route | Local OS isolation blocks peers, or route gains access control and a request budget | CANDIDATE for provider cost; route dispatch confirmed |

### Below the line

- `tools/review_case.py` and `tools/export_report_pdf.py` read a caller-selected
  file into memory without a visible file-size limit. This is a local artifact
  availability candidate; it was not load-tested. A bound enforced before
  `read_bytes()` would falsify it.
- Browser cross-origin invocation of the review API was not promoted: source
  checks reject a foreign `Origin`, require JSON, and require the exact loopback
  `Host`. A browser-origin test was not run.
- Repeated local `POST /api/evaluate` requests can start multiple host bench
  children through the threaded server. This is a source-level resource
  exhaustion candidate; concurrency impact was not exercised in this round.

### Refuted or not promoted

- C++ identifier acceptance diverged from the Python ASCII contract —
  **FALSIFIED** for 287 deterministic host cases and the QNX 128/129 boundary
  checks.
- Incomplete or malformed interactive requests publishing a private oracle —
  **FALSIFIED** for the tested empty, unknown, and incomplete sessions; each
  exited nonzero and left no oracle.
- Trailing bytes after the interactive `END` response — not a finding. The
  process exits when `END` is emitted, so buffered bytes after termination are
  outside the completed protocol session.

### Not enumerated

Production QNX hardware, real vehicle interfaces, non-lab QNX bridges, external
network exposure of the SIFT VM, QNX kernel attack surface, qconn protocol
command execution, dependency/build supply chain, and third-party provider
behavior were not tested. Silence about these areas is not a clean result.

## Findings

### RW4-01 — QNX development agent exposes a root-capable service on the guest bridge

**Severity:** High if reachable by an untrusted bridge peer; current lab exposure
is bounded to the SIFT VM's isolated `br0`/`tap0`. No CVSS score assigned.

**Bucket:** threat-model/configuration risk, not a defect in the bench source.

**Epistemic level:** listener reachability **CONFIRMED BY INDUCTION**; root command
capability documented by QNX; direct remote command execution not attempted.

- **Observation:** QNX `netstat -an` showed `*.8000` listening on TCP4 and TCP6.
  From SIFT, `nc -vz -w 2 172.31.1.136 8000` succeeded. Port 22 refused the
  connection. Serial boot output showed `sshd` terminating with `Memory fault`
  before `Startup complete`.
- **Expected context:** The QNX image is a development image. The project must
  keep development control services inside the trusted lab boundary.
- **Abduction:** QNX's development `qconn` service is bound to all guest
  interfaces. A peer on the guest network may use its management operations
  without authenticating.
- **Deduction:** The service should be reachable from SIFT on port 8000; if the
  QNX documentation applies to this image, a caller can run an application as
  superuser.
- **Induction:** The TCP connection succeeded from SIFT. QNX's official
  [qconn reference](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/q/qconn.html)
  states that qconn lets anyone run an application as superuser and warns not
  to include it on deployed systems. I did not issue a remote run request.
- **Causal chain:** untrusted peer on the guest bridge → unauthenticated
  development service → documented superuser application execution → full
  guest compromise, including access to oracle artifacts.
- **Scope bound:** QNX QEMU guest `172.31.1.136`, QNX 8.0.0 x86-64, SIFT bridge
  `172.31.1.0/24`. The SIFT bridge had only `tap0`; no physical bridge member
  was observed. External reachability remains unknown.
- **Mitigation:** Do not use this image on a shared or untrusted network. Disable
  qconn or bind it to loopback and tunnel it only through authenticated SSH.
  QNX's [secure qconn guide](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.ide.userguide/topic/host_target_secure_qconn.html)
  documents `qconn bind=127.0.0.1` and SSH tunneling. Since this image's sshd
  currently faults, disabling qconn is the safe interim configuration until
  sshd is repaired and authenticated access is verified.
- **Falsifier:** a QNX image with qconn removed or bound only to loopback, plus
  a connection attempt from the lab bridge that cannot reach TCP/8000.

### RW4-02 — QNX oracle artifacts have world-readable mode bits

**Severity:** Medium for a multi-user guest; lower in the current single-operator
snapshot.

**Bucket:** software/evidence confidentiality defect.

**Epistemic level:** CODE FACT and runtime mode confirmed; read by a second account
was not attempted.

- **Observation:** `write_oracle()` uses a default `std::ofstream` creation mode
  ([`ecu_bench.cpp`](../src/ecu_bench.cpp), line 87). On the QNX
  guest, `umask` was `022`, `/data` was `0755`, and generated oracle files were
  `0644`. The guest's `/etc/passwd` lists `qnxuser` and `user1` through `user6`.
- **Expected context:** The backend contract says the private oracle remains
  unavailable to the investigator. Host orchestration stages its oracle inside
  a private temporary directory; the direct QNX invocation writes the file into
  the caller-selected directory without restricting its mode.
- **Abduction:** Any unprivileged guest process that can traverse `/data` can
  read an oracle artifact created there.
- **Deduction:** A non-root process should pass a read-permission check for the
  observed oracle file unless an additional ACL denies access.
- **Induction:** POSIX mode bits and parent-directory permissions were observed.
  I did not switch to a second guest account to read the oracle, so the account
  access consequence remains a source/runtime-supported prediction.
- **Causal chain:** world-traversable `/data` + world-readable mode bits →
  guest-local reader, absent a restrictive ACL or mandatory policy → injected
  `fault` and `outcome` become visible outside the intended bench/oracle
  boundary.
- **Falsifier:** a restrictive ACL or mandatory policy denying other guest
  accounts despite the displayed mode bits, or a test showing read denied.
- **Mitigation:** Create oracle files with owner-only permissions and keep them
  in a directory inaccessible to the investigator and other guest accounts.
  Verify the mode on QNX, not just on the host.

### RW4-03 — Deep mechanic JSON crashes the CLI after launching the bench

**Severity:** Low; local one-request availability failure.

**Bucket:** software vulnerability under a local CLI-input threat model.

**Epistemic level:** CONFIRMED BY INDUCTION.

- **Observation:** `_reject_float()` recursively descends mappings and lists
  without a depth budget
  ([`mechanic_record.py`](../python/recovery_witness/mechanic_record.py), lines 63–81).
  `_capture()` starts the bench before it calls `_build_mechanic_record()`
  ([`cli.py`](../python/recovery_witness/cli.py), lines 103–118).
- **Expected context:** Mechanic data is untrusted input. Invalid or excessive
  input should be rejected at the boundary before running the experiment, with
  a controlled error.
- **Abduction:** A deeply nested but small JSON value exhausts Python's
  recursion limit in `_reject_float()`.
- **Deduction:** At depth 995, the CLI should exit with `RecursionError`; a bench
  wrapper should show it was invoked first, while no final case or oracle is
  published.
- **Induction:** On Python 3.12.3, a JSON value of about 2 KiB with 995 nested
  arrays produced exactly that result: exit 1, wrapper marker present,
  `RecursionError` in stderr, no case file, and no oracle file. Temporary
  staging directories were cleaned.
- **Reproducer:**

  ```python
  nested = "0"
  for _ in range(995):
      nested = "[" + nested + "]"
  freeze_frame = '{"nested":' + nested + '}'
  # Pass freeze_frame as --freeze-frame to recovery_witness.cli.
  ```

- **Scope bound:** Direct CLI `--freeze-frame` input. The current browser intake
  accepts bounded text fields and wraps the freeze-frame as a string; this exact
  nested-object route was not reachable through `/api/evaluate`.
- **Mitigation:** Parse and validate all mechanic fields before launching the
  bench; impose a maximum nesting depth and return a boundary `ValueError`.
- **Falsifier:** Validation-before-launch plus a depth cap that rejects
  limit-plus-one while accepting the maximum supported depth.

### RW4-04 — Independent verifier accepts payloads that its report consumer cannot render

**Severity:** Low; schema and consumer consistency.

**Bucket:** software contract defect.

**Epistemic level:** CONFIRMED BY INDUCTION.

- **Observation:** `verify_document()` checks the envelope, `case_id`,
  observations, and event chain, but does not validate all payload fields used
  by `review_case.report()` ([`verify_case.py`](../tools/verify_case.py), lines 115–155;
  [`review_case.py`](../tools/review_case.py), lines 28–40).
- **Expected context:** A result with `valid: true` should satisfy the supported
  case schema required by consumers. The unkeyed seal checks consistency of
  supplied bytes; it does not authenticate who produced them.
- **Abduction:** Missing or wrong-typed fields can receive a newly computed
  seal, pass the current partial schema checks, and then fail in the renderer.
- **Deduction:** Replacing `mechanic_record` with
  `{"schema_version":"mechanic-record.v1"}` and resealing should return
  `valid: true`, while `report()` should fail on the missing `dtcs` field.
- **Induction:** Reproduced with a valid chained event and recomputed seal:
  verifier returned `case_schema_ok: true` and `valid: true`; renderer raised
  `KeyError: 'dtcs'`. A mutation sweep tested missing, null, and wrong-typed
  members across seven payload fields: 21 mutated envelopes were reported
  valid; 16 of those then raised in the report renderer. Some tested fields are
  optional and are not themselves invalid when absent; the failures were the
  required or explicitly present malformed values consumed by the renderer.
- **Mitigation:** Validate the full supported payload schema, including the
  shape of a present `mechanic_record`, before reporting `valid: true`. Keep
  forward-compatible unknown keys distinct from known versioned fields.
- **Falsifier:** The verifier rejects malformed known fields and the text/PDF
  consumers handle every accepted case without structural exceptions.

### RW4-05 — Opt-in OpenAI intake is callable by any local process

**Severity:** Low/hardening; conditional on local multi-user access and explicit
OpenAI enablement.

**Bucket:** threat-model assumption / confused-deputy candidate.

**Epistemic level:** local route dispatch **CONFIRMED BY INDUCTION**; external
provider cost **PLAUSIBLE HYPOTHESIS**, not exercised.

- **Observation:** The server binds to `127.0.0.1` and enables the model adapter
  when `--openai-intake` is supplied. `/api/draft` accepts mode `openai` and
  calls `openai_draft()` without application authentication
  ([`serve_review.py`](../tools/serve_review.py), lines 164–175 and 201–205).
- **Expected context:** Loopback limits remote network reachability, but does
  not distinguish local operating-system users or local processes.
- **Abduction:** A local process can invoke the server's configured model
  credential repeatedly, causing provider requests billed to the operator.
- **Deduction:** A valid JSON POST with no `Origin` or authorization header
  should reach the configured model adapter when the feature is enabled.
- **Induction:** An ephemeral loopback server with a fake adapter returned 200
  and dispatched to the configured model without `Origin` or authorization.
  No OpenAI request was made. The adapter code reads `OPENAI_API_KEY` and sends
  a real request when configured
  ([`mechanic_intake.py`](../tools/mechanic_intake.py), lines 34–56).
- **Scope bound:** Local process access only. Requests with a foreign `Origin`
  are rejected by the current source check; cross-site browser exploitation was
  not demonstrated. The API call requires explicit `--openai-intake` and a key.
- **Mitigation:** For multi-user hosts, add a per-instance unpredictable token
  or OS-level access control and a request budget. Keep the offline mode as the
  default.
- **Falsifier:** OS isolation that prevents other users/processes from reaching
  this listener, or an authenticated/rate-limited model route.

## QNX runtime and protocol checks

The QNX guest booted to `Startup complete`, with QNX 8.0.0 x86-64. The QNX
`ecu_bench` binary was present at `/data/ecu_bench`; its help command exited 0.
The guest's `sshd` faulted at startup, while `qconn` remained available.

The six fixed scenarios completed with exit 0 on QNX. Their event output
`cksum` values matched byte-for-byte with the host executable for the same IDs:

| Scenario | cksum | Bytes |
|---|---:|---:|
| `power_drop` | `8388409` | 710 |
| `message_loss` | `773307781` | 542 |
| `recovery_incomplete` | `2364157584` | 753 |
| `nominal_exchange` | `4098153307` | 550 |
| `partial_capture` | `2818324657` | 366 |
| `divergent_trace` | `160033246` | 544 |

Additional observations:

- A 128-character ASCII identifier succeeded; 129 characters and an embedded
  space failed with exit 1, empty stdout, and no oracle file.
- A complete interactive `message_loss` session exited 0, emitted three events
  plus `END`, and created its oracle.
- An incomplete interactive session exited 1 after three events, reported
  `incomplete observation request`, and created no oracle.
- An unknown interactive command exited 1, emitted no event, and created no
  oracle.
- `CHECK_RESTART` for the pending `module_restart` returned `YES`; the session
  completed successfully.
- On the host binary, 287 identifier cases matched the Python ASCII contract.
  Complete interactive sessions succeeded; malformed and incomplete sessions
  failed and did not publish oracles.
- One exploratory assertion expected commands buffered after `END` to force a
  failure. It did not: the process returns after emitting `END`, so remaining
  input is outside the completed session. This vector was discarded.

The QNX runtime tests exercised fixed fixtures and this protocol. They do not
establish QNX IPC, persistence interruption, timing fidelity, kernel tracing,
power-loss behavior, or automotive safety.

## Reassessment and coverage gaps

- Round 1–3 findings and their stated limitations were reviewed against the
  current tree. The present round did not re-prove every historical finding.
- Before remediation, the existing Python suite passed **85/85** on this base.
  After the source changes, the Python suite passed **98/98**, and host CTest
  passed **3/3**, including POSIX oracle mode and no-overwrite checks. These
  checks do not establish QNX runtime behavior.
- The host and QNX fixture event outputs matched for all six scenarios, but the
  fixture oracle and public events are still produced by the same program.
- No qconn command was executed remotely. The vendor-documented capability and
  live port reachability establish a serious configuration risk, but this
  round does not include a remote command-execution PoC.
- No QNX unprivileged account was used to read the oracle; observed POSIX mode
  bits permit the read, but ACLs and mandatory security policy were not
  inspected, and an account-level read test remains open.
- No fuzzing was run against the QNX kernel, qconn protocol, real recorder, or
  external network interfaces.
- SIFT access was attempted through `127.0.0.1:2222`; the interactive SSH
  connection closed after the password prompt. No QNX file or service was
  changed in this remediation pass.
- The OpenAI route tests use a fake adapter and do not exercise a provider
  request, billing, process restart, or another local user's ability to reach
  the loopback listener.
- This report and [`security-quarantine.md`](security-quarantine.md) keep every
  finding open for a later independent cross-audit. Passing regression tests
  are implementation evidence, not security closure.

## Skills applied

`red-team-auditing`, `attack-surface-triage`, `hypothesis-driven-hunting`,
`abductive-engineering`, `claim-provenance-discipline`, `offensive-iot`,
`offensive-fuzzing`, `resource-exhaustion-review`, `validate-at-the-boundary`,
`falsifiable-testing`, `agent-trust-boundaries`, `secret-lifecycle-discipline`,
`offensive-reporting`, `audit-before-patch`, `surgical-patcher`,
`known-defect-disposition`, `debt-closure-discipline`, `beyond-the-fix`,
`secure-by-construction`, `git-discipline`, and `versioned-schema-evolution`.

## Remediation follow-up

See [`security-quarantine.md`](security-quarantine.md) for the current finding
states, residual risks, and observable triggers for the later cross-audit.

The follow-up also addressed two source-level candidates recorded below the
line: caller-selected case/sample files now have a 1 MiB read bound and parsed
JSON has depth/node limits; `/api/evaluate` now permits one active bench run
and ten runs per server process. The HTTP server also caps workers at eight and
returns 503 when saturated. These controls remain quarantined because
process-local budgets reset on restart and slow clients can occupy workers
until the socket timeout.
