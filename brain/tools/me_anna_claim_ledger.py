#!/usr/bin/env python3
"""Claim ledger helpers for ME-ANNA."""

from __future__ import annotations

import json
import pathlib
import uuid
from datetime import datetime, timezone
from typing import Any


CLAIM_LEDGER_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "claim-ledger.jsonl"
CLAIM_DOMAINS = ("self_shape", "procedural_routine", "routing", "consult", "execution", "historical", "other")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 320) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def dedupe_strings(values: Any, *, max_items: int = 12) -> list[str]:
    if not isinstance(values, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in values:
        text = coerce_text(item)
        if not text:
            continue
        lowered = text.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def ensure_claim_ledger_exists(workspace: pathlib.Path) -> pathlib.Path:
    path = workspace / CLAIM_LEDGER_REL
    ensure_parent(path)
    if not path.exists():
        path.write_text("", encoding="utf-8")
    return path


def normalize_claim_ledger_entry(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    claim_domain = coerce_text(payload.get("claimDomain"))
    return {
        "claimId": coerce_text(payload.get("claimId")) or f"claim-{uuid.uuid4().hex[:12]}",
        "turnId": coerce_text(payload.get("turnId")),
        "selfShapeId": coerce_text(payload.get("selfShapeId")),
        "inventoryId": coerce_text(payload.get("inventoryId")),
        "claimDomain": claim_domain if claim_domain in CLAIM_DOMAINS else "other",
        "claimType": coerce_text(payload.get("claimType")),
        "claimText": normalize_preview(payload.get("claimText"), 1200),
        "sourceInventoryFields": dedupe_strings(payload.get("sourceInventoryFields"), max_items=16),
        "sourceRefs": dedupe_strings(payload.get("sourceRefs"), max_items=16),
        "speakerLane": coerce_text(payload.get("speakerLane")) or "main",
        "outputSurface": coerce_text(payload.get("outputSurface")),
        "provenanceMode": coerce_text(payload.get("provenanceMode")) or "internal_default",
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
    }


def append_claim_ledger_entry(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    path = ensure_claim_ledger_exists(workspace)
    entry = normalize_claim_ledger_entry(payload)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")
    return entry
