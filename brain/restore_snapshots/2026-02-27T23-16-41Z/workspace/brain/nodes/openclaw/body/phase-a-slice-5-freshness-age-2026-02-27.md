# Phase A Slice 5 — Freshness age + wake bias (2026-02-27)

## Scope
Implemented Slice 5 in `brain/tools/body_v1_tick_once.py`:
- Per-surface freshness-age metrics for `runtime`, `soak`, `integrity`.
- Wake-priority bias when any surface is stale or anomalous.
- Kept bounded adaptive wake cap unchanged at `<=60s`.
- No safety/verifier/rollback logic changed.

## Code changes
- Added stale thresholds and anomaly signal mapping:
  - `FRESHNESS_STALE_MINUTES` (`runtime=20`, `soak=30`, `integrity=45`)
  - `SURFACE_SIGNAL_MAP`
- Extended sensing coverage state with per-surface last-seen timestamps:
  - `runtimeLastSeenAt`, `soakLastSeenAt`, `integrityLastSeenAt`
- Added `build_surface_freshness_metrics(...)` returning:
  - per surface: `lastSeenAt`, `ageMinutes`, `staleThresholdMinutes`, `stale`, `anomalous`
  - aggregate: `wakeBiasRequired`
- Surfaced freshness metrics in payloads:
  - `body.surfaceFreshness` (IDLE/budget/final payloads)
  - `run.result.surfaceFreshness`
- Updated sleep decision bias:
  - `decide_sleep_seconds(...)` now forces minimum sleep when `surfaceFreshness.wakeBiasRequired=true`.

## Validation
### py_compile (touched file)
Command:
```powershell
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py"
```
Result: PASS

### hardening report
Command:
```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_hardening_report.py"
```
Result: PASS
- reportPath: `C:\OpenClaw Brain FastLane\workspace\brain\_state\reports\body-v1-hardening-report-2026-02-27_033011.json`

### continuity stage gate
Command:
```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40
```
Result: PASS
- scopedCount: 144
