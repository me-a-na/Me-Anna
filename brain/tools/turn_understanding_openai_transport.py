#!/usr/bin/env python3
"""Local chat-completions transport for the sovereign turn-understander."""

from __future__ import annotations

import json
import pathlib
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from typing import Any

import backvoice_gateway
import backvoice_worker
import headvoice_direct_router
import jsonschema
import me_anna_sdk_session_shell as sdk_session_shell


DEFAULT_PROVIDER_REF = "openai-codex"
DEFAULT_AUTH_PROFILE_REF = "fastlane-backvoice"
DEFAULT_AGENT_ID = "backvoice"
DEFAULT_MODEL = "openai-codex/gpt-5.4"
DEFAULT_REASONING_EFFORT = "xhigh"
DEFAULT_TIMEOUT_SECONDS = 90
DEFAULT_TRANSPORT_MODE = "sdk_chat_completions"
DEFAULT_SDK_BASE_URL = "http://127.0.0.1:18890/v1"
DEFAULT_SDK_HEALTH_URL = "http://127.0.0.1:18890/health"
DEFAULT_SDK_MODEL_ALIAS = "me-anna-backvoice"
DEFAULT_CLIENT_PROFILE = "fastlane-backvoice"
DEFAULT_FALLBACK_MODE = "backvoice_cli"
DEFAULT_GATEWAY_RESPONSES_URL = "http://127.0.0.1:18789/v1/responses"
LEGACY_CLI_SAFE_PROMPT_CHARS = 16000
DEFAULT_SYNTHETIC_MARKER = "turn_understanding_judge"
DEFAULT_REQUEST_KIND = "turn_understanding_judge"
SUPPORTED_REASONING_EFFORTS = {"minimal", "low", "medium", "high", "xhigh"}
REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
WORKSPACE_ROOT = pathlib.Path(__file__).resolve().parents[2]
CANONICAL_SHAPE_GUIDE = (
    'Use the canonical v3 object shape only. '
    'primaryDomain must be one of: self, mission, doctrine, proposal, runtime, memory, history, relationship, directive, policy, implementation_truth, reciprocity, mixed, other. '
    'acts must be an array of objects with actType, priority, clauseText, requestedOutcome. '
    'chosenFrameOriginScope must be one of: none, live_immediate, quoted_embedded, older_carry, history_excerpt, object_projection, other. '
    'chosenFrameKind must be one of: none, assistant_answer_frame, numbered_list, bullet_list, quoted_anchor, proposal_list, self_update_list, runtime_topology_list, history_excerpt, other. '
    'consultPlan must be an object with consultNeeded, consultClass, consultTarget, consultReason, consultOptional, packetWinsEligible, fallbackPolicy, genericFallbackForbidden. '
    'authorityBoundary must be an object with authorityClass, approvalGateState, writeRequested, writeClass, mutationSurface, consequenceRisk. '
    'answerSeed must contain requiredSubject, requiredSurfaceClass, requiredSurfaceId, requiredFrameId, requiredFrameOriginScope, requiredFrameKind, requiredItemOrdinal, mustPreserveFrameBinding, scopeClass, mustStayAbout, mustUseCurrentTruth, requiredSections, forbiddenDriftClasses, explicitShiftRule, styleGuardrails, failClosedNotice. '
    'Never emit legacy keys: scopeFrame, timeFrame, frameSource, selfBinding, missionBinding, directiveBinding, historyBinding.'
)
PRECONTRACT_SHAPE_GUIDE = (
    'Use the sparse TurnUnderstandingPrecontract shape only. '
    'Do not collapse the turn to one winner inside the model. observations must be an object keyed by supported families, and each present family must set present=true with concrete summary/confidence and any supported binding guidance. '
    'bindings must contain frameBinding, referentBinding, selfBinding, proposalBinding, and historyBinding. '
    'A single turn may set multiple observations at once, such as same_self_followup plus reply_choice_followup. '
    'writerIntents belong at top level, not inferred later by lexical fallback. '
    'Do not invent observations that the prompt/context pack do not support.'
)


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = coerce_text(value)
    if len(text) <= max_chars:
        return text
    if max_chars <= 3:
        return text[:max_chars]
    return text[: max_chars - 3].rstrip() + "..."


def compact_instruction_text(value: Any, max_chars: int = 2400) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= max_chars:
        return text
    window = text[:max_chars]
    for marker in (". ", "; ", " "):
        index = window.rfind(marker)
        if index >= int(max_chars * 0.7):
            return window[: index + (0 if marker == " " else 1)].rstrip()
    return window.rstrip()


def default_transport_config() -> dict[str, Any]:
    return {
        "providerRef": DEFAULT_PROVIDER_REF,
        "authProfileRef": DEFAULT_AUTH_PROFILE_REF,
        "agentId": DEFAULT_AGENT_ID,
        "model": DEFAULT_MODEL,
        "reasoningEffort": DEFAULT_REASONING_EFFORT,
        "timeoutSeconds": DEFAULT_TIMEOUT_SECONDS,
        "transportMode": DEFAULT_TRANSPORT_MODE,
        "sdkBaseUrl": DEFAULT_SDK_BASE_URL,
        "sdkHealthUrl": DEFAULT_SDK_HEALTH_URL,
        "sdkModelAlias": DEFAULT_SDK_MODEL_ALIAS,
        "clientProfile": DEFAULT_CLIENT_PROFILE,
        "fallbackMode": DEFAULT_FALLBACK_MODE,
        "gatewayResponsesUrl": DEFAULT_GATEWAY_RESPONSES_URL,
        "gatewayToken": "",
        "workspaceRoot": str(WORKSPACE_ROOT),
        "apiBase": "https://api.openai.com/v1",
        "runtimeRoot": "",
    }


