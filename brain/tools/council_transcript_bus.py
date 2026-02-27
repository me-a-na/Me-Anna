#!/usr/bin/env python3
"""Council transcript dry-run transport helper (Post-v1 C2).

Validates neutral envelope contract, enforces lane targeting guardrails,
and emits an audit report without touching runtime state.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from council_transcript_contract_check import ALLOWED_LANES, validate_envelope


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Dry-run council transcript transport")
    parser.add_argument("--workspace", type=Path, required=True, help="Workspace root")
    parser.add_argument("--input", type=Path, required=True, help="Transcript JSON path")
    parser.add_argument("--to-lane", required=True, choices=sorted(ALLOWED_LANES), help="Target lane id")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Perform validation-only transport")
    parser.add_argument("--out-dir", type=Path, help="Optional output dir for accepted envelope copy")
    args = parser.parse_args()

    transcript = load_json(args.input)
    errors = validate_envelope(transcript)

    origin_lane = ((transcript.get("origin") or {}).get("lane_id") or "").strip()
    if origin_lane and origin_lane == args.to_lane:
        errors.append("origin and target lane must be different")

    if origin_lane and origin_lane not in ALLOWED_LANES:
        errors.append(f"origin.lane_id must be one of {sorted(ALLOWED_LANES)}")

    accepted = len(errors) == 0
    timestamp = utc_now()
    message_id = transcript.get("message_id", "unknown")
    correlation_id = transcript.get("correlation_id", "unknown")

    audit_payload = {
        "kind": "council_transport_audit",
        "timestamp": timestamp,
        "dry_run": True,
        "accepted": accepted,
        "origin_lane": origin_lane,
        "target_lane": args.to_lane,
        "message_id": message_id,
        "correlation_id": correlation_id,
        "errors": errors,
        "input": str(args.input),
    }

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
    report_path = args.workspace / "brain" / "_state" / "reports" / f"council-c2-transport-audit-{stamp}.json"
    write_json(report_path, audit_payload)

    accepted_copy = None
    if accepted:
        out_dir = args.out_dir or (args.workspace / "brain" / "scratch" / "council" / "transcripts" / args.to_lane)
        accepted_copy = out_dir / f"{message_id}.json"
        write_json(accepted_copy, transcript)

    result = {
        "ok": accepted,
        "dry_run": True,
        "report": str(report_path),
        "accepted_copy": str(accepted_copy) if accepted_copy else None,
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
