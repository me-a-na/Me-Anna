#!/usr/bin/env python3
"""Guard ME-ANNA proof/live/model-helper calls against non-xhigh defaults."""

from __future__ import annotations

import json
import pathlib
import re
import sys

TOOLS = pathlib.Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import codex_main_review
import me_anna_ctl_core as ctl
import me_anna_reasoning_tiers as tiers
import turn_understanding_openai_transport as transport


BAD_DEFAULT_RE = re.compile(
    r'parser\.add_argument\("(?:--reasoning-effort|--thinking)"\s*,[^)]*default="(?:low|medium|high|off)"',
    re.IGNORECASE | re.DOTALL,
)
BAD_MODEL_EFFORT_RE = re.compile(r'model_reasoning_effort="(?:low|medium|high)"', re.IGNORECASE)


def source_files_to_guard() -> list[pathlib.Path]:
    return sorted(
        path
        for path in TOOLS.glob("*.py")
        if not path.name.endswith("_selftest.py")
    )


def find_source_violations() -> list[str]:
    violations: list[str] = []
    for path in source_files_to_guard():
        text = path.read_text(encoding="utf-8", errors="replace")
        if BAD_DEFAULT_RE.search(text):
            violations.append(f"{path.name}: non-xhigh parser default")
        if BAD_MODEL_EFFORT_RE.search(text):
            violations.append(f"{path.name}: literal non-xhigh model_reasoning_effort")
        for line_no, line in enumerate(text.splitlines(), start=1):
            lowered = line.lower()
            if ('or "low"' in lowered or 'or "high"' in lowered or "or 'low'" in lowered or "or 'high'" in lowered) and (
                "thinking" in lowered or "reasoning" in lowered or "effort" in lowered
            ):
                violations.append(f"{path.name}:{line_no}: non-xhigh fallback in reasoning/thinking line")
    return violations


def main() -> int:
    checks = {
        "semantic_gate_low_to_xhigh": tiers.semantic_gating_reasoning("low") == "xhigh",
        "semantic_gate_empty_to_xhigh": tiers.semantic_gating_reasoning("") == "xhigh",
        "deep_cognition_high_to_xhigh": tiers.deep_cognition_reasoning("high") == "xhigh",
        "cognition_lane_11d_low_to_xhigh": tiers.cognition_lane_reasoning("11d", "low") == "xhigh",
        "main_review_default_xhigh": codex_main_review.reasoning_effort_for_requirement_class("") == "xhigh",
        "ctl_required_default_xhigh": ctl.required_reasoning_effort_for_requirement_class("") == "xhigh",
        "ctl_high_not_satisfied": not ctl.reasoning_effort_meets_required("", "high"),
        "transport_default_xhigh": transport.DEFAULT_REASONING_EFFORT == "xhigh",
    }
    violations = find_source_violations()
    checks["source_guard_no_non_xhigh_defaults"] = not violations
    status = "PASS" if all(checks.values()) else "FAIL"
    print(
        json.dumps(
            {
                "status": status,
                "checks": checks,
                "violations": violations,
            },
            ensure_ascii=True,
            indent=2,
        )
    )
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
