#!/usr/bin/env python3
"""Generate done-done readiness report for fastpath learning runtime."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import as_text, load_json, now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Learning done-done readiness report")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--pipeline-report", default="brain/_state/learning/pipeline/latest.json")
    parser.add_argument("--gate-report", default="brain/_state/learning/gates/latest.json")
    parser.add_argument("--router-eval", default="brain/_state/learning/router-eval/latest.json")
    parser.add_argument("--router-state", default="brain/_state/learning/router-state.json")
    parser.add_argument("--registry", default="brain/_state/learning/registry.json")
    parser.add_argument("--out-dir", default="brain/_state/learning/done-done")
    parser.add_argument("--reports-dir", default="brain/_state/reports")
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def ok(flag: bool) -> str:
    return "PASS" if flag else "FAIL"


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    pipeline_path = resolve_path(workspace, args.pipeline_report)
    gate_path = resolve_path(workspace, args.gate_report)
    router_eval_path = resolve_path(workspace, args.router_eval)
    router_state_path = resolve_path(workspace, args.router_state)
    registry_path = resolve_path(workspace, args.registry)
    out_dir = resolve_path(workspace, args.out_dir)
    reports_dir = resolve_path(workspace, args.reports_dir)

    pipeline = load_json(pipeline_path, default={})
    gate = load_json(gate_path, default={})
    router_eval = load_json(router_eval_path, default={})
    router_state = load_json(router_state_path, default={})
    registry = load_json(registry_path, default={})

    checks: list[dict[str, Any]] = []

    checks.append(
        {
            "id": "a2z_pipeline_pass",
            "status": ok(as_text(pipeline.get("status") if isinstance(pipeline, dict) else "") == "PASS"),
            "detail": as_text(pipeline_path),
        }
    )
    checks.append(
        {
            "id": "gate_pass",
            "status": ok(as_text(gate.get("status") if isinstance(gate, dict) else "") == "PASS"),
            "detail": as_text(gate_path),
        }
    )
    checks.append(
        {
            "id": "active_candidate_present",
            "status": ok(bool(as_text(registry.get("activeCandidateId") if isinstance(registry, dict) else "").strip())),
            "detail": as_text(registry.get("activeCandidateId") if isinstance(registry, dict) else ""),
        }
    )
    checks.append(
        {
            "id": "router_shadow_eval_pass",
            "status": ok(as_text(router_eval.get("status") if isinstance(router_eval, dict) else "") == "PASS"),
            "detail": as_text(router_eval_path),
        }
    )
    checks.append(
        {
            "id": "router_mode_active",
            "status": ok(as_text(router_state.get("mode") if isinstance(router_state, dict) else "") == "active"),
            "detail": as_text(router_state.get("mode") if isinstance(router_state, dict) else "missing"),
        }
    )

    failures = [row["id"] for row in checks if row.get("status") != "PASS"]
    status = "PASS" if not failures else "FAIL"

    payload = {
        "generatedAt": now_iso_utc(),
        "status": status,
        "workspace": str(workspace),
        "checks": checks,
        "failures": failures,
        "inputs": {
            "pipeline": str(pipeline_path),
            "gate": str(gate_path),
            "routerEval": str(router_eval_path),
            "routerState": str(router_state_path),
            "registry": str(registry_path),
        },
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = now_iso_utc().replace(":", "-")
    latest_path = out_dir / "latest.json"
    batch_path = out_dir / f"learning-done-done-{stamp}.json"
    report_path = reports_dir / f"learning-done-done-{stamp}.json"
    write_json(latest_path, payload)
    write_json(batch_path, payload)
    write_json(report_path, payload)

    print(
        json.dumps(
            {
                "status": status,
                "failures": failures,
                "latestPath": str(latest_path),
                "reportPath": str(report_path),
            },
            ensure_ascii=True,
        )
    )
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
