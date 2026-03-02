---
id: openclaw/learning/candidates/cand-311c9f56fd
title: Learning Candidate cand-311c9f56fd
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-02T15:07:33.515222Z
updated_at: 2026-03-02T15:07:33.515222Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-311c9f56fd

- Task class: `gate_check`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `6`
- Score: `-0.9627`

## Stats

- successRate: `0.1667`
- degradedRate: `0.8333`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.8333`

## Preconditions

- taskClass == gate_check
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

- [Mon 2026-03-02 02:17 GMT+2] Gateway restart complete. Continue the interrupted task.
- System: [2026-03-02 02:17:15 GMT+2] Gateway restart complete. Continue the interrupted task. [Mon 2026-03-02 02:22 GMT+2] you replied after the fucking gate restart which means we 
- [Mon 2026-03-02 02:38 GMT+2] Gateway restarted for hardening. Continue from prior task.

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-311c9f56fd`
