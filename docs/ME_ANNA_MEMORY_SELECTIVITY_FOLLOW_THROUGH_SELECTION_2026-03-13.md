# ME-ANNA Memory Selectivity Follow-Through Selection (2026-03-13)

## Summary

- Decision: `accept`
- The controller made a bounded follow-through choice inside `memory_state -> memory_selectivity_pressure`.
- Winner: `repeated_episodic_dominance`
- Rejected alternative: `promotion_selectivity_backlog`

## What Landed

- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now scores the first concrete follow-through inside `memory_selectivity_pressure`.
- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now persists that choice into:
  - `awarenessSummary.memoryStateShadow`
  - `capabilityGapQueue.entries[0]`

New controller-owned fields now carry:
- `selectivityFollowThroughChoice`
- `selectivityFollowThroughConfidence`
- `selectivityFollowThroughWhyFirst`
- `selectivityFollowThroughRejected`
- `provingTargetFollowThrough`
- `provingTargetFollowThroughConfidence`

## Result

- `status = PASS`
- `recover = PASS`
- both reads still agree on:
  - `provingTargetSensorClass = memory_state`
  - `provingTargetSubgap = memory_selectivity_pressure`
  - `provingTargetFollowThrough = repeated_episodic_dominance`

The live reasoning the controller chose is:
- materialized memory is fully concentrated in `Live continuity frontier (13)`
- that live dominance should be repaired before wider backlog reshaping

## Why This Won

The evidence still shows a real scored backlog:
- `21` scored vs `13` materialized candidates
- scored backlog remains mostly `relational` + `semantic`

But the controller still chose `repeated_episodic_dominance` first because the live materialized set is completely dominated by one repeated episodic title:
- `dominantMaterializedTitle = Live continuity frontier`
- `dominantMaterializedTitleCount = 13`
- `materializedConcentrationScore = 1.0`

So ME-ANNA’s own current bounded judgment is:
- fix the dominance in what is already live first
- then revisit the wider promotion-selectivity backlog

## Bounded Interpretation

This is a real controller-owned recommendation, not execution of the memory change itself.

It does **not** mean:
- the broader backlog problem disappeared
- the memory promotion pipeline was changed
- ME-ANNA self-installed a memory-structure repair

It means:
- the system now knows which memory-selectivity repair it wants first
- and it can state that choice through its own queue and shadow surfaces

## What Stays Next

- primary proving track remains `grounded-sensor-upgrade`
- current serial target remains `memory_state -> memory_selectivity_pressure`
- next bounded implementation target is now:
  - `repeated_episodic_dominance`
- `promotion_selectivity_backlog` remains the next challenger after that, not the current winner
