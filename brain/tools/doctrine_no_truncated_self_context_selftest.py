#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import shutil
import tempfile
from typing import Any

import me_anna_autobiographical_memory as memory
import me_anna_canonical_self_inventory as canonical
import me_anna_ctl_core as ctl
import me_anna_main_ctl_semantic_engine as main_ctl
import me_anna_self_unification as self_unification


BROKEN_OPENCLAW_FRAGMENT = "OpenClaw ba" + "..."
TRUNCATION_MARKERS = ("...", "\u2026", BROKEN_OPENCLAW_FRAGMENT)


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def ends_with_truncation(value: Any) -> bool:
    text = str(value or "").strip()
    return bool(text) and any(text.endswith(marker) for marker in TRUNCATION_MARKERS[:2])


def contains_truncation_marker(value: Any) -> bool:
    text = str(value or "")
    return bool(text) and any(marker in text for marker in TRUNCATION_MARKERS[:2])


def contains_broken_openclaw(value: Any) -> bool:
    return BROKEN_OPENCLAW_FRAGMENT in str(value or "")


def model_context_truncation_violations(value: Any, path: str = "") -> list[str]:
    allowed_name_parts = ("preview", "status", "log", "snippet", "sample")
    violations: list[str] = []
    lowered_path = path.lower()
    allowed = any(part in lowered_path for part in allowed_name_parts)
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            violations.extend(model_context_truncation_violations(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            violations.extend(model_context_truncation_violations(child, f"{path}[{index}]"))
    elif isinstance(value, str) and not allowed:
        if contains_truncation_marker(value) or contains_broken_openclaw(value):
            violations.append(f"{path}: {value[:180]}")
    return violations


def function_body(source: str, function_name: str) -> str:
    marker = f"function {function_name}"
    start = source.find(marker)
    if start < 0:
        return ""
    next_function = source.find("\nfunction ", start + len(marker))
    return source[start:] if next_function < 0 else source[start:next_function]


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="no-truncated-self-context-"))
    long_self_fact = (
        "OpenClaw backplane is a controller-owned support surface inside the same ME-ANNA organism; "
        "it is transport/proof infrastructure, not a separate self, and this sentence must remain complete "
        "inside model-facing self context so the last words are still visible after the old preview cutoff marker."
    )
    try:
        active_workspace = self_unification.build_active_self_workspace(
            {
                "organismIdentityState": {"sameSelfStatus": "current", "summary": "same self"},
                "selfTopology": {
                    "organs": [
                        {
                            "organId": "openclaw_backplane",
                            "name": "OpenClaw backplane",
                            "explicitSelfFactEligible": True,
                            "selfFactSummary": long_self_fact,
                            "currentState": "active",
                            "authorityClass": "support_surface",
                        }
                    ]
                },
                "canonicalSelfInventory": {
                    "inventoryId": "canonical-test",
                    "summary": long_self_fact,
                },
                "operatorReciprocity": {
                    "summary": long_self_fact,
                },
                "missionArbitrationState": {
                    "salienceStack": [{"summary": long_self_fact}],
                },
                "capabilityGapQueue": {
                    "entries": [
                        {
                            "gapId": "gap-long-context",
                            "title": "long context",
                            "summary": long_self_fact,
                            "approvalBoundary": long_self_fact,
                        }
                    ]
                },
                "learningSummary": long_self_fact,
                "activeLearningProposal": {"summary": long_self_fact},
                "learningReviewQueue": {"summary": long_self_fact},
            },
            {},
            {},
            [{"findingId": "finding-long", "summary": long_self_fact}],
            recent_self_deltas=[{"deltaId": "delta-long", "summary": long_self_fact}],
            recent_self_deliberations=[{"deliberationId": "delib-long", "summary": long_self_fact, "nextAction": long_self_fact}],
        )
        for field in (
            "salienceSummary",
            "proposalFrontierSummary",
            "recentSelfDeltasSummary",
            "recentFindingsSummary",
            "recentSelfDeliberationsSummary",
            "operatorReciprocitySummary",
            "elevenDSummary",
        ):
            require(long_self_fact in active_workspace.get(field, ""), f"active {field} must preserve full model-facing text", failures)
            require(not ends_with_truncation(active_workspace.get(field)), f"active {field} must not end with truncation marker", failures)
        require(long_self_fact in active_workspace.get("selfFactsSummary", ""), "active selfFactsSummary must preserve full self-fact text", failures)
        require(not ends_with_truncation(active_workspace.get("selfFactsSummary")), "active selfFactsSummary must not end with truncation marker", failures)
        require(not contains_broken_openclaw(active_workspace.get("selfFactsSummary")), "active selfFactsSummary must not contain a broken OpenClaw fragment", failures)
        policy = ctl.governed_memory_policy_from_runtime({"activeSelfWorkspace": active_workspace})
        blocks = policy.get("alwaysVisibleBlocks") if isinstance(policy.get("alwaysVisibleBlocks"), list) else []
        explicit_block = next((item for item in blocks if item.get("blockId") == "explicit_self_facts"), {})
        for block in blocks:
            if not isinstance(block, dict):
                continue
            content = block.get("content")
            require(not ends_with_truncation(content), f"always-visible block {block.get('blockId')} must not end with truncation marker", failures)
            require(not contains_broken_openclaw(content), f"always-visible block {block.get('blockId')} must not contain a broken OpenClaw fragment", failures)
        require(long_self_fact in explicit_block.get("content", ""), "always-visible explicit self facts content must preserve full text", failures)
        require(not ends_with_truncation(explicit_block.get("content")), "always-visible explicit self facts content must not end with truncation marker", failures)
        require(not contains_broken_openclaw(explicit_block.get("content")), "always-visible explicit self facts content must not contain a broken OpenClaw fragment", failures)
        inventory = canonical.compile_canonical_self_inventory(
            {
                "identityDoctrinePromotedFactsState": {"facts": []},
                "selfShapeState": {
                    "available": True,
                    "canonicalSelfHandle": "a-na",
                    "outwardName": "ME-ANNA",
                    "identityStatement": "ME-ANNA is one controller-owned organism.",
                    "identitySummary": long_self_fact,
                    "nameMeaningSummary": long_self_fact,
                    "missionSummary": long_self_fact,
                    "architectMindDefinition": long_self_fact,
                    "organInventory": [{"organId": "openclaw_backplane", "summary": long_self_fact}],
                    "organInventorySummary": long_self_fact,
                    "authorityLaw": long_self_fact,
                    "sameSelfRule": long_self_fact,
                    "summary": long_self_fact,
                },
            },
            workspace=workspace,
        )
        for field in ("identitySummary", "nameMeaningSummary", "missionSummary", "architectMindDefinition", "organInventorySummary", "authorityLaw", "sameSelfRule", "summary"):
            require(long_self_fact in inventory.get(field, ""), f"canonical {field} must preserve full text", failures)
            require(not ends_with_truncation(inventory.get(field)), f"canonical {field} must not end with truncation marker", failures)
            require(not contains_broken_openclaw(inventory.get(field)), f"canonical {field} must not contain a broken OpenClaw fragment", failures)
        frontier = workspace / memory.CONTINUITY_FRONTIER_REL
        frontier.parent.mkdir(parents=True, exist_ok=True)
        frontier.write_text(long_self_fact, encoding="utf-8")
        memory_deck = memory.retrieve_memory_evidence(
            workspace,
            {"visibleTranscriptLedger": {"frames": []}},
            selected_queries=[{"query": "OpenClaw backplane", "allowedSources": ["continuity_frontier"]}],
            limit=4,
        )
        require(not ends_with_truncation(memory_deck.get("summary")), "MemoryEvidenceDeck summary must not end with truncation marker", failures)
        require(any(long_self_fact in item.get("excerpt", "") for item in memory_deck.get("slices", [])), "continuity memory slice must preserve full bounded file text", failures)
        runtime_state = {
            "identityDoctrinePromotedFactsState": {
                "facts": [
                    {
                        "factId": "promoted-openclaw-truncated",
                        "summary": BROKEN_OPENCLAW_FRAGMENT,
                        "value": BROKEN_OPENCLAW_FRAGMENT,
                    }
                ]
            },
            "activeSelfWorkspace": {
                **active_workspace,
                "recentSelfDeltasSummary": BROKEN_OPENCLAW_FRAGMENT,
                "recentFindingsSummary": BROKEN_OPENCLAW_FRAGMENT,
                "recentSelfDeliberationsSummary": BROKEN_OPENCLAW_FRAGMENT,
                "compiledProposalSet": [
                    {
                        "proposalId": "proposal-truncated",
                        "operatorVisibleSummary": BROKEN_OPENCLAW_FRAGMENT,
                        "boundedIntent": BROKEN_OPENCLAW_FRAGMENT,
                    }
                ],
            },
            "selfModel": {
                "explicitSelfFactsSummary": long_self_fact,
                "organismIdentityExplicitSelfFactsSummary": BROKEN_OPENCLAW_FRAGMENT,
                "authorityProfileSummary": long_self_fact,
                "implementationSummary": long_self_fact,
                "evolutionNeedSummary": long_self_fact,
            },
            "organismIdentityState": {
                "summary": long_self_fact,
                "explicitSelfFactsSummary": long_self_fact,
            },
            "recentSelfFindings": [{"summary": BROKEN_OPENCLAW_FRAGMENT}],
            "turnSelfPacket": {"selectedFindings": [{"summary": BROKEN_OPENCLAW_FRAGMENT}]},
            "selfObjectGraph": {
                "available": True,
                "selfObjectGraphId": "graph-no-truncation",
                "nodes": [
                    {
                        "nodeId": "self:openclaw_backplane",
                        "nodeClass": "organ",
                        "title": "OpenClaw backplane",
                        "whatItIs": BROKEN_OPENCLAW_FRAGMENT,
                        "summary": BROKEN_OPENCLAW_FRAGMENT,
                    }
                ],
                "edges": [],
            },
            "proposalCompilerState": {
                "proposals": [
                    {
                        "proposalId": "proposal-truncated",
                        "operatorVisibleSummary": BROKEN_OPENCLAW_FRAGMENT,
                        "boundedIntent": BROKEN_OPENCLAW_FRAGMENT,
                    }
                ]
            },
            "canonicalSelfInventory": inventory,
        }
        context_pack = ctl.build_turn_understanding_context_pack(
            workspace,
            "who are you?",
            runtime_state,
            session_key="agent:main:telegram:no-truncation-selftest",
            turn_id="turn-no-truncation-selftest",
            source_channel="telegram",
            recent_turn_window=[],
        )
        base_deck = main_ctl.build_base_deck(
            workspace,
            turn_id="turn-no-truncation-selftest",
            prompt="who are you?",
            runtime=runtime_state,
            context_pack=context_pack,
            recent_turn_window=[],
        )
        context_violations = model_context_truncation_violations(context_pack, "contextPack")
        base_deck_violations = model_context_truncation_violations(base_deck, "baseDeck")
        require(not context_violations, "turn-understanding context pack must not carry model-facing truncation: " + "; ".join(context_violations[:5]), failures)
        require(not base_deck_violations, "Main/CTL BaseDeck must not carry model-facing truncation: " + "; ".join(base_deck_violations[:5]), failures)
        sanitized_bundle = ctl.sanitize_model_facing_turn_payload(
            {
                "selfModel": runtime_state["selfModel"],
                "activeSelfWorkspace": runtime_state["activeSelfWorkspace"],
                "recentSelfFindings": runtime_state["recentSelfFindings"],
                "turnSelfPacket": runtime_state["turnSelfPacket"],
                "selfObjectGraph": runtime_state["selfObjectGraph"],
                "proposalCompilerState": runtime_state["proposalCompilerState"],
                "authoritativeTurnState": {
                    "turnSelfPacket": runtime_state["turnSelfPacket"],
                    "selfObjectGraph": runtime_state["selfObjectGraph"],
                    "proposalCompilerState": runtime_state["proposalCompilerState"],
                },
                "turnUnderstandingEvidence": {"mainCtlShadow": {"baseDeck": base_deck}},
            },
            source_ref="turnStateBundle",
        )
        bundle_violations = model_context_truncation_violations(sanitized_bundle, "turnStateBundle")
        require(not bundle_violations, "persisted turn/debug bundle model-facing surfaces must not carry truncation: " + "; ".join(bundle_violations[:5]), failures)
        ts_path = pathlib.Path(__file__).resolve().parents[2] / ".openclaw" / "extensions" / "brain-autorecall" / "index.ts"
        ts_source = ts_path.read_text(encoding="utf-8")
        for name in ("trimAutoBlock", "trimRecallContextForOrdinaryHot"):
            body = function_body(ts_source, name)
            require(body, f"{name} must exist", failures)
            require("+ \"...\"" not in body and "+ '...'" not in body and "`${bounded.slice" not in body, f"{name} must not chop ordinary-hot model context with ellipsis", failures)
            require("omitted" in body.lower(), f"{name} must emit an omitted-record note instead of chopped text", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL doctrine_no_truncated_self_context_selftest\n- " + "\n- ".join(failures))
    print("PASS doctrine_no_truncated_self_context_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
