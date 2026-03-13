# ME-ANNA Throughput Concurrency Stepdown 4 To 2 Execution 2026-03-12

_Date: 2026-03-12_

## Summary

- Decision: `historical_initial_interpretation_only`
- This file preserves the first post-soak read taken immediately after the `4 -> 2` experiment.
- It is **not** the final truth surface for this experiment.
- Final outcome is recorded in:
  - [ME_ANNA_THROUGHPUT_CONCURRENCY_STEPDOWN_4_TO_2_REALITY_GATE_2026-03-12.md](/C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_THROUGHPUT_CONCURRENCY_STEPDOWN_4_TO_2_REALITY_GATE_2026-03-12.md)
- The superseding reality gate records:
  - the later same-turn `gate_snapshot` regression on the `2 / 2` floor
  - the restore to `4 / 4`
  - the clean post-restore `gate_snapshot` pass
  - the final rejection of `4 -> 2` as the active floor

## What Changed

- Fastlane config now runs:
  - `maxConcurrent = 2`
  - `subagents.maxConcurrent = 2`
- Restart path:
  - supervised request `35ca84d1-bae6-4812-b1b8-4fba11ad5f93`
  - old owner `pid=13664`
  - new healthy owner `pid=20180`
- Soak artifact:
  - [me_anna_soak_postconcurrency2_20260312.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_postconcurrency2_20260312.json)
  - promoted to [me_anna_soak_latest.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_latest.json)
- Closeout artifact:
  - [control-post-soak-closeout-20260312-161858.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/control-post-soak-closeout-20260312-161858.json)

## Evidence

- Runtime/soak status:
  - soak `phase = final`
  - `stageCount = 10`
  - closeout `status = PASS`
- Comparison against earlier runs:
  - baseline dream cycle: `315.00s`
  - post-`8 -> 4` subagent cut: `226.97s`
  - post-`nodes only` cut: `164.88s`
  - post-`4 -> 2` concurrency cut: `197.38s`
  - baseline curiosity cycle: `298.57s`
  - post-`nodes only`: `283.72s`
  - post-`4 -> 2`: `277.29s`
- The strongest live behavior change is not just timing:
  - previous soak floors kept `poolPressure = ["background"]`
  - post-`4 -> 2` soak and fresh `status` / `recover` now show `poolPressure = []`
  - proposal layer now surfaces `topProposalClass = grounded_sensor_upgrade`
  - maintenance bottleneck signature now reads `operator_timing_constraint|continuity_memory_lag|blocked_wrapper_recurrence|long_lived_blocker_window`

## Residual Mismatch

- Fresh `status` and `recover` both still return:
  - throughput-first `activeRoot`
  - `wrapperFocus.nextAction = Queue concurrency_stepdown_4_to_2 ...`
- That is now stale relative to the post-execution evidence, because the experiment it is queuing has already been run.
- So this is not a clean “keep running throughput cuts” closeout.
- It is a successful runtime experiment plus a controller-truth reconciliation residue.

## Outcome

- The experiment produced a real local gain:
  - pool pressure cleared on the live floor
  - curiosity timing improved further
- It did not produce a fully self-consistent controller narrative:
  - the proposal/evidence layer moved
  - the wrapper/root layer did not

## Next Action

- Do **not** run a second runtime/config experiment yet.
- The next tranche should be:
  - reconcile post-`4 -> 2` controller truth against the new soak/closeout evidence
  - decide whether throughput is truly cleared, only weakened, or replaced by a new primary floor
  - then refresh `activeRoot`, `wrapperFocus.nextAction`, and the current-roadmap wording from that reconciled result

## Artifacts

- raw report: [throughput-concurrency-stepdown-4-to-2-execution-20260312-182349.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/throughput-concurrency-stepdown-4-to-2-execution-20260312-182349.json)
- execution checkpoint: [ME_ANNA_THROUGHPUT_CONCURRENCY_STEPDOWN_4_TO_2_EXECUTION_CHECKPOINT_2026-03-12.md](/C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_THROUGHPUT_CONCURRENCY_STEPDOWN_4_TO_2_EXECUTION_CHECKPOINT_2026-03-12.md)
