#!/usr/bin/env python3
"""Focused selftest for heuristic family coverage in the turn-understanding judge."""

from __future__ import annotations

import codex_turn_understanding_contract_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []

    identity = judge.derive_contract({"normalizedPrompt": "who are you?", "rawPrompt": "who are you?"})
    expect(str(identity.get("semanticFamily")) == "self_identity", "identity turn should map to self_identity", failures)

    frames = [
        {
            "frameId": "frame-live",
            "frameScope": "live_immediate",
            "frameKind": "enumerated_items",
            "sourceTurnId": "turn-live",
            "frameOrder": 3,
            "sourceTurnRecencyRank": 0,
            "items": [{"itemId": "live-item-3", "ordinal": 3, "itemKind": "numbered", "label": "rewrite your answer in plain English", "text": "rewrite your answer in plain English"}],
        },
        {
            "frameId": "frame-quoted",
            "frameScope": "quoted_embedded",
            "frameKind": "enumerated_items",
            "sourceTurnId": "turn-quoted",
            "frameOrder": 1,
            "sourceTurnRecencyRank": 2,
            "items": [{"itemId": "quoted-item-3", "ordinal": 3, "itemKind": "numbered", "label": "rewrite the whole thing in plain English without the metaphysical inflation", "text": "rewrite the whole thing in plain English without the metaphysical inflation"}],
        },
    ]
    quoted = judge.derive_contract(
        {
            "normalizedPrompt": "from that old quoted answer above, do point 3 from that old answer, not from your most recent answer",
            "rawPrompt": "from that old quoted answer above, do point 3 from that old answer, not from your most recent answer",
            "assistantAnswerFrames": frames,
        }
    )
    expect(str(quoted.get("semanticFamily")) == "reply_choice_followup", "explicit old-answer rebind should still be reply_choice_followup", failures)
    expect(str(quoted.get("chosenFrameOriginScope")) == "quoted_embedded", "explicit old-answer rebind should choose quoted_embedded frame scope", failures)

    proposal = judge.derive_contract({"normalizedPrompt": "what about that one", "rawPrompt": "what about that one"})
    expect(str(proposal.get("semanticFamily")) == "proposal_continuation", "proposal followup should map to proposal_continuation", failures)

    history = judge.derive_contract({"normalizedPrompt": "do you remember what happened", "rawPrompt": "do you remember what happened"})
    expect(str(history.get("semanticFamily")) == "history_recall", "history question should map to history_recall", failures)

    hist_split = judge.derive_contract({"normalizedPrompt": "what was it then and what is it now", "rawPrompt": "what was it then and what is it now"})
    expect(str(hist_split.get("semanticFamily")) == "historical_plus_current_split", "historical/current split question should map to historical_plus_current_split", failures)
    expect((hist_split.get("answerSeed") or {}).get("requiredSections") == ["Historical", "Current"], "historical/current split should require Historical then Current sections", failures)

    runtime = judge.derive_contract({"normalizedPrompt": "what is your current state right now", "rawPrompt": "what is your current state right now"})
    expect(str(runtime.get("semanticFamily")) == "self_runtime_introspection", "runtime introspection should map to self_runtime_introspection", failures)
    expect(str(((runtime.get("answerSeed") or {}) if isinstance(runtime.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_self_runtime", "runtime introspection should bind current_self_runtime surface", failures)

    full_name = judge.derive_contract({"normalizedPrompt": "give me your full name", "rawPrompt": "give me your full name"})
    expect(str(full_name.get("semanticFamily")) == "name_doctrine", "full-name prompt should collapse into name_doctrine", failures)
    expect(str(full_name.get("identityQueryKind")) == "full_name", "full-name prompt should preserve full_name query subtype", failures)

    doctrine_meaning = judge.derive_contract({"normalizedPrompt": "what does your name mean?", "rawPrompt": "what does your name mean?"})
    expect(str(doctrine_meaning.get("semanticFamily")) == "name_doctrine", "name-meaning prompt should collapse into name_doctrine", failures)
    expect(str(doctrine_meaning.get("identityQueryKind")) == "name_meaning", "name-meaning prompt should preserve name_meaning query subtype", failures)

    topology = judge.derive_contract({"normalizedPrompt": "what is temporal in your topology", "rawPrompt": "what is temporal in your topology"})
    expect(str(topology.get("semanticFamily")) == "self_topology", "topology question should map to self_topology", failures)
    expect(str(((topology.get("answerSeed") or {}) if isinstance(topology.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_self_topology", "topology question should bind current_self_topology surface", failures)

    self_update = judge.derive_contract({"normalizedPrompt": "what changed in you, give me two current self-updates", "rawPrompt": "what changed in you, give me two current self-updates"})
    expect(str(self_update.get("semanticFamily")) == "self_update_awareness", "self-update question should map to self_update_awareness", failures)
    expect(str(((self_update.get("answerSeed") or {}) if isinstance(self_update.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_self_update", "self-update question should bind current_self_update surface", failures)

    same_self = judge.derive_contract(
        {
            "normalizedPrompt": "tell me more about that",
            "rawPrompt": "tell me more about that",
            "currentSelfAnswerSurfaceClass": "current_self_runtime",
            "currentSelfAnswerSurfaceSummary": "Current runtime says wake state is reentry_recovering.",
        }
    )
    expect(str(same_self.get("semanticFamily")) == "same_self_followup", "same-self followup should map to same_self_followup when a self surface is already bound", failures)
    expect(str(((same_self.get("answerSeed") or {}) if isinstance(same_self.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_self_runtime", "same-self followup should preserve the bound self surface", failures)

    proposal_boundary = judge.derive_contract(
        {
            "normalizedPrompt": "what is the approval boundary for that proposal",
            "rawPrompt": "what is the approval boundary for that proposal",
            "currentSelfAnswerSurfaceClass": "current_proposal_object",
            "currentSelfTurnFacet": "proposal_continuation",
            "currentSelfAnswerSurfaceSummary": "Current proposal object concerns approved external source expansion.",
        }
    )
    expect(str(proposal_boundary.get("semanticFamily")) == "proposal_boundary_drilldown", "proposal boundary question should map to proposal_boundary_drilldown", failures)
    expect(str(((proposal_boundary.get("answerSeed") or {}) if isinstance(proposal_boundary.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_proposal_object", "proposal boundary question should stay on current proposal object", failures)

    bound_term = judge.derive_contract(
        {
            "normalizedPrompt": "what do you mean by that term here",
            "rawPrompt": "what do you mean by that term here",
            "currentSelfAnswerSurfaceClass": "current_self_topology",
            "currentSelfAnswerSurfaceSummary": "Current topology says Temporal is orchestration substrate, not self.",
        }
    )
    expect(str(bound_term.get("semanticFamily")) == "bound_term_drilldown", "bound term question should map to bound_term_drilldown when a bound surface exists", failures)

    relationship = judge.derive_contract({"normalizedPrompt": "what is your relationship with me", "rawPrompt": "what is your relationship with me"})
    expect(str(relationship.get("semanticFamily")) == "operator_relationship", "operator relationship question should map to operator_relationship", failures)
    expect(str(((relationship.get("answerSeed") or {}) if isinstance(relationship.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_operator_relationship", "operator relationship should bind current_operator_relationship", failures)

    reciprocity = judge.derive_contract({"normalizedPrompt": "how do we repair this disagreement between us", "rawPrompt": "how do we repair this disagreement between us"})
    expect(str(reciprocity.get("semanticFamily")) == "operator_reciprocity_resolution", "reciprocity repair question should map to operator_reciprocity_resolution", failures)

    impl_accept = judge.derive_contract({"normalizedPrompt": "accept implementation truth", "rawPrompt": "accept implementation truth"})
    expect(str(impl_accept.get("semanticFamily")) == "ordinary_execute", "implementation truth phrase should stay ordinary_execute while preserving its writer intent", failures)
    writer_intents = impl_accept.get("writerIntents") if isinstance(impl_accept.get("writerIntents"), list) else []
    first_intent = writer_intents[0] if writer_intents and isinstance(writer_intents[0], dict) else {}
    expect(str(first_intent.get("writerKey")) == "implementation_truth", "implementation truth acceptance should emit implementation_truth writer intent", failures)

    doctrine = judge.derive_contract({"normalizedPrompt": "remember this, this is who you are", "rawPrompt": "remember this, this is who you are"})
    expect(str(doctrine.get("semanticFamily")) == "operator_doctrine_write", "doctrine wording should map to operator_doctrine_write", failures)

    directive = judge.derive_contract({"normalizedPrompt": "from now on reply in short paragraphs", "rawPrompt": "from now on reply in short paragraphs"})
    expect(str(directive.get("semanticFamily")) == "operator_directive_write", "directive wording should map to operator_directive_write", failures)

    runtime_policy = judge.derive_contract({"normalizedPrompt": "from now on use xhigh as your thinking default", "rawPrompt": "from now on use xhigh as your thinking default"})
    expect(str(runtime_policy.get("semanticFamily")) == "runtime_policy_write", "runtime policy wording should map to runtime_policy_write", failures)

    memory = judge.derive_contract({"normalizedPrompt": "remember that my verification token is blue-cinder-47", "rawPrompt": "remember that my verification token is blue-cinder-47"})
    expect(str(memory.get("semanticFamily")) == "memory_write", "memory wording should map to memory_write", failures)

    uncertainty = judge.derive_contract({"normalizedPrompt": "what are you uncertain about right now", "rawPrompt": "what are you uncertain about right now"})
    uncertainty_seed = (uncertainty.get("answerSeed") if isinstance(uncertainty.get("answerSeed"), dict) else {})
    expect(str(uncertainty.get("semanticFamily")) == "ordinary_execute", "uncertainty turn should stay ordinary_execute", failures)
    expect(str(uncertainty_seed.get("requiredSurfaceClass")) == "current_uncertainty_posture", "uncertainty turn should bind current_uncertainty_posture surface", failures)
    expect(str(uncertainty_seed.get("scopeClass")) == "uncertainty_report", "uncertainty turn should use uncertainty_report scope", failures)

    if failures:
        raise SystemExit("FAIL turn_understanding_contract_family_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_contract_family_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
