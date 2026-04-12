#!/usr/bin/env python3
"""Focused selftest for 11D sourceRef-based canonical prompt identity recovery."""

from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_11d
import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="learning-11d-identity-recovery-"))
    turn_id = "turn-source-ref-001"
    debug_bundle = {
        "kind": "me_anna_debug_context_v1",
        "available": True,
        "turnId": turn_id,
        "codexTemporalDirective": {
            "input": {
                "raw_utterance": (
                    "Replied message (untrusted, for context):\n```json\n"
                    "{\n"
                    '  "sender_label": "Me-Anna",\n'
                    '  "body": "I request operator approval for approved external source expansion so I can populate a bounded approved source and record observations without widening sensing scope."\n'
                    "}\n```\n\nwhat would this help you with?"
                )
            }
        },
    }
    write_json(workspace / core.DEBUG_CONTEXT_DIR_REL / f"{turn_id}.json", debug_bundle)

    record = {
        "sourceLane": "main",
        "sessionKey": "agent:main:telegram:direct:685428367",
        "turnId": turn_id,
        "sourceRef": turn_id,
        "opportunityClass": "outbound_action_miss",
        "targetSubsystem": "operator_action_bridge",
        "candidateClass": "reply_surface_overlay",
        "rawPromptPreview": 'Replied message (untrusted, for context): ```json { "sender_label": "Me-Anna", "body": "I request operator approval for approved external source expansion so...',
        "expectedBehavior": {"transportClass": "operator_action_bridge"},
        "actualBehavior": {"decisionSource": "semantic_parser"},
        "evidenceRefs": ["brain/_state/lifecycle/debug-context/turn-source-ref-001.json"],
        "trustTier": "tier1_main_truth",
        "severity": "high",
        "retryEligible": False,
        "sameSessionRetryClass": "none",
        "openedAt": "2026-04-05T08:55:37Z",
        "status": "open",
    }

    classified = core.classify_11d_census_group(workspace, record)
    recovered_identity = str(classified.get("canonicalPromptIdentity") or "")
    expect(
        "I request operator approval for approved external source expansion so I can populate a bounded approved source and record observations without widening sensing scope."
        in recovered_identity,
        "classify_11d_census_group should recover full canonicalPromptIdentity from the sourceRef debug-context bundle",
        failures,
    )
    retry_debug_bundle = {
        "kind": "me_anna_debug_context_v1",
        "available": True,
        "turnId": "turn-source-ref-002",
        "codexTemporalDirective": {
            "input": {
                "raw_utterance": "dp you know what 11d is now?"
            }
        },
        "context": 'First reply line: "Inner check: consulted_backvoice + controller_truth (self_identity, shadow)." Continuity summary retained without repeated historical residue.',
    }
    write_json(workspace / core.DEBUG_CONTEXT_DIR_REL / "turn-source-ref-002.json", retry_debug_bundle)
    recovered_retry_identity = core.recover_census_prompt_identity_from_source_ref(
        workspace,
        "turn-source-ref-002",
        fallback_prompt_preview="dp you know what 11d is now?",
    )
    expect(
        recovered_retry_identity == "dp you know what 11d is now?",
        "sourceRef recovery should keep the highest-priority raw operator utterance instead of falling through to lower-priority context text",
        failures,
    )

    normalized_identity = me_anna_11d.normalize_census_group_identity(classified)
    recovered_prompt = str(normalized_identity.get("promptPreview") or "")
    expect(
        "without widening sensing scope." in recovered_prompt,
        "normalize_census_group_identity should prefer the recovered canonicalPromptIdentity over the preview-limited rawPromptPreview",
        failures,
    )

    compact_identity = core.compact_self_runtime_item_identity(normalized_identity, preview_limit=400)
    expect(
        "without widening sensing scope." in compact_identity,
        "compact_self_runtime_item_identity should keep the recovered full identity text when the preview budget allows it",
        failures,
    )

    if failures:
        raise SystemExit("FAIL learning_11d_identity_recovery_selftest\n- " + "\n- ".join(failures))
    print("PASS learning_11d_identity_recovery_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
