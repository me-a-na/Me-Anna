---
id: openclaw/sqlite/sqlite-mirror-writes-disabled-2026-02-28
title: SQLite mirror JSON writes disabled after burn-in (explicit operator go)
kind: Scratch
status: active
scope: project
tags: [openclaw, sqlite, config, restart]
created_at: 2026-02-28T01:58:00Z
updated_at: 2026-02-28T01:58:00Z
confidence: 0.94
sources: [config, tool-output, user]
promote_hint: true
---

## Change

Applied explicit operator-approved config change in fastlane profile:

- File: `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
- Path: `plugins.entries.brain-autorecall.config.sqliteStateMirrorJsonWrites`
- Value changed: `true -> false`

Also enabled restart command access for Telegram operator control:
- `commands.restart = true`

## Runtime apply

Gateway restart executed by operator after staging changes.

## Post-change validation

- `openclaw.cmd --profile fastlane status --json` -> gateway reachable, Telegram configured
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts` -> PASS
- `python brain/tools/body_v1_hardening_report.py --workspace "C:\OpenClaw Brain FastLane\workspace"` -> PASS
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2` -> PASS after deterministic jitter classification update
