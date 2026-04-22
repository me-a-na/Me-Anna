---
name: me-anna-proof-closure
description: Build or run focused proof for ME-ANNA changes. Use after patches to hot paths, turn-truth carriers, self-routing, continuity, runtime floor, proposal continuation, or implementation-truth handling. Do not use to replace root-cause analysis.
---

# ME-ANNA Proof Closure

## Purpose

This skill exists to stop false closure.

Green unit tests are useful, but they do not automatically prove:
- real turn-time obedience
- correct restart/readiness
- correct live answer binding
- absence of replay/residue contamination

## Use this skill when

- a patch claims to fix a live behavior family
- packet/seal/referent/graph/compiler surfaces changed
- runtime floor code changed
- memory write/read policy changed
- the user needs a truth-based report of what is and is not proven

## Acceptance families to consider

- same-self follow-up carryover
- self-runtime introspection
- proposal continuation
- bound-term drilldown
- implementation-truth live acceptance
- runtime floor readiness
- non-pollution by synthetic traffic

## Workflow

1. Name the exact failure family.
2. Build a focused acceptance matrix from real prompts or commands.
3. Run the smallest compile/test/selftest set that can falsify the claim.
4. Restart only the touched lanes/services.
5. Verify readiness.
6. Run live checks when they are actually required.
7. Report the narrowest remaining honest boundary.

## Rules

- Do not claim fresh live proof from synthetic tests alone.
- Do not hide missing proof inside vague language.
- Distinguish:
  - implemented
  - selftested
  - runtime-ready
  - live-turn proven

## Output contract

Return:
- proof matrix
- tests run
- restart set
- live checks run or not run
- exact status of each claim
- one honest remaining boundary
