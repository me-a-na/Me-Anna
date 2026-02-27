---
id: openclaw/body/body-output-local-companion-timestamps-2026-02-27
title: Body check output now includes local companion timestamps
kind: Decision
status: active
scope: project
tags: [openclaw, body, timezone, utc, local-time]
created_at: 2026-02-27T02:03:00Z
updated_at: 2026-02-27T02:03:00Z
ttl_days: 30
promote_hint: true
confidence: 0.91
sources: [user, tool-verification]
---

# Decision

Keep canonical UTC fields (`...Z`) for machine-safe consistency, but add local companion fields (`...Local`) for operator readability.

Default display timezone for companion fields is `Europe/Bucharest` with optional override via `BODY_OUTPUT_TIMEZONE`.
