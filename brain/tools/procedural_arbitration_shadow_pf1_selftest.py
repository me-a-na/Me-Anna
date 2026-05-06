#!/usr/bin/env python3
"""PF-1 procedural arbitration shadow selftest."""

from __future__ import annotations

import pathlib
import shutil
import sqlite3
import tempfile

import me_anna_ctl_core
import me_anna_procedural_arbitration_shadow
import me_anna_procedural_schema_registry


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="pf1-procedural-arbitration-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    conn.row_factory = sqlite3.Row
    try:
        me_anna_procedural_schema_registry.refresh_registry_state(
            workspace,
            action_kinds=["long_silence_checkin", "timed_commitment", "bounded_followup"],
            due_task_classes=["deferred_live_turn_due_task", "directive_state_write_due_task"],
            consult_registry={
                "topLevelClasses": [
                    {"classKey": "self_identity", "summary": "Identity consult."},
                    {"classKey": "routine", "summary": "Routine."},
                ]
            },
        )
        fast_decision = me_anna_procedural_arbitration_shadow.classify_route_decision(
            workspace,
            route_result={
                "turnMode": "interactive_execute",
                "fastpathClass": "obvious_timed_outbound",
                "proceduralSchemaId": me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound"),
                "backvoiceRequirement": {"required": False},
                "routeFrame": {"primary_family": "awareness_self"},
            },
            authority_class="safe_prepare",
            turn_id="turn-pf1-fast",
            session_key="agent:main:test",
        )
        expect(str(fast_decision.get("wouldChoose") or "") == "fast_path", "PF-1 shadow should classify registered obvious timed outbound turns as fast_path candidates", failures)
        expect(str(fast_decision.get("reasonClass") or "") == "registered_fastpath_case", "PF-1 shadow should explain fast path choice by registered fastpath case", failures)

        deliberative_decision = me_anna_procedural_arbitration_shadow.classify_route_decision(
            workspace,
            route_result={
                "turnMode": "interactive_execute",
                "fastpathClass": "ordinary_consult:self_identity",
                "proceduralSchemaId": me_anna_procedural_schema_registry.fastpath_case_schema_id("ordinary_consult:self_identity"),
                "backvoiceRequirement": {"required": True},
                "routeFrame": {"primary_family": "awareness_self"},
            },
            authority_class="safe_prepare",
            turn_id="turn-pf1-deliberative",
            session_key="agent:main:test",
        )
        expect(str(deliberative_decision.get("wouldChoose") or "") == "deliberative", "PF-1 shadow should keep backvoice-required turns deliberative", failures)
        expect(str(deliberative_decision.get("reasonClass") or "") == "backvoice_required", "PF-1 shadow should explain deliberative choice by backvoice requirement", failures)

        shadow_state = me_anna_procedural_arbitration_shadow.record_decision(workspace, fast_decision)
        shadow_state = me_anna_procedural_arbitration_shadow.record_decision(workspace, deliberative_decision)
        expect(int(shadow_state.get("fastPathCandidateCount") or 0) >= 1, "PF-1 shadow state should count fast-path candidates", failures)
        expect(int(shadow_state.get("deliberativeCount") or 0) >= 1, "PF-1 shadow state should count deliberative decisions", failures)

        runtime = me_anna_ctl_core.apply_procedural_arbitration_shadow_runtime_state(
            me_anna_ctl_core.default_runtime_state(),
            shadow_state,
        )
        expect(bool(str(runtime.get("proceduralArbitrationShadowSummary") or "")), "runtime should expose procedural arbitration shadow summary", failures)

        review = me_anna_ctl_core.cmd_procedural_arbitration_shadow_review(
            type(
                "Args",
                (),
                {"workspace": str(workspace)},
            )()
        )
        expect(bool(str(review.get("proceduralArbitrationShadowSummary") or "")), "PF-1 review command should expose shadow summary", failures)
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: procedural_arbitration_shadow_pf1_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
