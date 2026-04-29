#!/usr/bin/env python3
"""Structured Codex-backed self-routing shadow family judge for ME-ANNA."""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers
import me_anna_self_unification


INPUT_VERSION = "v1"
INTERPRETATION_FAMILIES = (
    "self_proposal_continuation",
    "self_runtime_introspection",
    "self_update_awareness",
    "same_self_followup",
    "route_inherit",
)
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "route_primary_family",
    "direct_turn",
    "front_door_routing",
    "ingress_understanding",
    "recent_context_referent_resolution",
    "operator_sovereignty_decision",
    "previous_focus",
    "self_topic_anchor",
    "carry_context",
    "current_bound_proposal",
    "proposal_continuation_resolution",
    "active_self_workspace",
    "organism_identity",
    "reply_choice",
    "bound_term",
    "prefilter_signals",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex self-routing shadow family judge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    return me_anna_self_unification.normalize_preview(value, max_chars)


def dedupe_strings(values: Any, *, max_items: int = 8) -> list[str]:
    return me_anna_self_unification.dedupe_strings(values, max_items=max_items)


def clamp01(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value or 0.0)))
    except Exception:
        return 0.0


def normalize_direct_turn(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "interpretationClass": coerce_text(payload.get("interpretationClass")).lower(),
        "mainDirectTurnClass": coerce_text(payload.get("mainDirectTurnClass")).lower(),
        "controllerTruthFamilyClass": coerce_text(payload.get("controllerTruthFamilyClass")).lower(),
        "selfAnswerSurfaceClass": coerce_text(payload.get("selfAnswerSurfaceClass")).lower(),
        "activeReferentId": coerce_text(payload.get("activeReferentId")),
        "activeReferentKind": coerce_text(payload.get("activeReferentKind")),
        "clearWinner": bool(payload.get("clearWinner")),
        "needsClarification": bool(payload.get("needsClarification")),
        "fallbackUsed": bool(payload.get("fallbackUsed")),
    }


