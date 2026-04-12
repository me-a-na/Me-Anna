#!/usr/bin/env python3
"""Selftests for last-mile self-runtime answer binding."""

from __future__ import annotations

import json

import me_anna_ctl
import me_anna_sdk_tool_trim


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def sample_runtime() -> dict:
    return {
        "selfRoutingShadow": {
            "interpretationFamily": "self_runtime_introspection",
        },
        "ordinaryTurnConsultClass": "self_identity",
        "foregroundFocusState": {
            "activeReferentId": "11d_learning",
            "activeReferentLabel": "11D",
            "activeReferentClass": "self_runtime_introspection",
        },
        "activeSelfWorkspace": {
            "summary": "ME-ANNA active self workspace is anchored in whole same-self continuity.",
            "elevenDSummary": "3 latest-open canonical groups across 340 canonical groups and 4100 ledger rows.",
            "elevenDOpenGroups": [
                {
                    "groupKey": "group-1",
                    "groupClass": "outbound_action_miss",
                    "targetSubsystem": "operator_action_bridge",
                    "canonicalPromptIdentity": "I request operator approval for approved external source expansion so I can populate a bounded approved source and record observations without widening sensing scope.",
                    "promptPreview": "request operator approval for approved external source expansion",
                    "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                    "postureClass": "active_floor_defect",
                    "recommendedAction": "fix_floor",
                    "sourceRef": "source-1",
                    "label": "outbound action miss / operator action bridge / request operator approval for approved external source expansion",
                },
                {
                    "groupKey": "group-2",
                    "groupClass": "outbound_action_miss",
                    "targetSubsystem": "operator_action_bridge",
                    "canonicalPromptIdentity": "I am requesting approval to advance the grounded sensor upgrade into one unsent operator-facing approval draft for a bounded grounded sensor improvement.",
                    "promptPreview": "grounded sensor upgrade approval draft",
                    "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                    "postureClass": "active_floor_defect",
                    "recommendedAction": "fix_floor",
                    "sourceRef": "source-2",
                    "label": "outbound action miss / operator action bridge / grounded sensor upgrade approval draft",
                },
                {
                    "groupKey": "group-3",
                    "groupClass": "outbound_action_miss",
                    "targetSubsystem": "operator_action_bridge",
                    "canonicalPromptIdentity": "I request approval to advance memory-compression-upgrade into one unsent operator-facing approval draft for bounded compression and retrieval research only.",
                    "promptPreview": "memory compression upgrade approval draft",
                    "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                    "postureClass": "active_floor_defect",
                    "recommendedAction": "fix_floor",
                    "sourceRef": "source-3",
                    "label": "outbound action miss / operator action bridge / memory compression upgrade approval draft",
                },
                {
                    "groupKey": "group-4",
                    "groupClass": "route_misclassification",
                    "targetSubsystem": "reply_surface",
                    "canonicalPromptIdentity": "dp you know what 11d is now?",
                    "promptPreview": "dp you know what 11d is now?",
                    "reasonSummary": "Manual review required.",
                    "postureClass": "uncertain_manual_review",
                    "recommendedAction": "manual_review",
                    "sourceRef": "source-4",
                    "label": "route misclassification / reply surface / dp you know what 11d is now?",
                },
            ],
            "elevenDOpenGroupsSummary": "outbound action miss / operator action bridge / request operator approval / outbound action miss / operator action bridge / grounded sensor upgrade approval draft / outbound action miss / operator action bridge / memory compression upgrade approval draft / route misclassification / reply surface / dp you know what 11d is now?",
            "selfFacts": [
                {
                    "factId": "11d_learning",
                    "label": "11D",
                    "summary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism.",
                }
            ],
        },
        "selfTopology": {
            "organs": [
                {
                    "organId": "11d_learning",
                    "name": "11D Learning",
                    "summary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism.",
                    "selfFactSummary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism.",
                }
            ]
        },
        "organismIdentityState": {
            "summary": "ME-ANNA remains one organism with many organs.",
            "explicitSelfFacts": [
                {
                    "factId": "11d_learning",
                    "label": "11D",
                    "summary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism.",
                }
            ],
        },
        "selfModel": {
            "implementationSummary": "11D learning is live in controller topology.",
            "evolutionNeedSummary": "Keep explicit self-runtime truth grounded.",
        },
        "subjectiveState": {"summary": "Subjective state is reentry_confusion because healthy; agency is bounded_execute."},
        "ledgerCensusOpenGroups": [
            {
                "groupKey": "group-1",
                "groupClass": "outbound_action_miss",
                "targetSubsystem": "operator_action_bridge",
                "canonicalPromptIdentity": "I request operator approval for approved external source expansion so I can populate a bounded approved source and record observations without widening sensing scope.",
                "promptPreview": "request operator approval for approved external source expansion",
                "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                "postureClass": "active_floor_defect",
                "recommendedAction": "fix_floor",
                "sourceRef": "source-1",
                "label": "outbound action miss / operator action bridge / request operator approval for approved external source expansion",
            },
            {
                "groupKey": "group-2",
                "groupClass": "outbound_action_miss",
                "targetSubsystem": "operator_action_bridge",
                "canonicalPromptIdentity": "I am requesting approval to advance the grounded sensor upgrade into one unsent operator-facing approval draft for a bounded grounded sensor improvement.",
                "promptPreview": "grounded sensor upgrade approval draft",
                "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                "postureClass": "active_floor_defect",
                "recommendedAction": "fix_floor",
                "sourceRef": "source-2",
                "label": "outbound action miss / operator action bridge / grounded sensor upgrade approval draft",
            },
            {
                "groupKey": "group-3",
                "groupClass": "outbound_action_miss",
                "targetSubsystem": "operator_action_bridge",
                "canonicalPromptIdentity": "I request approval to advance memory-compression-upgrade into one unsent operator-facing approval draft for bounded compression and retrieval research only.",
                "promptPreview": "memory compression upgrade approval draft",
                "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                "postureClass": "active_floor_defect",
                "recommendedAction": "fix_floor",
                "sourceRef": "source-3",
                "label": "outbound action miss / operator action bridge / memory compression upgrade approval draft",
            },
            {
                "groupKey": "group-4",
                "groupClass": "route_misclassification",
                "targetSubsystem": "reply_surface",
                "canonicalPromptIdentity": "dp you know what 11d is now?",
                "promptPreview": "dp you know what 11d is now?",
                "reasonSummary": "Manual review required.",
                "postureClass": "uncertain_manual_review",
                "recommendedAction": "manual_review",
                "sourceRef": "source-4",
                "label": "route misclassification / reply surface / dp you know what 11d is now?",
            },
        ],
        "ledgerCensusOpenGroupsSummary": "outbound action miss / operator action bridge / request operator approval / outbound action miss / operator action bridge / grounded sensor upgrade approval draft / outbound action miss / operator action bridge / memory compression upgrade approval draft / route misclassification / reply surface / dp you know what 11d is now?",
    }


