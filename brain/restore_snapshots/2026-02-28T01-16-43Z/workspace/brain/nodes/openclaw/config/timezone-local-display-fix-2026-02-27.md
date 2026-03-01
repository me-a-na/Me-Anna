---
id: openclaw/config/timezone-local-display-fix-2026-02-27
title: Local-time display fix applied (Europe/Bucharest)
kind: Decision
status: active
scope: project
tags: [openclaw, config, timezone, timestamps]
created_at: 2026-02-27T01:44:59Z
updated_at: 2026-02-27T01:46:54.719Z
confidence: 0.9
sources: [user, tool-verification]
---

# Local-time display fix (UTC+2 user)

Applied direct config-file updates in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`:

- `agents.defaults.userTimezone = "Europe/Bucharest"`
- `agents.defaults.envelopeTimezone = "Europe/Bucharest"`
- `agents.defaults.timeFormat = "24"`
- `agents.defaults.envelopeTimestamp = "on"`
- `agents.defaults.envelopeElapsed = "on"`

Backup created:
- `openclaw.json.backup-tz-20260227-014459`

Intent: user-facing agent timestamps should align with operator local time and avoid UTC offset confusion.
