---
id: openclaw/learning/candidates/cand-c5800ebea6
title: Learning Candidate cand-c5800ebea6
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-01T21:07:26.732885Z
updated_at: 2026-03-01T21:07:26.732885Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-c5800ebea6

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `43`
- Score: `0.8274`

## Stats

- successRate: `0.814`
- degradedRate: `0.186`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.186`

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

- Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. Do not infer or repeat old tasks from prior chats. If nothing needs attention, reply HEARTBEAT_OK.
- [Sun 2026-03-01 13:04 GMT+2] push [message_id: 3baebf52-7a42-455d-823c-ae55784b97c3]
- Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. Do not infer or repeat old tasks from prior chats. If nothing needs attention, reply HEARTBEAT_OK.

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-c5800ebea6`
