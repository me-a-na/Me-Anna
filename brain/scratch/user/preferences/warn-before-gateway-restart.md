---
id: user/preferences/warn-before-gateway-restart
title: Warn before gateway restart-causing config changes
kind: Scratch
status: active
scope: user
tags: [preference, gateway, restart, safety]
created_at: 2026-02-17T22:13:31Z
updated_at: 2026-02-18T16:32:00Z
ttl_days: 30
promote_hint: true
confidence: 0.97
sources: [user]
---

# Warn before gateway restart-causing config changes

User expects explicit warning before any config action that restarts gateway.

Rule:
- Before `config.patch`/`config.apply`, state that gateway will restart briefly and get confirmation when timing matters.
- After restart, immediately verify service/channel health and report back.

Reinforced on 2026-02-18 after a timeout config change caused another restart cut-off mid-flow.
