---
id: openclaw/learning/candidates/cand-54987ec6ea
title: Learning Candidate cand-54987ec6ea
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-03T03:07:38.888524Z
updated_at: 2026-03-03T03:07:38.888524Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-54987ec6ea

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `71`
- Score: `0.291`

## Stats

- successRate: `0.6197`
- degradedRate: `0.3803`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.3803`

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
- System: [2026-03-02 15:06:54 GMT+2] Exec completed (fresh-sl, code 0) :: {"language": "en", "language_probability": 0.7133994698524475, "duration": 2.5335, "text": "Do it. Also, wh
- Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. Do not infer or repeat old tasks from prior chats. If nothing needs attention, reply HEARTBEAT_OK.

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-54987ec6ea`
