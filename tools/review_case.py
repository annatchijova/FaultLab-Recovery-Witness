"""Render a verified host case as plain text for human review."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from recovery_witness.experiment import assess
from recovery_witness.catalogue import hypotheses as fixed_hypothesis_catalogue
from verify_case import host_events, read_bounded_file, verified_document


def quoted(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected non-empty text")
    return json.dumps(value, ensure_ascii=True)


def recompute_bench_assessment(payload):
    """Recompute the assessment from public events; never trust its stored copy."""

    observations = [item for item in payload["observations"] if item["source"] == "bench"]
    try:
        events = host_events(payload, observations) if observations else []
    except ValueError:
        return None
    return assess(events, payload["case_id"])[0]


def matches_fixed_hypothesis_catalogue(payload):
    return payload.get("hypotheses") == fixed_hypothesis_catalogue()


def report(data):
    case = verified_document(data, allow_unattested=True)
    payload = case["payload"]
    lines = ["Case " + quoted(payload["case_id"]), "SHA-256 " + case["sha256"]]
    lines.append("The SHA-256 seal checks content consistency; it does not authenticate the producer.")
    for source, field in (("mechanic", "text"), ("bench", "event_type")):
        observations = [item for item in payload["observations"] if item["source"] == source]
        lines.append("\n" + source.capitalize() + " observations")
        if not observations:
            lines.append("  No observations recorded")
        elif source == "bench" and "event_hash" not in observations[0]:
            lines.append("  Historical capture without an event hash chain")
        lines.extend("  " + quoted(item[field]) for item in observations)
    if "mechanic_record" in payload:
        record = payload["mechanic_record"]
        lines.append("\nMechanic-reported record (not vehicle ground truth)")
        lines.append("  DTCs: " + (", ".join(record["dtcs"]) if record["dtcs"] else "none reported"))
        if record.get("scanner_report"):
            lines.append("  Scanner report: " + quoted(record["scanner_report"]))
        if record.get("freeze_frame"):
            lines.append("  Freeze frame: " + json.dumps(record["freeze_frame"], sort_keys=True))
        for measurement in record["measurements"]:
            unit = f" {measurement['unit']}" if "unit" in measurement else ""
            lines.append(f"  Measurement: {measurement['name']} = {measurement['value']}{unit}")
        for entry in record["history"]:
            lines.append("  History: " + quoted(entry))
    catalogue_matches = matches_fixed_hypothesis_catalogue(payload)
    lines.append("\nCompeting hypotheses recorded in the case")
    if not catalogue_matches:
        lines.append("  Warning: hypothesis descriptions differ from the fixed reference catalogue.")
    if not isinstance(payload["hypotheses"], list) or len(payload["hypotheses"]) < 2:
        raise ValueError("Missing rival hypotheses")
    for item in payload["hypotheses"]:
        lines.append("  " + quoted(item["mechanism"]) + " — " + quoted(item["prediction"]))
    if "bench_assessment" in payload:
        stored_assessment = payload["bench_assessment"]
        assessment = recompute_bench_assessment(payload)
        lines.append("\nHost experiment")
        if assessment is None:
            lines.append("  Stored assessment could not be replayed from the available event fields.")
        else:
            agrees = assessment == stored_assessment
            lines.append("  Recomputed from recorded public events: " +
                         ("matches stored assessment" if agrees else
                          "differs from stored assessment; recomputed output is shown"))
            lines.append("  " + quoted(assessment["requested_experiment"]))
            lines.append("  " + quoted(assessment["reason"]))
            match = assessment["matched_hypothesis"]
            lines.append("  Matching host hypothesis: " + quoted("unresolved" if match is None else match))
        probe = assessment["next_bench_probe"] if assessment is not None else None
        if probe is None:
            if assessment is not None:
                lines.append("  Next simulated bench observation: none selected by the recomputed assessment")
        else:
            lines.append(f"  Next simulated bench observation: sequence {probe['sequence']}")
            for hypothesis_id, event_type in sorted(probe["predictions"].items()):
                lines.append(f"    {hypothesis_id} predicts " + quoted(event_type))
        lines.append("  Bench predictions are conditional and are not vehicle observations.")
    if "reported_followups" in payload:
        lines.append("\nMechanic-reported follow-up (not verified vehicle evidence)")
        for item in payload["reported_followups"]:
            lines.append(f"  Round {item['round_number']}: " + quoted(item["reported_text"]))
            lines.append("  Parent case SHA-256: " + quoted(item["parent_case_sha256"]))
        candidates = payload["model_compatible_hypotheses"]
        lines.append("  Compatible with fixed reference catalogue: " + quoted(
            ", ".join(candidates) if candidates else "none"))
        lines.append("  This comparison does not diagnose the real vehicle.")
    for label, field in (("Decision", "decision"), ("Scope", "decision_scope"),
                         ("Proposed observation for human review", "next_observation")):
        lines.append("\n" + label + "\n  " + quoted(payload[field]))
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    args = parser.parse_args()
    try:
        print(report(read_bounded_file(args.case)))
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as error:
        parser.exit(1, f"Cannot render case: {ascii(str(error))}\n")
