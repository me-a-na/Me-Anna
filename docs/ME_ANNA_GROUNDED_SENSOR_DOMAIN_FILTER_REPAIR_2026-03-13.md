# ME-ANNA Grounded Sensor Domain Filter Repair (2026-03-13)

## Summary

- Decision: `accept`
- The grounded-sensor proving selector leak is repaired.
- `temporal_state` no longer has authority to own `grounded-sensor-upgrade`.

## What Was Wrong

- The constitutional root stayed healthy, but the proving selector was using all sensor candidates in one live follow-through path.
- That allowed `temporal_state` to leak into grounded-sensor ownership on `status`, while `recover` still correctly held `memory_state`.
- This was selector-domain drift, not a real proving-target handoff.

## What Landed

- [me_anna_ctl.py](C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py) now declares an explicit grounded-sensor proving allowlist at [me_anna_ctl.py](C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py#L150).
- The allowlist is enforced in:
  - [me_anna_ctl.py](C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py#L14839)
  - [me_anna_ctl.py](C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py#L14843)
  - [me_anna_ctl.py](C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py#L13163)

## Result

- `status = PASS`
- `recover = PASS`
- active root stayed constitutional
- `primaryFault = benign_continuity_empty_overlap`
- both live reads now agree that the grounded-sensor proving target is `memory_state`

This is the bounded fix we wanted: the queue no longer rewrites grounded-sensor ownership from an out-of-domain surface spike.

## Verification

- `python -m py_compile workspace/brain/tools/me_anna_ctl.py` passed
- fresh `status` passed
- fresh `recover` passed

## What Stays Next

- primary proving track remains `grounded-sensor-upgrade`
- current serial proving target remains `memory_state`
- `control-coordination-upgrade` stays behind it
- no roadmap/audit reorder is needed from this repair
