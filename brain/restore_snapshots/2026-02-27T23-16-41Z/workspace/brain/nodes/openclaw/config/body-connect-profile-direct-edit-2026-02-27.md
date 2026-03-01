---
id: openclaw/config/body-connect-profile-direct-edit-2026-02-27
title: OpenClaw body-connect profile pinned via direct openclaw.json edit
kind: Decision
status: active
scope: project
tags: [openclaw, config, heartbeat, memory, brain-autorecall, me-anna]
created_at: 2026-02-27T00:53:52Z
updated_at: 2026-02-27T00:56:01.151Z
confidence: 0.86
sources: [user, tool-verification]
---

# Direct config file edit applied (no restart yet)

Per operator request, edited config file directly without gateway restart:

- `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
- backup created: `openclaw.json.backup-20260227-005022`

## Pinned values

- `agents.defaults.heartbeat`:
  - `every = "30m"`
  - `target = "none"`
  - `session = "heartbeat-monitor"`
- `agents.defaults.memorySearch.extraPaths` includes:
  - `brain/nodes`
  - `brain/scratch`
- `plugins.entries.brain-autorecall.enabled = true`
- `plugins.entries.brain-autorecall.config` pinned:
  - continuity sqlite canary + fallback guard keys
  - `runLogEnabled = true`
  - `autoTuneEnabled = true`
  - `autoTuneCanaryPercent = 100`
  - `autoTuneShadowToCanaryRuns = 300`
  - `autoTuneCanaryToActiveRuns = 300`
  - `graphEnabled = true`
  - `graphHops = 2`
  - `graphMaxNodes = 24`
  - `blockGatewayLifecycleUnlessExplicit = true`

Changes are persisted on disk and become active after restart/reload.
