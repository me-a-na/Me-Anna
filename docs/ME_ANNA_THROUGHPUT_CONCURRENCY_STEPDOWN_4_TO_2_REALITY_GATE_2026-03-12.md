# ME-ANNA Throughput Concurrency Stepdown 4 To 2 Reality Gate 2026-03-12

_Date: 2026-03-12_

## Summary

- Decision: `reject_as_active_floor`
- The selected `concurrency_stepdown_4_to_2` experiment was executed end-to-end:
  - config cut applied
  - supervised gateway restart passed
  - bounded soak passed
  - canonical closeout passed
- But a later same-turn `gate_snapshot` run on the `2 / 2` floor regressed to a blocked gate posture:
  - controller fault shifted to `runtime_gate_instability`
  - run `56ed0bd2-a067-4cf9-960c-5d5965d6c490` classified `live_structural_gate_breach`
- The runtime was then restored to the known-good `4 / 4` floor.
- A fresh post-restore `gate_snapshot` run `4ed7f4e0-b0c0-4f6a-b10a-f7bb6488996f` passed as `benign_continuity_empty_overlap`.
- So the `4 -> 2` cut produced a useful negative-control result, but it is not accepted as the live floor.

## Execution Chain

- Initial experiment:
  - config cut:
    - `maxConcurrent: 4 -> 2`
    - `subagents.maxConcurrent: 4 -> 2`
  - supervised restart request: `35ca84d1-bae6-4812-b1b8-4fba11ad5f93`
  - bounded soak artifact:
    - [me_anna_soak_postconcurrency2_20260312.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_postconcurrency2_20260312.json)
  - closeout artifact:
    - [control-post-soak-closeout-20260312-161858.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/control-post-soak-closeout-20260312-161858.json)
- Later same-turn regression:
  - blocked handoff note: `hn_20260312T162507Z_47c936`
  - blocked run: `56ed0bd2-a067-4cf9-960c-5d5965d6c490`
- Restore:
  - config restored to:
    - `maxConcurrent = 4`
    - `subagents.maxConcurrent = 4`
  - supervised restore request: `16f28926-047a-4dad-a2fc-011fba9e1211`
  - current observed port owner after restore:
    - `pid = 17296`
    - started at `2026-03-12T18:27:16.7394412+02:00`
  - canonical `me_anna_soak_latest.json` restored to the stable accepted-floor soak:
    - [me_anna_soak_a2z_postnodesonly_20260311.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_a2z_postnodesonly_20260311.json)

## Evidence

- Local gains observed under `2 / 2`:
  - dream cycle improved versus baseline:
    - baseline `315.00s`
    - post-`4 -> 2` `197.38s`
  - curiosity cycle also improved:
    - baseline `298.57s`
    - post-`4 -> 2` `277.29s`
  - post-`4 -> 2` soak evidence cleared `poolPressure` locally during the run
- But the same cut also changed closeout shape materially:
  - compared canary count fell to `0`
  - fallback count rose to `120`
  - all fallback rows were benign empty overlap, not structural proof on their own
- The actual disqualifier came later:
  - controller flipped to `runtime_gate_instability`
  - the fresh blocked `gate_snapshot` run on the `2 / 2` floor returned:
    - `fallbackRate = 0.8250`
    - `mismatchRate = 0.8250`
    - `class = live_structural_gate_breach`
- That regression cleared after the revert:
  - post-restore run `4ed7f4e0-b0c0-4f6a-b10a-f7bb6488996f` returned:
    - `fallbackRate = 0.0000`
    - `mismatchRate = 0.0000`
    - `primaryFault = benign_continuity_empty_overlap`
    - `structuralFallbackRows = 0`
    - `structuralGateBreachCount = 0`

## Outcome

- `concurrency_stepdown_4_to_2` is now treated as:
  - executed
  - informative
  - rejected as the active floor
- The correct runtime truth is:
  - current accepted live floor is back at `4 / 4`
  - the experiment remains preserved as dated evidence, not as the new operating state

## Next Action

- Do **not** rerun `concurrency_stepdown_4_to_2` as the queued next experiment.
- Keep the runtime on the restored `4 / 4` floor.
- The next bounded throughput experiment should now be:
  - `retrieval_breadth_cut`
  - later lower `graphHops` from `2` to `1`
  - later lower `graphMaxNodes` from `24` to `12`
  - keep `memorySearch.extraPaths = ["brain/nodes"]`
  - pair it with one bounded soak and canonical closeout

## Artifacts

- superseding raw report: [throughput-concurrency-stepdown-4-to-2-reality-gate-20260312-183439.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/throughput-concurrency-stepdown-4-to-2-reality-gate-20260312-183439.json)
- historical initial execution report: [throughput-concurrency-stepdown-4-to-2-execution-20260312-182349.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/throughput-concurrency-stepdown-4-to-2-execution-20260312-182349.json)
- execution checkpoint: [ME_ANNA_THROUGHPUT_CONCURRENCY_STEPDOWN_4_TO_2_EXECUTION_CHECKPOINT_2026-03-12.md](/C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_THROUGHPUT_CONCURRENCY_STEPDOWN_4_TO_2_EXECUTION_CHECKPOINT_2026-03-12.md)
