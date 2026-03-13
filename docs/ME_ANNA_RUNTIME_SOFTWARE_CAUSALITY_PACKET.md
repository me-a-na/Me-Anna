# ME-ANNA Runtime/Software Causality Packet

_Date: 2026-03-11_

## Summary
- Decision: throughput still holds as the active technical root.
- Scope of this refresh: read-only attribution under the current live floor.
- Scope: local runtime/software causality only.
- Stop-at boundary: no live runtime, provider, hardware, procurement, backvoice-mode, or delivery-authority change in this packet.
- Named hotspots: `3`
  1. concurrency and fan-out pressure in the current fastlane stack
  2. always-on autorecall / graph / per-turn retrieval work on the live path
  3. always-due maintenance / recompression pressure under the long-lived blocker window

## Evidence Base
### Live controller/runtime truth
- fresh `me_anna_ctl.py status` and `recover` both returned `PASS` on `2026-03-11` and still agree on:
  - `Which 2-3 bounded runtime or compute constraints best explain the current background saturation and repair-cadence bottleneck?`
- latest verified next action:
  - `Preserve the accepted 4/4 + graph 2/24 + canary 100/100 floor, treat concurrency_stepdown_4_to_2, retrieval_breadth_cut, and sqlite_canary_sampling_cut as executed historical evidence, and stop before any fourth live runtime cut or restart in this tranche; the next roadmap tranche is the controller-owned self-evolution constitution.`
- latest completed soak checkpoint at `brain/_state/me_anna_soak_latest.json` still shows:
  - `bodySignals.poolPressure = ["background", "urgentGuardian"]`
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
- `agents.defaults.subagents.maxConcurrent = 4`
- `agents.defaults.timeoutSeconds = 21600`
- `agents.defaults.memorySearch.extraPaths = ["brain/nodes"]`
- `plugins.entries["brain-autorecall"].config` shows:
  - `continuitySqliteReadCanaryEnabled = true`
  - `continuitySqliteReadCanaryPercent = 100`
  - `autoTuneEnabled = true`
  - `autoTuneCanaryPercent = 100`
  - `graphEnabled = true`
  - `graphHops = 2`
  - `graphMaxNodes = 24`
  - `telegramMirrorEnabled = true`

### Local host/process snapshot
Captured read-only at `2026-03-11T18:15:35Z`:
- CPU sample: `32.8%`
- visible memory: `47.95 GB`
- free physical memory: `21.04 GB`
- active runtime-facing process set still includes multiple resident `node`, `Codex` / `codex`, `python`, and `powershell` processes
- highest visible memory consumers in that set were:
  - main gateway/runtime `node` process (`pid=212172`) at about `1556 MB` working set / `3064 MB` private memory
  - primary desktop `Codex` process at about `745 MB` working set / `988 MB` private memory
  - long-lived `python` helper at about `210 MB` working set / `214 MB` private memory

### Live SQLite surfaces
- `workspace/brain/_state/brain.db`
  - `49.18 MB`
  - `lastWriteUtc = 2026-03-11T18:05:29.7461614Z`
- `C:\Users\Ceausexu\.openclaw-fastlane\memory\main.sqlite`
  - `78.52 MB`
  - `lastWriteUtc = 2026-03-11T17:45:26.4952523Z`
- `C:\Users\Ceausexu\.openclaw-fastlane\memory\backvoice.sqlite`
  - `45.3 MB`
  - `lastWriteUtc = 2026-03-09T18:53:54.0960459Z`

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
  - the fastlane stack is allowed to run `4` concurrent main tasks and `4` concurrent subagents
  - the default timeout is long enough (`21600s`) that slow or stuck background work can accumulate rather than churn out quickly
  - the host snapshot still shows a wide live process set (`node`, `Codex`, `python`, `powershell`) rather than one isolated hot worker
- Why it likely matters more than hardware first:
  - the current cognition path is still provider-hosted, so local orchestration pressure can dominate before raw local compute becomes the first limiter
  - the host snapshot does not show immediate RAM exhaustion, which weakens a memory-headroom-first explanation