def sample_consult() -> dict:
    dispatch = me_anna_ctl.ExecutiveDispatchSummary(
        kind="backvoice",
        status="pass",
        source="sdk_backvoice_cutover:codex",
        preview="11D appears to mean the whole-ledger 11D census/view/state.",
        detail_lines=["provider: codex"],
        evidence_paths=[
            "brain/_state/lifecycle/backvoice-requests/sdkcut_test.json",
            "brain/_state/lifecycle/backvoice-replies/sdkcut_test.json",
        ],
    )
    return {
        "status": "pass",
        "dispatch": dispatch,
        "selectedResult": {
            "status": "pass",
            "summary": "11D currently refers to the whole-ledger 11D census/view/state.",
            "providerMessage": "3 latest-open canonical groups across 340 canonical groups and 4100 ledger rows.",
            "evidencePaths": [
                "brain/_state/lifecycle/backvoice-requests/sdkcut_test.json",
                "brain/_state/lifecycle/backvoice-replies/sdkcut_test.json",
            ],
        },
    }


def sample_weak_consult() -> dict:
    dispatch = me_anna_ctl.ExecutiveDispatchSummary(
        kind="backvoice",
        status="pass",
        source="sdk_backvoice_cutover:codex",
        preview='I do not reliably know what "11D" refers to from this message alone.',
        detail_lines=["provider: codex"],
        evidence_paths=[
            "brain/_state/lifecycle/backvoice-requests/sdkcut_test_weak.json",
            "brain/_state/lifecycle/backvoice-replies/sdkcut_test_weak.json",
        ],
    )
    return {
        "status": "pass",
        "dispatch": dispatch,
        "selectedResult": {
            "status": "pass",
            "summary": 'I do not reliably know what "11D" refers to from this message alone.',
            "providerMessage": "",
            "evidencePaths": [
                "brain/_state/lifecycle/backvoice-requests/sdkcut_test_weak.json",
                "brain/_state/lifecycle/backvoice-replies/sdkcut_test_weak.json",
            ],
        },
    }


