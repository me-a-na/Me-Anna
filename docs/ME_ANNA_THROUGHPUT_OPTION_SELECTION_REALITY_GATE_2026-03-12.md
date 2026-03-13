# ME-ANNA Throughput Option Selection Reality Gate 2026-03-12

_Date: 2026-03-12_

## Summary

- Decision: `accept`
- Result: `PASS`
- The live controller floor is back on the throughput-first root, and the read-only option selection pass chose exactly one later experiment:
  - `concurrency_stepdown_4_to_2`
- This tranche stayed read-only:
  - no config edits
  - no restart
  - no soak launch
  - no provider or hardware move
  - no blocked `gate_snapshot` message send

## Authoritative Inputs

- [ME_ANNA_RUNTIME_SOFTWARE_CAUSALITY_PACKET.md](/C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_RUNTIME_SOFTWARE_CAUSALITY_PACKET.md)
- [ME_ANNA_THROUGHPUT_EVIDENCE_EXTENSION_REALITY_GATE_2026-03-12.md](/C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_THROUGHPUT_EVIDENCE_EXTENSION_REALITY_GATE_2026-03-12.md)
- [throughput-evidence-extension-20260312-120052.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/throughput-evidence-extension-20260312-120052.json)
- [ME_ANNA_THROUGHPUT_RELIEF_EXECUTION_2026-03-11.md](/C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_THROUGHPUT_RELIEF_EXECUTION_2026-03-11.md)
- [openclaw.json](/C:/Users/Ceausexu/.openclaw-fastlane/openclaw.json)
- fresh live `status` / `recover`

## Compared Later Experiments

1. `concurrency_stepdown_4_to_2`
   - later change only: `maxConcurrent 4 -> 2`, `subagents.maxConcurrent 4 -> 2`
   - selected because March 11-12 evidence kept concurrency/fan-out first, and the earlier subagent-only `8 -> 4` cut was only a partial win
2. `retrieval_breadth_cut`
   - later change only: `graphHops 2 -> 1`, `graphMaxNodes 24 -> 12`
   - stays second because retrieval pressure remained real but did not outrank process fan-out on the repeated evidence pass
3. `sqlite_canary_sampling_cut`
   - later change only: `continuitySqliteReadCanaryPercent 100 -> 50`, `autoTuneCanaryPercent 100 -> 50`
   - stays third because it is a narrower and less explanatory first cut than the graph-width candidate

Maintenance/recompression remains in the evidence matrix, but it is not the next direct experiment because there is still no clean isolated control surface for it.

## Controller Truth

- `status = PASS`
- `recover = PASS`
- active root remains:
  - `Which 2-3 bounded runtime or compute constraints best explain the current background saturation and repair-cadence bottleneck?`
- current bounded next action is now sharpened to:
  - `Queue concurrency_stepdown_4_to_2 as the next bounded live experiment: later lower maxConcurrent and subagents.maxConcurrent from 4 to 2, pair it with one bounded soak and canonical closeout, and stop before any config change or restart in this tranche.`
- top proposal remains `hardware_compute_dependency_research`, but its bounded narrative is now specific to the selected later experiment rather than generic throughput research

## Superseded Historical Recommendation

- The March 11 recommendation in [ME_ANNA_THROUGHPUT_RELIEF_EXECUTION_2026-03-11.md](/C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_THROUGHPUT_RELIEF_EXECUTION_2026-03-11.md) to advance directly to `memory_compression_upgrade` is now historical only.
- It is superseded by this March 12 option-selection result because:
  - the repeated evidence extension kept concurrency first
  - the current live controller truth still keeps throughput first
  - the cleanest next attribution move is the untested `4 -> 2` concurrency step, not a shift to memory research

## Artifacts

- raw report: [throughput-option-selection-20260312-174711.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/throughput-option-selection-20260312-174711.json)
- checkpoint: [ME_ANNA_THROUGHPUT_OPTION_SELECTION_CHECKPOINT_2026-03-12.md](/C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_THROUGHPUT_OPTION_SELECTION_CHECKPOINT_2026-03-12.md)
