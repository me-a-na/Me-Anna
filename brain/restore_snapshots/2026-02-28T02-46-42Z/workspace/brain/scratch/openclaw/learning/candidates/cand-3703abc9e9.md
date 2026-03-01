---
id: openclaw/learning/candidates/cand-3703abc9e9
title: Learning Candidate cand-3703abc9e9
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T21:09:08.803349Z
updated_at: 2026-02-27T21:09:08.803349Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-3703abc9e9

- Task class: `memory_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,scratch_write,structural_guard`
- Sample count: `6`
- Score: `-2.3457`

## Stats

- successRate: `0.0`
- degradedRate: `1.0`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.8333`
- negativeEventRate: `0.5`

## Preconditions

- taskClass == memory_ops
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

- Review recent context and existing brain memory. If any durable memories should be stored, write/update scratch nodes under brain/scratch/ and set promote_hint: true on the ones th
- [Fri 2026-02-27 08:21 GMT+2] well if it doesnt stop anything, any services, then at the end of it all we will remember to do this fixes "Good catch — I reviewed it, and there’s no 
- [Fri 2026-02-27 08:30 GMT+2] also, this "Restart needed" here and there should be remembered by you and not be omitted, either restarting it yourself if possible and nothing is con

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-3703abc9e9`
