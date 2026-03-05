---
id: openclaw/body/headvoice-script-only-router-cutover-2026-03-05
title: Headvoice script-only router cutover (fastlane)
kind: Decision
status: active
scope: project
tags: [openclaw, headvoice, backvoice, scheduler, script-only, quota]
created_at: 2026-03-05T03:38:14Z
updated_at: 2026-03-05T03:38:14Z
ttl_days: 30
promote_hint: true
confidence: 0.92
sources: [user, tool-output]
---

# Headvoice script-only router cutover (fastlane)

## Decision

Cut over backvoice wake/dispatch from cron `agentTurn` orchestration to a script-only router path on Windows fastlane.

## Implemented state

- Added script-only router: `brain/tools/headvoice_direct_router.py`
  - runs `headvoice_dreamer_tick.py`
  - `noop` exits without LLM call
  - `query/unsolicited` dispatch uses direct session send to `dreamer-headvoice`, then finalize writes mailbox artifacts
- Added immediate main->backvoice helper: `brain/tools/headvoice_direct_query.py`
- Added Windows scheduled task manager: `brain/tools/headvoice-script-waker.ps1`
  - scheduled task `OpenClaw Headvoice Script Waker (fastlane)`
  - cadence set to 5 minutes
- Disabled old LLM cron controller:
  - `8240c226-f8da-4160-a189-9614fd22e786` (`headvoice-dreamer-distinct-context-controller`) = disabled

## Guardrails retained

- Backvoice remains PLAN-only (no execute authority)
- Execution clamp/audit remains active in finalize path
- D1 / D2 / autonomous body supervisor loops remain disabled for quota protection
