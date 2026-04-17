#!/usr/bin/env python3
"""Local replay harness for ingress understanding and referent/doctrine decisions."""

from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any

import me_anna_ctl_core as core


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Local ingress replay harness")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--fallback-only", action="store_true")
    return parser.parse_args()


def load_input(path: str) -> dict[str, Any]:
    payload = json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError("local ingress replay input must be an object")
    return payload


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    payload = load_input(args.input_json)
    prompt_text = core.coerce_text(payload.get("prompt_text"))
    runtime = payload.get("runtime") if isinstance(payload.get("runtime"), dict) else {}
    recent_turn_window = payload.get("recent_turn_window") if isinstance(payload.get("recent_turn_window"), list) else []
    candidate_anchors = payload.get("candidate_anchors") if isinstance(payload.get("candidate_anchors"), list) else []
    if args.fallback_only:
        import codex_ingress_understander_judge as ingress_judge
        import codex_operator_sovereignty_judge as sovereignty_judge
        import codex_recent_context_referent_judge as referent_judge

        ingress_input = core.build_ingress_understander_input(
            prompt_text,
            runtime,
            recent_turn_window=recent_turn_window,
            candidate_anchors=candidate_anchors,
        )
        ingress = ingress_judge.derive_fallback_understanding(ingress_input)
        referent_input = core.build_recent_context_referent_judge_input(
            prompt_text,
            runtime,
            recent_turn_window=recent_turn_window,
            candidate_anchors=candidate_anchors,
        )
        referent = referent_judge.derive_fallback_resolution(referent_input)
        sovereignty_input = core.build_operator_sovereignty_judge_input(
            prompt_text,
            {"acts": ingress.get("acts", [])},
            runtime,
            recent_turn_window=recent_turn_window,
            referent_resolution=referent,
        )
        sovereignty = sovereignty_judge.derive_fallback_contract(sovereignty_input)
    else:
        ingress = core.resolve_ingress_understanding(
            workspace,
            prompt_text,
            runtime,
            recent_turn_window=recent_turn_window,
            candidate_anchors=candidate_anchors,
        )
        referent = core.resolve_recent_context_referent_resolution(
            workspace,
            prompt_text,
            runtime,
            recent_turn_window=recent_turn_window,
            candidate_anchors=candidate_anchors,
        )
        sovereignty = core.resolve_operator_sovereignty_decision(
            workspace,
            prompt_text,
            ingress,
            runtime,
            recent_turn_window=recent_turn_window,
            referent_resolution=referent,
        )
    print(
        json.dumps(
            {
                "status": "PASS",
                "ingressUnderstanding": ingress,
                "recentContextReferentResolution": referent,
                "operatorSovereigntyDecision": sovereignty,
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
