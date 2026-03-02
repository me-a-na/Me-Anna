# Headvoice M1 Polish + Gateway Remediation Evidence (2026-03-02)

## Scope

- Resolved fastlane gateway service mismatch symptoms enough for deterministic status checks.
- Continued inner-monologue DFN work with M1 polish implementation.
- Closed bounded D2 advisory comparison window execution (analysis complete; cron paused).

## Gateway Remediation

### Problem observed

`openclaw --profile fastlane gateway status --json` reported:
- service `missing`
- runtime detail `ERROR: The system cannot find the file specified.`

Root cause: fastlane profile expected task name `OpenClaw Gateway (fastlane)` while only legacy `OpenClaw Gateway` task existed and could not be reused safely.

### Applied fix

Created a profile-specific fastlane task entry (non-admin-compatible schedule) pointing to fastlane script:

```powershell
schtasks /Create /F /SC ONCE /SD 12/31/2099 /ST 23:59 /TN "OpenClaw Gateway (fastlane)" /TR "C:\Users\Ceausexu\.openclaw-fastlane\gateway.cmd"
```

### Validation

- `openclaw --profile fastlane gateway status --json`
  - `service.loaded=true`
  - `service.runtime.status=stopped`
  - `service.runtime.state=Ready`
  - no `missingUnit` / file-not-found runtime error
- `openclaw --profile fastlane status --json`
  - `gateway.reachable=true`
  - `gatewayService.installed=true`
  - `gatewayService.runtimeShort="stopped (state Ready)"`
- guardian check still healthy:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace" -Profile fastlane -Port 18790 -Status
```

## M1 Polish: automatic main-consumption hook

### Code changes

- `brain/tools/headvoice_mailbox_tick.py`
  - added `--main-prompt-loader-path` optional arg
  - writes optional prompt-loader snapshot (`.md` or `.json`) when path is explicitly provided
  - updates `brain/_state/body/headvoice/consumed.json` with `last_consumed_id` and dedupe metadata
  - exposes `autoMainConsumption` + `consumedPath` in tick JSON result
  - marks tick `FAIL` if explicit hook write fails

- `brain/tools/body_v1_tick_once.py`
  - payload knob support: `headvoiceMainPromptLoaderPath`
  - passes optional path to mailbox tick
  - includes `consumedPath` and optional loader snapshot path in evidence set

- `brain/tools/body_v1_seed_plans.py`
  - default plan payload now includes `headvoiceMainPromptLoaderPath` (empty default)

- `brain/tools/headvoice_mailbox_selftest.py`
  - extended deterministic suite from 5 -> 7 tests
  - added first-write + dedupe tests for auto-main-consumption hook

### Documentation updates

- `docs/HEADVOICE_DFN_PROTOCOL.md`
- `docs/PERSISTENT_COGNITIVE_LOOP_PLAN.md`

### Validation

Compile:

```powershell
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py" "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py" "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_seed_plans.py"
```

Result: PASS.

Selftest:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Result: PASS (`7/7`).

Manual hook check:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --idle-minutes 60 --cooldown-minutes 60 --main-prompt-loader-path "brain\_state\body\headvoice\main_prompt_loader_latest.md"
```

Observed:
- first run: `autoMainConsumption.status=consumed`
- repeat run: `autoMainConsumption.status=noop`, `reason=already_consumed`

## D2 comparison window closeout action

- Collected comparison metrics from `brain/_state/body/cognitive-d2-compare.jsonl`.
- Disabled bounded compare cron job after over-target sampling:
  - id `eb17d2bf-290d-4ddb-8e31-a5a39726e419`
  - `enabled=false`

Closeout analysis recorded in scratch (promotion candidate):
- `brain/scratch/openclaw/autonomy/cognitive-d2-compare-window-closeout-2026-03-02.md`
