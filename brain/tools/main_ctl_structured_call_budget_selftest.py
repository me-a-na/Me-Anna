#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_call_budget
import me_anna_main_ctl_semantic_engine as engine


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="main-structured-budget-"))
    original_load_gateway_config = engine.me_anna_sdk_gateway.load_gateway_config
    original_call_main_lane = engine.me_anna_sdk_gateway.call_main_lane
    try:
        engine.me_anna_sdk_gateway.load_gateway_config = lambda _workspace: {
            "model": "gpt-5.4",
            "requestTimeoutSeconds": 1,
        }

        def fake_call_main_lane(*args, **kwargs):
            inner = {"semanticOwner": "main_ctl", "ok": True}
            outer = {"answer": json.dumps(inner, ensure_ascii=True)}
            return True, {
                "content": json.dumps(outer, ensure_ascii=True),
                "httpStatus": 200,
                "responseStatus": "completed",
                "latencyMs": 7,
                "usage": {"input_tokens": 321, "output_tokens": 12},
            }

        engine.me_anna_sdk_gateway.call_main_lane = fake_call_main_lane
        result = engine.call_main_structured_json(
            workspace,
            instructions="Return JSON.",
            context_pack={
                "alwaysCoreDeck": {
                    "turnId": "turn-budget-boundary",
                    "threadId": "agent:main:telegram:direct:budget",
                    "prompt": "who are you?",
                    "surfaceCatalog": [],
                }
            },
            schema={"type": "object", "additionalProperties": True},
            request_kind="main_ctl_evidence_planner",
        )
        require(result.get("ok") is True, f"structured call should pass, got {result}", failures)
        budget = (result.get("transport") or {}).get("mainCallBudget") if isinstance(result.get("transport"), dict) else {}
        require(budget.get("requestKind") == "main_ctl_evidence_planner", "budget must preserve request kind", failures)
        require(budget.get("turnId") == "turn-budget-boundary", "budget must preserve turn id", failures)
        require(budget.get("sessionKey") == "agent:main:telegram:direct:budget", "budget must preserve session key", failures)
        require(budget.get("providerUsage", {}).get("input_tokens") == 321, "budget must preserve provider usage", failures)
        require(any(item.get("name") == "alwaysCoreDeck" for item in budget.get("components", [])), "budget must count AlwaysCoreDeck component", failures)
        state = me_anna_call_budget.load_state(workspace)
        latest = state.get("latestMainRecordedCall") if isinstance(state.get("latestMainRecordedCall"), dict) else {}
        require(latest.get("requestKind") == "main_ctl_evidence_planner", "budget observation must be persisted", failures)
    finally:
        engine.me_anna_sdk_gateway.load_gateway_config = original_load_gateway_config
        engine.me_anna_sdk_gateway.call_main_lane = original_call_main_lane
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL main_ctl_structured_call_budget_selftest\n- " + "\n- ".join(failures))
    print("PASS main_ctl_structured_call_budget_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
