---
id: openclaw/ops/soak-disabled-and-heartbeat-popup-2026-02-27
title: Soak disabled during animation implementation; popup source identified as gateway heartbeat polling
kind: Decision
status: active
scope: general
tags: [openclaw, body, soak, heartbeat, popup, decision]
created_at: 2026-02-26T22:26:00Z
updated_at: 2026-02-26T22:30:49.710Z
confidence: 0.9
sources: [user, tool-verification]
---

# Soak disabled and popup source memo (2026-02-27)

User decision and actions:
- Disable/stop active soak during animation implementation.
- Keep scheduled soak disabled until explicit re-enable.

Verified actions in fastlane workspace:
- `brain/_state/soak/sqlite-soak-latest.json` moved to `state: aborted` with manual abort marker.
- Active soak runner process stopped.
- `future_plans.plan_id='soak_window'` set to `status='paused'`.

Popup root cause check:
- Automatic messages with `Read HEARTBEAT.md ...` are driven by OpenClaw gateway heartbeat polling, not body soak execution.
- `openclaw.cmd --profile fastlane status --json` shows heartbeat enabled for agent `main` every `30m`.

Time-offset note:
- Perceived "2 hours backwards" is from mixed UTC/log timestamps vs local Europe/Bucharest display, not gateway clock drift.
