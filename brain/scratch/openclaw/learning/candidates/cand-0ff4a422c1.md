---
id: openclaw/learning/candidates/cand-0ff4a422c1
title: Learning Candidate cand-0ff4a422c1
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-01T03:07:23.747572Z
updated_at: 2026-03-01T03:07:23.747572Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-0ff4a422c1

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `7`
- Score: `-0.2451`

## Stats

- successRate: `0.4286`
- degradedRate: `0.5714`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.5714`

## Preconditions

- taskClass == general_ops
- verifier stack available
- rollback handle declared

## Bounded Steps

1. Load latest context and verify the task class precondition.
2. Execute only the mapped tool signature inside bounded envelope.
3. Record verifier evidence and candidate metrics.
4. Abort and rollback immediately on gate breach.

## Failure Signatures

- non_forced_fallback
- rollback_triggered
- negative_events

## Test Vectors

- [Telegram therap id:685428367 +16m 2026-02-28 20:12 GMT+2] my next question, same roleplay : - ok, how do we make this fail-closed mode happen, but even here "Correct direct answer
- [Telegram therap id:685428367 +2m 2026-02-28 20:15 GMT+2] "NEXT CHECKPOINT: what we measure next, with pass/fail thresholds" it should be more general, not pass/fail specific, like
- [Telegram therap id:685428367 +1m 2026-02-28 20:17 GMT+2] i want "always checkpoint" as a hard enforcement of the contract as a main mission and the main objective somehow, and the

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-0ff4a422c1`
