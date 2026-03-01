---
id: openclaw/learning/candidates/cand-0ff4a422c1
title: Learning Candidate cand-0ff4a422c1
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T03:07:29.867768Z
updated_at: 2026-02-28T03:07:29.867768Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-0ff4a422c1

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `7`
- Score: `-1.1794`

## Stats

- successRate: `0.1429`
- degradedRate: `0.8571`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.2857`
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

- [Fri 2026-02-27 19:06 GMT+2] i restarted it, you just killed it somehow, and that was it, nothing happened for 30 seconds, i didnt wanna wait anymore [message_id: 209eca33-44c5-47b
- [Fri 2026-02-27 20:13 GMT+2] also why was all of this deleted "Changes not staged for commit: (use "git add/rm <file>..." to update what will be committed) (use "git restore <file>
- [Fri 2026-02-27 20:46 GMT+2] go [message_id: 21d00d32-1ac4-439e-bc41-72ac0542e018]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-0ff4a422c1`
