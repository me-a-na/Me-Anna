# ME-ANNA Capability-Gap Proving Selection (2026-03-12)

## Summary

- Decision: `accept`
- The first bounded proving target inside the live self-evolution constitution is:
  - `grounded-sensor-upgrade`
- This is a proving-pass selection only.
- It does **not** activate a new live sensor class.
- It does **not** reopen throughput experimentation.
- It does **not** authorize runtime/hardware change.

## Why This Won

- It is the cleanest first proof of the constitution:
  - `autonomyClass = notice_and_propose`
  - awareness-aligned
  - bounded
  - low authority risk
  - no direct runtime/hardware mutation pressure
- It directly tests whether ME-ANNA can:
  - notice a real awareness gap
  - keep the boundary
  - propose bounded improvement
  - stop before activation without approval

## Ranked Queue

1. `grounded-sensor-upgrade`
   - `changeClass = bounded_sensing_improvement`
   - `autonomyClass = notice_and_propose`
   - stop boundary:
     - do not activate a new live sensor class
2. `control-coordination-upgrade`
   - `changeClass = planning_routine`
   - `autonomyClass = notice_and_propose`
   - kept second because delivery/authority-adjacent timing work is a messier first proof than bounded sensing
3. `hardware-compute-dependency-research`
   - `changeClass = body_config_repair`
   - queue autonomy corrected to `notice_and_propose`
   - deferred because runtime/hardware policy is a noisier first constitutional proof even though the evidence behind the pressure is direct and real

## Important Correction

- `hardware-compute-dependency-research` was previously inheriting `self_repair_allowed` from the generic `body_config_repair` class.
- That was too permissive for this actual proposal.
- The queue now correctly treats it as `notice_and_propose`, because its own approval boundary is still:
  - research only
  - no runtime change
  - no hardware change
  - no procurement step

## Verification

- `python -m py_compile workspace/brain/tools/me_anna_ctl.py` passed.
- `status` returned `PASS`.
- The queue now reads:
  - primary: `grounded-sensor-upgrade`
  - secondary: `control-coordination-upgrade`
  - deferred: `hardware-compute-dependency-research`

## Next Step

- Preserve the accepted throughput floor.
- Keep blocked historical `gate_snapshot` messages unsent.
- Run the first bounded proving pass around `grounded-sensor-upgrade`:
  - compare bounded grounded-sensor improvements for the highest blind-spot class
  - classify what ME-ANNA may do alone vs what still needs approval
  - stop before any live sensor activation
