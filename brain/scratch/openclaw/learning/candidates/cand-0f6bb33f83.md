---
id: openclaw/learning/candidates/cand-0f6bb33f83
title: Learning Candidate cand-0f6bb33f83
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T23:26:29.357903Z
updated_at: 2026-02-27T23:26:29.357903Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-0f6bb33f83

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `99`
- Score: `0.6516`

## Stats

- successRate: `0.798`
- degradedRate: `0.202`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.1414`
- negativeEventRate: `0.101`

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

- sovereigntytoken20260227
- sovereigntytoken20260227
- [Fri 2026-02-27 09:52 GMT+2] ye, and complete it autonomously [message_id: b96e6e24-af95-43db-804e-d401a2abbe83]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-0f6bb33f83`
