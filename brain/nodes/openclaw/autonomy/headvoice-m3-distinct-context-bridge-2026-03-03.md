---
id: openclaw/autonomy/headvoice-m3-distinct-context-bridge-2026-03-03
title: Headvoice M3 distinct-context dreamer bridge
kind: Scratch
status: active
scope: project
tags: [openclaw, autonomy, headvoice, dreamer, distinct-context]
created_at: 2026-03-03T00:45:00Z
updated_at: 2026-03-02T23:50:18.601Z
confidence: 0.84
sources: [code, cron, runtime]
---

## Goal

Upgrade headvoice ping-pong from single built-in generator to two distinct reasoning contexts sharing the same ME-ANNA space/time state.

## Implemented

- Added dispatch detector:
  - `brain/tools/headvoice_dreamer_tick.py`
- Added mailbox finalizer for dreamer outputs:
  - `brain/tools/headvoice_dreamer_finalize.py`
- Updated protocol doc:
  - `docs/HEADVOICE_DFN_PROTOCOL.md`
- Updated tasklist entry for M3:
  - `TASKLIST.md`

## Runtime wiring

- Persistent isolated session label:
  - `dreamer-headvoice`
- Built-in headvoice generation disabled by distinct-mode flag:
  - `brain/_state/body/headvoice/distinct_mode.json` => `{"enabled": true}`
- Distinct dreamer controller cron:
  - `8240c226-f8da-4160-a189-9614fd22e786`

## Validation

```powershell
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_dreamer_tick.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_dreamer_finalize.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_seed_plans.py"
```

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --question "Distinct-context test: what is your strongest challenge to main's current trajectory?" --max-roundtrip-remaining 2
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_dreamer_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --idle-minutes 60 --cooldown-minutes 60 --default-roundtrip-budget 2
```

Manual dreamer finalize evidence:
- `brain/_state/body/headvoice/dreamer_runlog.jsonl` appended with:
  - dispatch `hd_20260302T224957Z_532ed0`
  - query `hq_1c299c9e0c`
  - emitted `hr_20260302T225045Z_2a2e83`

Built-in suppression evidence:
- `body_v1_tick_once.py --plan-id internal_voice_tick --dry-run` summary includes:
  - `headvoice=noop(headvoice-distinct-dreamer-enabled)`

Cron wiring check:
- Job persisted in `C:\Users\Ceausexu\.openclaw-fastlane\cron\jobs.json`:
  - `8240c226-f8da-4160-a189-9614fd22e786`
- Forced `cron run` from tool timed out at gateway RPC layer during this session; manual bridge path verified PASS.

## Notes

- Authority remains with main (`accept/reject/defer`).
- Dreamer writes are constrained to `brain/_state/body/headvoice/**` and `brain/_state/body/last_user_activity.json`.

## Post-restart controller verification (2026-03-03)

Gateway restart recovery was followed by explicit dreamer-controller verification.

Verification evidence:

- `cron status` now responds (`enabled=true`, `jobs=9`).
- `cron list` includes job `8240c226-f8da-4160-a189-9614fd22e786` enabled with persisted state (`lastRunAtMs=1772493595748`, `lastStatus=ok`, `nextRunAtMs=1772493838612`).
- `cron run --jobId 8240c226-f8da-4160-a189-9614fd22e786 --force` returned `{ok:true, ran:true}` and `cron runs` shows successive finished records (`status=ok`) including:
  - `agent:main:cron:8240c226-f8da-4160-a189-9614fd22e786:run:2853ab34-9664-4cc9-aeed-526e279006a0`
  - `agent:main:cron:8240c226-f8da-4160-a189-9614fd22e786:run:0041d4a1-9bb5-46ed-902b-d26d2ee7581b`
- Latest forced/scheduled run (`...:run:0041d4a1-9bb5-46ed-902b-d26d2ee7581b`) executed `headvoice_dreamer_tick.py` and returned `NO_REPLY` on `mode=noop` as designed.
- Run ledger file present: `C:\Users\Ceausexu\.openclaw-fastlane\cron\runs\8240c226-f8da-4160-a189-9614fd22e786.jsonl`.
- Dreamer path executed end-to-end and emitted `DREAMER_FINALIZED`; `dreamer_runlog.jsonl` and `outbox.jsonl` appended reply artifacts for query `hq_500973dd3d`.

Observed nuance:

- If manual verification sends are issued while scheduled controller sends are active, duplicate finalization for the same pending query can occur (idempotency hardening candidate). During normal operation, avoid parallel manual sends.

Conclusion: post-restart dreamer distinct-context controller path is live and scheduler-driven dispatch is functioning.
