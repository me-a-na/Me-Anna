---
id: openclaw/autonomy/cognitive-d2-compare-window-start-2026-02-28
title: Cognitive D2 advisory-vs-baseline comparison window started
kind: Scratch
status: active
scope: project
tags: [openclaw, autonomy, cognitive-loop, d2, comparison]
created_at: 2026-02-28T13:23:00Z
updated_at: 2026-02-28T13:23:00Z
confidence: 0.93
sources: [tool-output, code]
promote_hint: true
---

## Summary

Started the D2 follow-up bounded comparison window to evaluate advisory proposal quality trend vs baseline.

## Changes

- Added tool: `brain/tools/cognitive_d2_compare_tick.py`
  - writes `brain/_state/body/cognitive-d2-compare.jsonl`
  - writes `brain/_state/body/cognitive-d2-compare-state.json`
  - writes `brain/_state/body/cognitive-d2-compare-latest.md`
  - advisory-only; no mutation authority changes

- Added cron job:
  - id: `eb17d2bf-290d-4ddb-8e31-a5a39726e419`
  - name: `cognitive-d2-advisory-compare-window`
  - cadence: every 30 minutes

## Current window state

- Baseline captured at `2026-02-28T13:21:59Z`
- Sample count: `2 / 24`
- Current delta status: `neutral`
- Safety preserved: `mutationAllowance=none`, `authority=advisory_only`
