---
id: openclaw/learning/candidates/cand-aca1f4036e
title: Learning Candidate cand-aca1f4036e
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-02T23:11:09.248597Z
updated_at: 2026-03-02T23:11:09.248597Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-aca1f4036e

- Task class: `general_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,scratch_write,structural_guard`
- Sample count: `7`
- Score: `-1.4343`

## Stats

- successRate: `0.0`
- degradedRate: `1.0`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `1.0`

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

- [Mon 2026-03-02 11:37 GMT+2] i want them fixed, not disabled. i hope you didnt disable any of me-anna capabilities [message_id: 503ff74a-e3a1-4ff6-b7d0-76f9f06bdee2]
- [Mon 2026-03-02 12:47 GMT+2] ”LOCK MODE ON Primary objective: <your objective> Rules: 1) Finish all slices end-to-end before any side task. 2) No context switch unless I explicitly
- [Mon 2026-03-02 12:53 GMT+2] when all is done, write to me on telegram, not here, with everything you have done. [message_id: d06f64d8-2c5c-42d8-a0e0-875184fdb2be]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-aca1f4036e`
