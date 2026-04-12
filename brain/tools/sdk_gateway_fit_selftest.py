#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import sys

import me_anna_sdk_gateway_fit


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    workspace = pathlib.Path(__file__).resolve().parents[2]
    result = me_anna_sdk_gateway_fit.evaluate_litellm_fit(workspace)
    _assert(result.get("status") == "PASS", "fit evaluation should return PASS")
    _assert(result.get("use_litellm") is False, "current auth/transport shape should reject LiteLLM")
    _assert(result.get("fitPassed") is True, "the chosen gateway candidate should still fit")
    _assert(result.get("litellmFitPassed") is False, "LiteLLM fit should fail for the current repo state")
    rejected = result.get("litellmRejectedReasons") if isinstance(result.get("litellmRejectedReasons"), list) else []
    _assert(
        "unsupported_main_oauth_auth_source" in rejected or "unsupported_backvoice_oauth_auth_source" in rejected,
        "fit evaluation should reject OAuth-backed lane auth for LiteLLM",
    )
    _assert(
        "distinct_lane_auth_not_exportable" in rejected,
        "fit evaluation should record that distinct lane auth is not exportable to stable LiteLLM config",
    )
    _assert(result.get("candidate") == "custom", "custom wrapper should be selected when LiteLLM is rejected")
    state = result.get("sdkRuntimeState") if isinstance(result.get("sdkRuntimeState"), dict) else {}
    fit_state = state.get("gatewayFitState") if isinstance(state.get("gatewayFitState"), dict) else {}
    _assert(fit_state.get("candidate") == "custom", "gatewayFitState should persist the custom candidate")
    print("PASS sdk_gateway_fit_selftest")


if __name__ == "__main__":
    raise SystemExit(main())
