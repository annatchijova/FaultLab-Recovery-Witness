"""Persist the local workspace's OpenAI-draft and host-evaluation call
budgets across process restarts (RW4-05 / RW4-06 in
docs/security-quarantine.md).

This is single-operator, same-host state: a plain JSON counter file, not a
distributed counter and not designed to be shared by two server processes
running at once. Restarting the process no longer resets either budget to
zero -- that was the residual risk this module closes. It does not change
the underlying trust model: a local caller able to run the server at all
can still edit or delete this file, same as it could always restart the
process. What it removes is the *free* reset a mere restart used to grant.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

SCHEMA_VERSION = "server-budget-state.v1"
COUNTER_NAMES = ("openai_draft_count", "evaluation_count")


def load_budget_state(path: Path) -> dict[str, int]:
    """Return persisted counters, or zeroed counters if the file is absent,
    unreadable, or does not match the expected shape exactly.

    A corrupt or tampered file must never raise and must never grant a
    bigger budget than a fresh start would -- any validation failure resets
    to zero rather than trusting partial content.
    """

    zero = {name: 0 for name in COUNTER_NAMES}
    try:
        raw = path.read_text(encoding="utf-8")
    except (FileNotFoundError, OSError):
        return zero
    try:
        data = json.loads(raw)
    except ValueError:
        return zero
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        return zero
    if set(data) != {"schema_version", *COUNTER_NAMES}:
        return zero
    result: dict[str, int] = {}
    for name in COUNTER_NAMES:
        value = data[name]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return zero
        result[name] = value
    return result


def save_budget_state(path: Path, counters: dict[str, int]) -> None:
    """Write the counters atomically, same idiom as harness.write_case_file."""

    document = {"schema_version": SCHEMA_VERSION, **{name: counters[name] for name in COUNTER_NAMES}}
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = temporary.name
            json.dump(document, temporary, sort_keys=True)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
