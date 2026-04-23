#!/usr/bin/env python3
"""Focused selftest for controller use of promoted relationship/directive facts."""

from __future__ import annotations

import me_anna_ctl_core


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    promoted_runtime = {
        "identityDoctrinePromotedFactsState": {
            "available": True,
            "facts": [
                {
                    "factId": "relationship:operator_current",
                    "promotionSlot": "relationship:operator_current",
                    "factClass": "relationship_fact",
                    "summary": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                    "value": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                    "sourceClass": "operator_relationship_state",
                    "sourceSpeakerRole": "controller",
                    "current": True,
                },
                {
                    "factId": "directive:pending_operator_current",
                    "promotionSlot": "directive:pending_operator_current",
                    "factClass": "directive_fact",
                    "summary": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "value": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "sourceClass": "operator_directives_state",
                    "sourceSpeakerRole": "operator",
                    "current": True,
                },
                {
                    "factId": "directive:active_summary_current",
                    "promotionSlot": "directive:active_summary_current",
                    "factClass": "directive_fact",
                    "summary": "reply_style: Use short direct replies and keep the answer bounded.",
                    "value": "reply_style: Use short direct replies and keep the answer bounded.",
                    "sourceClass": "operator_directives_state",
                    "sourceSpeakerRole": "operator",
                    "current": True,
                },
                {
                    "factId": "directive:runtime_policy_summary_current",
                    "promotionSlot": "directive:runtime_policy_summary_current",
                    "factClass": "directive_fact",
                    "summary": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                    "value": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                    "sourceClass": "runtime_policy_overrides_state",
                    "sourceSpeakerRole": "controller",
                    "current": True,
                },
            ],
        },
        "operatorRelationshipState": {
            "available": True,
            "posture": "strained",
            "summary": "Fallback relationship summary that should not win when a promoted fact exists.",
        },
        "operatorDirectivesState": {
            "available": True,
            "directives": [
                {
                    "directiveId": "directive-pending-1",
                    "status": "pending_confirmation",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "canonicalRestatement": "Fallback pending directive summary that should not win.",
                    "summary": "Fallback pending directive summary that should not win.",
                },
                {
                    "directiveId": "directive-active-1",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "Fallback active directive summary that should not win.",
                },
            ],
            "pendingDirective": {
                "directiveId": "directive-pending-1",
                "canonicalRestatement": "Fallback pending directive summary that should not win.",
                "summary": "Fallback pending directive summary that should not win.",
                "domain": "contact_initiation",
                "subjectKey": "contact:operator",
            },
            "activeDirectives": [
                {
                    "directiveId": "directive-active-1",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "Fallback active directive summary that should not win.",
                }
            ],
            "summary": "Fallback active directive summary that should not win.",
        },
        "operatorDirectiveRuntimePolicy": {
            "active": True,
            "summary": "Fallback runtime policy summary that should not win.",
        },
        "runtimePolicyOverridesState": {
            "available": True,
            "activeOverrides": [
                {
                    "overrideId": "override-1",
                    "status": "active",
                    "subjectKey": "runtime:general",
                    "summary": "Fallback runtime policy summary that should not win.",
                }
            ],
            "summary": "Fallback runtime policy summary that should not win.",
        },
    }

    relationship = me_anna_ctl_core.build_promoted_controller_memory_readback(
        promoted_runtime,
        readback_kind="operator_relationship",
    )
    require("stable operator relationship" in str(relationship.get("replyText") or ""), "controller relationship readback should prefer promoted fact")

    pending = me_anna_ctl_core.build_promoted_controller_memory_readback(
        promoted_runtime,
        readback_kind="pending_operator_directive",
    )
    require("explicit operator confirmation" in str(pending.get("replyText") or ""), "controller pending directive readback should prefer promoted fact")

    active = me_anna_ctl_core.build_promoted_controller_memory_readback(
        promoted_runtime,
        readback_kind="active_operator_directives",
    )
    require("reply_style" in str(active.get("replyText") or ""), "controller active-directive readback should prefer promoted fact")

    runtime_policy = me_anna_ctl_core.build_promoted_controller_memory_readback(
        promoted_runtime,
        readback_kind="runtime_policy_override",
    )
    require("runtime:general" in str(runtime_policy.get("replyText") or ""), "controller runtime-policy readback should prefer promoted fact")

    fallback_runtime = {
        "operatorRelationshipState": {
            "available": True,
            "posture": "repairing",
            "summary": "Fallback controller relationship summary.",
        },
        "operatorDirectivesState": {
            "available": True,
            "directives": [
                {
                    "directiveId": "directive-pending-2",
                    "status": "pending_confirmation",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "canonicalRestatement": "Fallback pending directive summary.",
                    "summary": "Fallback pending directive summary.",
                },
                {
                    "directiveId": "directive-active-2",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "reply_style: Fallback active directive summary.",
                },
            ],
            "pendingDirective": {
                "directiveId": "directive-pending-2",
                "canonicalRestatement": "Fallback pending directive summary.",
                "summary": "Fallback pending directive summary.",
                "domain": "reply_style",
                "subjectKey": "reply:operator",
            },
            "activeDirectives": [
                {
                    "directiveId": "directive-active-2",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "reply_style: Fallback active directive summary.",
                }
            ],
            "summary": "reply_style: Fallback active directive summary.",
        },
        "runtimePolicyOverridesState": {
            "available": True,
            "activeOverrides": [
                {
                    "overrideId": "override-2",
                    "status": "active",
                    "subjectKey": "runtime:general",
                    "summary": "Active runtime policy overrides: runtime:general: Fallback runtime policy summary.",
                }
            ],
            "summary": "Active runtime policy overrides: runtime:general: Fallback runtime policy summary.",
        },
    }
    fallback_relationship = me_anna_ctl_core.build_promoted_controller_memory_readback(
        fallback_runtime,
        readback_kind="operator_relationship",
    )
    require("Fallback controller relationship summary." in str(fallback_relationship.get("replyText") or ""), "controller relationship readback should fall back cleanly when no promoted fact exists")

    directive_lines = me_anna_ctl_core.render_operator_directive_context_lines(
        promoted_runtime,
        {"turnId": "directive-pending-1"},
    )
    joined_lines = "\n".join(directive_lines)
    require("Wait for explicit operator confirmation before sending contact outside the current thread." in joined_lines, "directive context lines should surface promoted pending directive text")
    require("reply_style: Use short direct replies and keep the answer bounded." in joined_lines, "directive context lines should surface promoted active directive text")
    require("runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns." in joined_lines, "directive context lines should surface promoted runtime-policy text")

    print("PASS controller_relationship_directive_readback_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL controller_relationship_directive_readback_selftest\n- {exc}")
