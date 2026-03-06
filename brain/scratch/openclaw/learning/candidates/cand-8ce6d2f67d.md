---
id: openclaw/learning/candidates/cand-8ce6d2f67d
title: Learning Candidate cand-8ce6d2f67d
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-02T23:11:09.248112Z
updated_at: 2026-03-02T23:11:09.248112Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-8ce6d2f67d

- Task class: `general_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,structural_guard`
- Sample count: `7`
- Score: `-1.4257`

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

- System: [2026-03-02 11:49:53 GMT+2] Exec failed (calm-ott, code 1) :: Please enter the run as password for Ceausexu: System: [2026-03-02 11:59:02 GMT+2] Exec failed (salty-co, code
- [Telegram therap id:685428367 +13m 2026-03-02 23:24 GMT+2] did yo ualso learn the "ask your internal thought first" think through a skill in openclaw? [message_id: 1071]
- [Telegram therap id:685428367 +15s 2026-03-02 23:48 GMT+2] so are you now consulting with you voice whenever you reply to me? also do you know, if im idle, start talking with your 

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-8ce6d2f67d`
