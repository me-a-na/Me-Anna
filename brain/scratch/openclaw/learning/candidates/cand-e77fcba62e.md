---
id: openclaw/learning/candidates/cand-e77fcba62e
title: Learning Candidate cand-e77fcba62e
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-03T03:07:38.890697Z
updated_at: 2026-03-03T03:07:38.890697Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-e77fcba62e

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `22`
- Score: `-0.9168`

## Stats

- successRate: `0.1818`
- degradedRate: `0.8182`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.8182`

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

- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor in maintenance + live-journal mode. Follow `C:\OpenClaw Brain 
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor in maintenance + live-journal mode. Follow `C:\OpenClaw Brain 
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor in maintenance + live-journal mode. Follow `C:\OpenClaw Brain 

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-e77fcba62e`
