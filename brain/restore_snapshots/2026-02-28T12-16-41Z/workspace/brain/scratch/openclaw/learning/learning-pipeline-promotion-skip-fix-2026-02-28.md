---
id: openclaw/learning/learning-pipeline-promotion-skip-fix-2026-02-28
title: Learning pipeline: skip promotion when gate passes with incumbent retained
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, pipeline, fix]
created_at: 2026-02-28T11:36:00Z
updated_at: 2026-02-28T11:36:00Z
confidence: 0.94
sources: [tool-output, code]
promote_hint: true
---

## Problem

Recurring learning done-done failures included an `a2z_pipeline` FAIL even when gate status was PASS, because `learning_pipeline.py --promote-if-pass` attempted promotion while gatekeeper had:
- `passedCandidates=0`
- `incumbentRetained=true`

Promotion then failed with: `candidate not gate-passed: <incumbent>`.

## Fix

Updated `brain/tools/learning_pipeline.py`:
- promotion now runs only when gatekeeper PASS and `passedCandidates>0`
- when gate is PASS but no new pass candidate exists, promotion is marked as skipped no-op
- output now includes `promotionSkipped=true` for this path

## Validation

Manual command:
`python brain/tools/learning_pipeline.py --workspace "C:\OpenClaw Brain FastLane\workspace" --max-runs 300 --min-traces 6 --min-samples 6 --promote-if-pass --reason "manual-test-promotion-skip"`

Result: PASS
- `gateOk: true`
- `promotionRan: false`
- `promotionSkipped: true`

Done-done pipeline still FAILs on router shadow coverage gate (separate issue), but `a2z_pipeline` now passes correctly.
