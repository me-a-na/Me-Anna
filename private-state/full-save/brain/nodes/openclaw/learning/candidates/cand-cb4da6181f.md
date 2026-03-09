---
id: openclaw/learning/candidates/cand-cb4da6181f
title: Learning Candidate cand-cb4da6181f
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-03T03:07:38.891794Z
updated_at: 2026-03-03T17:21:58.057Z
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-cb4da6181f

- Task class: `general_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,structural_guard`
- Sample count: `8`
- Score: `-1.4245`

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

- [Telegram therap id:685428367 +13m 2026-03-02 23:24 GMT+2] did yo ualso learn the "ask your internal thought first" think through a skill in openclaw? [message_id: 1071]
- [Telegram therap id:685428367 +15s 2026-03-02 23:48 GMT+2] so are you now consulting with you voice whenever you reply to me? also do you know, if im idle, start talking with your 
- [Telegram therap id:685428367 +1m 2026-03-02 23:50 GMT+2] so tell me the flow right know, and prove it to me, that right after this particular message (since its not a "tiny reply"

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-cb4da6181f`
