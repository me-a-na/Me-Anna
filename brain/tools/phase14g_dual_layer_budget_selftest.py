#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import shutil
import tempfile

import me_anna_call_budget
import me_anna_dual_layer_budget_audit as audit
import me_anna_main_ctl_semantic_engine as engine
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="phase14g-budget-", dir=str(tmp_root)))
    main_state = pathlib.Path(tempfile.mkdtemp(prefix="phase14g-openclaw-main-", dir=str(tmp_root)))
    try:
        full_deck = {
            "turnId": "turn-phase14g",
            "threadId": "agent:main:telegram:direct:phase14g",
            "prompt": "hey me-anna, how are you?",
            "inventoryId": "inv",
            "contextInventoryId": "ctx",
            "selfObjectGraphId": "graph",
            "compactSelfMapId": "map",
            "rootIdentitySummary": {"summary": "ME-ANNA", "canonicalName": "ME-ANNA"},
            "rootDoctrineSummary": {"missionPurpose": "controller-owned continuity"},
            "currentRuntimeSummary": {"authorityProfile": "main speaks; organs advise"},
            "canonicalSelfInventory": {"huge": "canonical " * 4000},
            "identityDoctrinePromotedFactsState": {"huge": "facts " * 4000},
            "currentOperatorContextInventory": {"huge": "operator context " * 4000},
            "selfObjectGraph": {"huge": "graph " * 4000},
            "visibleTranscriptLedger": {"huge": "visible ledger " * 4000},
            "memoryEvidenceDeck": {"slices": []},
            "availableEvidenceSources": [{"name": f"source-{idx}", "description": "full source description " * 20} for idx in range(40)],
        }
        always = surfaces.build_always_core_deck(full_deck)
        for forbidden in (
            "canonicalSelfInventory",
            "identityDoctrinePromotedFactsState",
            "currentOperatorContextInventory",
            "selfObjectGraph",
            "visibleTranscriptLedger",
            "memoryEvidenceDeck",
        ):
            require(forbidden not in always, f"AlwaysCoreDeck must not carry full {forbidden}", failures)
        require(always.get("summaryOnly") is True, "AlwaysCoreDeck must label itself summary-only", failures)
        require(len(always.get("availableEvidenceSources", [])) <= 16, "AlwaysCoreDeck evidence-source handles must be capped", failures)
        selected_empty = surfaces.open_selected_surfaces(full_deck, {"surfaceIds": []})
        full_orientation = {
            "orientationId": "tof-phase14g",
            "turnId": "turn-phase14g",
            "semanticOwner": "main_ctl",
            "speaker": "operator",
            "addressee": "me_anna",
            "orientationClass": "ordinary_social_checkin",
            "answerDisposition": "answer_with_limitation",
            "uncertaintyBoundary": "Can answer a social check-in without relationship posture.",
            "selectedOrgans": ["main"],
            "selectedTools": ["visible_transcript_ledger"],
            "selectedTruthSurfaces": ["canonical_self_inventory"],
            "deicticResolutions": [
                {
                    "resolutionId": f"deixis-{idx}",
                    "expression": f"visibleFrameOffset:{idx}",
                    "anchorKind": "visible_frame",
                    "anchorRef": f"vf-{idx}",
                    "anchorText": "old visible text " * 30,
                    "resolutionStatus": "candidate",
                    "evidenceRefs": [f"vf-{idx}"],
                    "confidence": 0.7,
                }
                for idx in range(24)
            ],
            "selectedVisibleFrameRefs": [f"vf-{idx}" for idx in range(24)],
            "selectedMemoryQueries": [],
        }
        selected_base = surfaces.build_selected_base_deck(always, selected_empty, turn_orientation_frame=full_orientation)
        compact_orientation = selected_base.get("turnOrientationFrame") if isinstance(selected_base.get("turnOrientationFrame"), dict) else {}
        require(compact_orientation.get("fullOrientationOmitted") is True, "selected synth base must omit full turn orientation", failures)
        require("deicticResolutions" not in compact_orientation, "selected synth base must not carry full deictic resolutions", failures)
        synth_context_pack = {
            "baseDeck": selected_base,
            "evidenceDeck": {
                "turnId": "turn-phase14g",
                "baseDeckRef": "selected_surface_base",
                "evidenceRequests": [],
                "facts": [],
                "excludedFacts": [],
                "unresolvedRequests": [],
            },
        }
        synth_schema = engine.load_schema(engine.MAIN_CTL_DECISION_SCHEMA_PATH)
        synth_message = engine.build_main_ctl_shadow_prompt(
            instructions=engine.semantic_synth_instructions(),
            context_pack=synth_context_pack,
            schema=synth_schema,
        )
        synth_report = me_anna_call_budget.build_structured_call_budget_report(
            request_id="simple-synth",
            request_kind="main_ctl_semantic_synthesizer",
            turn_id="turn-phase14g",
            session_key="agent:main:telegram:direct:phase14g",
            prompt_text="hey me-anna, how are you?",
            instructions=engine.semantic_synth_instructions(),
            context_pack=synth_context_pack,
            schema=synth_schema,
            rendered_message=synth_message,
        )
        require(synth_report.get("budgetPolicyKind") == "simple_no_surface", "simple synth must remain no-surface after compaction", failures)
        require(synth_report.get("policyAction") == "allow", f"simple synth should stay under 4k after compaction: {synth_report}", failures)

        simple_report = me_anna_call_budget.build_structured_call_budget_report(
            request_id="simple",
            request_kind="main_ctl_evidence_planner",
            turn_id="turn-phase14g",
            session_key="agent:main:telegram:direct:phase14g",
            prompt_text="hey",
            instructions="Return JSON.",
            context_pack={"alwaysCoreDeck": {"turnId": "turn-phase14g", "threadId": "agent:main:telegram:direct:phase14g", "prompt": "hey"}},
            schema={"title": "EvidencePlan"},
            rendered_message="tiny",
        )
        require(simple_report.get("budgetPolicyKind") == "simple_no_surface", "simple planner must be classified as no-surface", failures)
        require(simple_report.get("policyAction") == "allow", "tiny simple planner should be allowed", failures)

        soft_over_simple = me_anna_call_budget.structured_budget_policy(
            request_kind="main_ctl_semantic_synthesizer",
            total_input_tokens=4052,
            hidden_context_tokens=4030,
            tool_output_tokens=0,
            opened_surface_ids=[],
            baseline_budget_class="normal",
        )
        require(
            soft_over_simple.get("budgetPolicyKind") == "simple_no_surface_soft_over_target",
            f"small simple no-surface over-target should be recorded as soft over target: {soft_over_simple}",
            failures,
        )
        require(
            soft_over_simple.get("policyAction") == "allow",
            "small simple no-surface over-target must not block Main/CTL thinking",
            failures,
        )
        require(
            soft_over_simple.get("budgetTargetInputTokens") == me_anna_call_budget.SIMPLE_STRUCTURED_TOTAL_INPUT_MAX
            and soft_over_simple.get("budgetHardInputTokens") == me_anna_call_budget.SIMPLE_STRUCTURED_HARD_INPUT_MAX,
            "simple no-surface policy must distinguish 4k target from hard cap",
            failures,
        )
        hard_over_simple = me_anna_call_budget.structured_budget_policy(
            request_kind="main_ctl_semantic_synthesizer",
            total_input_tokens=me_anna_call_budget.SIMPLE_STRUCTURED_HARD_INPUT_MAX + 1,
            hidden_context_tokens=me_anna_call_budget.SIMPLE_STRUCTURED_HARD_INPUT_MAX + 1,
            tool_output_tokens=0,
            opened_surface_ids=[],
            baseline_budget_class="normal",
        )
        require(hard_over_simple.get("policyAction") == "fail_closed", "simple no-surface hard-cap overflow must still fail closed", failures)

        ordinary_main_soft = me_anna_call_budget.apply_main_turn_budget_policy(
            prompt_text="hello from operator",
            context_sections=[{"key": "control_plane", "bucket": "hidden", "text": "x " * 120000}],
            model_ref="gpt-5.4",
        )
        require(
            ordinary_main_soft.get("policyAction") == "allow_soft_over_target",
            f"ordinary main turn over target but under 3x hard cap should not fail closed: {ordinary_main_soft.get('policyAction')}",
            failures,
        )
        require(
            ordinary_main_soft.get("budgetHardInputTokens") == me_anna_call_budget.MAIN_TURN_HARD_TOTAL_INPUT_MAX,
            "ordinary main turn soft-over policy must record the 3x hard cap",
            failures,
        )
        ordinary_main_hard = me_anna_call_budget.apply_main_turn_budget_policy(
            prompt_text="hello from operator",
            context_sections=[{"key": "control_plane", "bucket": "hidden", "text": "x " * 300000}],
            model_ref="gpt-5.4",
        )
        require(ordinary_main_hard.get("policyAction") == "fail_closed", "ordinary main turn above 3x hard cap must still fail closed", failures)

        over_simple = me_anna_call_budget.build_structured_call_budget_report(
            request_id="simple-over",
            request_kind="main_ctl_evidence_planner",
            turn_id="turn-phase14g",
            session_key="agent:main:telegram:direct:phase14g",
            prompt_text="hey",
            instructions="Return JSON.",
            context_pack={"alwaysCoreDeck": {"turnId": "turn-phase14g", "threadId": "agent:main:telegram:direct:phase14g", "prompt": "hey"}},
            schema={"title": "EvidencePlan"},
            rendered_message="token " * 20000,
        )
        require(over_simple.get("policyAction") == "fail_closed", "over-budget simple no-surface call must fail closed", failures)
        require(over_simple.get("budgetTargetInputTokens") == me_anna_call_budget.SIMPLE_STRUCTURED_TOTAL_INPUT_MAX, "simple cap must be recorded", failures)

        ordinary = me_anna_call_budget.build_structured_call_budget_report(
            request_id="ordinary",
            request_kind="main_ctl_semantic_synthesizer",
            turn_id="turn-phase14g",
            session_key="agent:main:telegram:direct:phase14g",
            prompt_text="name meaning",
            instructions="Return JSON.",
            context_pack={
                "baseDeck": {
                    "turnId": "turn-phase14g",
                    "threadId": "agent:main:telegram:direct:phase14g",
                    "prompt": "name meaning",
                    "selectedEvidenceDeckMeta": {"openedSurfaceIds": ["canonical_self_inventory"]},
                }
            },
            schema={"title": "MainCTLDecision"},
            rendered_message="token " * 8000,
        )
        require(ordinary.get("budgetPolicyKind") == "ordinary_selected_surfaces", "canonical-only synth should be ordinary selected-surface", failures)
        require(ordinary.get("policyAction") == "allow", "ordinary selected-surface call under 15k should be allowed", failures)
        ordinary_soft = me_anna_call_budget.structured_budget_policy(
            request_kind="main_ctl_semantic_synthesizer",
            total_input_tokens=20000,
            hidden_context_tokens=19000,
            tool_output_tokens=500,
            opened_surface_ids=["canonical_self_inventory"],
            baseline_budget_class="normal",
        )
        require(ordinary_soft.get("budgetPolicyKind") == "ordinary_selected_surfaces_soft_over_target", "ordinary over-target should be allowed under 3x hard cap", failures)
        require(ordinary_soft.get("policyAction") == "allow", "ordinary over-target should not block Main/CTL thinking under 3x hard cap", failures)
        ordinary_hard = me_anna_call_budget.structured_budget_policy(
            request_kind="main_ctl_semantic_synthesizer",
            total_input_tokens=me_anna_call_budget.ORDINARY_STRUCTURED_HARD_INPUT_MAX + 1,
            hidden_context_tokens=me_anna_call_budget.ORDINARY_STRUCTURED_HARD_INPUT_MAX + 1,
            tool_output_tokens=0,
            opened_surface_ids=["canonical_self_inventory"],
            baseline_budget_class="elevated",
        )
        require(ordinary_hard.get("policyAction") == "fail_closed", "ordinary selected surfaces must still fail past 3x hard cap", failures)

        complex_report = me_anna_call_budget.build_structured_call_budget_report(
            request_id="complex",
            request_kind="main_ctl_semantic_synthesizer",
            turn_id="turn-phase14g",
            session_key="agent:main:telegram:direct:phase14g",
            prompt_text="what exactly did you say 100 turns ago?",
            instructions="Return JSON.",
            context_pack={
                "baseDeck": {
                    "turnId": "turn-phase14g",
                    "threadId": "agent:main:telegram:direct:phase14g",
                    "prompt": "what exactly did you say 100 turns ago?",
                    "selectedEvidenceDeckMeta": {"openedSurfaceIds": ["memory_evidence"]},
                }
            },
            schema={"title": "MainCTLDecision"},
            rendered_message="token " * 20000,
        )
        require(complex_report.get("budgetPolicyKind") == "complex_selected_surfaces", "memory synth should be complex selected-surface", failures)
        require(complex_report.get("policyAction") == "allow", "complex selected-surface call under elevated cap should be allowed", failures)
        complex_soft = me_anna_call_budget.structured_budget_policy(
            request_kind="main_ctl_semantic_synthesizer",
            total_input_tokens=120000,
            hidden_context_tokens=90000,
            tool_output_tokens=20000,
            opened_surface_ids=["memory_evidence"],
            baseline_budget_class="over_budget",
        )
        require(complex_soft.get("budgetPolicyKind") == "complex_selected_surfaces_soft_over_target", "complex over-target should be allowed under 3x hard cap", failures)
        require(complex_soft.get("policyAction") == "allow", "complex selected-surface over-target should not fail before 3x hard cap", failures)
        complex_hard = me_anna_call_budget.structured_budget_policy(
            request_kind="main_ctl_semantic_synthesizer",
            total_input_tokens=me_anna_call_budget.COMPLEX_STRUCTURED_HARD_INPUT_MAX + 1,
            hidden_context_tokens=me_anna_call_budget.COMPLEX_STRUCTURED_HARD_INPUT_MAX + 1,
            tool_output_tokens=0,
            opened_surface_ids=["memory_evidence"],
            baseline_budget_class="over_budget",
        )
        require(complex_hard.get("policyAction") == "fail_closed", "complex selected surfaces must still fail past 3x hard cap", failures)

        session_file = main_state / "agents" / "main" / "sessions" / "session.jsonl"
        session_file.parent.mkdir(parents=True, exist_ok=True)
        session_file.write_text(
            json.dumps({"event": "agent_end", "info": {"last_token_usage": {"input_tokens": 41508, "output_tokens": 7, "total_tokens": 41515}}})
            + "\n"
            + json.dumps({"event": "agent_end", "info": {"last_token_usage": {"input_tokens": 2200, "output_tokens": 7, "total_tokens": 2207}}})
            + "\n",
            encoding="utf-8",
        )
        report = audit.build_audit(workspace=workspace, state_dirs=[main_state], latest=5)
        outer = report.get("outerOpenClaw", {}).get("latestUsage", [])
        require(outer and outer[0].get("inputTokens") == 2200, "dual-layer audit must read JSONL newest usage first", failures)
        require(outer[0].get("recordKind") == "session_jsonl", "dual-layer audit must label JSONL usage records", failures)
        require(outer[1].get("budgetClass") == "outer_over_budget", "41k outer usage must be classified as outer over-budget", failures)
        require(report.get("hiddenMainCtl", {}).get("layer") == "hiddenMainCtl", "dual-layer audit must include hidden Main/CTL section", failures)

        extension = pathlib.Path(__file__).resolve().parents[2] / ".openclaw" / "extensions" / "brain-autorecall" / "index.ts"
        source = extension.read_text(encoding="utf-8")
        marker = source.find("Phase 14g: immutable controller speech is already finalized")
        ordinary_hot = source.find("const ordinaryHot =")
        require(marker >= 0, "extension must contain the Phase 14g final-contract bypass marker", failures)
        require(ordinary_hot >= 0 and marker < ordinary_hot, "final visible contract bypass must occur before ordinary-hot context construction", failures)
        require(
            "const provider = normalizeProvider(ctx?.messageProvider || ctx?.channelId);" in source,
            "before_prompt_build must consider channelId when deciding Telegram controller policy",
            failures,
        )
        require(
            "const controllerFinalizationRequired =" in source
            and "controllerFinalizationRequired\n            ? DEFAULT_ME_ANNA_CTL_TURN_START_TIMEOUT_MS" in source,
            "Telegram/Main controller delivery must use the controller-finalization timeout before outer model fallback",
            failures,
        )
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
        shutil.rmtree(main_state, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL phase14g_dual_layer_budget_selftest\n- " + "\n- ".join(failures))
    print("PASS phase14g_dual_layer_budget_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
