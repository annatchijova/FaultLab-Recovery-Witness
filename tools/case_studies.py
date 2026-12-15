"""Load and review sealed synthetic workshop case studies."""

import json
from pathlib import Path

from verify_case import CANONICALIZE_VERSION, _seal, parse_document

CASE_STUDY_SCHEMA = "case-study.v1"
SEALED_CASE_STUDY_SCHEMA = "sealed-case-study.v1"


def load_case_studies(root: Path) -> dict[str, bytes]:
    directory = root / "cases"
    return {
        path.stem: path.read_bytes()
        for path in sorted(directory.glob("*.json"))
        if path.name.startswith("workshop-")
    }


def review_case_study(data: bytes) -> dict:
    document = parse_document(data)
    payload = document.get("payload") if isinstance(document, dict) else None
    envelope_ok = (
        isinstance(document, dict)
        and document.get("schema_version") == SEALED_CASE_STUDY_SCHEMA
        and document.get("canonicalize_version") == CANONICALIZE_VERSION
    )
    seal_ok = envelope_ok and isinstance(payload, dict) and document.get("sha256") == _seal(payload)
    schema_ok = (
        isinstance(payload, dict)
        and payload.get("schema_version") == CASE_STUDY_SCHEMA
        and isinstance(payload.get("case_id"), str)
        and isinstance(payload.get("decision"), str)
        and isinstance(payload.get("observations"), list)
        and isinstance(payload.get("hypotheses"), list)
        and isinstance(payload.get("evidence"), list)
        and isinstance(payload.get("repair_validation"), list)
    )
    issues = []
    if not seal_ok:
        issues.append("Case study seal or envelope is invalid")
    if not schema_ok:
        issues.append("Invalid case study schema")
    verification = {
        "readable": not issues,
        "valid": not issues,
        "case_seal_ok": seal_ok,
        "case_schema_ok": schema_ok,
        "bench_event_count": 0,
        "event_linkage_ok": True,
        "event_integrity_ok": True,
        "issues": issues,
    }
    return {
        "case_type": "workshop-study",
        "payload": payload if isinstance(payload, dict) else {},
        "sha256": document.get("sha256", "") if isinstance(document, dict) else "",
        "verification": verification,
        "derived_bench_assessment": None,
        "hypothesis_catalogue_matches": None,
    }


def case_study_metadata(case_studies: dict[str, bytes]) -> list[dict[str, str]]:
    metadata = []
    for name, data in case_studies.items():
        payload = parse_document(data).get("payload", {})
        metadata.append({
            "id": name,
            "title": payload.get("title", name),
            "markdown": payload.get("markdown_path", ""),
        })
    return metadata
