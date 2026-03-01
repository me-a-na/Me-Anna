---
id: openclaw/learning/candidates/cand-a2708acdb4
title: Learning Candidate cand-a2708acdb4
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T22:29:01.928350Z
updated_at: 2026-02-27T22:29:01.928350Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-a2708acdb4

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `114`
- Score: `0.4354`

## Stats

- successRate: `0.7456`
- degradedRate: `0.2544`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.193`
- negativeEventRate: `0.1316`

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

- System: [2026-02-27 08:55:13 GMT+2] Exec failed (fast-clo, code 1) :: 5Z", "nextWakeScheduledAt": "2026-02-27T07:02:21Z", "wakeToPlanSelectMs": 0, "planSelectToToolFinishMs": 0, "t
- [Fri 2026-02-27 09:05 GMT+2] so this supervisor, if it seens an action currently taking place, does it stop or pile up shit? [message_id: 86e23b0e-9285-4dce-8658-546b36773e77]
- [Fri 2026-02-27 09:07 GMT+2] "optional stale-lock timeout (e.g., 90 min) so it can recover if a run hangs" stale lock? what if the action takes way more, hours? [message_id: 776dbb

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-a2708acdb4`
