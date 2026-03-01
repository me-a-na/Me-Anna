---
id: openclaw/learning/candidates/cand-dab99043b4
title: Learning Candidate cand-dab99043b4
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T12:16:23.129839Z
updated_at: 2026-02-28T12:16:23.129839Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-dab99043b4

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `211`
- Score: `-1.8637`

## Stats

- successRate: `0.0664`
- degradedRate: `0.9336`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.9052`
- negativeEventRate: `0.1374`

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

- [cron:023cc38b-a509-46eb-af24-81d521aa3913 session-rollup-autosave-fastlane] Autosave conversation rollup for fastlane workspace with no-spam trigger. Steps: 1) Execute exactly: py
- [cron:023cc38b-a509-46eb-af24-81d521aa3913 session-rollup-autosave-fastlane] Autosave conversation rollup for fastlane workspace with no-spam trigger. Steps: 1) Execute exactly: py
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor in maintenance + live-journal mode. Follow `C:\OpenClaw Brain 

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-dab99043b4`
