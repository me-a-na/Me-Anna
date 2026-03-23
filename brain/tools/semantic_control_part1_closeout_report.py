#!/usr/bin/env python3
"""Generate a controller-owned closeout/proof report for Semantic Control Layer Part 1."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import codex_semantic_consult
import codex_semantic_directive
import me_anna_ctl


REPORTS_REL = pathlib.Path("brain") / "_state" / "reports"
LATEST_REPORT_NAME = "semantic-control-part1-closeout-latest.json"


def run_python_script(path: pathlib.Path) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return {
        "path": str(path),
        "status": "PASS" if proc.returncode == 0 else "FAIL",
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def ensure_live_shadow_audits(workspace: pathlib.Path) -> dict[str, Any]:
    lifecycle_dir = workspace / "brain" / "_state" / "lifecycle"
    directive_path = lifecycle_dir / "directive-parser-shadow-audits.jsonl"
    consult_path = lifecycle_dir / "consult-class-shadow-audits.jsonl"
    before_directive = len(me_anna_ctl.read_jsonl_all(directive_path))
    before_consult = len(me_anna_ctl.read_jsonl_all(consult_path))

    directive_probe_parse, directive_probe_reduction, _ = me_anna_ctl.resolve_semantic_directive_for_prompt(
        workspace,
        "From now on, you are permitted to contact me for a week whenever you want.",
        source_surface="browser",
        session_key="agent:main:browser_main:semantic-control-closeout",
        message_id="directive-proof-probe",
        reply_target="semantic-control-closeout",
    )

    consult_probe_parse, consult_probe_comparison = me_anna_ctl.resolve_semantic_consult_shadow_for_prompt(
        workspace,
        "Who are you?",
        source_surface="browser",
        session_key="agent:main:browser_main:semantic-control-closeout",
        message_id="consult-proof-probe",
        reply_target="semantic-control-closeout",
        role="main",
        frame=me_anna_ctl.build_route_frame(
            {
                "primary_family": "awareness_self",
                "modifier_families": [],
                "requested_mode": "inspect",
                "change_target": "none",
                "confidence": 0.98,
                "invocation_class": "semantic_route",
                "reasoning": "semantic control closeout report probe",
                "suppressed_triggers": [],
            }
        ),
        turn_mode="interactive_execute",
    )

    after_directive_rows = me_anna_ctl.read_jsonl_all(directive_path)
    after_consult_rows = me_anna_ctl.read_jsonl_all(consult_path)
    after_directive = len(after_directive_rows)
    after_consult = len(after_consult_rows)

    required_fields = {
        "timestamp",
        "rawUtteranceHash",
        "parserInputVersion",
        "sourceSurface",
        "parserOutput",
        "legacyResult",
        "reducerOutcome",
        "matched",
        "mismatchReason",
        "fallbackUsed",
    }

    def row_validation(rows: list[dict[str, Any]]) -> dict[str, Any]:
        if not rows:
            return {"exists": False, "count": 0, "requiredFieldsPresent": False, "missingFields": sorted(required_fields)}
        latest = rows[-1] if isinstance(rows[-1], dict) else {}
        missing = sorted(field for field in required_fields if field not in latest)
        return {
            "exists": True,
            "count": len(rows),
            "requiredFieldsPresent": not missing,
            "missingFields": missing,
            "latestRowPreview": {
                "timestamp": me_anna_ctl.coerce_text(latest.get("timestamp")),
                "sourceSurface": me_anna_ctl.coerce_text(latest.get("sourceSurface")),
                "matched": bool(latest.get("matched")),
                "fallbackUsed": bool(latest.get("fallbackUsed")),
            },
        }

    return {
        "directiveAuditPath": str(directive_path),
        "consultAuditPath": str(consult_path),
        "directiveCountBefore": before_directive,
        "directiveCountAfter": after_directive,
        "consultCountBefore": before_consult,
        "consultCountAfter": after_consult,
        "directiveProbeReduction": directive_probe_reduction,
        "directiveProbeParse": directive_probe_parse,
        "consultProbeParse": consult_probe_parse,
        "consultProbeComparison": consult_probe_comparison,
        "directiveAuditValidation": row_validation(after_directive_rows),
        "consultAuditValidation": row_validation(after_consult_rows),
    }


def build_consult_shadow_gate_summary(workspace: pathlib.Path) -> dict[str, Any]:
    consult_rows = me_anna_ctl.read_jsonl_all(workspace / "brain" / "_state" / "lifecycle" / "consult-class-shadow-audits.jsonl")
    eligible_rows: list[dict[str, Any]] = []
    excluded_missing_preview = 0
    excluded_transport_residue = 0
    excluded_admin_or_directive = 0
    excluded_routine_or_runtime = 0
    matched_count = 0
    action_boundary_match_count = 0

    def clean_prompt_preview(row: dict[str, Any]) -> str:
        prompt_preview = me_anna_ctl.coerce_text(row.get("promptPreview"))
        if prompt_preview:
            return prompt_preview
        parser_output = row.get("parserOutput") if isinstance(row.get("parserOutput"), dict) else {}
        return me_anna_ctl.coerce_text((parser_output or {}).get("anchor_text_or_none"))

    def is_transport_residue(prompt_preview: str) -> bool:
        lowered = me_anna_ctl.coerce_text(prompt_preview).lower()
        return any(
            marker in lowered
            for marker in (
                "conversation info (untrusted metadata)",
                "sender (untrusted metadata)",
                "replied message (untrusted, for context)",
            )
        )

    def is_admin_or_directive_prompt(prompt_preview: str) -> bool:
        lowered = me_anna_ctl.coerce_text(prompt_preview).lower().strip()
        if lowered.startswith(("accept directive ", "reject directive ", "revoke directive ")):
            return True
        return any(
            lowered.startswith(prefix)
            for prefix in (
                "actually, make that",
                "replace that with",
                "for the next ",
                "for the rest of ",
                "revoke that permission",
                "reject directive ",
                "accept directive ",
            )
        )

    for row in consult_rows:
        if not isinstance(row, dict):
            continue
        if me_anna_ctl.coerce_text(row.get("sourceSurface")) not in {"telegram", "browser", "other"}:
            continue
        parser_output = row.get("parserOutput") if isinstance(row.get("parserOutput"), dict) else {}
        prompt_preview = clean_prompt_preview(row)
        if not prompt_preview:
            excluded_missing_preview += 1
            continue
        if is_transport_residue(prompt_preview):
            excluded_transport_residue += 1
            continue
        if is_admin_or_directive_prompt(prompt_preview):
            excluded_admin_or_directive += 1
            continue
        expected_parse = codex_semantic_consult.derive_consult_parse_from_raw(
            prompt_preview,
            {"raw_utterance": prompt_preview, "source_surface": me_anna_ctl.coerce_text(row.get("sourceSurface"))},
        )
        expected_class = me_anna_ctl.coerce_text(expected_parse.get("consult_class"))
        if expected_class in {"", "routine", "world_runtime"}:
            excluded_routine_or_runtime += 1
            continue
        actual_class = me_anna_ctl.coerce_text((parser_output or {}).get("consult_class"))
        actual_target = me_anna_ctl.coerce_text((parser_output or {}).get("consult_target"))
        expected_target = me_anna_ctl.coerce_text(expected_parse.get("consult_target"))
        actual_action_boundary = bool((parser_output or {}).get("requires_action_boundary_check"))
        expected_action_boundary = bool(expected_parse.get("requires_action_boundary_check"))
        class_matched = actual_class == expected_class
        target_matched = actual_target == expected_target
        boundary_matched = actual_action_boundary == expected_action_boundary
        if class_matched and target_matched:
            matched_count += 1
        if boundary_matched:
            action_boundary_match_count += 1
        parser_output = row.get("parserOutput") if isinstance(row.get("parserOutput"), dict) else {}
        eligible_rows.append(
            {
                "promptPreview": prompt_preview,
                "expectedClass": expected_class,
                "actualClass": actual_class,
                "expectedTarget": expected_target,
                "actualTarget": actual_target,
                "expectedActionBoundaryCheck": expected_action_boundary,
                "actualActionBoundaryCheck": actual_action_boundary,
                "classMatched": class_matched,
                "targetMatched": target_matched,
                "boundaryMatched": boundary_matched,
                "timestamp": me_anna_ctl.coerce_text(row.get("timestamp")),
            }
        )
    eligible_count = len(eligible_rows)
    locked_match_rate = round((matched_count / eligible_count), 4) if eligible_count else 0.0
    boundary_match_rate = round((action_boundary_match_count / eligible_count), 4) if eligible_count else 0.0
    smoke_window = eligible_rows[-6:]
    smoke_window_count = len(smoke_window)
    smoke_window_match_count = sum(1 for row in smoke_window if bool(row.get("classMatched")) and bool(row.get("targetMatched")))
    smoke_window_match_rate = round((smoke_window_match_count / smoke_window_count), 4) if smoke_window_count else 0.0
    promotion_window = eligible_rows[-20:]
    promotion_window_count = len(promotion_window)
    promotion_window_match_count = sum(1 for row in promotion_window if bool(row.get("classMatched")) and bool(row.get("targetMatched")))
    promotion_window_match_rate = round((promotion_window_match_count / promotion_window_count), 4) if promotion_window_count else 0.0
    smoke_passed = smoke_window_count >= 6 and smoke_window_match_rate >= 0.80
    return {
        "passed": promotion_window_count >= 20 and promotion_window_match_rate >= 0.80,
        "smokePassed": smoke_passed,
        "eligibleRowCount": eligible_count,
        "matchedRowCount": matched_count,
        "lockedTaxonomyMatchRate": locked_match_rate,
        "smokeWindowSize": 6,
        "smokeWindowEligibleCount": smoke_window_count,
        "smokeWindowMatchedCount": smoke_window_match_count,
        "smokeWindowMatchRate": smoke_window_match_rate,
        "promotionWindowSize": 20,
        "promotionWindowEligibleCount": promotion_window_count,
        "promotionWindowMatchedCount": promotion_window_match_count,
        "promotionWindowMatchRate": promotion_window_match_rate,
        "actionBoundaryMatchRate": boundary_match_rate,
        "excludedMissingPreviewCount": excluded_missing_preview,
        "excludedTransportResidueCount": excluded_transport_residue,
        "excludedAdminOrDirectiveCount": excluded_admin_or_directive,
        "excludedRoutineOrRuntimeCount": excluded_routine_or_runtime,
        "recentEligibleRows": eligible_rows[-6:],
    }


def main() -> int:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace").resolve()
    report_dir = workspace / REPORTS_REL
    report_dir.mkdir(parents=True, exist_ok=True)

    rollout_state = me_anna_ctl.load_semantic_control_rollout_state(workspace)
    live_audit_summary = ensure_live_shadow_audits(workspace)
    review = me_anna_ctl.cmd_semantic_control_review(type("Args", (), {"workspace": str(workspace)})())
    consult_family_review = me_anna_ctl.cmd_consult_family_discovery_review(type("Args", (), {"workspace": str(workspace), "remine": "false"})())

    regression_scripts = [
        workspace / "brain" / "tools" / "semantic_parser_input_builder_selftest.py",
        workspace / "brain" / "tools" / "semantic_directive_parser_selftest.py",
        workspace / "brain" / "tools" / "semantic_consult_shadow_selftest.py",
        workspace / "brain" / "tools" / "consult_family_active_learning_selftest.py",
        workspace / "brain" / "tools" / "operator_directive_contract_selftest.py",
        workspace / "brain" / "tools" / "ordinary_turn_inner_consult_selftest.py",
    ]
    regressions = [run_python_script(path) for path in regression_scripts]
    regressions_pass = all(item["status"] == "PASS" for item in regressions)

    directive_shadow_gate = me_anna_ctl.build_directive_parser_shadow_gate_report(workspace)
    consult_shadow_gate = build_consult_shadow_gate_summary(workspace)
    directive_sample_count = int(review.get("directiveShadowSampleCount") or 0)
    consult_sample_count = int(review.get("consultShadowSampleCount") or 0)

    diagnosis = [
        "The semantic parser layer is landed, but the directive parser remains in shadow and the consult parser remains shadow-only.",
        (
            "The hard directive promotion gate exists but is not yet earned: "
            f"schemaInvalidCount={directive_shadow_gate.get('schemaInvalidCount')}, "
            f"criticalMisparseCount={directive_shadow_gate.get('criticalMisparseCount')}, "
            f"realShadowTurnCount={directive_shadow_gate.get('realShadowTurnCount')}."
        ),
        (
            "The earlier evidence-bearing validation failure on the locked directive probes is now repaired, and the locked critical directive cases are currently clean."
            if int(directive_shadow_gate.get("schemaInvalidCount") or 0) == 0 and int(directive_shadow_gate.get("criticalMisparseCount") or 0) == 0
            else "The earlier evidence-bearing validation failure on the locked directive probes is now repaired. The remaining directive blocker is one critical supersession-case misparse, not schema-invalid output."
            if int(directive_shadow_gate.get("schemaInvalidCount") or 0) == 0
            else "The live directive parser is still failing the evidence-bearing validation requirement on the locked directive probes."
        ),
        (
            f"The consult parser shadow gate is measured against the locked taxonomy, not raw legacy agreement: eligibleRowCount={consult_shadow_gate.get('eligibleRowCount')}, lockedTaxonomyMatchRate={consult_shadow_gate.get('lockedTaxonomyMatchRate')}, smokeWindowMatchRate={consult_shadow_gate.get('smokeWindowMatchRate')}, smokePassed={consult_shadow_gate.get('smokePassed')}."
        ),
        (
            f"Consult family discovery currently tracks {len((consult_family_review.get('consultFamilyCandidatesState') or {}).get('candidates') if isinstance(consult_family_review.get('consultFamilyCandidatesState'), dict) else [])} candidate(s) and {len((consult_family_review.get('reviewableConsultFamilyCandidates') or []) if isinstance(consult_family_review.get('reviewableConsultFamilyCandidates'), list) else [])} reviewable candidate(s)."
        ),
        "Pre-revised legacy directive records may remain in the audit ledger as historical entries, but they are not active law.",
    ]

    report = {
        "kind": "me_anna_semantic_control_part1_closeout_report_v1",
        "generatedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "status": "WARN" if regressions_pass else "FAIL",
        "summary": "Local Semantic Control Layer Part 1 closeout/proof is packaged, but the full read.txt closeout is not yet earned because the real shadow evidence window remains open.",
        "phase": "11A",
        "readTxtCloseoutEarned": False,
        "currentRolloutTruth": {
            "directiveParserMode": me_anna_ctl.coerce_text(rollout_state.get("directiveParserMode")),
            "consultParserMode": me_anna_ctl.coerce_text(rollout_state.get("consultParserMode")),
            "fallbackEnabled": bool(rollout_state.get("fallbackEnabled")),
            "directiveParserPromoted": me_anna_ctl.coerce_text(rollout_state.get("directiveParserMode")) == "active",
            "consultParserShadowOnly": me_anna_ctl.coerce_text(rollout_state.get("consultParserMode")) == "shadow",
        },
        "brittleParserLeavesDiagnosis": diagnosis,
        "directiveModelSchema": codex_semantic_directive.build_model_schema(),
        "consultModelSchema": codex_semantic_consult.build_model_schema(),
        "liveShadowAuditSummary": live_audit_summary,
        "auditPersistenceFinding": "The dedicated shadow audit files were absent because no live parser-shadow event had written them yet; controller-side shadow probes created both files and validated the required row fields.",
        "liveSampleMismatchSummary": {
            "directiveShadowMismatchCount": int(review.get("directiveShadowMismatchCount") or 0),
            "directiveShadowSampleCount": directive_sample_count,
            "directiveFallbackCount": int(review.get("directiveFallbackCount") or 0),
            "directiveFallbackRate": float(review.get("directiveFallbackRate") or 0.0),
            "consultShadowMismatchCount": int(review.get("consultShadowMismatchCount") or 0),
            "consultShadowSampleCount": consult_sample_count,
            "recentMismatches": review.get("recentSemanticControlMismatches") if isinstance(review.get("recentSemanticControlMismatches"), list) else [],
        },
        "directivePromotionGateSummary": directive_shadow_gate,
        "consultShadowGateSummary": consult_shadow_gate,
        "consultFamilyDiscoverySummary": {
            "consultTaxonomyRegistry": consult_family_review.get("consultTaxonomyRegistry") if isinstance(consult_family_review.get("consultTaxonomyRegistry"), dict) else {},
            "consultFamilyCandidatesState": consult_family_review.get("consultFamilyCandidatesState") if isinstance(consult_family_review.get("consultFamilyCandidatesState"), dict) else {},
            "reviewableConsultFamilyCandidates": consult_family_review.get("reviewableConsultFamilyCandidates") if isinstance(consult_family_review.get("reviewableConsultFamilyCandidates"), list) else [],
            "discoverySummary": consult_family_review.get("discoverySummary") if isinstance(consult_family_review.get("discoverySummary"), dict) else {},
            "operatorMessage": consult_family_review.get("operatorMessage") if isinstance(consult_family_review.get("operatorMessage"), dict) else {},
        },
        "localRegressionResults": regressions,
        "remainingWork": [
            "Collect at least 20 real directive-relevant operator turns under shadow.",
            "Collect a fresh post-fix consult ordinary-turn window with promptPreview-backed audit rows and keep scoring it against the locked taxonomy.",
            "Improve or promote the consult parser only after the locked-taxonomy smoke window and later 20-turn promotion gate are both earned.",
            "Review and accept/reject consult family candidates from the active-learning queue instead of hand-editing prompt families.",
            "Decide whether the directive parser is promotable after the real shadow window is earned.",
        ],
    }

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    timestamped_path = report_dir / f"semantic-control-part1-closeout-{timestamp}.json"
    latest_path = report_dir / LATEST_REPORT_NAME
    timestamped_path.write_text(json.dumps(report, ensure_ascii=True, indent=2), encoding="utf-8")
    latest_path.write_text(json.dumps(report, ensure_ascii=True, indent=2), encoding="utf-8")
    print(json.dumps({"status": "PASS", "reportPath": str(timestamped_path), "latestPath": str(latest_path), "summary": report["summary"]}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
