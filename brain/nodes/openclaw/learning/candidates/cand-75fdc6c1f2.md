---
id: openclaw/learning/candidates/cand-75fdc6c1f2
title: Learning Candidate cand-75fdc6c1f2
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-03T03:07:38.889503Z
updated_at: 2026-03-03T17:46:36.711Z
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-75fdc6c1f2

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `14`
- Score: `-0.0437`

## Stats

- successRate: `0.5`
- degradedRate: `0.5`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.5`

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

- [Telegram therap id:685428367 +12m 2026-03-02 18:15 GMT+2] so now how can we make main always plan with headvoice before ANYTHING requiring accessing the brain-body, or planning fu
- [Telegram therap id:685428367 +2h 2026-03-02 21:05 GMT+2] about this "Perfect ask. To make this always-on and interruption-safe, implement a new layer: Headvoice M2 (Hard Preflight
- [Telegram therap id:685428367 2026-03-02 21:24 GMT+2] also, did you do all this "The proposed M2 (hard preflight + interrupt/suspend/resume + auto-resume queue) adds the missing “a

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-75fdc6c1f2`
