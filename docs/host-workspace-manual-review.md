# Host Workspace Manual Review

**Date:** 2026-12-01
**Base revision:** `13a77a9` (`main`)
**Scope:** Local browser workspace, simulated host cases, mechanic follow-up, and PDF presentation.
**Environment:** Host-side `ecu_bench`; no QNX VM or real vehicle was used.

## Purpose

Record the browser and report checks performed before the next QNX-dependent
parity work. These observations describe the checked local build; they are not
a claim of QNX equivalence, vehicle diagnostic validity, or production
readiness.

## Manual observations

### Layout and accessibility checks

- Lighthouse reported Accessibility **100** and Best Practices **100** on the
  initial desktop workspace. SEO was **90**; the failed check was the
  meta-description audit, which is not a functional requirement for this local
  workspace.
- On the opened sample case, Lighthouse again reported Accessibility **100**
  and Best Practices **100**. SEO was **75**, with the same meta-description
  audit as the only reported failure.
- A 390 × 844 mobile viewport was inspected with dark color scheme and reduced
  motion enabled. The content rendered in one column; no horizontal clipping
  was visible in the captured page.
- The accessibility tree exposed native form controls, associated labels,
  headings, status regions, and keyboard-operable buttons and disclosures.

These are tool and visual observations from the inspected states. They do not
replace a complete screen-reader, browser, or assistive-technology matrix.

### Keyboard intake and case review

Using Tab, Shift+Tab, and Enter, the reviewer:

1. traversed the intake controls in document order;
2. loaded the sample mechanic answers;
3. prepared and reviewed the local draft;
4. confirmed the case with **No bench trace** selected; and
5. reached the generated case view, where focus moved to the case heading.

The resulting view displayed an unavailable event chain and no host events,
showed the next simulated discriminating event as a plan, and retained the
vehicle decision `ABSTAIN`. The case seal was reported as verified. This
expected evidence limitation was visible in the interface.

### Mechanic follow-up

The reviewer selected **No discriminating record was available** and submitted
the follow-up. The browser observed HTTP 200 responses from `/api/followup` and
the subsequent `/api/review`; the console contained no messages. The updated
case displayed the recorded follow-up, retained all four catalogue hypotheses
as compatible, and kept `ABSTAIN`. The interface stated that compatibility
with the fixed catalogue does not establish what happened in the vehicle.

The automated browser wait used during this action timed out because its
case-sensitive text did not match the actual status wording. A subsequent
accessibility-tree snapshot showed the completed update and the successful
network responses. This was a mismatch in the review wait condition, not an
observed application failure.

### PDF presentation

A temporary simulated host case was rendered to PDF and visually inspected.
The inspected report was readable and included the case digest, mechanic and
bench evidence, competing hypotheses, a bounded decision, scope limitations,
and a footer identifying the PDF as a view rather than the source of truth.
The inspected sample fit on one page. This is a presentation check for that
sample, not evidence that every possible report length or text encoding renders
correctly.

## Evidence boundary and limitations

- The browser review used local simulated cases and temporary files; it did
  not exercise QNX runtime behavior, QNX trace parsing, cross-platform parity,
  or real-vehicle evidence.
- The PDF check covered one generated sample. Existing automated PDF tests
  were not rerun specifically for this manual review.
- No full keyboard traversal of every control, screen-reader evaluation, or
  browser compatibility matrix was performed.
- Lighthouse results cover the states and browser configuration inspected;
  they are not a complete accessibility conformance claim.
- No repository source files were changed during the browser review. This
  document records those observations.

## Skills applied

- `frontend-accessibility-by-construction` — keyboard flow, semantic controls,
  focus movement, labels, and live status regions.
- `resilient-ui-states` — observed successful response and evidence-limitation
  states without treating the limitation as a failed case review.
- `daubert-defensible-writing` — bounded claims and explicit scope limits.
- `claim-provenance-discipline` — each claim is tied to the local browser
  interaction or generated sample and retains its environment limitations.
