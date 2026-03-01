---
id: openclaw/learning/candidates/cand-9bf227eedf
title: Learning Candidate cand-9bf227eedf
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T21:09:08.800617Z
updated_at: 2026-02-27T21:09:08.800617Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-9bf227eedf

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `117`
- Score: `0.4524`

## Stats

- successRate: `0.7436`
- degradedRate: `0.2564`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.1795`
- negativeEventRate: `0.1368`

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
- [Fri 2026-02-27 08:39 GMT+2] 8414465796:AAEV-DAFvbNeHyXZ1Q4UHc95o5nV6z_GXnM this is your telegram token for the bot. connect there and talk to me there [message_id: b9fce089-00a3-4
- Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. Do not infer or repeat old tasks from prior chats. If nothing needs attention, reply HEARTBEAT_OK.

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-9bf227eedf`
