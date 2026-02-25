#!/usr/bin/env python3
"""Evaluate final-frontier learning rollout gates from run logs and tuner state."""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
from datetime import datetime, timezone
from typing import Any


EXPECTED_STAGE = {
    "shadow": {
        "policyStage": "shadow",
        "minStageRatio": 0.9,
        "canaryRatio": (0.0, 0.0),
        "allowedVariants": {"control"},
    },
    "canary10": {
        "policyStage": "canary",
        "minStageRatio": 0.9,
        "canaryRatio": (0.03, 0.25),
        "allowedVariants": {"canary", "control"},
    },
    "canary50": {
        "policyStage": "canary",
        "minStageRatio": 0.9,
        "canaryRatio": (0.30, 0.70),
        "allowedVariants": {"canary", "control"},
    },
    "active100": {
        "policyStage": "active",
        "minStageRatio": 0.95,
        "canaryRatio": (1.0, 1.0),
        "allowedVariants": {"active"},
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Learning rollout gate report")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--expected-stage", choices=sorted(EXPECTED_STAGE.keys()), default="shadow")
    parser.add_argument("--min-runs", type=int, default=10)
    parser.add_argument("--max-runs", type=int, default=30)
    parser.add_argument(
        "--since",
        default="",
        help="Optional ISO timestamp; only rows at/after this time are considered",
    )
    parser.add_argument(
        "--until",
        default="",
        help="Optional ISO timestamp; only rows at/before this time are considered",
    )
    parser.add_argument("--max-net-diff", type=float, default=0.0001)
    parser.add_argument("--max-unmatched-rate", type=float, default=0.35)
    parser.add_argument("--max-flap-rate", type=float, default=0.35)
    parser.add_argument("--min-unique-prompts", type=int, default=6)
    parser.add_argument("--min-nonzero-event-runs", type=int, default=1)
    parser.add_argument("--include-soak", action="store_true")
    parser.add_argument("--require-journal", action="store_true")
    parser.add_argument("--require-hub-decay", action="store_true")
    parser.add_argument(
        "--skip-current-stage-check",
        action="store_true",
        help="Do not fail when policy-tuner.json current stage differs from expected stage",
    )
    return parser.parse_args()


def as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        out = float(value)
    except Exception:
        return default
    if out != out or out in (float("inf"), float("-inf")):
        return default
    return out


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def load_run_rows(workspace: pathlib.Path) -> list[dict[str, Any]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    rows: list[dict[str, Any]] = []
    for path in sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def load_journal_rows(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def load_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    if isinstance(data, dict):
        return data
    return {}


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2

    min_runs = max(1, int(args.min_runs))
    max_runs = max(min_runs, int(args.max_runs))

    policy_tuner_state = load_json(workspace / "brain" / "_state" / "policy-tuner.json")
    policy_tuner_stage = str(policy_tuner_state.get("stage") or "")
    policy_cutoff: datetime | None = parse_iso(args.since) if str(args.since).strip() else None
    policy_until: datetime | None = parse_iso(args.until) if str(args.until).strip() else None
    expected_operator_decision = f"operator-force-stage:{args.expected_stage}"
    if policy_cutoff is None and str(policy_tuner_state.get("lastDecision") or "") == expected_operator_decision:
        policy_cutoff = parse_iso(str(policy_tuner_state.get("lastDecisionAt") or ""))

    raw_rows = load_run_rows(workspace)
    filtered: list[dict[str, Any]] = []
    for row in raw_rows:
        row_at = parse_iso(str(row.get("at") or ""))
        if policy_cutoff and row_at and row_at < policy_cutoff:
            continue
        if policy_until and row_at and row_at > policy_until:
            continue
        actions = row.get("actions") or {}
        if as_int(actions.get("autoTuneCreditContractVersion"), 0) <= 0:
            continue
        prompt = str(row.get("promptPreview") or "")
        is_soak = "Reply only ok and use no tools." in prompt
        if is_soak and not args.include_soak:
            continue
        filtered.append(row)

    sample = filtered[-max_runs:]
    failures: list[str] = []

    if len(sample) < min_runs:
        failures.append(f"eligible runs {len(sample)} < min-runs {min_runs}")

    stage_counts: dict[str, int] = {}
    variant_counts: dict[str, int] = {}
    contract_versions: dict[str, int] = {}
    prompt_set: set[str] = set()
    session_set: set[str] = set()
    nonzero_event_runs = 0
    rollback_runs = 0
    unmatched_positive_runs = 0
    run_net_diffs: list[float] = []
    shadow_net_diffs: list[float] = []
    canary_net_diffs: list[float] = []
    control_net_diffs: list[float] = []
    flap_rates: list[float] = []
    transition_rates: list[float] = []
    hub_metric_rows = 0
    decay_field_rows = 0

    sample_start: datetime | None = None
    sample_end: datetime | None = None

    for row in sample:
        actions = row.get("actions") or {}
        recall = row.get("recall") or {}

        prompt = str(row.get("promptPreview") or "")
        if prompt:
            prompt_set.add(prompt)
        session_set.add(str(row.get("sessionKey") or ""))

        stage = str(actions.get("autoTuneStageAfter") or "unknown")
        variant = str(actions.get("autoTuneVariant") or "unknown")
        stage_counts[stage] = stage_counts.get(stage, 0) + 1
        variant_counts[variant] = variant_counts.get(variant, 0) + 1

        contract = as_int(actions.get("autoTuneCreditContractVersion"), 0)
        contract_versions[str(contract)] = contract_versions.get(str(contract), 0) + 1

        success_credit = as_float(actions.get("autoTuneSuccessCreditThisRun"), 0.0)
        inhibitory_credit = as_float(actions.get("autoTuneInhibitoryCreditThisRun"), 0.0)
        net_credit = as_float(actions.get("autoTuneNetCreditThisRun"), 0.0)
        run_net_diffs.append(abs((success_credit - inhibitory_credit) - net_credit))

        for bucket, store in (
            ("autoTuneShadow", shadow_net_diffs),
            ("autoTuneCanary", canary_net_diffs),
            ("autoTuneControl", control_net_diffs),
        ):
            bucket_success = as_float(actions.get(f"{bucket}SuccessCreditWindow"), 0.0)
            bucket_inhibitory = as_float(actions.get(f"{bucket}InhibitoryCreditWindow"), 0.0)
            bucket_net = as_float(actions.get(f"{bucket}NetCreditWindow"), 0.0)
            store.append(abs((bucket_success - bucket_inhibitory) - bucket_net))

        negative_events = as_int(actions.get("autoTuneNegativeEventsThisRun"), 0)
        success_events = as_int(actions.get("autoTuneSuccessEventsThisRun"), 0)
        unmatched = as_int(actions.get("autoTuneUnmatchedResultsThisRun"), 0)
        if negative_events > 0 or success_events > 0 or unmatched > 0:
            nonzero_event_runs += 1
        if unmatched > 0:
            unmatched_positive_runs += 1

        flap_rates.append(as_float(actions.get("autoTuneFlapRateThisRun"), 0.0))
        transition_rates.append(as_float(actions.get("autoTuneTransitionRateThisRun"), 0.0))
        if actions.get("autoTuneRollbackTriggered") is True:
            rollback_runs += 1

        if "structuralHubPenaltyAppliedAvg" in recall:
            hub_metric_rows += 1
        if all(
            key in recall
            for key in (
                "structuralShortHalfLifeDays",
                "structuralLongHalfLifeDays",
                "structuralDecayBlendLongWeight",
            )
        ):
            decay_field_rows += 1

        at = parse_iso(str(row.get("at") or ""))
        if at:
            if sample_start is None or at < sample_start:
                sample_start = at
            if sample_end is None or at > sample_end:
                sample_end = at

    run_count = len(sample)
    unmatched_rate = (unmatched_positive_runs / run_count) if run_count else 0.0
    flap_rate_avg = statistics.mean(flap_rates) if flap_rates else 0.0
    transition_rate_avg = statistics.mean(transition_rates) if transition_rates else 0.0

    run_net_diff_max = max(run_net_diffs) if run_net_diffs else 0.0
    shadow_net_diff_max = max(shadow_net_diffs) if shadow_net_diffs else 0.0
    canary_net_diff_max = max(canary_net_diffs) if canary_net_diffs else 0.0
    control_net_diff_max = max(control_net_diffs) if control_net_diffs else 0.0

    expected = EXPECTED_STAGE[args.expected_stage]
    expected_policy_stage = str(expected["policyStage"])
    stage_ratio = (stage_counts.get(expected_policy_stage, 0) / run_count) if run_count else 0.0
    min_stage_ratio = float(expected["minStageRatio"])
    if stage_ratio < min_stage_ratio:
        failures.append(
            f"stage ratio {stage_ratio:.3f} < {min_stage_ratio:.3f} for expected policy stage '{expected_policy_stage}'"
        )

    allowed_variants = set(expected["allowedVariants"])
    unexpected_variants = [name for name in variant_counts.keys() if name not in allowed_variants]
    if unexpected_variants:
        failures.append(f"unexpected variants for stage {args.expected_stage}: {sorted(unexpected_variants)}")

    canary_runs = variant_counts.get("canary", 0)
    control_runs = variant_counts.get("control", 0)
    active_runs = variant_counts.get("active", 0)
    canary_ratio = 1.0 if args.expected_stage == "active100" else 0.0
    if args.expected_stage in {"canary10", "canary50"}:
        canary_denom = canary_runs + control_runs
        if canary_denom <= 0:
            failures.append("canary stage has zero canary/control denominator")
            canary_ratio = 0.0
        else:
            canary_ratio = canary_runs / canary_denom
    elif args.expected_stage == "active100":
        if run_count > 0:
            canary_ratio = active_runs / run_count

    ratio_low, ratio_high = expected["canaryRatio"]
    if canary_ratio < float(ratio_low) or canary_ratio > float(ratio_high):
        failures.append(
            f"canary ratio {canary_ratio:.3f} outside expected [{float(ratio_low):.3f}, {float(ratio_high):.3f}]"
        )

    if len(prompt_set) < int(args.min_unique_prompts):
        failures.append(f"unique prompts {len(prompt_set)} < {int(args.min_unique_prompts)}")

    if nonzero_event_runs < int(args.min_nonzero_event_runs):
        failures.append(f"nonzero-event runs {nonzero_event_runs} < {int(args.min_nonzero_event_runs)}")

    if run_net_diff_max > float(args.max_net_diff):
        failures.append(f"run net diff max {run_net_diff_max:.6f} > {float(args.max_net_diff):.6f}")
    if shadow_net_diff_max > float(args.max_net_diff):
        failures.append(f"shadow window net diff max {shadow_net_diff_max:.6f} > {float(args.max_net_diff):.6f}")
    if canary_net_diff_max > float(args.max_net_diff):
        failures.append(f"canary window net diff max {canary_net_diff_max:.6f} > {float(args.max_net_diff):.6f}")
    if control_net_diff_max > float(args.max_net_diff):
        failures.append(f"control window net diff max {control_net_diff_max:.6f} > {float(args.max_net_diff):.6f}")

    if unmatched_rate > float(args.max_unmatched_rate):
        failures.append(f"unmatched run rate {unmatched_rate:.4f} > {float(args.max_unmatched_rate):.4f}")
    if flap_rate_avg > float(args.max_flap_rate):
        failures.append(f"flap rate avg {flap_rate_avg:.4f} > {float(args.max_flap_rate):.4f}")

    if not args.skip_current_stage_check and policy_tuner_stage and policy_tuner_stage != expected_policy_stage:
        failures.append(f"policy-tuner.json stage '{policy_tuner_stage}' != expected '{expected_policy_stage}'")

    journal_path = workspace / "brain" / "_state" / "policy-tuner-journal.jsonl"
    journal_rows = load_journal_rows(journal_path)
    journal_window_rows: list[dict[str, Any]] = []
    if sample_start and sample_end:
        for row in journal_rows:
            at = parse_iso(str(row.get("at") or ""))
            if not at:
                continue
            if sample_start <= at <= sample_end:
                journal_window_rows.append(row)

    if args.require_journal and len(journal_window_rows) == 0:
        failures.append("no policy-tuner journal rows in sample time window")

    journal_kinds: dict[str, int] = {}
    journal_credit_metric_rows = 0
    for row in journal_window_rows:
        kind = str(row.get("kind") or "unknown")
        journal_kinds[kind] = journal_kinds.get(kind, 0) + 1
        metrics = row.get("metrics") or {}
        if all(key in metrics for key in ("successCredit", "inhibitoryCredit", "netCredit")):
            journal_credit_metric_rows += 1

    if args.require_journal and journal_window_rows and journal_credit_metric_rows == 0:
        failures.append("journal rows present but none include success/inhibitory/net credit metrics")

    structural_graph_path = workspace / "brain" / "_state" / "structural-graph.json"
    structural_graph = load_json(structural_graph_path)
    edges_by_from = structural_graph.get("edgesByFrom") if isinstance(structural_graph, dict) else {}
    decay_band_edges = 0
    if isinstance(edges_by_from, dict):
        for targets in edges_by_from.values():
            if not isinstance(targets, dict):
                continue
            for edge in targets.values():
                if not isinstance(edge, dict):
                    continue
                if "shortWeight" in edge and "longWeight" in edge:
                    decay_band_edges += 1

    if args.require_hub_decay:
        if decay_band_edges <= 0:
            failures.append("structural graph has no edges with shortWeight/longWeight decay bands")
        if hub_metric_rows <= 0:
            failures.append("sample rows missing structural hub metrics")
        if decay_field_rows <= 0:
            failures.append("sample rows missing structural decay field telemetry")

    payload = {
        "status": "PASS" if not failures else "FAIL",
        "workspace": str(workspace),
        "expectedStage": args.expected_stage,
        "metrics": {
            "runCount": run_count,
            "stageCounts": stage_counts,
            "variantCounts": variant_counts,
            "stageRatio": round(stage_ratio, 4),
            "canaryRatio": round(canary_ratio, 4),
            "contractVersionCounts": contract_versions,
            "uniquePromptCount": len(prompt_set),
            "uniqueSessionCount": len(session_set),
            "nonzeroEventRuns": nonzero_event_runs,
            "rollbackRuns": rollback_runs,
            "unmatchedRunRate": round(unmatched_rate, 4),
            "flapRateAvg": round(flap_rate_avg, 4),
            "transitionRateAvg": round(transition_rate_avg, 4),
            "runNetDiffMax": round(run_net_diff_max, 6),
            "shadowNetDiffMax": round(shadow_net_diff_max, 6),
            "canaryNetDiffMax": round(canary_net_diff_max, 6),
            "controlNetDiffMax": round(control_net_diff_max, 6),
            "sampleStart": sample_start.isoformat() if sample_start else "",
            "sampleEnd": sample_end.isoformat() if sample_end else "",
        },
        "state": {
            "policyTunerStage": policy_tuner_stage,
            "policyTunerCanaryPercent": as_int(policy_tuner_state.get("canaryPercent"), 0),
            "policyCutoffApplied": policy_cutoff.isoformat() if policy_cutoff else "",
            "policyUntilApplied": policy_until.isoformat() if policy_until else "",
            "policyLastDecision": str(policy_tuner_state.get("lastDecision") or ""),
            "policyLastDecisionAt": str(policy_tuner_state.get("lastDecisionAt") or ""),
        },
        "journal": {
            "path": str(journal_path),
            "windowRows": len(journal_window_rows),
            "kinds": journal_kinds,
            "creditMetricRows": journal_credit_metric_rows,
        },
        "hubDecay": {
            "structuralGraphPath": str(structural_graph_path),
            "decayBandEdges": decay_band_edges,
            "hubMetricRows": hub_metric_rows,
            "decayFieldRows": decay_field_rows,
        },
        "failures": failures,
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
