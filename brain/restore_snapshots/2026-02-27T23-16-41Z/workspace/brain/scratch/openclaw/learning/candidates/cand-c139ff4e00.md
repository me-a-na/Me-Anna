---
id: openclaw/learning/candidates/cand-c139ff4e00
title: Learning Candidate cand-c139ff4e00
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T23:06:27.371512Z
updated_at: 2026-02-27T23:06:27.371512Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-c139ff4e00

- Task class: `general_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,scratch_write,structural_guard`
- Sample count: `11`
- Score: `-2.0344`

## Stats

- successRate: `0.1818`
- degradedRate: `0.8182`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.5455`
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

- [Fri 2026-02-27 16:45 GMT+2] "1) Immediate next (active lane) B11 — Closeout Comparison (Now vs Improved) Deliver one concise report with: baseline vs current latency/cadence/cover
- [Fri 2026-02-27 16:59 GMT+2] i want everything to be written into a journal, like the voice inside our head, that records everything done already, because i want to see this in rea
- [Fri 2026-02-27 18:15 GMT+2] start all, you have a body, plan it till the end as a human would, you are autonomous, right? you said you are "alive" now [message_id: 669b16ae-27ee-4

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-c139ff4e00`
