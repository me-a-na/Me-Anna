---
id: user/preferences/cron-default-thinking-not-xhigh-except-main-backvoice-2026-03-05
title: Preference: New automation should default to non-xhigh; keep xhigh for main and backvoice
kind: Preference
status: active
scope: user
tags: [preference, cron, thinking, backvoice, quota]
created_at: 2026-03-05T03:44:56Z
updated_at: 2026-03-05T03:44:56Z
ttl_days: 45
promote_hint: true
confidence: 0.96
sources: [user]
---

# Preference: New automation should default to non-xhigh; keep xhigh for main and backvoice

User preference:
- Any cron/automation created from now on should use default (non-xhigh) thinking.
- Keep `/t xhigh` only for:
  1) main session
  2) backvoice (`dreamer-headvoice`) session
