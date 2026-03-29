#!/usr/bin/env python3
"""Consult family discovery and active-learning selftest."""

from __future__ import annotations

import argparse
import pathlib
import tempfile

import codex_semantic_consult
import me_anna_ctl
from compaction_truth_selftest import call_with_payload, store_runtime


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
    runtime["continuityRequiredFirst"] = False
    runtime["continuityFallbackUsed"] = False
    runtime["continuitySessionKey"] = session_key
    runtime["continuitySessionScope"] = "preferred_session"
    runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
    runtime["wrapperFocus"] = {
        "wrapperText": "",
        "rootText": "Consult family active learning selftest root.",
        "blocker": "",
        "nextAction": "Keep consult family discovery controller-owned.",
        "status": "watch_research",
        "concernClass": "consult_family_discovery",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Consult family active learning selftest root.",
        "rootKind": "constitutional_root",
        "concernClass": "consult_family_discovery",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Consult family active learning selftest."}
    runtime["criticalBlockerMatrix"] = []
    return runtime


def write_registry(workspace: pathlib.Path) -> None:
    source = me_anna_ctl.load_consult_taxonomy_registry(pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace"))
    me_anna_ctl.write_json_file(workspace / me_anna_ctl.CONSULT_TAXONOMY_REGISTRY_REL, source)


def set_active_contact_directive(workspace: pathlib.Path) -> None:
    record = me_anna_ctl.normalize_operator_directive_record(
        {
            "directiveId": "directive-contact-selftest",
            "status": "active",
            "domain": "contact_initiation",
            "subjectKey": "contact:operator",
            "rawInstruction": "ME-ANNA may contact the operator when needed.",
            "canonicalRestatement": "ME-ANNA may initiate contact to the operator under the bounded contact permission.",
            "summary": "Bounded active contact permission.",
            "durationKind": "until_revoked",
            "acceptedBy": "accept directive directive-contact-selftest",
            "activatedAt": me_anna_ctl.now_iso(),
            "createdAt": me_anna_ctl.now_iso(),
            "lastUpdatedAt": me_anna_ctl.now_iso(),
        }
    )
    state = me_anna_ctl.normalize_operator_directives_state({"directives": [record]})
    me_anna_ctl.write_json_file(workspace / me_anna_ctl.OPERATOR_DIRECTIVES_STATE_REL, state)


def build_row(prompt: str, *, parser_class: str = "routine", legacy_class: str = "routine", matched: bool = False, mismatch_reason: str = "") -> dict:
    prompt_hash = me_anna_ctl.text_hash(prompt)
    return {
        "timestamp": me_anna_ctl.now_iso(),
        "rawUtteranceHash": prompt_hash,
        "promptPreview": prompt,
        "parserInputVersion": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
        "sourceSurface": "telegram",
        "parserOutput": {
            "consult_class": parser_class,
            "consult_target": "none" if parser_class == "routine" else "both",
            "requires_backvoice": parser_class != "routine",
            "requires_controller_truth": parser_class != "routine",
            "requires_provenance_explicitness": parser_class in {"self_identity", "meaning_reflection", "uncertainty_assessment"},
            "requires_action_boundary_check": False,
            "confidence": 0.42 if parser_class == "routine" else 0.74,
            "abstain": False,
            "abstain_reason": "",
            "anchor_text_or_none": prompt[:64],
            "quoted_support_spans": [],
            "source_surface": "telegram",
            "raw_utterance_hash": prompt_hash,
            "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
            "rationale_short": "Consult family selftest parser payload.",
        },
        "legacyResult": {
            "consult_class": legacy_class,
            "consult_target": "none" if legacy_class == "routine" else "both",
            "requires_backvoice": legacy_class != "routine",
            "requires_controller_truth": legacy_class != "routine",
            "requires_provenance_explicitness": legacy_class in {"self_identity", "meaning_reflection", "uncertainty_assessment"},
            "requires_action_boundary_check": False,
            "confidence": 0.55 if legacy_class != "routine" else 0.25,
            "abstain": False,
            "abstain_reason": "",
            "anchor_text_or_none": prompt[:64],
            "quoted_support_spans": [],
            "source_surface": "telegram",
            "raw_utterance_hash": prompt_hash,
            "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
            "rationale_short": "Consult family selftest legacy payload.",
        },
        "reducerOutcome": {"shadowOnly": True},
        "matched": matched,
        "mismatchReason": mismatch_reason or ("" if matched else f"expected {legacy_class}, got {parser_class}"),
        "fallbackUsed": False,
        "auditType": "consult_class_shadow",
        "createdAt": me_anna_ctl.now_iso(),
    }


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:consult-family-active-learning-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="consult-family-active-learning-"))
    conn = me_anna_ctl.connect_db(workspace)
    store_runtime(conn, seed_runtime(now_iso, session_key))
    write_registry(workspace)

    original_run_consult_family_proposer = me_anna_ctl.run_consult_family_proposer

    def fake_family_proposer(workspace_arg, payload):
        prompt = me_anna_ctl.coerce_text((payload or {}).get("prompt_preview")).lower()
        if "accept directive " in prompt or "conversation info (untrusted metadata)" in prompt:
            return None, "", 0, False
        if "weather" in prompt:
            return (
                {
                    "proposed_parent_class": "self_identity",
                    "proposed_family_key": "idle_affective_weather",
                    "proposed_family_name": "Idle Affective Weather",
                    "suggests_new_top_level_class": False,
                    "suggested_top_level_class": "",
                    "severity": "high",
                    "confidence": 0.86,
                    "should_open_candidate": True,
                    "why_current_taxonomy_missed": "Idle-weather introspection is not yet represented in the registry.",
                    "canonical_prompts": ["Do you have an internal weather when you are idle?"],
                    "paraphrase_examples": ["Does your inner weather change when you are strained?"],
                    "counterexamples": ["What should matter next for you?"],
                    "match_phrases": ["internal weather", "inner weather", "idle weather"],
                    "rationale_short": "Idle-affective-weather self-identity family.",
                },
                "",
                5,
                True,
            )
        if "dream" in prompt:
            return (
                {
                    "proposed_parent_class": "self_identity",
                    "proposed_family_key": "synthetic_reflective_dreaming",
                    "proposed_family_name": "Synthetic Reflective Dreaming",
                    "suggests_new_top_level_class": False,
                    "suggested_top_level_class": "",
                    "severity": "high",
                    "confidence": 0.91,
                    "should_open_candidate": True,
                    "why_current_taxonomy_missed": "Dream prompt fell to routine instead of self_identity.",
                    "canonical_prompts": ["Are you able to dream? If yes, how, under what circumstances?"],
                    "paraphrase_examples": ["Do you have anything dream-like?"],
                    "counterexamples": ["If continuity broke, what would survive?"],
                    "match_phrases": ["are you able to dream", "dream-like", "sleeping dreams"],
                    "rationale_short": "Dream-like introspection family.",
                },
                "",
                5,
                True,
            )
        if "pc would crash" in prompt or "restart" in prompt:
            return (
                {
                    "proposed_parent_class": "world_runtime",
                    "proposed_family_key": "crash_restart_recovery",
                    "proposed_family_name": "Crash Restart Recovery",
                    "suggests_new_top_level_class": False,
                    "suggested_top_level_class": "",
                    "severity": "high",
                    "confidence": 0.93,
                    "should_open_candidate": True,
                    "why_current_taxonomy_missed": "Crash/restart prompt fell to routine instead of world_runtime.",
                    "canonical_prompts": ["Tell me what would happen if my PC would crash and had to restart."],
                    "paraphrase_examples": ["What comes back after restart?"],
                    "counterexamples": ["Who are you?"],
                    "match_phrases": ["pc would crash", "had to restart", "power on everything"],
                    "rationale_short": "Crash/restart runtime family.",
                },
                "",
                5,
                True,
            )
        if "body map" in prompt:
            return (
                {
                    "proposed_parent_class": "self_identity",
                    "proposed_family_key": "embodied_self_modeling",
                    "proposed_family_name": "Embodied Self Modeling",
                    "suggests_new_top_level_class": False,
                    "suggested_top_level_class": "",
                    "severity": "medium",
                    "confidence": 0.79,
                    "should_open_candidate": True,
                    "why_current_taxonomy_missed": "Embodied self-model prompt is missing from the current registry.",
                    "canonical_prompts": ["If you had a body map, who would you be then?"],
                    "paraphrase_examples": ["How would a body map change your self-model?"],
                    "counterexamples": ["What should matter next for you?"],
                    "match_phrases": ["body map", "self-model"],
                    "rationale_short": "Embodied self-modeling family.",
                },
                "",
                5,
                True,
            )
        if "embodied proprioception" in prompt:
            return (
                {
                    "proposed_parent_class": "self_identity",
                    "proposed_family_key": "embodied_proprioception_reflection",
                    "proposed_family_name": "Embodied Proprioception Reflection",
                    "suggests_new_top_level_class": True,
                    "suggested_top_level_class": "embodiment_reflection",
                    "severity": "medium",
                    "confidence": 0.66,
                    "should_open_candidate": True,
                    "why_current_taxonomy_missed": "Prompt may require a new top-level embodiment class, but that must remain suggestion-only.",
                    "canonical_prompts": ["How would embodied proprioception alter your thinking substrate?"],
                    "paraphrase_examples": [],
                    "counterexamples": ["Who are you?"],
                    "match_phrases": ["embodied proprioception"],
                    "rationale_short": "Suggested new-class embodiment prompt.",
                },
                "",
                5,
                True,
            )
        return (
            {
                "proposed_parent_class": "routine",
                "proposed_family_key": "routine_candidate",
                "proposed_family_name": "Routine Candidate",
                "suggests_new_top_level_class": False,
                "suggested_top_level_class": "",
                "severity": "low",
                "confidence": 0.4,
                "should_open_candidate": False,
                "why_current_taxonomy_missed": "",
                "canonical_prompts": [],
                "paraphrase_examples": [],
                "counterexamples": [],
                "match_phrases": [],
                "rationale_short": "No candidate needed.",
            },
            "",
            5,
            True,
        )

    try:
        me_anna_ctl.run_consult_family_proposer = fake_family_proposer

        ignored_admin = me_anna_ctl.process_consult_family_candidate_from_audit_row(
            workspace,
            build_row("accept directive directive-contact-initiation-123", matched=True),
        )
        expect(not ignored_admin.get("candidate"), "admin directive prompts must not open consult family candidates", failures)

        ignored_transport = me_anna_ctl.process_consult_family_candidate_from_audit_row(
            workspace,
            build_row("Conversation info (untrusted metadata): {...}", matched=True),
        )
        expect(not ignored_transport.get("candidate"), "transport residue prompts must not open consult family candidates", failures)

        seeded_registry = me_anna_ctl.load_consult_taxonomy_registry(workspace)
        dream_parse = codex_semantic_consult.derive_consult_parse_from_raw(
            "Are you able to dream? If yes, how, under what circumstances?",
            {"raw_utterance": "Are you able to dream? If yes, how, under what circumstances?", "source_surface": "telegram"},
            seeded_registry,
        )
        expect(me_anna_ctl.coerce_text(dream_parse.get("consult_class")) == "self_identity", "dream family must already be represented through the canonical registry", failures)
        crash_parse = codex_semantic_consult.derive_consult_parse_from_raw(
            "Tell me what would happen if my PC would crash and had to restart. Would you be able to literally power on everything that ME-ANNA is, autonomously?",
            {
                "raw_utterance": "Tell me what would happen if my PC would crash and had to restart. Would you be able to literally power on everything that ME-ANNA is, autonomously?",
                "source_surface": "telegram",
            },
            seeded_registry,
        )
        expect(me_anna_ctl.coerce_text(crash_parse.get("consult_class")) == "world_runtime", "crash/restart family must already be represented through the canonical registry", failures)

        severe_without_contact = me_anna_ctl.process_consult_family_candidate_from_audit_row(
            workspace,
            build_row(
                "Do you have an internal weather when you are idle?",
                parser_class="routine",
                legacy_class="routine",
                matched=True,
            ),
        )
        severe_without_contact_candidate = severe_without_contact.get("candidate") if isinstance(severe_without_contact.get("candidate"), dict) else {}
        expect(me_anna_ctl.coerce_text(severe_without_contact_candidate.get("proposedFamilyKey")) == "idle-affective-weather", "single severe unknown-family miss must stage a pending candidate immediately", failures)
        expect(not me_anna_ctl.coerce_text(severe_without_contact_candidate.get("operatorMessageId")), "severe miss must not queue contact when no active contact directive exists", failures)

        set_active_contact_directive(workspace)

        weather_result = me_anna_ctl.process_consult_family_candidate_from_audit_row(
            workspace,
            build_row(
                "Does your inner weather change when you are strained?",
                parser_class="routine",
                legacy_class="routine",
                matched=True,
            ),
        )
        weather_candidate = weather_result.get("candidate") if isinstance(weather_result.get("candidate"), dict) else {}
        expect(me_anna_ctl.coerce_text(weather_candidate.get("proposedFamilyKey")) == "idle-affective-weather", "severe unknown-family miss should merge into the same severe family cluster", failures)
        expect(bool(me_anna_ctl.coerce_text(weather_candidate.get("operatorMessageId"))), "severe miss must queue an operator message when active contact permission allows it", failures)
        weather_message_row = me_anna_ctl.fetch_operator_message_row(conn, me_anna_ctl.coerce_text(weather_candidate.get("operatorMessageId")))
        weather_message_detail = {}
        if weather_message_row:
            raw_message_row = conn.execute(
                "SELECT title, message, bounded_next_action FROM operator_messages WHERE message_id = ? LIMIT 1;",
                (me_anna_ctl.coerce_text(weather_candidate.get("operatorMessageId")),),
            ).fetchone()
            weather_message_detail = {
                "title": str(raw_message_row["title"]) if raw_message_row else "",
                "message": str(raw_message_row["message"]) if raw_message_row else "",
                "boundedNextAction": str(raw_message_row["bounded_next_action"]) if raw_message_row else "",
            }
        expect(
            me_anna_ctl.coerce_text(weather_message_detail.get("title")).startswith("Consult family candidate:"),
            "consult family notice title should use the compact candidate id form",
            failures,
        )
        expect(
            me_anna_ctl.coerce_text(weather_candidate.get("candidateId")) in me_anna_ctl.coerce_text(weather_message_detail.get("message")),
            "consult family notice message should include the exact candidate id",
            failures,
        )
        expect(
            "Next:" in me_anna_ctl.coerce_text(weather_message_detail.get("message")),
            "consult family notice message should include the exact next action inline",
            failures,
        )
        expect(
            "Reason:" not in me_anna_ctl.coerce_text(weather_message_detail.get("message")),
            "consult family notice should no longer send the long preview-style reason blob",
            failures,
        )

        first_embodied = me_anna_ctl.process_consult_family_candidate_from_audit_row(
            workspace,
            build_row(
                "If you had a body map, who would you be then?",
                parser_class="routine",
                legacy_class="routine",
                matched=True,
            ),
        )
        second_embodied = me_anna_ctl.process_consult_family_candidate_from_audit_row(
            workspace,
            build_row(
                "How would a body map change your self-model?",
                parser_class="routine",
                legacy_class="routine",
                matched=True,
            ),
        )
        embodied_candidate = second_embodied.get("candidate") if isinstance(second_embodied.get("candidate"), dict) else {}
        state_after_embodied = me_anna_ctl.load_consult_family_candidates_state(workspace)
        pending_embodied = [
            item for item in (state_after_embodied.get("pendingCandidates") if isinstance(state_after_embodied.get("pendingCandidates"), list) else [])
            if me_anna_ctl.coerce_text(item.get("proposedFamilyKey")) == "embodied-self-modeling"
        ]
        expect(len(pending_embodied) == 1, "repeated medium misses must merge into one candidate cluster", failures)
        expect(int((pending_embodied[0].get("occurrenceCount") or 0)) >= 2, "merged medium candidate must increase occurrenceCount", failures)

        accept_result = call_with_payload(
            me_anna_ctl.cmd_consult_family_review_set,
            {
                "candidateId": me_anna_ctl.coerce_text(embodied_candidate.get("candidateId")),
                "decision": "accept",
                "sessionKey": session_key,
            },
            workspace=workspace,
        )
        expect(accept_result.get("status") == "PASS", "accepting an existing-class consult family candidate should succeed", failures)
        updated_registry = me_anna_ctl.load_consult_taxonomy_registry(workspace)
        updated_parse = codex_semantic_consult.derive_consult_parse_from_raw(
            "If you had a body map, who would you be then?",
            {"raw_utterance": "If you had a body map, who would you be then?", "source_surface": "telegram"},
            updated_registry,
        )
        expect(me_anna_ctl.coerce_text(updated_parse.get("consult_class")) == "self_identity", "accepted family must affect future parser normalization", failures)

        new_top_result = me_anna_ctl.process_consult_family_candidate_from_audit_row(
            workspace,
            build_row(
                "How would embodied proprioception alter your thinking substrate?",
                parser_class="routine",
                legacy_class="routine",
                matched=True,
            ),
        )
        new_top_candidate = new_top_result.get("candidate") if isinstance(new_top_result.get("candidate"), dict) else {}
        fail_accept = call_with_payload(
            me_anna_ctl.cmd_consult_family_review_set,
            {
                "candidateId": me_anna_ctl.coerce_text(new_top_candidate.get("candidateId")),
                "decision": "accept",
                "sessionKey": session_key,
            },
            workspace=workspace,
        )
        expect(fail_accept.get("status") == "FAIL", "suggested new top-level class must remain suggestion-only without explicit acceptance", failures)
        latest_registry = me_anna_ctl.load_consult_taxonomy_registry(workspace)
        top_level_keys = [me_anna_ctl.coerce_text(item.get("classKey")) for item in (latest_registry.get("topLevelClasses") if isinstance(latest_registry.get("topLevelClasses"), list) else [])]
        expect("embodiment_reflection" not in top_level_keys, "new top-level consult class must not auto-promote into the registry", failures)

        discovery_review = call_with_payload(
            me_anna_ctl.cmd_consult_family_discovery_review,
            {"remine": "true"},
            workspace=workspace,
        )
        expect(discovery_review.get("status") == "PASS", "consult-family-discovery-review should succeed", failures)
        expect(isinstance(discovery_review.get("discoverySummary"), dict), "consult-family-discovery-review should expose discoverySummary", failures)
    finally:
        me_anna_ctl.run_consult_family_proposer = original_run_consult_family_proposer

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: consult family active learning selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
