#!/usr/bin/env python3
"""Focused P20 bridge proof: structured Main/CTL intent records Imaginarium traces."""

from __future__ import annotations

from pathlib import Path
import tempfile

import me_anna_ctl_core as core


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def test_structured_family_records_trace() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        workspace = Path(tmp)
        bundle = {
            "turnId": "turn-p20-bridge-001",
            "sessionKey": "agent:main:test",
            "turnUnderstandingContract": {
                "contractId": "contract-p20-bridge-001",
                "semanticOwner": "main_ctl",
                "semanticFamily": "imaginarium_internal_reflection",
                "primaryQuestion": "bounded internal reflection",
                "requiredSurfaces": ["imaginarium_trace_surface", "context_attention_surface"],
                "requiredFactsForAnswer": ["imaginarium_trace:latest", "context_attention:latest"],
                "supportingFacts": ["imaginarium_trace:authority_boundary"],
                "answerSeed": {
                    "requiredSubject": "Use memory depth without over-compressing truth.",
                    "mustStayAbout": "Create internal Imaginarium evidence only.",
                    "forbiddenDriftClasses": ["direct_mutation", "organ_speaker"],
                },
                "candidateVisibleAnswer": "I can keep this as internal evidence only.",
            },
            "turnOrientationFrame": {
                "selectedOrgans": ["backvoice", "11d"],
                "selectedTruthSurfaces": ["imaginarium_trace_surface", "context_attention_surface"],
            },
        }
        result = core.attach_imaginarium_mode_result_from_turn_understanding(workspace, bundle)
        assert_true(result.get("status") == "PASS", f"expected PASS, got {result}")
        state = bundle.get("imaginariumModeState")
        assert_true(isinstance(state, dict) and state.get("available") is True, "state missing")
        proposal = state.get("latestProposal") if isinstance(state, dict) else {}
        assert_true(proposal.get("allowedDirectMutation") is False, "proposal must not allow mutation")
        context = bundle.get("contextAttentionDecision")
        assert_true("sparse_exact_anchors" in (context.get("selectedLanes") or []), "required evidence should select sparse anchors")
        assert_true(bundle.get("imaginariumTraces") and len(bundle["imaginariumTraces"]) == 5, "five trace records expected")


def test_structured_action_request_handoff_only() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        workspace = Path(tmp)
        bundle = {
            "turnId": "turn-p20-bridge-002",
            "sessionKey": "agent:main:test",
            "turnUnderstandingContract": {
                "contractId": "contract-p20-bridge-002",
                "semanticOwner": "main_ctl",
                "semanticFamily": "ordinary_execute",
                "controllerActionRequests": [
                    {
                        "actionClass": "imaginarium_proposal_review",
                        "executorKey": "imaginarium_mode",
                        "proposalAction": "propose_action",
                    }
                ],
                "answerSeed": {
                    "requiredSubject": "Draft a sandbox-only action proposal.",
                    "mustStayAbout": "Route through P19/P18 and do not execute.",
                },
            },
        }
        result = core.attach_imaginarium_mode_result_from_turn_understanding(workspace, bundle)
        assert_true(result.get("status") == "PASS", f"expected PASS, got {result}")
        proposal = bundle["imaginariumModeState"]["latestProposal"]
        assert_true(proposal.get("requiresP19Contract") is True, "action proposal must require P19")
        assert_true(proposal.get("requiresP18Decision") is True, "action proposal must require P18")
        handoff = proposal.get("p19Handoff") if isinstance(proposal.get("p19Handoff"), dict) else {}
        assert_true(handoff.get("status") == "PASS", "P19 handoff must be recorded")
        assert_true(handoff.get("executedMutation") is False, "handoff must not execute mutation")


def test_non_imaginarium_skips() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        bundle = {
            "turnId": "turn-p20-bridge-003",
            "turnUnderstandingContract": {
                "semanticOwner": "main_ctl",
                "semanticFamily": "self_name",
            },
        }
        result = core.attach_imaginarium_mode_result_from_turn_understanding(Path(tmp), bundle)
        assert_true(result.get("status") == "SKIP", f"expected SKIP, got {result}")
        assert_true("imaginariumModeState" not in bundle, "skip must not attach state")


def main() -> int:
    test_structured_family_records_trace()
    test_structured_action_request_handoff_only()
    test_non_imaginarium_skips()
    print("PASS imaginarium_mode_ctl_bridge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
