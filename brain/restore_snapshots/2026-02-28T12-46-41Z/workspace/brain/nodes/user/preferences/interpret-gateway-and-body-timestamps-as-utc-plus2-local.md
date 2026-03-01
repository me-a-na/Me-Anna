---
id: user/preferences/interpret-gateway-and-body-timestamps-as-utc-plus2-local
title: Interpret gateway/body timestamps as UTC; user local time is UTC+2
kind: Preference
status: active
scope: user
tags: [preference, timezone, gateway, body, logs]
created_at: 2026-02-27T01:38:27Z
updated_at: 2026-02-27T01:39:07.095Z
confidence: 0.93
sources: [user]
---

# Interpret gateway/body timestamps as UTC; user local time is UTC+2

User reminder:
- Gateway/control logs appear 2 hours earlier than user wall-clock.
- Body watch timestamps with trailing `Z` are UTC.

Operational rule:
- When reporting times from gateway/body, also present local equivalent (+2h) to avoid confusion.
