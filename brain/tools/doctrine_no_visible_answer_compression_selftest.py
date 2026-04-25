#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import re


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "brain" / "tools"


GUARDED_FILES = (
    "me_anna_ctl_core.py",
    "me_anna_main_ctl_semantic_engine.py",
    "me_anna_memory_readback.py",
    "codex_direct_turn_semantic_judge.py",
    "codex_ingress_understander_judge.py",
    "codex_operator_sovereignty_judge.py",
    "codex_recent_context_referent_judge.py",
)

ANSWER_FIELDS = (
    "candidateVisibleAnswer",
    "controllerReplyOnly",
    "directReplyText",
    "assistantText",
    "replyText",
    "finalCandidateAnswer",
)


def read_tool(name: str) -> str:
    return (TOOLS / name).read_text(encoding="utf-8")


def line_violations(source: str, *, path: str) -> list[str]:
    failures: list[str] = []
    for line_no, line in enumerate(source.splitlines(), start=1):
        if "normalize_preview" not in line:
            continue
        if any(field in line for field in ANSWER_FIELDS):
            failures.append(f"{path}:{line_no}: answer-bearing field uses normalize_preview")
    return failures


def function_body(source: str, name: str) -> str:
    match = re.search(rf"^def {re.escape(name)}\(", source, flags=re.MULTILINE)
    if not match:
        return ""
    next_match = re.search(r"^def \w+\(", source[match.end() :], flags=re.MULTILINE)
    end = match.end() + next_match.start() if next_match else len(source)
    return source[match.start() : end]


def main() -> int:
    failures: list[str] = []
    for name in GUARDED_FILES:
        source = read_tool(name)
        failures.extend(line_violations(source, path=name))
        old_family_authority_fallback = "Main/CTL family authority" + " is incomplete"
        if old_family_authority_fallback in source:
            failures.append(f"{name}: old generic Main/CTL family-authority fallback string remains")

    core = read_tool("me_anna_ctl_core.py")
    normalize_contract = function_body(core, "normalize_turn_understanding_contract")
    if '"candidateVisibleAnswer": normalize_visible_reply_text' not in normalize_contract:
        failures.append("normalize_turn_understanding_contract must preserve full candidateVisibleAnswer text")
    if '"failClosedNotice": normalize_visible_reply_text' not in normalize_contract:
        failures.append("normalize_turn_understanding_contract must preserve full failClosedNotice text")

    engine = read_tool("me_anna_main_ctl_semantic_engine.py")
    if "build_planner_fallback_main_ctl_decision" in engine or "main_ctl_planner_structured_fallback" in engine:
        failures.append("Main/CTL planner fallback must not synthesize visible answer authority")

    if failures:
        raise SystemExit("FAIL doctrine_no_visible_answer_compression_selftest\n- " + "\n- ".join(failures))
    print("PASS doctrine_no_visible_answer_compression_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
