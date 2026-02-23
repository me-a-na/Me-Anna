---
id: user/preferences/gateway-restart-safety
title: Avoid mid-task gateway restarts
kind: Preference
status: active
scope: user
tags: [openclaw, gateway, restart, safety]
updated_at: 2026-02-18T00:00:00Z
confidence: 0.99
links:
 - type: related
   to: openclaw/brain-autorecall
sources: [user]
---

# Avoid mid-task gateway restarts

User preference:

- Do not restart/stop/reconfigure gateway in the middle of an active task unless explicitly requested in the current turn.
- If a change will restart the gateway, warn first and get a clear go-ahead.
- After any restart, immediately verify gateway health and resume the task.
