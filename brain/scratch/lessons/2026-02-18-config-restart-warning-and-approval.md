---
id: lessons/2026-02-18-config-restart-warning-and-approval
title: Warn before config patch/restart and avoid surprise gateway interruption
kind: Scratch
status: active
scope: general
tags: [lesson, gateway, restart, config, communication]
created_at: 2026-02-17T22:05:00Z
updated_at: 2026-02-17T22:05:00Z
ttl_days: 30
promote_hint: true
confidence: 0.97
sources: [user]
---

# Warn before config patch/restart and avoid surprise interruption

User explicitly flagged this mistake:
- Applying config changes can restart the gateway and feel like an unexpected shutdown.

Rule to follow:
1. Before `gateway.config.patch` / `config.apply`, explicitly warn: "this will restart gateway for a few seconds".
2. Ask for a clear go-ahead if timing matters.
3. After restart, immediately confirm service/channel health.
4. If user restarts manually, acknowledge and continue without excuses.
