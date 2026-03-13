# ME-ANNA Stale Commitment Residue Demotion (2026-03-13)

## Summary

- Decision: `accept`
- Two stale gate-era commitments now remain as history but no longer retain live active authority.
- That demotion materially changed the memory frontier:
  - before: `memory_state -> continuity_memory_lag`
  - after: `memory_state -> memory_selectivity_pressure`

## What Was Happening

`memoryStateShadow` was being driven by three old active commitments. Two of them were clearly stale gate-era residue:

- `Refresh the canonical cognitive stage narrative after blocker triage`
- `Separate live gate triage from cognitive ledger cleanup`

Those commitments were still open enough to count as active memory pressure even though the gate was already benign and the controller root had moved on.

## What Landed

- [me_anna_ctl.py](C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py) now classifies stale gate-era commitments as demotable residue once:
  - they are older than the staleness window
  - the gate fault is already `benign_continuity_empty_overlap`
  - the commitment matches the stale gate-residue class
- The commitments are **not deleted**.
- They are removed from active authority for memory-lag and nearby awareness calculations, while remaining preserved in history.

## Result

- `status = PASS`
- `recover = PASS`
- `restore_sameness_gate.ps1 = PASS`
- `decisionSameness = matched`
- `closureLoopState = ready`

Memory impact:
- `activeCommitmentCount: 3 -> 1`
- `continuityLagHours: 151.08 -> 50.33`
- `laggingCommitmentCount: 3 -> 1`
- `demotedResidueCount = 2`

After demotion, `memoryStateShadow` no longer says the dominant sub-gap is `continuity_memory_lag`.
It now says:
- `dominantSubgap = memory_selectivity_pressure`

Both live reads now agree on:
- `provingTargetSensorClass = memory_state`
- `provingTargetSubgap = memory_selectivity_pressure`

One bounded selector-retention rule was also needed during closeout:
- a single fresh `workspace_activity_state` spike briefly overtook `memory_state`
- the controller now retains the prior grounded-sensor winner when the challenger does not beat it materially
- that keeps proving order from thrashing on one volatile pass

## Bounded Interpretation

This is the rule we wanted:
- memory stays
- authority expires

The stale gate-era commitments still exist as evidence, but they no longer get to steer the live proving queue just because they were never formally closed. Once their authority dropped, the proving winner stayed `memory_state`, but the memory work it needs changed.

## What Stays Next

- primary proving track remains `grounded-sensor-upgrade`
- current serial proving target remains `memory_state`
- current bounded memory sub-gap is `memory_selectivity_pressure`
- `control-coordination-upgrade` stays secondary