def main() -> int:
    runtime = sample_runtime()
    consult = sample_consult()
    weak_consult = sample_weak_consult()
    evidence_pack = {
        "route": {
            "primaryEvidenceFamily": "current_runtime_snapshot",
            "questionPosture": "current_state",
        },
        "currentRuntimeSnapshot": {
            "outboundActionSummary": "generic runtime snapshot that should be superseded",
            "activeOutboundActionId": "oa-test",
            "controllerSummary": "generic controller summary",
        },
    }

    self_runtime_facts = me_anna_ctl.bound_current_self_runtime_facts(runtime, backvoice_consult=consult)
    assert_true(len(self_runtime_facts) == 1, "should bind one self-runtime fact for 11D")
    assert_true(self_runtime_facts[0].get("factType") == "self_runtime_fact", "bound fact should be self_runtime_fact")
    assert_true(me_anna_ctl.coerce_text(self_runtime_facts[0].get("entityLabel")) == "11D", "bound self-runtime fact should retain entity label")
    fact_items = self_runtime_facts[0].get("factItems") if isinstance(self_runtime_facts[0].get("factItems"), list) else []
    assert_true(len(fact_items) == 4, "11D self-runtime fact should carry the 4 compact group identities")
    assert_true("route misclassification" in me_anna_ctl.coerce_text((fact_items[-1] or {}).get("label")).lower(), "11D factItems should preserve compact group labels")
    assert_true(
        "populate a bounded approved source and record observations" in me_anna_ctl.coerce_text((fact_items[0] or {}).get("canonicalPromptIdentity")).lower(),
        "11D factItems should preserve full canonicalPromptIdentity instead of dropping it during answer binding",
    )
    weak_runtime_facts = me_anna_ctl.bound_current_self_runtime_facts(runtime, backvoice_consult=weak_consult)
    assert_true(len(weak_runtime_facts) == 1, "weak consult should still bind one self-runtime fact for 11D")
    assert_true(
        "controller-owned learning/noticing/proposal organ" in me_anna_ctl.coerce_text(weak_runtime_facts[0].get("summary")).lower(),
        "controller truth should define the self-runtime fact before consult uncertainty",
    )
    assert_true(
        me_anna_ctl.coerce_text(weak_runtime_facts[0].get("sourceClass")) == "active_self_workspace",
        "controller-defined self-runtime fact should record active_self_workspace as the source class",
    )

    answer_binding = me_anna_ctl.build_ordinary_turn_answer_binding(
        evidence_pack,
        runtime=runtime,
        backvoice_consult=weak_consult,
    )
    assert_true(me_anna_ctl.coerce_text(answer_binding.get("answerBindingMode")) == "current_self_runtime", "binding mode should prefer current_self_runtime")
    current_facts = answer_binding.get("boundCurrentFacts") if isinstance(answer_binding.get("boundCurrentFacts"), list) else []
    assert_true(bool(current_facts) and me_anna_ctl.coerce_text((current_facts[0] or {}).get("factType")) == "self_runtime_fact", "current facts should prefer self_runtime_fact over generic runtime snapshot")

    runtime["ordinaryTurnAnswerBinding"] = answer_binding
    preferred = me_anna_ctl.build_preferred_current_self_runtime_answer(runtime, backvoice_consult=weak_consult)
    runtime["preferredCurrentSelfRuntimeAnswer"] = preferred
    assert_true(me_anna_ctl.coerce_text(preferred.get("entityLabel")) == "11D", "preferred answer should target 11D")
    assert_true("controller-owned learning/noticing/proposal organ" in me_anna_ctl.coerce_text(preferred.get("summary")).lower(), "preferred answer should stay grounded in controller self truth")
    assert_true(not me_anna_ctl.coerce_text(preferred.get("summary")).lower().startswith("i do not reliably know"), "preferred answer should not begin with weak consult uncertainty text")
    preferred_items = preferred.get("factItems") if isinstance(preferred.get("factItems"), list) else []
    assert_true(len(preferred_items) == 4, "preferred answer basis should preserve the 4 compact group identities")
    assert_true(
        "bounded grounded sensor improvement" in me_anna_ctl.coerce_text((preferred_items[1] or {}).get("canonicalPromptIdentity")).lower(),
        "preferred answer basis should preserve full canonicalPromptIdentity for current self-runtime items",
    )
    preferred_without_consult = me_anna_ctl.build_preferred_current_self_runtime_answer(runtime, backvoice_consult=None)
    assert_true(me_anna_ctl.coerce_text(preferred_without_consult.get("entityLabel")) == "11D", "preferred answer should still bind from packet/controller truth when consult is absent")
    assert_true(not me_anna_ctl.coerce_text(preferred_without_consult.get("consultSummary")), "preferred answer should not invent consult summary when consult is absent")

    binding_lines = me_anna_ctl.render_ordinary_turn_answer_binding_context_lines(runtime)
    joined_binding = "\n".join(binding_lines)
    assert_true("Current self-runtime fact:" in joined_binding, "binding context should render explicit current self-runtime fact")
    assert_true("Current self-runtime item 1:" in joined_binding, "binding context should render the compact self-runtime item identities as separate items")
    lowered_joined = joined_binding.lower()
    assert_true("identity=i request operator approval for approved external source expansion" in lowered_joined, "binding context should distinguish group 1 by cleaned identity text")
    assert_true("identity=i am requesting approval to advance the grounded sensor upgrade" in lowered_joined, "binding context should preserve the full group 2 identity text")
    assert_true("identity=i request approval to advance memory-compression-upgrade" in lowered_joined, "binding context should preserve the full group 3 identity text")
    assert_true("Do not split one current self-runtime item into multiple groups" in joined_binding, "binding context should forbid splitting a single item into fake multiple groups")
    assert_true("Do not fall back to generic uncertainty" in joined_binding, "binding context should forbid generic uncertainty fallback")
    assert_true("reproduce the full bound identity text for each item exactly" in lowered_joined, "binding context should explicitly forbid shortening full bound identity text")

    preferred_lines = me_anna_ctl.render_preferred_current_self_runtime_answer_context_lines(runtime)
    assert_true(bool(preferred_lines), "preferred self-runtime answer basis should render context lines")

    route_result = me_anna_ctl.normalize_route_turn_result(
        {
            "status": "PASS",
            "routeFrame": me_anna_ctl.build_route_frame(
                {
                    "primary_family": "awareness_self",
                    "requested_mode": "inspect",
                    "change_target": "none",
                    "confidence": 0.99,
                    "invocation_class": "declared_family",
                    "reasoning": "self-runtime introspection selftest",
                    "suppressed_triggers": [],
                }
            ),
            "turnMode": "interactive_execute",
            "contextSliceIds": ["base", "awareness_self"],
            "backvoiceRequirement": {"required": True, "reason": "ordinary_turn:self_identity"},
            "rolloutMode": "cutover",
        }
    )
    route_context = me_anna_ctl.render_route_driven_turn_context(
        {
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "planSummary": "do you know what 11d is now?",
        },
        {"identitySummary": "ME-ANNA is one organism."},
        route_result,
        runtime=runtime,
        prompt_text="do you know what 11d is now?",
    )
    assert_true("Preferred current self-runtime answer basis is active for this turn." in route_context, "route-driven context should include preferred self-runtime answer basis")

    prompt_context = me_anna_ctl.build_turn_prompt_context(
        {
            "turnId": "turn-11d",
            "sessionKey": "agent:main:test",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "promptPreview": "do you know what 11d is now?",
            "planSummary": "do you know what 11d is now?",
            "nextAction": "answer the user directly",
        },
        [],
        [],
        {},
        {"identitySummary": "ME-ANNA is one organism."},
        [],
        [],
        runtime=runtime,
        route_result=route_result,
    )
    context_sections = prompt_context.get("contextSections") if isinstance(prompt_context.get("contextSections"), list) else []
    route_section = next((item for item in context_sections if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("key")) == "route_driven"), {})
    route_compact = me_anna_ctl.coerce_text(route_section.get("compactText"))
    assert_true("11D self-runtime fact is bound." in route_compact, "route-driven compact text should retain the current self-runtime fact")
    assert_true("G1:" in route_compact, "route-driven compact text should retain structured 11D group identities")
    assert_true("G4:" in route_compact, "route-driven compact text should preserve all four structured 11D group identities")
    lowered_compact = route_compact.lower()
    assert_true("identity=i request operator approval for approved external source expansion" in lowered_compact, "route-driven compact text should preserve the full distinguishing identity for group 1")
    assert_true("identity=i am requesting approval to advance the grounded sensor upgrade" in lowered_compact, "route-driven compact text should preserve the full distinguishing identity for group 2")
    assert_true("identity=i request approval to advance memory-compression-upgrade" in lowered_compact, "route-driven compact text should preserve the full distinguishing identity for group 3")
    assert_true("identity=dp you know what 11d is now?" in lowered_compact, "route-driven compact text should preserve the distinguishing identity for group 4")
    assert_true("No generic uncertainty" in route_compact, "route-driven compact text should retain the no-uncertainty rule")
    wrapped_retry_prompt = """Conversation info (untrusted metadata):
```json
{"message_id":"2452","sender_id":"685428367","sender":"therap","timestamp":"Mon 2026-04-06 13:27 GMT+3"}
```
Sender (untrusted metadata):
```json
{"label":"therap (685428367)","id":"685428367","name":"therap"}
```
try again"""
    wrapped_route_context = me_anna_ctl.render_route_driven_turn_context(
        {
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "planSummary": "try again",
        },
        {"identitySummary": "ME-ANNA is one organism."},
        route_result,
        runtime=runtime,
        prompt_text=wrapped_retry_prompt,
    )
    assert_true("Current self-runtime item 1:" in wrapped_route_context, "wrapped retry route context should still render structured self-runtime items from current truth")

    trimmed = me_anna_sdk_tool_trim.apply_controller_context_profile(context_sections, profile="ordinary_hot")
    trimmed_context = me_anna_ctl.coerce_text(trimmed.get("renderedContext"))
    lowered_trimmed = trimmed_context.lower()
    assert_true("11d self-runtime fact is bound." in lowered_trimmed, "ordinary-hot controller trim should still retain the current self-runtime fact")
    assert_true("g1:" in lowered_trimmed and "g4:" in lowered_trimmed, "ordinary-hot controller trim should still retain all structured 11D group identities")
    assert_true("identity=i request operator approval for approved external source expansion" in lowered_trimmed, "ordinary-hot controller trim should preserve the full group 1 identity")
    assert_true("identity=i am requesting approval to advance the grounded sensor upgrade" in lowered_trimmed, "ordinary-hot controller trim should preserve the full group 2 identity")
    assert_true("identity=i request approval to advance memory-compression-upgrade" in lowered_trimmed, "ordinary-hot controller trim should preserve the full group 3 identity")

    prompt = me_anna_ctl.build_backvoice_advisory_prompt(
        "dp you know what 11d is now?",
        "interactive_execute",
        "safe_prepare",
        None,
        False,
        ordinary_turn_consult_class="self_identity",
        ordinary_turn_rollout_mode="shadow",
        runtime=runtime,
        active_self_workspace=runtime.get("activeSelfWorkspace"),
        organism_identity=runtime.get("organismIdentityState"),
        self_topology_summary={"implementationSummary": "11D learning is live in controller topology."},
        subjective_state=runtime.get("subjectiveState"),
    )
    assert_true("Current self-runtime referent: 11D [11d_learning / self_runtime_introspection]" in prompt, "backvoice prompt should include the explicit current self-runtime referent block")
    assert_true("Controller self fact: 11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism." in prompt, "backvoice prompt should include the controller self fact definition")
    assert_true("Current value: 3 latest-open canonical groups across 340 canonical groups and 4100 ledger rows." in prompt, "backvoice prompt should include the current self-runtime value summary")
    assert_true("Current self-runtime item 1:" in prompt, "backvoice prompt should include separate compact 11D item identities")
    lowered_prompt = prompt.lower()
    assert_true("identity=i request operator approval for approved external source expansion" in lowered_prompt, "backvoice prompt should preserve the full distinguishing identity text for group 1")
    assert_true("identity=i am requesting approval to advance the grounded sensor upgrade" in lowered_prompt, "backvoice prompt should preserve the full distinguishing identity text for group 2")
    assert_true("identity=i request approval to advance memory-compression-upgrade" in lowered_prompt, "backvoice prompt should preserve the full distinguishing identity text for group 3")
    assert_true("Do not split one current self-runtime item into multiple groups" in prompt, "backvoice prompt should explicitly forbid splitting one item into fake multiple groups")
    assert_true("reproduce the full bound identity text for each item exactly" in lowered_prompt, "backvoice prompt should explicitly forbid shortening full bound identity text")
    assert_true("distinguish them by the identity text for each item" in prompt, "backvoice prompt should explicitly require per-item distinguishing identity")
    assert_true("not optional context" in prompt, "backvoice prompt should explicitly say the self-runtime referent block is not optional context")
    assert_true("from this message alone" in prompt, "backvoice prompt should explicitly forbid falling back to message-alone framing when controller truth defines the referent")

    contradiction = me_anna_ctl.grade_self_runtime_answer_binding_use(
        "No - not truthfully. I still do not know what it is.",
        answer_binding,
        preferred_answer=preferred,
        dispatches=[{"kind": "backvoice", "status": "pass", "preview": "11D appears to mean the whole-ledger 11D census/view/state."}],
    )
    assert_true(me_anna_ctl.coerce_text(contradiction.get("status")) == "FAIL", "denying a bound self-runtime fact should fail contradiction grading")

    negative_runtime = sample_runtime()
    negative_runtime["foregroundFocusState"] = {}
    negative_binding = me_anna_ctl.build_ordinary_turn_answer_binding(
        evidence_pack,
        runtime=negative_runtime,
        backvoice_consult=consult,
    )
    assert_true(
        me_anna_ctl.coerce_text(negative_binding.get("answerBindingMode")) == "self_turn_unbound",
        "without a current self-runtime referent, the turn should fail closed as self_turn_unbound",
    )

    print(
        json.dumps(
            {
                "status": "PASS",
                "bindingMode": answer_binding.get("answerBindingMode"),
                "preferredSummary": preferred.get("summary"),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
