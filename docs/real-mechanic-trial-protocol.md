# Real Mechanic Input Trial Protocol

**Status:** Planned; the trial has not been performed.
**Purpose:** Evaluate intake usability and whether the workspace preserves a mechanic's reported observations in a reviewable case.
**Not a purpose:** Validate diagnostic accuracy, vehicle safety, QNX behavior, or model performance.

## Before the session

- Use a case the mechanic is authorized to discuss. Remove customer names,
  contact details, VINs, license plates, addresses, and unrelated identifiers.
- Build the host bench if it is not already available:

  ```sh
  cmake -S . -B build
  cmake --build build
  ```

- Start the loopback workspace without `--openai-intake`:

  ```sh
  python3 tools/serve_review.py --bench build/ecu_bench --port 8765
  ```

- Open `http://127.0.0.1:8765`. The optional OpenAI draft control should not be
  enabled for this trial. The local draft path keeps the input in the local
  workspace.

## Run one real case

1. Ask the mechanic to enter the observed symptom, conditions, DTCs, scanner
   report, freeze-frame details, measurements, and previous checks that apply.
   Leave unknown fields blank; do not infer missing values.
2. Select **Prepare local draft** and review the displayed record with the
   mechanic. Correct transcription or wording errors before confirmation.
3. Leave **No bench trace** selected. Do not choose a simulated host scenario
   for observations from the real vehicle.
4. Review the resulting case and optional PDF with the mechanic. Save the JSON
   and PDF to a local, access-controlled location outside the repository.
5. Stop after recording usability feedback. Do not treat the fixture catalogue,
   `ABSTAIN`, or a proposed next observation as a vehicle diagnosis or as
   authorization to perform a measurement.

## Record only test feedback

Keep a separate, de-identified note with:

- fields the mechanic found unclear, missing, or unnecessary;
- corrections made between the local draft and the confirmed record;
- whether negation, uncertainty, units, DTCs, and prior checks were preserved;
- any misleading label, evidence warning, or export issue; and
- the application revision and browser used.

Do not add real case files or customer/vehicle identifiers to Git. The case
seal is an unkeyed content-integrity check; it does not authenticate the
producer or make the saved file a secure evidence repository.

## Evidence boundary

The case marks input as `source: mechanic` and
`reported_by_mechanic_not_verified`. With **No bench trace**, the record contains
no real-vehicle capture and no simulated bench events. The rule-based investigator
keeps the vehicle decision at `ABSTAIN`. A completed trial can support usability
observations and input-fidelity claims for the tested case only; it cannot
establish that the case is representative or that the system identifies the
vehicle's actual fault.

OpenAI-assisted draft origin is not currently preserved in the sealed case
(RW4-11). Do not use OpenAI synthesis during this trial until that provenance
requirement is resolved. QNX checks are also separate: the recorded x86-64 QEMU
smoke run used an earlier source snapshot, and current-revision parity remains
unverified. See [`qnx-environment.md`](qnx-environment.md).

## Skills applied

`claim-provenance-discipline`, `daubert-defensible-writing`,
`clear-communication`, and `git-discipline`.
