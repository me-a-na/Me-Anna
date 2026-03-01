---
id: openclaw/learning/candidates/cand-d23f152d2a
title: Learning Candidate cand-d23f152d2a
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T09:07:27.217731Z
updated_at: 2026-02-28T09:07:27.217731Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-d23f152d2a

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `57`
- Score: `-0.6748`

## Stats

- successRate: `0.386`
- degradedRate: `0.614`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.5263`
- negativeEventRate: `0.1228`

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
- [Fri 2026-02-27 23:26 GMT+2] "Default-to-fastpath, fallback-to-deliberation If confidence high + preconditions match → fast path. Else deep reasoning path." do you think for a smar
- [Fri 2026-02-27 23:28 GMT+2] what would done-done mean, do we already have a plan for it ? [message_id: 09eb4dd6-bb76-4250-869f-fbd6788f4b58]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-d23f152d2a`
