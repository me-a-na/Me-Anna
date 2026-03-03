---
id: user/preferences/telegram-default-mirror-forever-685428367-2026-03-03
title: Default outbound mirror requested for Telegram DM 685428367
kind: Preference
status: active
scope: user
tags: [preference, telegram, mirror, routing]
created_at: 2026-03-03T12:05:25Z
updated_at: 2026-03-03T12:05:25Z
ttl_days: 30
promote_hint: true
confidence: 0.91
sources: [user, session-summary]
---

# Preference

User requested default outbound Telegram mirroring for future assistant messages ("FOREVER"), with destination lock to Telegram DM `685428367`.

## Required safeguards before activation

- Dedupe/loop guard (avoid mirrored self-feedback and double-send).
- Explicit kill-switch config flag.
- Validate behavior after controlled gateway restart.

## State

Requested and planned; implementation/activation pending final patch + runtime verification.