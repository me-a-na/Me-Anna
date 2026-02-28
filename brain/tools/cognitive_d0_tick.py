#!/usr/bin/env python3
"""D0 cognitive shadow tick (schema + no-op writer cycle)."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Cognitive loop D0 shadow tick")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--state-dir", default=r"brain\_state\body")
    parser.add_argument("--core-file", default="cognitive-core.json")
    parser.add_argument("--loops-file", default="cognitive-open-loops.json")
    parser.add_argument("--feedback-log", default="cognitive-feedback.jsonl")
    parser.add_argument("--stream-log", default="cognitive-stream.jsonl")
    parser.add_argument("--latest-md", default="cognitive-latest.md")
    parser.add_argument("--source", default="cognitive-d0-shadow")
    parser.add_argument("--stage", default="D0")
    parser.add_argument("--mode", default="shadow")
    return parser.parse_args()


def resolve_path(base: Path, raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else (base / path)


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default
    return data


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def ensure_jsonl(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")


def load_status(path: Path) -> str:
    data = load_json(path, default={})
    if isinstance(data, dict):
        status = str(data.get("status") or "").strip().upper()
        if status:
            return status
    return "UNKNOWN"


def find_latest_report_status(reports_dir: Path, pattern: str) -> str:
    if not reports_dir.exists():
        return "UNKNOWN"
    files = sorted(reports_dir.glob(pattern), key=lambda p: p.stat().st_mtime)
    if not files:
        return "UNKNOWN"
    data = load_json(files[-1], default={})
    if isinstance(data, dict):
        status = str(data.get("status") or "").strip().upper()
        if status:
            return status
    return "UNKNOWN"


def seed_open_loops(ts: str) -> list[dict[str, Any]]:
    return [
        {
            "id": "cognitive-d1-passive-thought-stream",
            "title": "Enable passive thought stream from telemetry",
            "status": "open",
            "priority": 85,
            "createdAt": ts,
            "updatedAt": ts,
        },
        {
            "id": "cognitive-d2-advisory-reranker",
            "title": "Add advisory priority reranker",
            "status": "open",
            "priority": 75,
            "createdAt": ts,
            "updatedAt": ts,
        },
        {
            "id": "cognitive-d3-bounded-micro-action",
            "title": "Enable one bounded low-risk action per cycle",
            "status": "open",
            "priority": 65,
            "createdAt": ts,
            "updatedAt": ts,
        },
        {
            "id": "cognitive-d4-adaptive-cadence",
            "title": "Adaptive cadence + long-horizon closure",
            "status": "open",
            "priority": 55,
            "createdAt": ts,
            "updatedAt": ts,
        },
    ]


def pressure_signals(signals: dict[str, str], open_loop_count: int) -> dict[str, int]:
    pass_like = {"PASS", "OK"}

    done_done_ok = signals.get("doneDone") in pass_like
    hardening_ok = signals.get("hardening") in pass_like
    sqlite_ok = signals.get("sqliteIntegrity") in pass_like
    continuity_ok = signals.get("continuity") in pass_like

    stable = done_done_ok and hardening_ok and sqlite_ok and continuity_ok

    goal_pressure = 25 if done_done_ok else 70
    stability_pressure = 20 if stable else 75
    uncertainty_pressure = 20 if "UNKNOWN" not in signals.values() else 45
    debt_pressure = min(100, 20 + open_loop_count * 10)
    trust_pressure = 25 if stable else 65

    return {
        "goalPressure": int(goal_pressure),
        "stabilityPressure": int(stability_pressure),
        "uncertaintyPressure": int(uncertainty_pressure),
        "debtPressure": int(debt_pressure),
        "trustPressure": int(trust_pressure),
    }


def render_latest_md(core: dict[str, Any], loops: dict[str, Any], stream_entry: dict[str, Any], paths: dict[str, str]) -> str:
    pressures = core.get("pressures") if isinstance(core.get("pressures"), dict) else {}
    open_loops = loops.get("openLoops") if isinstance(loops.get("openLoops"), list) else []

    lines: list[str] = []
    lines.append(f"# Cognitive Latest ({core.get('updatedAt')})")
    lines.append("")
    lines.append(f"- Stage: **{core.get('stage', 'D0')}**")
    lines.append(f"- Mode: **{core.get('mode', 'shadow')}**")
    lines.append(f"- Cycle count: `{core.get('cycle', {}).get('count', 0)}`")
    lines.append(f"- Next micro-intent: `{core.get('nextMicroIntent', '')}`")
    lines.append("")
    lines.append("## Pressures")
    lines.append("")
    for key in ("goalPressure", "stabilityPressure", "uncertaintyPressure", "debtPressure", "trustPressure"):
        lines.append(f"- {key}: `{pressures.get(key, 0)}`")
    lines.append("")
    lines.append("## Signals")
    lines.append("")
    signals = core.get("signals") if isinstance(core.get("signals"), dict) else {}
    for key in ("doneDone", "continuity", "hardening", "sqliteIntegrity"):
        lines.append(f"- {key}: `{signals.get(key, 'UNKNOWN')}`")
    lines.append("")
    lines.append("## Open loops")
    lines.append("")
    for item in open_loops[:8]:
        if isinstance(item, dict):
            lines.append(f"- [{item.get('status', 'open')}] {item.get('id', 'loop')} — {item.get('title', '')}")
    if not open_loops:
        lines.append("- none")
    lines.append("")
    lines.append("## Latest stream entry")
    lines.append("")
    lines.append(f"- ts: `{stream_entry.get('ts')}`")
    lines.append(f"- summary: {stream_entry.get('summary', '')}")
    lines.append("")
    lines.append("## Paths")
    lines.append("")
    for key, value in paths.items():
        lines.append(f"- {key}: `{value}`")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    state_dir = resolve_path(workspace, args.state_dir).resolve()
    reports_dir = workspace / "brain" / "_state" / "reports"

    core_path = resolve_path(state_dir, args.core_file)
    loops_path = resolve_path(state_dir, args.loops_file)
    feedback_path = resolve_path(state_dir, args.feedback_log)
    stream_path = resolve_path(state_dir, args.stream_log)
    latest_md_path = resolve_path(state_dir, args.latest_md)

    ts = now_iso()

    done_done_status = load_status(workspace / "brain" / "_state" / "learning" / "done-done" / "latest.json")
    continuity_status = find_latest_report_status(reports_dir, "continuity-stage-gate-*.json")
    hardening_status = find_latest_report_status(reports_dir, "body-v1-hardening-report-*.json")
    sqlite_status = find_latest_report_status(reports_dir, "sqlite-integrity-check-*.json")

    signals = {
        "doneDone": done_done_status,
        "continuity": continuity_status,
        "hardening": hardening_status,
        "sqliteIntegrity": sqlite_status,
    }

    core = load_json(core_path, default={})
    if not isinstance(core, dict):
        core = {}

    loops = load_json(loops_path, default={})
    if not isinstance(loops, dict):
        loops = {}
    open_loops = loops.get("openLoops") if isinstance(loops.get("openLoops"), list) else []
    if not open_loops:
        open_loops = seed_open_loops(ts)

    cycle = core.get("cycle") if isinstance(core.get("cycle"), dict) else {}
    prev_count = int(cycle.get("count") or 0)

    pressures = pressure_signals(signals=signals, open_loop_count=len(open_loops))
    stable = all(signals.get(key) == "PASS" for key in ("doneDone", "continuity", "hardening", "sqliteIntegrity"))

    next_micro_intent = (
        "Maintain D0 shadow state freshness and prepare D1 passive telemetry stream wiring."
    )

    core.update(
        {
            "version": 1,
            "stage": str(args.stage),
            "mode": str(args.mode),
            "updatedAt": ts,
            "cycle": {
                "count": prev_count + 1,
                "lastCycleAt": ts,
                "lastStatus": "PASS" if stable else "WARN",
            },
            "pressures": pressures,
            "confidence": {
                "overall": 0.72 if stable else 0.58,
                "trend": "steady" if stable else "watch",
            },
            "riskBudget": {
                "mutationAllowance": "none",
                "notes": "D0 journaling-only cycle; no behavior influence.",
            },
            "signals": signals,
            "nextMicroIntent": next_micro_intent,
        }
    )

    loops["version"] = 1
    loops["updatedAt"] = ts
    loops["openLoops"] = open_loops

    stream_entry = {
        "ts": ts,
        "stage": str(args.stage),
        "mode": str(args.mode),
        "source": str(args.source),
        "summary": (
            f"D0 shadow tick: done_done={signals['doneDone']}, continuity={signals['continuity']}, "
            f"hardening={signals['hardening']}, sqlite={signals['sqliteIntegrity']}"
        ),
        "pressures": pressures,
        "nextMicroIntent": next_micro_intent,
        "mutationAllowed": False,
    }

    feedback_entry = {
        "ts": ts,
        "stage": str(args.stage),
        "source": str(args.source),
        "predicted": {"stability": "hold"},
        "observed": {"stability": "hold" if stable else "stress"},
        "delta": "neutral" if stable else "regress",
        "note": "D0 shadow feedback entry (no-op influence).",
    }

    write_json(core_path, core)
    write_json(loops_path, loops)
    ensure_jsonl(feedback_path)
    ensure_jsonl(stream_path)
    append_jsonl(stream_path, stream_entry)
    append_jsonl(feedback_path, feedback_entry)

    latest_md = render_latest_md(
        core=core,
        loops=loops,
        stream_entry=stream_entry,
        paths={
            "core": str(core_path),
            "openLoops": str(loops_path),
            "feedback": str(feedback_path),
            "stream": str(stream_path),
            "latest": str(latest_md_path),
        },
    )
    latest_md_path.parent.mkdir(parents=True, exist_ok=True)
    latest_md_path.write_text(latest_md, encoding="utf-8")

    payload = {
        "status": "PASS",
        "stage": str(args.stage),
        "mode": str(args.mode),
        "cycleCount": core.get("cycle", {}).get("count", 0),
        "signals": signals,
        "paths": {
            "core": str(core_path),
            "openLoops": str(loops_path),
            "feedback": str(feedback_path),
            "stream": str(stream_path),
            "latest": str(latest_md_path),
        },
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
