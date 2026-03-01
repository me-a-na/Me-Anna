---
id: openclaw/learning/candidates/cand-ab68747ad4
title: Learning Candidate cand-ab68747ad4
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T22:26:34.580416Z
updated_at: 2026-02-27T22:26:34.580416Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-ab68747ad4

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `115`
- Score: `0.4433`

## Stats

- successRate: `0.7478`
- degradedRate: `0.2522`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.1913`
- negativeEventRate: `0.1304`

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
- System: [2026-02-27 08:55:13 GMT+2] Exec failed (fast-clo, code 1) :: 5Z", "nextWakeScheduledAt": "2026-02-27T07:02:21Z", "wakeToPlanSelectMs": 0, "planSelectToToolFinishMs": 0, "t
- [Fri 2026-02-27 09:05 GMT+2] so this supervisor, if it seens an action currently taking place, does it stop or pile up shit? [message_id: 86e23b0e-9285-4dce-8658-546b36773e77]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-ab68747ad4`
