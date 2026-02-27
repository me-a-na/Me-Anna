---
id: openclaw/ops/cron-supervisor-visibility-gap-delivery-none-2026-02-27
title: Cron supervisor visibility gap caused by delivery mode none
kind: Scratch
status: active
scope: project
tags: [openclaw, cron, observability, delivery]
created_at: 2026-02-27T14:48:20Z
updated_at: 2026-02-27T14:48:20Z
ttl_days: 30
promote_hint: true
confidence: 0.91
sources: [tool-output, user]
---

# Operational note

Observed in current fastlane supervisor job `ff23cfed-d4e6-45e0-89b1-36dbe01b41b7`:
- `sessionTarget` = `isolated`
- `delivery.mode` = `none`

Effect:
- Autonomous increments and commits continue.
- User receives little/no in-chat progress unless manually queried.
- Earlier runs also showed `cron delivery target is missing` in run history, increasing perceived invisibility.

Desired follow-up
- If user approves, switch delivery to announced target for this chat/channel so every run posts a concise status.
