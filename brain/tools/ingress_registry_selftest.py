#!/usr/bin/env python3
"""Focused selftest for ingress judge registry canonicalization."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    registry = core.default_ingress_judge_registry()
    judges = registry.get("judges") if isinstance(registry.get("judges"), dict) else {}
    expect("recent_context_referent" in judges, "registry should expose the recent-context referent judge", failures)
    expect("operator_sovereignty" in judges, "registry should expose the operator sovereignty judge", failures)

    normalized = core.normalize_ingress_understanding_act(
        {
            "act_id": "a1",
            "act_text": "yes, do point 3 for me",
            "act_class": "followup_reference",
            "target_domain": "recent_context",
            "referent_need": "recent_context",
            "required_judges": ["followup_anchor_resolution", "self_doctrine_scope_check", "recent_context_referent"],
            "required_writer": "self_doctrine_identity",
        }
    )
    expect(
        normalized["requiredJudges"] == ["recent_context_referent", "operator_sovereignty"] or normalized["requiredJudges"] == ["recent_context_referent", "operator_sovereignty", "recent_context_referent"][:2],
        "ingress act normalization should canonicalize drifted judge aliases into registry keys",
        failures,
    )
    expect(normalized["requiredWriter"] == "self_doctrine_identity", "ingress act normalization should preserve canonical writer key", failures)

    if failures:
        raise SystemExit("FAIL ingress_registry_selftest\n- " + "\n- ".join(failures))
    print("PASS ingress_registry_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
