"""Independent standard-library verifier for a sealed Recovery Witness case."""

import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
from typing import Any


CANONICALIZE_VERSION = "canonical-json.v1"
MAX_CASE_FILE_BYTES = 1024 * 1024
MAX_CASE_JSON_DEPTH = 64
MAX_CASE_JSON_NODES = 100_000
GENESIS_HASH = "0" * 64
EVENT_FIELDS = {"case_id", "run_id", "sequence", "source", "schema_version",
                "event_type", "clock_domain", "observed"}
CHAIN_FIELDS = {"prev_hash", "event_hash"}
_DTC_PATTERN = re.compile(r"^[PBCU][0-9A-F]{4}$")
_FOLLOWUP_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_HYPOTHESIS_IDS = ("H0", "H1", "H2", "H3")
_HYPOTHESES = [
    {"id": "H0", "mechanism": "nominal_diagnostic_exchange",
     "prediction": "A diagnostic response should be followed by a ready-state event."},
    {"id": "H1", "mechanism": "module_power_drop",
     "prediction": "A power interruption should be followed by module initialization evidence."},
    {"id": "H2", "mechanism": "transport_message_loss",
     "prediction": "Message loss should produce timeouts without module initialization evidence."},
    {"id": "H3", "mechanism": "incomplete_module_recovery",
     "prediction": "An interrupted persistent transition may leave recovery evidence without a healthy ready state."},
]
_FOLLOWUP_CLUES = {
    "module_initialization_recorded": (
        "A new module initialization was recorded", ("H1",)),
    "communication_recovered_with_continuing_uptime": (
        "Communication recovered while module uptime continued", ("H2",)),
    "recovery_attempt_left_module_unready": (
        "A recovery attempt was recorded and the module remained unready", ("H3",)),
    "nominal_exchange_recorded": (
        "A nominal request, response, and ready-state exchange was recorded", ("H0",)),
    "no_discriminating_record": (
        "No discriminating record was available", None),
}
_MECHANIC_KEYS = {"schema_version", "source", "epistemic_status", "dtcs",
                  "scanner_report", "freeze_frame", "measurements", "history"}


def _typed(value: Any) -> dict[str, Any]:
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "bool", "value": value}
    if isinstance(value, int):
        return {"type": "int", "value": str(value)}
    if isinstance(value, float):
        raise TypeError("float is not allowed in a sealed case")
    if isinstance(value, str):
        return {"type": "str", "value": value}
    if isinstance(value, list):
        return {"type": "list", "value": [_typed(item) for item in value]}
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise TypeError("case dictionary keys must be strings")
        return {
            "type": "dict",
            "value": {key: _typed(value[key]) for key in sorted(value)},
        }
    raise TypeError(f"unsupported case value: {type(value).__name__}")


def _seal(payload: dict[str, Any]) -> str:
    canonical = {
        "canonicalize_version": CANONICALIZE_VERSION,
        "payload": _typed(payload),
    }
    encoded = json.dumps(
        canonical,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _event_hash(event: dict[str, Any], previous_hash: Any) -> str:
    return _seal({"event": event, "prev_hash": previous_hash})


def _verify_events(events: list[dict[str, Any]]) -> dict[str, Any]:
    linkage_ok = True
    integrity_ok = True
    issues: list[str] = []
    previous_hash = GENESIS_HASH
    for index, event in enumerate(events):
        stored_previous = event.get("prev_hash")
        stored_digest = event.get("event_hash")
        if stored_previous != previous_hash:
            linkage_ok = False
            issues.append(f"event {index} has invalid prev_hash")
        content = {
            key: value
            for key, value in event.items()
            if key not in {"prev_hash", "event_hash"}
        }
        if stored_digest != _event_hash(content, stored_previous):
            integrity_ok = False
            issues.append(f"event {index} has invalid event_hash")
        previous_hash = stored_digest if isinstance(stored_digest, str) else ""
    return {
        "linkage_ok": linkage_ok,
        "integrity_ok": integrity_ok,
        "issues": issues,
    }


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON field: " + ascii(key))
        obj[key] = value
    return obj


def parse_document(data):
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object)
    except RecursionError as error:
        raise ValueError("Case JSON exceeds the parser nesting limit") from error
    if not _bounded_json_tree(document, max_depth=MAX_CASE_JSON_DEPTH,
                              max_nodes=MAX_CASE_JSON_NODES):
        raise ValueError("Case JSON exceeds supported nesting depth or size")
    return document


