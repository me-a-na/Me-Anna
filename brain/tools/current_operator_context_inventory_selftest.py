#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_controller_context_inventory as inventory_mod


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="operator-context-inventory-") as tmp:
        workspace = pathlib.Path(tmp)
        inventory = inventory_mod.compile_current_operator_context_inventory(
            {
                "identityDoctrinePromotedFactsState": {
                    "available": True,
                    "facts": [
                        {
                            "factId": "relationship:operator_current",
                            "promotionSlot": "relationship:operator_current",
                            "factClass": "relationship_fact",
                            "summary": "We are in a stable operator relationship grounded by reciprocity.",
                            "value": "We are in a stable operator relationship grounded by reciprocity.",
                            "sourceClass": "operator_relationship_state",
                            "sourceSpeakerRole": "controller",
                            "current": True,
                        },
                        {
                            "factId": "directive:pending_operator_current",
                            "promotionSlot": "directive:pending_operator_current",
                            "factClass": "directive_fact",
                            "summary": "Wait for explicit confirmation before sending contact outside the current thread.",
                            "value": "Wait for explicit confirmation before sending contact outside the current thread.",
                            "sourceClass": "operator_directives_state",
                            "sourceSpeakerRole": "operator",
                            "current": True,
                        },
                        {
                            "factId": "directive:active_summary_current",
                            "promotionSlot": "directive:active_summary_current",
                            "factClass": "directive_fact",
                            "summary": "reply_style: Use short direct replies.",
                            "value": "reply_style: Use short direct replies.",
                            "sourceClass": "operator_directives_state",
                            "sourceSpeakerRole": "operator",
                            "current": True,
                        },
                        {
                            "factId": "directive:runtime_policy_summary_current",
                            "promotionSlot": "directive:runtime_policy_summary_current",
                            "factClass": "directive_fact",
                            "summary": "Active runtime policy overrides: runtime:general: Allow bounded xhigh.",
                            "value": "Active runtime policy overrides: runtime:general: Allow bounded xhigh.",
                            "sourceClass": "runtime_policy_overrides_state",
                            "sourceSpeakerRole": "controller",
                            "current": True,
                        },
                    ],
                }
            },
            workspace=workspace,
        )
        expect(bool(inventory.get("available")), "context inventory should be available when promoted relationship/directive facts exist", failures)
        expect(bool(inventory.get("contextInventoryId")), "context inventory should expose contextInventoryId", failures)
        relationship = inventory.get("operatorRelationship") if isinstance(inventory.get("operatorRelationship"), dict) else {}
        expect(str(relationship.get("currentSummary") or "").startswith("We are in a stable operator relationship"), "relationship summary should be compiled from promoted relationship fact", failures)
        directives = inventory.get("directives") if isinstance(inventory.get("directives"), dict) else {}
        pending = directives.get("pendingCurrent") if isinstance(directives.get("pendingCurrent"), list) else []
        active = directives.get("activeSummaryCurrent") if isinstance(directives.get("activeSummaryCurrent"), list) else []
        runtime_policy = directives.get("runtimePolicySummaryCurrent") if isinstance(directives.get("runtimePolicySummaryCurrent"), list) else []
        expect(bool(pending), "pending directive should materialize into context inventory", failures)
        expect(bool(active), "active directives should materialize into context inventory", failures)
        expect(bool(runtime_policy), "runtime policy should materialize into context inventory", failures)
        expect(str((pending[0] if pending else {}).get("sourceSpeakerRole") or "") == "operator", "pending directive should preserve operator source role", failures)
        expect(str((runtime_policy[0] if runtime_policy else {}).get("sourceSpeakerRole") or "") == "controller", "runtime policy should preserve controller source role", failures)

        fallback_inventory = inventory_mod.compile_current_operator_context_inventory(
            {
                "operatorRelationshipState": {"summary": "Fallback relationship summary.", "posture": "stable"},
                "operatorDirectivesState": {
                    "pendingDirective": {"directiveId": "d1", "canonicalRestatement": "Fallback pending directive."},
                    "activeDirectives": [{"directiveId": "d2", "summary": "Fallback active directive.", "domain": "reply_style"}],
                    "summary": "reply_style:Fallback active directive.",
                },
                "runtimePolicyOverridesState": {
                    "activeOverrides": [{"overrideId": "o1", "summary": "Fallback runtime policy.", "subjectKey": "runtime:general"}],
                    "summary": "Active runtime policy overrides: runtime:general: Fallback runtime policy.",
                },
            },
            workspace=workspace,
        )
        fallback_relationship = fallback_inventory.get("operatorRelationship") if isinstance(fallback_inventory.get("operatorRelationship"), dict) else {}
        expect(str(fallback_relationship.get("currentSummary") or "") == "Fallback relationship summary.", "context inventory should fall back to runtime relationship summary when promoted fact is absent", failures)

    if failures:
        raise SystemExit("FAIL current_operator_context_inventory_selftest\n- " + "\n- ".join(failures))
    print("PASS current_operator_context_inventory_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
