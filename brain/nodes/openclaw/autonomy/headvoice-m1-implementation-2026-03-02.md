# Headvoice M1 Implementation Evidence (2026-03-02)

## Scope

Implemented advisory-only headvoice mailbox flow on fastlane body scheduler.

## Code Changes

- Added tool: `brain/tools/headvoice_mailbox_tick.py`
  - scans main-session transcript for last user activity
  - writes `last_user_activity.json`
  - emits unsolicited `headvoice_packet_v1` on idle + cooldown
  - consumes pending `headvoice_query_v1` and emits `headvoice_reply_v1`
  - enforces bounded roundtrip + optional tokenized extension path
  - supports `--state-root` override for deterministic synthetic tests
  - suppresses noisy auto-memory/system user preview lines from unsolicited packet anchor text

- Added deterministic validation harness: `brain/tools/headvoice_mailbox_selftest.py`
  - validates idle trigger, cooldown suppression, pending-query reply, token-required path, and token decrement behavior

- Integrated in scheduler: `brain/tools/body_v1_tick_once.py`
  - `internal_voice_tick` invokes headvoice mailbox tick
  - records `result.headvoice` and evidence paths
  - degrades run status to WARN on headvoice tick failure
  - add `internal_voice_tick` to API-budget allowlist

- Updated default internal voice plan payloads:
  - `brain/tools/body_v1_tick_once.py` (`DEFAULT_PLAN_DEFS`)
  - `brain/tools/body_v1_seed_plans.py` (`DEFAULT_PLANS`)

## Docs Updated

- `docs/HEADVOICE_DFN_PROTOCOL.md`
- `docs/PERSISTENT_COGNITIVE_LOOP_PLAN.md`
- `docs/OPERATIONS_A_TO_Z.md`
- `TASKLIST.md`

## Verification

### 1) Compile

```powershell
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py" "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_seed_plans.py"
```

Result: PASS.

### 2) Headvoice manual tick (idle-gated)

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --idle-minutes 60 --cooldown-minutes 60
```

Observed: `mode=noop`, reason `not_idle(...)` as expected.

### 3) Unsolicited packet path

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --idle-minutes 0 --cooldown-minutes 0
```

Observed: `mode=unsolicited`, emitted packet id in `brain/_state/body/headvoice/latest.json`.

### 4) Solicited reply path

Injected one `headvoice_query_v1` entry in `brain/_state/body/headvoice/inbox.jsonl`, then ran tick:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --idle-minutes 60 --cooldown-minutes 60
```

Observed: `mode=reply`, `pendingQueryId=<hq_...>`, reply emitted to outbox/latest.

### 5) Scheduler dry-run with forced internal voice plan

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --plan-id internal_voice_tick --dry-run
```

Observed:
- plan executed despite API pause (allowlist behavior)
- `run.result.headvoice` present
- summary includes `headvoice=<mode>(<reason>)`

### 6) Deterministic selftest suite

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Observed: PASS (`5/5` tests).

### 7) Query helper append command

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "<target-workspace>" --question "test question" --max-roundtrip-remaining 2
```

Observed: PASS in synthetic temp workspace (query row appended with generated `hq_*` id).

## Safety Notes

- Headvoice remains advisory-only and file-based.
- No tool execution path is introduced inside headvoice tick.
- Parent scheduler keeps existing safety envelope; failures are surfaced as WARN + signal.
