#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path
import uuid

import me_anna_sdk_gateway as sdk_gateway
import turn_understanding_openai_transport as transport


def main() -> int:
    workspace = Path(r"C:\OpenClaw Brain FastLane\workspace")
    config = sdk_gateway.load_gateway_config(workspace)
    config["requestTimeoutSeconds"] = 20
    request_id = f"main-hidden-structured-selftest-{uuid.uuid4().hex[:8]}"
    ok, meta = sdk_gateway.call_main_lane(
        workspace,
        config,
        'Return exactly this JSON and nothing else: {"answer":"ok"}',
        request_id,
        f"{request_id}-trace",
        synthetic_marker="main_ctl_probe",
        thinking_level="low",
        request_kind="main_ctl_probe",
    )
    payload = {
        "status": "PASS" if ok else "FAIL",
        "reason": meta.get("summary"),
        "failureClass": "" if ok else "main_hidden_structured_route_unavailable",
        "pathUsed": "main_gateway_openresponses_http",
        "transport": {
            "agentId": "main",
            "clientProfile": "fastlane",
            "sdkModelAlias": "me-anna-main",
            "providerKind": meta.get("providerKind"),
            "sessionKey": meta.get("sessionKey"),
            "responseSessionKey": meta.get("responseSessionKey"),
            "responseId": meta.get("responseId"),
            "responseStatus": meta.get("responseStatus"),
            "completionSource": meta.get("completionSource"),
        },
        "outputText": meta.get("content"),
        "responsePayload": meta.get("responsePayload"),
    }
    print(json.dumps(payload, ensure_ascii=False))
    if not ok:
        return 1
    transport_meta = payload["transport"] if isinstance(payload["transport"], dict) else {}
    if str(transport_meta.get("agentId") or "") != "main":
        return 1
    if str(transport_meta.get("clientProfile") or "") != "fastlane":
        return 1
    if str(transport_meta.get("sdkModelAlias") or "") != "me-anna-main":
        return 1
    if str(transport_meta.get("completionSource") or "") != "response_body":
        return 1
    if str(transport_meta.get("responseStatus") or "") != "completed":
        return 1
    first_json = transport.extract_first_json_object_text(str(meta.get("content") or ""))
    if not first_json:
        return 1
    contract = json.loads(first_json)
    if str(contract.get("answer") or "") != "ok":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
