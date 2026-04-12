#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import urllib.request
import uuid
from typing import Any

import me_anna_sdk_compare_contract as sdk_compare
import me_anna_sdk_provider_envelope as sdk_envelope
import me_anna_sdk_gateway_fit
import me_anna_sdk_registry as sdk_registry


WORKSPACE = pathlib.Path(__file__).resolve().parents[2]
TOOLS_DIR = WORKSPACE / "brain" / "tools"


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _run_json_command(command: list[str], timeout: int = 240) -> dict[str, Any]:
    proc = subprocess.run(
        command,
        cwd=str(WORKSPACE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    raw = (proc.stdout or proc.stderr or "").strip()
    _assert(proc.returncode == 0, f"command failed: {' '.join(command)} :: {raw}")
    parsed = json.loads(raw) if raw else {}
    _assert(isinstance(parsed, dict), "command did not return a JSON object")
    return parsed


def _status_snapshot() -> dict[str, Any]:
    return _run_json_command(
        ["python", str(TOOLS_DIR / "me_anna_ctl.py"), "--workspace", str(WORKSPACE), "status"],
        timeout=240,
    )


def _http_json(method: str, url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    body = None if payload is None else json.dumps(payload, ensure_ascii=True).encode("utf-8")
    request = urllib.request.Request(url, data=body, method=method)
    if payload is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> None:
    fit = me_anna_sdk_gateway_fit.evaluate_litellm_fit(WORKSPACE)
    _assert(fit.get("status") == "PASS", "gateway fit should return PASS")
    _assert(fit.get("candidate") == "custom", "current repo should select the custom gateway wrapper")
    _assert(fit.get("use_litellm") is False, "current repo should reject LiteLLM")

    before = _status_snapshot()
    before_latest_turn_id = ((before.get("latestTurn") or {}) if isinstance(before.get("latestTurn"), dict) else {}).get("turnId")
    before_pending_main = int(before.get("pendingMainReviewCount") or 0)
    before_pending_delivery = int(((before.get("operatorMessageDeliveryState") or {}) if isinstance(before.get("operatorMessageDeliveryState"), dict) else {}).get("pendingVisibleCount") or 0)

    start = _run_json_command(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TOOLS_DIR / "start_me_anna_sdk_gateway.ps1"), "-WorkspaceRoot", str(WORKSPACE)],
        timeout=120,
    )
    _assert(start.get("status") == "PASS", "SDK gateway should start successfully")
    base_url = str(start.get("baseUrl") or "").rstrip("/")
    _assert(base_url, "SDK gateway start result must include baseUrl")
    status_running = _run_json_command(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TOOLS_DIR / "status_me_anna_sdk_gateway.ps1"), "-WorkspaceRoot", str(WORKSPACE)],
        timeout=60,
    )
    _assert(bool(status_running.get("running")), "SDK gateway status should show running")
    _assert(bool(status_running.get("healthy")), "SDK gateway status should show healthy")

    try:
        models = _http_json("GET", f"{base_url}/models")
        model_ids = [str(item.get("id")) for item in models.get("data", []) if isinstance(item, dict)]
        _assert("me-anna-main" in model_ids, "/v1/models must expose me-anna-main")
        _assert("me-anna-backvoice" in model_ids, "/v1/models must expose me-anna-backvoice")

        def handshake(alias: str) -> dict[str, Any]:
            request_id = f"sdkgw_{alias}_{uuid.uuid4().hex[:12]}"
            trace_id = uuid.uuid4().hex
            lane = "backvoice" if alias == "me-anna-backvoice" else "main"
            payload = sdk_envelope.build_hidden_probe_request(
                model_alias=alias,
                prompt_text=f"SDK-1 hidden synthetic handshake for {alias}. Reply with one short line only.",
                lane=lane,
                request_id=request_id,
                trace_id=trace_id,
                synthetic_marker=sdk_envelope.PROBE_FAMILIES["handshake"],
            )
            response = _http_json("POST", f"{base_url}/chat/completions", payload)
            _assert(response.get("model") == alias, f"{alias} handshake should return the alias model")
            me_anna = response.get("me_anna") if isinstance(response.get("me_anna"), dict) else {}
            _assert(me_anna.get("status") == "PASS", f"{alias} handshake should succeed")
            _assert(me_anna.get("syntheticHidden") is True, f"{alias} handshake should remain syntheticHidden")
            _assert(str(me_anna.get("authProfileRef") or ""), f"{alias} handshake should expose authProfileRef")
            _assert(str(me_anna.get("accountFingerprint") or ""), f"{alias} handshake should expose accountFingerprint")
            _assert(str(me_anna.get("requestId") or ""), f"{alias} handshake should expose requestId")
            _assert(str(me_anna.get("traceId") or ""), f"{alias} handshake should expose traceId")
            _assert(int(me_anna.get("latencyMs") or 0) >= 0, f"{alias} handshake should expose latencyMs")
            _assert(str(me_anna.get("providerEnvelopeVersion") or "") == sdk_envelope.PROVIDER_ENVELOPE_VERSION, f"{alias} handshake should expose providerEnvelopeVersion")
            _assert(bool(me_anna.get("cleanupObserved")), f"{alias} handshake should observe cleanup")
            _assert(not bool(me_anna.get("sessionResidueObserved")), f"{alias} handshake should not leave session residue")
            return me_anna

        main_handshake = handshake("me-anna-main")
        backvoice_handshake = handshake("me-anna-backvoice")

        sdk_registry.record_gateway_handshake_state(
            WORKSPACE,
            gateway_mode="custom",
            gateway_base_url=base_url,
            lane="main",
            status="PASS",
            model_alias="me-anna-main",
            request_id=str(main_handshake.get("requestId") or ""),
            trace_id=str(main_handshake.get("traceId") or ""),
            latency_ms=int(main_handshake.get("latencyMs") or 0),
            auth_profile_ref=str(main_handshake.get("authProfileRef") or ""),
            account_fingerprint=str(main_handshake.get("accountFingerprint") or ""),
            synthetic_hidden=True,
            lane_summary="main hidden synthetic gateway handshake passed",
            summary="custom SDK gateway handshakes passed for main and backvoice",
        )
        sdk_registry.record_gateway_handshake_state(
            WORKSPACE,
            gateway_mode="custom",
            gateway_base_url=base_url,
            lane="backvoice",
            status="PASS",
            model_alias="me-anna-backvoice",
            request_id=str(backvoice_handshake.get("requestId") or ""),
            trace_id=str(backvoice_handshake.get("traceId") or ""),
            latency_ms=int(backvoice_handshake.get("latencyMs") or 0),
            auth_profile_ref=str(backvoice_handshake.get("authProfileRef") or ""),
            account_fingerprint=str(backvoice_handshake.get("accountFingerprint") or ""),
            synthetic_hidden=True,
            lane_summary="backvoice hidden synthetic gateway handshake passed",
            summary="custom SDK gateway handshakes passed for main and backvoice",
        )
    finally:
        _run_json_command(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TOOLS_DIR / "stop_me_anna_sdk_gateway.ps1"), "-WorkspaceRoot", str(WORKSPACE)],
            timeout=120,
        )
        status_stopped = _run_json_command(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TOOLS_DIR / "status_me_anna_sdk_gateway.ps1"), "-WorkspaceRoot", str(WORKSPACE)],
            timeout=60,
        )
        _assert(not bool(status_stopped.get("running")), "SDK gateway status should show stopped after stop")
        _assert(int(status_stopped.get("processCount") or 0) == 0, "SDK gateway stop should leave zero wrapper processes")

    after = _status_snapshot()
    after_latest_turn = (after.get("latestTurn") or {}) if isinstance(after.get("latestTurn"), dict) else {}
    after_latest_turn_id = after_latest_turn.get("turnId")
    after_pending_main = int(after.get("pendingMainReviewCount") or 0)
    after_pending_delivery = int(((after.get("operatorMessageDeliveryState") or {}) if isinstance(after.get("operatorMessageDeliveryState"), dict) else {}).get("pendingVisibleCount") or 0)
    after_main_request = (((after.get("providerProvenanceSummary") or {}) if isinstance(after.get("providerProvenanceSummary"), dict) else {}).get("latestMainCall") or {}) if isinstance(((after.get("providerProvenanceSummary") or {}) if isinstance(after.get("providerProvenanceSummary"), dict) else {}).get("latestMainCall"), dict) else {}
    after_backvoice_request = (((after.get("providerProvenanceSummary") or {}) if isinstance(after.get("providerProvenanceSummary"), dict) else {}).get("latestBackvoiceCall") or {}) if isinstance(((after.get("providerProvenanceSummary") or {}) if isinstance(after.get("providerProvenanceSummary"), dict) else {}).get("latestBackvoiceCall"), dict) else {}
    after_main_budget = (((after.get("mainCallBudgetSummary") or {}) if isinstance(after.get("mainCallBudgetSummary"), dict) else {}).get("latestMainPreflight") or {}) if isinstance(((after.get("mainCallBudgetSummary") or {}) if isinstance(after.get("mainCallBudgetSummary"), dict) else {}).get("latestMainPreflight"), dict) else {}
    after_transport_policy = (((after.get("sdkRuntimeState") or {}) if isinstance(after.get("sdkRuntimeState"), dict) else {}).get("latestMainTransportPolicy") or {}) if isinstance(((after.get("sdkRuntimeState") or {}) if isinstance(after.get("sdkRuntimeState"), dict) else {}).get("latestMainTransportPolicy"), dict) else {}

    latest_turn_preview = str(after_latest_turn.get("promptPreview") or "")
    _assert("[SDK-1 hidden synthetic" not in latest_turn_preview, "latest visible turn must not expose the hidden synthetic handshake prompt")
    _assert("SDK-1 isolated explicit-session probe." not in latest_turn_preview, "latest visible turn must not expose the explicit-session probe prompt")
    _assert(before_pending_main == after_pending_main, "hidden synthetic handshakes must not change pendingMainReviewCount")
    _assert(before_pending_delivery == after_pending_delivery, "hidden synthetic handshakes must not change pending operator delivery count")
    _assert(
        after_main_request.get("requestId") != main_handshake.get("requestId"),
        "hidden synthetic main handshake must not become latest visible main provenance",
    )
    _assert(
        after_main_budget.get("requestId") != main_handshake.get("requestId"),
        "hidden synthetic main handshake must not become latest visible main budget preflight",
    )
    _assert(
        after_transport_policy.get("requestId") != main_handshake.get("requestId"),
        "hidden synthetic main handshake must not become latest visible SDK transport policy",
    )
    _assert(
        after_backvoice_request.get("requestId") != backvoice_handshake.get("requestId"),
        "hidden synthetic backvoice handshake must not become latest visible backvoice provenance",
    )
    guard_state = sdk_compare.normalize_handshake_guard_state(
        workspace=WORKSPACE,
        before_latest_turn_id=str(before_latest_turn_id or ""),
        main_request_id=str(main_handshake.get("requestId") or ""),
        backvoice_request_id=str(backvoice_handshake.get("requestId") or ""),
        cleanup_observed=bool(main_handshake.get("cleanupObserved")) and bool(backvoice_handshake.get("cleanupObserved")),
        session_residue_observed=bool(main_handshake.get("sessionResidueObserved")) or bool(backvoice_handshake.get("sessionResidueObserved")),
    )
    _assert(guard_state.get("visibleLeak") is False, "guard contract should report no visible leak")
    _assert(guard_state.get("artifactLeak") is False, "guard contract should report no artifact leak")
    _assert(guard_state.get("cleanupObserved") is True, "guard contract should report cleanup observed")
    _assert(guard_state.get("sessionResidueObserved") is False, "guard contract should report zero session residue")
    _assert(str(guard_state.get("providerEnvelopeVersion") or "") == sdk_envelope.PROVIDER_ENVELOPE_VERSION, "guard contract should expose provider envelope version")

    state = sdk_registry.load_sdk_runtime_state(WORKSPACE)
    handshake_state = state.get("gatewayHandshakeState") if isinstance(state.get("gatewayHandshakeState"), dict) else {}
    _assert(handshake_state.get("gatewayMode") == "custom", "gatewayHandshakeState should persist custom gateway mode")
    _assert(str(handshake_state.get("gatewayBaseUrl") or "") == base_url, "gatewayHandshakeState should persist base URL")
    _assert(((handshake_state.get("mainHandshake") or {}) if isinstance(handshake_state.get("mainHandshake"), dict) else {}).get("syntheticHidden") is True, "main handshake state should be synthetic hidden")
    _assert(((handshake_state.get("backvoiceHandshake") or {}) if isinstance(handshake_state.get("backvoiceHandshake"), dict) else {}).get("syntheticHidden") is True, "backvoice handshake state should be synthetic hidden")

    print("PASS sdk_gateway_handshake_selftest")


if __name__ == "__main__":
    raise SystemExit(main())
