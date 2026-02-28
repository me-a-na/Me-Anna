---
id: openclaw/decisions/persistent-cognitive-loop-next-main-step-2026-02-28
title: Persistent cognitive loop selected as next main step
kind: Scratch
status: active
scope: project
tags: [openclaw, decisions, autonomy, cognition]
created_at: 2026-02-28T02:15:00Z
updated_at: 2026-02-28T02:15:00Z
confidence: 0.96
sources: [user]
promote_hint: true
---

## Decision

Operator explicitly set the next main step to planning and implementing a persistent inner-monologue-style cognitive loop (drive + feedback + push-to-better behavior) as the core one-entity evolution ingredient.

## Applied now

- Added full plan: `docs/PERSISTENT_COGNITIVE_LOOP_PLAN.md`
- Added active tasklist section for D0..D4 rollout stages.
- Updated post-v1 expansion order to place cognitive-loop rollout before MCP staged enablement.

## Constraints retained

- No claims of human consciousness.
- Safety-bounded autonomy remains mandatory (rollback-first, verifier-required, no safety-floor lowering, no lifecycle/external actions without explicit operator approval).
