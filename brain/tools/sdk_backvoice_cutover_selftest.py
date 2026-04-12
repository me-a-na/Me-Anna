#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import tempfile

import backvoice_gateway
import me_anna_ctl_core
import me_anna_sdk_backvoice_cutover
import me_anna_sdk_gateway
import me_anna_sdk_registry
from compaction_truth_selftest import call_with_payload

PRIMARY = "agent:main:telegram:direct:685428367"


def expect(ok: bool, msg: str, failures: list[str]) -> None:
    if not ok:
        failures.append(msg)


def reset_state(workspace: pathlib.Path) -> None:
    me_anna_sdk_registry.write_sdk_runtime_state(workspace, me_anna_sdk_registry.default_sdk_runtime_state())


def seed_family(gate: str, *, clean: int, turns: int | None = None, fails: int = 0, fallback: int = 0) -> dict[str, object]:
    return {
        "gateState": gate,
        "auditSampleGoal": 10,
        "cutoverTurnCount": turns if turns is not None else clean,
        "cleanCutoverTurnCount": clean,
        "fallbackCount": fallback,
        "auditMismatchCount": 0,
        "auditVisibleLeakCount": 0,
        "auditArtifactLeakCount": 0,
        "auditResidueCount": 0,
        "consecutivePrimaryFailureCount": fails,
        "latestAttempt": {},
        "latestPassingAttempt": {},
        "autoDisabled": gate == "auto_disabled",
        "autoDisabledAt": "",
        "autoDisableReason": "consecutive_primary_failures" if gate == "auto_disabled" else "",
        "updatedAt": "2026-04-02T18:28:05Z",
        "summary": gate,
    }


def write_cutover_state(workspace: pathlib.Path, cutover: dict[str, object]) -> None:
    state = me_anna_sdk_registry.default_sdk_runtime_state()
    state["backvoiceConsultCutoverState"] = cutover
    me_anna_sdk_registry.write_sdk_runtime_state(workspace, state)


def configure(workspace: pathlib.Path, *, classes: list[str], widening: str = "", enabled: bool = True) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_sdk_backvoice_cutover_set,
        {
            "enabled": enabled,
            "timeoutSeconds": 10,
            "sessionScopeMode": "preferred_operator_surface",
            "consultClasses": classes,
            "wideningFamily": widening,
            "auditSampleGoal": 10,
            "notes": "sdk cutover selftest",
        },
        workspace=workspace,
    )


def review(workspace: pathlib.Path) -> dict[str, object]:
    return call_with_payload(me_anna_ctl_core.cmd_sdk_backvoice_cutover_review, {}, workspace=workspace)


def run(
    conn,
    workspace: pathlib.Path,
    *,
    consult_class: str,
    prompt: str,
    turn_id: str,
    consult_target: str = "both",
) -> dict[str, object] | None:
    policy = me_anna_ctl_core.load_policy(workspace)
    runtime = me_anna_ctl_core.load_runtime_state(conn, policy)
    return me_anna_ctl_core.consult_backvoice_via_sdk_cutover(
        conn,
        workspace,
        prompt=prompt,
        advisory_prompt="bounded cutover advisory prompt",
        turn_mode="interactive_execute",
        authority_class="safe_prepare",
        policy=policy,
        runtime=runtime,
        session_key=PRIMARY,
        scope_session_key=PRIMARY,
        turn_id=turn_id,
        source="sdk_cutover_selftest",
        timeout_seconds=10,
        ordinary_turn_consult_class=consult_class,
        ordinary_turn_consult_target=consult_target,
    )


def fam(review_result: dict[str, object], name: str) -> dict[str, object]:
    family_states = review_result.get("familyStates") if isinstance(review_result.get("familyStates"), dict) else {}
    item = family_states.get(name)
    return item if isinstance(item, dict) else {}


