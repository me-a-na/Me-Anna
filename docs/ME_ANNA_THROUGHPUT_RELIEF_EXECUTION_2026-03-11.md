# ME-ANNA Throughput Relief Execution

_Date: 2026-03-11_

## Summary
- Decision: `partial local gain; root unchanged`
- Scope: bounded local runtime/software relief only
- Runtime safety: both relief passes restarted cleanly, passed long soak, and passed canonical post-soak closeout
- Root outcome: `background_pool_saturation` remains active and the throughput-first bottleneck signature is unchanged
- Historical note: the original March 11 next-step recommendation in this file is superseded by the later March 12 option-selection signoff, which chose `concurrency_stepdown_4_to_2` as the next bounded live experiment.

## Relief Passes Executed
### Pass 1: Lower subagent fan-out
- File: `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
- Change:
  - `agents.defaults.subagents.maxConcurrent: 8 -> 4`
- Restart:
  - request `984927f8-93ae-445f-8908-82e73a8087f6`
  - owner rotated from `pid=123224` to `pid=452852`
- Soak artifact:
  - `brain/_state/me_anna_soak_a2z_postfanout4_20260311.json`
- Closeout artifact:
  - `brain/_state/reports/control-post-soak-closeout-20260310-232327.json`

### Pass 2: Remove `brain/scratch` from live memory search
- File: `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
- Change:
  - `agents.defaults.memorySearch.extraPaths: ["brain/nodes", "brain/scratch"] -> ["brain/nodes"]`
- Restart:
  - request `0e3d11e4-bf1a-4625-8887-fe29d0b51301`
  - owner rotated from `pid=452852` to `pid=212172`
- Soak artifact:
  - `brain/_state/me_anna_soak_a2z_postnodesonly_20260311.json`
- Closeout artifact:
  - `brain/_state/reports/control-post-soak-closeout-20260310-234417.json`

## Comparison Surface
### Stable across all three runs
- Active root remained:
  - `Which 2-3 bounded runtime or compute constraints best explain the current background saturation and repair-cadence bottleneck?`
- `bodySignals.poolPressure` stayed:
  - `["background"]`
- `bodySignals.blockedWrapperRecurrence` stayed:
  - `2`
- `maintenanceState.bottleneckSignature` stayed:
  - `runtime_throughput_constraint|continuity_memory_lag|blocked_wrapper_recurrence|long_lived_blocker_window`
- Top evolution proposal stayed:
  - `hardware_compute_dependency_research`

### Soak timing deltas
- Baseline:
  - `dream-cycle = 315.00s`
  - `curiosity-cycle = 298.57s`
- Pass 1 (`subagents.maxConcurrent=4`):
  - `dream-cycle = 226.97s`
  - `curiosity-cycle = 330.31s`
- Pass 2 (`memorySearch.extraPaths=["brain/nodes"]`):
  - `dream-cycle = 164.88s`
  - `curiosity-cycle = 283.72s`

Interpretation:
- The second pass produced the best heavy-stage timing so far.
- This is a real local latency gain on the soak path.
- It is not enough to claim the throughput root is cleared.

### Closeout continuity gate deltas
- Baseline closeout:
  - `comparedCanaryCount = 99`
  - `json_fallback = 21`
- Pass 1 closeout:
  - `comparedCanaryCount = 97`
  - `json_fallback = 23`
- Pass 2 closeout:
  - `comparedCanaryCount = 95`
  - `json_fallback = 25`

Interpretation:
- Continuity closeout remains `PASS` in all three runs.
- The fallback count did not improve; it drifted slightly worse while staying benign (`low_overlap`, overlap still `1.0`).
- That means the relief passes improved some latency but did not remove the broader throughput/repair signature.

## Decision
- Classification: `implemented_with_variation`
- What improved:
  - heavy soak stage duration improved, especially after dropping `brain/scratch` from live memory search
- What did not improve:
  - active throughput root
  - background pool pressure
  - wrapper recurrence
  - post-soak fallback count
- Therefore:
  - keep the throughput root active
  - treat the two local relief cuts as safe partial wins, not as root-clearing fixes

## Historical Next Bounded Step (Superseded)
- The original March 11 recommendation to advance to `memory_compression_upgrade` is now historical only.
- It was superseded on March 12, 2026 by the later throughput option-selection pass:
  - selected later experiment: `concurrency_stepdown_4_to_2`
  - reason: repeated March 11-12 evidence kept concurrency/fan-out first, and the earlier subagent-only cut was only a partial win

## Sources
- `brain/_state/me_anna_soak_a2z_20260311.json`
- `brain/_state/me_anna_soak_a2z_postfanout4_20260311.json`
- `brain/_state/me_anna_soak_a2z_postnodesonly_20260311.json`
- `brain/_state/reports/control-post-soak-closeout-20260310-225749.json`
- `brain/_state/reports/control-post-soak-closeout-20260310-232327.json`
- `brain/_state/reports/control-post-soak-closeout-20260310-234417.json`
- `brain/tools/me_anna_ctl.py status`
- `brain/tools/me_anna_ctl.py recover`
- `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
