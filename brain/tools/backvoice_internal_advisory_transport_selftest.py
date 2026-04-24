#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import tempfile

import backvoice_gateway
import backvoice_worker


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="backvoice-internal-transport-") as tmp:
        workspace = pathlib.Path(tmp)
        (workspace / backvoice_worker.POLICY_REL).parent.mkdir(parents=True, exist_ok=True)
        backvoice_worker.write_json(workspace / backvoice_worker.POLICY_REL, backvoice_worker.default_policy())
        original_gateway = backvoice_gateway.gateway_ws_call_json
        original_snapshot = backvoice_gateway.session_snapshot
        try:
            backvoice_gateway.gateway_ws_call_json = lambda *args, **kwargs: ({"runId": "run-1"}, "", 3)  # type: ignore[assignment]

            def fake_snapshot(*args, **kwargs):
                advisory = {
                    "consultId": "bwc_test_1",
                    "ownedBy": "main_ctl",
                    "semanticOwner": "main_ctl",
                    "inventoryId": "canonical_self_inventory_test",
                    "contextInventoryId": "current_operator_context_inventory_test",
                    "role": "internal_advisory_thought",
                    "modeUsed": "reflective",
                    "interpretationNotes": ["Main should answer from current self truth."],
                    "deeperMechanismNotes": [],
                    "contradictions": [],
                    "alternativeReadings": [],
                    "possibleRelevantOrgans": ["main_lane", "codex_backvoice"],
                    "possibleRelevantWhatTags": ["canonical_name"],
                    "proposalCandidates": [],
                    "confidence": 0.74,
                    "truthStatus": "evidence_only",
                    "mayCommit": False,
                    "maySpeak": False,
                    "organismInternal": True,
                }
                return {
                    "messages": [
                        {
                            "role": "assistant",
                            "content": [{"type": "text", "text": json.dumps(advisory, ensure_ascii=True)}],
                        }
                    ]
                }, "", 2

            backvoice_gateway.session_snapshot = fake_snapshot  # type: ignore[assignment]
            response, error, _latency = backvoice_gateway.call_gateway(
                workspace,
                {
                    "requestId": "req-1",
                    "requestKind": "backvoice_internal_advisory",
                    "advisoryPrompt": "internal advisory prompt",
                    "structuredPayload": {"backvoiceConsultContract": {"consultId": "bwc_test_1"}},
                },
                timeout_seconds=15,
            )
        finally:
            backvoice_gateway.gateway_ws_call_json = original_gateway  # type: ignore[assignment]
            backvoice_gateway.session_snapshot = original_snapshot  # type: ignore[assignment]
        require(not error, f"gateway should not return an error: {error}")
        require(isinstance(response, dict), "gateway should return a structured response")
        structured = response.get("structuredPayload") if isinstance(response.get("structuredPayload"), dict) else {}
        require(str(response.get("requestKind") or "") == "backvoice_internal_advisory", "requestKind must be preserved")
        require(str(structured.get("role") or "") == "internal_advisory_thought", "transport should parse structured advisory thought")
        require("candidateVisibleAnswer" not in structured, "transport must not treat advisory thought as visible answer ownership")
    print("PASS backvoice_internal_advisory_transport_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL backvoice_internal_advisory_transport_selftest\n- {exc}")
