# Phase B sensing fusion slice 2 (API budget safety)

## Change summary
- Added runtime API-budget pressure detection in `brain/tools/body_v1_tick_once.py` from:
  - `brain/_state/error-events.jsonl` (recent-window scan)
  - signatures such as `insufficient_quota`, `quota exceeded`, `rate limit`, `too many requests`, `resource exhausted`.
- Runtime snapshot now emits:
  - `apiBudgetRateLimitDetected`
  - `apiBudgetRateLimitCount`
  - `apiBudgetRateLimitLastAt`
  - `apiBudgetRateLimitMarkers`
  - `apiBudgetRateLimitSignatures`
- Strong-signal routing now includes:
  - `rate_limited`
  - `api_budget_exhausted`
- Added API budget autopause gate:
  - if `body/rate_limit.nextRetryAt` is in the future, non-monitor plans are deferred to retry time
  - allowlist while paused: `heartbeat_check`, `integrity_check`, `gate_snapshot`
  - automatic resume occurs after retry window expiry (existing cool/reset path)
- Added pause telemetry in body output:
  - `apiBudgetPauseActive`
  - `apiBudgetPauseUntil`
- `rate_limit_event_at_from_result(...)` now reads runtime API-budget event timestamps (not only soak).
- Updated runbook note in `docs/OPERATIONS_A_TO_Z.md` for API-budget autopause behavior.

## Validation
- `python -m py_compile C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py` ✅
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_hardening_report.py --workspace C:\OpenClaw Brain FastLane\workspace` ✅ PASS
  - report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_061253.json`
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40` ✅ PASS
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py --workspace C:\OpenClaw Brain FastLane\workspace --dry-run` ✅ (shows `apiBudgetPauseActive`/`apiBudgetPauseUntil` telemetry)

## Safety
- No verifier/rollback weakening.
- No safety-floor lowering.
- Deferral only; no bypass of mutation proof controls.
