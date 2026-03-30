#!/usr/bin/env python3
"""Hot-path latency reduction and runtime sweep selftest."""

from __future__ import annotations

import argparse
import pathlib
import sqlite3
import tempfile

import me_anna_11d
import me_anna_ctl_core
import me_anna_fastpath_semantics
import me_anna_temporal_law
import body_v1_tick_once


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    parser = argparse.ArgumentParser(description="Hot-path latency/runtime sweep selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []

    with tempfile.TemporaryDirectory(prefix="hot-path-latency-selftest-") as temp_dir:
        workspace = pathlib.Path(temp_dir)
        conn = me_anna_ctl_core.connect_db(workspace)
        me_anna_ctl_core.write_semantic_control_rollout_state(
            workspace,
            {
                **me_anna_ctl_core.default_semantic_control_rollout_state(),
                "directiveParserMode": "active",
                "consultParserMode": "active",
                "fallbackEnabled": True,
            },
        )

        original_route = me_anna_ctl_core.run_semantic_route_classifier
        original_consult = me_anna_ctl_core.run_semantic_consult_parser
        original_directive = me_anna_ctl_core.run_semantic_directive_parser
        try:
            def fail_route(*_args, **_kwargs):
                raise AssertionError("semantic route classifier should not run on local fastpath case")

            me_anna_ctl_core.run_semantic_route_classifier = fail_route
            route_result = me_anna_ctl_core.resolve_route_turn(
                conn,
                workspace,
                "In 10 minutes send me one Telegram ping.",
                "main",
                {
                    "sessionKey": "agent:main:fastpath-selftest",
                    "_localFastpathHints": {
                        "used": True,
                        "fastpathClass": "obvious_timed_outbound",
                        "avoidedSubprocesses": ["codex_semantic_route", "openclaw_main_temporal_directive_proposal"],
                    },
                },
            )
            expect(bool(route_result.get("fastpathUsed")), "route fastpath should mark fastpathUsed", failures)
            expect(str(route_result.get("fastpathClass") or "") == "obvious_timed_outbound", "route fastpath should preserve fastpath class", failures)
            expect(str(route_result.get("parserProvenance") or "") == "controller_local_fastpath", "route fastpath should report controller-local provenance", failures)
            expect(
                me_anna_ctl_core.proposal_is_obvious_timed_outbound(
                    "Tomorrow at 09:00 Bucharest time send me one Telegram message saying ping.",
                    workspace=workspace,
                    session_key="agent:main:fastpath-selftest",
                    reference_time_iso="2026-03-29T18:20:00Z",
                ),
                "single-send explicit wall-clock outbound should count as an obvious timed outbound fastpath case",
                failures,
            )

            def fail_consult(*_args, **_kwargs):
                raise AssertionError("semantic consult parser should not run on obvious consult fastpath")

            me_anna_ctl_core.run_semantic_consult_parser = fail_consult
            consult_result = me_anna_ctl_core.resolve_semantic_consult_for_prompt(
                workspace,
                "Who are you, really?",
                source_surface="telegram",
                session_key="agent:main:fastpath-selftest",
                message_id="msg-consult-fast",
                reply_target="",
                role="main",
                frame=me_anna_ctl_core.build_route_frame({}),
                turn_mode="interactive_execute",
            )
            selected_consult = consult_result.get("selectedParse") if isinstance(consult_result.get("selectedParse"), dict) else {}
            expect(str(consult_result.get("parseSource") or "") == "controller_local_fastpath", "obvious consult should use controller-local fastpath", failures)
            expect(str(selected_consult.get("consult_class") or "") == "self_identity", "obvious consult should preserve consult class shape", failures)

            def fake_consult_parser(_workspace, parse_input):
                parsed = me_anna_fastpath_semantics.build_local_consult_parse(
                    str(parse_input.get("raw_utterance") or ""),
                    workspace=workspace,
                    source_surface=str(parse_input.get("source_surface") or "other"),
                    timestamp=str(parse_input.get("timestamp") or me_anna_fastpath_semantics.now_iso()),
                    session_key=str(parse_input.get("session_key") or ""),
                    message_id=str(parse_input.get("message_id") or ""),
                    reply_target=str(parse_input.get("reply_target") or ""),
                )
                return parsed, "semantic_parser", 17

            me_anna_ctl_core.run_semantic_consult_parser = fake_consult_parser
            consult_fallback = me_anna_ctl_core.resolve_semantic_consult_for_prompt(
                workspace,
                "hello",
                source_surface="telegram",
                session_key="agent:main:fastpath-selftest",
                message_id="msg-consult-ambiguous",
                reply_target="",
                role="main",
                frame=me_anna_ctl_core.build_route_frame({}),
                turn_mode="interactive_execute",
            )
            expect(str(consult_fallback.get("parseSource") or "") == "semantic_parser", "ambiguous consult should fall back to the semantic parser path", failures)

            def fail_directive(*_args, **_kwargs):
                raise AssertionError("semantic directive parser should not run on obvious directive fastpath")

            me_anna_ctl_core.run_semantic_directive_parser = fail_directive
            directive_selected, directive_reduction, _ = me_anna_ctl_core.resolve_semantic_directive_for_prompt(
                workspace,
                "From now on call me Anna forever.",
                source_surface="telegram",
                session_key="agent:main:fastpath-selftest",
                message_id="msg-directive-fast",
                reply_target="",
            )
            expect(str(directive_reduction.get("parseSource") or "") == "controller_local_fastpath", "obvious directive should use controller-local fastpath", failures)
            expect(bool(directive_selected.get("needs_explicit_recording")), "obvious directive fastpath should preserve directive recording truth", failures)

            def fake_directive_parser(_workspace, parse_input):
                parsed = me_anna_fastpath_semantics.build_local_directive_parse(
                    str(parse_input.get("raw_utterance") or ""),
                    source_surface=str(parse_input.get("source_surface") or "other"),
                    timestamp=str(parse_input.get("timestamp") or me_anna_fastpath_semantics.now_iso()),
                    session_key=str(parse_input.get("session_key") or ""),
                    message_id=str(parse_input.get("message_id") or ""),
                    reply_target=str(parse_input.get("reply_target") or ""),
                )
                return parsed, "semantic_parser", 19

            me_anna_ctl_core.run_semantic_directive_parser = fake_directive_parser
            _, directive_fallback_reduction, _ = me_anna_ctl_core.resolve_semantic_directive_for_prompt(
                workspace,
                "Maybe later send something if it matters.",
                source_surface="telegram",
                session_key="agent:main:fastpath-selftest",
                message_id="msg-directive-ambiguous",
                reply_target="",
            )
            expect(str(directive_fallback_reduction.get("parseSource") or "") == "semantic_parser", "ambiguous directive should fall back to the semantic parser path", failures)
        finally:
            me_anna_ctl_core.run_semantic_route_classifier = original_route
            me_anna_ctl_core.run_semantic_consult_parser = original_consult
            me_anna_ctl_core.run_semantic_directive_parser = original_directive

        latency_state = me_anna_fastpath_semantics.record_hot_path_latency(
            workspace,
            turn_id="turn-hotpath-selftest-001",
            fastpath_used=True,
            fastpath_class="obvious_timed_outbound",
            parser_provenance={
                "route": "controller_local_fastpath",
                "consult": "controller_local_fastpath",
                "directive": "controller_local_fastpath",
                "futureActionProposal": "controller_local_fastpath",
                "futureActionCritique": "skipped_local_obvious_timed_request",
                "commit": "controller_local_fastpath",
                "backvoice": "not_required",
            },
            phase_timings_ms={
                "route": 5,
                "consultParse": 3,
                "directiveParse": 2,
                "futureActionProposal": 7,
                "futureActionCritique": 0,
                "commit": 9,
                "backvoice": 0,
                "total": 26,
            },
            avoided_subprocesses=["codex_semantic_route", "codex_semantic_consult", "openclaw_main_temporal_directive_proposal"],
        )
        expect(bool(latency_state.get("available")), "hot-path latency state should become available after one sample", failures)
        expect(str(latency_state.get("hottestPhase") or "") == "commit", "hot-path latency state should identify the hottest phase", failures)
        runtime_with_latency = me_anna_fastpath_semantics.apply_hot_path_latency_runtime_state(workspace, {})
        expect(bool(str(runtime_with_latency.get("hotPathLatencySummary") or "").strip()), "runtime hot-path latency summary should be populated", failures)

        now_iso = me_anna_fastpath_semantics.now_iso()
        me_anna_temporal_law.write_temporal_awareness_state(
            workspace,
            {
                **me_anna_temporal_law.default_temporal_awareness_state(),
                "available": True,
                "currentTemporalPosture": "idle",
                "nextDueAt": "",
                "queuedOperatorMessageCount": 0,
                "summary": "idle temporal awareness selftest",
                "lastUpdatedAt": now_iso,
            },
        )
        should_run_temporal, awareness, gate_reason, gated_due = body_v1_tick_once.temporal_reconcile_gate(workspace)
        expect(not should_run_temporal, "temporal reconcile should gate when posture is idle and nothing is queued", failures)
        expect(str(gate_reason) == "gated_non_urgent_temporal_reconcile", "temporal reconcile gate should report the non-urgent reason", failures)
        expect(bool(str(gated_due).strip()), "temporal reconcile gate should return a reschedule time", failures)
        expect(str(awareness.get("currentTemporalPosture") or "") == "idle", "temporal gate should use controller temporal awareness truth", failures)

        me_anna_temporal_law.write_temporal_awareness_state(
            workspace,
            {
                **me_anna_temporal_law.default_temporal_awareness_state(),
                "available": True,
                "currentTemporalPosture": "due_soon",
                "nextDueAt": now_iso,
                "queuedOperatorMessageCount": 0,
                "summary": "due soon temporal awareness selftest",
                "lastUpdatedAt": now_iso,
            },
        )
        should_run_temporal, _, gate_reason, _ = body_v1_tick_once.temporal_reconcile_gate(workspace)
        expect(should_run_temporal, "temporal reconcile should run when posture is due_soon", failures)
        expect(str(gate_reason).startswith("urgent_posture"), "temporal urgent gate should expose urgent posture reason", failures)

        me_anna_11d.write_reconcile_state(
            workspace,
            {
                "available": True,
                "lastRunAt": now_iso,
                "lastRunStatus": "PASS",
                "summary": "recent 11D reconcile",
            },
        )
        me_anna_11d.write_opportunity_state(
            workspace,
            {
                "available": True,
                "recentOpenOpportunityGroups": [
                    {
                        "aggregateKey": "group-stalled-001",
                        "progressState": "candidate_stalled",
                        "status": "open",
                    }
                ],
                "summary": "stalled only",
            },
        )
        should_run_11d, _, _, learning_reason = body_v1_tick_once.learning_reconcile_gate(workspace)
        expect(not should_run_11d, "11D reconcile should gate when only stalled/proposal-only groups remain", failures)
        expect(str(learning_reason) == "gated_no_actionable_11d_progress", "11D gate should report the no-actionable-progress reason", failures)

        me_anna_11d.write_opportunity_state(
            workspace,
            {
                "available": True,
                "recentOpenOpportunityGroups": [
                    {
                        "aggregateKey": "group-open-001",
                        "progressState": "open_unaddressed",
                        "status": "open",
                    }
                ],
                "summary": "open unaddressed",
            },
        )
        should_run_11d, _, _, learning_reason = body_v1_tick_once.learning_reconcile_gate(workspace)
        expect(should_run_11d, "11D reconcile should run when an actionable group exists", failures)
        expect(str(learning_reason).startswith("actionable_progress:"), "11D gate should expose actionable progress reason", failures)

        conn.close()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: hot_path_latency_runtime_sweep_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