def read_bounded_file(path: Path, *, max_bytes: int = MAX_CASE_FILE_BYTES) -> bytes:
    """Read at most the supported case size, even if the file changes while read."""
    if type(max_bytes) is not int or max_bytes < 0:
        raise ValueError("max_bytes must be a non-negative integer")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("Input must be a regular file")
        with os.fdopen(descriptor, "rb") as source:
            descriptor = -1
            data = source.read(max_bytes + 1)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    if len(data) > max_bytes:
        raise ValueError(f"Input file exceeds {max_bytes} bytes")
    return data


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _bounded_json_tree(value, *, max_depth=32, max_nodes=MAX_CASE_JSON_NODES):
    pending = [(value, 1)]
    node_count = 0
    while pending:
        current, depth = pending.pop()
        node_count += 1
        if node_count > max_nodes:
            return False
        if isinstance(current, float):
            return False
        if isinstance(current, dict):
            if depth > max_depth or any(not isinstance(key, str) for key in current):
                return False
            pending.extend((child, depth + 1) for child in current.values())
        elif isinstance(current, list):
            if depth > max_depth:
                return False
            pending.extend((child, depth + 1) for child in current)
        elif current is not None and not isinstance(current, (str, int, bool)):
            return False
    return True


def _mechanic_record_schema_ok(record):
    if not isinstance(record, dict):
        return False
    if not _MECHANIC_KEYS.issubset(record):
        return False
    if (record.get("schema_version") != "mechanic-record.v1"
            or record.get("source") != "mechanic"
            or record.get("epistemic_status") != "reported_by_mechanic_not_verified"):
        return False
    if not isinstance(record.get("dtcs"), list) or len(record["dtcs"]) > 50:
        return False
    if any(not isinstance(code, str) or not _DTC_PATTERN.fullmatch(code)
           for code in record["dtcs"]):
        return False
    scanner_report = record.get("scanner_report")
    if scanner_report is not None and (not _text(scanner_report) or len(scanner_report) > 2_000):
        return False
    freeze_frame = record.get("freeze_frame")
    if freeze_frame is not None and (not isinstance(freeze_frame, dict)
                                     or not _bounded_json_tree(freeze_frame)):
        return False
    measurements = record.get("measurements")
    if not isinstance(measurements, list) or len(measurements) > 50:
        return False
    for measurement in measurements:
        if not isinstance(measurement, dict):
            return False
        keys = set(measurement)
        if not {"name", "value"}.issubset(keys) or not keys.issubset({"name", "value", "unit"}):
            return False
        if not _text(measurement["name"]):
            return False
        value = measurement["value"]
        if isinstance(value, bool) or not isinstance(value, (int, str)):
            return False
        if isinstance(value, str) and (not _text(value) or len(value) > 2_000):
            return False
        if "unit" in measurement and (not _text(measurement["unit"])
                                       or len(measurement["unit"]) > 2_000):
            return False
    history = record.get("history")
    if not (isinstance(history, list) and len(history) <= 50
            and all(_text(entry) and len(entry) <= 2_000 for entry in history)):
        return False
    # Both are additive and optional (RW4-11): absent means no receipt-backed
    # draft was involved, which is itself a valid, honestly-reported state --
    # never proof a human reviewed anything, only which mode's receipt the
    # server itself redeemed, if any. See docs/security-quarantine.md.
    input_mode = record.get("input_mode")
    if input_mode is not None and input_mode not in ("local", "openai"):
        return False
    edited_fields = record.get("edited_fields", [])
    return (isinstance(edited_fields, list) and len(edited_fields) <= 50
            and all(_text(entry) and len(entry) <= 2_000 for entry in edited_fields))


