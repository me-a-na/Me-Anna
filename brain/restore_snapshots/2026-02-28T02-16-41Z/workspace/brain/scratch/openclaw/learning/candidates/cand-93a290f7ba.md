---
id: openclaw/learning/candidates/cand-93a290f7ba
title: Learning Candidate cand-93a290f7ba
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T21:45:02.958580Z
updated_at: 2026-02-27T21:45:02.958580Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-93a290f7ba

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `31`
- Score: `-1.2997`

## Stats

- successRate: `0.0968`
- degradedRate: `0.9032`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0968`
- negativeEventRate: `0.871`

## Preconditions

- taskClass == scheduler_ops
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

- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor. Highest-priority objective is user goal: tighter body/awarene
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor. Highest-priority objective is user goal: tighter body/awarene
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor. Follow `C:\OpenClaw Brain FastLane\workspace\checklist.md` as

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-93a290f7ba`
