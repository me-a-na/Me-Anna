# PLANS.md
# ME-ANNA ExecPlan template

Use this file for complex work that spans multiple behavior families, canonical owners, or restart/proof loops.

## How to use this file

- Treat each ExecPlan as a living document.
- Start from the template below instead of writing a loose checklist.
- Cite concrete files, symbols, commands, and truth surfaces.
- Keep volatile bug history here, not in `AGENTS.md`.
- Update the plan when evidence changes. Do not let the plan drift behind reality.
- If implementation uncovers a narrower root cause than expected, tighten the plan instead of letting scope sprawl.
- If a real user decision is required, stop at the true decision boundary and record it explicitly.

---

# <ExecPlan title>

## 1. Objective

State the exact behavior to land or repair in one paragraph.

## 2. Why this work exists

Describe the observed failure, symptom cluster, or missing capability in concrete terms.
Include what the user actually experiences.

## 3. Constitutional constraints

List the non-negotiable rules for this change.

Example prompts:
- What authority must remain controller-owned?
- Which lanes must remain distinct?
- What must not be widened?
- Which hot paths must stay thin?

## 4. Evidence base

List the sources used to ground the plan.

Include:
- relevant files and symbols
- current runtime/state surfaces
- prior plans or audits
- external docs only when version-sensitive behavior matters

## 5. Scope

List what this ExecPlan does cover.

## 6. Non-goals

List what this ExecPlan explicitly does not cover.

## 7. Owning surfaces

Identify the canonical owners for the behavior.

For each owner, name:
- source of truth
- read paths
- write paths
- restart/reload implications
- proof surfaces

## 8. Design

Describe the intended implementation shape.

Preferred structure:
- current path
- failure insertion point
- smallest durable fix
- family generalization rule
- rollback shape

## 9. Tranche order

Break work into bounded tranches.

For each tranche, include:
- purpose
- exact files/surfaces
- acceptance condition
- rollback path

## 10. Risks and rollback

Name the real ways this plan can fail.

Include:
- authority drift
- duplicate writers
- stale residue
- hot-path regression
- replay/idempotence issues
- proof overclaim

## 11. Test plan

List targeted tests, not generic aspirations.

Include:
- compile/type/lint checks
- focused selftests or regression tests
- negative cases
- old failure prompts
- packet/seal or state-owner invariants if applicable

## 12. Live verification plan

State exactly what must be restarted, what should stay untouched, and what constitutes real proof.

Include:
- minimal restart set
- readiness check
- live command or operator-turn checks
- expected success signal
- expected remaining boundary if live proof is still missing

## 13. Done definition

A plan is done only when:
- the owning layer is fixed
- targeted tests pass
- restart/readiness is clean
- live verification is honest
- the remaining boundary is narrower than when the plan started

## 14. Open questions requiring user decision

Record only real user-needed decisions here.

## 15. Execution log

Append dated entries during implementation:

### <date/time>
- What changed
- What was learned
- What plan section changed
- What remains next

---

# Quick starter skeleton

Copy this block to start a new ExecPlan:

## 1. Objective

## 2. Why this work exists

## 3. Constitutional constraints

## 4. Evidence base

## 5. Scope

## 6. Non-goals

## 7. Owning surfaces

## 8. Design

## 9. Tranche order

### Tranche A
### Tranche B
### Tranche C

## 10. Risks and rollback

## 11. Test plan

## 12. Live verification plan

## 13. Done definition

## 14. Open questions requiring user decision

## 15. Execution log
