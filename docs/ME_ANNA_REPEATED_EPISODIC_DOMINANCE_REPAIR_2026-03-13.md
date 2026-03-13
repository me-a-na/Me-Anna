# ME-ANNA Repeated Episodic Dominance Repair (2026-03-13)

## Summary

- Decision: `accept`
- The selected follow-through target `repeated_episodic_dominance` was repaired cleanly.
- After the repair, the controller no longer keeps that target first.
- New live follow-through winner:
  - `promotion_selectivity_backlog`

## What Landed

- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now expires older `materialized` rows whenever the same canonical memory target is upserted again.
- A one-time bounded cleanup demoted stale `Live continuity frontier` rows from active authority to historical-only `expired` state.
- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now scores repeated episodic dominance from duplicate excess, not just raw concentration ratio.

## Result

- `status = PASS`
- `recover = PASS`
- `restore_sameness_gate.ps1 = PASS`

The concrete DB repair was:
- `Live continuity frontier` materialized rows:
  - before: `13`
  - after: `1`
  - expired as historical-only: `12`

So the repair preserved memory history, but removed stale active authority from superseded canonical-upsert rows.

## Why This Matters

Before the repair, the controller was right to see `repeated_episodic_dominance`, but that signal was inflated by stale row lifecycle:
- the same canonical continuity frontier kept being upserted
- older candidate rows still stayed `materialized`
- the controller therefore read many simultaneous live episodic entries when only the newest one should stay active

After the repair:
- the live materialized set no longer has repeated duplicate authority
- `dominantMaterializedTitleCount` dropped from `13` to `1`
- both reads now reselect:
  - `promotion_selectivity_backlog`

## Bounded Interpretation

This is a good result.

It means:
- ME-ANNA chose a plausible first fix
- the fix exposed that part of the problem was stale authority residue
- once repaired, the controller naturally advanced to the deeper remaining target without us forcing it

So this was not wasted work. It was a real proving step:
- repair the apparent winner
- re-read live truth
- accept the new winner when the old one no longer dominates

## What Stays Next

- primary proving track remains `grounded-sensor-upgrade`
- current serial target remains `memory_state -> memory_selectivity_pressure`
- next bounded follow-through target is now:
  - `promotion_selectivity_backlog`
