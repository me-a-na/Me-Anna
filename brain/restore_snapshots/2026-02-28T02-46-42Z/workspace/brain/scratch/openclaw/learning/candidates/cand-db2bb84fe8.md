---
id: openclaw/learning/candidates/cand-db2bb84fe8
title: Learning Candidate cand-db2bb84fe8
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T23:06:27.368754Z
updated_at: 2026-02-27T23:06:27.368754Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-db2bb84fe8

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `104`
- Score: `0.5852`

## Stats

- successRate: `0.7788`
- degradedRate: `0.2212`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.1442`
- negativeEventRate: `0.125`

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

- [Fri 2026-02-27 09:32 GMT+2] you told me what was done. ok. and what ws NOT done? [message_id: 02d7ccd6-9b1d-4bef-8076-51f4053a3088]
- Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. Do not infer or repeat old tasks from prior chats. If nothing needs attention, reply HEARTBEAT_OK.
- [Fri 2026-02-27 09:35 GMT+2] again. what was completed and what was not yet? where are we? are you alive yet? animation is done yet? post v1 expansion? [message_id: cc445e3b-a750-4

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-db2bb84fe8`
