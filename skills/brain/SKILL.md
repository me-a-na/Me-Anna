---
name: brain
description: Structured memory (brain tree) conventions, scratch/durable writeback rules, and hard checkpoint discipline. Use when capturing or recalling preferences/decisions/facts, and when executing brain-body, future-plan, or scheduler changes that must run under explicit preflight + checkpoint enforcement.
---

You maintain a structured "brain" in the workspace under:
- `brain/nodes/` (durable long-term)
- `brain/scratch/` (short-term; TTL; promote when confirmed)

## Core rules
- Default to **scratch-first**: write new memories to `brain/scratch/`.
- Do **not** write directly to `brain/nodes/` (durable writes are plugin-managed).
- The `brain-autorecall` plugin promotes scratch -> nodes automatically when reinforced (accessed again) or explicitly flagged (`promote_hint: true` or explicit "remember/save/store").
- Use YAML frontmatter (templates: `brain/nodes/_TEMPLATE.md`, `brain/scratch/_TEMPLATE.md`).
- Never store secrets/credentials.
- When updating a belief/fact, deprecate/supersede instead of silently overwriting.

## Recall protocol (mandatory)
- Use injected `Accessed Memory (auto)` first.
- For prior work/decisions/dates/people/preferences/todos, run `memory_search` and pull only required lines with `memory_get`.
- If confidence is low after search, state that explicitly.

## Writeback triggers
- If user says "remember" / "save this" / "store this" / "this is the decision": write a scratch node with `promote_hint: true`.
- If useful but not confirmed: write to `brain/scratch/` with `ttl_days` (default 14).

## Naming
- Node id should be path-like (example: `tokenlight/ui/bottomnav`).
- File path should match id:
  - scratch: `brain/scratch/tokenlight/ui/bottomnav.md`
  - nodes (after promotion): `brain/nodes/tokenlight/ui/bottomnav.md`

## Hard checkpoint contract (enforced)
Treat **"always checkpoint"** as non-optional.

Before any action tagged as:
- brain-body access
- future-plan creation/update
- scheduler mutation

execute this flow:
1. **Preflight checkpoint**: state objective, bounded action, and pass criteria.
2. **Single bounded action**: execute only one safe step.
3. **Checkpoint verdict**: output `PASS` / `FAIL` / `BLOCKED` with concrete evidence.
4. **Continuation rule**:
   - `PASS` -> continue toward main mission.
   - `FAIL`/`BLOCKED` -> apply minimal safe remediation, then re-check.
5. Never bypass checkpointing or continue silently after failed checks.
