"""Server-issued receipts binding a confirmed mechanic record to the draft
mode that actually produced it.

A client-supplied "mode" label is not evidence by itself (RW4-11 in
docs/security-quarantine.md): any direct caller of /api/evaluate could claim
mode="local" while submitting an OpenAI-drafted answer, or the reverse. This
module makes the server the sole source of truth for which mode produced a
given draft: /api/draft hands the client an opaque receipt id at draft time,
and /api/evaluate must redeem it, unmodified, to learn the mode. The receipt
and the draft it was issued for never leave server memory, so a caller can
redeem only a draft the server itself produced -- it cannot forge one.

This does not authenticate the caller (RW4-05 remains separate): a local
process able to reach /api/draft can still reach /api/evaluate directly. It
only prevents an input_mode claim for a draft the server never issued in
that mode.
"""

from __future__ import annotations

import time
from typing import Any
from uuid import uuid4

MAX_PENDING_RECEIPTS = 64
RECEIPT_TTL_SECONDS = 600.0


def issue_receipt(receipts: dict[str, dict[str, Any]], mode: str, draft: dict[str, str]) -> str:
    """Record a draft's mode and content; return the opaque id to hand the client."""

    now = time.monotonic()
    _expire(receipts, now)
    if len(receipts) >= MAX_PENDING_RECEIPTS:
        oldest = min(receipts, key=lambda key: receipts[key]["issued_at"])
        del receipts[oldest]
    receipt_id = uuid4().hex
    receipts[receipt_id] = {"mode": mode, "draft": dict(draft), "issued_at": now}
    return receipt_id


def read_receipt(
    receipts: dict[str, dict[str, Any]], receipt_id: Any, confirmed: Any
) -> tuple[str, list[str]]:
    """Look up a receipt without consuming it; return (input_mode, edited_fields).

    Raises ValueError if the receipt is missing or expired -- this never
    falls back to trusting a client-supplied mode. Deliberately not
    one-shot: a rejected evaluation attempt (bad confirmed data, a busy
    server) must let the mechanic retry with the same receipt instead of
    being told, confusingly, that their receipt vanished. Call
    `discard_receipt` once the attempt actually succeeds.
    """

    if not isinstance(receipt_id, str):
        raise ValueError("A valid intake receipt is required.")
    _expire(receipts, time.monotonic())
    receipt = receipts.get(receipt_id)
    if receipt is None:
        raise ValueError("The intake receipt is missing or expired. Request a new draft.")
    draft = receipt["draft"]
    if isinstance(confirmed, dict):
        edited_fields = sorted(name for name, value in draft.items() if confirmed.get(name) != value)
    else:
        # Cannot compare; treat every drafted field as edited rather than
        # silently reporting an empty, reassuring diff. The caller's shape
        # error surfaces separately as its own 422 once validated downstream.
        edited_fields = sorted(draft)
    return receipt["mode"], edited_fields


def discard_receipt(receipts: dict[str, dict[str, Any]], receipt_id: Any) -> None:
    """Drop a receipt once its evaluation has actually completed."""

    if isinstance(receipt_id, str):
        receipts.pop(receipt_id, None)


def _expire(receipts: dict[str, dict[str, Any]], now: float) -> None:
    stale = [key for key, value in receipts.items() if now - value["issued_at"] > RECEIPT_TTL_SECONDS]
    for key in stale:
        del receipts[key]
