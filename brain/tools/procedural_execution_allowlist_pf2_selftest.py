#!/usr/bin/env python3
"""PF-2 procedural execution allowlist selftest."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import sqlite3
import tempfile

import me_anna_ctl_core
import me_anna_procedural_execution_allowlist
import me_anna_procedural_schema_registry


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="pf2-procedural-allowlist-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    conn.row_factory = sqlite3.Row
    original_parse_json_stdin = me_anna_ctl_core.parse_json_stdin
    try:
        me_anna_procedural_schema_registry.refresh_registry_state(
            workspace,
            action_kinds=["long_silence_checkin", "timed_commitment", "bounded_followup"],
            due_task_classes=["deferred_live_turn_due_task", "directive_state_write_due_task"],
            consult_registry={
                "topLevelClasses": [
                    {"classKey": "self_identity", "summary": "Identity consult."},
                    {"classKey": "operator_relationship", "summary": "Relationship consult."},
                ]
            },
        )

        refreshed = me_anna_procedural_execution_allowlist.refresh_state(workspace)
        expect(int(refreshed.get("enabledCount") or 0) == 2, "PF-2 allowlist should expose exactly two enabled entries in the default floor", failures)
        expect(int(refreshed.get("disabledCount") or 0) == 5, "PF-2 allowlist should expose exactly five disabled entries in the default floor", failures)
        expect(int(refreshed.get("invalidSchemaCount") or 0) == 0, "PF-2 allowlist should not treat default registry-backed entries as invalid", failures)

        timed_commitment = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.action_kind_schema_id("timed_commitment"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="awareness_self",
        )
        expect(bool(timed_commitment.get("allowed")), "PF-2 should allow structured timed commitment contracts in the safe executable floor", failures)
        expect(str(timed_commitment.get("reasonClass") or "") == "allowlisted", "PF-2 should explain timed commitment allowance as allowlisted", failures)

        stale_state = {
            "kind": "me_anna_procedural_execution_allowlist_state_v1",
            "available": True,
            "entries": [
                {
                    "schemaId": me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound"),
                    "schemaClass": "fastpath_case",
                    "enabled": True,
                    "executionClass": "controller_fastpath_commit",
                    "allowedAuthorities": ["safe_read", "safe_prepare"],
                    "excludedTurnModes": [],
                    "excludedPrimaryFamilies": [],
                    "requiresNoBackvoice": True,
                    "sourceRefs": [],
                    "summary": "stale retired fastpath entry",
                }
            ],
        }
        state_path = workspace / me_anna_procedural_execution_allowlist.STATE_REL
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(stale_state, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        timed_from_stale = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.action_kind_schema_id("timed_commitment"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="awareness_self",
        )
        expect(bool(timed_from_stale.get("allowed")), "PF-2 should refresh stale state when the requested timed commitment schema is missing", failures)
        obvious_from_refreshed_stale = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="awareness_self",
        )
        expect(not bool(obvious_from_refreshed_stale.get("allowed")), "PF-2 refresh should retire stale enabled obvious timed outbound state", failures)

        config_path = workspace / me_anna_procedural_execution_allowlist.CONFIG_REL
        state_path.write_text(json.dumps(stale_state, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        config_payload = me_anna_procedural_execution_allowlist.load_config(workspace)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(config_payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        future_mtime = state_path.stat().st_mtime + 5
        os.utime(config_path, (future_mtime, future_mtime))
        timed_from_newer_config = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.action_kind_schema_id("timed_commitment"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="awareness_self",
        )
        expect(bool(timed_from_newer_config.get("allowed")), "PF-2 should refresh persisted allowlist state when the config is newer", failures)

        obvious_timed_outbound = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="awareness_self",
        )
        expect(not bool(obvious_timed_outbound.get("allowed")), "PF-2 should keep obvious timed outbound fastpath outside the executable floor", failures)
        expect(str(obvious_timed_outbound.get("reasonClass") or "") == "disabled", "PF-2 should explain blocked obvious timed outbound fastpath execution as disabled", failures)

        obvious_timed_directive = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_directive"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="awareness_self",
        )
        expect(bool(obvious_timed_directive.get("allowed")), "PF-2 should allow obvious timed directive in the safe executable floor", failures)

        workbench_prepare = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.workbench_task_schema_id("openclaw_workbench_task_prepare"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="mutation_planning_coding",
        )
        expect(not bool(workbench_prepare.get("allowed")), "PF-2 should keep WB-002 workbench preparation disabled until sandbox/tool proof passes", failures)
        expect(str(workbench_prepare.get("reasonClass") or "") == "disabled", "PF-2 should explain blocked WB-002 workbench preparation as disabled", failures)

        consult_disabled = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.fastpath_case_schema_id("ordinary_consult:self_identity"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="awareness_self",
        )
        expect(not bool(consult_disabled.get("allowed")), "PF-2 should keep ordinary self-identity consult outside the executable floor", failures)
        expect(str(consult_disabled.get("reasonClass") or "") == "disabled", "PF-2 should explain blocked ordinary consult execution as disabled", failures)

        backvoice_required = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.action_kind_schema_id("timed_commitment"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=True,
            route_primary_family="awareness_self",
        )
        expect(not bool(backvoice_required.get("allowed")), "PF-2 should refuse execution when backvoice is still required", failures)
        expect(str(backvoice_required.get("reasonClass") or "") == "backvoice_required", "PF-2 should explain blocked execution by backvoice requirement", failures)

        excluded_family = me_anna_procedural_execution_allowlist.evaluate_route_allowlist(
            workspace,
            schema_id_value=me_anna_procedural_schema_registry.action_kind_schema_id("timed_commitment"),
            authority_class="safe_prepare",
            turn_mode="interactive_execute",
            backvoice_required=False,
            route_primary_family="mutation_planning_coding",
        )
        expect(not bool(excluded_family.get("allowed")), "PF-2 should refuse execution for excluded route families", failures)
        expect(str(excluded_family.get("reasonClass") or "") == "primary_family_excluded", "PF-2 should explain blocked execution by excluded route family", failures)

        runtime = me_anna_ctl_core.apply_procedural_execution_allowlist_runtime_state(
            me_anna_ctl_core.default_runtime_state(),
            refreshed,
        )
        expect(bool(str(runtime.get("proceduralExecutionAllowlistSummary") or "")), "runtime should expose PF-2 allowlist summary", failures)

        refresh_result = me_anna_ctl_core.cmd_procedural_execution_allowlist_refresh(
            type("Args", (), {"workspace": str(workspace)})()
        )
        expect(bool(str(refresh_result.get("proceduralExecutionAllowlistSummary") or "")), "PF-2 refresh command should expose allowlist summary", failures)

        review_result = me_anna_ctl_core.cmd_procedural_execution_allowlist_review(
            type("Args", (), {"workspace": str(workspace)})()
        )
        expect(bool(str(review_result.get("proceduralExecutionAllowlistSummary") or "")), "PF-2 review command should expose allowlist summary", failures)

        me_anna_ctl_core.parse_json_stdin = lambda: {
            "prompt": "Tomorrow at 09:00 Bucharest time send me one Telegram message saying PF2 route preview ping.",
            "agentId": "main",
            "localFastpathHints": {
                "used": True,
                "fastpathClass": "obvious_timed_outbound",
                "avoidedSubprocesses": [
                    "codex_semantic_route",
                    "codex_semantic_consult",
                    "openclaw_main_temporal_directive_proposal",
                ],
            },
        }
        route_result = me_anna_ctl_core.cmd_route_turn(
            type("Args", (), {"workspace": str(workspace)})()
        )
        expect(
            str(route_result.get("proceduralSchemaId") or "")
            == me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound"),
            "route-turn should tag obvious timed outbound previews with the PF-0 schema id",
            failures,
        )
        route_allowlist = route_result.get("proceduralExecutionAllowlist") if isinstance(route_result.get("proceduralExecutionAllowlist"), dict) else {}
        expect(not bool(route_allowlist.get("allowed")), "route-turn should surface the disabled PF-2 decision for retired outbound fast paths", failures)
        expect(str(route_allowlist.get("reasonClass") or "") == "disabled", "route-turn should surface disabled PF-2 reason class for retired outbound fast paths", failures)
    finally:
        me_anna_ctl_core.parse_json_stdin = original_parse_json_stdin
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: procedural_execution_allowlist_pf2_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
