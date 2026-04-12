#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_sdk_adapter
import me_anna_sdk_registry


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sdk-runtime-registry-") as tmp:
        workspace = pathlib.Path(tmp)

        config_path = workspace / me_anna_sdk_registry.SDK_RUNTIME_CONFIG_REL
        original_config = {
            "kind": "me_anna_sdk_runtime_config_v1",
            "gatewayConfigured": True,
            "gatewayMode": "custom",
            "gatewayBaseUrl": "http://127.0.0.1:4010/v1",
            "mainModelAlias": "me-anna-main",
            "backvoiceModelAlias": "me-anna-backvoice",
            "streamingEnabled": True,
            "shadowMode": "shadow_backvoice",
            "providerContractVersion": 7,
        }
        _write_json(config_path, original_config)
        config_before = config_path.read_text(encoding="utf-8")
        config = me_anna_sdk_registry.load_runtime_config(workspace)
        config_after = config_path.read_text(encoding="utf-8")
        _assert(config_before == config_after, "load_runtime_config should not rewrite the config file")
        _assert(config.get("gatewayConfigured") is True, "existing config values should be preserved")
        _assert(config.get("ordinaryMainSessionRotationEnabled") is True, "missing config keys should backfill in memory")

        state_path = workspace / me_anna_sdk_registry.SDK_RUNTIME_STATE_REL
        original_state = {
            "kind": "me_anna_sdk_runtime_state_v1",
            "gatewayConfigured": True,
            "gatewayMode": "custom",
            "gatewayBaseUrl": "http://127.0.0.1:4010/v1",
            "mainModelAlias": "me-anna-main",
            "backvoiceModelAlias": "me-anna-backvoice",
            "latestMainTransportPolicy": {"sessionMode": "reuse", "contextProfile": "ordinary_hot"},
            "latestMainTransportObservation": {"observedInputTokens": 611, "observedCacheRead": 10368},
            "latestMainTransportRotation": {
                "preRotationTransportSessionId": "old-sess",
                "postRotationTransportSessionId": "new-sess",
            },
            "mainTransportArchives": [
                {
                    "sessionKey": "agent:main:telegram:direct:685428367",
                    "transportSessionId": "old-sess",
                    "sessionFile": "C:/tmp/old-sess.jsonl",
                    "rowCount": 820,
                    "byteSize": 3123267,
                    "archivedAt": "2026-04-01T19:46:54Z",
                    "archiveReason": "ordinary_main_replay_burn_clamp",
                }
            ],
            "summary": "main transport policy reuse/ordinary_hot",
            "lastUpdatedAt": "2026-04-01T22:53:16Z",
        }
        _write_json(state_path, original_state)
        state_before = state_path.read_text(encoding="utf-8")
        state = me_anna_sdk_registry.load_sdk_runtime_state(workspace)
        state_after = state_path.read_text(encoding="utf-8")
        _assert(state_before == state_after, "load_sdk_runtime_state should not rewrite the state file")
        _assert(
            state.get("mainTransportArchives", [{}])[0].get("transportSessionId") == "old-sess",
            "existing transport archives must be preserved",
        )
        summary = me_anna_sdk_registry.sdk_runtime_summary(state)
        _assert(
            summary.get("latestMainTransportPolicy", {}).get("sessionMode") == "reuse",
            "registry summary should expose the latest main transport policy",
        )
        _assert(
            isinstance(summary.get("gatewayFitState"), dict),
            "registry summary should expose gatewayFitState",
        )
        _assert(
            isinstance(summary.get("gatewayHandshakeState"), dict),
            "registry summary should expose gatewayHandshakeState",
        )
        backvoice_shadow_summary = summary.get("backvoiceConsultShadowState") if isinstance(summary.get("backvoiceConsultShadowState"), dict) else {}
        _assert(
            backvoice_shadow_summary.get("sessionScopeMode") == "preferred_operator_surface",
            "registry summary should backfill the preferred operator surface session scope",
        )
        _assert(
            backvoice_shadow_summary.get("consultClassAllowlist") == ["self_identity"],
            "registry summary should backfill the initial consult class allowlist",
        )
        _assert(
            int(backvoice_shadow_summary.get("sampleGoal") or 0) == 10,
            "registry summary should backfill the live sample goal",
        )
        _assert(
            int(backvoice_shadow_summary.get("sampleCooldownMinutes") or -1) == 1,
            "registry summary should backfill the live sample cooldown",
        )
        _assert(
            backvoice_shadow_summary.get("gateState") == "disabled",
            "registry summary should backfill the disabled gate state",
        )
        backvoice_cutover_summary = summary.get("backvoiceConsultCutoverState") if isinstance(summary.get("backvoiceConsultCutoverState"), dict) else {}
        _assert(
            backvoice_cutover_summary.get("sessionScopeMode") == "preferred_operator_surface",
            "registry summary should backfill the preferred cutover operator surface session scope",
        )
        _assert(
            backvoice_cutover_summary.get("consultClassAllowlist") == ["self_identity"],
            "registry summary should backfill the cutover consult class allowlist",
        )
        _assert(
            backvoice_cutover_summary.get("qualifiedFamilies") == [],
            "registry summary should backfill empty cutover qualifiedFamilies",
        )
        _assert(
            backvoice_cutover_summary.get("activeWideningFamily") == "",
            "registry summary should backfill no active widening family",
        )
        _assert(
            isinstance(backvoice_cutover_summary.get("familyStates"), dict)
            and isinstance((backvoice_cutover_summary.get("familyStates") or {}).get("self_identity"), dict),
            "registry summary should backfill familyStates with a self_identity family entry",
        )
        _assert(
            int(backvoice_cutover_summary.get("auditSampleGoal") or 0) == 10,
            "registry summary should backfill the cutover audit sample goal",
        )
        _assert(
            backvoice_cutover_summary.get("gateState") == "disabled",
            "registry summary should backfill the disabled cutover gate state",
        )

        record = me_anna_sdk_registry.record_sdk_runtime_event(
            workspace,
            {
                "eventType": "main_transport_policy",
                "requestId": "req-registry",
                "sessionMode": "rotate_before_call",
                "contextProfile": "ordinary_hot",
            },
        )
        persisted_state = record.get("state") if isinstance(record.get("state"), dict) else {}
        _assert(
            persisted_state.get("latestMainTransportPolicy", {}).get("requestId") == "req-registry",
            "registry event recording should update latestMainTransportPolicy",
        )

        synthetic_record = me_anna_sdk_registry.record_sdk_runtime_event(
            workspace,
            {
                "eventType": "main_transport_policy",
                "requestId": "req-shadow-proof",
                "sessionMode": "reuse",
                "contextProfile": "ordinary_hot",
                "sessionKey": "agent:main:sdk-shadow-proof-local",
            },
        )
        synthetic_state = synthetic_record.get("state") if isinstance(synthetic_record.get("state"), dict) else {}
        _assert(
            synthetic_state.get("latestMainTransportPolicy", {}).get("requestId") != "req-shadow-proof",
            "synthetic sdk shadow proof sessions must not replace latestMainTransportPolicy",
        )
        persisted_synthetic_state = me_anna_sdk_registry.write_sdk_runtime_state(workspace, synthetic_state)
        _assert(
            persisted_synthetic_state.get("latestMainTransportPolicy", {}).get("requestId") == "req-registry",
            "write_sdk_runtime_state should preserve the last non-synthetic transport policy instead of persisting sdk shadow proof residue",
        )
        runtime_events_text = (workspace / me_anna_sdk_registry.SDK_RUNTIME_EVENTS_REL).read_text(encoding="utf-8")
        _assert(
            "req-shadow-proof" not in runtime_events_text,
            "synthetic sdk shadow proof transport events must not be appended to sdk-runtime-events.jsonl",
        )

        _write_json(
            workspace / me_anna_sdk_registry.SDK_RUNTIME_STATE_REL,
            {
                **persisted_synthetic_state,
                "latestMainTransportPolicy": {
                    "eventType": "main_transport_policy",
                    "requestId": "req-shadow-proof-residue",
                    "sessionKey": "agent:main:sdk-shadow-proof-local",
                    "sessionMode": "reuse",
                    "contextProfile": "ordinary_hot",
                },
            },
        )
        synthetic_events_path = workspace / me_anna_sdk_registry.SDK_RUNTIME_EVENTS_REL
        synthetic_events_path.parent.mkdir(parents=True, exist_ok=True)
        synthetic_events_path.write_text(
            "\n".join(
                [
                    json.dumps(
                        {
                            "eventType": "main_transport_policy",
                            "requestId": "req-real",
                            "sessionKey": "agent:main:telegram:direct:685428367",
                        },
                        ensure_ascii=True,
                    ),
                    json.dumps(
                        {
                            "eventType": "main_transport_policy",
                            "requestId": "req-shadow-proof-archive",
                            "sessionKey": "agent:main:sdk-shadow-proof-local",
                        },
                        ensure_ascii=True,
                    ),
                    json.dumps(
                        {
                            "eventType": "main_transport_observation",
                            "requestId": "req-shadow-handshake",
                            "sessionKey": "anon:sdk-gateway-main:testproof",
                        },
                        ensure_ascii=True,
                    ),
                    json.dumps(
                        {
                            "eventType": "gateway_handshake_recorded",
                            "requestId": "req-handshake-kept",
                        },
                        ensure_ascii=True,
                    ),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        scrub_result = me_anna_sdk_registry.scrub_synthetic_transport_events(workspace)
        _assert(scrub_result.get("removedCount") == 2, "scrub should archive two synthetic transport events")
        _assert(bool(scrub_result.get("archivePath")), "scrub should create an archive file when removals occur")
        scrubbed_events_text = synthetic_events_path.read_text(encoding="utf-8")
        _assert("req-shadow-proof-archive" not in scrubbed_events_text, "scrub should remove synthetic proof transport events")
        _assert("req-shadow-handshake" not in scrubbed_events_text, "scrub should remove synthetic handshake transport events")
        _assert("req-real" in scrubbed_events_text, "scrub should preserve real transport events")
        _assert("req-handshake-kept" in scrubbed_events_text, "scrub should preserve non-transport sdk events")

        shadow_config_record = me_anna_sdk_registry.record_backvoice_consult_shadow_configuration(
            workspace,
            enabled=True,
            timeout_seconds=10,
            summary="enable live self-identity shadow collection",
            session_scope_mode="preferred_operator_surface",
            consult_class_allowlist=["self_identity"],
            sample_goal=10,
            sample_cooldown_minutes=1,
            comparison_class_default="live_shadow",
            gate_state="collecting",
        )
        shadow_config_state = shadow_config_record.get("state") if isinstance(shadow_config_record.get("state"), dict) else {}
        shadow_config = shadow_config_state.get("backvoiceConsultShadowState") if isinstance(shadow_config_state.get("backvoiceConsultShadowState"), dict) else {}
        _assert(bool(shadow_config.get("enabled")), "shadow config event should enable the shadow state")
        _assert(shadow_config.get("sessionScopeMode") == "preferred_operator_surface", "shadow config should persist the session scope mode")
        _assert(shadow_config.get("consultClassAllowlist") == ["self_identity"], "shadow config should persist the consult class allowlist")
        _assert(int(shadow_config.get("sampleGoal") or 0) == 10, "shadow config should persist the sample goal")
        _assert(int(shadow_config.get("sampleCooldownMinutes") or -1) == 1, "shadow config should persist the sample cooldown")
        _assert(shadow_config.get("gateState") == "collecting", "shadow config should persist the collecting gate state")

        cutover_config_record = me_anna_sdk_registry.record_backvoice_consult_cutover_configuration(
            workspace,
            enabled=True,
            timeout_seconds=10,
            summary="enable sdk cutover collection",
            session_scope_mode="preferred_operator_surface",
            consult_class_allowlist=["self_identity", "uncertainty_assessment"],
            widening_family="uncertainty_assessment",
            qualified_families=["self_identity"],
            family_states={
                "self_identity": {
                    "gateState": "qualified",
                    "auditSampleGoal": 10,
                    "cutoverTurnCount": 10,
                    "cleanCutoverTurnCount": 10,
                },
                "uncertainty_assessment": {
                    "gateState": "collecting",
                    "auditSampleGoal": 10,
                    "cutoverTurnCount": 0,
                    "cleanCutoverTurnCount": 0,
                },
            },
            audit_sample_goal=10,
            gate_state="cutover_collecting",
        )
        cutover_config_state = cutover_config_record.get("state") if isinstance(cutover_config_record.get("state"), dict) else {}
        cutover_config = cutover_config_state.get("backvoiceConsultCutoverState") if isinstance(cutover_config_state.get("backvoiceConsultCutoverState"), dict) else {}
        _assert(bool(cutover_config.get("enabled")), "cutover config event should enable the cutover state")
        _assert(cutover_config.get("sessionScopeMode") == "preferred_operator_surface", "cutover config should persist the session scope mode")
        _assert(cutover_config.get("consultClassAllowlist") == ["self_identity", "uncertainty_assessment"], "cutover config should persist the consult class allowlist")
        _assert(cutover_config.get("qualifiedFamilies") == ["self_identity"], "cutover config should persist the qualified family list")
        _assert(cutover_config.get("activeWideningFamily") == "uncertainty_assessment", "cutover config should persist the active widening family")
        _assert((cutover_config.get("familyStates") or {}).get("self_identity", {}).get("gateState") == "qualified", "cutover config should persist the qualified self_identity family state")
        _assert((cutover_config.get("familyStates") or {}).get("uncertainty_assessment", {}).get("gateState") == "collecting", "cutover config should persist the collecting uncertainty family state")
        _assert(int(cutover_config.get("auditSampleGoal") or 0) == 10, "cutover config should persist the audit sample goal")
        _assert(cutover_config.get("gateState") == "cutover_collecting", "cutover config should persist the collecting cutover gate state")

        meaning_cutover_config_record = me_anna_sdk_registry.record_backvoice_consult_cutover_configuration(
            workspace,
            enabled=True,
            timeout_seconds=10,
            summary="enable sdk meaning widening",
            session_scope_mode="preferred_operator_surface",
            consult_class_allowlist=["self_identity", "uncertainty_assessment", "meaning_reflection"],
            widening_family="meaning_reflection",
            qualified_families=["self_identity", "uncertainty_assessment"],
            family_states={
                "self_identity": {
                    "gateState": "qualified",
                    "auditSampleGoal": 10,
                    "cutoverTurnCount": 10,
                    "cleanCutoverTurnCount": 10,
                },
                "uncertainty_assessment": {
                    "gateState": "qualified",
                    "auditSampleGoal": 10,
                    "cutoverTurnCount": 10,
                    "cleanCutoverTurnCount": 10,
                },
                "meaning_reflection": {
                    "gateState": "collecting",
                    "auditSampleGoal": 10,
                    "cutoverTurnCount": 0,
                    "cleanCutoverTurnCount": 0,
                },
            },
            audit_sample_goal=10,
            gate_state="cutover_collecting",
        )
        meaning_cutover_config_state = meaning_cutover_config_record.get("state") if isinstance(meaning_cutover_config_record.get("state"), dict) else {}
        meaning_cutover_config = meaning_cutover_config_state.get("backvoiceConsultCutoverState") if isinstance(meaning_cutover_config_state.get("backvoiceConsultCutoverState"), dict) else {}
        _assert(
            meaning_cutover_config.get("consultClassAllowlist") == ["self_identity", "uncertainty_assessment", "meaning_reflection"],
            "meaning widening config should persist the consult class allowlist",
        )
        _assert(
            meaning_cutover_config.get("qualifiedFamilies") == ["self_identity", "uncertainty_assessment"],
            "meaning widening config should preserve the already-qualified family list",
        )
        _assert(
            meaning_cutover_config.get("activeWideningFamily") == "meaning_reflection",
            "meaning widening config should persist the active widening family",
        )
        _assert(
            (meaning_cutover_config.get("familyStates") or {}).get("meaning_reflection", {}).get("gateState") == "collecting",
            "meaning widening config should persist the collecting meaning family state",
        )

        cutover_attempt_record = me_anna_sdk_registry.record_backvoice_consult_cutover_attempt(
            workspace,
            attempt={
                "turnId": "turn-cutover-1",
                "sessionKey": "agent:main:telegram:direct:685428367",
                "scopeSessionKey": "agent:main:telegram:direct:685428367",
                "consultClass": "self_identity",
                "consultTarget": "both",
                "primaryStatus": "PASS",
                "primaryWinnerUsed": True,
                "fallbackUsed": False,
                "fallbackStatus": "",
                "auditRan": True,
                "auditStatus": "PASS",
                "auditLatencyMs": 8,
                "visibleLeak": False,
                "artifactLeak": False,
                "sessionResidueObserved": False,
                "responseShapeMatch": True,
                "providerEnvelopeVersion": "sdk_openai_compat_v2",
                "summary": "cutover pass",
                "gateStateAtRecord": "cutover_collecting",
            },
            clean_cutover_turn=True,
            summary="cutover pass",
        )
        cutover_attempt_state = cutover_attempt_record.get("state") if isinstance(cutover_attempt_record.get("state"), dict) else {}
        cutover_runtime = cutover_attempt_state.get("backvoiceConsultCutoverState") if isinstance(cutover_attempt_state.get("backvoiceConsultCutoverState"), dict) else {}
        _assert(int(cutover_runtime.get("cutoverTurnCount") or 0) == 1, "cutover attempts should increment cutoverTurnCount")
        _assert(int(cutover_runtime.get("cleanCutoverTurnCount") or 0) == 1, "clean cutover attempts should increment cleanCutoverTurnCount")
        _assert(int(cutover_runtime.get("fallbackCount") or 0) == 0, "clean cutover attempts should not increment fallbackCount")
        _assert(cutover_runtime.get("gateState") == "cutover_collecting", "the cutover gate should remain collecting before the audit goal is met")
        _assert(int((cutover_runtime.get("familyStates") or {}).get("self_identity", {}).get("cutoverTurnCount") or 0) == 11, "qualified self_identity family state should continue tracking cutover turns")
        _assert(
            cutover_runtime.get("qualifiedFamilies") == ["self_identity", "uncertainty_assessment"],
            "qualified family state should remain intact after a self-identity cutover turn",
        )

        fit_record = me_anna_sdk_registry.record_gateway_fit_state(
            workspace,
            candidate="custom",
            fit_passed=True,
            required_distinct_auth=True,
            main_auth_fingerprint="account:main",
            backvoice_auth_fingerprint="account:backvoice",
            main_auth_profile_ref="openai-codex:default",
            backvoice_auth_profile_ref="openai-codex:default",
            reasons=["litellm rejected: unsupported auth source"],
            summary="custom wrapper selected after LiteLLM rejection",
            use_litellm=False,
            litellm_rejected_reasons=["unsupported_auth_source"],
        )
        fit_state = fit_record.get("state") if isinstance(fit_record.get("state"), dict) else {}
        _assert(
            fit_state.get("gatewayFitState", {}).get("candidate") == "custom",
            "gateway fit state should store the selected candidate",
        )

        handshake_record = me_anna_sdk_registry.record_gateway_handshake_state(
            workspace,
            gateway_mode="custom",
            gateway_base_url="http://127.0.0.1:18890/v1",
            lane="main",
            status="PASS",
            model_alias="me-anna-main",
            request_id="req-handshake",
            trace_id="trace-handshake",
            latency_ms=123,
            auth_profile_ref="openai-codex:default",
            account_fingerprint="account:main",
            synthetic_hidden=True,
            lane_summary="main handshake passed",
            summary="gateway handshakes recorded",
        )
        handshake_state = handshake_record.get("state") if isinstance(handshake_record.get("state"), dict) else {}
        _assert(
            handshake_state.get("gatewayHandshakeState", {}).get("mainHandshake", {}).get("requestId") == "req-handshake",
            "gateway handshake state should store the lane handshake result",
        )

        main_contract = me_anna_sdk_adapter.resolve_lane_contract(workspace, "main")
        backvoice_contract = me_anna_sdk_adapter.resolve_lane_contract(workspace, "backvoice")
        _assert(main_contract.get("lane") == "main", "adapter should resolve the main lane contract")
        _assert(
            main_contract.get("modelAlias") == "me-anna-main",
            "adapter should use the configured main model alias",
        )
        _assert(backvoice_contract.get("lane") == "backvoice", "adapter should resolve the backvoice lane contract")
        _assert(
            backvoice_contract.get("modelAlias") == "me-anna-backvoice",
            "adapter should use the configured backvoice model alias",
        )
        _assert(
            backvoice_contract.get("gatewayMode") == "custom",
            "adapter should expose the configured gateway mode",
        )
        _assert(
            backvoice_contract.get("providerContractVersion") == 7,
            "adapter should expose provider contract version from the registry config",
        )
        _assert(
            isinstance(main_contract.get("accountFingerprint"), str),
            "adapter should always expose an accountFingerprint field",
        )

    print("PASS sdk_runtime_registry_selftest")


if __name__ == "__main__":
    main()
