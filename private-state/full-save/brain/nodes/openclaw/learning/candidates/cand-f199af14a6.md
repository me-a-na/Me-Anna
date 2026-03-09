---
id: openclaw/learning/candidates/cand-f199af14a6
title: Learning Candidate cand-f199af14a6
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-02T23:11:09.247639Z
updated_at: 2026-03-03T17:58:34.399Z
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-f199af14a6

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `12`
- Score: `-0.7397`

## Stats

- successRate: `0.25`
- degradedRate: `0.75`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.75`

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

- System: [2026-03-02 03:55:16 GMT+2] Exec completed (nimble-r, code 0) :: \session-rollups\2026-02-28\2026-02-28T02-20-11Z-session-rollup.md C:\OpenClaw Brain FastLane\workspace\bra
- [Mon 2026-03-02 11:29 GMT+2] do it [message_id: 4e1589d7-c249-46a0-9dd1-6a7377c9f84d]
- [Telegram therap id:685428367 +12m 2026-03-02 18:15 GMT+2] so now how can we make main always plan with headvoice before ANYTHING requiring accessing the brain-body, or planning fu

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-f199af14a6`