- Confidence: `high`

## Hotspot 2: Always-On Autorecall / Graph / Per-Turn Retrieval Load
- Class: `memory retrieval breadth and per-turn canary overhead`
- Why it is causal:
  - memory search still expands into `brain/nodes` on every live path
  - SQLite canary reads are still forced to `100%`
  - auto-tune is still forced to `100%`
  - graph expansion is still enabled with `2` hops and `24` max nodes
  - Telegram mirroring is also enabled inside the same plugin path
- Why this is not just background theory:
  - this work sits directly on the same runtime path as awareness, continuity, and recall quality
  - the controller is already showing memory lag and bounded repair pressure alongside throughput saturation
- Narrowing note:
  - the earlier `brain/scratch` recall-path assumption is no longer true on the live floor, so this hotspot remains real but narrower than the older packet claimed
- Confidence: `medium-high`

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
2. **Autorecall / graph / per-turn retrieval load**
   - strongest likely multiplicative source of per-turn background work
3. **Always-due maintenance / recompression pressure**
   - strongest reinforcing pressure that keeps repair cadence heavy once the bottleneck is already present

## Rejected as Top Local Hotspots
- `provider outage or hard model failure`
  - not supported by the current controller floor; this remains a secondary comparison class, not the best local explanation
- `hardware purchase first`
  - still too indirect for the current remote-model stack and not reversible enough to be the first bounded move
- `new sensing expansion`
  - still secondary because the current live floor remains throughput-first and the new sensing backlog is explicitly ordered behind `hardware_compute_dependency_research`

## March 12 Option Selection And Execution Addendum
- The earlier no-risk follow-up queue was first resolved into one selected later experiment under the same throughput-first floor.
- Original later candidates:
  - `concurrency_stepdown_4_to_2`
  - `retrieval_breadth_cut`
  - `sqlite_canary_sampling_cut`
- Original winner:
  - `concurrency_stepdown_4_to_2`
- That experiment was then executed on March 12, 2026:
  - supervised restart passed
  - bounded soak passed
  - canonical closeout passed
- But it did not survive as the accepted floor:
  - a later same-turn `gate_snapshot` run on the `2 / 2` floor regressed to blocked `runtime_gate_instability`
  - the runtime was restored to the known-good `4 / 4` floor
  - a fresh post-restore `gate_snapshot` run returned `benign_continuity_empty_overlap`
- Current effect on the option queue:
  - `concurrency_stepdown_4_to_2` is now executed historical evidence, not the next queued experiment
  - `retrieval_breadth_cut` is now executed historical evidence and was reverted as non-acceptance on throughput comparison
  - `sqlite_canary_sampling_cut` is now executed historical evidence and was reverted after canonical continuity closeout failed and the reflective soak stages slowed materially
- Updated execution boundary:
  - the accepted floor remains `4 / 4 + 2 / 24 + 100 / 100`
  - no fourth live throughput cut is selected from the current evidence
  - the next roadmap tranche is the controller-owned self-evolution constitution under the restored floor

## Acceptance
- Exactly `3` local hotspots are named.
- Each hotspot is tied to direct local evidence.
- `status` and `recover` still agree on the active root and bounded next action.
- the accepted baseline soak and the fresh post-restore controller/gate verification still pass under the same throughput-first floor.
- The follow-up experiment plan remains no-risk and research-only until a separate execution tranche is approved.
- The next gate after this packet should be the controller-owned self-evolution constitution tranche under the restored floor, not a fourth live throughput cut.

## Sources
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py status`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py recover`
- `C:\OpenClaw Brain FastLane\workspace\brain\_state\me_anna_soak_latest.json`
- `C:\OpenClaw Brain FastLane\workspace\brain\_state\reports\control-post-soak-closeout-20260311-174534.json`
- `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
- PowerShell `Get-Counter '\Processor(_Total)\% Processor Time'`
- PowerShell `Get-Process | Where-Object { $_.ProcessName -match 'python|pwsh|powershell|openclaw|codex|node' }`
- PowerShell `Get-Item` on live SQLite surfaces
