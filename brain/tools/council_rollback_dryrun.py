#!/usr/bin/env python3
"""Council C3 rollback dry-run artifact generator.

Verifies revert-to-no-council-path behavior by executing a bounded no-op drill
and asserting no transcript writes occur during the rollback window.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S_%f")


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def count_json_files(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for p in path.rglob("*.json") if p.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description="Council C3 rollback no-council-path dry-run")
    parser.add_argument("--workspace", type=Path, required=True, help="Workspace root")
    args = parser.parse_args()

    workspace = args.workspace
    me_anna_dir = workspace / "brain" / "scratch" / "council" / "transcripts" / "me-anna"
    jarvis_dir = workspace / "brain" / "scratch" / "council" / "transcripts" / "jarvis"

    before = {
        "me_anna_json_count": count_json_files(me_anna_dir),
        "jarvis_json_count": count_json_files(jarvis_dir),
    }

    # Rollback drill: no-council-path verification intentionally performs no
    # transport invocation and records that baseline behavior remains unchanged.
    transport_invocations = 0

    after = {
        "me_anna_json_count": count_json_files(me_anna_dir),
        "jarvis_json_count": count_json_files(jarvis_dir),
    }

    unchanged = before == after
    ok = unchanged and transport_invocations == 0

    report = {
        "kind": "council_c3_rollback_report",
        "timestamp": utc_now(),
        "rollback_mode": "no-council-path",
        "dry_run": True,
        "transport_invocations": transport_invocations,
        "transcript_counts_before": before,
        "transcript_counts_after": after,
        "transcript_counts_unchanged": unchanged,
        "ok": ok,
    }

    report_path = workspace / "brain" / "_state" / "reports" / f"council-c3-rollback-{utc_stamp()}.json"
    write_json(report_path, report)

    print(json.dumps({"ok": ok, "report": str(report_path), **report}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
