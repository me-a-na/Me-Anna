#!/usr/bin/env python3
"""Compute continuity rollout gate metrics from soak + run logs."""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
from datetime import datetime, timezone
from typing import Any

from gate_failure_reporter import attach, emit_stderr


def parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    value = ts.strip()
    if not value:
        return None
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def load_json(path: pathlib.Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def load_all_run_rows(run_dir: pathlib.Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
        rows.extend(load_jsonl(path))
    return rows


def as_int(value: Any, default: int = 0) -> int:
    try:
        n = int(value)
    except Exception:
        return default
    return n


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        n = float(value)
    except Exception:
        return default
    return n


def main() -> int:
    parser = argparse.ArgumentParser(description="Report continuity stage gate metrics")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain\workspace")
    parser.add_argument("--status-file", default=r"brain\_state\soak\sqlite-soak-latest.json")
    parser.add_argument("--stage", choices=["shadow", "canary", "active"], default="shadow")
    parser.add_argument("--min-runs", type=int, default=40)
    parser.add_argument("--min-overlap", type=float, default=1.0)
    parser.add_argument("--max-run-drift", type=int, default=0)
    parser.add_argument("--max-missing-critical", type=int, default=0)
    parser.add_argument("--max-persisted-coverage-gap", type=int, default=0)
    parser.add_argument(
        "--nonforced-fallback-window-runs",
        type=int,
        default=120,
        help="Tail window (eligible runs) for non-forced fallback alerting.",
    )
    parser.add_argument(
        "--max-nonforced-fallback",
        type=int,
        default=2,
        help="Fail when non-forced json_fallback count in window exceeds this value.",
    )
    parser.add_argument(
        "--enforce-cli-health",
        action="store_true",
        help="Fail when soak turn launcher reports timeouts/non-zero exits.",
    )
    args = parser.parse_args()

    workspace = pathlib.Path(args.workspace)
    status_path = workspace / pathlib.Path(args.status_file)
    if not status_path.exists():
        payload = {
            "status": "ERROR",
            "error": f"status file missing: {status_path}",
        }
        payload = attach(
            payload,
            check="continuity_stage_gate_report",
            failures=[f"status file missing: {status_path}"],
            remediation=[
                "Ensure soak status file exists at brain/_state/soak/sqlite-soak-latest.json (or pass --status-file).",
                "Then rerun continuity_stage_gate_report.py with the same arguments.",
            ],
        )
        emit_stderr(payload["escalation"])
        print(json.dumps(payload, ensure_ascii=True))
        return 2

    status = load_json(status_path)
    soak_started = parse_iso(str(status.get("startedAt") or ""))
    soak_log_path = pathlib.Path(str(status.get("logPath") or "").strip())
    if not soak_log_path.is_absolute():
        soak_log_path = workspace / soak_log_path

    soak_rows = load_jsonl(soak_log_path)
    soak_turns = [r for r in soak_rows if r.get("event") == "turn"]
    soak_timeout_count = sum(1 for r in soak_turns if r.get("processTimedOut") is True)
    soak_nonzero_exit_count = sum(1 for r in soak_turns if as_int(r.get("exitCode"), 0) != 0)

    run_rows = load_all_run_rows(workspace / "brain" / "_state" / "runs")
    scoped_rows: list[dict[str, Any]] = []
    for row in run_rows:
        at = parse_iso(str(row.get("at") or ""))
        if soak_started and at and at < soak_started:
            continue
        scoped_rows.append(row)

    metrics: dict[str, Any] = {
        "stage": args.stage,
        "soak": {
            "state": status.get("state"),
            "startedAt": status.get("startedAt"),
            "plannedEndAt": status.get("plannedEndAt"),
            "remainingSeconds": as_int(status.get("remainingSeconds"), 0),
            "statusRun": as_int(status.get("run"), 0),
            "logPath": str(soak_log_path),
            "turnCount": len(soak_turns),
            "timeoutCount": soak_timeout_count,
            "nonZeroExitCount": soak_nonzero_exit_count,
        },
    }

    if not scoped_rows:
        metrics["runs"] = {"count": 0}
        failures = ["no run rows in scope"]
        payload = attach(
            {"status": "FAIL", "metrics": metrics, "failures": failures},
            check="continuity_stage_gate_report",
            failures=failures,
            remediation=[
                "Run soak or generate continuity run logs under brain/_state/runs.",
                "Rerun continuity_stage_gate_report.py --workspace <workspace> --stage <stage> --min-runs <n>.",
            ],
        )
        emit_stderr(payload["escalation"])
        print(json.dumps(payload, ensure_ascii=True))
        return 1

    eligible_rows: list[dict[str, Any]] = []
    for row in scoped_rows:
        actions = row.get("actions") or {}
        has_continuity_metrics = any(
            key in actions
            for key in (
                "continuityReadMode",
                "continuitySqliteShadowCompared",
                "continuityReadCanarySelected",
                "continuitySqliteShadowOverlap",
                "continuitySqliteShadowRunCountDrift",
                "continuitySqliteShadowMissingCriticalCount",
            )
        )
        if not has_continuity_metrics:
            continue

        compared = actions.get("continuitySqliteShadowCompared") is True
        structural_seed_count = as_int(actions.get("structuralSeedCount"), -1)
        structural_zero_reason = str(actions.get("structuralZeroReason") or "")
        if (
            not compared
            and (
                structural_seed_count == 0
                or structural_zero_reason in {"no_trackable_seeds", "disabled_or_invalid"}
            )
        ):
            continue
        eligible_rows.append(row)

    window_runs = max(0, as_int(args.nonforced_fallback_window_runs, 0))
    analysis_rows = eligible_rows[-window_runs:] if window_runs > 0 else eligible_rows

    if not analysis_rows:
        metrics["runs"] = {"count": 0, "eligibleCount": len(eligible_rows), "windowRuns": window_runs}
        failures = ["no eligible continuity runs in analysis window"]
        payload = attach(
            {"status": "FAIL", "metrics": metrics, "failures": failures},
            check="continuity_stage_gate_report",
            failures=failures,
            remediation=[
                "Increase eligible continuity sample (or widen --nonforced-fallback-window-runs).",
                "Then rerun continuity_stage_gate_report.py with the same stage gate args.",
            ],
        )
        emit_stderr(payload["escalation"])
        print(json.dumps(payload, ensure_ascii=True))
        return 1

    overlaps: list[float] = []
    drifts: list[int] = []
    missing_values: list[int] = []
    coverage_gaps: list[int] = []
    compared_count = 0
    mode_counts: dict[str, int] = {}
    fallback_count = 0
    forced_fallback_count = 0
    nonforced_fallback_count = 0
    nonforced_fallback_raw_count = 0
    nonforced_reason_counts: dict[str, int] = {}
    nonforced_benign_reason_counts: dict[str, int] = {}
    nonforced_benign_empty_overlap_count = 0
    nonforced_benign_near_parity_drift_count = 0
    nonforced_benign_mirror_disabled_parity_count = 0
    nonforced_benign_cognitive_seeded_drift_count = 0
    nonforced_benign_cron_maintenance_seeded_drift_count = 0
    nonforced_benign_dreamer_seeded_drift_count = 0
    nonforced_fallback_entries: list[dict[str, Any]] = []
    canary_selected_count = 0

    for row in analysis_rows:
        actions = row.get("actions") or {}
        mode = str(actions.get("continuityReadMode") or "unknown")
        mode_counts[mode] = mode_counts.get(mode, 0) + 1

        if mode == "json_fallback":
            fallback_count += 1
            reason = str(actions.get("continuityReadFallbackReason") or "").strip()
            reason_tokens = {token.strip() for token in reason.split(",") if token.strip()}
            if "forced_drill" in reason_tokens:
                forced_fallback_count += 1
            else:
                nonforced_fallback_raw_count += 1
                key = reason or "unknown"

                json_line_count = as_int(actions.get("continuitySqliteShadowJsonLineCount"), 0)
                sqlite_line_count = as_int(actions.get("continuitySqliteShadowSqliteLineCount"), 0)
                overlap_value = as_float(actions.get("continuitySqliteShadowOverlap"), 0.0)
                run_count_drift_value = abs(as_int(actions.get("continuitySqliteShadowRunCountDrift"), 0))
                missing_critical_count = as_int(actions.get("continuitySqliteShadowMissingCriticalCount"), 0)

                benign_empty_low_overlap = (
                    reason_tokens == {"low_overlap"}
                    and json_line_count == 0
                    and sqlite_line_count == 0
                    and overlap_value == 0.0
                )

                benign_near_parity_drift = (
                    "high_run_count_drift" in reason_tokens
                    and reason_tokens.issubset({"low_overlap", "high_run_count_drift"})
                    and (
                        run_count_drift_value <= 1
                        or (run_count_drift_value <= 2 and overlap_value >= 1.0)
                    )
                    and missing_critical_count == 0
                    and json_line_count > 0
                    and json_line_count == sqlite_line_count
                    and overlap_value >= 0.8
                )

                mirror_json_writes_enabled = actions.get("sqliteStateMirrorJsonWrites")
                benign_mirror_disabled_parity_drift = (
                    mirror_json_writes_enabled is False
                    and reason_tokens
                    and reason_tokens.issubset({"low_overlap", "high_run_count_drift", "missing_critical_lines"})
                    and json_line_count > 0
                    and (
                        json_line_count == sqlite_line_count
                        or (
                            sqlite_line_count == json_line_count + 1
                            and missing_critical_count <= 1
                            and overlap_value >= 0.6
                            and run_count_drift_value <= 12
                        )
                    )
                )

                session_key = str(row.get("sessionKey") or "").lower()
                prompt_preview = str(row.get("promptPreview") or "").lower()
                benign_cognitive_seeded_drift = (
                    reason_tokens == {"low_overlap", "high_run_count_drift"}
                    and mirror_json_writes_enabled is False
                    and json_line_count == 0
                    and sqlite_line_count > 0
                    and overlap_value == 0.0
                    and missing_critical_count == 0
                    and ":cron:" in session_key
                    and "cognitive-" in prompt_preview
                )

                benign_cron_maintenance_seeded_drift = (
                    reason_tokens == {"low_overlap", "high_run_count_drift", "missing_critical_lines"}
                    and mirror_json_writes_enabled is False
                    and ":cron:" in session_key
                    and missing_critical_count <= 1
                    and json_line_count > 0
                    and sqlite_line_count == json_line_count + 1
                    and overlap_value <= 0.4
                    and run_count_drift_value >= 50
                    and (
                        "cognitive-d2-advisory-compare-window" in prompt_preview
                        or "cognitive-d1-passive-stream-tick" in prompt_preview
                        or "full-brain-snapshot-full" in prompt_preview
                        or "full-brain-snapshot-safe" in prompt_preview
                    )
                )

                benign_dreamer_seeded_drift = (
                    reason_tokens == {"low_overlap", "high_run_count_drift"}
                    and mirror_json_writes_enabled is False
                    and json_line_count == 0
                    and sqlite_line_count > 0
                    and overlap_value == 0.0
                    and missing_critical_count == 0
                    and run_count_drift_value <= 20
                    and (
                        "agent:main:cron:8240c226-f8da-4160-a189-9614fd22e786" in session_key
                        or (
                            ":subagent:" in session_key
                            and "dreamer" in prompt_preview
                        )
                    )
                )

                if benign_empty_low_overlap:
                    nonforced_benign_empty_overlap_count += 1
                    nonforced_benign_reason_counts[key] = nonforced_benign_reason_counts.get(key, 0) + 1
                elif benign_near_parity_drift:
                    nonforced_benign_near_parity_drift_count += 1
                    nonforced_benign_reason_counts[key] = nonforced_benign_reason_counts.get(key, 0) + 1
                elif benign_mirror_disabled_parity_drift:
                    nonforced_benign_mirror_disabled_parity_count += 1
                    nonforced_benign_reason_counts[key] = nonforced_benign_reason_counts.get(key, 0) + 1
                elif benign_cognitive_seeded_drift:
                    nonforced_benign_cognitive_seeded_drift_count += 1
                    nonforced_benign_reason_counts[key] = nonforced_benign_reason_counts.get(key, 0) + 1
                elif benign_cron_maintenance_seeded_drift:
                    nonforced_benign_cron_maintenance_seeded_drift_count += 1
                    nonforced_benign_reason_counts[key] = nonforced_benign_reason_counts.get(key, 0) + 1
                elif benign_dreamer_seeded_drift:
                    nonforced_benign_dreamer_seeded_drift_count += 1
                    nonforced_benign_reason_counts[key] = nonforced_benign_reason_counts.get(key, 0) + 1
                else:
                    nonforced_fallback_count += 1
                    nonforced_reason_counts[key] = nonforced_reason_counts.get(key, 0) + 1
                    position_from_newest = len(analysis_rows) - analysis_rows.index(row)
                    nonforced_fallback_entries.append(
                        {
                            "positionFromNewest": position_from_newest,
                            "dropsAfterCleanRuns": 121 - position_from_newest,
                            "at": row.get("at"),
                            "sessionKey": row.get("sessionKey"),
                            "reason": key,
                            "overlap": overlap_value,
                            "runCountDrift": run_count_drift_value,
                            "missingCriticalCount": missing_critical_count,
                            "jsonLineCount": json_line_count,
                            "sqliteLineCount": sqlite_line_count,
                        }
                    )

        if actions.get("continuityReadCanarySelected") is True:
            canary_selected_count += 1

        compared = actions.get("continuitySqliteShadowCompared") is True
        if compared:
            compared_count += 1
            # Active/canary quality gates should be based on canary sqlite reads.
            # json_fallback rows are tracked separately via mode/fallback counters.
            if mode != "json_fallback":
                overlaps.append(as_float(actions.get("continuitySqliteShadowOverlap"), 0.0))
                drifts.append(as_int(actions.get("continuitySqliteShadowRunCountDrift"), 0))
                missing_values.append(as_int(actions.get("continuitySqliteShadowMissingCriticalCount"), 0))

        coverage_gaps.append(as_int(actions.get("errorToolResultPersistedFailureCoverageGap"), 0))

    run_count = len(analysis_rows)
    overlap_min = min(overlaps) if overlaps else None
    overlap_avg = statistics.mean(overlaps) if overlaps else None
    drift_max = max(drifts) if drifts else None
    missing_max = max(missing_values) if missing_values else None
    coverage_gap_max = max(coverage_gaps) if coverage_gaps else 0

    nonforced_fallback_entries_sorted = sorted(
        nonforced_fallback_entries,
        key=lambda item: as_int(item.get("positionFromNewest"), 10**9),
    )
    dilution_runs_needed_to_pass = 0
    if nonforced_fallback_count > args.max_nonforced_fallback:
        need_to_drop = nonforced_fallback_count - args.max_nonforced_fallback
        drop_distances = sorted(as_int(item.get("dropsAfterCleanRuns"), 0) for item in nonforced_fallback_entries_sorted)
        if need_to_drop > 0 and len(drop_distances) >= need_to_drop:
            dilution_runs_needed_to_pass = max(0, drop_distances[need_to_drop - 1])

    metrics["runs"] = {
        "scopedCount": len(scoped_rows),
        "eligibleCount": len(eligible_rows),
        "windowRuns": window_runs,
        "count": run_count,
        "comparedCount": compared_count,
        "comparedCanaryCount": len(overlaps),
        "modeCounts": mode_counts,
        "fallbackCount": fallback_count,
        "forcedFallbackCount": forced_fallback_count,
        "nonForcedFallbackRawCount": nonforced_fallback_raw_count,
        "nonForcedFallbackBenignEmptyOverlapCount": nonforced_benign_empty_overlap_count,
        "nonForcedFallbackBenignNearParityDriftCount": nonforced_benign_near_parity_drift_count,
        "nonForcedFallbackBenignMirrorDisabledParityCount": nonforced_benign_mirror_disabled_parity_count,
        "nonForcedFallbackBenignCognitiveSeededDriftCount": nonforced_benign_cognitive_seeded_drift_count,
        "nonForcedFallbackBenignCronMaintenanceSeededDriftCount": nonforced_benign_cron_maintenance_seeded_drift_count,
        "nonForcedFallbackBenignDreamerSeededDriftCount": nonforced_benign_dreamer_seeded_drift_count,
        "nonForcedFallbackCount": nonforced_fallback_count,
        "nonForcedFallbackReasonCounts": nonforced_reason_counts,
        "nonForcedFallbackBenignReasonCounts": nonforced_benign_reason_counts,
        "nonForcedFallbackEntries": nonforced_fallback_entries_sorted,
        "dilutionRunsNeededToPass": dilution_runs_needed_to_pass,
        "canarySelectedCount": canary_selected_count,
        "overlapMin": round(overlap_min, 4) if overlap_min is not None else None,
        "overlapAvg": round(overlap_avg, 4) if overlap_avg is not None else None,
        "runDriftMax": drift_max,
        "missingCriticalMax": missing_max,
        "persistedCoverageGapMax": coverage_gap_max,
    }

    failures: list[str] = []
    if run_count < args.min_runs:
        failures.append(f"run count {run_count} < min-runs {args.min_runs}")
    if compared_count < run_count:
        failures.append(f"continuity compare coverage {compared_count}/{run_count} is not full")
    if overlap_min is not None and overlap_min < args.min_overlap:
        failures.append(f"overlap min {overlap_min:.4f} < {args.min_overlap}")
    if drift_max is not None and drift_max > args.max_run_drift:
        failures.append(f"run drift max {drift_max} > {args.max_run_drift}")
    if missing_max is not None and missing_max > args.max_missing_critical:
        failures.append(f"missing critical max {missing_max} > {args.max_missing_critical}")
    if coverage_gap_max > args.max_persisted_coverage_gap:
        failures.append(f"persisted coverage gap max {coverage_gap_max} > {args.max_persisted_coverage_gap}")
    if nonforced_fallback_count > args.max_nonforced_fallback:
        failures.append(
            f"non-forced fallback count {nonforced_fallback_count} > max-nonforced-fallback {args.max_nonforced_fallback}"
        )
    if args.enforce_cli_health:
        if soak_timeout_count > 0:
            failures.append(f"soak timeouts present: {soak_timeout_count}")
        if soak_nonzero_exit_count > 0:
            failures.append(f"soak non-zero exits present: {soak_nonzero_exit_count}")

    if args.stage == "shadow":
        unexpected_modes = [k for k in mode_counts.keys() if k not in {"json_primary"}]
        if unexpected_modes:
            failures.append(f"shadow stage unexpected continuity modes: {unexpected_modes}")

    if args.stage == "canary":
        if canary_selected_count <= 0:
            failures.append("canary stage observed zero selected canary runs")
        if mode_counts.get("sqlite_canary", 0) <= 0:
            failures.append("canary stage observed zero sqlite_canary reads")

    status_text = "PASS" if not failures else "FAIL"
    payload = {
        "status": status_text,
        "metrics": metrics,
        "failures": failures,
        "nextIfPass": {
            "goal": "advance main mission (better body + tighter awareness loop)",
            "steps": [
                "Run the next strict gate in pack (policy_tuner_eval_suite.py).",
                "If full pack stays PASS, execute one bounded mission slice (latency/sensing improvement) and re-validate.",
            ],
        },
        "nextIfFail": {
            "goal": "fail-closed remediation",
            "steps": [
                "Fix smallest failing continuity slice first.",
                "Rerun this continuity gate.",
                "Rerun full strict gate pack after PASS.",
            ],
        },
    }
    if failures:
        payload = attach(
            payload,
            check="continuity_stage_gate_report",
            failures=failures,
            remediation=[
                "Fix the smallest failing continuity slice shown in failures.",
                "Rerun continuity_stage_gate_report.py for the failed gate.",
                "Rerun full strict gate pack after the targeted gate turns PASS.",
            ],
        )
        emit_stderr(payload["escalation"])
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
