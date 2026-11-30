"""Bounded, mechanic-reported follow-up for the fixed host hypothesis catalogue."""

from __future__ import annotations

import re
from typing import Any, Mapping

from .catalogue import HYPOTHESIS_IDS, hypotheses as hypothesis_catalogue

SCHEMA_VERSION = "human-followup.v1"
CASE_SCHEMA_VERSION = "case-file.v2"
MAX_FOLLOWUP_ROUNDS = 8
_DIGEST = re.compile(r"^[0-9a-f]{64}$")

CLUES = {
    "module_initialization_recorded": {
        "label": "A new module initialization was recorded",
        "compatible": ("H1",),
    },
    "communication_recovered_with_continuing_uptime": {
        "label": "Communication recovered while module uptime continued",
        "compatible": ("H2",),
    },
    "recovery_attempt_left_module_unready": {
        "label": "A recovery attempt was recorded and the module remained unready",
        "compatible": ("H3",),
    },
    "nominal_exchange_recorded": {
        "label": "A nominal request, response, and ready-state exchange was recorded",
        "compatible": ("H0",),
    },
    "no_discriminating_record": {
        "label": "No discriminating record was available",
        "compatible": None,
    },
}


def validate_followup_record(record: Any, *, previous_candidates: tuple[str, ...]) -> bool:
    """Validate the persisted follow-up structure independently of its producer."""

    if not isinstance(record, dict):
        return False
    required = {
        "schema_version", "source", "epistemic_status", "round_number",
        "parent_case_sha256", "clue_code", "reported_text",
        "previous_candidates", "model_compatible_hypotheses",
    }
    if set(record) != required:
        return False
    if (record.get("schema_version") != SCHEMA_VERSION
            or record.get("source") != "mechanic"
            or record.get("epistemic_status") != "reported_by_mechanic_not_verified"):
        return False
    if type(record.get("round_number")) is not int or not 2 <= record["round_number"] <= MAX_FOLLOWUP_ROUNDS + 1:
        return False
    if not isinstance(record.get("parent_case_sha256"), str) or not _DIGEST.fullmatch(record["parent_case_sha256"]):
        return False
    clue_code = record.get("clue_code")
    clue = CLUES.get(clue_code) if isinstance(clue_code, str) else None
    if clue is None or record.get("reported_text") != clue["label"]:
        return False
    prior = record.get("previous_candidates")
    current = record.get("model_compatible_hypotheses")
    if (not isinstance(prior, list) or not all(item in HYPOTHESIS_IDS for item in prior)
            or len(prior) != len(set(prior))):
        return False
    if (not isinstance(current, list) or not all(item in HYPOTHESIS_IDS for item in current)
            or len(current) != len(set(current))):
        return False
    if tuple(prior) != previous_candidates:
        return False
    compatible = clue["compatible"]
    expected = prior if compatible is None else [item for item in prior if item in compatible]
    return current == expected


def apply_followup(case_file: Mapping[str, Any], clue_code: Any) -> dict[str, Any]:
    """Return a sealed-payload candidate with one more bounded mechanic report.

    The caller must verify the parent envelope and schema before calling this
    function. The clue code is still validated here because it crosses the API
    boundary. It only filters compatibility with the fixed reference catalogue;
    it never changes the vehicle decision from ABSTAIN.
    """

    if not isinstance(case_file, Mapping):
        raise ValueError("The parent case must be an object.")
    parent_payload = case_file.get("payload")
    if not isinstance(parent_payload, Mapping):
        raise ValueError("The parent case payload is invalid.")
    parent_version = parent_payload.get("schema_version")
    if not isinstance(parent_version, str) or parent_version not in {"case-file.v1", CASE_SCHEMA_VERSION}:
        raise ValueError("The parent case version is unsupported.")
    if parent_payload.get("hypotheses") != hypothesis_catalogue():
        raise ValueError("The parent case does not match the fixed hypothesis catalogue.")
    parent_digest = case_file.get("sha256")
    if not isinstance(parent_digest, str) or not _DIGEST.fullmatch(parent_digest):
        raise ValueError("The parent case seal is invalid.")
    clue = CLUES.get(clue_code) if isinstance(clue_code, str) else None
    if clue is None:
        raise ValueError("Select a supported follow-up observation.")

    previous_records = parent_payload.get("reported_followups", [])
    if not isinstance(previous_records, list) or len(previous_records) >= MAX_FOLLOWUP_ROUNDS:
        raise ValueError("The maximum number of follow-up rounds has been reached.")
    if parent_payload.get("schema_version") == "case-file.v1" and previous_records:
        raise ValueError("A case-file.v1 parent cannot contain follow-up records.")
    if parent_payload.get("schema_version") == CASE_SCHEMA_VERSION and not previous_records:
        raise ValueError("The case-file.v2 parent has no follow-up history.")

    if previous_records:
        previous_candidates = tuple(HYPOTHESIS_IDS)
        for index, record in enumerate(previous_records, start=2):
            if (not validate_followup_record(record, previous_candidates=previous_candidates)
                    or record.get("round_number") != index):
                raise ValueError("The parent case has an invalid follow-up history.")
            previous_candidates = tuple(record["model_compatible_hypotheses"])
        if parent_payload.get("model_compatible_hypotheses") != list(previous_candidates):
            raise ValueError("The parent case has an invalid compatibility set.")
    else:
        previous_candidates = HYPOTHESIS_IDS

    next_candidates = previous_candidates if clue["compatible"] is None else tuple(
        item for item in previous_candidates if item in clue["compatible"]
    )
    round_number = len(previous_records) + 2
    followup = {
        "schema_version": SCHEMA_VERSION,
        "source": "mechanic",
        "epistemic_status": "reported_by_mechanic_not_verified",
        "round_number": round_number,
        "parent_case_sha256": parent_digest,
        "clue_code": clue_code,
        "reported_text": clue["label"],
        "previous_candidates": list(previous_candidates),
        "model_compatible_hypotheses": list(next_candidates),
    }
    if not validate_followup_record(followup, previous_candidates=previous_candidates):
        raise RuntimeError("Generated follow-up record failed its schema check.")

    payload = dict(parent_payload)
    payload["schema_version"] = CASE_SCHEMA_VERSION
    payload["reported_followups"] = [*previous_records, followup]
    payload["model_compatible_hypotheses"] = list(next_candidates)
    observations = parent_payload.get("observations")
    if not isinstance(observations, list):
        raise ValueError("The parent case observations are invalid.")
    payload["observations"] = [
        *observations,
        {"source": "mechanic", "text": clue["label"]},
    ]
    payload["decision"] = "ABSTAIN"
    payload["decision_scope"] = (
        "Reported follow-up observations only change compatibility with the fixed reference catalogue. "
        "They do not establish what happened in the real vehicle."
    )
    if next_candidates:
        payload["next_observation"] = (
            "The reported clue remains compatible with "
            + ", ".join(next_candidates)
            + " in the fixed reference catalogue. Review the original record and gather another "
            "discriminating observation if safe and relevant."
        )
    else:
        payload["next_observation"] = (
            "No fixed reference hypothesis remains compatible with all structured follow-up reports. "
            "Preserve the source records and review the catalogue limits before proposing another test."
        )
    return payload
