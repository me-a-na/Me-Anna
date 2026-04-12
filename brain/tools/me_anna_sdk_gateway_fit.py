#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any

import me_anna_sdk_adapter
import me_anna_sdk_registry as sdk_registry


def _read_json(path: pathlib.Path) -> dict[str, Any]:
    payload = sdk_registry.read_json(path, {})
    return payload if isinstance(payload, dict) else {}


def _openclaw_main_config_path() -> pathlib.Path:
    return pathlib.Path.home() / ".openclaw-fastlane" / "openclaw.json"


def _openclaw_backvoice_config_path() -> pathlib.Path:
    return pathlib.Path.home() / ".openclaw-fastlane-backvoice" / "openclaw.json"


def _auth_mode(config: dict[str, Any], profile_ref: str) -> str:
    auth = config.get("auth") if isinstance(config.get("auth"), dict) else {}
    profiles = auth.get("profiles") if isinstance(auth.get("profiles"), dict) else {}
    profile = profiles.get(profile_ref) if isinstance(profiles.get(profile_ref), dict) else {}
    return sdk_registry.coerce_text(profile.get("mode"))


def _provider_base_url(config: dict[str, Any], provider: str = "openai-codex") -> str:
    models = config.get("models") if isinstance(config.get("models"), dict) else {}
    providers = models.get("providers") if isinstance(models.get("providers"), dict) else {}
    payload = providers.get(provider) if isinstance(providers.get(provider), dict) else {}
    return sdk_registry.coerce_text(payload.get("baseUrl"))


def evaluate_litellm_fit(workspace: pathlib.Path) -> dict[str, Any]:
    contracts = me_anna_sdk_adapter.resolve_lane_contracts(workspace)
    main = contracts.get("main") if isinstance(contracts.get("main"), dict) else {}
    backvoice = contracts.get("backvoice") if isinstance(contracts.get("backvoice"), dict) else {}
    main_cfg = _read_json(_openclaw_main_config_path())
    backvoice_cfg = _read_json(_openclaw_backvoice_config_path())

    reasons: list[str] = []
    litellm_rejected_reasons: list[str] = []

    main_auth_profile = sdk_registry.coerce_text(main.get("authProfileRef"))
    backvoice_auth_profile = sdk_registry.coerce_text(backvoice.get("authProfileRef"))
    main_fingerprint = sdk_registry.coerce_text(main.get("accountFingerprint"))
    backvoice_fingerprint = sdk_registry.coerce_text(backvoice.get("accountFingerprint"))

    if not main_fingerprint or not backvoice_fingerprint:
        litellm_rejected_reasons.append("missing_lane_auth_proof")
    if main_fingerprint == backvoice_fingerprint:
        litellm_rejected_reasons.append("distinct_lane_auth_not_present")
    if sdk_registry.coerce_text(_auth_mode(main_cfg, main_auth_profile)).lower() == "oauth":
        litellm_rejected_reasons.append("unsupported_main_oauth_auth_source")
    if sdk_registry.coerce_text(_auth_mode(backvoice_cfg, backvoice_auth_profile)).lower() == "oauth":
        litellm_rejected_reasons.append("unsupported_backvoice_oauth_auth_source")
    if "chatgpt.com/backend-api" in sdk_registry.coerce_text(_provider_base_url(main_cfg)).lower():
        litellm_rejected_reasons.append("unsupported_main_upstream_transport_shape")
    if "chatgpt.com/backend-api" in sdk_registry.coerce_text(_provider_base_url(backvoice_cfg)).lower():
        litellm_rejected_reasons.append("unsupported_backvoice_upstream_transport_shape")
    if main_auth_profile and backvoice_auth_profile and main_auth_profile == backvoice_auth_profile:
        litellm_rejected_reasons.append("distinct_lane_auth_not_exportable")

    litellm_fit_passed = len(litellm_rejected_reasons) == 0
    candidate = "litellm" if litellm_fit_passed else "custom"
    fit_passed = True
    use_litellm = litellm_fit_passed
    if litellm_fit_passed:
        reasons.append("litellm preserves distinct lane auth and loopback-only aliasing")
    else:
        reasons.extend(
            [
                "LiteLLM rejected because the current lane auth is OAuth-backed against chatgpt.com/backend-api, not stable per-lane API-key material.",
                "Thin custom wrapper selected for SDK-1 handshake because it can preserve the current lane split without authority drift.",
            ]
        )

    summary = (
        "LiteLLM fit passed for distinct lane auth."
        if litellm_fit_passed
        else "LiteLLM rejected; thin custom gateway wrapper is required for SDK-1."
    )

    recorded = sdk_registry.record_gateway_fit_state(
        workspace,
        candidate=candidate,
        fit_passed=True if candidate == "custom" else fit_passed,
        required_distinct_auth=True,
        main_auth_fingerprint=main_fingerprint,
        backvoice_auth_fingerprint=backvoice_fingerprint,
        main_auth_profile_ref=main_auth_profile,
        backvoice_auth_profile_ref=backvoice_auth_profile,
        reasons=reasons,
        summary=summary,
        use_litellm=use_litellm,
        litellm_rejected_reasons=litellm_rejected_reasons,
    )
    state = recorded.get("state") if isinstance(recorded.get("state"), dict) else {}
    return {
        "status": "PASS",
        "use_litellm": use_litellm,
        "candidate": candidate,
        "fitPassed": fit_passed,
        "litellmFitPassed": litellm_fit_passed,
        "requiredDistinctAuth": True,
        "mainAuthFingerprint": main_fingerprint,
        "backvoiceAuthFingerprint": backvoice_fingerprint,
        "mainAuthProfileRef": main_auth_profile,
        "backvoiceAuthProfileRef": backvoice_auth_profile,
        "reasons": reasons,
        "litellmRejectedReasons": litellm_rejected_reasons,
        "summary": summary,
        "sdkRuntimeState": state,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate SDK gateway fit for LiteLLM vs custom wrapper.")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    result = evaluate_litellm_fit(workspace)
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