def _assessment_schema_ok(assessment):
    if not isinstance(assessment, dict):
        return False
    for field in ("schema_version", "scope", "requested_experiment", "reason"):
        if not _text(assessment.get(field)):
            return False
    if assessment["schema_version"] != "host-signature-assessment.v1":
        return False
    if assessment.get("matched_hypothesis") is not None and not _text(assessment["matched_hypothesis"]):
        return False
    if (not isinstance(assessment.get("candidate_prefixes"), list)
            or not all(_text(item) for item in assessment["candidate_prefixes"])):
        return False
    steps = assessment.get("steps")
    if not isinstance(steps, list):
        return False
    for step in steps:
        if (not isinstance(step, dict) or type(step.get("sequence")) is not int
                or not _text(step.get("observed_event"))
                or not isinstance(step.get("remaining"), list)
                or not all(_text(item) for item in step["remaining"])
                or not isinstance(step.get("expected_by_hypothesis"), dict)):
            return False
        if not all(_text(key) and (value is None or _text(value))
                   for key, value in step["expected_by_hypothesis"].items()):
            return False
    probe = assessment.get("next_bench_probe")
    if probe is not None:
        if (not isinstance(probe, dict) or type(probe.get("sequence")) is not int
                or not isinstance(probe.get("predictions"), dict)
                or not all(_text(key) and _text(value)
                           for key, value in probe["predictions"].items())):
            return False
    return True


def _current_consumer_schema_ok(payload):
    if any(not _text(payload.get(field))
           for field in ("decision", "decision_scope", "next_observation")):
        return False
    hypotheses = payload.get("hypotheses")
    if not isinstance(hypotheses, list) or len(hypotheses) < 2:
        return False
    for hypothesis in hypotheses:
        if (not isinstance(hypothesis, dict) or not _text(hypothesis.get("mechanism"))
                or not _text(hypothesis.get("prediction"))):
            return False
        if "id" in hypothesis and not _text(hypothesis["id"]):
            return False
    return ("bench_assessment" in payload
            and _assessment_schema_ok(payload.get("bench_assessment")))


def _followup_schema_ok(payload, observations):
    version = payload.get("schema_version")
    if version == "case-file.v1":
        return "reported_followups" not in payload and "model_compatible_hypotheses" not in payload
    if version != "case-file.v2":
        return False
    records = payload.get("reported_followups")
    hypotheses = payload.get("hypotheses")
    if (not isinstance(records, list) or not 1 <= len(records) <= 8
            or not isinstance(hypotheses, list)):
        return False
    if hypotheses != _HYPOTHESES:
        return False
    compatible = list(_HYPOTHESIS_IDS)
    mechanic_texts = [item.get("text") for item in observations
                      if isinstance(item, dict) and item.get("source") == "mechanic"]
    expected_texts = []
    required = {
        "schema_version", "source", "epistemic_status", "round_number",
        "parent_case_sha256", "clue_code", "reported_text",
        "previous_candidates", "model_compatible_hypotheses",
    }
    for index, record in enumerate(records, start=2):
        if not isinstance(record, dict) or set(record) != required:
            return False
        clue_code = record.get("clue_code")
        clue = _FOLLOWUP_CLUES.get(clue_code) if isinstance(clue_code, str) else None
        if (record.get("schema_version") != "human-followup.v1"
                or record.get("source") != "mechanic"
                or record.get("epistemic_status") != "reported_by_mechanic_not_verified"
                or type(record.get("round_number")) is not int
                or record.get("round_number") != index
                or not isinstance(record.get("parent_case_sha256"), str)
                or not _FOLLOWUP_DIGEST.fullmatch(record["parent_case_sha256"])
                or clue is None or record.get("reported_text") != clue[0]
                or record.get("previous_candidates") != compatible):
            return False
        candidates = compatible if clue[1] is None else [item for item in compatible if item in clue[1]]
        if record.get("model_compatible_hypotheses") != candidates:
            return False
        compatible = candidates
        expected_texts.append(clue[0])
    if (payload.get("model_compatible_hypotheses") != compatible
            or payload.get("decision") != "ABSTAIN"
            or mechanic_texts[-len(expected_texts):] != expected_texts):
        return False
    return True


