#!/usr/bin/env python3
"""Consume/validate a headvoice preflight token.

This is the "hard" enforcement hook for Headvoice M2:
- Main obtains a permit token via headvoice_preflight_v1.
- Before executing a restricted action, main (or the body tool gate) calls this
  script to validate + consume the permit.

The only mutable state is:
  brain/_state/body/headvoice/preflight_tokens.json

Return value is always a single JSON object to stdout.
Exit code is 0 for PASS and 2 for FAIL.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def parse_iso(value: Any) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def normalize_tags(value: Any) -> list[str]:
    if isinstance(value, list):
        raw = [str(x or "").strip() for x in value]
    else:
        raw = [part.strip() for part in str(value or "").split(",")]
    out: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not item:
            continue
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


def load_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.exists():
        return dict(default or {})
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return dict(default or {})
    return data if isinstance(data, dict) else dict(default or {})


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def prune_tokens(tokens: list[dict[str, Any]], now_dt: datetime) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    for t in tokens:
        if not isinstance(t, dict):
            continue
        exp = parse_iso(t.get("expires_at"))
        if exp is not None and now_dt > exp:
            continue
        max_uses = max(1, safe_int(t.get("max_uses"), 1))
        uses = safe_int(t.get("uses"), 0)
        if uses >= max_uses:
            continue
        kept.append(t)
    return kept


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Consume/validate headvoice preflight token")
    p.add_argument("--workspace", required=True)
    p.add_argument("--token", required=True)
    p.add_argument("--require-tags", default="")
    p.add_argument("--consume", action="store_true", default=False)
    p.add_argument("--dry-run", action="store_true", default=False)
    return p.parse_args()


def main() -> int:
    args = parse_args()

    workspace = Path(args.workspace)
    token = str(args.token or "").strip()
    required_tags = normalize_tags(args.require_tags)

    preflight_path = workspace / "brain" / "_state" / "body" / "headvoice" / "preflight_tokens.json"

    state = load_json(
        preflight_path,
        default={"kind": "headvoice_preflight_tokens_v1", "updated_at": "", "tokens": []},
    )
    tokens_raw = state.get("tokens")
    tokens = tokens_raw if isinstance(tokens_raw, list) else []

    now_dt = now_utc()
    tokens = prune_tokens([t for t in tokens if isinstance(t, dict)], now_dt)

    found: dict[str, Any] | None = None
    found_index = -1
    for idx, t in enumerate(tokens):
        if str(t.get("token") or "") == token:
            found = t
            found_index = idx
            break

    if found is None:
        result = {
            "status": "FAIL",
            "reason": "token_not_found_or_expired",
            "tokenFound": False,
            "requiredTags": required_tags,
            "preflightTokensPath": str(preflight_path),
        }
        print(json.dumps(result, ensure_ascii=True))
        return 2

    allowed_tags = normalize_tags(found.get("allowed_tags"))
    missing = [tag for tag in required_tags if tag not in allowed_tags]
    if missing:
        result = {
            "status": "FAIL",
            "reason": "required_tags_not_permitted",
            "tokenFound": True,
            "token": token,
            "requiredTags": required_tags,
            "allowedTags": allowed_tags,
            "missingTags": missing,
            "expiresAt": str(found.get("expires_at") or ""),
            "uses": safe_int(found.get("uses"), 0),
            "maxUses": safe_int(found.get("max_uses"), 1),
        }
        print(json.dumps(result, ensure_ascii=True))
        return 2

    max_uses = max(1, safe_int(found.get("max_uses"), 1))
    uses = safe_int(found.get("uses"), 0)

    if uses >= max_uses:
        result = {
            "status": "FAIL",
            "reason": "token_exhausted",
            "tokenFound": True,
            "token": token,
            "requiredTags": required_tags,
            "allowedTags": allowed_tags,
            "expiresAt": str(found.get("expires_at") or ""),
            "uses": uses,
            "maxUses": max_uses,
        }
        print(json.dumps(result, ensure_ascii=True))
        return 2

    # PASS path.
    new_uses = uses
    if args.consume and not args.dry_run:
        new_uses = uses + 1
        tokens[found_index] = dict(found)
        tokens[found_index]["uses"] = new_uses
        tokens[found_index]["consumed_at"] = now_dt.isoformat().replace("+00:00", "Z")

        tokens = prune_tokens(tokens, now_dt)
        state["tokens"] = tokens
        state["updated_at"] = now_dt.isoformat().replace("+00:00", "Z")
        write_json(preflight_path, state)

    remaining = max_uses - new_uses

    result = {
        "status": "PASS",
        "reason": "token_valid" + ("_and_consumed" if args.consume and not args.dry_run else ""),
        "tokenFound": True,
        "token": token,
        "requiredTags": required_tags,
        "allowedTags": allowed_tags,
        "expiresAt": str(found.get("expires_at") or ""),
        "uses": new_uses,
        "maxUses": max_uses,
        "remainingUses": remaining,
        "preflightTokensPath": str(preflight_path),
    }
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
