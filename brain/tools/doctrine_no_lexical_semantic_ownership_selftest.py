#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import re


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "brain" / "tools"


def read_tool(name: str) -> str:
    return (TOOLS / name).read_text(encoding="utf-8")


def function_body(source: str, name: str) -> str:
    match = re.search(rf"^def {re.escape(name)}\(", source, flags=re.MULTILINE)
    if not match:
        return ""
    next_match = re.search(r"^def \w+\(", source[match.end() :], flags=re.MULTILINE)
    end = match.end() + next_match.start() if next_match else len(source)
    return source[match.start() : end]


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    contract = read_tool("codex_turn_understanding_contract_judge.py")
    introspection = read_tool("me_anna_ctl_internal_self_introspection.py")
    direct = read_tool("codex_direct_turn_semantic_judge.py")
    core = read_tool("me_anna_ctl_core.py")

    forbidden_contract_symbols = (
        "def explicit_older_rebind",
        "def self_runtime_prompt",
        "def self_topology_prompt",
        "def self_update_prompt",
        "def self_full_name_prompt",
        "def self_name_prompt",
        "def self_doctrine_meaning_prompt",
        "def doctrine_identity_query_kind_from_prompt",
        "def name_meaning_memory_readback_prompt",
        "def previous_answer_audit_prompt",
        "def quote_proof_prompt",
        "def repair_notice_explanation_prompt",
        "def same_self_followup_prompt",
        "def proposal_boundary_prompt",
        "def bound_term_prompt",
        "def historical_plus_current_prompt",
        "def operator_reciprocity_prompt",
        "def operator_relationship_prompt",
        "def uncertainty_prompt",
    )
    for symbol in forbidden_contract_symbols:
        require(symbol not in contract, f"forbidden compatibility prompt-family helper remains: {symbol}", failures)

    derive_contract_body = function_body(contract, "derive_contract")
    require("lowered" not in derive_contract_body, "derive_contract must not lower prompt text for semantic ownership", failures)
    require("proposal_boundary_prompt" not in derive_contract_body, "derive_contract must not call phrase-derived proposal boundary logic", failures)
    require("same_self_followup_prompt" not in derive_contract_body, "derive_contract must not call phrase-derived same-self logic", failures)
    require("implementation_truth_phrase" in derive_contract_body, "exact implementation-truth protocol handler should remain", failures)
    require("parse_ordinal" in derive_contract_body, "numbered choice protocol handler should remain", failures)

    forbidden_introspection_symbols = (
        "def _infer_family_from_compact_self_map",
        "def _infer_operator_context_query_subtype",
        "def _recommended_backvoice_mode",
        "prompt_tokens",
        "any(token in lowered",
    )
    for symbol in forbidden_introspection_symbols:
        require(symbol not in introspection, f"forbidden introspection lexical ownership remains: {symbol}", failures)

    forbidden_direct_symbols = (
        "me_anna_recall_family",
        "def prompt_requests_depth",
        "def prompt_is_provenance_audit",
        "def prompt_is_advisory_plan",
        "def prompt_looks_like_self_continuation_followup",
        "def contains_fuzzy_keyword",
        "def levenshtein_with_limit",
        "def tokenize_words",
    )
    for symbol in forbidden_direct_symbols:
        require(symbol not in direct, f"forbidden direct-turn lexical fallback remains: {symbol}", failures)

    bridge_body = function_body(core, "main_ctl_shadow_bridge_family")
    require("answer_scope" not in bridge_body, "Main/CTL bridge must not infer family from answerScope text", failures)
    require("required_surfaces" not in bridge_body, "Main/CTL bridge must not infer family from free-text requiredSurfaces", failures)
    require("any(token in" not in bridge_body, "Main/CTL bridge must not use token tables for semantic family", failures)

    operator_answer_body = function_body(core, "render_short_current_operator_context_answer")
    require(
        "build_self_introspection_selection" not in operator_answer_body,
        "operator-context answer rendering must not call prompt-driven introspection fallback",
        failures,
    )
    internalized_match = re.search(r"BACKVOICE_INTERNALIZED_FAMILIES\s*=\s*\{(?P<body>.*?)\}", core, flags=re.DOTALL)
    internalized_body = internalized_match.group("body") if internalized_match else ""
    require('"operator_relationship"' in internalized_body, "operator_relationship must be Main/CTL-internalized", failures)
    require('"operator_context"' in internalized_body, "operator_context must be Main/CTL-internalized", failures)

    if failures:
        raise SystemExit("FAIL doctrine_no_lexical_semantic_ownership_selftest\n- " + "\n- ".join(failures))
    print("PASS doctrine_no_lexical_semantic_ownership_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
