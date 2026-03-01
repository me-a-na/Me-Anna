---
id: openclaw/learning/candidates/cand-d3c2139bbe
title: Learning Candidate cand-d3c2139bbe
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T22:26:34.581847Z
updated_at: 2026-02-27T22:26:34.581847Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-d3c2139bbe

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `39`
- Score: `-0.9697`

## Stats

- successRate: `0.2051`
- degradedRate: `0.7949`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0769`
- negativeEventRate: `0.7692`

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

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-d3c2139bbe`
