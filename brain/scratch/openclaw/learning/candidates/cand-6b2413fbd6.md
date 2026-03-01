---
id: openclaw/learning/candidates/cand-6b2413fbd6
title: Learning Candidate cand-6b2413fbd6
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T01:06:26.390035Z
updated_at: 2026-02-28T01:06:26.390035Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-6b2413fbd6

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `74`
- Score: `-0.5076`

## Stats

- successRate: `0.3649`
- degradedRate: `0.6351`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0676`
- negativeEventRate: `0.6081`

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

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-6b2413fbd6`
