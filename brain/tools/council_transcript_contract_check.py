#!/usr/bin/env python3
"""Validate council transcript envelope contract (C1/C2 guardrail helper)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ALLOWED_LANES = {"me-anna", "jarvis"}
ALLOWED_KINDS = {"proposal", "evidence", "decision", "ack", "error"}

DENYLIST_PATTERNS = [
    r"brain/_state/",
    r"brain/_backups/",
    r"\.db$",
    r"\.jsonl$",
    r"\.log$",
    r"_latest\.json$",
    r"^tmp",
    r"tmp-bin/",
    r"secret",
    r"token",
    r"credential",
]


def _err(msg: str) -> str:
    return msg.strip()


def validate_envelope(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    if payload.get("schema_version") != "1.0":
        errors.append(_err("schema_version must be '1.0'"))

    for field in ("message_id", "correlation_id", "topic", "created_at"):
        if not payload.get(field):
            errors.append(_err(f"missing required field: {field}"))

    origin = payload.get("origin")
    if not isinstance(origin, dict):
        errors.append(_err("origin must be an object"))
    else:
        lane_id = origin.get("lane_id")
        if lane_id not in ALLOWED_LANES:
            errors.append(_err(f"origin.lane_id must be one of {sorted(ALLOWED_LANES)}"))
        for field in ("agent", "session"):
            if not origin.get(field):
                errors.append(_err(f"origin.{field} is required"))

    kind = payload.get("kind")
    if kind not in ALLOWED_KINDS:
        errors.append(_err(f"kind must be one of {sorted(ALLOWED_KINDS)}"))

    integrity = payload.get("integrity")
    if not isinstance(integrity, dict):
        errors.append(_err("integrity must be an object"))
    else:
        if integrity.get("algo") != "sha256":
            errors.append(_err("integrity.algo must be 'sha256'"))
        if not integrity.get("body_hash"):
            errors.append(_err("integrity.body_hash is required"))

    body = payload.get("body")
    if not isinstance(body, dict):
        errors.append(_err("body must be an object"))
    else:
        if not body.get("summary"):
            errors.append(_err("body.summary is required"))
        refs = body.get("refs", [])
        if refs is not None and not isinstance(refs, list):
            errors.append(_err("body.refs must be a list when provided"))
        elif isinstance(refs, list):
            for i, ref in enumerate(refs):
                if not isinstance(ref, dict):
                    errors.append(_err(f"body.refs[{i}] must be an object"))
                    continue
                if not ref.get("type") or not ref.get("value"):
                    errors.append(_err(f"body.refs[{i}] requires type and value"))

    errors.extend(check_denylist(payload))
    return errors


def check_denylist(payload: dict[str, Any]) -> list[str]:
    hits: list[str] = []

    def walk(value: Any, path: str) -> None:
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, f"{path}.{k}" if path else str(k))
        elif isinstance(value, list):
            for i, item in enumerate(value):
                walk(item, f"{path}[{i}]")
        elif isinstance(value, str):
            lowered = value.lower()
            for pat in DENYLIST_PATTERNS:
                if re.search(pat, lowered):
                    hits.append(f"denylist match at {path}: pattern '{pat}' in '{value}'")

    walk(payload.get("body", {}), "body")
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate council transcript envelope JSON")
    parser.add_argument("input", type=Path, help="Path to transcript JSON")
    parser.add_argument("--json", action="store_true", dest="json_out", help="Emit JSON result")
    args = parser.parse_args()

    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"ERROR: file not found: {args.input}")
        return 2
    except json.JSONDecodeError as exc:
        print(f"ERROR: invalid JSON: {exc}")
        return 2

    errors = validate_envelope(payload)
    ok = not errors

    if args.json_out:
        print(json.dumps({"ok": ok, "errors": errors}, indent=2))
    else:
        print("PASS" if ok else "FAIL")
        for err in errors:
            print(f"- {err}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
