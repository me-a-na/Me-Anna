#!/usr/bin/env python3
"""Compare fastpath (online candidate route) vs baseline deliberation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import as_text, load_json, now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Learning compare report")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--router-eval", default="brain/_state/learning/router-eval/latest.json")
    parser.add_argument("--out-dir", default="brain/_state/learning/compare")
    parser.add_argument("--reports-dir", default="brain/_state/reports")
    parser.add_argument("--min-precision-lift", type=float, default=0.04)
    parser.add_argument("--min-risk-drop", type=float, default=0.04)
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    router_eval_path = resolve_path(workspace, args.router_eval)
    out_dir = resolve_path(workspace, args.out_dir)
    reports_dir = resolve_path(workspace, args.reports_dir)

    router_eval = load_json(router_eval_path, default={})
    status = as_text(router_eval.get("status") if isinstance(router_eval, dict) else "")
    metrics = router_eval.get("metrics") if isinstance(router_eval, dict) else {}
    if not isinstance(metrics, dict):
        metrics = {}

    precision_lift = float(metrics.get("precisionLift", 0.0))
    risk_drop = float(metrics.get("riskDrop", 0.0))

    winner = "baseline-deliberation"
    reason = "router-eval-not-pass"
    if status == "PASS" and precision_lift >= float(args.min_precision_lift) and risk_drop >= float(args.min_risk_drop):
        winner = "fastpath-online-candidate"
        reason = "precision-and-risk-criteria-met"

    payload = {
        "generatedAt": now_iso_utc(),
        "status": "PASS",
        "winner": winner,
        "reason": reason,
        "thresholds": {
            "minPrecisionLift": float(args.min_precision_lift),
            "minRiskDrop": float(args.min_risk_drop),
        },
        "routerEval": {
            "path": str(router_eval_path),
            "status": status,
            "activeCandidateId": as_text(router_eval.get("activeCandidateId") if isinstance(router_eval, dict) else ""),
            "coverage": float(metrics.get("coverage", 0.0)),
            "baselineSuccessRate": float(metrics.get("baselineSuccessRate", 0.0)),
            "baselineRiskRate": float(metrics.get("baselineRiskRate", 0.0)),
            "fastpathPrecision": float(metrics.get("fastpathPrecision", 0.0)),
            "fastpathRiskRate": float(metrics.get("fastpathRiskRate", 0.0)),
            "precisionLift": precision_lift,
            "riskDrop": risk_drop,
        },
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = now_iso_utc().replace(":", "-")
    latest_path = out_dir / "latest.json"
    batch_path = out_dir / f"learning-compare-{stamp}.json"
    report_path = reports_dir / f"learning-compare-{stamp}.json"
    write_json(latest_path, payload)
    write_json(batch_path, payload)
    write_json(report_path, payload)

    print(
        json.dumps(
            {
                "status": "PASS",
                "winner": winner,
                "reason": reason,
                "latestPath": str(latest_path),
                "reportPath": str(report_path),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
