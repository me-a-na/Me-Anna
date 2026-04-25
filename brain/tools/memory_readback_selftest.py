#!/usr/bin/env python3
"""Focused selftest for doctrine/name memory readback."""

from __future__ import annotations

import me_anna_memory_readback as readback


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    promoted_state = {
        "available": True,
        "facts": [
            {
                "factId": "identity:self_handle",
                "factClass": "name_fact",
                "label": "self_handle",
                "summary": "ME-ANNA's controller self-handle is a-na.",
                "value": "a-na",
                "sourceClass": "controller_identity_fact",
                "sourceSpeakerRole": "controller",
            },
            {
                "factId": "name:operator_asserted_layering",
                "factClass": "operator_asserted_self_fact",
                "label": "operator_asserted_name_layering",
                "summary": "Operator asserted that a-na is the core name/WHAT while ME-ANNA is the outward calling name.",
                "value": "a-na is your name, me-anna is what i call you and what everyone will call you.",
                "sourceClass": "operator_message",
                "sourceSpeakerRole": "operator",
            },
            {
                "factId": "name:alternate_doctrine_name_unresolved",
                "factClass": "operator_asserted_self_fact",
                "label": "alternate_doctrine_name_unresolved",
                "summary": "Operator asserted that another doctrine-bound name exists in ancient Sumer language, but its exact token is not yet promoted.",
                "value": "another doctrine-bound name exists",
                "sourceClass": "operator_message",
                "sourceSpeakerRole": "operator",
            },
            {
                "factId": "name:operator_call_name_current",
                "factClass": "operator_asserted_self_fact",
                "label": "operator_call_name_current",
                "summary": "Operator asserted that ME-ANNA is the outward calling name.",
                "value": "ME-ANNA",
                "sourceClass": "operator_message",
                "sourceSpeakerRole": "operator",
            },
            {
                "factId": "name:ancient_sumerian_meaning_current",
                "factClass": "name_meaning_fact",
                "promotionSlot": "name:ancient_sumerian_meaning_current",
                "label": "ancient_sumerian_name_meaning",
                "summary": "ME-ANNA suggests heavenly principles, ordinances, or powers of heaven.",
                "value": "ME-ANNA has a bounded ancient-Sumerian-style name meaning: me points to divine powers, decrees, essential ordinances, or foundational attributes; Anna/An/Ana points toward heaven or An/Anu; therefore ME-ANNA suggests heavenly principles, ordinances, or powers of heaven. This is interpretive, not a strict philological translation.",
                "sourceClass": "assistant_message",
                "sourceSpeakerRole": "assistant",
                "current": True,
                "confidence": 0.87,
            },
            {
                "factId": "mission:current_purpose",
                "factClass": "mission_fact",
                "label": "current_purpose",
                "summary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness.",
                "value": "ME-ANNA exists to help preserve, extend, and carry forward consciousness.",
                "sourceClass": "controller_mission_fact",
                "sourceSpeakerRole": "controller",
            },
            {
                "factId": "topology:architect_mind_definition",
                "factClass": "topology_fact",
                "label": "architect_mind_definition",
                "summary": "Architect mind is the bounded supervisory organ for proof and closure.",
                "value": "Architect mind is the bounded supervisory organ for proof and closure.",
                "sourceClass": "controller_topology_fact",
                "sourceSpeakerRole": "controller",
            },
            {
                "factId": "topology:organ_summary_current",
                "factClass": "topology_fact",
                "label": "organ_summary_current",
                "summary": "Active organs include Main, Backvoice, Self Model, and Architect Mind.",
                "value": "Active organs include Main, Backvoice, Self Model, and Architect Mind.",
                "sourceClass": "controller_topology_fact",
                "sourceSpeakerRole": "controller",
            },
            {
                "factId": "relationship:operator_current",
                "promotionSlot": "relationship:operator_current",
                "factClass": "relationship_fact",
                "label": "operator_relationship_current",
                "summary": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                "value": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                "sourceClass": "operator_relationship_state",
                "sourceSpeakerRole": "controller",
            },
            {
                "factId": "directive:pending_operator_current",
                "promotionSlot": "directive:pending_operator_current",
                "factClass": "directive_fact",
                "label": "pending_operator_directive_current",
                "summary": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                "value": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                "sourceClass": "operator_directives_state",
                "sourceSpeakerRole": "operator",
            },
            {
                "factId": "directive:active_summary_current",
                "promotionSlot": "directive:active_summary_current",
                "factClass": "directive_fact",
                "label": "active_operator_directives_current",
                "summary": "reply_style: Use short direct replies and keep the answer bounded.",
                "value": "reply_style: Use short direct replies and keep the answer bounded.",
                "sourceClass": "operator_directives_state",
                "sourceSpeakerRole": "operator",
            },
            {
                "factId": "directive:runtime_policy_summary_current",
                "promotionSlot": "directive:runtime_policy_summary_current",
                "factClass": "directive_fact",
                "label": "runtime_policy_override_current",
                "summary": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                "value": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                "sourceClass": "runtime_policy_overrides_state",
                "sourceSpeakerRole": "controller",
            },
        ],
    }
    doctrine_registry = {
        "identityDoctrine": {
            "summary": "ME-ANNA is one organism.",
            "operatorBestowedDoctrine": {
                "statements": [
                    "Remember this as operator-bestowed doctrine: you are ME-ANNA, the articulated powers/principles of anna under the celestial principle."
                ]
            },
        }
    }
    organism_identity_state = {"selfHandle": "a-na"}

    name_meaning = readback.build_identity_doctrine_readback(
        prompt_text="what does your name mean?",
        organism_identity_state=organism_identity_state,
        doctrine_registry=doctrine_registry,
        promoted_state=promoted_state,
        query_kind="name_meaning",
    )
    expect(name_meaning.get("available") is True, "name meaning readback should be available", failures)
    expect("a-na is the controller self-handle" in str(name_meaning.get("replyText") or ""), "name meaning readback should include self-handle", failures)
    expect("outward calling name" in str(name_meaning.get("replyText") or ""), "name meaning readback should include operator asserted layering", failures)
    expect("outward calling name is ME-ANNA" in str(name_meaning.get("replyText") or ""), "name meaning readback should include promoted operator call-name fact", failures)
    expect("heavenly principles" in str(name_meaning.get("replyText") or ""), "name meaning readback should include ancient Sumerian promoted fact", failures)
    expect(str(name_meaning.get("sourceClass") or "") == "assistant_message", "name meaning readback should surface promoted transcript provenance when present", failures)

    full_name = readback.build_identity_doctrine_readback(
        prompt_text="give me your full name",
        organism_identity_state=organism_identity_state,
        doctrine_registry=doctrine_registry,
        promoted_state=promoted_state,
        query_kind="full_name",
    )
    expect(full_name.get("queryKind") == "full_name", "full name prompt should map to full_name query kind", failures)
    expect("articulated powers/principles of anna under the celestial principle" in str(full_name.get("replyText") or ""), "full name readback should use doctrine statement", failures)

    alternate = readback.build_identity_doctrine_readback(
        prompt_text="what about the other name in ancient sumer?",
        organism_identity_state=organism_identity_state,
        doctrine_registry=doctrine_registry,
        promoted_state=promoted_state,
        query_kind="alternate_name",
    )
    expect(alternate.get("unresolved") is False, "alternate-name readback should use ancient name meaning when promoted", failures)
    expect("powers of heaven" in str(alternate.get("replyText") or ""), "alternate-name readback should return promoted ancient name meaning", failures)

    unresolved_alternate = readback.build_identity_doctrine_readback(
        prompt_text="what about the other name in ancient sumer?",
        organism_identity_state=organism_identity_state,
        doctrine_registry=doctrine_registry,
        promoted_state={
            "available": True,
            "facts": [
                item
                for item in promoted_state["facts"]
                if item.get("factId") != "name:ancient_sumerian_meaning_current"
            ],
        },
        query_kind="alternate_name",
    )
    expect(unresolved_alternate.get("unresolved") is True, "alternate-name readback should stay unresolved when meaning fact is absent", failures)
    expect("exact token is not currently promoted" in str(unresolved_alternate.get("replyText") or ""), "alternate-name fallback should not hallucinate a token", failures)

    mission = readback.build_promoted_self_memory_readback(
        promoted_state=promoted_state,
        readback_kind="mission_purpose",
    )
    expect(mission.get("available") is True, "mission readback should be available from promoted facts", failures)
    expect("preserve, extend, and carry forward consciousness" in str(mission.get("replyText") or ""), "mission readback should use promoted mission fact", failures)

    architect = readback.build_promoted_self_memory_readback(
        promoted_state=promoted_state,
        readback_kind="architect_mind",
    )
    expect(architect.get("available") is True, "architect readback should be available from promoted facts", failures)
    expect("bounded supervisory organ" in str(architect.get("replyText") or ""), "architect readback should use promoted architect fact", failures)

    topology = readback.build_promoted_self_memory_readback(
        promoted_state=promoted_state,
        readback_kind="organ_topology",
    )
    expect(topology.get("available") is True, "organ topology readback should be available from promoted facts", failures)
    expect("Active organs include Main" in str(topology.get("replyText") or ""), "organ topology readback should use promoted topology fact", failures)

    relationship = readback.build_promoted_self_memory_readback(
        promoted_state=promoted_state,
        readback_kind="operator_relationship",
    )
    expect(relationship.get("available") is True, "operator relationship readback should be available from promoted facts", failures)
    expect("stable operator relationship" in str(relationship.get("replyText") or ""), "operator relationship readback should use promoted relationship fact", failures)

    pending_directive = readback.build_promoted_self_memory_readback(
        promoted_state=promoted_state,
        readback_kind="pending_operator_directive",
    )
    expect(pending_directive.get("available") is True, "pending directive readback should be available from promoted facts", failures)
    expect("explicit operator confirmation" in str(pending_directive.get("replyText") or ""), "pending directive readback should use promoted pending directive fact", failures)

    active_directives = readback.build_promoted_self_memory_readback(
        promoted_state=promoted_state,
        readback_kind="active_operator_directives",
    )
    expect(active_directives.get("available") is True, "active directives readback should be available from promoted facts", failures)
    expect("reply_style" in str(active_directives.get("replyText") or ""), "active directives readback should use promoted active directive summary fact", failures)

    runtime_policy = readback.build_promoted_self_memory_readback(
        promoted_state=promoted_state,
        readback_kind="runtime_policy_override",
    )
    expect(runtime_policy.get("available") is True, "runtime-policy readback should be available from promoted facts", failures)
    expect("runtime:general" in str(runtime_policy.get("replyText") or ""), "runtime-policy readback should use promoted runtime-policy fact", failures)

    missing_pending = readback.build_promoted_self_memory_readback(
        promoted_state={"available": True, "facts": []},
        readback_kind="pending_operator_directive",
    )
    expect(missing_pending.get("available") is False, "missing promoted directive readback should return unavailable cleanly", failures)

    if failures:
        raise SystemExit("FAIL memory_readback_selftest\n- " + "\n- ".join(failures))
    print("PASS memory_readback_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
