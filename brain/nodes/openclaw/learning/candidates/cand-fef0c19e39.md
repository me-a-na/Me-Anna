---
id: openclaw/learning/candidates/cand-fef0c19e39
title: Learning Candidate cand-fef0c19e39
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-03T09:07:36.357135Z
updated_at: 2026-03-03T18:35:51.138Z
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-fef0c19e39

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `36`
- Score: `0.4981`

## Stats

- successRate: `0.6944`
- degradedRate: `0.3056`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.3056`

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

- [Tue 2026-03-03 01:23 GMT+2] you here? [message_id: fe7cc90e-3702-47a3-b340-31cc43cb4686]
- [Telegram therap id:685428367 +1m 2026-03-03 01:34 GMT+2] "Not the direct cause of this specific miss. The immediate issue is the restart-resume success criterion being too permiss
- Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. Do not infer or repeat old tasks from prior chats. If nothing needs attention, reply HEARTBEAT_OK.

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-fef0c19e39`
