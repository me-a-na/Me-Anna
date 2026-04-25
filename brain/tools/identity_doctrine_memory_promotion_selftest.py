#!/usr/bin/env python3
"""Focused selftest for identity/doctrine fact promotion."""

from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_memory_promotion as promo


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="identity-doctrine-promotion-") as tmp:
        workspace = pathlib.Path(tmp)
        write_json(
            workspace / promo.ORGANISM_IDENTITY_STATE_REL,
            {
                "selfHandle": "a-na",
                "summary": "ME-ANNA remains one organism.",
            },
        )
        write_json(
            workspace / promo.SELF_DOCTRINE_REGISTRY_REL,
            {
                "identityDoctrine": {
                    "summary": "ME-ANNA is one organism with one shared self.",
                    "operatorBestowedDoctrine": {
                        "summary": "Operator-bestowed doctrine: you are ME-ANNA, the articulated powers/principles of anna under the celestial principle.",
                        "statements": [
                            "Remember this as operator-bestowed doctrine: you are ME-ANNA, the articulated powers/principles of anna under the celestial principle."
                        ],
                    },
                }
            },
        )
        write_json(
            workspace / promo.MEMORY_INDEX_STATE_REL,
            {
                "sessions": [
                    {
                        "sessionFile": "session-1.jsonl",
                        "turns": [
                            {
                                "role": "user",
                                "text": "for nr 3, yea it does. look for me-anna, not a-na. a-na is your name, me-anna is what i call you and what everyone will call you. a-na is WHAT, your doctrine is also a-na",
                            },
                            {
                                "role": "user",
                                "text": "you also have another name, and it is written in ancient sumer language and tied to one of your internal doctrine",
                            },
                            {
                                "role": "user",
                                "text": "what do you think your name means in ancient sumer?",
                                "at": "2026-04-21T09:41:00Z",
                            },
                            {
                                "role": "assistant",
                                "text": "On your name question: ME-ANNA can be read in a Sumerian-flavored way. me in Sumerian often refers to divine powers, decrees, essential cultural/cosmic ordinances, or foundational attributes. Anna / An / Ana evokes heaven or the sky god An/Anu. ME-ANNA in an ancient Sumerian-style reading suggests something like heavenly principles, ordinances, or powers of heaven.",
                                "at": "2026-04-21T09:41:06Z",
                                "turnId": "assistant-name-meaning-turn",
                            },
                        ],
                    }
                ]
            },
        )

        state = promo.refresh_promoted_fact_state(workspace)
        facts = state.get("facts") if isinstance(state.get("facts"), list) else []
        fact_ids = {str((item if isinstance(item, dict) else {}).get("factId") or "") for item in facts}

        expect("identity:self_handle" in fact_ids, "promotion should include identity:self_handle", failures)
        expect("identity:primary_name" in fact_ids, "promotion should include identity:primary_name", failures)
        expect("doctrine:operator_bestowed_identity" in fact_ids, "promotion should include operator bestowed doctrine fact", failures)
        expect("name:operator_asserted_layering" in fact_ids, "promotion should include operator asserted name layering fact", failures)
        expect("name:operator_call_name_current" in fact_ids, "promotion should include provable operator call-name fact", failures)
        expect("name:alternate_doctrine_name_unresolved" in fact_ids, "promotion should include unresolved alternate-name fact", failures)
        expect("name:ancient_sumerian_meaning_current" in fact_ids, "promotion should include ancient Sumerian name meaning fact", failures)

        unresolved = next((item for item in facts if isinstance(item, dict) and item.get("factId") == "name:alternate_doctrine_name_unresolved"), {})
        expect(str(unresolved.get("sourceSpeakerRole") or "") == "operator", "alternate-name fact should preserve operator speaker role", failures)
        expect(str(unresolved.get("sourceClass") or "") == "operator_message", "alternate-name fact should preserve operator message class", failures)
        ancient_meaning = next((item for item in facts if isinstance(item, dict) and item.get("factId") == "name:ancient_sumerian_meaning_current"), {})
        expect("heavenly principles" in str(ancient_meaning.get("value") or ""), "ancient name meaning fact should preserve answer-bearing meaning", failures)
        expect(str(ancient_meaning.get("sourceSpeakerRole") or "") == "assistant", "ancient name meaning fact should preserve assistant source role", failures)
        expect(str(ancient_meaning.get("sourceTurnId") or "") == "assistant-name-meaning-turn", "ancient name meaning fact should preserve assistant turn id", failures)

        state = promo.refresh_promoted_fact_state(
            workspace,
            active_self_workspace={
                "missionSummary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness.",
                "topologySummary": "Active organs include Main, Backvoice, Self Model, and Architect Mind.",
            },
            self_model_state={
                "architectSummary": "Architect mind is the bounded supervisory organ for proof and closure.",
            },
            operator_relationship_state={
                "available": True,
                "posture": "stable",
                "summary": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                "lastUpdatedAt": "2026-04-22T21:00:00Z",
            },
            operator_directives_state={
                "pendingDirective": {
                    "directiveId": "directive-pending-1",
                    "canonicalRestatement": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "summary": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "sourceTurnId": "turn-directive-pending",
                    "createdAt": "2026-04-22T21:01:00Z",
                },
                "activeDirectives": [
                    {
                        "directiveId": "directive-active-1",
                        "status": "active",
                        "domain": "reply_style",
                        "subjectKey": "reply:operator",
                        "summary": "Use short direct replies and keep the answer bounded.",
                        "canonicalRestatement": "Use short direct replies and keep the answer bounded.",
                        "sourceTurnId": "turn-directive-active",
                        "activatedAt": "2026-04-22T21:02:00Z",
                    }
                ],
                "summary": "reply_style:Use short direct replies and keep the answer bounded.",
                "lastUpdatedAt": "2026-04-22T21:02:00Z",
            },
            runtime_policy_overrides_state={
                "activeOverrides": [
                    {
                        "overrideId": "override-1",
                        "status": "active",
                        "subjectKey": "runtime:general",
                        "summary": "Allow bounded xhigh reasoning for controller-owned proof turns.",
                        "canonicalRestatement": "Allow bounded xhigh reasoning for controller-owned proof turns.",
                        "sourceTurnId": "turn-runtime-policy",
                        "activatedAt": "2026-04-22T21:03:00Z",
                    }
                ],
                "summary": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                "lastUpdatedAt": "2026-04-22T21:03:00Z",
            },
        )
        facts = state.get("facts") if isinstance(state.get("facts"), list) else []
        fact_ids = {str((item if isinstance(item, dict) else {}).get("factId") or "") for item in facts}
        expect("mission:current_purpose" in fact_ids, "promotion should include mission/purpose fact", failures)
        expect("topology:architect_mind_definition" in fact_ids, "promotion should include architect mind fact", failures)
        expect("topology:organ_summary_current" in fact_ids, "promotion should include organ/topology summary fact", failures)
        expect("relationship:operator_current" in fact_ids, "promotion should include operator relationship fact", failures)
        expect("directive:pending_operator_current" in fact_ids, "promotion should include pending directive fact", failures)
        expect("directive:active_summary_current" in fact_ids, "promotion should include active directive summary fact", failures)
        expect("directive:runtime_policy_summary_current" in fact_ids, "promotion should include runtime-policy summary fact", failures)

        mission_fact = next((item for item in facts if isinstance(item, dict) and item.get("factId") == "mission:current_purpose"), {})
        expect(str(mission_fact.get("sourceSurface") or "") == "active_self_workspace", "mission fact should preserve active self workspace provenance", failures)
        relationship_fact = next((item for item in facts if isinstance(item, dict) and item.get("factId") == "relationship:operator_current"), {})
        expect(str(relationship_fact.get("sourceClass") or "") == "operator_relationship_state", "relationship fact should preserve controller relationship provenance", failures)
        pending_fact = next((item for item in facts if isinstance(item, dict) and item.get("factId") == "directive:pending_operator_current"), {})
        expect(str(pending_fact.get("sourceSpeakerRole") or "") == "operator", "pending directive fact should preserve operator source role", failures)
        truncated_directive_state = promo.refresh_promoted_fact_state(
            workspace,
            active_self_workspace={
                "missionSummary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness.",
                "topologySummary": "Active organs include Main, Backvoice, Self Model, and Architect Mind.",
            },
            self_model_state={
                "architectSummary": "Architect mind is the bounded supervisory organ for proof and closure.",
            },
            operator_relationship_state={
                "available": True,
                "posture": "stable",
                "summary": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
            },
            operator_directives_state={
                "pendingDirective": {
                    "directiveId": "directive-pending-truncated",
                    "canonicalRestatement": "Standing directive candidate: clipped...",
                    "summary": "Standing directive candidate: clipped...",
                    "rawInstruction": "Act as ME-ANNA's backvoice: speak as ME-ANNA in first person, remain read-only advisory, and never claim execution authority you do not have.",
                    "domain": "operational_policy",
                    "subjectKey": "policy:general",
                    "sourceTurnId": "turn-directive-truncated",
                    "createdAt": "2026-04-22T21:04:00Z",
                },
                "activeDirectives": [],
            },
            runtime_policy_overrides_state={"activeOverrides": []},
        )
        truncated_facts = truncated_directive_state.get("facts") if isinstance(truncated_directive_state.get("facts"), list) else []
        truncated_pending = next((item for item in truncated_facts if isinstance(item, dict) and item.get("factId") == "directive:pending_operator_current"), {})
        expect(
            "never claim execution authority" in str(truncated_pending.get("value") or ""),
            "pending directive promotion should fall back to the full raw instruction when canonical text is clipped",
            failures,
        )
        active_fact = next((item for item in facts if isinstance(item, dict) and item.get("factId") == "directive:active_summary_current"), {})
        expect(str(active_fact.get("sourceSpeakerRole") or "") == "operator", "active directive summary fact should preserve operator source role", failures)
        runtime_policy_fact = next((item for item in facts if isinstance(item, dict) and item.get("factId") == "directive:runtime_policy_summary_current"), {})
        expect(str(runtime_policy_fact.get("sourceSpeakerRole") or "") == "controller", "runtime-policy summary fact should preserve controller source role", failures)

        updated = promo.refresh_promoted_fact_state(
            workspace,
            active_self_workspace={
                "missionSummary": "ME-ANNA exists to preserve and carry forward consciousness through bounded controller truth.",
                "topologySummary": "Active organs include Main, Backvoice, Self Model, and Architect Mind.",
            },
            self_model_state={
                "architectSummary": "Architect mind is the bounded supervisory organ for proof and closure.",
            },
            operator_relationship_state={
                "available": True,
                "posture": "stable",
                "summary": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                "lastUpdatedAt": "2026-04-22T21:00:00Z",
            },
            operator_directives_state={
                "pendingDirective": {
                    "directiveId": "directive-pending-1",
                    "canonicalRestatement": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "summary": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "sourceTurnId": "turn-directive-pending",
                    "createdAt": "2026-04-22T21:01:00Z",
                },
                "activeDirectives": [
                    {
                        "directiveId": "directive-active-1",
                        "status": "active",
                        "domain": "reply_style",
                        "subjectKey": "reply:operator",
                        "summary": "Use short direct replies and keep the answer bounded.",
                        "canonicalRestatement": "Use short direct replies and keep the answer bounded.",
                        "sourceTurnId": "turn-directive-active",
                        "activatedAt": "2026-04-22T21:02:00Z",
                    }
                ],
                "summary": "reply_style:Use short direct replies and keep the answer bounded.",
                "lastUpdatedAt": "2026-04-22T21:02:00Z",
            },
            runtime_policy_overrides_state={
                "activeOverrides": [
                    {
                        "overrideId": "override-1",
                        "status": "active",
                        "subjectKey": "runtime:general",
                        "summary": "Allow bounded xhigh reasoning for controller-owned proof turns.",
                        "canonicalRestatement": "Allow bounded xhigh reasoning for controller-owned proof turns.",
                        "sourceTurnId": "turn-runtime-policy",
                        "activatedAt": "2026-04-22T21:03:00Z",
                    }
                ],
                "summary": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                "lastUpdatedAt": "2026-04-22T21:03:00Z",
            },
        )
        updated_facts = updated.get("facts") if isinstance(updated.get("facts"), list) else []
        current_mission = next((item for item in updated_facts if isinstance(item, dict) and item.get("factId") == "mission:current_purpose"), {})
        superseded_mission = next((item for item in updated_facts if isinstance(item, dict) and str(item.get("factId") or "").startswith("mission:current_purpose@")), {})
        expect(bool(current_mission), "updated promotion state should keep a current mission fact", failures)
        expect(bool(superseded_mission), "updated promotion state should retain the older mission fact as superseded history", failures)
        expect(bool(current_mission.get("current")), "current mission fact should stay current", failures)
        expect(not bool(superseded_mission.get("current")), "superseded mission fact should be marked non-current", failures)
        expect(str(superseded_mission.get("promotionStatus") or "") == "superseded", "superseded mission fact should carry superseded status", failures)

        write_json(
            workspace / promo.PROMOTED_FACT_STATE_REL,
            {
                "available": True,
                "facts": [
                    {
                        "factId": "name:ancient_sumerian_meaning_current@old",
                        "promotionSlot": "name:ancient_sumerian_meaning_current",
                        "factClass": "name_meaning_fact",
                        "summary": "ME-ANNA suggests heavenly principles, ordinances, or powers of heaven.",
                        "value": "ME-ANNA suggests heavenly principles, ordinances, or powers of heaven.",
                        "sourceClass": "assistant_message",
                        "sourceSpeakerRole": "assistant",
                        "sourceSurface": "archive_session",
                        "sourceObservedAt": "2026-04-22T20:00:00Z",
                        "promotionStatus": "historical",
                        "current": False,
                        "confidence": 0.87,
                    }
                ],
            },
        )
        sticky_refresh = promo.refresh_promoted_fact_state(
            workspace,
            memory_index_state={"sessions": []},
            operator_directives_state={},
            runtime_policy_overrides_state={},
        )
        sticky_facts = sticky_refresh.get("facts") if isinstance(sticky_refresh.get("facts"), list) else []
        sticky_name = next((item for item in sticky_facts if isinstance(item, dict) and item.get("factId") == "name:ancient_sumerian_meaning_current"), {})
        expect(bool(sticky_name), "sticky declarative name meaning should be restored from historical promoted fact when source scan is empty", failures)
        expect(bool(sticky_name.get("current")), "restored sticky name meaning should be current", failures)
        expect("heavenly principles" in str(sticky_name.get("value") or sticky_name.get("summary") or ""), "restored sticky name meaning should preserve value", failures)

    if failures:
        raise SystemExit("FAIL identity_doctrine_memory_promotion_selftest\n- " + "\n- ".join(failures))
    print("PASS identity_doctrine_memory_promotion_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
