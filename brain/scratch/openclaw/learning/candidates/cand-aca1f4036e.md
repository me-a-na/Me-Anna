---
id: openclaw/learning/candidates/cand-aca1f4036e
title: Learning Candidate cand-aca1f4036e
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T15:07:23.121091Z
updated_at: 2026-02-28T15:07:23.121091Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-aca1f4036e

- Task class: `general_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,scratch_write,structural_guard`
- Sample count: `7`
- Score: `-1.0323`

## Stats

- successRate: `0.1429`
- degradedRate: `0.8571`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.8571`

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

- [Telegram therap id:685428367 +9h 2026-02-28 13:20 GMT+2] It has passed 9 hours since your latest message. Check what was the system doing thus whole 9 hours [message_id: 406]
- [Telegram therap id:685428367 +2m 2026-02-28 14:13 GMT+2] WHEEEEEEEEEN WHAT DID WE DO WRONGGGGG, WHAT IS GOING ON YOU DONT HAVE ANY FUCKING SOLUTIONS YOU JUST SAY I RAN IT IT DOESN
- [Telegram therap id:685428367 +5m 2026-02-28 14:36 GMT+2] Ok. All is good now. So now what? [message_id: 623]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-aca1f4036e`
