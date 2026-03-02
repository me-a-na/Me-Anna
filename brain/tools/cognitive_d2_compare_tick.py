#!/usr/bin/env python3
"""D2 advisory comparison tick (advisory-only quality window)."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Cognitive D2 comparison tick")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--state-dir", default=r"brain\_state\body")
    parser.add_argument("--advisory-file", default="cognitive-advisory.json")
    parser.add_argument("--core-file", default="cognitive-core.json")
    parser.add_argument("--compare-log", default="cognitive-d2-compare.jsonl")
    parser.add_argument("--compare-state", default="cognitive-d2-compare-state.json")
    parser.add_argument("--latest-md", default="cognitive-d2-compare-latest.md")
    parser.add_argument("--window-samples", type=int, default=24)
    return parser.parse_args()


def resolve_path(base: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (base / path)


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def advisory_quality_score(
    nonforced: int,
    rollbacks: int,
    nonbenign_negatives: int,
    pass_count: int,
    benign_negatives: int = 0,
) -> int:
    score = 80
    score -= nonforced * 8
    score -= rollbacks * 12
    score -= nonbenign_negatives * 2
    score -= min(6, benign_negatives // 15)
    score += pass_count * 3
    if score < 0:
        return 0
    if score > 100:
        return 100
    return int(score)


def collect_current(advisory: dict[str, Any], core: dict[str, Any], ts: str) -> dict[str, Any]:
    signals = advisory.get("signals") if isinstance(advisory.get("signals"), dict) else {}
    telemetry = advisory.get("telemetry") if isinstance(advisory.get("telemetry"), dict) else {}
    ranked = advisory.get("rankedActions") if isinstance(advisory.get("rankedActions"), list) else []
    top = ranked[0] if ranked and isinstance(ranked[0], dict) else {}

    nonforced = as_int(telemetry.get("nonForcedFallbackCount"), 0)
    rollbacks = as_int(telemetry.get("rollbackCount"), 0)
    benign_negatives = as_int(telemetry.get("benignNegativeEventRuns"), 0)
    nonbenign_negatives = as_int(
        telemetry.get("nonBenignNegativeEventRuns"),
        as_int(telemetry.get("negativeEventRuns"), 0),
    )
    pass_count = sum(1 for key in ("doneDone", "continuity", "hardening", "sqliteIntegrity") if str(signals.get(key) or "").upper() == "PASS")

    return {
        "ts": ts,
        "advisoryUpdatedAt": str(advisory.get("updatedAt") or ""),
        "stage": str(core.get("stage") or advisory.get("stage") or "D2"),
        "mode": str(core.get("mode") or advisory.get("mode") or "shadow"),
        "mutationAllowance": str((core.get("riskBudget") or {}).get("mutationAllowance") if isinstance(core.get("riskBudget"), dict) else advisory.get("mutationAllowance") or "none"),
        "authority": str(advisory.get("authority") or "advisory_only"),
        "topActionId": str(top.get("id") or ""),
        "topActionKind": str(top.get("kind") or ""),
        "topActionScore": as_int(top.get("score"), 0),
        "passCount": pass_count,
        "signals": {
            "doneDone": str(signals.get("doneDone") or "UNKNOWN"),
            "continuity": str(signals.get("continuity") or "UNKNOWN"),
            "hardening": str(signals.get("hardening") or "UNKNOWN"),
            "sqliteIntegrity": str(signals.get("sqliteIntegrity") or "UNKNOWN"),
        },
        "telemetry": {
            "nonForcedFallbackCount": nonforced,
            "rollbackCount": rollbacks,
            "negativeEventRuns": nonbenign_negatives,
            "benignNegativeEventRuns": benign_negatives,
            "nonBenignNegativeEventRuns": nonbenign_negatives,
        },
        "qualityScore": advisory_quality_score(
            nonforced,
            rollbacks,
            nonbenign_negatives,
            pass_count,
            benign_negatives,
        ),
    }


def classify_delta(delta: int) -> str:
    if delta >= 3:
        return "improve"
    if delta <= -3:
        return "regress"
    return "neutral"


def render_latest(state: dict[str, Any], current: dict[str, Any], entry: dict[str, Any], log_path: Path) -> str:
    baseline = state.get("baseline") if isinstance(state.get("baseline"), dict) else {}
    lines: list[str] = []
    lines.append(f"# Cognitive D2 Advisory Comparison ({entry.get('ts')})")
    lines.append("")
    lines.append(f"- Sample: `{entry.get('sample')}`")
    lines.append(f"- Window target samples: `{state.get('windowSamples', 24)}`")
    lines.append(f"- Delta status: **{entry.get('deltaStatus', 'neutral').upper()}**")
    lines.append(f"- Quality delta vs baseline: `{entry.get('qualityDelta', 0)}`")
    lines.append("")
    lines.append("## Baseline")
    lines.append("")
    lines.append(f"- capturedAt: `{baseline.get('capturedAt', '')}`")
    lines.append(f"- qualityScore: `{baseline.get('qualityScore', 0)}`")
    lines.append(f"- topActionId: `{baseline.get('topActionId', '')}`")
    lines.append("")
    lines.append("## Current")
    lines.append("")
    lines.append(f"- qualityScore: `{current.get('qualityScore', 0)}`")
    lines.append(f"- topActionId: `{current.get('topActionId', '')}`")
    lines.append(f"- topActionKind: `{current.get('topActionKind', '')}`")
    lines.append(f"- passCount: `{current.get('passCount', 0)}`")
    t = current.get("telemetry") if isinstance(current.get("telemetry"), dict) else {}
    lines.append(f"- nonForcedFallbackCount: `{t.get('nonForcedFallbackCount', 0)}`")
    lines.append(f"- rollbackCount: `{t.get('rollbackCount', 0)}`")
    lines.append(f"- negativeEventRuns: `{t.get('negativeEventRuns', 0)}`")
    lines.append(f"- nonBenignNegativeEventRuns: `{t.get('nonBenignNegativeEventRuns', t.get('negativeEventRuns', 0))}`")
    lines.append(f"- benignNegativeEventRuns: `{t.get('benignNegativeEventRuns', 0)}`")
    lines.append("")
    lines.append("## Safety")
    lines.append("")
    lines.append(f"- mutationAllowance: `{current.get('mutationAllowance', 'none')}`")
    lines.append(f"- authority: `{current.get('authority', 'advisory_only')}`")
    lines.append("")
    lines.append(f"- logPath: `{log_path}`")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    state_dir = resolve_path(workspace, args.state_dir).resolve()

    advisory_path = resolve_path(state_dir, args.advisory_file)
    core_path = resolve_path(state_dir, args.core_file)
    compare_log_path = resolve_path(state_dir, args.compare_log)
    compare_state_path = resolve_path(state_dir, args.compare_state)
    latest_md_path = resolve_path(state_dir, args.latest_md)

    advisory = load_json(advisory_path, default={})
    core = load_json(core_path, default={})
    if not isinstance(advisory, dict):
        advisory = {}
    if not isinstance(core, dict):
        core = {}

    ts = now_iso()
    current = collect_current(advisory=advisory, core=core, ts=ts)

    state = load_json(compare_state_path, default={})
    if not isinstance(state, dict):
        state = {}

    baseline = state.get("baseline") if isinstance(state.get("baseline"), dict) else {}
    sample_count = as_int(state.get("sampleCount"), 0)

    if not baseline:
        baseline = {
            "capturedAt": ts,
            "qualityScore": as_int(current.get("qualityScore"), 0),
            "topActionId": str(current.get("topActionId") or ""),
            "telemetry": current.get("telemetry") if isinstance(current.get("telemetry"), dict) else {},
        }

    prev = state.get("last") if isinstance(state.get("last"), dict) else {}
    top_action_changed = bool(prev) and str(prev.get("topActionId") or "") != str(current.get("topActionId") or "")

    quality_delta = as_int(current.get("qualityScore"), 0) - as_int(baseline.get("qualityScore"), 0)
    delta_status = classify_delta(quality_delta)

    sample = sample_count + 1
    entry = {
        "ts": ts,
        "sample": sample,
        "deltaStatus": delta_status,
        "qualityDelta": quality_delta,
        "topActionChanged": top_action_changed,
        "current": current,
        "baseline": {
            "capturedAt": baseline.get("capturedAt"),
            "qualityScore": baseline.get("qualityScore"),
            "topActionId": baseline.get("topActionId"),
        },
    }

    append_jsonl(compare_log_path, entry)

    state_payload = {
        "version": 1,
        "updatedAt": ts,
        "windowSamples": int(args.window_samples),
        "sampleCount": sample,
        "baseline": baseline,
        "last": {
            "ts": ts,
            "topActionId": current.get("topActionId"),
            "qualityScore": current.get("qualityScore"),
            "deltaStatus": delta_status,
        },
    }
    write_json(compare_state_path, state_payload)

    latest_text = render_latest(state=state_payload, current=current, entry=entry, log_path=compare_log_path)
    latest_md_path.parent.mkdir(parents=True, exist_ok=True)
    latest_md_path.write_text(latest_text, encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "PASS",
                "sample": sample,
                "deltaStatus": delta_status,
                "qualityDelta": quality_delta,
                "topActionChanged": top_action_changed,
                "paths": {
                    "log": str(compare_log_path),
                    "state": str(compare_state_path),
                    "latest": str(latest_md_path),
                },
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
