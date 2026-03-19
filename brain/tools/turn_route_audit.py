#!/usr/bin/env python3
"""Append a route-self-audit record for a model-bearing ME-ANNA turn."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
from typing import Any

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from router_policy import build_route_frame


AUDIT_DIR_REL = pathlib.Path("brain") / "_state" / "router"
AUDIT_LOG_REL = AUDIT_DIR_REL / "turn-route-audits.jsonl"
AUDIT_LATEST_REL = AUDIT_DIR_REL / "turn-route-audit-latest.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ME-ANNA route self-audit appender")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--session-key", default="")
    parser.add_argument("--turn-id", default="")
    parser.add_argument("--prompt-summary", required=True)
    parser.add_argument("--route-frame-json", required=True)
    parser.add_argument("--contamination-suspected", action="store_true")
    parser.add_argument("--should-reroute-next-time", action="store_true")
    parser.add_argument("--regression-candidate", action="store_true")
    parser.add_argument("--notes", default="")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}, ensure_ascii=True))
        return 1

    try:
        route_payload = json.loads(args.route_frame_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"invalid route frame json: {exc}"}, ensure_ascii=True))
        return 1

    frame = build_route_frame(route_payload if isinstance(route_payload, dict) else {})
    record = {
        "kind": "me_anna_turn_route_audit_v1",
        "createdAt": now_iso(),
        "sessionKey": coerce_text(args.session_key),
        "turnId": coerce_text(args.turn_id),
        "promptSummary": coerce_text(args.prompt_summary),
        "routeFrame": frame.to_dict(),
        "genericMutationTriggersSeen": list(frame.suppressed_triggers),
        "contaminationSuspicion": bool(args.contamination_suspected),
        "shouldRerouteNextTime": bool(args.should_reroute_next_time),
        "regressionCandidate": bool(args.regression_candidate),
        "notes": coerce_text(args.notes),
    }

    audit_log = workspace / AUDIT_LOG_REL
    audit_latest = workspace / AUDIT_LATEST_REL
    append_jsonl(audit_log, record)
    audit_latest.write_text(json.dumps(record, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "PASS",
                "auditLog": str(AUDIT_LOG_REL),
                "latestAudit": str(AUDIT_LATEST_REL),
                "primaryFamily": frame.primary_family,
                "contextSlices": list(frame.context_slices),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
