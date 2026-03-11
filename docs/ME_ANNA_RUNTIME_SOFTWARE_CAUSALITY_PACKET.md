# ME-ANNA Runtime/Software Causality Packet

_Date: 2026-03-11_

## Summary
- Decision: throughput still holds as the active technical root.
- Scope: local runtime/software causality only.
- Stop-at boundary: no live runtime, provider, hardware, procurement, backvoice-mode, or delivery-authority change in this packet.
- Named hotspots: `3`
  1. concurrency and fan-out pressure in the current fastlane stack
  2. always-on autorecall / graph / scratch-scan work on the live path
  3. always-due maintenance / recompression pressure under the long-lived blocker window

## Evidence Base
### Live controller/runtime truth
- `me_anna_ctl.py status` still exposes the active root as:
  - `Which 2-3 bounded runtime or compute constraints best explain the current background saturation and repair-cadence bottleneck?`
- `bodySignals.poolPressure = ["background"]`
- `bodySignals.blockedWrapperRecurrence = 2`
- `sensorPressure.topActive[0] = background_pool_saturation`
  - `evidenceStatus = direct_evidence`
  - summary: background execution pool is saturated
- `maintenanceState.bottleneckSignature = runtime_throughput_constraint|continuity_memory_lag|blocked_wrapper_recurrence|long_lived_blocker_window`
- `maintenanceState.selectedAutoSafeClasses` currently includes:
  - `awareness_recompression`
  - `wrapper_cleanup_priority_refresh`
  - `continuity_memory_refresh`
  - `wrapper_residue_collapse`
- `selfTopologySummary` still shows:
  - active main/body/gateway/controller organs
  - Codex backvoice external
  - OpenClaw backvoice suspended
  - throughput-first evolution need still dominant

### Live fastlane shape
From `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`:
- `agents.defaults.maxConcurrent = 4`
- `agents.defaults.subagents.maxConcurrent = 8`
- `agents.defaults.timeoutSeconds = 21600`
- `agents.defaults.memorySearch.extraPaths = ["brain/nodes", "brain/scratch"]`
- `plugins.entries["brain-autorecall"].config` shows:
  - `continuitySqliteReadCanaryEnabled = true`
  - `continuitySqliteReadCanaryPercent = 100`
  - `autoTuneEnabled = true`
  - `autoTuneCanaryPercent = 100`
  - `graphEnabled = true`
  - `graphHops = 2`
  - `graphMaxNodes = 24`
  - `telegramMirrorEnabled = true`

### Existing soak/signoff surfaces
- `brain/tools/me_anna_soak_xhigh.ps1` already records:
  - `activeRoot`
  - `bodySignals`
  - `sensorPressure`
  - `digestSummary`
  - `evolutionDigest`
  - `maintenanceState`
- `brain/tools/control_post_soak_closeout.py` is already the canonical closeout gate for post-soak controller checks.

## Hotspot 1: Concurrency and Fan-Out Pressure
- Class: `runtime orchestration contention`
- Why it is causal:
  - the live runtime is already reporting direct `background_pool_saturation`
  - the fastlane stack is allowed to run `4` concurrent main tasks and `8` concurrent subagents
  - the default timeout is long enough (`21600s`) that slow or stuck background work can accumulate rather than churn out quickly
- Why it likely matters more than hardware first:
  - the current cognition path is still provider-hosted, so local orchestration pressure can dominate before raw local compute becomes the first limiter
- Confidence: `high`

## Hotspot 2: Always-On Autorecall / Graph / Scratch-Scan Load
- Class: `memory retrieval breadth and per-turn canary overhead`
- Why it is causal:
  - memory search always expands into both `brain/nodes` and `brain/scratch`
  - SQLite canary reads are still forced to `100%`
  - auto-tune is still forced to `100%`
  - graph expansion is still enabled with `2` hops and `24` max nodes
  - Telegram mirroring is also enabled inside the same plugin path
- Why this is not just background theory:
  - this work sits directly on the same runtime path as awareness, continuity, and recall quality
  - the controller is already showing memory lag and bounded repair pressure alongside throughput saturation
- Confidence: `high`

## Hotspot 3: Always-Due Maintenance / Recompression Pressure
- Class: `controller maintenance load under persistent blocker age`
- Why it is causal:
  - maintenance is still due
  - the selected auto-safe maintenance stack is non-trivial and multi-part
  - the same bottleneck signature keeps continuity-memory lag, wrapper recurrence, and long blocker age active at once
  - `behaviorModifiers` already pin repair bias to `1.0`, wrapper cleanup priority to `1.0`, and continuity-memory pressure to `1.0`
- Interpretation:
  - the system is not only carrying workload; it is carrying recurring self-maintenance because the blocker has stayed alive long enough to keep recompression and cleanup pressure active
- Confidence: `medium-high`

## Ordered Causality Ranking
1. **Concurrency and fan-out pressure**
   - strongest direct runtime fit to `background_pool_saturation`
2. **Autorecall / graph / scratch-scan load**
   - strongest likely multiplicative source of per-turn background work
3. **Always-due maintenance / recompression pressure**
   - strongest reinforcing pressure that keeps repair cadence heavy once the bottleneck is already present

## Rejected as Top Local Hotspots
- `provider outage or hard model failure`
  - not supported by the current controller floor; this remains a secondary comparison class, not the best local explanation
- `hardware purchase first`
  - still too indirect for the current remote-model stack and not reversible enough to be the first bounded move

## No-Risk Follow-Up Experiment Plan
- Goal: isolate the three named hotspots without changing live behavior.
- Experiment 1: `orchestration attribution`
  - capture repeated snapshots of `status` focusing on `bodySignals`, `sensorPressure`, `maintenanceState`, and `idleDeliberation`
  - correlate saturation against pending queue state and active controller pressure only
- Experiment 2: `autorecall overhead attribution`
  - instrument log-only timing around autorecall/memory-search/graph work on real turns and heartbeat-monitor turns
  - do not change plugin settings yet
- Experiment 3: `maintenance load attribution`
  - compare maintenance-selected classes and body-budget pressure across fresh turns, heartbeat turns, and post-soak closeout output
  - do not disable any maintenance class yet

## Acceptance
- Exactly `3` local hotspots are named.
- Each hotspot is tied to direct local evidence.
- The follow-up experiment plan remains no-risk and research-only.
- The next gate after this packet should be the soak reality gate, not an immediate runtime change.

## Sources
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py status`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py recover`
- `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_soak_xhigh.ps1`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\control_post_soak_closeout.py`
