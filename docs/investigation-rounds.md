# Mechanic Follow-Up Rounds

**Status:** Implemented as a bounded Level 1 host-workspace flow.
**Case format:** `case-file.v2` for cases with structured follow-up; existing `case-file.v1` remains readable.
**Decision authority:** Deterministic compatibility with the fixed reference catalogue only; the vehicle decision remains `ABSTAIN`.

## Observed gap

The workspace showed `next_observation` but offered no way to record its result
and carry that information into another investigation round. Free-text mechanic
observations were preserved, but the deterministic experiment assessor did not
interpret them. Having a language model infer a compatibility change from that
text would put an unvalidated narrator in the decision path.

## Contract

1. A readable sealed case can receive a structured mechanic-reported clue.
   Before deriving candidates, the service checks that the parent contains the
   exact current hypothesis catalogue; a valid hash alone does not authenticate
   the producer or the meanings attached to hypothesis IDs.
2. The clue must be selected from a fixed, versioned set. Arbitrary text is not
   parsed or interpreted by the compatibility update.
3. Each follow-up records its source, epistemic status, round number, parent
   case digest, clue, and candidate set before and after the update.
4. `model_compatible_hypotheses` is the intersection of the prior catalogue
   candidates and the clue's fixed compatibility set. The
   `no_discriminating_record` clue leaves the set unchanged.
5. The full hypothesis catalogue, original bench assessment, observations,
   and prior follow-ups remain in the case. The update never rewrites bench
   events or hidden oracle data.
6. The vehicle decision remains `ABSTAIN`. Compatibility with a reference
   fixture is not evidence that the same mechanism occurred in the vehicle.
7. At most eight follow-up rounds can be added. Each result is sealed as a new
   case file, and its `parent_case_sha256` points to the preceding envelope.

## Fixed clue catalogue

| Clue code | Mechanic-reported label | Compatible reference hypothesis |
|---|---|---|
| `module_initialization_recorded` | A new module initialization was recorded | H1 — module power drop |
| `communication_recovered_with_continuing_uptime` | Communication recovered while module uptime continued | H2 — transport message loss |
| `recovery_attempt_left_module_unready` | A recovery attempt was recorded and the module remained unready | H3 — incomplete module recovery |
| `nominal_exchange_recorded` | A nominal request, response, and ready-state exchange was recorded | H0 — nominal diagnostic exchange |
| `no_discriminating_record` | No discriminating record was available | No additional restriction |

The mapping is an explicit assumption about the project's four mutually
exclusive reference fixtures. It does not model combined vehicle faults,
unmodeled faults, incomplete records, or differences between a fixture and a
real vehicle. The UI calls the result “compatible with this catalogue,” not
“confirmed,” “diagnosed,” or “ruled out.” An empty set means the reported clues
do not fit the fixed catalogue; it does not mean that no vehicle mechanism
occurred.

## Version and integrity behavior

- Initial investigations continue to use `case-file.v1`.
- Adding a follow-up produces `case-file.v2`; the independent verifier accepts
  both versions and validates the v2 follow-up history separately.
- Each v2 case is sealed with the existing canonical SHA-256 envelope.
- The parent digest provides a lineage reference. A later reviewer needs the
  prior envelope to verify that link; the digest alone does not authenticate a
  producer or establish custody between machines.
- Follow-up input must be a readable parent with a valid seal. The endpoint
  applies the existing bounded JSON parser, caps the request body, and rejects
  an output case larger than 1 MiB.
- The flow does not start a bench subprocess or call a provider.

## Rejected approaches

- **Ask an LLM to read the free-text answer and change candidates:** rejected
  because narrative interpretation would become a decision input. Its best
  argument is that it accepts natural mechanic language; that can be revisited
  only with an independently validated, bounded decision contract.
- **Treat a missing log entry as proof the event did not happen:** rejected
  because absent evidence is not evidence of absence when capture completeness
  is unknown. The `no_discriminating_record` option preserves candidates.
- **Overwrite the previous sealed case:** rejected because it would erase the
  earlier state. A follow-up creates a new sealed envelope with a parent digest.

## Revisit triggers and known limits

Revisit the clue mapping when the reference catalogue changes, when a validated
vehicle-to-model correspondence becomes available, or when mechanics cannot
represent a relevant observation with the fixed choices. Revisit the eight
round cap if the UI needs longer investigations; any increase must retain a
bounded artifact size and an independently verifiable history.

This first implementation supports one structured clue per round and keeps the
complete original hypothesis catalogue visible. It does not infer combined
mechanisms or update probabilities. The parent hash is not a producer signature.

## Skills applied

- `secure-by-construction` — threat model and fixed authority boundary before
  adding an API route.
- `validate-at-the-boundary` — exact request shape, bounded JSON, clue enum,
  parent seal, round count, and output size.
- `deterministic-core` — fixed mapping, no floating-point values, and resealing
  after every update.
- `versioned-schema-evolution` — `case-file.v2` addition while preserving
  `case-file.v1` verification.
- `abductive-engineering` — observed gap, expected behavior, testable contract,
  and a refutation attempt against the existing review flow.
- `destination-driven-construction` — closes one Level 1 interaction while
  preserving provenance and abstention invariants.
- `decision-record-discipline` — rejected alternatives, assumptions, and
  observable revisit triggers.
- `daubert-defensible-writing` — explicit scope and bounded compatibility
  claims.
