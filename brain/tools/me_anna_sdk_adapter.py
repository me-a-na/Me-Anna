from __future__ import annotations

import base64
import json
import pathlib
from typing import Any

import me_anna_sdk_registry as sdk_registry


def _normalize_lane(lane: str) -> str:
    normalized = sdk_registry.coerce_text(lane).lower()
    return "backvoice" if normalized == "backvoice" else "main"


def fastlane_main_auth_path() -> pathlib.Path:
    return pathlib.Path.home() / ".openclaw-fastlane" / "agents" / "main" / "agent" / "auth-profiles.json"


def fastlane_backvoice_runtime_auth_path() -> pathlib.Path:
    return pathlib.Path.home() / ".openclaw-fastlane-backvoice" / "agents" / "backvoice" / "agent" / "auth-profiles.json"


def _load_auth_profile_payload(path: pathlib.Path) -> dict[str, Any]:
    payload = sdk_registry.read_json(path, {})
    return payload if isinstance(payload, dict) else {}


def _decode_unverified_jwt_payload(token: Any) -> dict[str, Any]:
    text = sdk_registry.coerce_text(token)
    if not text:
        return {}
    parts = text.split(".")
    if len(parts) < 2:
        return {}
    segment = parts[1].strip()
    if not segment:
        return {}
    padding = "=" * ((4 - (len(segment) % 4)) % 4)
    try:
        decoded = base64.urlsafe_b64decode((segment + padding).encode("ascii"))
        parsed = json.loads(decoded.decode("utf-8"))
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _auth_profile_identity(profile_payload: dict[str, Any]) -> dict[str, str]:
    payload = profile_payload if isinstance(profile_payload, dict) else {}
    token_payload = _decode_unverified_jwt_payload(payload.get("access"))
    auth_block = (
        token_payload.get("https://api.openai.com/auth")
        if isinstance(token_payload.get("https://api.openai.com/auth"), dict)
        else {}
    )
    profile_block = (
        token_payload.get("https://api.openai.com/profile")
        if isinstance(token_payload.get("https://api.openai.com/profile"), dict)
        else {}
    )
    account_id = (
        sdk_registry.coerce_text(payload.get("accountId"))
        or sdk_registry.coerce_text(auth_block.get("chatgpt_account_id"))
        or sdk_registry.coerce_text(auth_block.get("user_id"))
    )
    email = sdk_registry.coerce_text(profile_block.get("email"))
    parts = []
    if account_id:
        parts.append(f"account:{account_id}")
    if email:
        parts.append(f"email:{email.lower()}")
    return {
        "accountId": account_id,
        "email": email,
        "fingerprint": "|".join(parts),
    }


def active_auth_profile_snapshot(path: pathlib.Path, *, provider: str = "openai-codex") -> dict[str, Any]:
    payload = _load_auth_profile_payload(path)
    profiles = payload.get("profiles") if isinstance(payload.get("profiles"), dict) else {}
    order = payload.get("order") if isinstance(payload.get("order"), dict) else {}
    last_good = payload.get("lastGood") if isinstance(payload.get("lastGood"), dict) else {}
    selected = ""
    ordered = order.get(provider) if isinstance(order.get(provider), list) else []
    for item in ordered:
        candidate = sdk_registry.coerce_text(item)
        if candidate and isinstance(profiles.get(candidate), dict):
            selected = candidate
            break
    if not selected:
        candidate = sdk_registry.coerce_text(last_good.get(provider))
        if candidate and isinstance(profiles.get(candidate), dict):
            selected = candidate
    if not selected:
        for key, item in profiles.items():
            candidate = sdk_registry.coerce_text(key)
            if candidate.startswith(f"{provider}:") and isinstance(item, dict):
                selected = candidate
                break
    profile_payload = profiles.get(selected) if isinstance(profiles.get(selected), dict) else {}
    identity = _auth_profile_identity(profile_payload)
    return {
        "path": str(path),
        "provider": provider,
        "selectedProfileId": selected,
        "selectedAccountId": sdk_registry.coerce_text(identity.get("accountId")),
        "selectedAccountEmail": sdk_registry.coerce_text(identity.get("email")),
        "selectedAccountFingerprint": sdk_registry.coerce_text(identity.get("fingerprint")),
        "expires": sdk_registry.coerce_text(profile_payload.get("expires")),
        "availableProfiles": sorted(
            [
                sdk_registry.coerce_text(key)
                for key, item in profiles.items()
                if isinstance(item, dict) and sdk_registry.coerce_text(key).startswith(f"{provider}:")
            ]
        ),
        "order": [sdk_registry.coerce_text(item) for item in ordered if sdk_registry.coerce_text(item)],
        "lastGood": sdk_registry.coerce_text(last_good.get(provider)),
    }


def resolve_lane_auth_snapshot(lane: str) -> dict[str, Any]:
    normalized_lane = _normalize_lane(lane)
    if normalized_lane == "backvoice":
        return active_auth_profile_snapshot(fastlane_backvoice_runtime_auth_path())
    return active_auth_profile_snapshot(fastlane_main_auth_path())


def resolve_lane_contract(workspace: pathlib.Path, lane: str) -> dict[str, Any]:
    config = sdk_registry.load_runtime_config(workspace)
    state = sdk_registry.load_sdk_runtime_state(workspace)
    normalized_lane = _normalize_lane(lane)
    model_key = "backvoiceModelAlias" if normalized_lane == "backvoice" else "mainModelAlias"
    auth_snapshot = resolve_lane_auth_snapshot(normalized_lane)
    gateway_mode = (
        sdk_registry.coerce_text(state.get("gatewayMode"))
        or sdk_registry.coerce_text(config.get("gatewayMode"))
        or "none"
    )
    gateway_base_url = (
        sdk_registry.coerce_text(state.get("gatewayBaseUrl"))
        or sdk_registry.coerce_text(config.get("gatewayBaseUrl"))
    )
    gateway_configured = bool(state.get("gatewayConfigured")) or bool(config.get("gatewayConfigured")) or bool(gateway_base_url)
    return {
        "lane": normalized_lane,
        "modelAlias": sdk_registry.coerce_text(config.get(model_key)),
        "gatewayConfigured": gateway_configured,
        "gatewayMode": gateway_mode,
        "gatewayBaseUrl": gateway_base_url,
        "streamingEnabled": bool(config.get("streamingEnabled")),
        "shadowMode": sdk_registry.coerce_text(config.get("shadowMode")) or "off",
        "providerContractVersion": sdk_registry.coerce_int(config.get("providerContractVersion"), 1),
        "authProfileRef": sdk_registry.coerce_text(auth_snapshot.get("selectedProfileId")) or "unknown",
        "accountFingerprint": sdk_registry.coerce_text(auth_snapshot.get("selectedAccountFingerprint")) or "unknown",
    }


def resolve_lane_contracts(workspace: pathlib.Path) -> dict[str, Any]:
    return {
        "main": resolve_lane_contract(workspace, "main"),
        "backvoice": resolve_lane_contract(workspace, "backvoice"),
    }


def adapter_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {
        "kind": "me_anna_sdk_adapter_state_v1",
        **resolve_lane_contracts(workspace),
    }
