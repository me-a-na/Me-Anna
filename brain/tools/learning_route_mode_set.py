#!/usr/bin/env python3
"""Set fastpath router mode (shadow/active) with optional PASS guard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import as_text, load_json, now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Set learning router mode")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--mode", choices=["shadow", "active"], required=True)
    parser.add_argument("--reason", default="operator_set_mode")
    parser.add_argument("--state", default="brain/_state/learning/router-state.json")
    parser.add_argument("--registry", default="brain/_state/learning/registry.json")
    parser.add_argument("--router-eval", default="brain/_state/learning/router-eval/latest.json")
    parser.add_argument("--require-pass-for-active", action="store_true")
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    state_path = resolve_path(workspace, args.state)
    registry_path = resolve_path(workspace, args.registry)
    router_eval_path = resolve_path(workspace, args.router_eval)

    registry = load_json(registry_path, default={})
    active_candidate_id = as_text(registry.get("activeCandidateId") if isinstance(registry, dict) else "").strip()

    router_eval = load_json(router_eval_path, default={})
    if args.mode == "active" and args.require_pass_for_active:
        status = as_text(router_eval.get("status") if isinstance(router_eval, dict) else "")
        recommendation = as_text(router_eval.get("recommendation") if isinstance(router_eval, dict) else "")
        if status != "PASS" or recommendation != "activate_fastpath":
            print(
                json.dumps(
                    {
                        "status": "ERROR",
                        "error": "router eval not PASS/activate_fastpath",
                        "routerEval": str(router_eval_path),
                        "routerEvalStatus": status,
                        "routerEvalRecommendation": recommendation,
                    },
                    ensure_ascii=True,
                )
            )
            return 2

    state = load_json(state_path, default={})
    if not isinstance(state, dict):
        state = {
            "version": 1,
            "mode": "shadow",
            "updatedAt": now_iso_utc(),
            "activeCandidateId": "",
            "history": [],
        }

    history = state.get("history") if isinstance(state.get("history"), list) else []
    now = now_iso_utc()
    previous_mode = as_text(state.get("mode") or "shadow")

    history.append(
        {
            "at": now,
            "from": previous_mode,
            "to": args.mode,
            "reason": as_text(args.reason),
            "activeCandidateId": active_candidate_id,
            "routerEval": str(router_eval_path),
        }
    )

    state.update(
        {
            "version": 1,
            "mode": args.mode,
            "updatedAt": now,
            "activeCandidateId": active_candidate_id,
            "history": history[-200:],
        }
    )

    write_json(state_path, state)

    print(
        json.dumps(
            {
                "status": "PASS",
                "statePath": str(state_path),
                "mode": args.mode,
                "previousMode": previous_mode,
                "activeCandidateId": active_candidate_id,
                "historyLength": len(state.get("history", [])),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