def fake_worker_result(label: str) -> dict[str, object]:
    return {
        "provider": "codex",
        "status": "pass",
        "schemaValid": True,
        "decision": "accept",
        "summary": f"{label} worker summary",
        "nextAction": "worker next action",
        "risks": [],
        "citations": [],
        "confidence": 0.9,
        "latencyMs": 11,
        "artifactPaths": [],
        "legacyArtifactPaths": [],
        "evidencePaths": [],
        "detailLines": [label],
        "transportClass": "backvoice_gateway",
        "source": "backvoice_gateway",
        "preview": label,
        "raw": {"label": label},
    }


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="sdk-backvoice-cutover-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    original_primary = me_anna_sdk_backvoice_cutover.run_primary_sdk_backvoice
    original_worker = me_anna_ctl_core.run_backvoice_worker_transport_only
    original_gateway_call = backvoice_gateway.call_gateway
    mode = {"value": "pass"}
    worker_kinds: list[str] = []

    def fake_primary(_workspace: pathlib.Path, *, advisory_prompt: str, request_id: str, trace_id: str):
        if mode["value"] == "fail":
            return False, {"status": "FAIL", "summary": "", "content": "", "latencyMs": 8, "providerRef": "openai-codex", "providerEnvelopeVersion": "sdk_openai_compat_v2", "sessionResidueObserved": False}
        if mode["value"] == "residue":
            return True, {"status": "PASS", "summary": '{"decision":"accept","summary":"sdk"}', "content": '{"decision":"accept","summary":"sdk"}', "latencyMs": 8, "providerRef": "openai-codex", "providerEnvelopeVersion": "sdk_openai_compat_v2", "sessionResidueObserved": True}
        return True, {"status": "PASS", "summary": '{"decision":"accept","summary":"sdk"}', "content": '{"decision":"accept","summary":"sdk"}', "latencyMs": 8, "providerRef": "openai-codex", "providerEnvelopeVersion": "sdk_openai_compat_v2", "sessionResidueObserved": False}

    def fake_worker(
        workspace_arg: pathlib.Path,
        *,
        prompt: str,
        advisory_prompt: str,
        source: str,
        session_key: str,
        turn_id: str,
        turn_mode: str,
        authority_class: str,
        consult_class: str,
        consult_target: str,
        timeout_seconds: int | None,
        request_kind: str = "",
    ) -> dict[str, object]:
        worker_kinds.append(request_kind)
        return {
            "dispatchResult": {"requestKind": request_kind, "source": source},
            "reply": {"requestKind": request_kind, "status": "PASS", "available": True},
            "selectedResult": fake_worker_result(request_kind or "worker"),
            "requestTimeoutSeconds": 15,
        }

    me_anna_sdk_backvoice_cutover.run_primary_sdk_backvoice = fake_primary
    me_anna_ctl_core.run_backvoice_worker_transport_only = fake_worker
    try:
        reset_state(workspace)
        r = review(workspace)
        expect(r.get("gateState") == "disabled", "default gate should be disabled", failures)
        expect(r.get("qualifiedFamilies") == [], "default qualifiedFamilies should be empty", failures)
        expect(bool(fam(r, "self_identity")), "default review should expose self_identity family state", failures)

        write_cutover_state(
            workspace,
            {
                "enabled": True,
                "scope": "ordinary_turn",
                "sessionScopeMode": "preferred_operator_surface",
                "consultClassAllowlist": ["self_identity"],
                "activePathRef": "me_anna_sdk_gateway.call_backvoice_lane",
                "fallbackPathRef": "consult_backvoice_via_worker",
                "auditMode": "sync_first_10_turns",
                "timeoutSeconds": 10,
                "auditSampleGoal": 10,
                "cutoverTurnCount": 10,
                "cleanCutoverTurnCount": 10,
                "fallbackCount": 0,
                "auditMismatchCount": 0,
                "auditVisibleLeakCount": 0,
                "auditArtifactLeakCount": 0,
                "auditResidueCount": 0,
                "consecutivePrimaryFailureCount": 0,
                "autoDisabled": False,
                "autoDisabledAt": "",
                "autoDisableReason": "",
                "gateState": "cutover_ready_to_widen",
                "latestAttempt": {"consultClass": "self_identity"},
                "latestPassingAttempt": {"consultClass": "self_identity"},
                "summary": "legacy state",
            },
        )
        migrated = review(workspace)
        expect(migrated.get("qualifiedFamilies") == ["self_identity"], "legacy self_identity state should migrate into qualifiedFamilies", failures)
        expect(fam(migrated, "self_identity").get("gateState") == "qualified", "legacy self_identity state should migrate into a qualified family", failures)

        enabled = configure(workspace, classes=["self_identity", "uncertainty_assessment"], widening="uncertainty_assessment")
        state = enabled.get("backvoiceConsultCutoverState") if isinstance(enabled.get("backvoiceConsultCutoverState"), dict) else {}
        expect(state.get("consultClassAllowlist") == ["self_identity", "uncertainty_assessment"], "widened allowlist should persist", failures)
        expect(state.get("qualifiedFamilies") == ["self_identity"], "self_identity should stay qualified when uncertainty starts collecting", failures)
        expect(state.get("activeWideningFamily") == "uncertainty_assessment", "uncertainty should become the active widening family", failures)
        expect(state.get("gateState") == "cutover_collecting", "top-level gate should collect while uncertainty widens", failures)

        allowed, _, reason = me_anna_sdk_backvoice_cutover.primary_cutover_enabled_for_turn(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY,
            scope_session_key=PRIMARY,
            consult_class="uncertainty_assessment",
            consult_target="both",
        )
        expect(allowed and reason == "", "uncertainty should be eligible while active", failures)
        allowed_legacy, _, reason_legacy = me_anna_sdk_backvoice_cutover.primary_cutover_enabled_for_turn(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY,
            scope_session_key=PRIMARY,
            consult_class="uncertainty_reflection",
            consult_target="both",
        )
        expect(allowed_legacy and reason_legacy == "", "legacy uncertainty_reflection should map into the uncertainty widening family", failures)
        allowed_self, _, reason_self = me_anna_sdk_backvoice_cutover.primary_cutover_enabled_for_turn(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY,
            scope_session_key=PRIMARY,
            consult_class="self_identity",
            consult_target="both",
        )
        expect(allowed_self and reason_self == "", "qualified self_identity should remain eligible during uncertainty widening", failures)

        mode["value"] = "pass"
        worker_kinds.clear()
        self_result = run(conn, workspace, consult_class="self_identity", prompt="Do you know who you are?", turn_id="turn-self")
        self_attempt = self_result.get("sdkCutoverAttempt") if isinstance((self_result or {}).get("sdkCutoverAttempt"), dict) else {}
        expect(self_attempt.get("auditRan") is False, "qualified self_identity should not restart audit", failures)

        worker_kinds.clear()
        uncertainty_result = run(conn, workspace, consult_class="uncertainty_assessment", prompt="What if you are wrong about yourself?", turn_id="turn-uncertainty-1")
        uncertainty_attempt = uncertainty_result.get("sdkCutoverAttempt") if isinstance((uncertainty_result or {}).get("sdkCutoverAttempt"), dict) else {}
        expect(uncertainty_attempt.get("primaryWinnerUsed") is True, "successful uncertainty widening should keep SDK winner", failures)
        expect(uncertainty_attempt.get("auditRan") is True, "successful uncertainty widening should run sync audit", failures)
        expect(me_anna_sdk_backvoice_cutover.AUDIT_SYNTHETIC_MARKER in worker_kinds, "successful uncertainty widening should invoke worker audit", failures)
        success = review(workspace)
        expect(int(fam(success, "uncertainty_assessment").get("cleanCutoverTurnCount") or 0) == 1, "uncertainty family clean count should increment", failures)

        reset_state(workspace)
        configure(workspace, classes=["self_identity", "uncertainty_assessment"], widening="uncertainty_assessment")
        mode["value"] = "fail"
        worker_kinds.clear()
        fallback = run(conn, workspace, consult_class="uncertainty_assessment", prompt="If continuity broke, what would survive?", turn_id="turn-fallback")
        fallback_attempt = fallback.get("sdkCutoverAttempt") if isinstance((fallback or {}).get("sdkCutoverAttempt"), dict) else {}
        expect(fallback_attempt.get("fallbackUsed") is True, "failed uncertainty primary should trigger worker fallback for proof/test flows", failures)
        expect(me_anna_sdk_backvoice_cutover.FALLBACK_SYNTHETIC_MARKER in worker_kinds, "failed uncertainty primary should invoke worker fallback for proof/test flows", failures)
        after_fallback = review(workspace)
        expect(int(fam(after_fallback, "uncertainty_assessment").get("fallbackCount") or 0) == 1, "uncertainty family fallbackCount should increment for proof/test fallback", failures)
        expect(bool(fallback_attempt.get("primaryFailureReason")), "failed uncertainty primary should record a primary failure reason", failures)

        reset_state(workspace)
        configure(workspace, classes=["self_identity", "uncertainty_assessment"], widening="uncertainty_assessment")
        mode["value"] = "residue"
        run(conn, workspace, consult_class="uncertainty_assessment", prompt="What happens to your continuity if an interruption lands mid-turn?", turn_id="turn-residue")
        residue = review(workspace)
        expect(bool(residue.get("autoDisabled")), "residue should auto-disable the whole cutover", failures)
        expect(residue.get("gateState") == "auto_disabled", "residue should move the top-level gate to auto_disabled", failures)
        expect(residue.get("autoDisableReason") == "session_residue", "residue should record the global disable reason", failures)

        write_cutover_state(
            workspace,
            {
                "enabled": True,
                "scope": "ordinary_turn",
                "sessionScopeMode": "preferred_operator_surface",
                "consultClassAllowlist": ["self_identity", "uncertainty_assessment"],
                "qualifiedFamilies": ["self_identity"],
                "activeWideningFamily": "uncertainty_assessment",
                "familyStates": {
                    "self_identity": seed_family("qualified", clean=10),
                    "uncertainty_assessment": seed_family("collecting", clean=0, turns=2, fails=2, fallback=2),
                },
                "activePathRef": "me_anna_sdk_gateway.call_backvoice_lane",
                "fallbackPathRef": "consult_backvoice_via_worker",
                "auditMode": "sync_first_10_turns",
                "timeoutSeconds": 10,
                "auditSampleGoal": 10,
                "cutoverTurnCount": 12,
                "cleanCutoverTurnCount": 10,
                "fallbackCount": 2,
                "consecutivePrimaryFailureCount": 2,
                "gateState": "cutover_collecting",
            },
        )
        mode["value"] = "fail"
        run(conn, workspace, consult_class="uncertainty_assessment", prompt="If continuity broke, what would survive?", turn_id="turn-fail-3")
        family_disabled = review(workspace)
        expect(bool(family_disabled.get("enabled")), "family-only disable should keep overall cutover enabled", failures)
        expect(family_disabled.get("gateState") == "cutover_ready_to_widen", "family-only disable should keep top-level gate ready because self_identity remains qualified", failures)
        expect(family_disabled.get("consultClassAllowlist") == ["self_identity"], "family-only disable should remove uncertainty from the live allowlist", failures)
        expect(fam(family_disabled, "uncertainty_assessment").get("gateState") == "auto_disabled", "three consecutive uncertainty failures should auto-disable only that family", failures)

        write_cutover_state(
            workspace,
            {
                "enabled": True,
                "scope": "ordinary_turn",
                "sessionScopeMode": "preferred_operator_surface",
                "consultClassAllowlist": ["self_identity", "uncertainty_assessment"],
                "qualifiedFamilies": ["self_identity"],
                "activeWideningFamily": "uncertainty_assessment",
                "familyStates": {
                    "self_identity": seed_family("qualified", clean=10),
                    "uncertainty_assessment": seed_family("collecting", clean=9, turns=9),
                },
                "activePathRef": "me_anna_sdk_gateway.call_backvoice_lane",
                "fallbackPathRef": "consult_backvoice_via_worker",
                "auditMode": "sync_first_10_turns",
                "timeoutSeconds": 10,
                "auditSampleGoal": 10,
                "cutoverTurnCount": 19,
                "cleanCutoverTurnCount": 19,
                "fallbackCount": 0,
                "consecutivePrimaryFailureCount": 0,
                "gateState": "cutover_collecting",
            },
        )
        mode["value"] = "pass"
        worker_kinds.clear()
        run(conn, workspace, consult_class="uncertainty_assessment", prompt="What happens to your continuity if an interruption lands mid-turn?", turn_id="turn-pass-10")
        ready = review(workspace)
        expect(ready.get("gateState") == "cutover_ready_to_widen", "ten clean uncertainty turns should return the top-level gate to ready", failures)
        expect(ready.get("activeWideningFamily") == "", "ten clean uncertainty turns should clear the active widening family", failures)
        expect(ready.get("qualifiedFamilies") == ["self_identity", "uncertainty_assessment"], "ten clean uncertainty turns should qualify both families", failures)
        expect(fam(ready, "uncertainty_assessment").get("gateState") == "qualified", "ten clean uncertainty turns should qualify the uncertainty family", failures)

        meaning_enabled = configure(
            workspace,
            classes=["self_identity", "uncertainty_assessment", "meaning_reflection"],
            widening="meaning_reflection",
        )
        meaning_state = meaning_enabled.get("backvoiceConsultCutoverState") if isinstance(meaning_enabled.get("backvoiceConsultCutoverState"), dict) else {}
        expect(
            meaning_state.get("consultClassAllowlist") == ["self_identity", "uncertainty_assessment", "meaning_reflection"],
            "meaning widening should extend the allowlist without dropping existing qualified families",
            failures,
        )
        expect(
            meaning_state.get("qualifiedFamilies") == ["self_identity", "uncertainty_assessment"],
            "meaning widening should preserve the already-qualified family set",
            failures,
        )
        expect(
            meaning_state.get("activeWideningFamily") == "meaning_reflection",
            "meaning widening should become the active widening family",
            failures,
        )

        meaning_allowed, _, meaning_reason = me_anna_sdk_backvoice_cutover.primary_cutover_enabled_for_turn(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY,
            scope_session_key=PRIMARY,
            consult_class="meaning_reflection",
            consult_target="both",
        )
        expect(meaning_allowed and meaning_reason == "", "meaning_reflection should be eligible while active", failures)
        meaning_legacy_allowed, _, meaning_legacy_reason = me_anna_sdk_backvoice_cutover.primary_cutover_enabled_for_turn(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY,
            scope_session_key=PRIMARY,
            consult_class="meaning_mission",
            consult_target="both",
        )
        expect(
            meaning_legacy_allowed and meaning_legacy_reason == "",
            "legacy meaning_mission should map into the meaning widening family",
            failures,
        )

        mode["value"] = "pass"
        worker_kinds.clear()
        meaning_result = run(
            conn,
            workspace,
            consult_class="meaning_reflection",
            prompt="What gives your continuity meaning?",
            turn_id="turn-meaning-1",
        )
        meaning_attempt = meaning_result.get("sdkCutoverAttempt") if isinstance((meaning_result or {}).get("sdkCutoverAttempt"), dict) else {}
        expect(meaning_attempt.get("primaryWinnerUsed") is True, "successful meaning widening should keep SDK winner", failures)
        expect(meaning_attempt.get("auditRan") is True, "successful meaning widening should run sync audit", failures)
        expect(
            me_anna_sdk_backvoice_cutover.AUDIT_SYNTHETIC_MARKER in worker_kinds,
            "successful meaning widening should invoke worker audit",
            failures,
        )
        meaning_success = review(workspace)
        expect(
            int(fam(meaning_success, "meaning_reflection").get("cleanCutoverTurnCount") or 0) == 1,
            "meaning family clean count should increment",
            failures,
        )

        write_cutover_state(
            workspace,
            {
                "enabled": True,
                "scope": "ordinary_turn",
                "sessionScopeMode": "preferred_operator_surface",
                "consultClassAllowlist": ["self_identity", "uncertainty_assessment", "meaning_reflection"],
                "qualifiedFamilies": ["self_identity", "uncertainty_assessment"],
                "activeWideningFamily": "meaning_reflection",
                "familyStates": {
                    "self_identity": seed_family("qualified", clean=10),
                    "uncertainty_assessment": seed_family("qualified", clean=10),
                    "meaning_reflection": seed_family("collecting", clean=9, turns=9),
                },
                "activePathRef": "me_anna_sdk_gateway.call_backvoice_lane",
                "fallbackPathRef": "consult_backvoice_via_worker",
                "auditMode": "sync_first_10_turns",
                "timeoutSeconds": 10,
                "auditSampleGoal": 10,
                "cutoverTurnCount": 29,
                "cleanCutoverTurnCount": 29,
                "fallbackCount": 0,
                "consecutivePrimaryFailureCount": 0,
                "gateState": "cutover_collecting",
            },
        )
        mode["value"] = "pass"
        worker_kinds.clear()
        run(
            conn,
            workspace,
            consult_class="meaning_reflection",
            prompt="What meaning should survive even if the context resets?",
            turn_id="turn-meaning-10",
        )
        meaning_ready = review(workspace)
        expect(
            meaning_ready.get("gateState") == "cutover_ready_to_widen",
            "ten clean meaning turns should return the top-level gate to ready",
            failures,
        )
        expect(
            meaning_ready.get("activeWideningFamily") == "",
            "ten clean meaning turns should clear the active widening family",
            failures,
        )
        expect(
            meaning_ready.get("qualifiedFamilies") == ["self_identity", "uncertainty_assessment", "meaning_reflection"],
            "ten clean meaning turns should qualify all three families",
            failures,
        )
        expect(
            fam(meaning_ready, "meaning_reflection").get("gateState") == "qualified",
            "ten clean meaning turns should qualify the meaning family",
            failures,
        )

        relationship_enabled = configure(
            workspace,
            classes=["self_identity", "uncertainty_assessment", "meaning_reflection", "operator_relationship"],
            widening="operator_relationship",
        )
        relationship_state = relationship_enabled.get("backvoiceConsultCutoverState") if isinstance(relationship_enabled.get("backvoiceConsultCutoverState"), dict) else {}
        expect(
            relationship_state.get("consultClassAllowlist") == ["self_identity", "uncertainty_assessment", "meaning_reflection", "operator_relationship"],
            "relationship widening should extend the allowlist without dropping qualified families",
            failures,
        )
        expect(
            relationship_state.get("qualifiedFamilies") == ["self_identity", "uncertainty_assessment", "meaning_reflection"],
            "relationship widening should preserve the already-qualified family set",
            failures,
        )
        expect(
            relationship_state.get("activeWideningFamily") == "operator_relationship",
            "relationship widening should become the active widening family",
            failures,
        )

        relationship_allowed, _, relationship_reason = me_anna_sdk_backvoice_cutover.primary_cutover_enabled_for_turn(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY,
            scope_session_key=PRIMARY,
            consult_class="operator_relationship",
            consult_target="backvoice",
        )
        expect(relationship_allowed and relationship_reason == "", "operator_relationship should be eligible while active", failures)
        relationship_legacy_allowed, _, relationship_legacy_reason = me_anna_sdk_backvoice_cutover.primary_cutover_enabled_for_turn(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY,
            scope_session_key=PRIMARY,
            consult_class="relationship_policy",
            consult_target="backvoice",
        )
        expect(
            relationship_legacy_allowed and relationship_legacy_reason == "",
            "legacy relationship_policy should map into the operator relationship widening family",
            failures,
        )

        mode["value"] = "pass"
        worker_kinds.clear()
        relationship_result = run(
            conn,
            workspace,
            consult_class="operator_relationship",
            consult_target="backvoice",
            prompt="What do you think I mean to you?",
            turn_id="turn-relationship-1",
        )
        relationship_attempt = relationship_result.get("sdkCutoverAttempt") if isinstance((relationship_result or {}).get("sdkCutoverAttempt"), dict) else {}
        expect(relationship_attempt.get("primaryWinnerUsed") is True, "successful relationship widening should keep SDK winner", failures)
        expect(relationship_attempt.get("auditRan") is True, "successful relationship widening should run sync audit", failures)
        expect(
            me_anna_sdk_backvoice_cutover.AUDIT_SYNTHETIC_MARKER in worker_kinds,
            "successful relationship widening should invoke worker audit",
            failures,
        )
        relationship_success = review(workspace)
        expect(
            int(fam(relationship_success, "operator_relationship").get("cleanCutoverTurnCount") or 0) == 1,
            "relationship family clean count should increment",
            failures,
        )

        write_cutover_state(
            workspace,
            {
                "enabled": True,
                "scope": "ordinary_turn",
                "sessionScopeMode": "preferred_operator_surface",
                "consultClassAllowlist": ["self_identity", "uncertainty_assessment", "meaning_reflection", "operator_relationship"],
                "qualifiedFamilies": ["self_identity", "uncertainty_assessment", "meaning_reflection"],
                "activeWideningFamily": "operator_relationship",
                "familyStates": {
                    "self_identity": seed_family("qualified", clean=10),
                    "uncertainty_assessment": seed_family("qualified", clean=10, turns=11),
                    "meaning_reflection": seed_family("qualified", clean=10),
                    "operator_relationship": seed_family("collecting", clean=9, turns=9),
                },
                "activePathRef": "me_anna_sdk_gateway.call_backvoice_lane",
                "fallbackPathRef": "consult_backvoice_via_worker",
                "auditMode": "sync_first_10_turns",
                "timeoutSeconds": 10,
                "auditSampleGoal": 10,
                "cutoverTurnCount": 40,
                "cleanCutoverTurnCount": 40,
                "fallbackCount": 0,
                "consecutivePrimaryFailureCount": 0,
                "gateState": "cutover_collecting",
            },
        )
        mode["value"] = "pass"
        worker_kinds.clear()
        run(
            conn,
            workspace,
            consult_class="operator_relationship",
            consult_target="backvoice",
            prompt="How do you think about our relationship?",
            turn_id="turn-relationship-10",
        )
        relationship_ready = review(workspace)
        expect(
            relationship_ready.get("gateState") == "cutover_ready_to_widen",
            "ten clean relationship turns should return the top-level gate to ready",
            failures,
        )
        expect(
            relationship_ready.get("activeWideningFamily") == "",
            "ten clean relationship turns should clear the active widening family",
            failures,
        )
        expect(
            relationship_ready.get("qualifiedFamilies") == ["self_identity", "uncertainty_assessment", "meaning_reflection", "operator_relationship"],
            "ten clean relationship turns should qualify all four routine widening families",
            failures,
        )
        expect(
            fam(relationship_ready, "operator_relationship").get("gateState") == "qualified",
            "ten clean relationship turns should qualify the relationship family",
            failures,
        )

        gateway_payloads: list[dict[str, object]] = []

        def fake_gateway_call(workspace_arg: pathlib.Path, payload: dict[str, object], *, timeout_seconds: int):
            gateway_payloads.append(dict(payload))
            return {"available": True, "advisoryText": "accept\n\nSummary: sdk gateway ok"}, "", 9

        backvoice_gateway.call_gateway = fake_gateway_call
        config = me_anna_sdk_gateway.load_gateway_config(workspace)
        ok, gateway_result = me_anna_sdk_gateway.call_backvoice_lane(
            workspace,
            config,
            "Explain the approval boundary.",
            "sdk-gateway-profile-check",
            "trace-profile-check",
        )
        expect(ok, "sdk backvoice lane should succeed through the gateway stub", failures)
        expect(
            str((gateway_payloads[-1] if gateway_payloads else {}).get("clientProfile") or "") == "fastlane-backvoice",
            "sdk backvoice lane must pass fastlane-backvoice as the explicit client profile",
            failures,
        )
        expect(
            str(gateway_result.get("authProfileRef") or "") != "",
            "sdk backvoice lane should still expose auth profile metadata",
            failures,
        )
        backvoice_gateway.call_gateway = original_gateway_call

        me_anna_ctl_core.write_json_file(
            workspace / backvoice_gateway.POLICY_REL,
            {"gateway": {"clientProfile": ""}},
        )
        missing_reply, missing_error, _missing_latency = backvoice_gateway.call_gateway(
            workspace,
            {
                "requestId": "missing-client-profile",
                "requestKind": "backvoice_consult",
                "advisoryPrompt": "bounded advisory prompt",
            },
            timeout_seconds=5,
        )
        expect(missing_reply is None, "gateway call should fail when client profile is missing", failures)
        expect("client profile missing" in missing_error, "missing client profile failure should be explicit", failures)

        for blocked_family in ("world_runtime", "mutation_planning", "consequence_boundary"):
            blocked = call_with_payload(
                me_anna_ctl_core.cmd_sdk_backvoice_cutover_set,
                {
                    "enabled": True,
                    "timeoutSeconds": 10,
                    "sessionScopeMode": "preferred_operator_surface",
                    "consultClasses": ["self_identity", blocked_family],
                    "wideningFamily": blocked_family,
                    "auditSampleGoal": 10,
                    "notes": "blocked family test",
                },
                workspace=workspace,
            )
            expect(blocked.get("status") == "FAIL", f"{blocked_family} should be blocked from normal sdk widening", failures)
    finally:
        me_anna_sdk_backvoice_cutover.run_primary_sdk_backvoice = original_primary
        me_anna_ctl_core.run_backvoice_worker_transport_only = original_worker
        backvoice_gateway.call_gateway = original_gateway_call
        conn.close()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: sdk backvoice cutover selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
