---
id: openclaw/learning/candidates/cand-ec507b2bbe
title: Learning Candidate cand-ec507b2bbe
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-01T09:07:25.561646Z
updated_at: 2026-03-01T09:07:25.561646Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-ec507b2bbe

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `70`
- Score: `0.867`

## Stats

- successRate: `0.8286`
- degradedRate: `0.1714`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.1714`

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
- Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. Do not infer or repeat old tasks from prior chats. If nothing needs attention, reply HEARTBEAT_OK.
- [Telegram therap id:685428367 +22s 2026-03-01 00:10 GMT+2] where are "Where you build the prompt (system + project directives) for each lane Where tool availability is decided (per

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-ec507b2bbe`
