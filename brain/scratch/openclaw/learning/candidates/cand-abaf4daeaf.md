---
id: openclaw/learning/candidates/cand-abaf4daeaf
title: Learning Candidate cand-abaf4daeaf
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-01T09:07:25.562629Z
updated_at: 2026-03-01T09:07:25.562629Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-abaf4daeaf

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `99`
- Score: `0.366`

## Stats

- successRate: `0.6465`
- degradedRate: `0.3535`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.3535`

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
- [cron:eb17d2bf-290d-4ddb-8e31-a5a39726e419 cognitive-d2-advisory-compare-window] Run D2 advisory comparison tick (advisory-only bounded window). Steps: 1) Execute: python "C:\OpenC
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor in maintenance + live-journal mode. Follow `C:\OpenClaw Brain 

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-abaf4daeaf`
