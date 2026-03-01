---
id: openclaw/learning/candidates/cand-c139ff4e00
title: Learning Candidate cand-c139ff4e00
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T03:07:29.868934Z
updated_at: 2026-02-28T03:07:29.868934Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-c139ff4e00

- Task class: `general_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,scratch_write,structural_guard`
- Sample count: `11`
- Score: `-2.2145`

## Stats

- successRate: `0.1818`
- degradedRate: `0.8182`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.6364`
- negativeEventRate: `0.8182`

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

- [Fri 2026-02-27 18:15 GMT+2] start all, you have a body, plan it till the end as a human would, you are autonomous, right? you said you are "alive" now [message_id: 669b16ae-27ee-4
- System: [2026-02-27 19:13:13 GMT+2] Exec completed (sharp-ze, code 0) :: path was included, verify that the path is correct and try again. At line:1 char:57 + ... t-CimInstance Win
- [Fri 2026-02-27 20:41 GMT+2] sure. do it. also, what's next for making you alive and autonomous? [message_id: 5c0ac070-3cc2-4ea8-ae4e-7be9092bca89]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-c139ff4e00`
