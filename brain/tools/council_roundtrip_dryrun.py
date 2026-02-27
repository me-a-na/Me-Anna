#!/usr/bin/env python3
"""Deterministic council C2 roundtrip dry-run harness.

Runs a proposal -> ack envelope exchange using the neutral transcript contract
without touching runtime state. Produces an aggregate report and accepted copies
under brain/scratch/council/transcripts/<lane>/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from council_transcript_contract_check import ALLOWED_LANES, validate_envelope


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S_%f")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def body_hash(body: dict[str, Any]) -> str:
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def transport_once(workspace: Path, transcript: dict[str, Any], to_lane: str) -> dict[str, Any]:
    errors = validate_envelope(transcript)
    origin_lane = ((transcript.get("origin") or {}).get("lane_id") or "").strip()

    if origin_lane and origin_lane == to_lane:
        errors.append("origin and target lane must be different")
    if origin_lane and origin_lane not in ALLOWED_LANES:
        errors.append(f"origin.lane_id must be one of {sorted(ALLOWED_LANES)}")

    accepted = len(errors) == 0
    report = {
        "kind": "council_transport_audit",
        "timestamp": utc_now(),
        "dry_run": True,
        "accepted": accepted,
        "origin_lane": origin_lane,
        "target_lane": to_lane,
        "message_id": transcript.get("message_id", "unknown"),
        "correlation_id": transcript.get("correlation_id", "unknown"),
        "errors": errors,
    }

    report_path = workspace / "brain" / "_state" / "reports" / f"council-c2-transport-audit-{utc_stamp()}.json"
    write_json(report_path, report)

    accepted_copy = None
    if accepted:
        accepted_copy = workspace / "brain" / "scratch" / "council" / "transcripts" / to_lane / f"{report['message_id']}.json"
        write_json(accepted_copy, transcript)

    return {
        "ok": accepted,
        "errors": errors,
        "report": str(report_path),
        "accepted_copy": str(accepted_copy) if accepted_copy else None,
    }


def build_ack(proposal: dict[str, Any], responder_lane: str) -> dict[str, Any]:
    proposal_message_id = proposal.get("message_id", "unknown")
    proposal_topic = proposal.get("topic", "council/unknown")
    body = {
        "summary": f"ACK for {proposal_message_id}",
        "refs": [
            {"type": "message_id", "value": proposal_message_id},
            {"type": "topic", "value": proposal_topic},
        ],
        "actions": ["acknowledge-receipt"],
        "constraints": ["dry-run only", "no runtime state transfer"],
    }
    return {
        "schema_version": "1.0",
        "message_id": f"ack-{proposal_message_id}",
        "correlation_id": proposal.get("correlation_id", proposal_message_id),
        "origin": {
            "lane_id": responder_lane,
            "agent": "main",
            "session": "council-c2-roundtrip",
        },
        "kind": "ack",
        "topic": proposal_topic,
        "created_at": utc_now(),
        "integrity": {"algo": "sha256", "body_hash": body_hash(body)},
        "body": body,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic council C2 roundtrip dry-run harness")
    parser.add_argument("--workspace", type=Path, required=True, help="Workspace root")
    parser.add_argument("--input", type=Path, required=True, help="Proposal envelope JSON")
    parser.add_argument("--to-lane", choices=sorted(ALLOWED_LANES), required=True, help="Target lane for proposal")
    args = parser.parse_args()

    proposal = load_json(args.input)
    origin_lane = ((proposal.get("origin") or {}).get("lane_id") or "").strip()
    if not origin_lane:
        print(json.dumps({"ok": False, "error": "proposal.origin.lane_id missing"}, indent=2))
        return 2

    hop1 = transport_once(args.workspace, proposal, args.to_lane)
    if not hop1["ok"]:
        print(json.dumps({"ok": False, "hop": "proposal", **hop1}, indent=2))
        return 1

    ack = build_ack(proposal, responder_lane=args.to_lane)
    hop2 = transport_once(args.workspace, ack, origin_lane)

    aggregate = {
        "kind": "council_c2_roundtrip_report",
        "timestamp": utc_now(),
        "proposal_input": str(args.input),
        "proposal": hop1,
        "ack": hop2,
        "ok": hop1["ok"] and hop2["ok"],
    }

    aggregate_path = args.workspace / "brain" / "_state" / "reports" / f"council-c2-roundtrip-{utc_stamp()}.json"
    write_json(aggregate_path, aggregate)

    print(json.dumps({"ok": aggregate["ok"], "report": str(aggregate_path), **aggregate}, indent=2))
    return 0 if aggregate["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
