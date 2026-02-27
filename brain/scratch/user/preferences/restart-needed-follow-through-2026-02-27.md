---
id: user/preferences/restart-needed-follow-through-2026-02-27
title: Track restart-needed items explicitly; auto-restart when safe
type: note
kind: Preference
status: active
scope: user
tags: [preference, restart, operations, reliability]
created_at: 2026-02-27T06:31:30Z
updated_at: 2026-02-27T06:31:30Z
ttl_days: 90
promote_hint: true
confidence: 0.95
sources: [user]
---

# Preference

User wants restart-required changes to never be silently omitted.

Required behavior:
- If restart is safe and non-disruptive, perform it automatically.
- If restart is not safe now, keep it explicitly flagged and remind regularly until applied.
- Confirm when a restart has actually been applied and whether the new behavior is live.
