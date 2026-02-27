---
id: openclaw/autonomy/phase-c-c3-window-start-2026-02-27
title: "Phase-C C3 unattended validation window started (6h)"
kind: Fact
status: active
scope: project
tags: [openclaw, autonomy, phase-c, c3, window]
created_at: 2026-02-27T19:22:00Z
updated_at: 2026-02-27T19:22:00Z
ttl_days: 14
promote_hint: true
confidence: 0.88
sources: [brain/tools/start_body_v1_stability_window.ps1, tool-output, cron]
---

# Phase-C C3 Window Start (2026-02-27)

## Window activation

Command:

`powershell -NoProfile -ExecutionPolicy Bypass -File brain/tools/start_body_v1_stability_window.ps1 -Workspace "C:\OpenClaw Brain FastLane\workspace" -DurationHours 6`

Result file:
- `brain/_state/body/body-v1-stability-window-active.json`

Window state:
- `status=active`
- `startedAt=2026-02-27T19:06:17.4889703Z`
- `endsAt=2026-02-28T01:06:17.4889703Z`
- body loop reused (no new loop start):
  - `pid=159448`
  - `startedNewLoop=false`

## Closeout automation

Cron closeout job scheduled:
- `jobId=5ccadc3a-e433-46d3-9fb0-deafd001327d`
- run at: `2026-02-28T01:12:00Z`
- mode: isolated `agentTurn` + announce
- task: execute C3 closeout checks, write digest note, and mark C3 complete only on all-green PASS.
