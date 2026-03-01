---
id: openclaw/learning/candidates/cand-1d4df9b223
title: Learning Candidate cand-1d4df9b223
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T23:06:27.370542Z
updated_at: 2026-02-27T23:06:27.370542Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-1d4df9b223

- Task class: `general_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,structural_guard`
- Sample count: `15`
- Score: `-0.4692`

## Stats

- successRate: `0.4667`
- degradedRate: `0.5333`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.2667`
- negativeEventRate: `0.4`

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

- [Fri 2026-02-27 09:31 GMT+2] we dont care about no council, and we dont care about you talking to jarvis now, i told you, i will first finish jarvis then connect you to him. for no
- System: [2026-02-27 09:57:00 GMT+2] Exec failed (nova-lag, code 1) [Fri 2026-02-27 10:01 GMT+2] so where we at? [message_id: cd8d13ca-9a6b-4c60-8954-c784a0991ecc]
- [Telegram therap id:685428367 +4m 2026-02-27 14:45 GMT+2] Ok so whats the roadmap to make you like animation.txt? [message_id: 15]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-1d4df9b223`
