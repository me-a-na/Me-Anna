---
id: openclaw/learning/candidates/cand-e6998aabb6
title: Learning Candidate cand-e6998aabb6
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T12:20:38.714455Z
updated_at: 2026-02-28T12:20:38.714455Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-e6998aabb6

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `44`
- Score: `0.6581`

## Stats

- successRate: `0.7727`
- degradedRate: `0.2273`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.1136`
- negativeEventRate: `0.1136`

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

- [Telegram therap id:685428367 +1h 2026-02-28 02:42 GMT+2] System/project context size shifts too much? Like what if there s a task that needs alot of context? [message_id: 116]
- Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. Do not infer or repeat old tasks from prior chats. If nothing needs attention, reply HEARTBEAT_OK.
- [Telegram therap id:685428367 +1m 2026-02-28 02:44 GMT+2] Explicit heavy tasks, this wpuld require another layer of deciding whats heavy what not [message_id: 118]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-e6998aabb6`