def verify_document(document):
    """Check the case envelope, observation structure and chain independently."""
    envelope = document if isinstance(document, dict) else {}
    payload = envelope.get("payload")
    envelope_ok = (envelope.get("schema_version") == "sealed-case-file.v1"
                   and envelope.get("canonicalize_version") == CANONICALIZE_VERSION)
    try:
        seal_ok = (envelope_ok and isinstance(payload, dict)
                   and envelope.get("sha256") == _seal(payload))
    except (TypeError, ValueError):
        seal_ok = False
    payload = payload if isinstance(payload, dict) else {}
    payload_version = payload.get("schema_version")
    schema_ok = (envelope_ok and isinstance(payload_version, str)
                 and payload_version in {"case-file.v1", "case-file.v2"}
                 and _text(payload.get("case_id")))
    observations = payload.get("observations", [])
    events = []
    if isinstance(observations, list):
        for observation in observations:
            if not isinstance(observation, dict):
                schema_ok = False
            elif observation.get("source") == "bench":
                events.append(observation)
                if not _text(observation.get("event_type")):
                    schema_ok = False
            elif (set(observation) != {"source", "text"} or observation.get("source") != "mechanic"
                  or not _text(observation.get("text"))):
                schema_ok = False
    else:
        schema_ok = False
    if "mechanic_record" in payload:
        schema_ok = schema_ok and _mechanic_record_schema_ok(payload["mechanic_record"])
    for field, validator in (("hypotheses", lambda value: isinstance(value, list)
                             and all(isinstance(item, dict)
                                     and _text(item.get("mechanism"))
                                     and _text(item.get("prediction")) for item in value)),
                             ("bench_assessment", _assessment_schema_ok)):
        if field in payload:
            schema_ok = schema_ok and validator(payload[field])
    for field in ("decision", "decision_scope", "next_observation"):
        if field in payload:
            schema_ok = schema_ok and _text(payload[field])
    chained = any(CHAIN_FIELDS.intersection(event) for event in events)
    schema_ok = schema_ok and _followup_schema_ok(
        payload, observations if isinstance(observations, list) else [])
    schema_ok = schema_ok and _current_consumer_schema_ok(payload)
    # The pre-chain producer projected each event to these three public fields.
    projected = events and all(set(event) == {"source", "sequence", "event_type"} for event in events)
    if projected:
        schema_ok = schema_ok and all(
            type(event["sequence"]) is int and event["sequence"] == position
            for position, event in enumerate(events, 1)
        )
    elif events:
        try:
            host_events(payload, events)
        except ValueError:
            schema_ok = False
    try:
        chain = _verify_events(events) if chained else {"issues": []}
    except (TypeError, ValueError):
        chain = {"linkage_ok": False, "integrity_ok": False,
                 "issues": ["Event contains an unsupported value"]}
    issues = list(chain["issues"])
    if not seal_ok:
        issues.append("Case seal or envelope is invalid")
    if not schema_ok:
        issues.append("Invalid case schema or observations")
    readable = not issues
    if not events:
        issues.append("No host events recorded")
    elif not chained:
        issues.append("Host events have no recorded hash chain")
    return {
        "readable": readable,
        "case_seal_ok": seal_ok,
        "case_schema_ok": schema_ok,
        "bench_event_count": len(events),
        "event_linkage_ok": chain.get("linkage_ok"),
        "event_integrity_ok": chain.get("integrity_ok"),
        "issues": issues,
        "valid": not issues,
    }


def verify(path: Path) -> dict[str, Any]:
    return verify_document(parse_document(read_bounded_file(path)))


def verified_document(data, *, allow_unattested=False):
    document = parse_document(data)
    result = verify_document(document)
    if not result["valid"] and not (allow_unattested and result["readable"]):
        raise ValueError("Case verification failed: " + ", ".join(result["issues"]))
    return document


def host_events(case, events=None):
    """Require one contiguous, directly observed simulated host capture."""
    if events is None:
        events = [o for o in case.get("observations", []) if o["source"] == "bench"]
    if not events:
        raise ValueError("No host events recorded")
    run_id = events[0].get("run_id")
    for identifier in (case.get("case_id"), run_id):
        if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", identifier):
            raise ValueError("Invalid host event identifier")
    for position, event in enumerate(events, 1):
        if (set(event) - CHAIN_FIELDS != EVENT_FIELDS or not _text(event["event_type"])
                or event["source"] != "bench" or event.get("run_id") != run_id
                or event.get("case_id") != case.get("case_id")
                or event.get("schema_version") != "event.v1"
                or event.get("clock_domain") != "simulated"
                or event.get("observed") is not True
                or type(event.get("sequence")) is not int or event["sequence"] != position):
            raise ValueError("Invalid host event identity, sequence or observation metadata")
    return events


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {Path(argv[0]).name} CASE_FILE", file=sys.stderr)
        return 2
    try:
        report = verify(Path(argv[1]))
    except (OSError, KeyError, TypeError, ValueError, RecursionError) as error:
        print(json.dumps({"valid": False, "issues": [str(error)]}))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
