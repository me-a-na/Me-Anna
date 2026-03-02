#!/usr/bin/env python3
"""Cognitive shadow tick (D0 schema + D1 passive telemetry stream)."""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Cognitive loop shadow tick")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--state-dir", default=r"brain\_state\body")
    parser.add_argument("--run-dir", default=r"brain\_state\runs")
    parser.add_argument("--telemetry-window", type=int, default=120)
    parser.add_argument("--core-file", default="cognitive-core.json")
    parser.add_argument("--loops-file", default="cognitive-open-loops.json")
    parser.add_argument("--feedback-log", default="cognitive-feedback.jsonl")
    parser.add_argument("--stream-log", default="cognitive-stream.jsonl")
    parser.add_argument("--advisory-file", default="cognitive-advisory.json")
    parser.add_argument("--latest-md", default="cognitive-latest.md")
    parser.add_argument("--source", default="cognitive-shadow")
    parser.add_argument("--stage", default="D1")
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


def as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    raw = str(value or "").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except Exception:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def load_recent_runs(run_dir: Path, window: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not run_dir.exists():
        return rows
    files = sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for path in files:
        rows.extend(load_jsonl(path))
    if window > 0 and len(rows) > window:
        rows = rows[-window:]
    return rows


def is_benign_mirror_parity_fallback(actions: dict[str, Any], fallback_reason: str) -> bool:
    reason_raw = str(fallback_reason or "").strip().lower()
    if not reason_raw:
        return False

    tokens = {part.strip() for part in reason_raw.split(",") if part.strip()}
    if not tokens:
        return False

    allowed_tokens = {"low_overlap", "high_run_count_drift", "missing_critical_lines"}
    if not tokens.issubset(allowed_tokens):
        return False

    read_mode = str(actions.get("continuityReadMode") or "").strip().lower()
    if read_mode != "json_fallback":
        return False

    if as_bool(actions.get("continuityReadForceFallback")):
        return False

    if not as_bool(actions.get("sqliteShadowContinuityParity")):
        return False

    return True


def telemetry_snapshot(rows: list[dict[str, Any]]) -> dict[str, Any]:
    fallback_reasons: dict[str, int] = {}
    nonforced_fallback_count = 0
    benign_fallback_count = 0
    rollback_count = 0
    negative_event_count = 0
    benign_negative_event_count = 0
    nonbenign_negative_event_count = 0
    cron_count = 0

    for row in rows:
        actions = row.get("actions") if isinstance(row.get("actions"), dict) else {}
        session_key = str(row.get("sessionKey") or "")
        if ":cron:" in session_key:
            cron_count += 1

        if as_bool(actions.get("autoTuneRollbackTriggered")):
            rollback_count += 1

        reason = str(actions.get("continuityReadFallbackReason") or "").strip()
        mode = str(actions.get("continuityReadMode") or "").strip().lower()
        benign_fallback = False

        if mode == "json_fallback" and reason and "forced_drill" not in reason:
            if is_benign_mirror_parity_fallback(actions, reason):
                benign_fallback = True
                benign_fallback_count += 1
            else:
                nonforced_fallback_count += 1
                fallback_reasons[reason] = fallback_reasons.get(reason, 0) + 1

        if as_int(actions.get("autoTuneNegativeEventsThisRun"), 0) > 0:
            negative_event_count += 1
            if benign_fallback:
                benign_negative_event_count += 1
            else:
                nonbenign_negative_event_count += 1

    dominant_reason = ""
    if fallback_reasons:
        dominant_reason = max(fallback_reasons.items(), key=lambda item: item[1])[0]

    return {
        "windowRuns": len(rows),
        "cronRuns": cron_count,
        "interactiveRuns": max(0, len(rows) - cron_count),
        "nonForcedFallbackCount": nonforced_fallback_count,
        "benignMirrorFallbackCount": benign_fallback_count,
        "rollbackCount": rollback_count,
        "negativeEventRuns": negative_event_count,
        "benignNegativeEventRuns": benign_negative_event_count,
        "nonBenignNegativeEventRuns": nonbenign_negative_event_count,
        "dominantFallbackReason": dominant_reason,
        "fallbackReasonCounts": fallback_reasons,
    }


def sqlite_health_status(workspace: Path) -> str:
    db_path = workspace / "brain" / "_state" / "brain.db"
    if not db_path.exists():
        return "UNKNOWN"

    try:
        conn = sqlite3.connect(str(db_path), timeout=3)
    except Exception:
        return "UNKNOWN"

    try:
        with conn:
            cur = conn.cursor()
            cur.execute("PRAGMA integrity_check;")
            integrity = str((cur.fetchone() or [""])[0]).strip().lower()
            cur.execute("PRAGMA quick_check;")
            quick = str((cur.fetchone() or [""])[0]).strip().lower()
    except Exception:
        return "UNKNOWN"

    return "PASS" if integrity == "ok" and quick == "ok" else "FAIL"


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


def pressure_signals(signals: dict[str, str], telemetry: dict[str, Any], open_loop_count: int) -> dict[str, int]:
    pass_like = {"PASS", "OK"}

    done_done_ok = signals.get("doneDone") in pass_like
    hardening_ok = signals.get("hardening") in pass_like
    sqlite_ok = signals.get("sqliteIntegrity") in pass_like
    continuity_ok = signals.get("continuity") in pass_like

    stable = done_done_ok and hardening_ok and sqlite_ok and continuity_ok

    nonforced = as_int(telemetry.get("nonForcedFallbackCount"), 0)
    rollbacks = as_int(telemetry.get("rollbackCount"), 0)
    nonbenign_negatives = as_int(
        telemetry.get("nonBenignNegativeEventRuns"),
        as_int(telemetry.get("negativeEventRuns"), 0),
    )
    benign_negatives = as_int(telemetry.get("benignNegativeEventRuns"), 0)

    goal_pressure = 25 if done_done_ok else 70
    stability_pressure = 20 if stable else 75
    negative_pressure = nonbenign_negatives * 2 + min(6, benign_negatives // 20)
    stability_pressure = min(100, stability_pressure + min(35, nonforced * 2 + rollbacks * 6 + negative_pressure))

    uncertainty_pressure = 20 if "UNKNOWN" not in signals.values() else 45
    uncertainty_pressure = min(100, uncertainty_pressure + min(20, nonforced + max(0, rollbacks - 1) * 3))

    debt_pressure = min(100, 20 + open_loop_count * 10 + min(20, nonforced))

    trust_pressure = 25 if stable else 65
    trust_pressure = min(100, trust_pressure + min(20, rollbacks * 5 + max(0, nonforced - 2)))

    return {
        "goalPressure": int(goal_pressure),
        "stabilityPressure": int(stability_pressure),
        "uncertaintyPressure": int(uncertainty_pressure),
        "debtPressure": int(debt_pressure),
        "trustPressure": int(trust_pressure),
    }


def advisory_ranked_actions(
    stage: str,
    signals: dict[str, str],
    telemetry: dict[str, Any],
    pressures: dict[str, int],
    open_loops: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    stage_upper = str(stage or "D0").strip().upper()
    done_done = str(signals.get("doneDone") or "UNKNOWN")
    continuity = str(signals.get("continuity") or "UNKNOWN")
    hardening = str(signals.get("hardening") or "UNKNOWN")
    sqlite = str(signals.get("sqliteIntegrity") or "UNKNOWN")

    nonforced = as_int(telemetry.get("nonForcedFallbackCount"), 0)
    rollbacks = as_int(telemetry.get("rollbackCount"), 0)
    negatives = as_int(
        telemetry.get("nonBenignNegativeEventRuns"),
        as_int(telemetry.get("negativeEventRuns"), 0),
    )
    benign_negatives = as_int(telemetry.get("benignNegativeEventRuns"), 0)
    dominant_reason = str(telemetry.get("dominantFallbackReason") or "none")

    loop_count = len(open_loops)
    stable = all(v == "PASS" for v in (done_done, continuity, hardening, sqlite))

    candidates: list[dict[str, Any]] = [
        {
            "id": "advisory-validate-continuity-window",
            "title": "Run continuity active gate window check",
            "reason": f"nonForcedFallbackCount={nonforced}, dominantFallbackReason={dominant_reason}",
            "score": 40 + min(50, nonforced * 20),
            "kind": "validation",
        },
        {
            "id": "advisory-review-negative-event-motifs",
            "title": "Review negative-event motif concentration",
            "reason": f"nonBenignNegativeEventRuns={negatives}, benignNegativeEventRuns={benign_negatives}",
            "score": 18 + min(42, negatives * 6) + min(6, benign_negatives // 30),
            "kind": "analysis",
        },
        {
            "id": "advisory-verify-hardening-and-integrity",
            "title": "Run hardening + sqlite integrity report refresh",
            "reason": f"hardening={hardening}, sqliteIntegrity={sqlite}",
            "score": 28 + (25 if hardening != "PASS" or sqlite != "PASS" else 0),
            "kind": "validation",
        },
        {
            "id": "advisory-close-top-open-loop",
            "title": "Progress highest-priority open loop",
            "reason": f"openLoopCount={loop_count}, debtPressure={as_int(pressures.get('debtPressure'), 0)}",
            "score": 25 + min(40, loop_count * 8),
            "kind": "planning",
        },
        {
            "id": "advisory-hold-shadow-no-mutation",
            "title": "Keep mutationAllowance=none and log D2 advisory delta",
            "reason": f"stage={stage_upper}, stability={'stable' if stable else 'watch'}",
            "score": 22 + (20 if not stable else 8),
            "kind": "safety",
        },
    ]

    if done_done != "PASS":
        candidates.append(
            {
                "id": "advisory-unblock-done-done",
                "title": "Investigate done-done readiness blockers",
                "reason": f"doneDone={done_done}",
                "score": 72,
                "kind": "blocker",
            }
        )

    if rollbacks > 0:
        candidates.append(
            {
                "id": "advisory-rollback-motif-analysis",
                "title": "Analyze rollback-trigger motif and containment",
                "reason": f"rollbackCount={rollbacks}",
                "score": 55 + min(35, rollbacks * 8),
                "kind": "analysis",
            }
        )

    ranked = sorted(candidates, key=lambda item: (-as_int(item.get("score"), 0), str(item.get("id") or "")))
    for idx, item in enumerate(ranked, start=1):
        item["rank"] = idx
    return ranked[:6]


def render_latest_md(
    core: dict[str, Any],
    loops: dict[str, Any],
    stream_entry: dict[str, Any],
    paths: dict[str, str],
    advisory_actions: list[dict[str, Any]],
) -> str:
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
    telemetry = core.get("telemetry") if isinstance(core.get("telemetry"), dict) else {}
    lines.append("")
    lines.append("## Telemetry")
    lines.append("")
    for key in (
        "windowRuns",
        "interactiveRuns",
        "cronRuns",
        "nonForcedFallbackCount",
        "benignMirrorFallbackCount",
        "rollbackCount",
        "negativeEventRuns",
        "benignNegativeEventRuns",
        "nonBenignNegativeEventRuns",
    ):
        lines.append(f"- {key}: `{telemetry.get(key, 0)}`")
    lines.append(f"- dominantFallbackReason: `{telemetry.get('dominantFallbackReason', '') or 'none'}`")
    lines.append("")
    lines.append("## Open loops")
    lines.append("")
    for item in open_loops[:8]:
        if isinstance(item, dict):
            lines.append(f"- [{item.get('status', 'open')}] {item.get('id', 'loop')} — {item.get('title', '')}")
    if not open_loops:
        lines.append("- none")
    lines.append("")
    lines.append("## Ranked advisory actions")
    lines.append("")
    if advisory_actions:
        for action in advisory_actions:
            lines.append(
                f"- {action.get('rank', '?')}. [{action.get('kind', 'advisory')}] {action.get('title', '')} "
                f"(score={action.get('score', 0)}) — {action.get('reason', '')}"
            )
    else:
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


def next_micro_intent(stage: str, signals: dict[str, str], telemetry: dict[str, Any]) -> str:
    stage_upper = str(stage or "D0").strip().upper()
    nonforced = as_int(telemetry.get("nonForcedFallbackCount"), 0)
    rollbacks = as_int(telemetry.get("rollbackCount"), 0)

    if stage_upper == "D0":
        return "Maintain D0 shadow state freshness and prepare D1 passive telemetry stream wiring."

    if signals.get("doneDone") != "PASS":
        return "Hold at shadow mode, track blocker motifs, and preserve rollback-first safety envelope."

    if nonforced > 0 or rollbacks > 0:
        return "Track repeated fallback motifs and prepare D2 advisory ranking inputs with no action authority."

    return "Continue passive telemetry stream and accumulate stable evidence window for D2 advisory reranker."


def stream_summary(stage: str, signals: dict[str, str], telemetry: dict[str, Any]) -> str:
    stage_upper = str(stage or "D0").strip().upper()
    done_done = signals.get("doneDone", "UNKNOWN")
    continuity = signals.get("continuity", "UNKNOWN")
    hardening = signals.get("hardening", "UNKNOWN")
    sqlite = signals.get("sqliteIntegrity", "UNKNOWN")

    if stage_upper == "D0":
        return (
            f"D0 shadow tick: done_done={done_done}, continuity={continuity}, "
            f"hardening={hardening}, sqlite={sqlite}"
        )

    return (
        f"{stage_upper} passive stream: done_done={done_done}, continuity={continuity}, hardening={hardening}, sqlite={sqlite}, "
        f"nonforced={as_int(telemetry.get('nonForcedFallbackCount'), 0)}, "
        f"benignFallback={as_int(telemetry.get('benignMirrorFallbackCount'), 0)}, "
        f"rollbacks={as_int(telemetry.get('rollbackCount'), 0)}, "
        f"negative={as_int(telemetry.get('negativeEventRuns'), 0)}, "
        f"negativeNonBenign={as_int(telemetry.get('nonBenignNegativeEventRuns'), 0)}, "
        f"negativeBenign={as_int(telemetry.get('benignNegativeEventRuns'), 0)}, "
        f"topReason={telemetry.get('dominantFallbackReason') or 'none'}"
    )


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    state_dir = resolve_path(workspace, args.state_dir).resolve()
    run_dir = resolve_path(workspace, args.run_dir).resolve()
    reports_dir = workspace / "brain" / "_state" / "reports"

    core_path = resolve_path(state_dir, args.core_file)
    loops_path = resolve_path(state_dir, args.loops_file)
    feedback_path = resolve_path(state_dir, args.feedback_log)
    stream_path = resolve_path(state_dir, args.stream_log)
    advisory_path = resolve_path(state_dir, args.advisory_file)
    latest_md_path = resolve_path(state_dir, args.latest_md)

    ts = now_iso()

    run_rows = load_recent_runs(run_dir=run_dir, window=int(args.telemetry_window))
    telemetry = telemetry_snapshot(run_rows)

    done_done_status = load_status(workspace / "brain" / "_state" / "learning" / "done-done" / "latest.json")
    hardening_status = find_latest_report_status(reports_dir, "body-v1-hardening-report-*.json")
    sqlite_status = sqlite_health_status(workspace)

    continuity_status = "PASS" if as_int(telemetry.get("nonForcedFallbackCount"), 0) == 0 else "WARN"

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

    stage_upper = str(args.stage or "D0").strip().upper()

    pressures = pressure_signals(signals=signals, telemetry=telemetry, open_loop_count=len(open_loops))
    stable = all(signals.get(key) == "PASS" for key in ("doneDone", "continuity", "hardening", "sqliteIntegrity"))

    advisory_actions = advisory_ranked_actions(
        stage=stage_upper,
        signals=signals,
        telemetry=telemetry,
        pressures=pressures,
        open_loops=[item for item in open_loops if isinstance(item, dict)],
    )

    micro_intent = next_micro_intent(stage=stage_upper, signals=signals, telemetry=telemetry)

    confidence_overall = 0.72 if stable else 0.58
    confidence_overall -= min(0.15, as_int(telemetry.get("nonForcedFallbackCount"), 0) * 0.01)
    confidence_overall = max(0.2, round(confidence_overall, 3))

    core.update(
        {
            "version": 1,
            "stage": stage_upper,
            "mode": str(args.mode),
            "updatedAt": ts,
            "cycle": {
                "count": prev_count + 1,
                "lastCycleAt": ts,
                "lastStatus": "PASS" if stable else "WARN",
            },
            "pressures": pressures,
            "confidence": {
                "overall": confidence_overall,
                "trend": "steady" if stable else "watch",
            },
            "riskBudget": {
                "mutationAllowance": "none",
                "notes": f"{stage_upper} passive/journaling cycle; no behavior influence.",
            },
            "signals": signals,
            "telemetry": telemetry,
            "nextMicroIntent": micro_intent,
        }
    )

    loops["version"] = 1
    loops["updatedAt"] = ts
    loops["openLoops"] = open_loops

    stream_entry = {
        "ts": ts,
        "stage": stage_upper,
        "mode": str(args.mode),
        "source": str(args.source),
        "summary": stream_summary(stage=stage_upper, signals=signals, telemetry=telemetry),
        "pressures": pressures,
        "telemetry": telemetry,
        "nextMicroIntent": micro_intent,
        "advisoryTop": [item.get("id") for item in advisory_actions[:3]],
        "mutationAllowed": False,
    }

    feedback_entry = {
        "ts": ts,
        "stage": stage_upper,
        "source": str(args.source),
        "predicted": {"stability": "hold"},
        "observed": {"stability": "hold" if stable else "stress"},
        "delta": "neutral" if stable else "regress",
        "note": f"{stage_upper} passive feedback entry (no-op influence).",
        "telemetry": {
            "nonForcedFallbackCount": as_int(telemetry.get("nonForcedFallbackCount"), 0),
            "rollbackCount": as_int(telemetry.get("rollbackCount"), 0),
            "negativeEventRuns": as_int(telemetry.get("negativeEventRuns"), 0),
            "benignNegativeEventRuns": as_int(telemetry.get("benignNegativeEventRuns"), 0),
            "nonBenignNegativeEventRuns": as_int(telemetry.get("nonBenignNegativeEventRuns"), 0),
        },
    }

    advisory_payload = {
        "version": 1,
        "updatedAt": ts,
        "stage": stage_upper,
        "mode": str(args.mode),
        "mutationAllowance": "none",
        "authority": "advisory_only",
        "signals": signals,
        "pressures": pressures,
        "telemetry": telemetry,
        "rankedActions": advisory_actions,
    }

    write_json(core_path, core)
    write_json(loops_path, loops)
    write_json(advisory_path, advisory_payload)
    ensure_jsonl(feedback_path)
    ensure_jsonl(stream_path)
    append_jsonl(stream_path, stream_entry)
    append_jsonl(feedback_path, feedback_entry)

    latest_md = render_latest_md(
        core=core,
        loops=loops,
        stream_entry=stream_entry,
        advisory_actions=advisory_actions,
        paths={
            "core": str(core_path),
            "openLoops": str(loops_path),
            "advisory": str(advisory_path),
            "feedback": str(feedback_path),
            "stream": str(stream_path),
            "latest": str(latest_md_path),
        },
    )
    latest_md_path.parent.mkdir(parents=True, exist_ok=True)
    latest_md_path.write_text(latest_md, encoding="utf-8")

    payload = {
        "status": "PASS",
        "stage": stage_upper,
        "mode": str(args.mode),
        "cycleCount": core.get("cycle", {}).get("count", 0),
        "signals": signals,
        "telemetry": telemetry,
        "paths": {
            "core": str(core_path),
            "openLoops": str(loops_path),
            "advisory": str(advisory_path),
            "feedback": str(feedback_path),
            "stream": str(stream_path),
            "latest": str(latest_md_path),
        },
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
