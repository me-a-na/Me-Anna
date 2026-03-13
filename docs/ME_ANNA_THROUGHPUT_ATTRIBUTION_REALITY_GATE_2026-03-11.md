# ME-ANNA Throughput Attribution Reality Gate 2026-03-11

_Date: 2026-03-11_

## Decision
- Result: `PASS`
- Scope: read-only throughput attribution refresh on the current live floor.
- Stop-at boundary:
  - no runtime/config/provider/hardware/backvoice-mode/delivery changes
  - no new soak run
  - no blocked operator message send

## Proof Surface
- Fresh controller reads both passed and stayed aligned:
  - `python brain/tools/me_anna_ctl.py status` -> `PASS`
  - `python brain/tools/me_anna_ctl.py recover` -> `PASS`
- Agreement that remained stable across both reads:
  - active root:
    - `Which 2-3 bounded runtime or compute constraints best explain the current background saturation and repair-cadence bottleneck?`
  - bounded next action:
    - `Research 2-3 bounded compute/runtime bottleneck options, compare tradeoffs, and stop before any runtime or hardware change.`
- Latest sustained-runtime signoff remained green:
  - soak checkpoint:
    - [me_anna_soak_latest.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_latest.json)
    - `phase = final`
    - `updatedAt = 2026-03-11T17:45:24.5390325Z`
    - `stageCount = 10`
    - no stage returned `FAIL`
  - canonical closeout:
    - [control-post-soak-closeout-20260311-174534.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/control-post-soak-closeout-20260311-174534.json)
    - `status = PASS`
    - `generatedAt = 2026-03-11T17:45:34.054868+00:00`

## Live Guardrails Confirmed
- `maxConcurrent = 4`
- `subagents.maxConcurrent = 4`
- `memorySearch.extraPaths = ["brain/nodes"]`
- `graphEnabled = true`
- `graphHops = 2`
- `graphMaxNodes = 24`
- `continuitySqliteReadCanaryPercent = 100`
- `autoTuneCanaryPercent = 100`

## Ranked Causality Matrix
1. `concurrency_and_fanout_pressure`
   - Confidence: `high`
   - Why it stays first:
     - direct controller evidence still names `background_pool_saturation`
     - the live stack still allows `4` main workers plus `4` subagents under long `21600s` timeouts
     - the host snapshot still shows a broad active `node` / `Codex` / `python` / `powershell` process set rather than one isolated hot worker

2. `autorecall_graph_retrieval_overhead`
   - Confidence: `medium-high`
   - Why it stays second:
     - live recall breadth is still active on `brain/nodes`
     - SQLite read canary and auto-tune are both still `100%`
     - graph traversal remains enabled at `2` hops / `24` max nodes
     - earlier `brain/scratch` recall-path assumptions are no longer true, so this hotspot is narrower than the older packet claimed, not gone

3. `maintenance_recompression_pressure`
   - Confidence: `medium-high`
   - Why it stays third:
     - the current bottleneck signature still includes `continuity_memory_lag`, `blocked_wrapper_recurrence`, and `long_lived_blocker_window`
     - the selected auto-safe stack still includes `awareness_recompression`, `wrapper_cleanup_priority_refresh`, `continuity_memory_refresh`, and `wrapper_residue_collapse`
     - repair bias, wrapper-cleanup priority, and continuity-memory pressure are all still pinned high on the live floor

## Why Others Wait
- `provider outage / hard model failure`
  - Not promoted. Current controller truth still frames the root as local `background_pool_saturation`, not an outage-led provider incident.
- `hardware purchase first`
  - Not promoted. The host snapshot still showed about `21.04 GB` free physical memory, and the current cognition path remains provider-hosted, so buying hardware first is still too indirect.
- `new sensing expansion`
  - Not promoted. The current live floor and soak ordering still place grounded-sensor work behind `hardware_compute_dependency_research`.

## Local Host Snapshot
- Captured at `2026-03-11T18:15:35.2390148Z`
- CPU sample: `32.8%`
- visible memory: `47.95 GB`
- free physical memory: `21.04 GB`
- highest visible runtime-facing processes:
  - `node` `pid=212172`: about `1556 MB` working set / `3064 MB` private memory
  - `Codex` desktop process: about `745 MB` working set / `988 MB` private memory
  - long-lived `python` helper: about `210 MB` working set / `214 MB` private memory
- live SQLite surfaces:
  - `workspace/brain/_state/brain.db` -> `49.18 MB`, last write `2026-03-11T18:05:29.7461614Z`
  - `C:\Users\Ceausexu\.openclaw-fastlane\memory\main.sqlite` -> `78.52 MB`, last write `2026-03-11T17:45:26.4952523Z`
  - `C:\Users\Ceausexu\.openclaw-fastlane\memory\backvoice.sqlite` -> `45.3 MB`, last write `2026-03-09T18:53:54.0960459Z`

## No-Risk Follow-Up Queue
1. Repeat the controller snapshot matrix across fresh turns and heartbeat turns.
2. Repeat the process/SQLite census at matched intervals to see whether saturation changes correlate with the resident process set or write cadence.
3. If read-only evidence is still ambiguous, prepare one later log-only telemetry tranche around autorecall and maintenance timing.

## Sources
- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py)
- [me_anna_soak_latest.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_latest.json)
- [control-post-soak-closeout-20260311-174534.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/control-post-soak-closeout-20260311-174534.json)
- [openclaw.json](/C:/Users/Ceausexu/.openclaw-fastlane/openclaw.json)
- PowerShell `Get-Counter '\Processor(_Total)\% Processor Time'`
- PowerShell `Get-Process | Where-Object { $_.ProcessName -match 'python|pwsh|powershell|openclaw|codex|node' }`
- PowerShell `Get-Item` on the live SQLite files
