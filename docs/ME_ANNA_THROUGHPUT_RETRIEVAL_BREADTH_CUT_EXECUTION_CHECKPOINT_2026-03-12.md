# ME-ANNA Throughput Retrieval Breadth Cut Execution Checkpoint (2026-03-12)

- Timestamp: `2026-03-12T21:27:00+02:00`
- Objective: Execute the bounded `retrieval_breadth_cut` live experiment on the current accepted `4/4` floor, pair it with one soak and canonical closeout, and classify the outcome before accepting or reverting.
- Current truth:
  - `status = PASS`
  - `recover = PASS`
  - `gateSnapshotClassification.primaryFault = benign_continuity_empty_overlap`
  - active root is throughput-first again
  - next bounded experiment is `retrieval_breadth_cut`
- Experiment change set:
  - keep `maxConcurrent = 4`
  - keep `subagents.maxConcurrent = 4`
  - keep `memorySearch.extraPaths = ["brain/nodes"]`
  - change `graphHops: 2 -> 1`
  - change `graphMaxNodes: 24 -> 12`
- Execution order:
  1. Apply the graph-breadth config cut in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
  2. Restart the supervised gateway on the normal fastlane path
  3. Run `workspace/brain/tools/me_anna_soak_xhigh.ps1`
  4. Run canonical closeout with `workspace/brain/tools/control_post_soak_closeout.py`
  5. Run fresh `gate_snapshot`
  6. Read fresh `status` / `recover`
  7. If gate/runtime regresses materially, restore the known-good graph floor (`2 / 24`) and re-verify
- Stop boundary:
  - do not change concurrency
  - do not change canary percentages
  - do not touch provider/hardware
  - do not continue into self-evolution work in this tranche
- Resume from:
  - read this file first, then inspect the current values in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json` and the latest soak/closeout artifacts

## Work Log

### 2026-03-12T20:38:30+02:00

- Applied the retrieval graph cut in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`:
  - `graphHops: 2 -> 1`
  - `graphMaxNodes: 24 -> 12`
- Restarted the runtime on the supervised fastlane path.
- Ran bounded soak:
  - `brain/_state/me_anna_soak_postretrievalbreadth_20260312.json`
  - `sessionKey = me-anna-soak-postretrievalbreadth`
  - `phase = final`
  - `stageCount = 10`
- Ran canonical closeout:
  - `brain/_state/reports/control-post-soak-closeout-20260312-183615.json`
  - `status = PASS`
- Forced fresh post-test `gate_snapshot`:
  - run `f5251ba2-f78b-4f9f-90cf-55e7a235dfbc`
  - `status = PASS`
  - `class = benign_continuity_empty_overlap`
- Initial throughput comparison against the accepted `4/4` baseline is not good enough to accept the cut:
  - `dream-cycle`: baseline `164.88s` -> retrieval `259.83s`
  - `idle-deliberation-drain`: baseline `179.38s` -> retrieval `372.84s`
  - `curiosity-cycle`: baseline `283.72s` -> retrieval `267.79s`
- Current decision: retrieval cut is structurally safe but not yet an accepted throughput-relief floor.
- Next exact step:
  - restore `graphHops = 2` and `graphMaxNodes = 24`
  - restart the supervised gateway
  - run fresh `status` / `recover`
  - write the dated reality-gate artifact for rejection or non-acceptance