def normalize_transport_config(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    effort = coerce_text(payload.get("reasoningEffort")).lower() or DEFAULT_REASONING_EFFORT
    if effort not in SUPPORTED_REASONING_EFFORTS:
        effort = DEFAULT_REASONING_EFFORT
    sdk_base_url = coerce_text(payload.get("sdkBaseUrl")).rstrip("/")
    sdk_health_url = coerce_text(payload.get("sdkHealthUrl")).rstrip("/")
    gateway_responses_url = coerce_text(payload.get("gatewayResponsesUrl")).rstrip("/")
    api_base = coerce_text(payload.get("apiBase")).rstrip("/")
    return {
        "providerRef": coerce_text(payload.get("providerRef")) or DEFAULT_PROVIDER_REF,
        "authProfileRef": coerce_text(payload.get("authProfileRef")) or DEFAULT_AUTH_PROFILE_REF,
        "agentId": coerce_text(payload.get("agentId")) or DEFAULT_AGENT_ID,
        "model": coerce_text(payload.get("model")) or DEFAULT_MODEL,
        "reasoningEffort": effort,
        "timeoutSeconds": max(10, coerce_int(payload.get("timeoutSeconds"), DEFAULT_TIMEOUT_SECONDS)),
        "transportMode": coerce_text(payload.get("transportMode")).lower() or DEFAULT_TRANSPORT_MODE,
        "sdkBaseUrl": sdk_base_url or DEFAULT_SDK_BASE_URL,
        "sdkHealthUrl": sdk_health_url or DEFAULT_SDK_HEALTH_URL,
        "sdkModelAlias": coerce_text(payload.get("sdkModelAlias")) or DEFAULT_SDK_MODEL_ALIAS,
        "clientProfile": coerce_text(payload.get("clientProfile")) or DEFAULT_CLIENT_PROFILE,
        "fallbackMode": coerce_text(payload.get("fallbackMode")).lower() or DEFAULT_FALLBACK_MODE,
        "gatewayResponsesUrl": gateway_responses_url or DEFAULT_GATEWAY_RESPONSES_URL,
        "gatewayToken": coerce_text(payload.get("gatewayToken")),
        "workspaceRoot": coerce_text(payload.get("workspaceRoot")) or str(WORKSPACE_ROOT),
        "apiBase": api_base or "https://api.openai.com/v1",
        "runtimeRoot": coerce_text(payload.get("runtimeRoot")),
    }


def workspace_root_for_transport(config: dict[str, Any]) -> pathlib.Path:
    explicit = coerce_text(config.get("workspaceRoot"))
    if explicit:
        return pathlib.Path(explicit).expanduser()
    return WORKSPACE_ROOT


def runtime_root_for_transport(config: dict[str, Any]) -> pathlib.Path | None:
    explicit = coerce_text(config.get("runtimeRoot"))
    if explicit:
        return pathlib.Path(explicit).expanduser()
    profile = coerce_text(config.get("clientProfile")) or coerce_text(config.get("authProfileRef"))
    return backvoice_gateway.client_runtime_root_for_profile(profile)


def agent_dir_for_transport(config: dict[str, Any]) -> pathlib.Path | None:
    runtime_root = runtime_root_for_transport(config)
    if runtime_root is None:
        return None
    return runtime_root / "agents" / coerce_text(config.get("agentId")) / "agent"


def auth_profiles_path_for_transport(config: dict[str, Any]) -> pathlib.Path | None:
    agent_dir = agent_dir_for_transport(config)
    if agent_dir is None:
        return None
    return agent_dir / "auth-profiles.json"


def gateway_responses_url_for_transport(config: dict[str, Any]) -> str:
    explicit = coerce_text(config.get("gatewayResponsesUrl")).rstrip("/")
    if explicit:
        return explicit
    workspace = workspace_root_for_transport(config)
    policy = backvoice_gateway.load_gateway_policy(workspace)
    host = coerce_text(policy.get("host")) or "127.0.0.1"
    port = max(1, coerce_int(policy.get("port"), 18789))
    return f"http://{host}:{port}/v1/responses"


def gateway_token_for_transport(config: dict[str, Any]) -> str:
    explicit = coerce_text(config.get("gatewayToken"))
    if explicit:
        return explicit
    return backvoice_gateway.gateway_token(workspace_root_for_transport(config))


def load_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def selected_provider_profile_id(store: dict[str, Any], config: dict[str, Any], agent_dir: pathlib.Path) -> str:
    profiles = store.get("profiles") if isinstance(store.get("profiles"), dict) else {}
    auth_profile_ref = coerce_text(config.get("authProfileRef"))
    if auth_profile_ref.startswith(f"{coerce_text(config.get('providerRef'))}:") and isinstance(profiles.get(auth_profile_ref), dict):
        return auth_profile_ref
    return headvoice_direct_router.get_agent_order_profile(
        agent_dir=agent_dir,
        provider=coerce_text(config.get("providerRef")) or DEFAULT_PROVIDER_REF,
    )


def token_expiry_epoch_seconds(profile_payload: dict[str, Any]) -> int:
    payload = profile_payload if isinstance(profile_payload, dict) else {}
    expires = coerce_int(payload.get("expires"), 0)
    if expires > 10_000_000_000:
        expires //= 1000
    jwt_payload = headvoice_direct_router.decode_unverified_jwt_payload(payload.get("access"))
    jwt_exp = coerce_int(jwt_payload.get("exp"), 0)
    candidates = [candidate for candidate in (expires, jwt_exp) if candidate > 0]
    return min(candidates) if candidates else 0


def resolve_auth_profile_metadata(config: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_transport_config(config)
    path = auth_profiles_path_for_transport(normalized)
    agent_dir = agent_dir_for_transport(normalized)
    runtime_root = runtime_root_for_transport(normalized)
    if path is None or agent_dir is None or runtime_root is None or not path.exists():
        return {
            "authProfileRef": normalized.get("authProfileRef"),
            "clientProfile": normalized.get("clientProfile"),
            "agentId": normalized.get("agentId"),
            "authProfilesPath": str(path) if path is not None else "",
            "agentDir": str(agent_dir) if agent_dir is not None else "",
            "runtimeRoot": str(runtime_root) if runtime_root is not None else "",
            "selectedProfileId": "",
            "accountFingerprint": "",
            "expiresAt": 0,
            "metadataAvailable": False,
        }
    store = load_json(path)
    profiles = store.get("profiles") if isinstance(store.get("profiles"), dict) else {}
    selected_profile_id = selected_provider_profile_id(store, normalized, agent_dir)
    profile_payload = profiles.get(selected_profile_id) if isinstance(profiles.get(selected_profile_id), dict) else {}
    identity = headvoice_direct_router.auth_profile_identity(profile_payload) if profile_payload else {}
    return {
        "authProfileRef": normalized.get("authProfileRef"),
        "clientProfile": normalized.get("clientProfile"),
        "agentId": normalized.get("agentId"),
        "authProfilesPath": str(path),
        "agentDir": str(agent_dir),
        "runtimeRoot": str(runtime_root),
        "selectedProfileId": selected_profile_id,
        "accountFingerprint": coerce_text(identity.get("fingerprint")),
        "expiresAt": token_expiry_epoch_seconds(profile_payload) if profile_payload else 0,
        "metadataAvailable": bool(selected_profile_id),
    }


def build_composed_prompt(*, instructions: str, context_pack: dict[str, Any], schema: dict[str, Any]) -> str:
    context_text = json.dumps(context_pack, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    instruction_text = compact_instruction_text(instructions)
    required_top = [coerce_text(item) for item in (schema.get("required") if isinstance(schema.get("required"), list) else []) if coerce_text(item)]
    answer_seed_required = [
        coerce_text(item)
        for item in (
            (((schema.get("properties") or {}) if isinstance(schema.get("properties"), dict) else {}).get("answerSeed") or {})
            if isinstance((((schema.get("properties") or {}) if isinstance(schema.get("properties"), dict) else {}).get("answerSeed") or {}), dict)
            else {}
        ).get("required", [])
        if coerce_text(item)
    ]
    consult_required = [
        coerce_text(item)
        for item in (
            (((schema.get("properties") or {}) if isinstance(schema.get("properties"), dict) else {}).get("consultPlan") or {})
            if isinstance((((schema.get("properties") or {}) if isinstance(schema.get("properties"), dict) else {}).get("consultPlan") or {}), dict)
            else {}
        ).get("required", [])
        if coerce_text(item)
    ]
    writer_required = [
        coerce_text(item)
        for item in (
            (((schema.get("$defs") or {}) if isinstance(schema.get("$defs"), dict) else {}).get("writerIntent") or {})
            if isinstance((((schema.get("$defs") or {}) if isinstance(schema.get("$defs"), dict) else {}).get("writerIntent") or {}), dict)
            else {}
        ).get("required", [])
        if coerce_text(item)
    ]
    schema_brief = " | ".join(
        part
        for part in [
            f"top-level required={','.join(required_top)}" if required_top else "",
            f"answerSeed required={','.join(answer_seed_required)}" if answer_seed_required else "",
            f"consultPlan required={','.join(consult_required)}" if consult_required else "",
            f"writerIntent required={','.join(writer_required)}" if writer_required else "",
        ]
        if part
    )
    parts = [
        "[ME-ANNA hidden synthetic turn_understanding_judge]",
        "Return exactly one raw JSON object that matches the supplied schema.",
        "Do not use tools. Do not browse. Do not call read, search, sessions, memory, or web helpers.",
        "Do not wrap the answer in markdown or code fences.",
        "The first non-whitespace character must be '{' and the last must be '}'.",
        "",
        "Judge instructions:",
        instruction_text,
        "",
        "Canonical shape guide:",
        canonical_shape_guide_for_schema(schema),
        "",
        "Compact schema brief:",
        schema_brief,
        "",
        "Context pack:",
        context_text,
    ]
    return "\n".join(part for part in parts if part is not None).strip()


def build_request_body(
    *,
    instructions: str,
    context_pack: dict[str, Any],
    schema: dict[str, Any],
    transport_config: dict[str, Any],
) -> dict[str, Any]:
    config = normalize_transport_config(transport_config)
    request_id = f"turn_understanding_{coerce_text(context_pack.get('turnId')) or uuid.uuid4().hex}"
    trace_id = uuid.uuid4().hex
    return {
        "model": coerce_text(config.get("sdkModelAlias")) or DEFAULT_SDK_MODEL_ALIAS,
        "messages": [
            {
                "role": "user",
                "content": build_composed_prompt(
                    instructions=instructions,
                    context_pack=context_pack,
                    schema=schema,
                ),
            }
        ],
        "metadata": {
            "turn_id": coerce_text(context_pack.get("turnId")),
            "origin_class": "synthetic_probe",
            "visibility_class": "hidden_synthetic",
            "synthetic_marker": DEFAULT_SYNTHETIC_MARKER,
            "trace_id": trace_id,
            "thinking_level": coerce_text(config.get("reasoningEffort")) or DEFAULT_REASONING_EFFORT,
            "request_kind": DEFAULT_REQUEST_KIND,
        },
        "request_id": request_id,
    }


def extract_chat_completion_text(payload: dict[str, Any]) -> str:
    choices = payload.get("choices") if isinstance(payload.get("choices"), list) else []
    for item in choices:
        if not isinstance(item, dict):
            continue
        message = item.get("message") if isinstance(item.get("message"), dict) else {}
        text = coerce_text(message.get("content"))
        if text:
            return text
    me_anna = payload.get("me_anna") if isinstance(payload.get("me_anna"), dict) else {}
    return coerce_text(me_anna.get("content"))


def strip_code_fences(text: str) -> str:
    stripped = coerce_text(text)
    if not stripped.startswith("```"):
        return stripped
    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def extract_first_json_object_text(text: str) -> str:
    candidate = strip_code_fences(text)
    decoder = json.JSONDecoder()
    for index, char in enumerate(candidate):
        if char != "{":
            continue
        try:
            parsed, end = decoder.raw_decode(candidate[index:])
        except Exception:
            continue
        if isinstance(parsed, dict):
            return candidate[index : index + end]
    return ""


def validate_contract_payload(contract_payload: dict[str, Any], schema: dict[str, Any]) -> tuple[bool, str]:
    try:
        jsonschema.Draft202012Validator(schema).validate(contract_payload)
    except Exception as exc:
        return False, normalize_preview(str(exc), 320)
    return True, ""


def schema_payload_kind(schema: dict[str, Any]) -> str:
    payload = schema if isinstance(schema, dict) else {}
    title = coerce_text(payload.get("title")).lower()
    properties = payload.get("properties") if isinstance(payload.get("properties"), dict) else {}
    if "precontract" in title or ("observations" in properties and "bindings" in properties):
        return "precontract"
    return "contract"


def canonical_shape_guide_for_schema(schema: dict[str, Any]) -> str:
    return PRECONTRACT_SHAPE_GUIDE if schema_payload_kind(schema) == "precontract" else CANONICAL_SHAPE_GUIDE


def canonical_primary_domain(value: Any) -> str:
    raw = coerce_text(value).lower()
    if raw in {"self", "mission", "doctrine", "proposal", "runtime", "memory", "history", "relationship", "directive", "policy", "implementation_truth", "reciprocity", "mixed", "other"}:
        return raw
    if raw.startswith("self"):
        return "self"
    if raw.startswith("mission"):
        return "mission"
    if raw.startswith("doctrine"):
        return "doctrine"
    if raw.startswith("proposal"):
        return "proposal"
    if raw.startswith("runtime"):
        return "runtime"
    if raw.startswith("memory"):
        return "memory"
    if raw.startswith("history"):
        return "history"
    if raw.startswith("relationship"):
        return "relationship"
    if raw.startswith("directive"):
        return "directive"
    if raw.startswith("policy"):
        return "policy"
    if "implementation" in raw:
        return "implementation_truth"
    if "reciprocity" in raw:
        return "reciprocity"
    return raw or "other"


def canonical_semantic_family(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {
        "self_identity",
        "name_doctrine",
        "self_purpose",
        "self_runtime_introspection",
        "self_topology",
        "self_update_awareness",
        "memory_readback",
        "previous_answer_audit",
        "interpretive_completion",
        "creative_basis_explanation",
        "quote_proof_request",
        "same_self_followup",
        "proposal_continuation",
        "proposal_boundary_drilldown",
        "reply_choice_followup",
        "bound_term_drilldown",
        "operator_doctrine_write",
        "operator_directive_write",
        "runtime_policy_write",
        "memory_write",
        "history_recall",
        "historical_plus_current_split",
        "operator_relationship",
        "operator_reciprocity_resolution",
        "ambiguity_acknowledgement",
        "ordinary_execute",
    }
    if raw in allowed:
        return raw
    mapping = {
        "self_doctrine_identity": "operator_doctrine_write",
        "self_doctrine_update": "operator_doctrine_write",
        "doctrine_update": "operator_doctrine_write",
        "doctrine_write": "operator_doctrine_write",
        "directive_write": "operator_directive_write",
        "self_directive_write": "operator_directive_write",
        "policy_write": "runtime_policy_write",
        "runtime_policy_override": "runtime_policy_write",
        "memory_store": "memory_write",
        "self_name": "name_doctrine",
        "self_full_name": "name_doctrine",
        "self_doctrine_meaning": "name_doctrine",
        "repair_notice_explanation": "history_recall",
        "implementation_truth_accept": "ordinary_execute",
        "implementation_truth_acceptance": "ordinary_execute",
    }
    return mapping.get(raw, raw or "ordinary_execute")


def canonical_frame_origin(value: Any) -> str:
    raw = coerce_text(value).lower()
    if raw in {"none", "live_immediate", "quoted_embedded", "older_carry", "history_excerpt", "object_projection", "other"}:
        return raw
    mapping = {
        "controller_truth": "object_projection",
        "controller_runtime_state": "object_projection",
        "controller_state": "object_projection",
        "quoted": "quoted_embedded",
        "live": "live_immediate",
        "recent": "live_immediate",
    }
    return mapping.get(raw, "other" if raw else "none")


def canonical_frame_kind(value: Any) -> str:
    raw = coerce_text(value).lower()
    if raw in {"none", "assistant_answer_frame", "numbered_list", "bullet_list", "quoted_anchor", "proposal_list", "self_update_list", "runtime_topology_list", "history_excerpt", "other"}:
        return raw
    mapping = {
        "doctrine_surface": "other",
        "mission_surface": "other",
        "self_surface": "other",
        "proposal_surface": "proposal_list",
        "history_surface": "history_excerpt",
        "runtime_surface": "runtime_topology_list",
    }
    return mapping.get(raw, "other" if raw else "none")


def canonical_act_type(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {
        "ask",
        "followup",
        "clarify",
        "challenge",
        "compare",
        "drilldown",
        "write_doctrine",
        "write_directive",
        "write_runtime_policy",
        "write_memory",
        "accept_implementation_truth",
        "approve_proposal",
        "reject_proposal",
        "request_plan",
        "request_explanation",
    }
    if raw in allowed:
        return raw
    if raw.startswith("ask_"):
        return "ask"
    if "followup" in raw:
        return "followup"
    if "clarif" in raw:
        return "clarify"
    if "challeng" in raw:
        return "challenge"
    if "compare" in raw:
        return "compare"
    if "drill" in raw:
        return "drilldown"
    if "write_doctrine" in raw or ("write" in raw and "doctrine" in raw):
        return "write_doctrine"
    if "write_directive" in raw or ("write" in raw and "directive" in raw):
        return "write_directive"
    if "write_runtime_policy" in raw or ("write" in raw and "policy" in raw):
        return "write_runtime_policy"
    if "write_memory" in raw or ("write" in raw and "memory" in raw):
        return "write_memory"
    if "accept" in raw and "implementation" in raw:
        return "accept_implementation_truth"
    if "doctrine" in raw and "accept" in raw:
        return "write_doctrine"
    if "doctrine" in raw and "commit" in raw:
        return "write_doctrine"
    if "approve" in raw:
        return "approve_proposal"
    if "reject" in raw:
        return "reject_proposal"
    if "plan" in raw:
        return "request_plan"
    if "explanation" in raw or "grounded" in raw:
        return "request_explanation"
    return "ask"


def canonical_fallback_policy(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {
        "answer_from_controller_truth",
        "fail_closed_honestly",
        "clarify_then_retry",
        "consult_required_no_answer",
    }
    if raw in allowed:
        return raw
    if "controller" in raw or "current truth" in raw:
        return "answer_from_controller_truth"
    if "fail closed" in raw:
        return "fail_closed_honestly"
    if "clarify" in raw or "retry" in raw:
        return "clarify_then_retry"
    return "consult_required_no_answer"


def canonical_authority_class(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {"read_only", "bounded_write", "approval_gated_write", "proposal_only", "fail_closed"}
    if raw in allowed:
        return raw
    if "read" in raw or "explain" in raw:
        return "read_only"
    if "approval" in raw or "gated" in raw:
        return "approval_gated_write"
    if "proposal" in raw:
        return "proposal_only"
    if "fail" in raw and "closed" in raw:
        return "fail_closed"
    if "write" in raw:
        return "bounded_write"
    return "read_only"


def canonical_gate_state(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {"none", "not_required", "required_before_write", "required_before_action", "blocked"}
    if raw in allowed:
        return raw
    if "block" in raw:
        return "blocked"
    if "write" in raw:
        return "required_before_write"
    if "action" in raw or "approval" in raw:
        return "required_before_action"
    if "not" in raw or "none" in raw:
        return "not_required"
    return "none"


def canonical_write_class(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {"none", "doctrine", "directive", "runtime_policy", "memory", "proposal", "mixed"}
    if raw in allowed:
        return raw
    if "doctrine" in raw:
        return "doctrine"
    if "directive" in raw:
        return "directive"
    if "runtime" in raw or "policy" in raw:
        return "runtime_policy"
    if "memory" in raw:
        return "memory"
    if "proposal" in raw:
        return "proposal"
    return "none"


def canonical_mutation_surface(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {"none", "controller_state", "runtime_policy", "memory", "proposal", "mixed"}
    if raw in allowed:
        return raw
    if "controller" in raw:
        return "controller_state"
    if "runtime" in raw or "policy" in raw:
        return "runtime_policy"
    if "memory" in raw:
        return "memory"
    if "proposal" in raw:
        return "proposal"
    if "mixed" in raw:
        return "mixed"
    return "none"


def canonical_consequence_risk(value: Any) -> str:
    raw = coerce_text(value).lower()
    return raw if raw in {"low", "medium", "high"} else "low"


def canonical_drift_class(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {
        "generic_assistant_boilerplate",
        "generic_identity_fallback",
        "generic_planning_drift",
        "proposal_leak",
        "self_update_leak",
        "history_only_substitution",
        "provider_persona",
        "false_absence",
        "world_runtime_fallback",
        "cross_container_rebind",
        "fake_precision",
    }
    if raw in allowed:
        return raw
    mapping = {
        "generic_assistant_purpose": "generic_assistant_boilerplate",
        "generic_purpose_fallback": "generic_assistant_boilerplate",
        "identity_fallback": "generic_identity_fallback",
        "planning_drift": "generic_planning_drift",
        "history_substitution": "history_only_substitution",
    }
    return mapping.get(raw, "")


def canonical_runtime_surface_class(value: Any, semantic_family: Any) -> str:
    if isinstance(value, dict):
        value = (
            value.get("scopeClass")
            or value.get("scope_class")
            or value.get("surfaceClass")
            or value.get("surface_class")
            or value.get("scope")
            or value.get("surface")
        )
    raw = coerce_text(value).lower()
    family = coerce_text(semantic_family).lower()
    if raw in {"reply_followup", "recent_answer_frame", "answer_frame_item", "current_turn"}:
        return ""
    allowed = {
        "current_self_runtime",
        "current_self_topology",
        "current_self_identity",
        "current_mission_posture",
        "current_self_update",
        "current_proposal_object",
        "current_proposal_boundary",
        "current_doctrine_registry",
        "current_runtime_policy",
        "current_memory_write_request",
        "history_archive",
        "current_operator_relationship",
        "current_uncertainty_posture",
    }
    if raw in allowed:
        return raw
    if "current_turn" in raw or "whole_turn" in raw:
        if family == "self_purpose":
            return "current_mission_posture"
        if family in {"self_identity", "name_doctrine"}:
            return "current_self_identity"
        if family == "proposal_continuation":
            return "current_proposal_object"
        if family in {"history_recall", "quote_proof_request"}:
            return "history_archive"
        if family == "operator_doctrine_write":
            return "current_doctrine_registry"
        if family == "runtime_policy_write":
            return "current_runtime_policy"
        if family == "memory_write":
            return "current_memory_write_request"
        if family == "operator_relationship" or family == "operator_reciprocity_resolution":
            return "current_operator_relationship"
    if "mission" in raw or family == "self_purpose":
        return "current_mission_posture"
    if "identity" in raw or family in {"self_identity", "name_doctrine"}:
        return "current_self_identity"
    if "topology" in raw:
        return "current_self_topology"
    if "runtime" in raw:
        return "current_self_runtime"
    if "update" in raw:
        return "current_self_update"
    if "proposal" in raw:
        return "current_proposal_object"
    if "history" in raw:
        return "history_archive"
    if "relationship" in raw or "reciprocity" in raw:
        return "current_operator_relationship"
    if "doctrine" in raw:
        return "current_doctrine_registry"
    if "policy" in raw:
        return "current_runtime_policy"
    if "memory" in raw:
        return "current_memory_write_request"
    if "uncertainty" in raw:
        return "current_uncertainty_posture"
    return raw or "current_self_runtime"


def canonical_schema_surface_class(value: Any) -> str:
    raw = coerce_text(value).lower()
    mapping = {
        "current_mission_posture": "current_mission_purpose",
    }
    return mapping.get(raw, raw)


def canonical_frame_source(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {
        "raw_turn_only",
        "recent_answer_frame",
        "active_referent",
        "minimal_graph",
        "controller_doctrine",
        "controller_runtime_state",
        "history_archive",
        "mixed",
    }
    if raw in allowed:
        return raw
    if "doctrine" in raw or "mission" in raw:
        return "controller_doctrine"
    if "operator_prompt" in raw or "prompt" == raw:
        return "raw_turn_only"
    if "runtime" in raw or "current" in raw:
        return "controller_runtime_state"
    if "referent" in raw:
        return "active_referent"
    if "history" in raw:
        return "history_archive"
    if "frame" in raw or "answer" in raw:
        return "recent_answer_frame"
    if "graph" in raw:
        return "minimal_graph"
    return "raw_turn_only"


def canonical_time_frame(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {
        "current",
        "recent_context",
        "historical",
        "mixed_history_current",
        "future_policy",
        "timeless_doctrine",
    }
    if raw in allowed:
        return raw
    if "present" in raw or "current" in raw:
        return "current"
    if "recent" in raw:
        return "recent_context"
    if "histor" in raw:
        return "historical"
    if "future" in raw or "policy" in raw:
        return "future_policy"
    if "timeless" in raw or "doctrine" in raw:
        return "timeless_doctrine"
    if "mixed" in raw:
        return "mixed_history_current"
    return "current"


def canonical_ambiguity_class(value: Any) -> str:
    raw = coerce_text(value).lower()
    allowed = {"none", "low", "medium", "high", "irreducible"}
    if raw in allowed:
        return raw
    mapping = {
        "clear": "none",
        "unambiguous": "none",
        "ambiguous": "medium",
        "severe": "high",
    }
    return mapping.get(raw, "none")


def canonical_priority(value: Any, index: int) -> int:
    raw = coerce_text(value).lower()
    if raw:
        mapping = {"primary": 1, "secondary": 2, "tertiary": 3}
        if raw in mapping:
            return mapping[raw]
    return max(0, coerce_int(value, index + 1))


def canonicalize_model_contract_payload(contract_payload: dict[str, Any]) -> dict[str, Any]:
    payload = dict(contract_payload if isinstance(contract_payload, dict) else {})
    payload["primaryDomain"] = canonical_primary_domain(payload.get("primaryDomain"))
    payload["semanticFamily"] = canonical_semantic_family(payload.get("semanticFamily"))
    doctrine_binding = payload.get("doctrineBinding") if isinstance(payload.get("doctrineBinding"), dict) else {}
    writer_intents = payload.get("writerIntents") if isinstance(payload.get("writerIntents"), list) else []
    doctrine_write_requested = bool(doctrine_binding.get("doctrineWriteRequested")) or coerce_text(doctrine_binding.get("doctrineSurface")) == "self_doctrine_identity"
    doctrine_writer_intent = any(
        isinstance(item, dict) and coerce_text(item.get("writerKey")) == "self_doctrine_identity"
        for item in writer_intents
    )
    chosen_referent_text = coerce_text(payload.get("chosenReferent")).lower()
    summary_text = " ".join(
        [
            coerce_text(payload.get("summary")).lower(),
            coerce_text(payload.get("primaryDomain")).lower(),
            " ".join(coerce_text((item or {}).get("clauseText")).lower() for item in (payload.get("acts") or []) if isinstance(item, dict)),
            " ".join(coerce_text((item or {}).get("requestedOutcome")).lower() for item in (payload.get("acts") or []) if isinstance(item, dict)),
        ]
    )
    if payload["semanticFamily"] == "ordinary_execute":
        if summary_text.startswith("accept implementation truth") or summary_text.startswith("reject implementation truth"):
            payload["primaryDomain"] = "implementation_truth"
    if payload["semanticFamily"] == "ordinary_execute":
        if doctrine_write_requested or doctrine_writer_intent or "self_doctrine_identity" in chosen_referent_text or ("doctrine" in summary_text and "remember" in summary_text):
            payload["semanticFamily"] = "operator_doctrine_write"
            payload["primaryDomain"] = "doctrine"
    payload["ambiguityClass"] = canonical_ambiguity_class(payload.get("ambiguityClass"))
    payload["scopeFrame"] = canonical_runtime_surface_class(payload.get("scopeFrame"), payload.get("semanticFamily"))
    payload["frameSource"] = canonical_frame_source(payload.get("frameSource"))
    payload["timeFrame"] = canonical_time_frame(payload.get("timeFrame"))
    payload["chosenFrameOriginScope"] = canonical_frame_origin(payload.get("chosenFrameOriginScope"))
    payload["chosenFrameKind"] = canonical_frame_kind(payload.get("chosenFrameKind"))
    acts = payload.get("acts") if isinstance(payload.get("acts"), list) else []
    normalized_acts: list[dict[str, Any]] = []
    for index, item in enumerate(acts):
        if isinstance(item, str):
            normalized_acts.append(
                {
                    "actType": canonical_act_type(item),
                    "priority": canonical_priority("", index),
                    "clauseText": item,
                    "requestedOutcome": item,
                }
            )
            continue
        if not isinstance(item, dict):
            continue
        normalized_acts.append(
            {
                **item,
                "actType": canonical_act_type(item.get("actType")),
                "priority": canonical_priority(item.get("priority"), index),
            }
        )
    payload["acts"] = normalized_acts
    answer_seed = payload.get("answerSeed") if isinstance(payload.get("answerSeed"), dict) else {}
    if answer_seed:
        payload["answerSeed"] = {
            **answer_seed,
            "requiredSurfaceClass": canonical_runtime_surface_class(answer_seed.get("requiredSurfaceClass"), payload.get("semanticFamily")),
            "requiredFrameOriginScope": canonical_frame_origin(answer_seed.get("requiredFrameOriginScope")),
            "requiredFrameKind": canonical_frame_kind(answer_seed.get("requiredFrameKind")),
        }
    import me_anna_ctl_core as ctl  # local import to avoid eager controller load on module import

    normalized = ctl.normalize_turn_understanding_contract(payload)
    if isinstance(normalized.get("acts"), list):
        for item in normalized.get("acts"):
            if not isinstance(item, dict):
                continue
            if not isinstance(item.get("clauseSpan"), list) or len(item.get("clauseSpan") or []) != 2:
                item.pop("clauseSpan", None)
    consult_plan = normalized.get("consultPlan") if isinstance(normalized.get("consultPlan"), dict) else {}
    if consult_plan:
        consult_plan["fallbackPolicy"] = canonical_fallback_policy(consult_plan.get("fallbackPolicy"))
    authority_boundary = normalized.get("authorityBoundary") if isinstance(normalized.get("authorityBoundary"), dict) else {}
    if authority_boundary:
        authority_boundary["authorityClass"] = canonical_authority_class(authority_boundary.get("authorityClass"))
        authority_boundary["approvalGateState"] = canonical_gate_state(authority_boundary.get("approvalGateState"))
        authority_boundary["writeClass"] = canonical_write_class(authority_boundary.get("writeClass"))
        authority_boundary["mutationSurface"] = canonical_mutation_surface(authority_boundary.get("mutationSurface"))
        authority_boundary["consequenceRisk"] = canonical_consequence_risk(authority_boundary.get("consequenceRisk"))
    if coerce_int(normalized.get("chosenItemOrdinal"), 0) <= 0:
        normalized["chosenItemOrdinal"] = None
    answer_seed = normalized.get("answerSeed") if isinstance(normalized.get("answerSeed"), dict) else {}
    if answer_seed and coerce_int(answer_seed.get("requiredItemOrdinal"), 0) <= 0:
        answer_seed["requiredItemOrdinal"] = None
    if answer_seed:
        answer_seed["forbiddenDriftClasses"] = [item for item in (canonical_drift_class(value) for value in (answer_seed.get("forbiddenDriftClasses") or [])) if item]
        if canonical_frame_kind(answer_seed.get("requiredFrameKind")) == "other" and coerce_int(answer_seed.get("requiredItemOrdinal"), 0) <= 0:
            answer_seed["requiredFrameId"] = ""
            answer_seed["mustPreserveFrameBinding"] = False
            answer_seed["requiredFrameOriginScope"] = "none"
            answer_seed["requiredFrameKind"] = "none"
    if canonical_frame_kind(normalized.get("chosenFrameKind")) == "other" and coerce_int(normalized.get("chosenItemOrdinal"), 0) <= 0:
        normalized["chosenFrameId"] = ""
        normalized["chosenFrameOriginScope"] = "none"
        normalized["chosenFrameKind"] = "none"
    return normalized


def canonicalize_model_precontract_payload(precontract_payload: dict[str, Any]) -> dict[str, Any]:
    payload = dict(precontract_payload if isinstance(precontract_payload, dict) else {})
    import me_anna_ctl_core as ctl  # local import to avoid eager controller load on module import

    normalized = ctl.normalize_turn_understanding_precontract(payload)
    return normalized


def resolve_local_schema_ref(root_schema: dict[str, Any], ref: Any) -> dict[str, Any]:
    ref_text = coerce_text(ref)
    if not ref_text.startswith("#/"):
        return {}
    current: Any = root_schema if isinstance(root_schema, dict) else {}
    for raw_part in ref_text[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if not isinstance(current, dict) or part not in current:
            return {}
        current = current.get(part)
    return current if isinstance(current, dict) else {}


def prune_to_schema(value: Any, schema: dict[str, Any], root_schema: dict[str, Any] | None = None) -> Any:
    payload = schema if isinstance(schema, dict) else {}
    root = root_schema if isinstance(root_schema, dict) else payload
    if "$ref" in payload:
        resolved = resolve_local_schema_ref(root, payload.get("$ref"))
        return prune_to_schema(value, resolved, root) if resolved else value
    schema_type = payload.get("type")
    if schema_type == "object" and isinstance(value, dict):
        properties = payload.get("properties") if isinstance(payload.get("properties"), dict) else {}
        additional_properties = payload.get("additionalProperties", True)
        pruned: dict[str, Any] = {}
        for key, raw_value in value.items():
            prop_schema = properties.get(key)
            if isinstance(prop_schema, dict):
                pruned[key] = prune_to_schema(raw_value, prop_schema, root)
                continue
            if additional_properties is True:
                pruned[key] = raw_value
                continue
            if isinstance(additional_properties, dict):
                pruned[key] = prune_to_schema(raw_value, additional_properties, root)
        return pruned
    if schema_type == "array" and isinstance(value, list):
        item_schema = payload.get("items") if isinstance(payload.get("items"), dict) else {}
        return [prune_to_schema(item, item_schema, root) for item in value]
    return value


def tool_use_from_message_record(record: dict[str, Any]) -> tuple[bool, list[str]]:
    names: list[str] = []
    seen: set[str] = set()
    outer = record if isinstance(record, dict) else {}
    message = outer.get("message") if isinstance(outer.get("message"), dict) else outer
    role = coerce_text(message.get("role")).lower()
    stop_reason = coerce_text(outer.get("stopReason")).lower()
    if role in {"toolresult", "tool"} or stop_reason == "tooluse":
        return True, names
    content = message.get("content") if isinstance(message.get("content"), list) else []
    for block in content:
        if not isinstance(block, dict):
            continue
        if coerce_text(block.get("type")).lower() != "toolcall":
            continue
        observed = headvoice_direct_router.normalize_tool_name(block.get("name"))
        if observed and observed not in seen:
            seen.add(observed)
            names.append(observed)
    return bool(names), names


def tool_use_from_snapshot(snapshot: dict[str, Any]) -> tuple[bool, list[str]]:
    messages = snapshot.get("messages") if isinstance(snapshot.get("messages"), list) else []
    tool_names: list[str] = []
    seen: set[str] = set()
    observed = False
    for item in messages:
        has_tool_use, names = tool_use_from_message_record(item if isinstance(item, dict) else {})
        observed = observed or has_tool_use
        for name in names:
            if name not in seen:
                seen.add(name)
                tool_names.append(name)
    return observed, tool_names


def tool_use_from_transcript(path: pathlib.Path) -> tuple[bool, list[str]]:
    if not path.exists():
        return False, []
    tool_names: list[str] = []
    seen: set[str] = set()
    observed = False
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        text = raw_line.strip()
        if not text.startswith("{"):
            continue
        try:
            parsed = json.loads(text)
        except Exception:
            continue
        has_tool_use, names = tool_use_from_message_record(parsed if isinstance(parsed, dict) else {})
        observed = observed or has_tool_use
        for name in names:
            if name not in seen:
                seen.add(name)
                tool_names.append(name)
    return observed, tool_names


def sdk_gateway_health(config: dict[str, Any], *, timeout_seconds: int) -> tuple[bool, dict[str, Any], str]:
    request = urllib.request.Request(coerce_text(config.get("sdkHealthUrl")) or DEFAULT_SDK_HEALTH_URL, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=max(5, timeout_seconds)) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
    except Exception as exc:
        return False, {}, normalize_preview(str(exc), 320)
    if not isinstance(payload, dict):
        return False, {}, "sdk health endpoint did not return a JSON object"
    status = coerce_text(payload.get("status")).upper()
    return status == "PASS", payload, "" if status == "PASS" else normalize_preview(json.dumps(payload, ensure_ascii=True), 320)


def sdk_failure_result(
    *,
    config: dict[str, Any],
    metadata: dict[str, Any],
    request_body: dict[str, Any],
    failure_class: str,
    reason: str,
    latency_ms: int,
    sdk_healthy: bool,
    response_payload: dict[str, Any] | None = None,
    output_text: str = "",
    tool_use_observed: bool = False,
    tool_names: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "ok": False,
        "failureClass": failure_class,
        "reason": normalize_preview(reason, 320),
        "latencyMs": max(0, latency_ms),
        "transport": {
            **metadata,
            "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
            "pathUsed": "sdk_http",
            "sdkHealthy": bool(sdk_healthy),
            "sdkBaseUrl": coerce_text(config.get("sdkBaseUrl")),
            "sdkHealthUrl": coerce_text(config.get("sdkHealthUrl")),
            "sdkModelAlias": coerce_text(config.get("sdkModelAlias")),
            "toolUseObserved": bool(tool_use_observed),
            "toolNames": list(tool_names or []),
        },
        "requestBody": request_body,
        "responsePayload": response_payload or {},
        "outputText": normalize_preview(output_text, 1200),
    }


def success_result(
    *,
    config: dict[str, Any],
    metadata: dict[str, Any],
    request_body: dict[str, Any],
    response_payload: dict[str, Any],
    contract_payload: dict[str, Any],
    latency_ms: int,
    path_used: str,
    sdk_healthy: bool,
    tool_use_observed: bool = False,
    tool_names: list[str] | None = None,
    cleanup_observed: bool | None = None,
    session_residue_observed: bool | None = None,
    repair_strategy: str = "",
) -> dict[str, Any]:
    transport_payload = {
        **metadata,
        "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
        "pathUsed": path_used,
        "sdkHealthy": bool(sdk_healthy),
        "sdkBaseUrl": coerce_text(config.get("sdkBaseUrl")),
        "sdkHealthUrl": coerce_text(config.get("sdkHealthUrl")),
        "sdkModelAlias": coerce_text(config.get("sdkModelAlias")),
        "toolUseObserved": bool(tool_use_observed),
        "toolNames": list(tool_names or []),
    }
    if cleanup_observed is not None:
        transport_payload["cleanupObserved"] = bool(cleanup_observed)
    if session_residue_observed is not None:
        transport_payload["sessionResidueObserved"] = bool(session_residue_observed)
    if repair_strategy:
        transport_payload["repairStrategy"] = repair_strategy
    return {
        "ok": True,
        "reason": "structured_turn_understanding_payload",
        "latencyMs": max(0, latency_ms),
        "transport": transport_payload,
        "requestBody": request_body,
        "responsePayload": response_payload,
        "contractPayload": contract_payload,
        "structuredPayload": contract_payload,
    }


def parse_contract_text(
    *,
    config: dict[str, Any],
    metadata: dict[str, Any],
    schema: dict[str, Any],
    request_body: dict[str, Any],
    response_payload: dict[str, Any],
    raw_text: str,
    latency_ms: int,
    path_used: str,
    sdk_healthy: bool,
    tool_use_observed: bool = False,
    tool_names: list[str] | None = None,
    cleanup_observed: bool | None = None,
    session_residue_observed: bool | None = None,
    context_pack: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload_kind = schema_payload_kind(schema)
    output_text = extract_first_json_object_text(raw_text)
    if not output_text:
        return {
            "ok": False,
            "failureClass": "empty_output" if not coerce_text(raw_text) else "invalid_json",
            "reason": "assistant reply did not contain a raw JSON object",
            "latencyMs": max(0, latency_ms),
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": path_used,
                "sdkHealthy": bool(sdk_healthy),
                "toolUseObserved": bool(tool_use_observed),
                "toolNames": list(tool_names or []),
                "cleanupObserved": cleanup_observed,
                "sessionResidueObserved": session_residue_observed,
            },
            "requestBody": request_body,
            "responsePayload": response_payload,
            "outputText": normalize_preview(raw_text, 1200),
        }
    try:
        contract_payload = json.loads(output_text)
    except Exception as exc:
        return {
            "ok": False,
            "failureClass": "invalid_json",
            "reason": f"structured payload json parse failed: {exc}",
            "latencyMs": max(0, latency_ms),
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": path_used,
                "sdkHealthy": bool(sdk_healthy),
                "toolUseObserved": bool(tool_use_observed),
                "toolNames": list(tool_names or []),
                "cleanupObserved": cleanup_observed,
                "sessionResidueObserved": session_residue_observed,
            },
            "requestBody": request_body,
            "responsePayload": response_payload,
            "outputText": normalize_preview(output_text, 1200),
        }
    if not isinstance(contract_payload, dict):
        return {
            "ok": False,
            "failureClass": "invalid_json",
            "reason": "structured payload output was not an object",
            "latencyMs": max(0, latency_ms),
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": path_used,
                "sdkHealthy": bool(sdk_healthy),
                "toolUseObserved": bool(tool_use_observed),
                "toolNames": list(tool_names or []),
                "cleanupObserved": cleanup_observed,
                "sessionResidueObserved": session_residue_observed,
            },
            "requestBody": request_body,
            "responsePayload": response_payload,
            "outputText": normalize_preview(output_text, 1200),
        }
    if payload_kind == "precontract":
        canonical_payload = canonicalize_model_precontract_payload(contract_payload)
    else:
        canonical_payload = canonicalize_model_contract_payload(contract_payload)
    schema_payload = prune_to_schema(canonical_payload, schema)
    if payload_kind == "contract":
        if "scopeFrame" in schema_payload:
            schema_payload["scopeFrame"] = canonical_schema_surface_class(schema_payload.get("scopeFrame"))
        schema_answer_seed = schema_payload.get("answerSeed") if isinstance(schema_payload.get("answerSeed"), dict) else {}
        if schema_answer_seed:
            schema_answer_seed["requiredSurfaceClass"] = canonical_schema_surface_class(schema_answer_seed.get("requiredSurfaceClass"))
    valid, validation_reason = validate_contract_payload(schema_payload, schema)
    if not valid:
        repaired_payload = {}
        if payload_kind == "contract" and isinstance(context_pack, dict):
            repaired_payload = repair_with_family_template(
                context_pack=context_pack,
                schema=schema,
                canonical_payload=canonical_payload,
            )
        if repaired_payload:
            return success_result(
                config=config,
                metadata=metadata,
                request_body=request_body,
                response_payload=response_payload,
                contract_payload=repaired_payload,
                latency_ms=latency_ms,
                path_used=path_used,
                sdk_healthy=sdk_healthy,
                tool_use_observed=tool_use_observed,
                tool_names=tool_names,
                cleanup_observed=cleanup_observed,
                session_residue_observed=session_residue_observed,
                repair_strategy="deterministic_family_template",
            )
        return {
            "ok": False,
            "failureClass": "schema_mismatch",
            "reason": validation_reason or "structured output did not match schema",
            "latencyMs": max(0, latency_ms),
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": path_used,
                "sdkHealthy": bool(sdk_healthy),
                "toolUseObserved": bool(tool_use_observed),
                "toolNames": list(tool_names or []),
                "cleanupObserved": cleanup_observed,
                "sessionResidueObserved": session_residue_observed,
            },
            "requestBody": request_body,
            "responsePayload": response_payload,
            "outputText": normalize_preview(output_text, 1200),
        }
    return success_result(
        config=config,
        metadata=metadata,
        request_body=request_body,
        response_payload=response_payload,
        contract_payload=schema_payload,
        latency_ms=latency_ms,
        path_used=path_used,
        sdk_healthy=sdk_healthy,
        tool_use_observed=tool_use_observed,
        tool_names=tool_names,
        cleanup_observed=cleanup_observed,
        session_residue_observed=session_residue_observed,
    )


def repair_with_family_template(
    *,
    context_pack: dict[str, Any],
    schema: dict[str, Any],
    canonical_payload: dict[str, Any],
) -> dict[str, Any]:
    semantic_family = canonical_semantic_family(canonical_payload.get("semanticFamily"))
    primary_domain = canonical_primary_domain(canonical_payload.get("primaryDomain"))
    write_like_prompt = "remember this" in coerce_text(context_pack.get("normalizedPrompt")).lower() or bool(((context_pack.get("preSignals") or {}) if isinstance(context_pack.get("preSignals"), dict) else {}).get("writeLikePhrasePresent"))
    writerish = semantic_family in {"operator_doctrine_write", "operator_directive_write", "runtime_policy_write", "memory_write"} or primary_domain in {"doctrine", "directive", "policy", "runtime", "memory"}
    if not writerish and not write_like_prompt:
        return {}
    try:
        import codex_turn_understanding_contract_judge as contract_judge  # type: ignore
    except Exception:
        return {}
    template = contract_judge.derive_contract(context_pack)
    template_payload = prune_to_schema(canonicalize_model_contract_payload(template), schema)
    if "scopeFrame" in template_payload:
        template_payload["scopeFrame"] = canonical_schema_surface_class(template_payload.get("scopeFrame"))
    answer_seed = template_payload.get("answerSeed") if isinstance(template_payload.get("answerSeed"), dict) else {}
    if answer_seed:
        answer_seed["requiredSurfaceClass"] = canonical_schema_surface_class(answer_seed.get("requiredSurfaceClass"))
    valid, _ = validate_contract_payload(template_payload, schema)
    return template_payload if valid else {}


def request_via_sdk_chat(
    *,
    instructions: str,
    context_pack: dict[str, Any],
    schema: dict[str, Any],
    transport_config: dict[str, Any],
) -> dict[str, Any]:
    config = normalize_transport_config(transport_config)
    metadata = resolve_auth_profile_metadata(config)
    request_body = build_request_body(
        instructions=instructions,
        context_pack=context_pack,
        schema=schema,
        transport_config=config,
    )
    healthy, health_payload, health_reason = sdk_gateway_health(
        config,
        timeout_seconds=max(5, min(15, coerce_int(config.get("timeoutSeconds"), DEFAULT_TIMEOUT_SECONDS))),
    )
    if not healthy:
        return sdk_failure_result(
            config=config,
            metadata=metadata,
            request_body=request_body,
            failure_class="sdk_unavailable",
            reason=health_reason or "sdk gateway is not healthy",
            latency_ms=0,
            sdk_healthy=False,
            response_payload=health_payload,
        )
    started = time.perf_counter()
    raw_text = ""
    try:
        request = urllib.request.Request(
            f"{coerce_text(config.get('sdkBaseUrl')) or DEFAULT_SDK_BASE_URL}/chat/completions",
            data=json.dumps(request_body, ensure_ascii=True).encode("utf-8"),
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(request, timeout=max(5, coerce_int(config.get("timeoutSeconds"), DEFAULT_TIMEOUT_SECONDS))) as response:
            raw_text = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        raw_text = exc.read().decode("utf-8", errors="replace")
        return sdk_failure_result(
            config=config,
            metadata=metadata,
            request_body=request_body,
            failure_class="sdk_http_error",
            reason=raw_text or f"sdk gateway returned http {int(getattr(exc, 'code', 0) or 0)}",
            latency_ms=latency_ms,
            sdk_healthy=True,
        )
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return sdk_failure_result(
            config=config,
            metadata=metadata,
            request_body=request_body,
            failure_class="sdk_transport_exception",
            reason=str(exc),
            latency_ms=latency_ms,
            sdk_healthy=True,
        )
    latency_ms = int((time.perf_counter() - started) * 1000)
    try:
        payload = json.loads(raw_text)
    except Exception as exc:
        return sdk_failure_result(
            config=config,
            metadata=metadata,
            request_body=request_body,
            failure_class="invalid_json",
            reason=f"sdk gateway output parse failed: {exc}",
            latency_ms=latency_ms,
            sdk_healthy=True,
            output_text=raw_text,
        )
    if not isinstance(payload, dict):
        return sdk_failure_result(
            config=config,
            metadata=metadata,
            request_body=request_body,
            failure_class="invalid_json",
            reason="sdk gateway did not return a JSON object",
            latency_ms=latency_ms,
            sdk_healthy=True,
            output_text=raw_text,
        )
    if isinstance(payload.get("error"), dict):
        return sdk_failure_result(
            config=config,
            metadata=metadata,
            request_body=request_body,
            failure_class="sdk_http_error",
            reason=coerce_text(((payload.get("error") or {}) if isinstance(payload.get("error"), dict) else {}).get("message")) or "sdk gateway returned an error payload",
            latency_ms=latency_ms,
            sdk_healthy=True,
            response_payload=payload,
        )
    me_anna = payload.get("me_anna") if isinstance(payload.get("me_anna"), dict) else {}
    snapshot = me_anna.get("headvoiceLatest") if isinstance(me_anna.get("headvoiceLatest"), dict) else {}
    tool_use_observed, tool_names = tool_use_from_snapshot(snapshot)
    if tool_use_observed:
        return sdk_failure_result(
            config=config,
            metadata=metadata,
            request_body=request_body,
            failure_class="unexpected_tool_use",
            reason=f"hidden judge triggered tool use: {', '.join(tool_names) or 'unknown tool'}",
            latency_ms=latency_ms,
            sdk_healthy=True,
            response_payload=payload,
            tool_use_observed=True,
            tool_names=tool_names,
        )
    return parse_contract_text(
        config=config,
        metadata=metadata,
        schema=schema,
        request_body=request_body,
        response_payload=payload,
        raw_text=extract_chat_completion_text(payload),
        latency_ms=latency_ms,
        path_used="sdk_http",
        sdk_healthy=True,
        tool_use_observed=False,
        tool_names=[],
        cleanup_observed=bool(me_anna.get("cleanupObserved")) if "cleanupObserved" in me_anna else None,
        session_residue_observed=bool(me_anna.get("sessionResidueObserved")) if "sessionResidueObserved" in me_anna else None,
        context_pack=context_pack,
    )


def parse_json_output(raw: str) -> dict[str, Any] | None:
    return backvoice_gateway.parse_json_output(raw)


def extract_openresponses_text(payload: dict[str, Any]) -> str:
    direct = coerce_text(payload.get("output_text"))
    if direct:
        return direct
    parts: list[str] = []
    output_items = payload.get("output") if isinstance(payload.get("output"), list) else []
    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_text = coerce_text(item.get("text"))
        if item_text:
            parts.append(item_text)
        content = item.get("content") if isinstance(item.get("content"), list) else []
        for part in content:
            if not isinstance(part, dict):
                continue
            part_type = coerce_text(part.get("type")).lower()
            text = coerce_text(part.get("text")) or coerce_text(part.get("content")) or coerce_text(part.get("value"))
            if part_type in {"output_text", "text"} and text:
                parts.append(text)
    return "\n".join(part for part in parts if part).strip()


def tool_use_from_openresponses_payload(payload: dict[str, Any]) -> tuple[bool, list[str]]:
    output_items = payload.get("output") if isinstance(payload.get("output"), list) else []
    tool_names: list[str] = []
    seen: set[str] = set()
    observed = False
    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_type = coerce_text(item.get("type")).lower()
        if item_type in {"function_call", "tool_call"}:
            observed = True
            name = coerce_text(item.get("name")) or coerce_text(item.get("call_id")) or item_type
            if name and name not in seen:
                seen.add(name)
                tool_names.append(name)
        content = item.get("content") if isinstance(item.get("content"), list) else []
        for part in content:
            if not isinstance(part, dict):
                continue
            part_type = coerce_text(part.get("type")).lower()
            if part_type in {"function_call", "tool_call"}:
                observed = True
                name = coerce_text(part.get("name")) or coerce_text(part.get("call_id")) or part_type
                if name and name not in seen:
                    seen.add(name)
                    tool_names.append(name)
    return observed, tool_names


def attach_primary_failure(result: dict[str, Any], primary: dict[str, Any]) -> dict[str, Any]:
    payload = dict(result) if isinstance(result, dict) else {}
    transport = payload.get("transport") if isinstance(payload.get("transport"), dict) else {}
    transport["primaryFailureClass"] = coerce_text(primary.get("failureClass"))
    transport["primaryFailureReason"] = coerce_text(primary.get("reason"))
    payload["transport"] = transport
    return payload


def hidden_judge_prompt_text(request_body: dict[str, Any]) -> str:
    messages = request_body.get("messages") if isinstance(request_body.get("messages"), list) else []
    first = messages[0] if messages and isinstance(messages[0], dict) else {}
    return coerce_text(first.get("content"))


def legacy_cli_safe_for_prompt(request_body: dict[str, Any]) -> bool:
    return len(hidden_judge_prompt_text(request_body)) <= LEGACY_CLI_SAFE_PROMPT_CHARS


def resolve_cli_session_key(
    *,
    before_index: dict[str, Any],
    after_index: dict[str, Any],
    requested_session_id: str,
) -> str:
    for key, item in after_index.items():
        entry = item if isinstance(item, dict) else {}
        if coerce_text(entry.get("sessionId")) == requested_session_id:
            return coerce_text(key)
    changed_keys: list[str] = []
    for key, item in after_index.items():
        entry = item if isinstance(item, dict) else {}
        before_entry = before_index.get(key) if isinstance(before_index.get(key), dict) else {}
        if not before_entry or coerce_text(before_entry.get("updatedAt")) != coerce_text(entry.get("updatedAt")):
            changed_keys.append(coerce_text(key))
    return changed_keys[0] if changed_keys else ""


def transcript_path_for_session(
    *,
    state_root: pathlib.Path,
    agent_id: str,
    session_key: str,
    session_id: str,
    after_index: dict[str, Any],
) -> pathlib.Path | None:
    entry = after_index.get(session_key) if isinstance(after_index.get(session_key), dict) else {}
    session_file = pathlib.Path(coerce_text(entry.get("sessionFile"))) if coerce_text(entry.get("sessionFile")) else None
    if session_file is not None and session_file.exists():
        return session_file
    fallback = state_root / "agents" / agent_id / "sessions" / f"{session_id}.jsonl"
    return fallback if fallback.exists() else None


def request_via_backvoice_gateway_rpc(
    *,
    instructions: str,
    context_pack: dict[str, Any],
    schema: dict[str, Any],
    transport_config: dict[str, Any],
    sdk_failure: dict[str, Any] | None = None,
) -> dict[str, Any]:
    config = normalize_transport_config(transport_config)
    metadata = resolve_auth_profile_metadata(config)
    request_body = build_request_body(
        instructions=instructions,
        context_pack=context_pack,
        schema=schema,
        transport_config=config,
    )
    runtime_root = runtime_root_for_transport(config)
    workspace = workspace_root_for_transport(config)
    if runtime_root is None:
        return {
            "ok": False,
            "failureClass": "backvoice_gateway_runtime_unresolved",
            "reason": "backvoice gateway fallback runtime root could not be resolved",
            "latencyMs": 0,
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": "backvoice_gateway_rpc",
                "sdkHealthy": False,
                "toolUseObserved": False,
            },
            "requestBody": request_body,
        }
    request_id = coerce_text(request_body.get("request_id")) or uuid.uuid4().hex
    agent_id = coerce_text(config.get("agentId")) or DEFAULT_AGENT_ID
    shell = sdk_session_shell.build_lane_session_shell(config, lane="backvoice", request_id=request_id)
    session_key = coerce_text(shell.get("sessionKey"))
    payload = {
        "requestId": request_id,
        "requestKind": DEFAULT_REQUEST_KIND,
        "clientProfile": coerce_text(config.get("clientProfile")) or DEFAULT_CLIENT_PROFILE,
        "gatewaySessionKey": session_key,
        "prompt": hidden_judge_prompt_text(request_body),
        "advisoryPrompt": hidden_judge_prompt_text(request_body),
        "thinkingLevel": coerce_text(config.get("reasoningEffort")) or DEFAULT_REASONING_EFFORT,
        "timeoutSeconds": max(20, coerce_int(config.get("timeoutSeconds"), DEFAULT_TIMEOUT_SECONDS)),
        "source": "turn_understanding_openai_transport",
        "structuredPayload": {"syntheticHidden": True, "providerEnvelopeVersion": "sdk_openai_compat_v2"},
        "traceContext": {"traceId": uuid.uuid4().hex},
    }
    reply, gateway_error, latency_ms = backvoice_gateway.call_gateway(
        workspace,
        payload,
        timeout_seconds=max(20, coerce_int(config.get("timeoutSeconds"), DEFAULT_TIMEOUT_SECONDS)),
    )
    cleanup = sdk_session_shell.cleanup_session(
        sdk_session_shell.build_cleanup_plan(
            config,
            lane="backvoice",
            session_key=session_key,
        )
    )
    if not isinstance(reply, dict):
        return {
            "ok": False,
            "failureClass": "backvoice_gateway_failed",
            "reason": normalize_preview(gateway_error or "backvoice gateway fallback failed", 320),
            "latencyMs": max(0, latency_ms),
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": "backvoice_gateway_rpc",
                "sdkHealthy": bool(((sdk_failure or {}).get("transport") or {}).get("sdkHealthy")) if isinstance((sdk_failure or {}).get("transport"), dict) else False,
                "toolUseObserved": False,
                "cleanupObserved": bool(cleanup.get("cleanupObserved")),
                "sessionResidueObserved": bool(cleanup.get("sessionResidueObserved")),
            },
            "requestBody": request_body,
        }
    tool_names = [coerce_text(value) for value in (reply.get("visibleTools") if isinstance(reply.get("visibleTools"), list) else []) if coerce_text(value)]
    tool_use_observed = bool(tool_names)
    if tool_use_observed:
        return {
            "ok": False,
            "failureClass": "unexpected_tool_use",
            "reason": f"hidden judge triggered tool use: {', '.join(tool_names) or 'unknown tool'}",
            "latencyMs": latency_ms,
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": "backvoice_gateway_rpc",
                "sdkHealthy": bool(((sdk_failure or {}).get("transport") or {}).get("sdkHealthy")) if isinstance((sdk_failure or {}).get("transport"), dict) else False,
                "toolUseObserved": True,
                "toolNames": tool_names,
                "cleanupObserved": bool(cleanup.get("cleanupObserved")),
                "sessionResidueObserved": bool(cleanup.get("sessionResidueObserved")),
            },
            "requestBody": request_body,
            "responsePayload": reply,
        }
    assistant_text = coerce_text(reply.get("advisoryText"))
    return parse_contract_text(
        config=config,
        metadata=metadata,
        schema=schema,
        request_body=request_body,
        response_payload=reply,
        raw_text=assistant_text,
        latency_ms=latency_ms,
        path_used="backvoice_gateway_rpc",
        sdk_healthy=bool(((sdk_failure or {}).get("transport") or {}).get("sdkHealthy")) if isinstance((sdk_failure or {}).get("transport"), dict) else False,
        tool_use_observed=False,
        tool_names=[],
        cleanup_observed=bool(cleanup.get("cleanupObserved")),
        session_residue_observed=bool(cleanup.get("sessionResidueObserved")),
        context_pack=context_pack,
    )


def request_via_backvoice_cli(
    *,
    instructions: str,
    context_pack: dict[str, Any],
    schema: dict[str, Any],
    transport_config: dict[str, Any],
    sdk_failure: dict[str, Any] | None = None,
) -> dict[str, Any]:
    config = normalize_transport_config(transport_config)
    metadata = resolve_auth_profile_metadata(config)
    request_body = build_request_body(
        instructions=instructions,
        context_pack=context_pack,
        schema=schema,
        transport_config=config,
    )
    runtime_root = runtime_root_for_transport(config)
    if runtime_root is None:
        return {
            "ok": False,
            "failureClass": "cli_runtime_unresolved",
            "reason": "cli fallback runtime root could not be resolved",
            "latencyMs": 0,
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": "backvoice_cli",
                "sdkHealthy": False,
                "toolUseObserved": False,
            },
            "requestBody": request_body,
        }
    invocation = backvoice_gateway.resolve_openclaw_invocation()
    env = backvoice_gateway.build_client_env(coerce_text(config.get("clientProfile")) or DEFAULT_CLIENT_PROFILE)
    request_id = coerce_text(request_body.get("request_id")) or uuid.uuid4().hex
    requested_session_id = f"turn-understanding-{request_id[-24:]}"
    state_root = runtime_root
    agent_id = coerce_text(config.get("agentId")) or DEFAULT_AGENT_ID
    before_index = sdk_session_shell.load_session_index(state_root, agent_id)
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            [
                *invocation,
                "--profile",
                coerce_text(config.get("clientProfile")) or DEFAULT_CLIENT_PROFILE,
                "agent",
                "--agent",
                agent_id,
                "--json",
                "--session-id",
                requested_session_id,
                "--message",
                hidden_judge_prompt_text(request_body),
                "--thinking",
                coerce_text(config.get("reasoningEffort")) or DEFAULT_REASONING_EFFORT,
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(20, coerce_int(config.get("timeoutSeconds"), DEFAULT_TIMEOUT_SECONDS) + 30),
            check=False,
            env=env,
            **backvoice_gateway.windows_no_window_kwargs(),
        )
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        cleanup = sdk_session_shell.cleanup_session(
            {
                "stateRoot": str(state_root),
                "agentId": agent_id,
                "sessionKey": "",
                "sessionId": requested_session_id,
            }
        )
        return {
            "ok": False,
            "failureClass": "cli_failed",
            "reason": normalize_preview(str(exc), 320),
            "latencyMs": latency_ms,
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": "backvoice_cli",
                "sdkHealthy": bool(((sdk_failure or {}).get("transport") or {}).get("sdkHealthy")) if isinstance((sdk_failure or {}).get("transport"), dict) else False,
                "toolUseObserved": False,
                "cleanupObserved": bool(cleanup.get("cleanupObserved")),
                "sessionResidueObserved": bool(cleanup.get("sessionResidueObserved")),
            },
            "requestBody": request_body,
        }
    latency_ms = int((time.perf_counter() - started) * 1000)
    raw_output = coerce_text(proc.stdout or proc.stderr)
    parsed = parse_json_output(raw_output)
    after_index = sdk_session_shell.load_session_index(state_root, agent_id)
    actual_session_key = resolve_cli_session_key(
        before_index=before_index,
        after_index=after_index,
        requested_session_id=requested_session_id,
    )
    transcript_path = transcript_path_for_session(
        state_root=state_root,
        agent_id=agent_id,
        session_key=actual_session_key,
        session_id=requested_session_id,
        after_index=after_index,
    )
    tool_use_observed, tool_names = tool_use_from_transcript(transcript_path) if transcript_path is not None else (False, [])
    cleanup = sdk_session_shell.cleanup_session(
        {
            "stateRoot": str(state_root),
            "agentId": agent_id,
            "sessionKey": actual_session_key,
            "sessionId": requested_session_id,
        }
    )
    if proc.returncode != 0 or not isinstance(parsed, dict):
        return {
            "ok": False,
            "failureClass": "cli_failed",
            "reason": normalize_preview(raw_output or f"openclaw agent exited with code {proc.returncode}", 320),
            "latencyMs": latency_ms,
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": "backvoice_cli",
                "sdkHealthy": bool(((sdk_failure or {}).get("transport") or {}).get("sdkHealthy")) if isinstance((sdk_failure or {}).get("transport"), dict) else False,
                "toolUseObserved": bool(tool_use_observed),
                "toolNames": tool_names,
                "cleanupObserved": bool(cleanup.get("cleanupObserved")),
                "sessionResidueObserved": bool(cleanup.get("sessionResidueObserved")),
            },
            "requestBody": request_body,
            "outputText": normalize_preview(raw_output, 1200),
        }
    result = parsed.get("result") if isinstance(parsed.get("result"), dict) else {}
    response_payload = parsed
    if tool_use_observed:
        return {
            "ok": False,
            "failureClass": "unexpected_tool_use",
            "reason": f"hidden judge triggered tool use: {', '.join(tool_names) or 'unknown tool'}",
            "latencyMs": latency_ms,
            "transport": {
                **metadata,
                "transportMode": coerce_text(config.get("transportMode")) or DEFAULT_TRANSPORT_MODE,
                "pathUsed": "backvoice_cli",
                "sdkHealthy": bool(((sdk_failure or {}).get("transport") or {}).get("sdkHealthy")) if isinstance((sdk_failure or {}).get("transport"), dict) else False,
                "toolUseObserved": True,
                "toolNames": tool_names,
                "cleanupObserved": bool(cleanup.get("cleanupObserved")),
                "sessionResidueObserved": bool(cleanup.get("sessionResidueObserved")),
            },
            "requestBody": request_body,
            "responsePayload": response_payload,
        }
    assistant_text = backvoice_worker.extract_agent_text_from_direct_payload(result if isinstance(result, dict) else {})
    return parse_contract_text(
        config=config,
        metadata=metadata,
        schema=schema,
        request_body=request_body,
        response_payload=response_payload,
        raw_text=assistant_text,
        latency_ms=latency_ms,
        path_used="backvoice_cli",
        sdk_healthy=bool(((sdk_failure or {}).get("transport") or {}).get("sdkHealthy")) if isinstance((sdk_failure or {}).get("transport"), dict) else False,
        tool_use_observed=False,
        tool_names=[],
        cleanup_observed=bool(cleanup.get("cleanupObserved")),
        session_residue_observed=bool(cleanup.get("sessionResidueObserved")),
        context_pack=context_pack,
    )


def request_structured_contract(
    *,
    instructions: str,
    context_pack: dict[str, Any],
    schema: dict[str, Any],
    transport_config: dict[str, Any],
) -> dict[str, Any]:
    config = normalize_transport_config(transport_config)
    primary = request_via_sdk_chat(
        instructions=instructions,
        context_pack=context_pack,
        schema=schema,
        transport_config=config,
    )
    if bool(primary.get("ok")):
        return primary
    fallback_mode = coerce_text(config.get("fallbackMode")).lower()
    if fallback_mode not in {DEFAULT_FALLBACK_MODE, "gateway_http_responses"}:
        return primary
    if fallback_mode == "gateway_http_responses":
        fallback = request_via_backvoice_gateway_http(
            instructions=instructions,
            context_pack=context_pack,
            schema=schema,
            transport_config=config,
            sdk_failure=primary,
        )
    else:
        fallback = request_via_backvoice_gateway_rpc(
            instructions=instructions,
            context_pack=context_pack,
            schema=schema,
            transport_config=config,
            sdk_failure=primary,
        )
    if bool(fallback.get("ok")):
        return attach_primary_failure(fallback, primary)
    if legacy_cli_safe_for_prompt(fallback.get("requestBody") if isinstance(fallback.get("requestBody"), dict) else {}):
        legacy = request_via_backvoice_cli(
            instructions=instructions,
            context_pack=context_pack,
            schema=schema,
            transport_config=config,
            sdk_failure=primary,
        )
        return attach_primary_failure(legacy, primary)
    return attach_primary_failure(fallback, primary)
