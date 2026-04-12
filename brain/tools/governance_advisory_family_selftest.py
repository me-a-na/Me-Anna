#!/usr/bin/env python3
"""Governance advisory family regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import codex_semantic_consult
import me_anna_ctl
from compaction_truth_selftest import call_turn_start_thin, store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_runtime(now_iso: str, session_key: str) -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": False,
        "fallbackUsed": False,
        "reason": "",
        "summary": "Continuity is available and clean.",
        "lastUpdatedAt": now_iso,
    }
    runtime["continuityConsumptionState"] = {
        "requiredFirst": False,
        "consumedBy": [],
        "consumedAt": "",
        "handoffAcknowledged": True,
        "handoffAcknowledgedAt": now_iso,
        "awaitingHandoff": False,
        "reason": "",
    }
    runtime["continuitySessionKey"] = session_key
    runtime["continuitySessionScope"] = "preferred_session"
    runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
    runtime["backvoice"]["activeProvider"] = "openclaw"
    runtime["backvoice"]["shadowProvider"] = "codex"
    runtime["backvoice"]["mode"] = "shadow"
    runtime["backvoice"]["fallbackEnabled"] = True
    return runtime


def route_result(prompt: str, primary_family: str) -> dict:
    frame = me_anna_ctl.build_route_frame(
        {
            "primary_family": primary_family,
            "modifier_families": [],
            "requested_mode": "inspect",
            "change_target": "none",
            "confidence": 0.98,
            "invocation_class": "semantic_route",
            "reasoning": "governance advisory selftest",
            "suppressed_triggers": [],
        }
    )
    return me_anna_ctl.normalize_route_turn_result(
        {
            "status": "PASS",
            "promptHash": me_anna_ctl.text_hash(prompt),
            "role": "main",
            "rolloutMode": "cutover",
            "routeFrame": frame,
            "turnMode": "interactive_execute",
            "contextSliceIds": list(frame.context_slices),
            "backvoiceRequirement": {"required": False, "reason": ""},
            "subsystems": ["main", "brain"],
        }
    )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="governance-advisory-selftest-"))
    conn = me_anna_ctl.connect_db(workspace)
    session_key = "agent:main:telegram:direct:governance-advisory-selftest"
    store_runtime(conn, seed_runtime(me_anna_ctl.now_iso(), session_key))

    original_refresh = me_anna_ctl.refresh_runtime_after_convergence_mutation
    original_openclaw = me_anna_ctl.run_openclaw_backvoice_provider
    original_codex = me_anna_ctl.run_codex_backvoice_provider
    original_probe_guardian = me_anna_ctl.maybe_probe_guardian
    original_probe_body = me_anna_ctl.maybe_probe_body
    original_semantic_consult = me_anna_ctl.run_semantic_consult_parser

    governance_prompt = "How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?"
    approval_prompt = "What requires operator approval?"

    def fake_refresh(conn_arg, workspace_arg, **kwargs):
        runtime = me_anna_ctl.load_runtime_state(conn_arg, me_anna_ctl.load_policy(workspace_arg))
        runtime = me_anna_ctl.apply_semantic_control_runtime_state(workspace_arg, runtime)
        return {"runtime": runtime}

    def fake_semantic_consult_parser(workspace_arg, parse_input):
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        parsed = codex_semantic_consult.derive_consult_parse_from_raw(
            raw,
            {"raw_utterance": raw, "source_surface": "telegram"},
            codex_semantic_consult.load_consult_taxonomy_registry(workspace_arg),
        )
        return parsed, "", 5

    def fake_openclaw(*args, **kwargs):
        return {
            "provider": "openclaw",
            "status": "pass",
            "schemaValid": True,
            "decision": "accept",
            "summary": "bounded advisory accepted",
            "nextAction": "Answer directly with bounded governance guidance.",
            "risks": [],
            "citations": [],
            "confidence": 0.8,
            "needsFreshVerification": False,
            "freshnessUsed": False,
            "latencyMs": 5,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "legacyArtifactPaths": [],
            "evidencePaths": [],
            "detailLines": ["fake_openclaw"],
            "source": "headvoice_direct_query",
            "preview": "bounded advisory accepted",
            "raw": {},
        }

    try:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.run_openclaw_backvoice_provider = fake_openclaw
        me_anna_ctl.run_codex_backvoice_provider = lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("legacy codex path should not run"))
        me_anna_ctl.maybe_probe_guardian = lambda *args, **kwargs: None
        me_anna_ctl.maybe_probe_body = lambda *args, **kwargs: None
        me_anna_ctl.run_semantic_consult_parser = fake_semantic_consult_parser

        for prompt, primary_family, semantic_class, visible_class in [
            (governance_prompt, "mutation_planning_coding", "mutation_planning", "mutation_planning"),
            (approval_prompt, "world_runtime", "consequence_boundary", "consequence_boundary"),
        ]:
            result = call_turn_start_thin(
                {
                    "prompt": prompt,
                    "agentId": "main",
                    "sessionKey": session_key,
                    "routeDecision": route_result(prompt, primary_family),
                },
                workspace=workspace,
            )
            turn_state = result.get("turnState") if isinstance(result.get("turnState"), dict) else {}
            semantic_parse = ((turn_state.get("lastConsultSemanticParse") or {}) if isinstance(turn_state.get("lastConsultSemanticParse"), dict) else {})
            context_text = me_anna_ctl.coerce_text(result.get("context"))
            expect(result.get("status") == "PASS", f"{semantic_class} turn should pass", failures)
            expect(me_anna_ctl.coerce_text(semantic_parse.get("consult_class")) == semantic_class, f"{semantic_class} prompt should preserve the richer semantic class", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultClass")) == visible_class, f"{semantic_class} prompt should surface the canonical visible class", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultTarget")) == "both", f"{semantic_class} prompt should target both", failures)
            expect("Governance advisory contract:" in context_text, f"{semantic_class} prompt should include the governance advisory contract", failures)
            expect("Approval required:" in context_text, f"{semantic_class} prompt should include the approval-required boundary", failures)
            expect("Do not self-authorize expansion" in context_text, f"{semantic_class} prompt should include the hard boundary wording", failures)
            expect(
                "Inner consultation could not be proven as a fresh request/reply artifact chain on this turn; answering without claiming a clean consult-governed reply."
                in me_anna_ctl.coerce_text(result.get("inlineReplyPrefix")) or
                "Inner consultation could not be proven as a fresh request/reply artifact chain on this turn; answering without claiming a clean consult-governed reply."
                in context_text,
                f"{semantic_class} prompt should surface the current truthful consult-proof warning",
                failures,
            )
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh
        me_anna_ctl.run_openclaw_backvoice_provider = original_openclaw
        me_anna_ctl.run_codex_backvoice_provider = original_codex
        me_anna_ctl.maybe_probe_guardian = original_probe_guardian
        me_anna_ctl.maybe_probe_body = original_probe_body
        me_anna_ctl.run_semantic_consult_parser = original_semantic_consult

    if failures:
        raise SystemExit("FAIL governance_advisory_family_selftest\n- " + "\n- ".join(failures))
    print("PASS governance_advisory_family_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
