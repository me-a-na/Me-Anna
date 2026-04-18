#!/usr/bin/env python3
"""Focused selftest for fail-closed turn-understanding evidence gating."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    contract = core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-ambiguous-1",
            "contractId": "contract-ambiguous-1",
            "semanticFamily": "reply_choice_followup",
            "needsClarification": True,
            "answerSeed": {
                "requiredSubject": "ambiguous frame binding",
                "scopeClass": "ambiguity_acknowledgement",
                "failClosedNotice": "I need to clarify which point you mean before answering.",
            },
            "evidenceRequests": [
                {
                    "requestType": "recent_context_referent",
                    "requestedBy": "reducer",
                    "reason": "Ordinal follow-up needs exact frame binding.",
                    "requiredForCommit": True,
                    "resolutionStatus": "unresolved",
                }
            ],
        }
    )
    rollout_config = core.normalize_turn_understanding_rollout_config(
        {
            "rolloutMode": "authoritative",
            "authoritativeFamilies": ["reply_choice_followup"],
            "failClosedFamilies": [],
        }
    )

    expect(
        core.contract_has_unresolved_required_evidence(contract),
        "contract should report unresolved required evidence",
        failures,
    )
    expect(
        core.turn_understanding_fail_closed_match(contract, rollout_config),
        "authoritative allowlisted family should fail closed when required evidence is unresolved",
        failures,
    )
    expect(
        "clarify" in core.turn_understanding_fail_closed_notice(contract).lower(),
        "fail-closed notice should ask for clarification on ambiguous frame binding",
        failures,
    )

    rollout_meta = core.normalize_turn_understanding_rollout_meta(
        {
            **core.build_turn_understanding_rollout_meta(
                contract,
                rollout_config,
                fallback_used=True,
                fallback_reason="required_evidence_unresolved",
                authoritative_source="fail_closed_block",
                audit_severity="critical",
            ),
            "rolloutMode": "fail_closed",
            "authoritativeSource": "fail_closed_block",
        }
    )
    expect(
        core.coerce_text(rollout_meta.get("authoritativeSource")) == "fail_closed_block",
        "rollout meta should record fail_closed_block source",
        failures,
    )
    expect(
        core.coerce_text(rollout_meta.get("rolloutMode")) == "fail_closed",
        "rollout meta should preserve fail_closed mode",
        failures,
    )

    transport_failure_contract = core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-ordinary-1",
            "contractId": "contract-ordinary-1",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {
                "requiredSubject": "tell me more about that",
                "mustStayAbout": "tell me more about that",
                "mustUseCurrentTruth": True,
            },
        }
    )
    transport_failure_rollout = core.normalize_turn_understanding_rollout_config(
        {
            "rolloutMode": "authoritative",
            "authoritativeFamilies": ["ordinary_execute"],
            "failClosedFamilies": ["ordinary_execute"],
        }
    )
    transport_failure_decision = core.turn_understanding_fail_closed_decision(
        transport_failure_contract,
        transport_failure_rollout,
        {"valid": True, "summary": "ok"},
        {
            "judgeSucceeded": False,
            "fallbackUsed": True,
            "failureClass": "auth_expired",
            "reason": "selected oauth profile is expired",
        },
    )
    expect(
        bool(transport_failure_decision.get("failClosed")),
        "authoritative model transport failure should fail closed",
        failures,
    )
    expect(
        core.coerce_text(transport_failure_decision.get("reason")) == "auth_expired",
        "transport failure should preserve the judge failure class as the fail-closed reason",
        failures,
    )

    identity_fallback_contract = core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-identity-fallback-1",
            "contractId": "contract-identity-fallback-1",
            "semanticFamily": "self_identity",
            "answerSeed": {
                "requiredSubject": "ME-ANNA name meaning readback",
                "requiredSurfaceClass": "current_self_identity",
                "requiredSurfaceId": "me_anna_identity_current",
                "scopeClass": "self_identity_report",
                "mustStayAbout": "Answer from controller-owned identity/doctrine readback.",
                "mustUseCurrentTruth": True,
                "forbiddenDriftClasses": ["provider_persona"],
                "failClosedNotice": "Answer from controller-owned identity truth.",
            },
        }
    )
    identity_fallback_rollout = core.normalize_turn_understanding_rollout_config(
        {
            "rolloutMode": "authoritative",
            "authoritativeFamilies": ["self_identity"],
            "failClosedFamilies": ["self_identity"],
        }
    )
    identity_fallback_decision = core.turn_understanding_fail_closed_decision(
        identity_fallback_contract,
        identity_fallback_rollout,
        {"valid": True, "summary": "ok"},
        {
            "judgeSucceeded": False,
            "fallbackUsed": True,
            "failureClass": "judge_process_failed",
            "reason": "turn understanding judge fell back to heuristic draft",
        },
    )
    expect(
        not bool(identity_fallback_decision.get("failClosed")),
        "controller-owned self-identity deterministic fallback should be allowed to stand instead of fail-closing",
        failures,
    )
    expect(
        bool(identity_fallback_decision.get("fallbackAuthoritativeAllowed")),
        "identity fallback should mark fallbackAuthoritativeAllowed",
        failures,
    )

    if failures:
        raise SystemExit("FAIL turn_understanding_fail_closed_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_fail_closed_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