def normalize_focus(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "activeReferentId": coerce_text(payload.get("activeReferentId")),
        "activeReferentLabel": normalize_preview(payload.get("activeReferentLabel"), 160),
        "activeReferentClass": coerce_text(payload.get("activeReferentClass")),
        "activeReferentKind": coerce_text(payload.get("activeReferentKind")),
        "linkedBoundaryIds": dedupe_strings(payload.get("linkedBoundaryIds"), max_items=6),
        "linkedProposalIds": dedupe_strings(payload.get("linkedProposalIds"), max_items=6),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_topic(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "topicId": coerce_text(payload.get("topicId")),
        "topicClass": coerce_text(payload.get("topicClass")),
        "surfaceClass": coerce_text(payload.get("surfaceClass")),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_carry_context(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    topic = payload.get("selfTopicAnchor") if isinstance(payload.get("selfTopicAnchor"), dict) else {}
    return {
        "available": bool(payload.get("available")),
        "eligible": bool(payload.get("eligible")),
        "carryFamily": coerce_text(payload.get("carryFamily")),
        "activeReferentId": coerce_text(payload.get("activeReferentId")),
        "activeReferentLabel": normalize_preview(payload.get("activeReferentLabel"), 160),
        "activeReferentClass": coerce_text(payload.get("activeReferentClass")),
        "activeReferentKind": coerce_text(payload.get("activeReferentKind")),
        "linkedBoundaryIds": dedupe_strings(payload.get("linkedBoundaryIds"), max_items=6),
        "linkedProposalIds": dedupe_strings(payload.get("linkedProposalIds"), max_items=6),
        "selfTurnFacet": coerce_text(payload.get("selfTurnFacet")),
        "selfAnswerSurfaceClass": coerce_text(payload.get("selfAnswerSurfaceClass")),
        "selfTopicAnchor": {
            "topicId": coerce_text(topic.get("topicId")),
            "topicClass": coerce_text(topic.get("topicClass")),
            "surfaceClass": coerce_text(topic.get("surfaceClass")),
            "summary": normalize_preview(topic.get("summary"), 220),
        },
        "followupCarryAllowed": bool(payload.get("followupCarryAllowed")),
        "explicitDirectTurnOwned": bool(payload.get("explicitDirectTurnOwned")),
    }


def normalize_current_bound_proposal(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "proposalId": coerce_text(payload.get("proposalId")),
        "proposalInstanceId": coerce_text(payload.get("proposalInstanceId")),
        "gapId": coerce_text(payload.get("gapId")),
        "title": normalize_preview(payload.get("title"), 180),
        "summary": normalize_preview(payload.get("summary"), 220),
        "approvalBoundary": coerce_text(payload.get("approvalBoundary")),
    }


def normalize_proposal_resolution(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "available": bool(payload.get("available")),
        "resolutionClass": coerce_text(payload.get("resolutionClass")),
        "matchedProposalId": coerce_text(payload.get("matchedProposalId")),
        "matchedProposalInstanceId": coerce_text(payload.get("matchedProposalInstanceId")),
        "targetLabel": normalize_preview(payload.get("targetLabel"), 180),
        "targetSummary": normalize_preview(payload.get("targetSummary"), 220),
        "confidence": clamp01(payload.get("confidence")),
        "fallbackUsed": bool(payload.get("fallbackUsed")),
    }


def normalize_workspace(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    proposals: list[dict[str, str]] = []
    for item in (payload.get("proposalFrontier") if isinstance(payload.get("proposalFrontier"), list) else [])[:8]:
        if not isinstance(item, dict):
            continue
        proposals.append(
            {
                "proposalId": coerce_text(item.get("proposalId")),
                "proposalInstanceId": coerce_text(item.get("proposalInstanceId")),
                "gapId": coerce_text(item.get("gapId")),
                "title": normalize_preview(item.get("title"), 180),
                "summary": normalize_preview(item.get("summary"), 220),
            }
        )
    return {
        "summary": normalize_preview(payload.get("summary"), 220),
        "proposalFrontier": proposals,
    }


def normalize_identity(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "sameSelfStatus": coerce_text(payload.get("sameSelfStatus")),
        "primaryReflectiveOrganIds": dedupe_strings(payload.get("primaryReflectiveOrganIds"), max_items=4),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_reply_choice(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "active": bool(payload.get("active")),
        "selectedTargetClass": coerce_text(payload.get("selectedTargetClass")),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_bound_term(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "active": bool(payload.get("active")),
        "needsClarification": bool(payload.get("needsClarification")),
        "matchedToken": normalize_preview(payload.get("matchedToken"), 120),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_prefilter_signals(value: Any) -> dict[str, bool]:
    payload = value if isinstance(value, dict) else {}
    keys = (
        "proposalQuestion",
        "selfUpdateQuestion",
        "temporalRuntimeQuestion",
        "runtimeIntrospectionQuestion",
        "runtimeValueDrilldownQuestion",
        "retryFollowup",
        "mixedPlanningFollowup",
        "indexedFollowup",
        "ambiguousFollowup",
        "sameSelfFollowup",
        "proposalAliasMatched",
    )
    return {key: bool(payload.get(key)) for key in keys}


def normalize_front_door_routing(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "primaryPathClass": coerce_text(payload.get("primaryPathClass")),
        "requiredJudges": dedupe_strings(payload.get("requiredJudges"), max_items=8),
        "requiredWriter": coerce_text(payload.get("requiredWriter")),
        "suppressedLegacyFamilies": dedupe_strings(payload.get("suppressedLegacyFamilies"), max_items=8),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_ingress_understanding(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    acts: list[dict[str, Any]] = []
    for item in (payload.get("acts") if isinstance(payload.get("acts"), list) else [])[:4]:
        if not isinstance(item, dict):
            continue
        acts.append(
            {
                "actClass": coerce_text(item.get("actClass") or item.get("act_class")),
                "targetDomain": coerce_text(item.get("targetDomain") or item.get("target_domain")),
                "referentNeed": coerce_text(item.get("referentNeed") or item.get("referent_need")),
                "operatorOverrideRequested": bool(item.get("operatorOverrideRequested") or item.get("operator_override_requested")),
            }
        )
    return {
        "summary": normalize_preview(payload.get("summary"), 220),
        "acts": acts,
    }


def normalize_recent_context(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    chosen = payload.get("chosenReferent") if isinstance(payload.get("chosenReferent"), dict) else {}
    return {
        "referentClass": coerce_text(chosen.get("referentClass") or chosen.get("referent_class")),
        "referentId": coerce_text(chosen.get("referentId") or chosen.get("referent_id")),
        "referentLabel": normalize_preview(chosen.get("referentLabel") or chosen.get("referent_label"), 180),
        "confidence": clamp01(payload.get("confidence")),
        "ambiguityFlag": bool(payload.get("ambiguityFlag") if "ambiguityFlag" in payload else payload.get("ambiguity_flag")),
        "rationaleShort": normalize_preview(payload.get("rationaleShort") or payload.get("rationale_short"), 220),
    }


def normalize_operator_sovereignty(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    contract = payload.get("operatorOverrideContract") if isinstance(payload.get("operatorOverrideContract"), dict) else {}
    return {
        "overrideType": coerce_text(contract.get("overrideType") or contract.get("override_type")),
        "targetDomain": coerce_text(contract.get("targetDomain") or contract.get("target_domain")),
        "mustExecute": bool(contract.get("mustExecute") if "mustExecute" in contract else contract.get("must_execute")),
        "writerKey": coerce_text(contract.get("writerKey") or contract.get("writer_key")),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("self-routing shadow judge input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"self-routing shadow judge input contained forbidden keys: {', '.join(extra)}")
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "route_primary_family": coerce_text(raw.get("route_primary_family")).lower(),
        "direct_turn": normalize_direct_turn(raw.get("direct_turn")),
        "front_door_routing": normalize_front_door_routing(raw.get("front_door_routing")),
        "ingress_understanding": normalize_ingress_understanding(raw.get("ingress_understanding")),
        "recent_context_referent_resolution": normalize_recent_context(raw.get("recent_context_referent_resolution")),
        "operator_sovereignty_decision": normalize_operator_sovereignty(raw.get("operator_sovereignty_decision")),
        "previous_focus": normalize_focus(raw.get("previous_focus")),
        "self_topic_anchor": normalize_topic(raw.get("self_topic_anchor")),
        "carry_context": normalize_carry_context(raw.get("carry_context")),
        "current_bound_proposal": normalize_current_bound_proposal(raw.get("current_bound_proposal")),
        "proposal_continuation_resolution": normalize_proposal_resolution(raw.get("proposal_continuation_resolution")),
        "active_self_workspace": normalize_workspace(raw.get("active_self_workspace")),
        "organism_identity": normalize_identity(raw.get("organism_identity")),
        "reply_choice": normalize_reply_choice(raw.get("reply_choice")),
        "bound_term": normalize_bound_term(raw.get("bound_term")),
        "prefilter_signals": normalize_prefilter_signals(raw.get("prefilter_signals")),
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "interpretation_family": {"type": "string", "enum": list(INTERPRETATION_FAMILIES)},
            "reasoning_summary": {"type": "string"},
            "mismatch_reasons": {"type": "array", "items": {"type": "string"}},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "defer_to_direct_turn": {"type": "boolean"},
            "followup_carry_allowed": {"type": "boolean"},
        },
        "required": [
            "interpretation_family",
            "reasoning_summary",
            "mismatch_reasons",
            "confidence",
            "defer_to_direct_turn",
            "followup_carry_allowed",
        ],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned carry-aware follow-up family arbitration judge for one operator-visible ME-ANNA turn.",
            "Decide only the self-routing shadow family for this prompt.",
            "Do not decide transport, execution authority, gateway behavior, or public wording.",
            "",
            "Families:",
            "- self_proposal_continuation: continue ME-ANNA's own live proposal/work-item/proposal frontier truth.",
            "- self_runtime_introspection: ME-ANNA is being asked about her own live organs/runtime/topology role.",
            "- self_update_awareness: ME-ANNA is being asked what changed in her own current self-state.",
            "- same_self_followup: continue or clarify ME-ANNA's own prior speech in first person without collapsing to detached provenance.",
            "- route_inherit: no self-routing override; let the normal route stand.",
            "",
            "Rules:",
            "- Prefer route_inherit over guessing.",
            "- CARRY_CONTEXT is first-class evidence for the currently active self-owned family and referent.",
            "- CURRENT_BOUND_PROPOSAL and PROPOSAL_CONTINUATION_RESOLUTION are binding aids, not independent family owners.",
            "- Retry/indexed/ambiguous follow-up phrases alone are not enough to force a self family.",
            "- Use PREVIOUS_FOCUS, SELF_TOPIC_ANCHOR, ACTIVE_SELF_WORKSPACE, and PREFILTER_SIGNALS only as bounded evidence.",
            "- If DIRECT_TURN already owns a stronger explicit target, set defer_to_direct_turn=true and choose route_inherit.",
            "- Generic direct-turn classes like advisory_plan or ordinary_execute do not beat active carry by themselves.",
            "- If the prompt is a mixed follow-up that still refers to the current carried self-owned object or list, keep the carried family unless the operator explicitly shifts away.",
            "- If FRONT_DOOR_ROUTING.primaryPathClass is recent_context_callback, do not let legacy self-family carry steal the turn unless the prompt clearly overrides that callback.",
            "- If OPERATOR_SOVEREIGNTY_DECISION says operator_sovereign_doctrine, do not invent proposal/runtime/self-update follow-up ownership unless the prompt explicitly asks for one of those instead of doctrine/identity.",
            "- If proposal carry is active and the prompt asks what to fix/do next about the current carried proposal, prefer self_proposal_continuation.",
            "- If self-update carry is active and the prompt asks which of the listed current updates to fix/do next, prefer self_update_awareness.",
            "- If the prompt clearly shifts away from current self-owned carry into a non-self/world/general task, choose route_inherit and set defer_to_direct_turn=true.",
            "- same_self_followup is narrower than proposal/runtime/self-update families. If the prompt clearly targets proposal/runtime/self-update truth, prefer that more specific family.",
            "- followup_carry_allowed should be true only when carrying the current focus/referent is appropriate for this turn.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def derive_fallback_decision(parse_input: dict[str, Any]) -> dict[str, Any]:
    return {
        "interpretation_family": "route_inherit",
        "reasoning_summary": "Conservative fallback kept route_inherit because self-routing shadow judgment was unavailable.",
        "mismatch_reasons": [],
        "confidence": 0.0,
        "defer_to_direct_turn": False,
        "followup_carry_allowed": False,
    }


def finalize_decision(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    interpretation_family = coerce_text(model_payload.get("interpretation_family"))
    if interpretation_family not in INTERPRETATION_FAMILIES:
        return derive_fallback_decision(parse_input)
    reasoning_summary = normalize_preview(model_payload.get("reasoning_summary"), 220)
    if not reasoning_summary:
        reasoning_summary = derive_fallback_decision(parse_input)["reasoning_summary"]
    mismatch_reasons = dedupe_strings(model_payload.get("mismatch_reasons"), max_items=8)
    confidence = clamp01(model_payload.get("confidence"))
    defer_to_direct_turn = bool(model_payload.get("defer_to_direct_turn"))
    followup_carry_allowed = bool(model_payload.get("followup_carry_allowed"))
    if defer_to_direct_turn:
        interpretation_family = "route_inherit"
        followup_carry_allowed = False
    if interpretation_family != "route_inherit":
        followup_carry_allowed = True
    return {
        "interpretation_family": interpretation_family,
        "reasoning_summary": reasoning_summary,
        "mismatch_reasons": mismatch_reasons,
        "confidence": confidence,
        "defer_to_direct_turn": defer_to_direct_turn,
        "followup_carry_allowed": followup_carry_allowed,
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    reasoning_effort = me_anna_reasoning_tiers.semantic_gating_reasoning(args.reasoning_effort)
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}, ensure_ascii=True))
        return 1
    try:
        parse_input = load_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"self-routing shadow input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="self-routing-shadow-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "self-routing-shadow.schema.json"
        output_path = tmp_dir / "self-routing-shadow.output.json"
        schema_path.write_text(json.dumps(build_model_schema(), ensure_ascii=True), encoding="utf-8")
        command = [
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--json",
            "-C",
            str(workspace),
            "-m",
            args.model,
            "-c",
            f'model_reasoning_effort="{reasoning_effort}"',
            "-c",
            'model_context_window=1050000',
            "-c",
            'model_auto_compact_token_limit=900000',
            "--output-schema",
            str(schema_path),
            "-o",
            str(output_path),
            build_prompt(parse_input),
        ]
        proc, _latency_ms = codex_cli_common.run_codex_exec(command, cwd=workspace, timeout=300)
        if proc.returncode != 0:
            print(json.dumps({"status": "FAIL", "reason": coerce_text(proc.stderr) or "Codex self-routing shadow judge failed"}, ensure_ascii=True))
            return 1
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"self-routing shadow output parse failed: {exc}"}, ensure_ascii=True))
            return 1
        decision = finalize_decision(raw_payload if isinstance(raw_payload, dict) else {}, parse_input)
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "reason": "",
                    "fallbackUsed": False,
                    "selfRoutingShadowDecision": {
                        "interpretationFamily": decision["interpretation_family"],
                        "reasoningSummary": decision["reasoning_summary"],
                        "mismatchReasons": decision["mismatch_reasons"],
                        "confidence": decision["confidence"],
                        "deferToDirectTurn": decision["defer_to_direct_turn"],
                        "followupCarryAllowed": decision["followup_carry_allowed"],
                    },
                },
                ensure_ascii=True,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
